"""Build GladePix.ttf: Jersey 10 (OFL) with its em set to exactly 10 grid pixels,
so that sizes 20, 30, 40... land on the pixel grid and stay sharp.

Usage: font.py Jersey10-Regular.ttf sddm/fonts/GladePix.ttf [unit]
"""
import math
import struct
import sys
from functools import reduce
from pathlib import Path


def checksum(data):
    padded = bytes(data) + b"\0" * (-len(data) % 4)
    return sum(struct.unpack(f">{len(padded) // 4}I", padded)) & 0xFFFFFFFF


def main():
    if len(sys.argv) not in (3, 4):
        sys.exit(__doc__)
    src, dst = Path(sys.argv[1]), Path(sys.argv[2])
    data = bytearray(src.read_bytes())

    num_tables = struct.unpack(">H", data[4:6])[0]
    tables = {}
    for i in range(num_tables):
        entry = 12 + 16 * i
        tag, _chk, offset, length = struct.unpack(">4sIII", data[entry:entry + 16])
        tables[tag.decode("ascii")] = (offset, length, entry)

    head_off = tables["head"][0]
    upm = struct.unpack(">H", data[head_off + 18:head_off + 20])[0]
    num_metrics = struct.unpack(">H", data[tables["hhea"][0] + 34:tables["hhea"][0] + 36])[0]
    hmtx_off = tables["hmtx"][0]
    advances = [struct.unpack(">H", data[hmtx_off + 4 * i:hmtx_off + 4 * i + 2])[0] for i in range(num_metrics)]
    grid = reduce(math.gcd, advances)
    print(f"upm={upm} grid={grid} px/em={upm / grid}")

    unit = int(sys.argv[3]) if len(sys.argv) == 4 else grid
    struct.pack_into(">H", data, head_off + 18, unit * 10)

    name_off, name_len, _ = tables["name"]
    for old_name, new_name in (("Jersey 10", "Glade Pix"), ("Jersey10", "GladePix")):
        assert len(old_name) == len(new_name), "Replacement must preserve name table offsets"
        for enc in ("utf-16-be", "latin1"):
            data[name_off:name_off + name_len] = bytes(data[name_off:name_off + name_len]).replace(
                old_name.encode(enc), new_name.encode(enc)
            )

    struct.pack_into(">I", data, head_off + 8, 0)
    for offset, length, entry in tables.values():
        struct.pack_into(">I", data, entry + 4, checksum(data[offset:offset + length]))
    struct.pack_into(">I", data, head_off + 8, (0xB1B0AFBA - checksum(data)) & 0xFFFFFFFF)
    dst.write_bytes(data)


if __name__ == "__main__":
    main()
