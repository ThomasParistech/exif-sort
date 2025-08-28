# /usr/bin/python3
"""Media Metadata."""
import os
from datetime import datetime
from enum import auto
from enum import Enum
from zoneinfo import ZoneInfo

import exifread
import ffmpeg

PARIS_TZ = ZoneInfo("Europe/Paris")

IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".heic"}
VIDEO_EXTS = {".mov", ".mp4", ".avi"}


class MediaType(Enum):
    """Type of media file."""
    IMAGE = auto()
    VIDEO = auto()
    UNKOWN = auto()


def get_video_datetime(path: str) -> datetime | None:
    """Extract creation time from video metadata."""
    _, ext = os.path.splitext(path)
    assert ext.lower() in VIDEO_EXTS, "File is not a video"

    try:
        probe = ffmpeg.probe(path)
        creation_time = probe['format']['tags'].get('creation_time')
        if creation_time:
            dt_utc = datetime.fromisoformat(creation_time.replace("Z", "+00:00"))
            return dt_utc.astimezone(PARIS_TZ)
        return None
    except ffmpeg.Error:
        return None


def get_image_datetime(path: str) -> datetime | None:
    """Extract EXIF DateTimeOriginal from an image. Return None if not found."""
    _, ext = os.path.splitext(path)
    assert ext.lower() in IMAGE_EXTS, "File is not an image"

    try:
        with open(path, "rb") as f:
            tags = exifread.process_file(f, stop_tag="EXIF DateTimeOriginal")
            date_tag = tags.get("EXIF DateTimeOriginal")
            if date_tag:
                dt_naive = datetime.strptime(str(date_tag), "%Y:%m:%d %H:%M:%S")
                # EXIF times are usually local; assume Paris
                return dt_naive.replace(tzinfo=PARIS_TZ)
    except Exception:
        pass
    return None


def get_media_datetime(path: str) -> tuple[MediaType, datetime | None]:
    """Get the datetime metadata from a media file."""
    _, ext = os.path.splitext(path)
    ext = ext.lower()

    if ext in IMAGE_EXTS:
        return MediaType.IMAGE, get_image_datetime(path)
    if ext in VIDEO_EXTS:
        return MediaType.VIDEO, get_video_datetime(path)

    return MediaType.UNKOWN, None
