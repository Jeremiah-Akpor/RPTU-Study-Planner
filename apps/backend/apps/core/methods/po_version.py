from apps.catalog.models import POVersion, Program
from typing import Optional

#-----------------------------
# Logging setup
#-----------------------------
import logging
from time import perf_counter
logger = logging.getLogger(__name__) 
#-----------------------------



def _get_active_po_version(po_code: str, program_code: Optional[str] = None) -> Optional[POVersion]:
    po_code = (po_code or "").strip()
    

    logger.info(
        "_get_active_po_version: lookup start po_code=%s program_code=%s",
        po_code,
        program_code,
    )

    try:
        if program_code:
            program_code = program_code.strip() 
            program = Program.objects.get(code=program_code)
            po = POVersion.objects.get(code=po_code, status="active", program=program)
            logger.info(
                "_get_active_po_version: active PO found po_code=%s po_id=%s for program_code=%s",
                po_code,
                po.id,
                program_code,
            )
            return po
            
        po = POVersion.objects.get(code=po_code, status="active")
        logger.info(
            "_get_active_po_version: active PO found po_code=%s po_id=%s",
            po_code,
            po.id,
        )
        return po
    except POVersion.DoesNotExist:
        logger.info(
            "_get_active_po_version: no active PO found po_code=%s",
            po_code,
        )
        return None
    
    
__all__ = [ "_get_active_po_version"]