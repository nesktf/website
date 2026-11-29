import os
from datetime import datetime, timezone


def format_date(timestamp: int) -> str:
    return datetime.fromtimestamp(timestamp, tz=timezone.utc).strftime("%Y/%m/%d")


def is_image_file(path: str) -> bool:
    IMAGE_EXTS = {".avif", ".gif", ".jpeg", ".jpg", ".png", ".svg", ".webp"}
    return os.path.splitext(path)[1].lower() in IMAGE_EXTS
