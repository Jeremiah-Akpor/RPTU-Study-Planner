from ninja import Router, Query
from django.db.models import Q
from apps.catalog.models import (
    Module,
    PoBucket,
    POVersion,
    ModuleBucket,
    POSpecializationOption,
    SpecModule,
)
from apps.core.utils.pagination import _paginate
from apps.core.schemas import ListMeta
from django.shortcuts import get_object_or_404
from .schemas import (
    ModuleFilterSchema,
    ModuleListResponse,
    ModuleRequest,
)
from ninja.errors import HttpError

router = Router()


def _apply_module_filters(qs, f: ModuleFilterSchema):
    if f.code_exact:
        qs = qs.filter(code__iexact=f.code_exact.strip())
    if f.code_startswith:
        qs = qs.filter(code__istartswith=f.code_startswith.strip())
    if f.name:
        n = f.name.strip()
        qs = qs.filter(Q(name_de__icontains=n) | Q(name_en__icontains=n))
    if f.credit_points is not None:
        qs = qs.filter(credit_points=f.credit_points)
    if f.offered_in:
        qs = qs.filter(offered_in=f.offered_in.value)
    if f.module_type:
        qs = qs.filter(type=f.module_type.value)
    if f.area:
        qs = qs.filter(area=f.area.value)
    if f.status:
        qs = qs.filter(status=f.status.value)
    if f.language:
        qs = qs.filter(language=f.language.value)

    order = f.order or "name_de"
    allowed = {
        "code",
        "-code",
        "name_de",
        "-name_de",
        "name_en",
        "-name_en",
        "credit_points",
        "-credit_points",
        "created_at",
        "-created_at",
    }
    if order not in allowed:
        order = "name_de"
    return qs.order_by(order)


@router.post("/po_code/", response=ModuleListResponse)
def list_modules_by_po(request, payload: ModuleRequest ):
    po_code = payload.po_version_code.strip()
    filters = payload.filter or ModuleFilterSchema()

    # fail fast if PO doesn't exist
    if not POVersion.objects.filter(code__iexact=po_code).exists():
        raise HttpError(404, f"POVersion with code '{po_code}' not found")

    # ---------------------------
    # A) Modules via PO buckets
    # ---------------------------
    bucket_ids_qs = PoBucket.objects.filter(
        po_version__code__iexact=po_code
    ).values_list("bucket_id", flat=True)

    bucket_module_ids_qs = ModuleBucket.objects.filter(
        bucket_id__in=bucket_ids_qs
    ).values_list("module_id", flat=True)

    # ---------------------------------------------
    # B) Modules via specializations linked to the PO
    # ---------------------------------------------
    spec_ids_qs = POSpecializationOption.objects.filter(
        po_version__code__iexact=po_code
    ).values_list("specialization_id", flat=True)

    spec_module_ids_qs = SpecModule.objects.filter(
        specialization_id__in=spec_ids_qs
    ).values_list("module_id", flat=True)

    # ---------------------------
    # Union of module ids
    # ---------------------------
    module_ids_qs = bucket_module_ids_qs.union(spec_module_ids_qs)

    qs = Module.objects.filter(id__in=module_ids_qs).distinct()

    qs = _apply_module_filters(qs, filters)
    items, count, lim, off = _paginate(qs, filters.limit, filters.offset)

    return {"meta": ListMeta(count=count, limit=lim, offset=off), "items": items}
