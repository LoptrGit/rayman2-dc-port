#!/usr/bin/env python3
"""vmu_diff.py - compare two Dreamcast VMU card images for save compatibility.

Usage:
    python vmu_diff.py card_a.bin card_b.bin [--verbose]

The tool is an oracle comparison: create the same save with two implementations
(a real console, Flycast, or this port), then diff the two 128 KB images.  It
separates the bytes that are expected to differ (directory entry timestamps,
the card's own format stamp, and unallocated free blocks) from the bytes that
must not (the save payload, the FAT and the rest of the directory), so a real
incompatibility is not hidden in a raw byte count.

Exit status: 0 when every file's payload is byte-identical and every other
difference is a timestamp or free space; 1 otherwise.
"""
import argparse
import struct
import sys

import vmu_tool as vt

TIMESTAMP = (0x10, 0x18)      # directory entry: 8-byte BCD timestamp
ROOT_STAMP = (0x30, 0x38)     # system block: card format timestamp


def load(path):
    img = open(path, "rb").read()
    if len(img) != vt.CARD:
        raise SystemExit("%s: size %d, expected %d" % (path, len(img), vt.CARD))
    root = img[vt.ROOT * vt.BLOCK:(vt.ROOT + 1) * vt.BLOCK]
    if root[:16] != b"\x55" * 16:
        raise SystemExit("%s: root block has no VMU format marker" % path)
    return img


def files(img):
    """name -> {entry, blocks, payload}.  The payload is the concatenated blocks."""
    out = {}
    for blk, off, e in vt.dir_entries(img):
        pe = vt.parse_entry(e)
        if not pe["name"] or pe["size"] == 0:
            continue
        blocks = vt.chain(img, pe["first"], pe["size"])
        payload = b"".join(img[n * vt.BLOCK:(n + 1) * vt.BLOCK] for n in blocks)
        out[pe["name"]] = {"entry": e, "meta": pe, "blocks": blocks, "payload": payload}
    return out


def free_blocks(img):
    return {n for n in range(vt.NBLOCKS) if vt.fat_get(img, n) == vt.FREE}


def diff_ranges(a, b):
    return [(i, a[i], b[i]) for i in range(min(len(a), len(b))) if a[i] != b[i]]


def main():
    p = argparse.ArgumentParser()
    p.add_argument("a")
    p.add_argument("b")
    p.add_argument("--verbose", action="store_true")
    args = p.parse_args()
    a, b = load(args.a), load(args.b)
    problems = []

    print("A: %s" % args.a)
    print("B: %s" % args.b)
    root_a = a[vt.ROOT * vt.BLOCK:(vt.ROOT + 1) * vt.BLOCK]
    root_b = b[vt.ROOT * vt.BLOCK:(vt.ROOT + 1) * vt.BLOCK]
    print("root format stamp: A %s, B %s" % (vt.bcd_str(root_a[0x30:0x38]),
                                             vt.bcd_str(root_b[0x30:0x38])))

    # FAT and system block: everything except the card's format timestamp must match.
    fat_a = a[vt.FAT_BLOCK * vt.BLOCK:(vt.FAT_BLOCK + 1) * vt.BLOCK]
    fat_b = b[vt.FAT_BLOCK * vt.BLOCK:(vt.FAT_BLOCK + 1) * vt.BLOCK]
    if fat_a != fat_b:
        d = diff_ranges(fat_a, fat_b)
        problems.append("FAT differs in %d bytes (first at +0x%x)" % (len(d), d[0][0]))
        print("FAT: DIFF (%d bytes)" % len(d))
    else:
        print("FAT: identical")

    base_a = bytearray(root_a); base_b = bytearray(root_b)
    for img in (base_a, base_b):
        img[ROOT_STAMP[0]:ROOT_STAMP[1]] = b"\x00" * (ROOT_STAMP[1] - ROOT_STAMP[0])
    if base_a != base_b:
        d = diff_ranges(base_a, base_b)
        problems.append("system block differs outside its format timestamp: %d bytes"
                        % len(d))
        print("system block: DIFF outside format stamp (%d bytes)" % len(d))
    else:
        print("system block: identical outside format stamp")

    fa, fb = files(a), files(b)
    names = sorted(set(fa) | set(fb))
    for name in names:
        if name not in fa or name not in fb:
            problems.append("file %r exists on one card only" % name)
            print("file %r: only on %s" % (name, "A" if name in fa else "B"))
            continue
        x, y = fa[name], fb[name]
        print("file %r: A %d block(s) %s, B %d block(s) %s"
              % (name, x["meta"]["size"], vt.bcd_str(x["meta"]["stamp"]),
                 y["meta"]["size"], vt.bcd_str(y["meta"]["stamp"])))
        if x["meta"]["type"] != y["meta"]["type"]:
            problems.append("%s: file type differs" % name)
        if x["payload"] == y["payload"]:
            print("  payload: identical (%d bytes)" % len(x["payload"]))
        else:
            d = diff_ranges(x["payload"], y["payload"])
            problems.append("%s: payload differs in %d bytes (first at +0x%x)"
                            % (name, len(d), d[0][0]))
            print("  payload: DIFF in %d bytes" % len(d))

        # Directory entry: only the timestamp may differ.
        ea, eb = bytearray(x["entry"]), bytearray(y["entry"])
        for img in (ea, eb):
            img[TIMESTAMP[0]:TIMESTAMP[1]] = b"\x00" * (TIMESTAMP[1] - TIMESTAMP[0])
        if ea != eb:
            d = diff_ranges(ea, eb)
            problems.append("%s: directory entry differs outside its timestamp (%d bytes)"
                            % (name, len(d)))
            print("  directory entry: DIFF outside timestamp (%d bytes)" % len(d))
        else:
            print("  directory entry: identical outside timestamp")

    # Unallocated blocks are a scratch area; differences there are not a format problem.
    free = free_blocks(a) & free_blocks(b)
    free_diff = 0
    for n in sorted(free):
        free_diff += len(diff_ranges(a[n * vt.BLOCK:(n + 1) * vt.BLOCK],
                                     b[n * vt.BLOCK:(n + 1) * vt.BLOCK]))
    if free_diff:
        print("free blocks: %d differing byte(s) in unallocated space (ignored)"
              % free_diff)
    else:
        print("free blocks: identical")

    if problems:
        print("\nRESULT: NOT equivalent")
        for x in problems:
            print("  - " + x)
        return 1
    print("\nRESULT: save payloads and filesystem identical; differences are timestamps "
          "and unallocated free space only")
    return 0


if __name__ == "__main__":
    sys.exit(main())
