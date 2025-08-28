# /usr/bin/python3
"""Test move."""
import os
from enum import auto
from enum import Enum

import imagehash
import numpy as np
from PIL import Image

from exif_sort.move import main as move_main
from exif_sort.utils.asserts import assert_eq
from exif_sort.utils.asserts import assert_np_eq
from exif_sort.utils.asserts import assert_same_keys
from exif_sort.utils.file import copy_file
from exif_sort.utils.file import create_new_folder
from exif_sort.utils.file import list_files_recursively

TEST_DIR = "data/test/test_move"


class ImageTest(Enum):
    """Test images containing duplicates at various scales."""
    IMG_A_75x100 = auto()
    IMG_A_150x200 = auto()
    IMG_A_300x400 = auto()
    IMG_A_600x800 = auto()

    IMG_B_75x100 = auto()
    IMG_B_150x200 = auto()
    IMG_B_300x400 = auto()
    IMG_B_600x800 = auto()

    def path(self) -> str:
        """Return the path to the image file."""
        return os.path.join("assets", f"{self.name.lower()}.png")


def test_only_two_true_images() -> None:
    """Test that only two true images are found."""
    hashes = set(imagehash.average_hash(Image.open(img.path()))
                 for img in ImageTest)
    assert len(hashes) == 2


def test_move_with_duplicates() -> None:
    """Test moving files with duplicates."""
    # GIVEN
    src_folder = os.path.join(TEST_DIR, "src")
    dst_folder = os.path.join(TEST_DIR, "dst")
    create_new_folder(src_folder)
    create_new_folder(dst_folder)

    gt_final_files: list[tuple[str, ImageTest]] = []  # Relative paths inside dst_folder

    # 3 duplicates in src, 0 in dst
    copy_file(ImageTest.IMG_A_75x100.path(), os.path.join(src_folder, "aaaa/image_2021_12_11-22h23m30s_00.png"))
    copy_file(ImageTest.IMG_A_75x100.path(), os.path.join(src_folder, "aaaa/image_2021_12_11-22h23m30s_01.png"))
    copy_file(ImageTest.IMG_A_300x400.path(), os.path.join(src_folder, "aaaa/image_2021_12_11-22h23m30s_02.png"))
    gt_final_files.append(("aaaa/image_2021_12_11-22h23m30s_00.png", ImageTest.IMG_A_300x400))

    # 0 in src, 2 duplicates in dst
    copy_file(ImageTest.IMG_A_150x200.path(), os.path.join(dst_folder, "aaaa/image_2022_12_11-22h23m30s_00.png"))
    copy_file(ImageTest.IMG_A_75x100.path(), os.path.join(dst_folder, "aaaa/image_2022_12_11-22h23m30s_01.png"))
    gt_final_files.append(("aaaa/image_2022_12_11-22h23m30s_00.png", ImageTest.IMG_A_150x200))

    # 1 in src, 1 in dst (src is better)
    copy_file(ImageTest.IMG_B_600x800.path(), os.path.join(src_folder, "bbb/image_2023_12_11-22h23m30s_00.png"))
    copy_file(ImageTest.IMG_B_150x200.path(), os.path.join(dst_folder, "bbb/image_2023_12_11-22h23m30s_01.png"))
    gt_final_files.append(("bbb/image_2023_12_11-22h23m30s_00.png", ImageTest.IMG_B_600x800))

    # 1 in src, 1 in dst (src is worse)
    copy_file(ImageTest.IMG_B_150x200.path(), os.path.join(src_folder, "bbb/image_2024_12_11-22h23m30s_00.png"))
    copy_file(ImageTest.IMG_B_300x400.path(), os.path.join(dst_folder, "bbb/image_2024_12_11-22h23m30s_01.png"))
    gt_final_files.append(("bbb/image_2024_12_11-22h23m30s_00.png", ImageTest.IMG_B_300x400))

    # 1 in src, 1 in dst (src is same)
    copy_file(ImageTest.IMG_B_150x200.path(), os.path.join(src_folder, "bbb/image_2025_12_11-22h23m30s_00.png"))
    copy_file(ImageTest.IMG_B_150x200.path(), os.path.join(dst_folder, "bbb/image_2025_12_11-22h23m30s_01.png"))
    gt_final_files.append(("bbb/image_2025_12_11-22h23m30s_00.png", ImageTest.IMG_B_150x200))

    # 2/3 duplicates in src, 4/0 in dst (src is worse/better)
    copy_file(ImageTest.IMG_A_150x200.path(), os.path.join(src_folder, "aaaa/image_2026_12_11-22h23m30s_00.png"))
    copy_file(ImageTest.IMG_A_300x400.path(), os.path.join(src_folder, "aaaa/image_2026_12_11-22h23m30s_01.png"))
    copy_file(ImageTest.IMG_B_75x100.path(), os.path.join(src_folder, "aaaa/image_2026_12_11-22h23m30s_02.png"))
    copy_file(ImageTest.IMG_B_600x800.path(), os.path.join(src_folder, "aaaa/image_2026_12_11-22h23m30s_03.png"))
    copy_file(ImageTest.IMG_B_150x200.path(), os.path.join(src_folder, "aaaa/image_2026_12_11-22h23m30s_04.png"))

    copy_file(ImageTest.IMG_A_150x200.path(), os.path.join(dst_folder, "aaaa/image_2026_12_11-22h23m30s_05.png"))
    copy_file(ImageTest.IMG_A_300x400.path(), os.path.join(dst_folder, "aaaa/image_2026_12_11-22h23m30s_06.png"))
    copy_file(ImageTest.IMG_A_600x800.path(), os.path.join(dst_folder, "aaaa/image_2026_12_11-22h23m30s_07.png"))
    copy_file(ImageTest.IMG_A_75x100.path(), os.path.join(dst_folder, "aaaa/image_2026_12_11-22h23m30s_08.png"))

    gt_final_files.append(("aaaa/image_2026_12_11-22h23m30s_00.png", ImageTest.IMG_A_600x800))
    gt_final_files.append(("aaaa/image_2026_12_11-22h23m30s_01.png", ImageTest.IMG_B_600x800))

    # WHEN
    move_main(src_folder, dst_folder)

    # THEN
    assert os.path.isdir(dst_folder)
    output_files = list_files_recursively(dst_folder)

    assert_same_keys(output_files, [os.path.join(dst_folder, rel_path) for rel_path, _ in gt_final_files])
    for rel_path, img_test in gt_final_files:
        ref_img_test = np.array(Image.open(img_test.path()))
        out_img_test = np.array(Image.open(os.path.join(dst_folder, rel_path)))

        assert_eq(ref_img_test.shape, out_img_test.shape, msg=f"{rel_path=}")
        assert_np_eq(ref_img_test, out_img_test, msg=f"{rel_path=}")
