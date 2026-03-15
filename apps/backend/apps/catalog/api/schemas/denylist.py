from typing import Optional, List
from ninja import ModelSchema, Schema
from apps.catalog.models import DenyList
from .module import ModuleSlimSchema
from .program import ProgramSlimSchema
from .po_version import POVersionSlimSchema


class DenyItemSchema(ModelSchema):
    denied_module: ModuleSlimSchema
    program: Optional[ProgramSlimSchema] = None
    po_version: Optional[POVersionSlimSchema] = None

    class Meta:
        model = DenyList
        fields = ["denied_module", "program", "po_version", "reason", "created_at"]


class DenyListResponse(Schema):
    items: list[DenyItemSchema]

class DenyListCheck(Schema):
    po_version_code: str
    module_code: str


class DenyCheckResponse(Schema):
    denied: bool
    scope: Optional[str] = None  # "po" | "program" | "global"
    reason: Optional[str] = None
