# /usr/bin/python3
"""Handle duplicate file names by appending a letter suffix."""
import glob
import os
from dataclasses import dataclass
from datetime import datetime
from typing import Literal

from exif_sort.utils.metadata import MediaType


def datetime_to_french_month(dt: datetime) -> str:
    """Return the French month string (with leading number) for a given datetime."""
    mois_dict = {
        1: "01_Janvier",
        2: "02_Février",
        3: "03_Mars",
        4: "04_Avril",
        5: "05_Mai",
        6: "06_Juin",
        7: "07_Juillet",
        8: "08_Août",
        9: "09_Septembre",
        10: "10_Octobre",
        11: "11_Novembre",
        12: "12_Décembre"
    }
    return mois_dict[dt.month]


@dataclass(frozen=True)
class MediaPath:
    """Dataclass to hold parsed media path components."""
    dirname: str
    base: str
    idx: int
    ext: str

    @staticmethod
    def get_media_type_from_base(base: str) -> Literal[MediaType.IMAGE, MediaType.VIDEO]:
        """Return the media type based on the filename prefix."""
        if base.startswith("image_"):
            return MediaType.IMAGE
        elif base.startswith("video_"):
            return MediaType.VIDEO
        else:
            raise ValueError(f"Unknown media type for base: {base}")

    def to_path(self) -> str:
        """Reconstruct the full file path from its components."""
        assert self.ext.startswith(".")
        return os.path.join(self.dirname, f"{self.base}_{self.idx:02d}{self.ext}")

    @staticmethod
    def from_path(path: str) -> 'MediaPath':
        """Create a ParsedMediaPath instance from a file path."""
        dirname, filename = os.path.split(path)
        name, ext = os.path.splitext(filename)
        base, idx_str = name.rsplit("_", 1)
        idx = int(idx_str)
        return MediaPath(dirname, base, idx, ext)

    def make_media_path_unique(self) -> str:
        """Make a file path unique by appending an index suffix if needed."""
        # Note: Path with same name but different extension are still considered duplicates
        existing_indices = [MediaPath.from_path(p).idx
                            for p in glob.glob(os.path.join(self.dirname, f"{self.base}_*.*"))]

        if len(existing_indices) == 0:
            return self.to_path()

        new_idx = max(existing_indices) + 1
        out_path = MediaPath(self.dirname, self.base, new_idx, self.ext).to_path()
        assert not os.path.exists(out_path)
        return out_path

    @staticmethod
    def generate_unique_media_path(output_folder: str,
                                   dt: datetime,
                                   media_type: Literal[MediaType.IMAGE, MediaType.VIDEO],
                                   ext: str) -> str:
        """Generate a unique file path for saving an image or video based on its timestamp and type.."""
        month_folder = os.path.join(output_folder, str(dt.year), datetime_to_french_month(dt))

        prefix = media_type.name.lower()
        clean_dt = dt.strftime("%Y_%m_%d-%Hh%Mm%Ss")
        base = f"{prefix}_{clean_dt}"

        media_path = MediaPath(month_folder, base, 0, ext)

        return media_path.make_media_path_unique()

    def change_relative_dir(self, current_parent_dir: str, new_parent_dir: str) -> 'MediaPath':
        """Return a new MediaPath with the same base, idx, ext but a different dirname."""
        assert self.dirname.startswith(current_parent_dir)
        relative_dir = os.path.relpath(self.dirname, current_parent_dir)
        new_dirname = os.path.join(new_parent_dir, relative_dir)
        return MediaPath(new_dirname, self.base, self.idx, self.ext)
