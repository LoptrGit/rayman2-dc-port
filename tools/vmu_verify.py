# vmu_verify.py - structural check of a VMU card image
import struct
import sys

CARD = 131072
BLOCK = 512
ROOT = 255
FAT_BLOCK = 254
DIR_FIRST = 253
DIR_LAST = 241
FREE = 0xFFFC
END = 0xFFFA


def fat(img, n):
    return struct.unpack_from("<H", img, FAT_BLOCK * BLOCK + n * 2)[0]


def main(path):
    img = open(path, "rb").read()
    problems = []
    if len(img) != CARD:
        problems.append("size %d != %d" % (len(img), CARD))
    root = img[ROOT * BLOCK:(ROOT + 1) * BLOCK]
    if root[:16] != b"\x55" * 16:
        problems.append("root block 255 has no 0x55 marker")
    total = struct.unpack_from("<H", root, 0x40)[0]
    save_blocks = struct.unpack_from("<H", root, 0x52)[0]
    print("root geometry: total=0x%04X save_blocks=%d" % (total, save_blocks))
    if total != 0xFF:
        # A VMS/VMI conversion can leave the geometry zeroed while the FAT/directory are valid.
        # Flycast (and this port) report the standard geometry instead, without touching the card.
        print("note: zeroed root geometry; Flycast and the port report standard media info "
              "without changing the card")
    # directory chain
    chain, n = [], DIR_FIRST
    seen = set()
    while n not in (END, FREE) and n < 256 and n not in seen:
        seen.add(n)
        chain.append(n)
        n = fat(img, n)
    if chain[:1] != [DIR_FIRST]:
        problems.append("directory chain does not start at 253")
    if n != END:
        problems.append("directory chain ends at %s, not 0xFFFA" % hex(n))
    # entries
    alloc = {}
    for blk in chain:
        base = blk * BLOCK
        for off in range(0, BLOCK, 32):
            e = img[base + off:base + off + 32]
            if e[0] == 0:
                continue
            first = struct.unpack_from("<H", e, 2)[0]
            size = struct.unpack_from("<H", e, 0x18)[0]
            name = e[4:16].decode("latin-1").rstrip("\x00 ")
            if size == 0 or first == 0:
                problems.append("%r: first=%d size=%d" % (name, first, size))
                continue
            blocks, cur = [], first
            for _ in range(size):
                if cur >= 256:
                    problems.append("%r: chain runs past block 255" % name)
                    break
                blocks.append(cur)
                cur = fat(img, cur)
            if len(blocks) != size:
                problems.append("%r: chain has %d of %d blocks" % (name, len(blocks), size))
            if cur not in (END,):
                problems.append("%r: chain does not end with 0xFFFA (got %s)" % (name, hex(cur)))
            for b in blocks:
                if b in alloc:
                    problems.append("%r: block %d also owned by %r" % (name, b, alloc[b]))
                alloc[b] = name
            print("entry %-12r type=0x%02x first=%3d size=%d blocks=%s"
                  % (name, e[0], first, size, blocks))
    print("directory chain:", chain)
    if problems:
        print("PROBLEMS:")
        for p in problems:
            print("  -", p)
        return 1
    print("OK: card structure consistent")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
