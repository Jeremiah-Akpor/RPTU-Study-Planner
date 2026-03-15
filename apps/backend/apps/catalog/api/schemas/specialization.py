from datetime import datetime
from typing import Optional, List

from ninja import Schema

from .program import ProgramSlimSchema
from .module import ModuleSlimSchema
from apps.core.schemas import ListMeta, FilterSchema


class SpecializationSlimSchema(Schema):
    key: str
    name_de: str
    name_en: str
    description_de: Optional[str] = None
    description_en: Optional[str] = None
    specialization_coordinator: Optional[str] = None
    career_opportunities: Optional[str] = None
    program: ProgramSlimSchema
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class SpecializationWithModulesSchema(Schema):
    key: str
    name_de: str
    name_en: str
    description_de: Optional[str] = None
    description_en: Optional[str] = None
    specialization_coordinator: Optional[str] = None
    career_opportunities: Optional[str] = None
    program: ProgramSlimSchema
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True
    modules: List[ModuleSlimSchema] = []


class SpecializationListResponse(Schema):
    meta: ListMeta
    items: list[SpecializationSlimSchema]


class SpecializationFilterSchema(FilterSchema):
    po_version_code: Optional[str] = None
    key_exact: Optional[str] = None
    name_de: Optional[str] = None
    name_en: Optional[str] = None
    order: Optional[str] = "key"

class SpecializationRequest(Schema):
    po_version_code: str
    filter : Optional[SpecializationFilterSchema] = None

class SpecializationCodeRequest(Schema):
    specialization_code: str

__all__ = [
    "SpecializationSlimSchema",
    "SpecializationWithModulesSchema",
    "SpecializationListResponse",
    "SpecializationFilterSchema",
]