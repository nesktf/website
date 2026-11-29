import os
from datetime import datetime, timezone
from email.utils import format_datetime


def format_date(timestamp: int) -> str:
    return datetime.fromtimestamp(timestamp, tz=timezone.utc).strftime("%Y/%m/%d")


def format_atom_date(timestamp: int) -> str:
    return format_datetime(
        datetime.fromtimestamp(timestamp, tz=timezone.utc), usegmt=True
    )


def is_image_file(path: str) -> bool:
    IMAGE_EXTS = {".avif", ".gif", ".jpeg", ".jpg", ".png", ".svg", ".webp"}
    return os.path.splitext(path)[1].lower() in IMAGE_EXTS
