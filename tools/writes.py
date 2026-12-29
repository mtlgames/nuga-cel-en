"""Every write the build makes to disc data: where, what was there and what the finished image has to hold.

The patchers write through `put` / `append` / `pack` inside `with to(target)`. tools/disc_check.py compares the log
with the built files, so a later step that undoes a write is found even though a second run of the build does the same.
`target` is the file's path on the disc in lower case, with #member for a UNION archive.
"""
from contextlib import contextmanager
from struct import pack as _pack

LOG = {}            # {target: [[offset, old bytes, new bytes]]}
_target = []


@contextmanager
def to(target):
    _target.append(target)
    try:
        yield
    finally:
        _target.pop()


def record(at, old, new):
    if _target:
        LOG.setdefault(_target[-1], []).append([at, bytes(old), bytes(new)])


def put(buf, at, new):
    record(at, buf[at:at+len(new)], new)
    buf[at:at+len(new)] = new


def append(buf, new):
    put(buf, len(buf), new)


def pack(fmt, buf, at, *values):
    put(buf, at, _pack(fmt, *values))


def revise(buf, at, new):
    """Change the value of an earlier write of exactly this range; the log keeps one entry with the original bytes."""
    if _target:
        entry, = [e for e in LOG.get(_target[-1], []) if e[0] == at and len(e[2]) == len(new)]
        entry[2] = bytes(new)
    buf[at:at+len(new)] = new
