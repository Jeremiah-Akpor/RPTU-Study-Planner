# apps/catalog/api/denylist.py
from ninja import Router, Query
from django.db.models import Q
from ninja.errors import HttpError

from apps.catalog.models import DenyList, POVersion
from django.shortcuts import get_object_or_404

from .schemas import (
    DenyListResponse,
    DenyCheckResponse,
    DenyListCheck,
)

router = Router()

@router.get("/po/", response=DenyListResponse)
def list_denylist(request, payload: str = Query(..., alias="po_version_code")):
    """
    Return denylist entries for a given PO code:
    - PO-specific entries for that PO version
    - PLUS program-wide entries for the PO's program (po_version is NULL)
    """
    po_version_code = payload
    po = POVersion.objects.select_related("program").filter(
        code__iexact=po_version_code.strip(),
    ).first()
    if not po:
        raise HttpError(404, f"POVersion not found for code='{po_version_code}'")

    qs = (
        DenyList.objects.select_related("denied_module", "program", "po_version")
        .filter(
            Q(po_version=po)  # PO-specific
            | Q(program=po.program, po_version__isnull=True)  # program-wide
        )
        .order_by("denied_module__code")
    )

    return {"items": list(qs)}


@router.post("/check/", response=DenyCheckResponse)
def check_deny(request, payload: DenyListCheck):
    mcode = payload.module_code.strip()
    po_code = payload.po_version_code.strip()

    po = POVersion.objects.select_related("program").filter(code__iexact=po_code).first()
    if not po:
        raise HttpError(404, f"POVersion not found for code='{po_code}'")

    qs = (
        DenyList.objects
        .select_related("denied_module", "program", "po_version")
        .filter(
            denied_module__code__iexact=mcode,
            program=po.program,
        )
    )

    entry = qs.filter(po_version=po).first()
    if entry:
        return DenyCheckResponse(denied=True, scope="po", reason=entry.reason)

    entry = qs.filter(po_version__isnull=True).first()
    if entry:
        return DenyCheckResponse(denied=True, scope="program", reason=entry.reason)

    return DenyCheckResponse(denied=False)

