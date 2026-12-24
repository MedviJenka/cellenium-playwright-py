from typing import Annotated
from pydantic import BaseModel, ConfigDict, Field, StringConstraints


ImageRef = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class VisionInputParamsSchema(BaseModel):
    """What was asked: the prompt and the images (file paths, raw base64, or data URIs)."""
    model_config = ConfigDict(extra="forbid")
    prompt: str            = Field(..., min_length=1, description="What to analyze in the images.")
    images: list[ImageRef] = Field(..., min_length=1, description="Screenshots to analyze, in order.")


class ColorFinding(BaseModel):
    """A visible color."""
    model_config = ConfigDict(extra="forbid")
    name: str = Field(..., description="Common name of the visible color.")


class VisionOutputParamsSchema(BaseModel):
    """
    Structured, evidence-grounded observations returned by the model.

    This is sent to OpenAI as the structured-output schema, so it only uses constraints
    that structured outputs accept (numeric minimum/maximum, array maxItems) and has no defaults.
    """
    model_config = ConfigDict(extra="forbid")
    human_language:   str                = Field(..., description="Plain-language description of what is visible.")
    confidence_level: float              = Field(..., ge=0, le=100, description="Overall confidence in the findings, from 0 to 100.")
    items_found:      list[str]          = Field(..., max_length=100, description="Distinct visible objects or items, as short noun phrases.")
    colors:           list[ColorFinding] = Field(..., max_length=50, description="Colors visibly present in the image.")
    names:            list[str]          = Field(..., max_length=100, description="Names or named entities transcribed exactly as visible.")
    dates:            list[str]          = Field(..., max_length=100, description="Dates transcribed exactly as visible, unformatted.")


class VisionSchema(BaseModel):
    input:  VisionInputParamsSchema  = Field(...)
    output: VisionOutputParamsSchema = Field(...)
