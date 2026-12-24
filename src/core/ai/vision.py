"""
AI vision check: ask a vision-capable OpenAI model about screenshots and get a typed answer.

Replaces the CrewAI crew of the original cellenium (CrewAI does not support Python 3.14).
The model answers with OpenAI structured outputs, parsed straight into VisionOutputParamsSchema.
"""

from functools import cache
from typing import Any, Optional
from openai import OpenAI
from settings import get_config
from src.core.ai.image_encoder import encode_image
from src.functions.logger import Logger
from src.schemas.vision import VisionInputParamsSchema, VisionOutputParamsSchema, VisionSchema


log = Logger(name='vision')

INSTRUCTIONS = (
    "You are a meticulous visual evidence analyst. Analyze every attached image with the user's prompt. "
    "Identify visible objects, prominent colors, names or named entities, and dates. Report only evidence "
    "supported by the images, transcribe visible text exactly, omit duplicates, and use an empty list when a "
    "category has no findings. Assign an overall confidence from 0 to 100 that reflects image quality and ambiguity."
)


class VisionNotConfigured(RuntimeError):
    """OPENAI_API_KEY is missing."""


@cache
def _client() -> OpenAI:
    key = get_config().OPENAI_API_KEY
    if key is None:
        raise VisionNotConfigured("OPENAI_API_KEY is not set; add it to .env to use the vision check")
    return OpenAI(api_key=key.get_secret_value())


def build_input(request: VisionInputParamsSchema) -> list[dict[str, Any]]:
    """One user message: the prompt followed by every image as a data URI."""
    images = [{"type": "input_image", "image_url": encode_image(image), "detail": "auto"} for image in request.images]
    return [{"role": "user", "content": [{"type": "input_text", "text": request.prompt}, *images]}]


def run_vision_agent(image: list[str], prompt: str, client: Optional[OpenAI] = None) -> VisionSchema:
    """
    Analyze screenshots with a prompt.

    :param image: file paths, raw base64, or data URIs.
    :param client: injected in tests; defaults to a client built from OPENAI_API_KEY.
    """
    request = VisionInputParamsSchema(prompt=prompt, images=image)
    response = (client or _client()).responses.parse(
        model=get_config().OPENAI_MODEL,
        instructions=INSTRUCTIONS,
        input=build_input(request),
        text_format=VisionOutputParamsSchema,
    )
    if response.output_parsed is None:
        raise RuntimeError(f"vision model returned no structured answer: {response.output_text!r}")

    result = VisionSchema(input=request, output=response.output_parsed)
    log.fire('vision answer', confidence=result.output.confidence_level, answer=result.output.human_language)
    return result
