"""Serialize cooperating asset initialization processes on Linux."""

import fcntl
import os
from contextlib import contextmanager

from rasid_ai.asset_integrity import reject_symlink_ancestors


@contextmanager
def exclusive_asset_lock(root):
    reject_symlink_ancestors(root)

    fd = os.open(
        root,
        os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW,
    )

    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield
    finally:
        os.close(fd)
