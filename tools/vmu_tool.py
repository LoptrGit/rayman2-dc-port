# vmu_tool.py - build, repair and inspect Dreamcast VMU card images.
# Layout from dreamcomp/engine/docs/vmu-creation-study.md (verified against Flycast's default card).
import argparse
import os
import struct
import sys

CARD = 131072
BLOCK = 512
NBLOCKS = 256
ROOT = 255          # the system/root block is the LAST block (0xFF), not block 0
FAT_BLOCK = 254
DIR_FIRST = 253
DIR_LAST = 241
FREE = 0xFFFC
END = 0xFFFA


def _bcd(v):
    return ((v // 10) << 4) | (v % 10)


def _unbcd(b):
    return (b >> 4) * 10 + (b & 0x0F)


def bcd_now():
    import datetime
    d = datetime.datetime.now()
    return bytes([
        0x20, _bcd(d.year % 100), _bcd(d.month), _bcd(d.day), _bcd(d.hour),
        _bcd(d.minute), _bcd(d.second), _bcd(d.weekday()),
    ])


def bcd_str(b):
    try:
        return "%02d%02d-%02d-%02d %02d:%02d:%02d" % (
            _unbcd(b[0]), _unbcd(b[1]), _unbcd(b[2]), _unbcd(b[3]),
            _unbcd(b[4]), _unbcd(b[5]), _unbcd(b[6]))
    except Exception:
        return b.hex()


def blank_card(stamp=None):
    img = bytearray(CARD)
    stamp = stamp or bcd_now()

    root = bytearray(BLOCK)
    root[0:16] = b"\x55" * 16          # format marker
    root[0x10] = 0x01                   # custom colour
    root[0x11:0x15] = b"\xff\xff\xff\x64"
    root[0x30:0x38] = stamp
    struct.pack_into("<H", root, 0x40, 255)   # total_size
    struct.pack_into("<H", root, 0x42, 0)     # partition_number
    struct.pack_into("<H", root, 0x44, 255)   # system_area_block
    struct.pack_into("<H", root, 0x46, FAT_BLOCK)
    struct.pack_into("<H", root, 0x48, 1)     # number_fat_areas
    struct.pack_into("<H", root, 0x4A, DIR_FIRST)
    struct.pack_into("<H", root, 0x4C, DIR_FIRST - DIR_LAST + 1)  # 13
    root[0x4E] = 5                            # volume_icon
    struct.pack_into("<H", root, 0x50, 200)   # save_area_block
    struct.pack_into("<H", root, 0x52, 31)    # number_of_save_blocks
    root[0x54:0x58] = b"\x00\x00\x80\x00"
    img[ROOT * BLOCK:(ROOT + 1) * BLOCK] = root

    fat = bytearray(b"\xfc\xff" * 256)
    for n in range(DIR_LAST + 1, DIR_FIRST + 1):   # 242..253 -> n-1
        struct.pack_into("<H", fat, n * 2, n - 1)
    struct.pack_into("<H", fat, DIR_LAST * 2, END)   # 241
    struct.pack_into("<H", fat, FAT_BLOCK * 2, END)  # 254
    struct.pack_into("<H", fat, 255 * 2, END)        # 255
    img[FAT_BLOCK * BLOCK:(FAT_BLOCK + 1) * BLOCK] = fat
    return img


def fat_get(img, n):
    return struct.unpack_from("<H", img, FAT_BLOCK * BLOCK + n * 2)[0]


def fat_set(img, n, v):
    struct.pack_into("<H", img, FAT_BLOCK * BLOCK + n * 2, v)


def dir_entries(img):
    """Walk the directory chain and yield (block, offset, entry bytes)."""
    out = []
    n, pos = DIR_FIRST, 0
    seen = set()
    while n != 0xFFFF and n < NBLOCKS and n not in seen:
        seen.add(n)
        base = n * BLOCK
        for off in range(0, BLOCK, 32):
            e = img[base + off:base + off + 32]
            if e[0] == 0 and e[2] == 0 and e[4:16].strip(b"\x00") == b"":
                continue
            out.append((n, off, e))
        nxt = fat_get(img, n)
        if nxt in (END, FREE) or nxt >= NBLOCKS:
            break
        n = nxt
    return out


def parse_entry(e):
    return {
        "type": e[0],
        "protect": e[1],
        "first": struct.unpack_from("<H", e, 2)[0],
        "name": e[4:16].decode("latin-1").rstrip("\x00 "),
        "stamp": e[16:24],
        "size": struct.unpack_from("<H", e, 0x18)[0],
        "header": struct.unpack_from("<H", e, 0x1A)[0],
    }


def chain(img, first, size, limit=512):
    out, n = [], first
    for _ in range(min(size, limit)):
        if n >= NBLOCKS:
            break
        out.append(n)
        nxt = fat_get(img, n)
        if nxt in (END, FREE):
            break
        n = nxt
    return out


def write_entry(img, name, data_blocks, stamp, file_type=0x33, header_off=0):
    """Allocate blocks from the top of the user area downward and add a directory entry."""
    need = len(data_blocks)
    used = set()
    for n in range(NBLOCKS):
        v = fat_get(img, n)
        if v != FREE:
            used.add(n)
    free = [n for n in range(199, -1, -1) if n not in used]
    if len(free) < need:
        raise SystemExit("not enough space: need %d, have %d" % (need, len(free)))
    alloc = free[:need]
    for i, n in enumerate(alloc):
        fat_set(img, n, alloc[i + 1] if i + 1 < need else END)
    for n, blk in zip(alloc, data_blocks):
        img[n * BLOCK:(n + 1) * BLOCK] = blk
    # first free directory slot: walk the chain for a zero entry
    n = DIR_FIRST
    slot = None
    while True:
        base = n * BLOCK
        for off in range(0, BLOCK, 32):
            e = img[base + off:base + off + 32]
            if e[0] == 0 and struct.unpack_from("<H", e, 2)[0] == 0:
                slot = (base + off)
                break
        if slot is not None:
            break
        nxt = fat_get(img, n)
        if nxt in (END, FREE) or nxt >= NBLOCKS:
            raise SystemExit("directory full")
        n = nxt
    e = bytearray(32)
    e[0] = file_type
    e[1] = 0x00
    struct.pack_into("<H", e, 2, alloc[0])
    nm = name.encode("latin-1")[:12].ljust(12, b" ")
    e[4:16] = nm
    e[16:24] = stamp
    struct.pack_into("<H", e, 0x18, need)
    struct.pack_into("<H", e, 0x1A, header_off)
    img[slot:slot + 32] = e
    return alloc


def repair(src, dst):
    old = open(src, "rb").read()
    if len(old) != CARD:
        raise SystemExit("not 128 KB")
    entries = []
    for blk, off, e in dir_entries(old):
        pe = parse_entry(e)
        if pe["name"]:
            entries.append((blk, off, pe))
    if not entries:
        raise SystemExit("no directory entries found in source")
    # data blocks from the old chain; FAT in the source may be empty, so follow the entry order
    img = blank_card()
    for blk, off, pe in entries:
        blocks = [img[n * BLOCK:(n + 1) * BLOCK] for n in []]  # placeholder
        # the source's FAT is empty; the entry's first block + size is all we have,
        # and its blocks are stored in the contiguous area ending at 'first'
        first, size = pe["first"], pe["size"]
        src_blocks = []
        for i in range(size):
            n = first - i
            if n < 0:
                break
            src_blocks.append(old[n * BLOCK:(n + 1) * BLOCK])
        if len(src_blocks) != size:
            raise SystemExit("incomplete data for %s" % pe["name"])
        write_entry(img, pe["name"], src_blocks, pe["stamp"], pe["type"], pe["header"])
        print("repaired %r: %d block(s) at %s" % (pe["name"], size, first))
    open(dst, "wb").write(img)
    print("wrote", dst)


def cmd_list(path):
    img = open(path, "rb").read()
    root = img[ROOT * BLOCK:(ROOT + 1) * BLOCK]
    print("size=%d blocks=%d formatted=%s" % (len(img), len(img) // BLOCK,
          root[:16] == b"\x55" * 16))
    if root[:16] != b"\x55" * 16:
        print("root block is not a VMU format marker; entries below are best-effort")
    print("root stamp:", bcd_str(root[0x30:0x38]))
    for blk, off, e in dir_entries(img):
        pe = parse_entry(e)
        print("  block %d +0x%02x type=0x%02x first=%d size=%d hdr=%d name=%r stamp=%s"
              % (blk, off, pe["type"], pe["first"], pe["size"], pe["header"],
                 pe["name"], bcd_str(pe["stamp"])))
    for n in range(256):
        if fat_get(img, n) != FREE:
            pass


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("format"); p.add_argument("out")
    p = sub.add_parser("list"); p.add_argument("image")
    p = sub.add_parser("repair"); p.add_argument("src"); p.add_argument("dst")
    a = ap.parse_args()
    if a.cmd == "format":
        open(a.out, "wb").write(blank_card())
        print("wrote blank card", a.out)
    elif a.cmd == "list":
        cmd_list(a.image)
    elif a.cmd == "repair":
        repair(a.src, a.dst)


if __name__ == "__main__":
    main()
