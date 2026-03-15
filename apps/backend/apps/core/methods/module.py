from apps.catalog.models import Module, ModuleBucket
from typing import Optional, Dict, Any

#-----------------------------
# Logging setup
#-----------------------------
import logging
from time import perf_counter
logger = logging.getLogger(__name__) 
#-----------------------------



def get_module_by_code(code: str) -> Optional[Module]:
    """
    Retrieve a Module instance by its code.
    """
    code = (code or "").strip()

    logger.info(
        "get_module_by_code: lookup start code=%s",
        code,
    )

    try:
        module = Module.objects.get(code=code)
        logger.info(
            "get_module_by_code: module found code=%s module_id=%s",
            code,
            module.id,
        )
        return module
    except Module.DoesNotExist:
        logger.info(
            "get_module_by_code: module not found code=%s",
            code,
        )
        return None

def get_module_bucket(code: str) -> Dict[str, Any] | None:
    """
    Retrieve the bucket key for a Module by its code.
    """
    module = get_module_by_code(code)
    if not module:
        logger.info(
            "get_module_bucket: cannot get bucket, module not found code=%s", 
            code,
        )
        return None

    module_bucket = ModuleBucket.objects.filter(module=module).first()
    if not module_bucket:
        logger.info(
            "get_module_bucket: bucket not found for module code=%s",
            code,
        )
        return None

    logger.info(
        "get_module_bucket: bucket found for module code=%s bucket_key=%s",
        code,
        module_bucket.bucket.key,
    )
    
    return {
        "key": module_bucket.bucket.key,
        "bucket": module_bucket.bucket,
    }