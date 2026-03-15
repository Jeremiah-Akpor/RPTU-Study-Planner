from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple, Type, Union
from uuid import UUID

import yaml
from django.core.exceptions import ObjectDoesNotExist, MultipleObjectsReturned
from django.db import models
from django.utils.dateparse import parse_date, parse_datetime, parse_duration

# ----------------------------
# YAML loader
# ----------------------------

def read_yaml(path: Path):
    """Load YAML from a file path using safe loader."""
    return yaml.safe_load(path.read_text(encoding="utf-8"))

# ----------------------------
# Type parsing (reverse of export)
# ----------------------------

def parse_scalar_from_yaml(field: models.Field, value: Any) -> Any:
    if value is None:
        return None

    if isinstance(field, models.DateTimeField):
        # We exported "YYYY-MM-DDTHH:MM:SSZ" (UTC). Accept with/without Z.
        if isinstance(value, str) and value.endswith("Z"):
            value = value[:-1]
        dt = parse_datetime(value) or datetime.fromisoformat(value)
        return dt  # Django will attach tz according to settings if field is aware

    if isinstance(field, models.DateField) and not isinstance(field, models.DateTimeField):
        if isinstance(value, (date, datetime)):
            return value
        d = parse_date(value)
        return d if d else value

    if isinstance(field, models.DurationField):
        return parse_duration(value)

    if isinstance(field, models.DecimalField):
        return Decimal(str(value))

    if isinstance(field, models.UUIDField):
        return UUID(str(value))

    # JSONField: pass-through
    if hasattr(models, "JSONField") and isinstance(field, models.JSONField):
        return value

    # Choices/TextChoices: DB value already
    return value

# ----------------------------
# Natural keys & lookups
# ----------------------------

@dataclass(frozen=True)
class NK:
    fields: Tuple[str, ...]

def nk(*field_names: str) -> NK:
    return NK(fields=tuple(field_names))

def _field_names(model: Type[models.Model]) -> List[str]:
    return [f.name for f in model._meta.concrete_fields]

def _unique_together(model: Type[models.Model]) -> List[Tuple[str, ...]]:
    ut = getattr(model._meta, "unique_together", ()) or ()
    return [tuple(x) for x in ut]

def _unique_constraints(model: Type[models.Model]) -> List[Tuple[str, ...]]:
    fields: List[Tuple[str, ...]] = []
    for c in getattr(model._meta, "constraints", []):
        if c.__class__.__name__ == "UniqueConstraint" and c.fields:
            fields.append(tuple(c.fields))
    return fields

LOOKUP_KEYS: Dict[Type[models.Model], NK] = {}

def register_lookup(model: Type[models.Model], key_fields: Iterable[str]) -> None:
    LOOKUP_KEYS[model] = nk(*key_fields)

def get_lookup_spec(model: Type[models.Model]) -> NK:
    # 1) explicit mapping wins
    if model in LOOKUP_KEYS:
        return LOOKUP_KEYS[model]

    # 2) conventional single-field keys
    conventional = ("code", "key", "slug")
    names = _field_names(model)
    for c in conventional:
        if c in names:
            return nk(c)

    # 3) unique constraints (take first)
    ut = _unique_together(model) or _unique_constraints(model)
    if ut:
        return nk(*ut[0])

    # 4) any unique=True field
    for f in model._meta.concrete_fields:
        if getattr(f, "unique", False):
            return nk(f.name)

    # 5) fallback to pk
    return nk(model._meta.pk.name)

# ----------------------------
# Import context (cache + headers)
# ----------------------------

@dataclass
class ImportContext:
    po_cache: Dict[str, models.Model]                   # code -> POVersion
    cache: Dict[Tuple[Type[models.Model], Tuple[Tuple[str, Any], ...]], models.Model]
    exclude_meta: bool = False
    current_file: Optional[str] = None                  # optional for nicer error messages

    def get_cached(self, model: Type[models.Model], lookup: Dict[str, Any]) -> Optional[models.Model]:
        key = (model, tuple(sorted(lookup.items())))
        return self.cache.get(key)

    def set_cached(self, model: Type[models.Model], lookup: Dict[str, Any], obj: models.Model) -> None:
        key = (model, tuple(sorted(lookup.items())))
        self.cache[key] = obj

# ----------------------------
# Build lookup from incoming row
# ----------------------------

def build_lookup_dict(model: Type[models.Model], raw_row: Dict[str, Any]) -> Dict[str, Any]:
    spec = get_lookup_spec(model)
    missing = [f for f in spec.fields if f not in raw_row]
    if missing:
        raise ValueError(f"{model.__name__}: Missing lookup fields in row: {missing}")
    return {f: raw_row[f] for f in spec.fields}

# ----------------------------
# FK resolution (fixed)
# ----------------------------

def resolve_fk(
    field: Union[models.ForeignKey, models.OneToOneField],
    raw_value: Any,
    row: Dict[str, Any],
    ctx: ImportContext,
) -> Optional[models.Model]:
    """
    Correct FK resolution using the FK field's *raw YAML value*.

    Single-field NK:
      lookup = {nk_name: raw_value}

    Composite NK (e.g., Bucket(po_version, key)):
      - raw_value can be dict (provide parts)
      - or scalar for the non-PO part; we add po_version from row/_po_code_header
    """
    if raw_value is None:
        return None

    rel_model = field.remote_field.model  # type: ignore
    rel_spec = get_lookup_spec(rel_model)

    # Single-field NK (most common)
    if len(rel_spec.fields) == 1:
        nk_name = rel_spec.fields[0]
        lookup: Dict[str, Any] = {nk_name: raw_value}

        # If that NK field is itself an FK (rare), resolve recursively
        rel_field = rel_model._meta.get_field(nk_name)
        if isinstance(rel_field, (models.ForeignKey, models.OneToOneField)):
            lookup[nk_name] = resolve_fk(rel_field, raw_value, row, ctx)

        # Robust fallback for Program code mistakenly given as PO code
        try:
            obj = rel_model.objects.get(**lookup)
        except ObjectDoesNotExist:
            from apps.catalog.models import Program as ProgramModel
            if rel_model is ProgramModel and nk_name == "code" and isinstance(raw_value, str) and "-PO-" in raw_value:
                trimmed = raw_value.split("-PO-", 1)[0]
                try:
                    obj = rel_model.objects.get(code=trimmed)
                except ObjectDoesNotExist:
                    raise ObjectDoesNotExist(
                        f"[{ctx.current_file or '?'}] Related {rel_model.__name__} not found for lookup {lookup} (also tried {trimmed})"
                    )
            else:
                raise ObjectDoesNotExist(
                    f"[{ctx.current_file or '?'}] Related {rel_model.__name__} not found for lookup {lookup}"
                )
        except MultipleObjectsReturned:
            raise

        ctx.set_cached(rel_model, lookup, obj)
        return obj

    # Composite NK (e.g., Bucket(po_version, key), Specialization(po_version, key))
    lookup: Dict[str, Any] = {}

    if isinstance(raw_value, dict):
        for name in rel_spec.fields:
            if name not in raw_value:
                if name == "po_version":
                    po_code = row.get("po_version") or row.get("_po_code_header")
                    if not po_code:
                        raise ValueError(
                            f"{rel_model.__name__} FK needs 'po_version' but none found (row/header)."
                        )
                    from apps.catalog.models import POVersion
                    po = ctx.po_cache.get(po_code) or POVersion.objects.get(code=po_code)
                    ctx.po_cache[po_code] = po
                    lookup["po_version"] = po
                else:
                    raise ValueError(f"{rel_model.__name__} FK missing composite key part '{name}'.")
            else:
                lookup[name] = raw_value[name]
    else:
        # scalar → assume it's the human key part; fill po_version from row/header
        for name in rel_spec.fields:
            if name == "po_version":
                po_code = row.get("po_version") or row.get("_po_code_header")
                if not po_code:
                    raise ValueError(f"{rel_model.__name__} FK needs 'po_version' but none found (row/header).")
                from apps.catalog.models import POVersion
                po = ctx.po_cache.get(po_code) or POVersion.objects.get(code=po_code)
                ctx.po_cache[po_code] = po
                lookup["po_version"] = po
            else:
                lookup[name] = raw_value

    cached = ctx.get_cached(rel_model, lookup)
    if cached is not None:
        return cached

    orm_lookup: Dict[str, Any] = {}
    for k, v in lookup.items():
        rel_field = rel_model._meta.get_field(k)
        if isinstance(rel_field, (models.ForeignKey, models.OneToOneField)):
            orm_lookup[k] = v  # already resolved (e.g., po_version -> POVersion instance)
        else:
            orm_lookup[k] = parse_scalar_from_yaml(rel_field, v)

    try:
        obj = rel_model.objects.get(**orm_lookup)
    except MultipleObjectsReturned:
        raise
    except ObjectDoesNotExist:
        raise ObjectDoesNotExist(
            f"[{ctx.current_file or '?'}] Related {rel_model.__name__} not found for lookup {orm_lookup}"
        )

    ctx.set_cached(rel_model, lookup, obj)
    return obj

# ----------------------------
# Build lookup/defaults & upsert
# ----------------------------

def split_lookup_defaults(
    model: Type[models.Model],
    incoming_row: Dict[str, Any],
    ctx: ImportContext,
) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    # Lookup (raw → ORM)
    lu_raw = build_lookup_dict(model, incoming_row)

    # Meta drop
    meta_drop = set()
    if ctx.exclude_meta:
        meta_drop |= {"created_at", "updated_at"}

    lookup: Dict[str, Any] = {}
    for k, v in lu_raw.items():
        f = model._meta.get_field(k)
        if isinstance(f, (models.ForeignKey, models.OneToOneField)):
            lookup[k] = resolve_fk(f, v, incoming_row, ctx)
        else:
            lookup[k] = parse_scalar_from_yaml(f, v)

    # Defaults: all other concrete fields present in YAML (not PK, not lookup, not meta)
    defaults: Dict[str, Any] = {}
    for f in model._meta.concrete_fields:
        if f.primary_key or f.name in lookup:
            continue
        if f.name in meta_drop:
            continue
        if f.name not in incoming_row:
            continue

        raw_v = incoming_row[f.name]
        if isinstance(f, (models.ForeignKey, models.OneToOneField)):
            defaults[f.name] = resolve_fk(f, raw_v, incoming_row, ctx)
        else:
            defaults[f.name] = parse_scalar_from_yaml(f, raw_v)

    return lookup, defaults

def upsert_row(
    model: Type[models.Model],
    row: Dict[str, Any],
    ctx: ImportContext,
) -> models.Model:
    lookup, defaults = split_lookup_defaults(model, row, ctx)
    obj, _created = model.objects.update_or_create(**lookup, defaults=defaults)
    return obj

__all__ = [
    "read_yaml",
    "parse_scalar_from_yaml",
    "nk",
    "NK",
    "register_lookup",
    "get_lookup_spec",
    "ImportContext",
    "build_lookup_dict",
    "resolve_fk",
    "split_lookup_defaults",
    "upsert_row",
]
