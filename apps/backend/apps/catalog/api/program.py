from ninja import Router, Query
from django.db.models import Q
from django.shortcuts import get_object_or_404
from apps.catalog.models import Program
from apps.core.utils.pagination import _paginate
from .schemas.program import *
from apps.core.schemas import ListMeta
from ninja.errors import HttpError

router = Router()


def _apply_program_filters(qs, f: ProgramFilterSchema):
    """
    Applies filters and ordering from a `ProgramFilterSchema` to a `Program` queryset.

    This helper function centralizes the filtering logic, making the API endpoint
    cleaner and more readable. It supports exact, starts-with, and fuzzy searches,
    as well as sorting.

    Args:
        qs (QuerySet): The initial `Program` queryset.
        f (ProgramFilterSchema): The schema containing the filter and ordering parameters.

    Returns:
        QuerySet: The filtered and ordered queryset.
    """
    # exact first (most restrictive)
    if f.code_exact:
        qs = qs.filter(code__iexact=f.code_exact.strip())
    if f.code_startswith:
        qs = qs.filter(code__istartswith=f.code_startswith.strip())

    # fuzzy / query
    if f.name:
        qs = qs.filter(name__icontains=f.name.strip())
    if f.query:
        q = f.query.strip()
        qs = qs.filter(Q(code__icontains=q) | Q(name__icontains=q))

    # ordering
    order = f.order or "code"
    if order not in {"code", "-code", "name", "-name", "created_at", "-created_at"}:
        order = "code"
    return qs.order_by(order)


@router.get("/", response=ProgramListResponse)
def list_programs(request, filters: ProgramFilterSchema = Query(...)):
    """
    Lists programs with optional filtering, searching, and pagination.

    This endpoint uses a `ProgramFilterSchema` to apply dynamic filters
    and ordering to the `Program` queryset. It returns a paginated list
    of programs along with metadata.

    Args:
        request (HttpRequest): The incoming request.
        filters (ProgramFilterSchema): Query parameters for filtering and pagination.

    Returns:
        ProgramListResponse: A dictionary containing `meta` and `items`.
    """
    qs = Program.objects.all()
    qs = _apply_program_filters(qs, filters)
    items, count, lim, off = _paginate(qs, filters.limit, filters.offset)
    return {
        "meta": ListMeta(count=count, limit=lim, offset=off),
        "items": items,
    }


@router.get("/code/", response=ProgramSchema)
def get_program(request, payload: str = Query(..., alias="Program Code")):
    """
    Retrieves a single program by its unique code.

    This endpoint fetches a `Program` object. It uses `get_object_or_404` to
    return a 404 error if the program is not found, and the lookup is case-insensitive
    to ensure robustness.

    Args:
        request (HttpRequest): The incoming request.
        code (str): The unique code of the program.

    Returns:
        ProgramSchema: The schema representation of the found program.
    """
    # normalize case/spaces for robustness; your DB keeps `code` unique
    norm = payload.strip()
    obj = Program.objects.filter(code__iexact=norm).first()
    if not obj:
        raise HttpError(404, f"Program with code '{norm}' not found")
    return obj