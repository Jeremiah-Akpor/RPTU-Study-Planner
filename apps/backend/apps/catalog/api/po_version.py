from typing import Tuple
from ninja import Router, Query
from django.db.models import Q

from apps.catalog.models import POVersion
from .schemas import (
    POVersionSchema,
    POVersionFilterSchema,
    POVersionListResponse,
    ProgramPOVersionsResponse,
    POVersionRequestByProgram,

)
from apps.core.schemas import ListMeta
from apps.core.utils.pagination import _paginate
from ninja.errors import HttpError


router = Router()


def _apply_poversion_filter(qs, f: POVersionFilterSchema):
    """
    Applies filters and ordering from a `POVersionFilterSchema` to a `POVersion` queryset.

    This helper function centralizes the logic for filtering and sorting PO versions.
    It supports filtering by various fields such as program code, PO version code,
    status, and year. It also handles fuzzy searching and ordering.

    Args:
        qs (QuerySet): The initial `POVersion` queryset.
        f (POVersionFliterSchema): The schema containing the filter and ordering parameters.

    Returns:
        QuerySet: The filtered and ordered queryset.
    """

    # exact match
    if f.program_code:
        qs = qs.filter(program__code__iexact=f.program_code)
    if f.code:
        qs = qs.filter(code__iexact=f.code)
    if f.status:
        qs = qs.filter(status__iexact=f.status.value)
    if f.year:
        qs = qs.filter(year=f.year)

    # fuzzy match
    if f.program_name:
        qs = qs.filter(program__name__icontains=f.program_name)
    if f.query:
        q = f.query.strip()
        qs = qs.filter(
            Q(code__icontains=q)
            | Q(program__code__icontains=q)
            | Q(program__name__icontains=q)
        )

    # ordering
    order = f.order or "program__code"

    if order not in {
        "program__code",
        "-program__code",
        "code",
        "-code",
        "year",
        "-year",
        "status",
        "-status",
        "effective_from",
        "-effective_from",
    }:
        order = "program__code"

    return qs.order_by(order)


# @router.get("/", response=POVersionListResponse)
# def list_po_versions(request, filters: POVersionFliterSchema = Query(...)):
#     """
#     Lists PO versions with optional filtering, searching, and pagination.

#     This endpoint uses `_apply_poversion_filter` to handle dynamic filtering and
#     ordering based on a `POVersionFliterSchema`. It also uses `select_related`
#     to optimize database queries by pre-fetching the related `program` model.

#     Args:
#         request (HttpRequest): The incoming request.
#         filters (POVersionFliterSchema): Query parameters for filtering and pagination.

#     Returns:
#         POVersionListResponse: A dictionary containing `meta` and `items`.
#     """
#     qs = POVersion.objects.select_related("program").all()
#     qs = _apply_poversion_filter(qs, filters)
#     items, count, lim, off = _paginate(qs, filters.limit, filters.offset)
#     return {
#         "meta": ListMeta(count=count, limit=lim, offset=off),
#         "items": items,
#     }
#


@router.get("/", response=POVersionSchema)
def get_po_version(request, payload: str = Query(..., alias="Po Version Code")):
    """
    Retrieves a single PO version by its unique code.

    This endpoint fetches a `POVersion` object by its code, ensuring a case-insensitive lookup
    for robustness. It uses `get_object_or_404` to return a 404 error if the object is not found
    and `select_related` to optimize the query for the related `program`.

    Args:
        request (HttpRequest): The incoming request.
        code (str): The unique code of the PO version.

    Returns:
        POVersionSchema: The schema representation of the found PO version.
    """
    norm = payload.strip()
    obj = POVersion.objects.select_related("program").filter(code__iexact=norm).first()
    if not obj:
        raise HttpError(404, f"POVersion with code '{norm}' not found")
    
    return obj


@router.post("/program/", response=POVersionListResponse)
def get_program_po_versions(request, payload: POVersionRequestByProgram ):
    """
    Retrieves all PO versions associated with a specific program code.

    This endpoint fetches all `POVersion` objects linked to a program identified by its code.
    It performs a case-insensitive lookup for the program code and uses `select_related`
    to optimize database queries by pre-fetching the related `program` model.

    Args:
        request (HttpRequest): The incoming request.
        program_code (str): The unique code of the program.
    Returns:
        POVersionListResponse: A schema containing the program's associated PO versions.
    """
    norm = payload.program_code.strip()
    filters = payload.filter or POVersionFilterSchema()
    qs = POVersion.objects.select_related("program").filter(
        program__code__iexact=norm
    )
    if not qs.exists():
        raise HttpError(404, f"POVersion with program code '{norm}' not found")

    qs = _apply_poversion_filter(qs, filters)
    items, count, lim, off = _paginate(qs, filters.limit, filters.offset)
    return {
        "meta": ListMeta(count=count, limit=lim, offset=off),
        "items": items,
    }
