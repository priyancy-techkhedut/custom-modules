import base64
import logging
import os
import subprocess
import tempfile
from io import BytesIO

from PIL import Image, UnidentifiedImageError

_logger = logging.getLogger(__name__)


def optimize_binary_image_to_webp(image_field):
    """Optimize binary image to webp"""
    if not image_field:
        return None

    # Normalize
    if isinstance(image_field, str):
        image_field = image_field.encode()

    # Decode base64 safely
    try:
        image_bytes = base64.b64decode(image_field, validate=True)
    except Exception:
        image_bytes = image_field

    # Detect format
    try:
        img = Image.open(BytesIO(image_bytes))
        img.load()
    except UnidentifiedImageError:
        return None

    if img.format == "WEBP":
        return image_field

    # Temp input
    suffix = f".{img.format.lower()}"
    with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as inp:
        inp.write(image_bytes)
        inp_path = inp.name

    out_path = inp_path.rsplit(".", 1)[0] + ".webp"

    try:
        subprocess.run(
            ["cwebp", inp_path, "-q", "85", "-m", "6", "-o", out_path],
            check=True
        )

        with open(out_path, "rb") as f:
            webp_data = f.read()

        # Verify WebP by header
        if not (webp_data[:4] == b"RIFF" and webp_data[8:12] == b"WEBP"):
            raise Exception("Invalid WebP output")

        return base64.b64encode(webp_data)

    except Exception as e:
        _logger.warning("❌ Optimization failed:", e)
        return None

    finally:
        if os.path.exists(inp_path):
            os.remove(inp_path)
        if os.path.exists(out_path):
            os.remove(out_path)