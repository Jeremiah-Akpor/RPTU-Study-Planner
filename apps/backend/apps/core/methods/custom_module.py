from apps.catalog.models import Module
from typing import Optional
from apps.student.models import CustomModule

#-----------------------------
# Logging setup
#-----------------------------
import logging
from time import perf_counter
logger = logging.getLogger(__name__) 
#-----------------------------



def get_custom_module_by_code(code: str, student_code: str) -> Optional[Module]:
    """
    Retrieve a Module instance by its code.
    """
    code = (code or "").strip()

    logger.info(
        "get_custom_module_by_code: lookup start code=%s",
        code,
    )

    try:
        module = CustomModule.objects.get(student=student_code, code=code)
        logger.info(
            "get_module_by_code: module found code=%s module_id=%s",
            code,
            module.id,
        )
        return module
    except CustomModule.DoesNotExist:
        logger.info(
            "get_custom_module_by_code: module not found code=%s",
            code,
        )
        return None