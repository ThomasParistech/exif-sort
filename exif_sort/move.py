# /usr/bin/python3
"""Move pictures from one source folder to a new one (possibly on an external drive)."""
import os
import uuid
from collections import defaultdict
from dataclasses import dataclass
from uuid import UUID

import imagehash
from imagehash import ImageHash
from PIL import Image
from tqdm import tqdm

from exif_sort.utils.file import copy_file
from exif_sort.utils.file import list_files_recursively
from exif_sort.utils.logger import logger
from exif_sort.utils.media_path import MediaPath
from exif_sort.utils.metadata import MediaType


def get_paths_by_base_recursively(folder: str) -> dict[str, list[MediaPath]]:
    """Get all media paths inside a folder, grouped by their base name."""
    paths_by_base: dict[str, list[MediaPath]] = defaultdict(list)
    for path in list_files_recursively(folder, sorted=True):
        media_path = MediaPath.from_path(path)
        paths_by_base[media_path.base].append(media_path)
    return dict(paths_by_base)


def get_media_paths_by_perceptual_hash(media_paths: list[MediaPath]) -> dict[ImageHash | UUID, list[MediaPath]]:
    """Group media paths by their perceptual hash."""
    media_paths_by_hash: dict[ImageHash | UUID, list[MediaPath]] = defaultdict(list)
    for media_path in media_paths:
        try:
            hash = imagehash.average_hash(Image.open(media_path.to_path()))
            media_paths_by_hash[hash].append(media_path)
        except Exception as e:
            logger.warning('Problem:', e, 'with', media_path.to_path())
            media_paths_by_hash[uuid.uuid4()].append(media_path)
    return dict(media_paths_by_hash)


@dataclass
class Counts:
    """Helper class to count copied, skipped and deleted files."""
    copied_src: int = 0
    skipped_src: int = 0
    deleted_dst: int = 0

    def log(self) -> None:
        """Log the counts."""
        logger.info(f"Copied {self.copied_src} files from source")
        logger.info(f"Skipped {self.skipped_src} files from source")
        logger.info(f"Deleted {self.deleted_dst} files from destination")


def copy_files(src_media_paths: list[MediaPath], input_folder: str, output_folder: str, counts: Counts) -> None:
    """Just copy all files."""
    counts.copied_src += len(src_media_paths)
    for src_media_path in src_media_paths:
        dst_media_path = src_media_path.change_relative_dir(input_folder, output_folder)
        src_path = src_media_path.to_path()
        dst_path = dst_media_path.make_media_path_unique()
        assert not os.path.exists(dst_path)
        copy_file(src_path, dst_path)


def copy_files_while_checking_duplicates(src_media_paths: list[MediaPath], dst_media_paths: list[MediaPath],
                                         input_folder: str, output_folder: str, counts: Counts,) -> None:
    """Copy files while checking for duplicated images."""
    src_media_paths_by_hash = get_media_paths_by_perceptual_hash(src_media_paths)
    dst_media_paths_by_hash = get_media_paths_by_perceptual_hash(dst_media_paths)

    src_media_paths_to_copy: list[MediaPath] = []
    dst_media_paths_to_delete: list[MediaPath] = []
    for src_hash, src_hash_media_paths in src_media_paths_by_hash.items():
        src_hash_paths = [p.to_path() for p in src_hash_media_paths]
        best_src_hash_path = max(src_hash_paths, key=os.path.getsize)

        dst_hash_media_paths = dst_media_paths_by_hash.get(src_hash, None)

        if dst_hash_media_paths is None:
            # Copy only the best src image
            src_media_paths_to_copy.append(MediaPath.from_path(best_src_hash_path))
        else:
            dst_hash_paths = [p.to_path() for p in dst_hash_media_paths]
            best_dst_hash_path = max(dst_hash_paths, key=os.path.getsize)

            if os.path.getsize(best_dst_hash_path) >= os.path.getsize(best_src_hash_path):
                # Destination has aready the best image,
                # remove non-optimal dst images and don't copy src images
                for dst_hash_path in dst_hash_paths:
                    if dst_hash_path != best_dst_hash_path:
                        dst_media_paths_to_delete.append(MediaPath.from_path(dst_hash_path))
            else:
                # Copy best src image and delete dst images
                src_media_paths_to_copy.append(MediaPath.from_path(best_src_hash_path))
                for dst_hash_path in dst_hash_paths:
                    dst_media_paths_to_delete.append(MediaPath.from_path(dst_hash_path))

    # Delete dst images
    final_paths: list[str] = [p.to_path() for p in dst_media_paths]
    counts.deleted_dst += len(dst_media_paths_to_delete)
    for dst_media_path in dst_media_paths_to_delete:
        dst_path = dst_media_path.to_path()
        os.remove(dst_path)
        final_paths.remove(dst_path)

    # Copy src images
    counts.skipped_src += len(src_media_paths) - len(src_media_paths_to_copy)
    counts.copied_src += len(src_media_paths_to_copy)
    for src_media_path in src_media_paths_to_copy:
        dst_media_path = src_media_path.change_relative_dir(input_folder, output_folder)
        src_path = src_media_path.to_path()
        dst_path = dst_media_path.make_media_path_unique()
        assert not os.path.exists(dst_path)
        copy_file(src_path, dst_path)
        final_paths.append(dst_path)

    # Rename files to have consecutive indices (Sort first to avoid conflicts)
    sorted_final_media_paths = [MediaPath.from_path(p) for p in sorted(final_paths)]
    for idx, final_media_path in enumerate(sorted_final_media_paths):
        if final_media_path.idx != idx:
            new_final_media_path = MediaPath(final_media_path.dirname, final_media_path.base,
                                             idx, final_media_path.ext)
            os.rename(final_media_path.to_path(), new_final_media_path.to_path())


def main(src_folder: str,
         dst_folder: str) -> None:
    """Move pictures from one source folder to a new one (possibly on an external drive).

    Duplicate images are detected using perceptual hashing.

    Args:
        src_folder: Path to the source folder containing media files to copy
        dst_folder: Path to the destination folder
    """
    assert os.path.isdir(src_folder)

    src_media_paths_by_base = get_paths_by_base_recursively(src_folder)
    dst_media_paths_by_base = get_paths_by_base_recursively(dst_folder)

    counts = Counts()
    for src_base, src_media_paths in tqdm(src_media_paths_by_base.items(), desc="Moving files"):

        if MediaPath.get_media_type_from_base(src_base) is MediaType.VIDEO:
            copy_files(src_media_paths, src_folder, dst_folder, counts)
        else:
            dst_media_paths = dst_media_paths_by_base.get(src_base, [])
            copy_files_while_checking_duplicates(src_media_paths, dst_media_paths, src_folder, dst_folder, counts)

    # Unseen duplicate images in dst
    for final_base, final_media_paths in get_paths_by_base_recursively(dst_folder).items():
        if (len(final_media_paths) > 1
                and MediaPath.get_media_type_from_base(final_base) is MediaType.IMAGE
                and final_base not in src_media_paths_by_base):
            final_media_paths_by_hash = get_media_paths_by_perceptual_hash(final_media_paths)
            final_paths_to_keep: list[str] = []
            final_paths_to_delete: list[str] = []
            for final_hash, final_hash_media_paths in final_media_paths_by_hash.items():
                final_hash_paths = [p.to_path() for p in final_hash_media_paths]
                best_final_hash_path = max(final_hash_paths, key=os.path.getsize)
                final_paths_to_keep.append(best_final_hash_path)
                final_paths_to_delete.extend(set(final_hash_paths) - {best_final_hash_path})

            counts.deleted_dst += len(final_paths_to_delete)
            for final_path in final_paths_to_delete:
                os.remove(final_path)
            for final_path in final_paths_to_keep:
                final_media_path = MediaPath.from_path(final_path)
                if final_media_path.idx != 0:
                    new_media_final_path = MediaPath(final_media_path.dirname, final_media_path.base,
                                                     0, final_media_path.ext)
                    os.rename(final_media_path.to_path(), new_media_final_path.to_path())

    counts.log()


if __name__ == "__main__":
    main("data/tmp", "data/tmp2")
