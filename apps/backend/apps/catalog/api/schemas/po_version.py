from ninja import ModelSchema, Schema
from pydantic import Field
from apps.catalog.models import POVersion
from typing import Optional
from enum import Enum
from apps.core.schemas import FilterSchema, ListMeta
from .program import ProgramSlimSchema


#################################################################################################
############ PO Schemas #########################################################################



class POVersionSchema(ModelSchema):
    """
    POVersionSchema is a schema class that defines the structure and validation
    rules for the POVersion model. It uses the `ModelSchema` base class to
    automatically generate fields based on the model.

    Attributes:
        program (ProgramSlimSchema): A nested schema representing the Degree program
            associated with the POVersion.
        
        Meta:
            model (POVersion): The model class associated with this schema.
            fields (str): Specifies that all fields from the model should be included.
            exclude (list): A list of fields to exclude from the schema, in this case, the "id" field.
    """
    program: ProgramSlimSchema
    class Meta:
        model = POVersion
        fields = "__all__"
        exclude = ["id"]


class POVersionFilterSchema(FilterSchema):
    """
    POVersionFliterSchema is a schema for filtering Prüfung Ordnung (PO) versions
    based on various criteria.

    Attributes:
        code (Optional[str]): The unique code of the PO version.
        program_code (Optional[str]): The code of the associated program.
        program_name (Optional[str]): The name of the associated program.
        year (Optional[int]): The year associated with the PO version.
        status (Optional[StatusEnum]): The status of the PO version, which can be 
            one of the following:
            - "active": The PO version is currently active.
            - "deprecated": The PO version is no longer in use.
            - "draft": The PO version is in draft state.
        order (Optional[str]): The field by which the results should be ordered. 
            Defaults to "program__code".
    """
    code: Optional[str] = None
    program_code: Optional[str] = None
    program_name: Optional[str] = None
    year: Optional[int] = None

    class StatusEnum(str, Enum):
        active = "active"
        deprecated = "deprecated"
        draft = "draft"

    status: Optional[StatusEnum] = None
    order: Optional[str] = "program__code"




class POVersionListResponse(Schema):
    """
    POVersionListResponse schema.

    Attributes:
        meta (ListMeta): Metadata about the list response, such as pagination details.
        items (list[POVersionSchema]): A list of purchase order version schemas.
    """
    meta: ListMeta
    items: list[POVersionSchema]

class POVersionSlimSchema(Schema):
    """
    A schema representing a slim version of a Prüfung Ordnung (PO) version.

    Attributes:
        code (str): The unique code identifying the PO version.
        year (int): The year associated with the PO version.
        program (ProgramSlimSchema): A slim representation of the associated program.

    Config:
        from_attributes (bool): Indicates that the schema can be populated from object attributes.
    """

    code: str
    year: int
    program: ProgramSlimSchema

    class Config:
        from_attributes = True


class ProgramPOVersionsResponse(Schema):
    """
    API response schema for listing all PO versions for a given program code.

    Attributes:
        program_code (str): The program code used to fetch PO versions.
        meta (ListMeta): Metadata about the list response, such as pagination details.
        items (list[POVersionSlimSchema]): The list of PO versions for the program.
    """

    program_code: str
    meta: ListMeta
    items: list[POVersionSlimSchema]

class POVersionRequestByProgram(Schema):
    program_code: str
    filter: Optional[POVersionFilterSchema] = None