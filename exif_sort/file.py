# /usr/bin/python3
"""File."""
import base64
import hashlib
import os
import shutil
from typing import Literal

from natsort import natsorted

HashAlgorithm = Literal['md5', 'sha1', 'sha224', 'sha256', 'sha384', 'sha512']


def copy_file(src: str, dst: str) -> None:
    """Copy a file from `src` to `dst`, ensuring the destination directory exists."""
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    _, src_ext = os.path.splitext(src)
    _, dst_ext = os.path.splitext(dst)
    assert src_ext.lower() == dst_ext.lower(), f"Extensions do not match: {src_ext} != {dst_ext}"
    shutil.copy2(src, dst)


def list_all_files(folder: str, sorted: bool = False) -> list[str]:
    """Return a list of all file paths inside the folder, recursively."""
    all_files = []
    for dirpath, _, filenames in os.walk(folder):
        for filename in filenames:
            all_files.append(os.path.join(dirpath, filename))

    if sorted:
        all_files = natsorted(all_files)
    return all_files


def change_extension(filepath: str, new_ext: str) -> str:
    """Change the file extension of `filepath` to `new_ext` (can include or omit the leading dot)."""
    base = os.path.splitext(filepath)[0]  # Remove current extension
    if not new_ext.startswith("."):
        new_ext = "." + new_ext
    return base + new_ext


def hash_file(path: str, algorithm: HashAlgorithm = 'sha256', tiny: bool = False) -> str:
    """Compute the hash of a binary file."""
    assert os.path.isfile(path), path

    hash_func = hashlib.new(algorithm)
    buffer_size = 65536  # Read in 64KB chunks

    with open(path, 'rb') as f:
        while chunk := f.read(buffer_size):
            hash_func.update(chunk)

    if tiny:
        return base64.urlsafe_b64encode(hash_func.digest()[:4]).decode("utf-8").strip("=")

    return hash_func.hexdigest()
