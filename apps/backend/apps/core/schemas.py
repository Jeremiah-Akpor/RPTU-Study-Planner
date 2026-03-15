# apps/core/schemas.py
from typing import List, Optional
from ninja import Schema, Field

class FilterSchema(Schema):
    # generic pagination + fuzzy query
    limit: int = 100
    offset: Optional[int] = None
    query: Optional[str] = None

    # example of aliased list filter; not used by Program, but preserved for base schema compatibility
    # category__in: Optional[List[str]] = Field(default=None, alias="categories")

# Optional: a tiny response meta wrapper if you want consistent paginated responses
class ListMeta(Schema):
    count: int
    limit: int
    offset: int
    