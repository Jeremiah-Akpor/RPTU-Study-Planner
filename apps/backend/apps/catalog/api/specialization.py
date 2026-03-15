from ninja import Router, Query
from django.db.models import Q
from django.shortcuts import get_object_or_404


from apps.catalog.models import (
    Specialization,
    SpecModule,
)
from apps.core.utils.pagination import _paginate
from apps.core.schemas import ListMeta
from .schemas import (
    SpecializationFilterSchema,
    SpecializationListResponse,
    SpecializationWithModulesSchema,
    SpecializationRequest,
    SpecializationCodeRequest,
)
from ninja.errors import HttpError

router = Router()


def _apply_spec_filters(qs, f: SpecializationFilterSchema):
    if f.key_exact:
        qs = qs.filter(key__iexact=f.key_exact.strip())

    if f.name_de:
        qs = qs.filter(name_de__icontains=f.name_de.strip())
    if f.name_en:
        qs = qs.filter(name_en__icontains=f.name_en.strip())

    if f.query:
        q = f.query.strip()
        qs = qs.filter(
            Q(key__icontains=q) | Q(name_de__icontains=q) | Q(name_en__icontains=q)
        )

    order = f.order or "key"
    allowed = {
        "key",
        "-key",
        "name_de",
        "-name_de",
        "name_en",
        "-name_en",
        "created_at",
        "-created_at",
        "program__code",
        "-program__code",
    }
    if order not in allowed:
        order = "key"
    return qs.order_by(order)


# 1) po_code -> all specializations linked to that po
@router.post("/po_code/", response=SpecializationListResponse)
def get_specializations_by_po(request, payload: SpecializationRequest):
    po_code = payload.po_version_code.strip()
    filters = payload.filter or SpecializationFilterSchema()

    # POSpecializationOption links PO version to specialization
    qs = (
        Specialization.objects.filter(options__po_version__code__iexact=po_code)
        .select_related("program")
        .distinct()
    )

    if not qs.exists():
        raise HttpError(
            404, f"No specializations found for PO version code '{po_code}'"
        )

    qs = _apply_spec_filters(qs, filters)
    items, count, lim, off = _paginate(qs, filters.limit, filters.offset)

    return {
        "meta": ListMeta(count=count, limit=lim, offset=off),
        "items": items,
    }


# 2) specialization_code -> specialization + all its modules
@router.post("/code/", response=SpecializationWithModulesSchema)
def get_specialization_with_modules(
    request, payload: SpecializationCodeRequest
):
    spec_code = payload.specialization_code.strip()

    spec = (
        Specialization.objects.select_related("program")
        .filter(
            key__iexact=spec_code,
        )
        .first()
    )
    if not spec:
        raise HttpError(404, f"Specialization with code '{spec_code}' not found")

    # SpecModule is the through model between Specialization and Module
    links = (
        SpecModule.objects.filter(specialization=spec)
        .select_related("module")
        .only(
            "module__id",
            "module__code",
            "module__name_de",
            "module__name_en",
            "module__credit_points",
            "module__url",
            "module__offered_in",
            "module__workload",
        )
        .order_by("module__code")
    )

    modules = []
    seen = set()
    for lb in links:
        m = lb.module
        if m.id in seen:
            continue
        seen.add(m.id)
        modules.append(m)

    return {
        "key": spec.key,
        "name_de": spec.name_de,
        "name_en": spec.name_en,
        "description_de": spec.description_de or None,
        "description_en": spec.description_en or None,
        "specialization_coordinator": spec.specialization_coordinator or None,
        "career_opportunities": spec.career_opportunities or None,
        "program": spec.program,
        "created_at": spec.created_at,
        "updated_at": spec.updated_at,
        "modules": modules,
    }
