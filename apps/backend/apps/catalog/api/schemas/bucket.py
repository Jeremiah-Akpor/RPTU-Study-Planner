from __future__ import annotations
from apps.core.schemas import FilterSchema, ListMeta
from datetime import datetime
from typing import Optional, List

from ninja import Schema

from apps.catalog.models import PoBucket, ModuleBucket
from .module import ModuleSlimSchema
from .program import ProgramSlimSchema


class ParentBucketSlimSchema(Schema):
    key: str
    name_de: Optional[str] = None
    name_en: Optional[str] = None

    class Config:
        from_attributes = True


class BucketSchema(Schema):
    """PO-specific bucket representation (PoBucket + global bucket fields)."""

    key: str
    name_de: str
    name_en: str

    description_de: Optional[str] = None
    description_en: Optional[str] = None


    program: ProgramSlimSchema
    parent_bucket: Optional[ParentBucketSlimSchema] = None

    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True

    @staticmethod
    def resolve_key(obj: PoBucket) -> str:
        return obj.bucket.key

    @staticmethod
    def resolve_name_de(obj: PoBucket) -> str:
        return obj.bucket.name_de

    @staticmethod
    def resolve_name_en(obj: PoBucket) -> str:
        return obj.bucket.name_en

    @staticmethod
    def resolve_description_de(obj: PoBucket) -> Optional[str]:
        return obj.bucket.description_de or None

    @staticmethod
    def resolve_description_en(obj: PoBucket) -> Optional[str]:
        return obj.bucket.description_en or None

    @staticmethod
    def resolve_program(obj: PoBucket):
        # Return the model; Ninja/Pydantic will serialize via ProgramSlimSchema
        return obj.bucket.program

    @staticmethod
    def resolve_parent_bucket(obj: PoBucket) -> Optional[ParentBucketSlimSchema]:
        if not obj.parent_id:
            return None
        return obj.parent.bucket  # serialized into ParentBucketSlimSchema


class BucketWithModulesSchema(Schema):
    key: str
    name_de: str
    name_en: str

    description_de: Optional[str] = None
    description_en: Optional[str] = None

    program: ProgramSlimSchema
    parent_bucket: Optional[ParentBucketSlimSchema] = None

    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    modules: List[ModuleSlimSchema] = []

    class Config:
        from_attributes = True
        
class BucketListResponse(Schema): 
    """ Schema for the API response when listing Bucket objects. This schema structures 
    the response to include both metadata about the list and the list of bucket items 
    themselves. Attributes: meta (ListMeta): Metadata related to the list response. 
    items (list[BucketSchema]): A list of BucketSchema objects. """ 
    meta: ListMeta 
    items: list[BucketSchema]


class BucketFilterSchema(FilterSchema):
    """
    Schema for filtering `Bucket` objects.

    This schema extends a generic `FilterSchema` and adds specific filtering
    options for the `Bucket` model, allowing for filtering by related PO version,
    exact key, and names, as well as a custom sorting order.

    Attributes:
        po_version_code (str, optional): Filters buckets by the code of their associated PO version.
        key_exact (str, optional): Filters for an exact match on the bucket key.
        name_de (str, optional): Filters for a fuzzy match on the German name.
        name_en (str, optional): Filters for a fuzzy match on the English name.
        order (str, optional): Specifies the field to order the results by. Defaults to "name_de".
    """

    po_version_code: Optional[str] = None
    key_exact: Optional[str] = None
    name_de: Optional[str] = None
    name_en: Optional[str] = None
    order: Optional[str] = "bucket__name_de"

class BucketRequest(Schema):
    po_version_code: str
    filter : Optional[BucketFilterSchema] = None

class BucketModuleRequest(Schema):
    po_version_code: str
    bucket_key: str

__all__ = [
    "BucketSchema",
    "BucketFilterSchema",
    "BucketWithModulesSchema",
    "BucketListResponse",
]
