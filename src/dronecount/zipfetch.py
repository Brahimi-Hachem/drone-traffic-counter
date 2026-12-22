"""Download one file out of a large zip on a web server, and go on after a break.

The Songdo sample videos sit in one zip of 26.8 GB. A zip ends with a table of contents, so we read
the table first and then ask the server only for the bytes of the file we want.
"""

import os
import struct
import time
import urllib.request
import zlib
from http.client import HTTPException
from pathlib import Path
from typing import NamedTuple


class Member(NamedTuple):
    """One line of the table of contents."""

    method: int  # 0 = stored, 8 = deflate
    crc: int
    packed: int  # bytes in the zip
    size: int  # bytes after unpacking
    offset: int  # where the file starts in the zip


def read_range(url, first, last=None, timeout=90):
    """Bytes first..last of a remote file. A negative `first` means: that many from the end."""
    wanted = f"bytes={first}" if first < 0 else f"bytes={first}-{'' if last is None else last}"
    request = urllib.request.Request(url, headers={"Range": wanted})
    response = urllib.request.urlopen(request, timeout=timeout)
    if response.status != 206:
        raise OSError(f"the server ignored the range and answered {response.status}")
    return response


def parse_directory(data):
    """Turn the raw table of contents into {name: Member}. Handles files over 4 GB (zip64)."""
    members, p = {}, 0
    while data[p : p + 4] == b"PK\x01\x02":
        method = struct.unpack("<H", data[p + 10 : p + 12])[0]
        crc, packed, size, n_name, n_extra, n_note = struct.unpack("<IIIHHH", data[p + 16 : p + 34])
        offset = struct.unpack("<I", data[p + 42 : p + 46])[0]
        name = data[p + 46 : p + 46 + n_name].decode()
        extra = data[p + 46 + n_name : p + 46 + n_name + n_extra]
        q = 0
        while q + 4 <= len(extra):
            tag, length = struct.unpack("<HH", extra[q : q + 4])
            if tag == 1:  # zip64: the large numbers follow in this fixed order
                large = list(struct.unpack(f"<{length // 8}Q", extra[q + 4 : q + 4 + length]))
                size = large.pop(0) if size == 0xFFFFFFFF else size
                packed = large.pop(0) if packed == 0xFFFFFFFF else packed
                offset = large.pop(0) if offset == 0xFFFFFFFF else offset
            q += 4 + length
        members[name] = Member(method, crc, packed, size, offset)
        p += 46 + n_name + n_extra + n_note
    return members


def list_members(url):
    """The table of contents of a remote zip."""
    tail = read_range(url, -66000).read()
    end64 = tail.rfind(b"PK\x06\x06")
    if end64 >= 0:
        size, offset = struct.unpack("<QQ", tail[end64 + 40 : end64 + 56])
    else:
        end = tail.rfind(b"PK\x05\x06")
        size, offset = struct.unpack("<II", tail[end + 12 : end + 20])
    return parse_directory(read_range(url, offset, offset + size - 1).read())


def unpack(packed_file, target, member):
    """Unpack the downloaded bytes and compare the checksum. Returns True if all is well."""
    inflate = zlib.decompressobj(-15) if member.method == 8 else None
    crc, size = 0, 0
    with open(packed_file, "rb") as source, open(target, "wb") as out:
        while block := source.read(1 << 22):
            if inflate:
                block = inflate.decompress(block)
            crc, size = zlib.crc32(block, crc), size + len(block)
            out.write(block)
        if inflate:
            block = inflate.flush()
            crc, size = zlib.crc32(block, crc), size + len(block)
            out.write(block)
    return crc == member.crc and size == member.size


def fetch_member(url, name, target, say=print, wait=60):
    """Download one member to `target`. Run it again after a break: it continues."""
    target = Path(target)
    if target.exists():
        say(f"{target.name}: already here")
        return
    while True:
        try:
            member = list_members(url)[name]
            head = read_range(url, member.offset, member.offset + 29).read()
            break
        except (OSError, HTTPException) as problem:
            say(f"{target.name}: {problem!r}, next try in {wait} s")
            time.sleep(wait)
    n_name, n_extra = struct.unpack("<HH", head[26:30])
    start = member.offset + 30 + n_name + n_extra
    part = target.with_name(target.name + ".part")
    while (have := part.stat().st_size if part.exists() else 0) < member.packed:
        began = last_note = time.time()
        try:
            response = read_range(url, start + have, start + member.packed - 1, timeout=60)
            with open(part, "ab") as out:
                while block := response.read(1 << 16):
                    out.write(block)
                    if time.time() - last_note > 300:
                        out.flush()
                        last_note = time.time()
                        _progress(say, target, part, member, have, began)
        except (OSError, HTTPException) as problem:
            say(f"{target.name}: {problem!r}, next try in {wait} s")
            time.sleep(wait)
        _progress(say, target, part, member, have, began)
    unpacked = target.with_name(target.name + ".unpacked")
    if not unpack(part, unpacked, member):
        os.replace(part, target.with_name(target.name + ".bad"))
        raise OSError(f"{target.name}: checksum is wrong, the download is damaged")
    os.replace(unpacked, target)
    part.unlink()
    say(f"{target.name}: complete, checksum right")


def _progress(say, target, part, member, before, began):
    done = part.stat().st_size if part.exists() else 0
    speed = (done - before) / max(time.time() - began, 1) / 1000
    left = (member.packed - done) / 1000 / max(speed, 0.1) / 3600
    say(
        f"{target.name}: {done / 1e6:.0f} of {member.packed / 1e6:.0f} MB, "
        f"{speed:.0f} KB/s, {left:.1f} h left"
    )
