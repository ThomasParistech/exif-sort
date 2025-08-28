#!/usr/bin/python3
"""Asserts."""
from collections.abc import Iterable
from typing import Any
from typing import Final

import numpy as np

EPSILON: Final[float] = float(np.finfo(float).eps)
Number = float | int


def _clean_msg(prefix: str = "") -> str:
    if prefix == "":
        return ""
    if prefix.endswith(":"):
        return prefix+" "
    if prefix.endswith(": "):
        return prefix
    return prefix+": "


def assert_lt(val1: Number, val2: Number, *, msg: str = "") -> None:
    """Assert val1 < val2."""
    m = _clean_msg(msg)
    assert val1 < val2, m+f"Expect {val1 =} to be strictly lower than {val2 =}"


def assert_le(val1: Number, val2: Number, *, msg: str = "") -> None:
    """Assert val1 <= val2."""
    m = _clean_msg(msg)
    assert val1 <= val2, m+f"Expect {val1 =} to be lower than {val2 =}"


def assert_gt(val1: Number, val2: Number, *, msg: str = "") -> None:
    """Assert val1 > val2."""
    m = _clean_msg(msg)
    assert val1 > val2, m+f"Expect {val1 =} to be strictly greater than {val2 =}"


def assert_ge(val1: Number, val2: Number, *, msg: str = "") -> None:
    """Assert val1 >= val2."""
    m = _clean_msg(msg)
    assert val1 >= val2, m+f"Expect {val1 =} to be greater than {val2 =}"


def assert_in_range(val: Number, mini: Number, maxi: Number, *, msg: str = "") -> None:
    """Assert mini <= val <= maxi."""
    m = _clean_msg(msg)
    assert mini <= val <= maxi, m+f"Expect {val} to be inside [{mini}, {maxi}]"


def assert_in_strict_range(val: Number, mini: Number, maxi: Number, *, msg: str = "") -> None:
    """Assert mini < val < maxi."""
    m = _clean_msg(msg)
    assert mini < val < maxi, m+f"Expect {val} to be inside [{mini}, {maxi}]"


def assert_eq(val1: Any, val2: Any, *, msg: str = "") -> None:
    """Assert equality between two  values."""
    m = _clean_msg(msg)
    assert val1 == val2, m+f"{val1 =} and {val2 =} are not equal"


def assert_float_eq(val1: Any, val2: Any, *, msg: str = "") -> None:
    """Assert equality between two float values."""
    assert_close(val1, val2, eps=EPSILON, msg=msg)


def assert_close(val1: Number, val2: Number, *, eps: float = EPSILON, msg: str = "") -> None:
    """Assert difference between two floats is smaller than a threshold."""
    m = _clean_msg(msg)
    assert np.abs(val1-val2) < eps, m+f"Expect difference to be smaller than {eps} between {val1} and {val2}. " + \
        f"Got error {np.abs(val1-val2)}."


def assert_np_eq(x1: np.ndarray, x2: np.ndarray, *, msg: str = "") -> None:
    """Assert Numpy equality between int/bool arrays."""
    m = _clean_msg(msg)
    assert x1.shape == x2.shape, m+f"Non matching tensor shapes: Got {x1.shape} and {x2.shape}"
    assert np.issubdtype(x1.dtype, np.integer) or x1.dtype == bool, \
        m+f"Expect int/bool dtype, got {x1.dtype}. Consider using assert_np_close"
    assert np.issubdtype(x2.dtype, np.integer) or x2.dtype == bool, \
        m+f"Expect int/bool dtype, got {x2.dtype}. Consider using assert_np_close"
    assert np.all(x1 == x2), m+"Expect all elements to be identical. "\
        f"Got {np.count_nonzero(x1 != x2)}/{x1.size} differences"


def assert_subset(a: dict[Any, Any] | Iterable[Any],
                  b: dict[Any, Any] | Iterable[Any],
                  *, msg: str = "") -> None:
    """Assert an iterable is a subset of another. A dictionary can be passed as well to check its keys."""
    m = _clean_msg(msg)

    keys_a = set(a.keys()) if isinstance(a, dict) else set(a)
    keys_b = set(b.keys()) if isinstance(b, dict) else set(b)

    new_values = list(keys_a - keys_b)

    assert len(new_values) == 0, m+f"Not a subset.\n Values in A but not in B: [{','.join(map(str, new_values))}]\n"


def assert_same_keys(a: dict[Any, Any] | Iterable[Any],
                     b: dict[Any, Any] | Iterable[Any],
                     *, sorted: bool = False, msg: str = "") -> None:
    """Assert dictionaries have the same keys."""
    m = _clean_msg(msg)

    if isinstance(a, dict):
        a = a.keys()
    if isinstance(b, dict):
        b = b.keys()

    set_a = set(a)
    set_b = set(b)

    unknown_names = list(set_a - set_b)
    missing_names = list(set_b - set_a)

    assert len(unknown_names) == len(missing_names) == 0, m+"Different keys.\n" \
        "Keys in A but not in B: [\n" + ',\n'.join(map(str, unknown_names)) + "\n]\n" \
        "Keys in B but not in A: [\n" + ',\n'.join(map(str, missing_names)) + "\n]"

    if sorted:
        assert_eq(list(a), list(b))
