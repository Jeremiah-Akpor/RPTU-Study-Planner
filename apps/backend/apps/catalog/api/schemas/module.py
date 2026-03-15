from ninja import ModelSchema, Schema
from typing import Optional
from enum import Enum
from apps.catalog.models import Module
from apps.core.schemas import FilterSchema, ListMeta
from datetime import datetime


class ModuleSchema(ModelSchema):
    code: Optional[str] = None
    name_de: Optional[str] = None
    name_en: Optional[str] = None
    credit_points: Optional[int] = None
    area: Optional[str] = None
    type: Optional[str] = None
    offered_in: Optional[str] = None
    language: Optional[str] = None
    status: Optional[str] = None
    active_from: Optional[datetime] = None
    active_to: Optional[datetime] = None
    exams_mode: Optional[str] = None
    url: Optional[str] = None
    workload: Optional[str] = None

    class Meta:
        model = Module
        fields = "__all__"
        exclude = ["id", "created_at", "updated_at"]


class ModuleSlimSchema(ModelSchema):
    code: Optional[str] = None
    name_de: Optional[str] = None
    name_en: Optional[str] = None
    credit_points: Optional[int] = None
    url: Optional[str] = None
    workload: Optional[str] = None
    offered_in: Optional[str] = None

    class Meta:
        model = Module
        fields = [
            "code",
            "name_de",
            "name_en",
            "credit_points",
            "url",
            "workload",
            "offered_in",
        ]


class ModuleListResponse(Schema):  # <-- Schema, not ModelSchema
    meta: ListMeta
    items: list[ModuleSchema]


class ModuleFilterSchema(FilterSchema):
    code_exact: Optional[str] = None
    code_startswith: Optional[str] = None
    name: Optional[str] = None
    credit_points: Optional[int] = None
    order: Optional[str] = "name_de"

    class OfferedIn(str, Enum):
        WS = "WS"
        SS = "SS"
        BOTH = "WS/SS"

    offered_in: Optional[OfferedIn] = None

    class ModuleType(str, Enum):
        VORLESUNG = "VORLESUNG"
        PROJEKT = "PROJEKT"
        SEMINAR = "SEMINAR"
        THESIS = "THESIS"
        PRAKTIKUM = "PRAKTIKUM"
        SONSTIGES = "SONSTIGES"

    module_type: Optional[ModuleType] = None

    class Area(str, Enum):
        CORE = "CORE"
        VERT = "VERT"
        ERG = "ERG"
        THESIS = "THESIS"

    area: Optional[Area] = None

    class Status(str, Enum):
        active = "active"
        deprecated = "deprecated"
        hidden = "hidden"

    status: Optional[Status] = None

    class Language(str, Enum):
        DE = "DE"
        EN = "EN"
        BOTH = "DE/EN"

    language: Optional[Language] = None


class ModuleRequest(Schema):
    po_version_code: str
    filter: Optional[ModuleFilterSchema] = None
