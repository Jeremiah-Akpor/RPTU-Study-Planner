from ninja import Router
from ninja.errors import HttpError

from apps.catalog.models import (
    BucketType,
    DenyList,
    Module,
    ModuleBucket,
    PoBucket,
    PoBucketPurpose,
    POVersion,
    SpecModule,
    Specialization,
    Bucket,
)
from apps.catalog.models.specialization import POSpecializationOption

from .schemas.supplementary import (
    SupplementaryOptionsRequest,
    SupplementaryOptionsResponse,
)

router = Router()


@router.post("/options/", response=SupplementaryOptionsResponse)
def get_supplementary_options(request, payload: SupplementaryOptionsRequest):
    po_code = (payload.po_version_code or "").strip()
    spec_code = (payload.specialization_code or "").strip()

    if not po_code:
        raise HttpError(400, "po_version_code_required")
    if not spec_code:
        raise HttpError(400, "specialization_code_required")

    po = POVersion.objects.select_related("program").filter(code__iexact=po_code).first()
    if not po:
        raise HttpError(404, f"PO version not found for code '{po_code}'")

    spec = Specialization.objects.filter(
        key__iexact=spec_code,
        program=po.program,
    ).first()
    if not spec:
        raise HttpError(404, f"Specialization not found for code '{spec_code}'")

    if not POSpecializationOption.objects.filter(
        po_version=po,
        specialization=spec,
    ).exists():
        raise HttpError(400, "specialization_not_allowed_for_po")

    supp_bucket_key = (
        PoBucket.objects.filter(po_version=po, purpose=PoBucketPurpose.SUPP_SELECTION)
        .select_related("bucket")
        .values_list("bucket__key", flat=True)
        .first()
    )

    # (A) Modules from ERG curriculum buckets in this PO
    erg_bucket_keys = set(
        PoBucket.objects.filter(
            po_version=po,
            bucket_type=BucketType.ERG,
        )
        .select_related("bucket")
        .values_list("bucket__key", flat=True)
    )

    allowed_from_erg = set(
        ModuleBucket.objects.filter(bucket__key__in=erg_bucket_keys).values_list(
            "module__code", flat=True
        )
    )

    # (B) Modules from OTHER specializations (allowed in this PO, excluding chosen one)
    other_specs = (
        POSpecializationOption.objects.filter(po_version=po)
        .exclude(specialization=spec)
        .select_related("specialization")
    )
    other_spec_ids = list(other_specs.values_list("specialization_id", flat=True))
    allowed_from_other_specs = set(
        SpecModule.objects.filter(specialization_id__in=other_spec_ids).values_list(
            "module__code", flat=True
        )
    )

    allowed_codes = allowed_from_erg | allowed_from_other_specs

    # Denylist filter (program-wide + optional PO-specific)
    if allowed_codes:
        denied = set(
            DenyList.objects.filter(program=po.program)
            .filter(po_version_id__in=[None, po.id])
            .filter(denied_module__code__in=allowed_codes)
            .values_list("denied_module__code", flat=True)
        )
        allowed_codes -= denied

    modules = list(
        Module.objects.filter(code__in=allowed_codes)
        .only(
            "id",
            "code",
            "name_de",
            "name_en",
            "credit_points",
            "url",
            "offered_in",
            "workload",
        )
        .order_by("code")
    )

    module_codes = [m.code for m in modules]
    module_bucket_map: dict[str, str | None] = {}
    if module_codes:
        for link in (
            ModuleBucket.objects.filter(module__code__in=module_codes)
            .select_related("bucket")
            .order_by("module__code", "bucket__key")
        ):
            code = link.module.code
            if code in module_bucket_map:
                continue
            module_bucket_map[code] = link.bucket.key if link.bucket_id else None

    module_spec_map: dict[str, set[str]] = {}
    if module_codes and other_spec_ids:
        for code, spec_key in (
            SpecModule.objects.filter(
                specialization_id__in=other_spec_ids,
                module__code__in=module_codes,
            )
            .select_related("specialization")
            .values_list("module__code", "specialization__key")
        ):
            if not spec_key:
                continue
            module_spec_map.setdefault(code, set()).add(spec_key)

    specializations = []
    if other_spec_ids:
        specializations = list(
            Specialization.objects.filter(id__in=other_spec_ids)
            .only("key", "name_de", "name_en")
            .order_by("key")
        )

    buckets = []
    bucket_keys = {k for k in module_bucket_map.values() if k}
    if bucket_keys:
        buckets = list(
            Bucket.objects.filter(key__in=bucket_keys)
            .only("key", "name_de", "name_en")
            .order_by("key")
        )

    modules_out = []
    for m in modules:
        m.bucket_key = module_bucket_map.get(m.code)
        m.specialization_keys = sorted(module_spec_map.get(m.code, set()))
        modules_out.append(m)

    return {
        "po_version_code": po_code,
        "specialization_code": spec_code,
        "supplementary_bucket_key": supp_bucket_key,
        "specializations": specializations,
        "buckets": buckets,
        "modules": modules_out,
    }
