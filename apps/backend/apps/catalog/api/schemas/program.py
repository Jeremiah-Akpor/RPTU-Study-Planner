from ninja import ModelSchema, Schema
from apps.catalog.models import *
from typing import Optional
from apps.core.schemas import FilterSchema, ListMeta

#################################################################################################
############ Program Schemas ####################################################################


class ProgramSchema(ModelSchema):
    """
    Schema for the `Program` model.

    This schema is used for serializing and validating data for the `Program` model.
    It includes all fields from the model except for the database `id`.

    Attributes:
        code (str): The unique code of the program.
        name (str): The name of the program.
        created_at (datetime): The timestamp for when the program was created.
        updated_at (datetime): The timestamp for the last update to the program.
    """
    class Meta:
        model = Program
        fields = "__all__"
        exclude = ["id"]


# Inherit your generic filter; add Program-specific filters
class ProgramFilterSchema(FilterSchema):
    """
    Schema for filtering `Program` objects.

    This schema extends a generic `FilterSchema` and adds specific filtering
    options for the `Program` model, such as exact and fuzzy matches,
    and a custom sorting order.

    Attributes:
        code_exact (str, optional): Filters for an exact match on the program code.
        name (str, optional): Filters for a fuzzy match (case-insensitive containment) on the program name.
        order (str, optional): Specifies the field to order the results by. Defaults to "code".
        code_startswith (str, optional): Filters for codes that start with a given string.
    """
    code_exact: Optional[str] = None  # exact
    name: Optional[str] = None  # fuzzy (icontains)
    order: Optional[str] = "code"  # "code" or "-code"
    code_startswith: Optional[str] = None  # startswith


class ProgramListResponse(Schema):
    """
    Schema for the API response when listing `Program` objects.

    This schema structures the response to include both metadata about the list
    (e.g., total count, pagination info) and the list of program items themselves.

    Attributes:
        meta (ListMeta): Metadata related to the list response.
        items (list[ProgramSchema]): A list of `ProgramSchema` objects.
    """
    meta: ListMeta
    items: list[ProgramSchema]


class ProgramSlimSchema(Schema):
    """
    A slim schema for the `Program` model, used for related object representation.

    This schema includes only essential fields, making it suitable for situations
    where a full program representation is not needed (e.g., as a related field
    in another schema).

    Attributes:
        code (str): The unique code of the program.
        name (str, optional): The name of the program.
    """
    code: str
    name: Optional[str] = None

    class Config:
        from_attributes = True