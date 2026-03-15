from ninja import Router, Query
from django.db.models import Q
from apps.catalog.models import PoBucket
from apps.core.utils.pagination import _paginate
from apps.core.schemas import ListMeta
from .schemas import BucketFilterSchema, BucketListResponse, BucketWithModulesSchema, BucketRequest, BucketModuleRequest
from apps.catalog.models import ModuleBucket
from ninja.errors import HttpError


router = Router()


def _apply_bucket_filters(qs, f: BucketFilterSchema):
    if f.key_exact:
        qs = qs.filter(bucket__key__iexact=f.key_exact.strip())
    if f.po_version_code:
        qs = qs.filter(po_version__code__iexact=f.po_version_code.strip())

    if f.name_de:
        qs = qs.filter(bucket__name_de__icontains=f.name_de.strip())
    if f.name_en:
        qs = qs.filter(bucket__name_en__icontains=f.name_en.strip())
    if f.query:
        q = f.query.strip()
        qs = qs.filter(
            Q(bucket__key__icontains=q)
            | Q(bucket__name_de__icontains=q)
            | Q(bucket__name_en__icontains=q)
        )

    order = f.order or "bucket__key"
    allowed = {
        "bucket__key", "-bucket__key",
        "bucket__name_de", "-bucket__name_de",
        "bucket__name_en", "-bucket__name_en",
        "created_at", "-created_at",
        "po_version__code", "-po_version__code",
    }
    if order not in allowed:
        order = "bucket__key"
    return qs.order_by(order)


@router.post("/po_code/", response=BucketListResponse)
def get_buckets(request, payload: BucketRequest):
    po_code = payload.po_version_code
    filters = payload.filter or BucketFilterSchema()
    qs = (
        PoBucket.objects.filter(po_version__code__iexact=po_code.strip())
        .select_related("po_version", "po_version__program", "parent__bucket", "bucket", "bucket__program")
    )
    if not qs.exists():
        raise HttpError(404, f"No buckets found for PO version code '{po_code.strip()}'")

    qs = _apply_bucket_filters(qs, filters)
    items, count, lim, off = _paginate(qs, filters.limit, filters.offset)

    return {
        "meta": ListMeta(count=count, limit=lim, offset=off),
        "items": items,
    }


@router.post(
    "/po_code//bucket/",
    response=BucketWithModulesSchema,
)
def get_bucket_with_modules(request, payload: BucketModuleRequest):
    po_code = payload.po_version_code.strip()
    bucket_code = payload.bucket_key.strip()

    base_qs = (
        PoBucket.objects
        .filter(po_version__code__iexact=po_code)
        .select_related(
            "bucket",
            "bucket__program",
            "parent__bucket",
        )
    )
    if not base_qs.exists():
        raise HttpError(404, f"No buckets found for PO version code '{po_code}'")

    root = base_qs.filter(bucket__key__iexact=bucket_code).first()
    
    if not root:
        raise HttpError(404, f"Bucket with code '{bucket_code}' not found for PO version code '{po_code}'")

    # Load all PoBuckets for this PO version (tree traversal)
    nodes = list(base_qs.only("id", "parent_id", "bucket_id"))
    id_to_node = {n.id: n for n in nodes}

    children_map = {}
    for n in nodes:
        children_map.setdefault(n.parent_id, []).append(n.id)

    # Collect root + all descendants
    stack = [root.id]
    visited = set()
    bucket_ids = set()

    while stack:
        nid = stack.pop()
        if nid in visited:
            continue
        visited.add(nid)

        node = id_to_node.get(nid)
        if node:
            bucket_ids.add(node.bucket_id)

        stack.extend(children_map.get(nid, []))

    # Fetch modules for all involved global buckets
    links = (
        ModuleBucket.objects
        .filter(bucket_id__in=bucket_ids)
        .select_related("module")
        .only(
            "module__id",
            "module__code",
            "module__name_de",
            "module__name_en",
            "module__credit_points",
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
        "key": root.bucket.key,
        "name_de": root.bucket.name_de,
        "name_en": root.bucket.name_en,
        "description_de": root.bucket.description_de or None,
        "description_en": root.bucket.description_en or None,
        "program": root.bucket.program,
        "parent_bucket": root.parent.bucket if root.parent_id else None,
        "created_at": root.created_at,
        "updated_at": root.updated_at,
        "modules": modules,
    }