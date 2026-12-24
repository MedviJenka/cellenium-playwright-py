import io
import base64
from pathlib import Path
from PIL import Image


MAX_IMAGE_RESOLUTION = 2048


def _pil_to_jpeg_b64(img: Image.Image) -> str:
    if img.mode in ("RGBA", "LA", "P"):
        img = img.convert("RGB")
    if max(img.size) > MAX_IMAGE_RESOLUTION:
        img.thumbnail((MAX_IMAGE_RESOLUTION, MAX_IMAGE_RESOLUTION), Image.LANCZOS)
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=95, subsampling=0)
    return f"data:image/jpeg;base64,{base64.b64encode(buf.getvalue()).decode()}"


def encode_image(path_or_b64: str) -> str:
    """
    Encode an image as a JPEG data URI no larger than MAX_IMAGE_RESOLUTION on its long side.

    Accepts a file path, raw base64, or a data URI.
    """
    if path_or_b64.startswith("data:image/"):
        raw = base64.b64decode(path_or_b64.split(",", 1)[1])
    elif Path(path_or_b64).is_file():
        try:
            with Image.open(path_or_b64) as img:
                return _pil_to_jpeg_b64(img)
        except Exception as e:
            raise ValueError(f"Cannot open image '{path_or_b64}': {e}") from e
    else:
        try:
            raw = base64.b64decode(path_or_b64, validate=True)
        except ValueError as e:
            raise ValueError(f"Image not found and not base64: {path_or_b64[:80]!r}") from e

    try:
        with Image.open(io.BytesIO(raw)) as img:
            return _pil_to_jpeg_b64(img)
    except Exception as e:
        raise ValueError(f"Failed to process image data: {e}") from e
