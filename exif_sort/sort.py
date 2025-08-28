# /usr/bin/python3
"""Sort photos and videos into a structured folder hierarchy by date and type.

This script organizes media files into an output folder according to:
- Year and French month of creation date (from EXIF or metadata)
- Media type (image or video) in the filename prefix
- Handling of duplicates by appending a letter suffix
- Special folders for unhandled types, unknown dates, and screenshots
"""
import os
from datetime import datetime
from typing import Literal

from tqdm import tqdm

from exif_sort.utils.file import change_extension
from exif_sort.utils.file import copy_file
from exif_sort.utils.file import list_files_recursively
from exif_sort.utils.logger import logger
from exif_sort.utils.media_path import MediaPath
from exif_sort.utils.metadata import get_media_datetime
from exif_sort.utils.metadata import MediaType


def save_timed_media(output_folder: str,
                     path: str,
                     dt: datetime,
                     media_type: Literal[MediaType.IMAGE, MediaType.VIDEO]) -> None:
    """Save a media file into the output folder using its timestamp and type."""
    _, ext = os.path.splitext(path)
    out_path = MediaPath.generate_unique_media_path(output_folder, dt, media_type, ext)
    copy_file(path, out_path)


def main(input_folder: str,
         output_folder: str) -> None:
    """Sort media files from an input folder into a structured output folder.

    The process:
    - Scans all files in the input folder.
    - Filters out live-video companions of HEIC images.
    - Creates a clean output folder.
    - For each file:
        * Places unhandled types into "Media-non-gérés"
        * Places screenshots into "Captures-d'écran"
        * Places files with no known datetime into "Dates-de-création-inconnues"
        * Otherwise, organizes them by year/month with timestamped filenames

    Args:
        input_folder: Path to the folder containing unsorted media files
        output_folder: Path to the destination folder (must not already exist)
    """
    assert os.path.isdir(input_folder), "Input folder does not exist"
    assert not os.path.isdir(output_folder), "Clean output folder before running"
    filepaths = list_files_recursively(input_folder, sorted=True)
    logger.info(f"Found {len(filepaths)} media files in {input_folder}")

    # Ignore live video linked to HEIC images
    filepaths = [path
                 for path in filepaths
                 if path == change_extension(path, ".HEIC")
                 or change_extension(path, ".HEIC") not in filepaths]
    logger.info(f"After filtering out HEIC live videos, there remains {len(filepaths)} media files")

    # Copy files to the output folder
    os.makedirs(output_folder, exist_ok=False)
    unhandled_media_type_output_folder = os.path.join(output_folder, "Media-non-gérés")
    unknown_datetime_output_folder = os.path.join(output_folder, "Dates-de-création-inconnues")
    screenshots_output_folder = os.path.join(output_folder, "Captures-d'écran")
    for filepath in tqdm(filepaths, desc="Sort Media", unit="file"):
        media_type, dt = get_media_datetime(filepath)
        if media_type is MediaType.UNKOWN:
            copy_file(filepath, os.path.join(unhandled_media_type_output_folder, os.path.basename(filepath)))
        elif "screenshot" in os.path.basename(filepath).lower():
            copy_file(filepath, os.path.join(screenshots_output_folder, os.path.basename(filepath)))
        elif dt is None:
            copy_file(filepath, os.path.join(unknown_datetime_output_folder, os.path.basename(filepath)))
        else:
            save_timed_media(output_folder, filepath, dt, media_type)


if __name__ == "__main__":
    main("data/input", "data/tmp")
