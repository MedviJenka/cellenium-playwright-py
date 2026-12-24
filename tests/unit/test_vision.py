import base64
import io
from pathlib import Path
from types import SimpleNamespace
import pytest
from PIL import Image
from src.core.ai import vision
from src.core.ai.image_encoder import MAX_IMAGE_RESOLUTION, encode_image
from src.schemas.vision import VisionOutputParamsSchema, VisionSchema
from tests.unit.conftest import ConfigFactory


ANSWER = VisionOutputParamsSchema(
    human_language="An orders table",
    confidence_level=93,
    items_found=["table"],
    colors=[{"name": "blue"}],
    names=["Ada Lovelace"],
    dates=["2026-12-01"],
)


def decode(data_uri: str) -> Image.Image:
    header, payload = data_uri.split(",", 1)
    assert header == "data:image/jpeg;base64"
    return Image.open(io.BytesIO(base64.b64decode(payload)))


@pytest.fixture
def screenshot(tmp_path: Path) -> Path:
    path = tmp_path / "shot.png"
    Image.new("RGBA", (4000, 1000), (37, 99, 235, 255)).save(path)
    return path


class TestEncodeImage:

    def test_large_png_becomes_bounded_jpeg(self, screenshot: Path) -> None:
        image = decode(encode_image(str(screenshot)))

        assert image.format == "JPEG"
        assert max(image.size) == MAX_IMAGE_RESOLUTION
        assert image.size == (2048, 512)

    def test_accepts_raw_base64_and_data_uri(self, screenshot: Path) -> None:
        raw = base64.b64encode(screenshot.read_bytes()).decode()

        assert decode(encode_image(raw)).format == "JPEG"
        assert decode(encode_image(f"data:image/png;base64,{raw}")).format == "JPEG"

    def test_rejects_missing_file_that_is_not_base64(self) -> None:
        with pytest.raises(ValueError, match="not base64"):
            encode_image("no/such/file.png")


class FakeResponses:
    def __init__(self, parsed: VisionOutputParamsSchema | None) -> None:
        self.parsed = parsed
        self.kwargs: dict = {}

    def parse(self, **kwargs: object) -> SimpleNamespace:
        self.kwargs = kwargs
        return SimpleNamespace(output_parsed=self.parsed, output_text="refused")


class TestRunVisionAgent:

    def test_sends_prompt_and_images_and_returns_typed_result(self, make_config: ConfigFactory, screenshot: Path) -> None:
        make_config(OPENAI_MODEL="openai/gpt-test")
        responses = FakeResponses(ANSWER)

        client = SimpleNamespace(responses=responses)

        result = vision.run_vision_agent(image=[str(screenshot)], prompt="what is displayed?", client=client)

        assert isinstance(result, VisionSchema)
        assert result.output == ANSWER
        assert result.input.prompt == "what is displayed?"
        assert responses.kwargs["model"] == "gpt-test"
        assert responses.kwargs["text_format"] is VisionOutputParamsSchema
        [message] = responses.kwargs["input"]
        text, image = message["content"]
        assert text == {"type": "input_text", "text": "what is displayed?"}
        assert image["type"] == "input_image"
        assert image["image_url"].startswith("data:image/jpeg;base64,")

    def test_missing_structured_answer_is_an_error(self, make_config: ConfigFactory, screenshot: Path) -> None:
        make_config()

        with pytest.raises(RuntimeError, match="no structured answer"):
            vision.run_vision_agent(image=[str(screenshot)], prompt="?", client=SimpleNamespace(responses=FakeResponses(None)))

    def test_needs_at_least_one_image(self, make_config: ConfigFactory) -> None:
        make_config()

        with pytest.raises(ValueError, match="at least 1 item"):
            vision.run_vision_agent(image=[], prompt="?", client=SimpleNamespace(responses=FakeResponses(ANSWER)))

    def test_without_api_key_explains_how_to_configure(self, make_config: ConfigFactory, screenshot: Path) -> None:
        make_config(OPENAI_API_KEY=None)

        with pytest.raises(vision.VisionNotConfigured, match="OPENAI_API_KEY"):
            vision.run_vision_agent(image=[str(screenshot)], prompt="?")


def test_output_schema_bounds_confidence() -> None:
    with pytest.raises(ValueError):
        VisionOutputParamsSchema(**{**ANSWER.model_dump(), "confidence_level": 101})
