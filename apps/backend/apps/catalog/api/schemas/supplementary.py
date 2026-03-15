from typing import List, Optional

from ninja import Schema

from ninja import Schema

from .module import ModuleSlimSchema


class SupplementaryOptionsRequest(Schema):
    po_version_code: str
    specialization_code: str


class SupplementaryBucketSchema(Schema):
    key: str
    name_de: Optional[str] = None
    name_en: Optional[str] = None

    class Config:
        from_attributes = True


class SupplementarySpecializationSchema(Schema):
    key: str
    name_de: Optional[str] = None
    name_en: Optional[str] = None

    class Config:
        from_attributes = True


class SupplementaryModuleSchema(ModuleSlimSchema):
    bucket_key: Optional[str] = None
    specialization_keys: List[str] = []


class SupplementaryOptionsResponse(Schema):
    po_version_code: str
    specialization_code: str
    supplementary_bucket_key: Optional[str] = None
    specializations: List[SupplementarySpecializationSchema] = []
    buckets: List[SupplementaryBucketSchema] = []
    modules: List[SupplementaryModuleSchema] = []
