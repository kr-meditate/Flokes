"""ground_tiles.png로 TileSet을 만들고 main 씬 Ground 레이어에 풀/흙/연못을 깐다.

1) assets/tiles/ground_tileset.tres 생성 (물이 있는 모서리 칸마다 8x8 충돌)
2) scenes/main.tscn의 Ground 노드 tile_set / tile_map_data 교체

코너 격자(타일 꼭짓점마다 0=흙, 1=풀, 2=물)를 정하고, 각 칸은 네 꼭짓점을 보고 타일을 고른다.
물과 흙은 한 칸에서 만나지 않게 물 둘레 한 칸은 항상 풀로 둔다.

실행: python tools/make_ground_tiles.py && python tools/paint_main_ground.py
"""
import base64
import random
import re
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TILESET = ROOT / "assets" / "tiles" / "ground_tileset.tres"
SCENE = ROOT / "scenes" / "main.tscn"

GRASS_VARIANTS = [(0, 4), (1, 4), (2, 4)]
DIRT_VARIANTS = [(3, 4), (4, 4)]
WATER_VARIANT = (5, 4)

# 칸 범위 (기존 바닥과 같게): x -21..20, y -16..15  → 꼭짓점 x -21..21, y -16..16
X0, X1, Y0, Y1 = -21, 20, -16, 15


def corner_value(x, y):
    """꼭짓점 (x, y)의 지형. 좌표 단위는 타일."""
    def blob(cx, cy, r, sy=1.0):
        return (x - cx) ** 2 + ((y - cy) * sy) ** 2 < r * r

    if blob(-8, 4.5, 3.6, 1.25) or blob(-5, 6, 2.2):
        return 2
    if (blob(6, 5, 3.2, 1.2) or blob(9, 3, 2.0) or blob(-6, -5, 2.6, 1.3)
            or blob(-1, -2, 1.6) or blob(14, -12, 3.0) or blob(-16, 11, 2.8)):
        return 0
    return 1


def build_corners():
    cg = {(x, y): corner_value(x, y) for x in range(X0, X1 + 2) for y in range(Y0, Y1 + 2)}
    for (x, y), v in list(cg.items()):  # 물 둘레 한 칸은 풀
        if v == 2:
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    if cg.get((x + dx, y + dy)) == 0:
                        cg[(x + dx, y + dy)] = 1
    return cg


def pick_tiles(cg):
    r = random.Random(7)
    cells = {}
    for y in range(Y0, Y1 + 1):
        for x in range(X0, X1 + 1):
            cs = [cg[(x, y)], cg[(x + 1, y)], cg[(x, y + 1)], cg[(x + 1, y + 1)]]
            i = sum((c == 1) << b for b, c in enumerate(cs))
            if 2 in cs:
                atlas = (4 + i % 4, i // 4)
                if i == 0 and r.random() < 0.4:
                    atlas = WATER_VARIANT
            else:
                atlas = (i % 4, i // 4)
                if i == 15 and r.random() < 0.6:
                    atlas = r.choice(GRASS_VARIANTS)
                if i == 0 and r.random() < 0.5:
                    atlas = r.choice(DIRT_VARIANTS)
            cells[(x, y)] = atlas
    return cells


def encode(cells):
    b = struct.pack("<H", 0)
    for (x, y), (ax, ay) in sorted(cells.items(), key=lambda k: (k[0][1], k[0][0])):
        b += struct.pack("<hhHHHH", x, y, 0, ax, ay, 0)
    return base64.b64encode(b).decode()


def write_tileset():
    quad = {  # 모서리 비트 → 그 모서리의 8x8 사각형 (타일 중심 기준)
        0: "-8, -8, 0, -8, 0, 0, -8, 0",
        1: "0, -8, 8, -8, 8, 0, 0, 0",
        2: "-8, 0, 0, 0, 0, 8, -8, 8",
        3: "0, 0, 8, 0, 8, 8, 0, 8",
    }
    lines = []
    for ty in range(4):
        for tx in range(4):
            lines.append(f"{tx}:{ty}/0 = 0")
    for ax, ay in GRASS_VARIANTS + DIRT_VARIANTS:
        lines.append(f"{ax}:{ay}/0 = 0")
    for i in range(16):
        ax, ay = 4 + i % 4, i // 4
        lines.append(f"{ax}:{ay}/0 = 0")
        if i == 0:
            lines.append(f"{ax}:{ay}/0/physics_layer_0/polygon_0/points = PackedVector2Array(-8, -8, 8, -8, 8, 8, -8, 8)")
            continue
        k = 0
        for b in range(4):
            if not (i >> b) & 1:  # 이 모서리는 물
                lines.append(f"{ax}:{ay}/0/physics_layer_0/polygon_{k}/points = PackedVector2Array({quad[b]})")
                k += 1
    ax, ay = WATER_VARIANT
    lines.append(f"{ax}:{ay}/0 = 0")
    lines.append(f"{ax}:{ay}/0/physics_layer_0/polygon_0/points = PackedVector2Array(-8, -8, 8, -8, 8, 8, -8, 8)")
    TILESET.write_text(
        '[gd_resource type="TileSet" load_steps=3 format=3]\n\n'
        '[ext_resource type="Texture2D" path="res://assets/tiles/ground_tiles.png" id="1_tex"]\n\n'
        '[sub_resource type="TileSetAtlasSource" id="TileSetAtlasSource_ground"]\n'
        'texture = ExtResource("1_tex")\n' + "\n".join(lines) + "\n\n"
        "[resource]\n"
        "physics_layer_0/collision_layer = 1\n"
        "physics_layer_0/collision_mask = 1\n"
        'sources/0 = SubResource("TileSetAtlasSource_ground")\n',
        encoding="utf-8", newline="\n")


def patch_scene(data):
    s = SCENE.read_text(encoding="utf-8")
    ext = '[ext_resource type="TileSet" path="res://assets/tiles/ground_tileset.tres" id="3_ground"]'
    if 'id="3_ground"' not in s:
        s = s.replace('\n\n[sub_resource', f"\n{ext}\n\n[sub_resource", 1)
    head, rest = s.split('[node name="Ground"', 1)
    node, after = rest.split("\n\n", 1)
    node = re.sub(r'tile_map_data = PackedByteArray\("[^"]*"\)', f'tile_map_data = PackedByteArray("{data}")', node)
    node = node.replace('tile_set = ExtResource("2_tiles")', 'tile_set = ExtResource("3_ground")')
    SCENE.write_text(head + '[node name="Ground"' + node + "\n\n" + after, encoding="utf-8", newline="\n")


def main():
    write_tileset()
    cells = pick_tiles(build_corners())
    patch_scene(encode(cells))
    print("ok", len(cells), "cells")


if __name__ == "__main__":
    main()
