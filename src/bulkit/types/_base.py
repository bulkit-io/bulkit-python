from __future__ import annotations

from pydantic import BaseModel, ConfigDict
from pydantic.alias_generators import to_camel


class BulkitModel(BaseModel):
    """Base for API responses, accepting wire aliases and future fields."""

    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True, extra="ignore")
