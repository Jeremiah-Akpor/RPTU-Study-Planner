from apps.rules.models import PoRuleSet
from apps.catalog.models import POVersion
from typing import Optional
from .po_version import _get_active_po_version

#-----------------------------
# Logging setup
#-----------------------------
import logging
from time import perf_counter
logger = logging.getLogger(__name__) 
#-----------------------------

def _get_active_ruleset(
    po_code: Optional[str] = None,
    po_version: Optional[POVersion] = None,
) -> Optional[PoRuleSet]:
    po_code = (po_code or "").strip()

    logger.debug(
        "_get_active_ruleset: start po_code=%s po_version_provided=%s",
        po_code,
        bool(po_version),
    )

    if not po_version:
        po_version = _get_active_po_version(po_code=po_code)

    if not po_version:
        logger.debug(
            "_get_active_ruleset: no active PO version po_code=%s",
            po_code,
        )
        return None

    qs = PoRuleSet.objects.filter(po_version=po_version, status="active")

    # fallback: newest active ruleset
    ruleset = qs.order_by("-id").first()

    if ruleset:
        logger.debug(
            "_get_active_ruleset: ruleset resolved po_code=%s ruleset_id=%s",
            po_code,
            ruleset.id,
        )
    else:
        logger.debug(
            "_get_active_ruleset: no active ruleset found po_code=%s",
            po_code,
        )

    return ruleset

__all__ = [ "_get_active_ruleset"]