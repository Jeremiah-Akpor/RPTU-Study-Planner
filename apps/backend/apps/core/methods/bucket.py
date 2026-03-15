from apps.catalog.models import Bucket, PoBucket, POVersion
from typing import Dict, Any

# -----------------------------
# Logging setup
# -----------------------------
import logging
from time import perf_counter

logger = logging.getLogger(__name__)
# -----------------------------


def get_parent_bucket(po_version_code: str, bucket_key: str) -> Dict[str, Any] | None:
    po_version = POVersion.objects.filter(code=po_version_code).first()
    if not po_version:
        logger.warning(
            "get_parent_bucket: POVersion not found po_version_code=%s", po_version_code
        )
        return None
    parent_bucket = (
        PoBucket.objects.filter(po_version=po_version, bucket__key=bucket_key)
        .values("parent__bucket")
        .first()
    )
    if not parent_bucket:
        logger.info(
            "get_parent_bucket: Parent bucket not found po_version_code=%s bucket_key=%s",
            po_version_code,  bucket_key
        )
        return None
    parent_bucket = parent_bucket["parent__bucket"]
    Bucket_obj = Bucket.objects.filter(id=parent_bucket).first()
    if not Bucket_obj:
        logger.warning(
            "get_parent_bucket: Bucket object not found for key=%s", parent_bucket
        )
        return None
    res = {
        "key": Bucket_obj.key,
        "bucket": Bucket_obj,
    }
    
    return res