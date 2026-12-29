"""Private test directories with room for the published Unix socket names."""
import os
from pathlib import Path
import tempfile


def socket_directory():
    # The longest scenario suffix is 64 bytes. Reserve two separators and
    # the eight random characters of an unprefixed TemporaryDirectory.
    parents = (tempfile.gettempdir(), os.environ.get("XDG_RUNTIME_DIR"), "/tmp")
    parent = next(Path(p).resolve() for p in parents if p and Path(p).is_dir() and os.access(p, os.W_OK | os.X_OK)
                  and len(os.fsencode(Path(p).resolve())) + 10 + 64 <= 107)

    return tempfile.TemporaryDirectory(dir=parent, prefix="")
