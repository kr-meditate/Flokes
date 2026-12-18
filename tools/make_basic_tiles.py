"""기본 탑다운 타일셋(16x16) PNG를 만든다.

규칙: Resurrect 64 팔레트만 사용, 타일당 최대 8색, 외곽선 #2e222f.
바닥 타일(풀, 흙, 돌, 물, 벽)은 이어 붙여도 이음새가 안 보이도록 가장자리에 외곽선을 두지 않는다.
울타리처럼 바닥 위에 올라가는 오브젝트 타일만 외곽선을 쓴다.

실행: python tools/make_basic_tiles.py
결과: assets/tiles/basic_tiles.png (8x2 타일)
      tools/preview/basic_tiles_x4.png (4배 확대 미리보기, Godot는 무시)
"""
import random
from pathlib import Path

from PIL import Image

T = 16
COLS, ROWS = 8, 2

# Resurrect 64 (https://lospec.com/palette-list/resurrect-64) 중 쓰는 색
OUTLINE = "2e222f"
P = {
    "outline": OUTLINE,
    "g_dark": "165a4c", "g_base": "239063", "g_light": "1ebc73", "g_hi": "91db69",
    "flower_y": "f9c22b", "flower_w": "ffffff", "flower_r": "e83b3b",
    "d_deep": "7a3045", "d_dark": "9e4539", "d_base": "cd683d", "d_light": "e6904e", "d_hi": "fbb954",
    "s_dark": "625565", "s_mortar": "7f708a", "s_base": "9babb2", "s_light": "c7dcd0",
    "p_deep": "694f62", "p_dark": "7a3045", "p_base": "9e4539", "p_light": "cd683d", "p_hi": "ab947a",
    "w_deep": "4d65b4", "w_base": "4d9be6", "w_light": "8fd3ff", "w_spark": "ffffff",
    "wall_dark": "3e3546",
}


def rgb(name):
    h = P[name]
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), 255)


class Tile:
    def __init__(self, fill=None):
        self.px = [[rgb(fill) if fill else (0, 0, 0, 0) for _ in range(T)] for _ in range(T)]

    def set(self, x, y, c):
        if 0 <= x < T and 0 <= y < T:
            self.px[y][x] = rgb(c)

    def rect(self, x0, y0, x1, y1, c):  # 끝 포함
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                self.set(x, y, c)

    def wrap(self, x, y, c):  # 타일 경계를 넘으면 반대편에 찍는다 (이음새 없는 무늬)
        self.px[y % T][x % T] = rgb(c)

    def colors(self):
        return {p for row in self.px for p in row if p[3] > 0}


# ---------- 바닥 ----------

def grass(seed, extra=None):
    r = random.Random(seed)
    t = Tile("g_base")
    for _ in range(14):  # 밝은 얼룩
        x, y = r.randrange(T), r.randrange(T)
        t.wrap(x, y, "g_light"); t.wrap(x + 1, y, "g_light")
    for _ in range(7):  # 풀잎: 아래 진한 점 + 위 밝은 점
        x, y = r.randrange(T), r.randrange(T)
        t.wrap(x, y + 1, "g_dark"); t.wrap(x, y, "g_hi")
    if extra == "tufts":
        for x, y in [(3, 5), (11, 10), (7, 13)]:
            for dx, h in [(-1, 1), (0, 2), (1, 1)]:
                for k in range(h):
                    t.wrap(x + dx, y - k, "g_hi" if k == h - 1 else "g_light")
                t.wrap(x + dx, y + 1, "g_dark")
    if extra == "flowers":
        for (x, y), c in [((3, 4), "flower_y"), ((11, 6), "flower_w"), ((6, 11), "flower_r"), ((13, 13), "flower_y")]:
            t.wrap(x, y + 1, "g_dark")
            t.wrap(x - 1, y, c); t.wrap(x + 1, y, c); t.wrap(x, y - 1, c); t.wrap(x, y + 1, c)
            t.wrap(x, y, "flower_y" if c != "flower_y" else "flower_w")
    return t


def dirt(seed):
    r = random.Random(seed)
    t = Tile("p_base")
    for _ in range(18):
        x, y = r.randrange(T), r.randrange(T)
        t.wrap(x, y, "p_light")
    for _ in range(10):
        x, y = r.randrange(T), r.randrange(T)
        t.wrap(x, y, "p_dark")
    for _ in range(4):  # 작은 자갈: 밝은 윗면 + 그림자
        x, y = r.randrange(T), r.randrange(T)
        t.wrap(x, y, "p_hi"); t.wrap(x + 1, y, "p_light"); t.wrap(x, y + 1, "p_deep"); t.wrap(x + 1, y + 1, "p_dark")
    return t


def stone_floor():
    # 8x8 판석 4장, 줄눈은 오른쪽/아래쪽에만 둬서 이어 붙이면 격자가 된다
    t = Tile("s_base")
    for oy in (0, 8):
        for ox in (0, 8):
            t.rect(ox, oy + 7, ox + 7, oy + 7, "s_mortar")
            t.rect(ox + 7, oy, ox + 7, oy + 7, "s_mortar")
            t.rect(ox, oy, ox + 6, oy, "s_light")  # 윗면 하이라이트
            t.rect(ox, oy, ox, oy + 6, "s_light")
            t.set(ox + 6, oy + 6, "s_dark")
            t.set(ox + 5, oy + 6, "s_dark")
    t.set(3, 3, "s_mortar"); t.set(12, 10, "s_mortar"); t.set(10, 3, "s_light")
    return t


def water(phase):
    t = Tile("w_base")
    r = random.Random(40 + phase)
    for _ in range(12):
        x, y = r.randrange(T), r.randrange(T)
        t.wrap(x, y, "w_deep"); t.wrap(x + 1, y, "w_deep")
    waves = [(2, 3), (9, 7), (4, 12), (12, 14)] if phase == 0 else [(4, 4), (11, 9), (1, 10), (8, 14)]
    for x, y in waves:
        for dx in range(4):
            t.wrap(x + dx, y, "w_light")
        t.wrap(x + 1, y + 1, "w_deep"); t.wrap(x + 2, y + 1, "w_deep")
    sx, sy = (12, 2) if phase == 0 else (6, 1)
    t.wrap(sx, sy, "w_spark")
    return t


# ---------- 벽 / 울타리 ----------

def wall_top():
    # 위에서 본 벽 윗면: 어두운 돌 + 가로 줄눈
    t = Tile("s_dark")
    for y in (5, 11):
        t.rect(0, y, 15, y, "wall_dark")
    for x, y in [(3, 0), (11, 0), (7, 6), (15, 6), (3, 12), (11, 12)]:
        t.rect(x, y, x, y + 4, "wall_dark")
    for x, y in [(1, 1), (9, 2), (5, 7), (13, 8), (2, 13), (8, 14)]:
        t.set(x, y, "s_mortar")
    return t


def wall_face():
    # 정면에서 보이는 벽돌면: 2줄 엇갈린 벽돌 + 바닥 그림자/외곽선
    t = Tile("s_base")
    rows = [(0, 4), (5, 9), (10, 13)]
    for i, (y0, y1) in enumerate(rows):
        t.rect(0, y1, 15, y1, "s_mortar")
        off = 0 if i % 2 == 0 else 4
        for x in (off + 3, off + 11):
            t.rect(x % T, y0, x % T, y1, "s_mortar")
        t.rect(0, y0, 15, y0, "s_light") if y0 > 0 else None
    t.rect(0, 0, 15, 0, "wall_dark")  # 윗면과 만나는 모서리
    t.rect(0, 14, 15, 14, "s_dark")
    t.rect(0, 15, 15, 15, "outline")
    return t


def _post(t, x0, y0, y1):
    # 폭 4px 기둥, 외곽선 포함
    t.rect(x0, y0, x0 + 3, y1, "outline")
    t.rect(x0 + 1, y0 + 1, x0 + 2, y1 - 1, "d_base")
    t.rect(x0 + 1, y0 + 1, x0 + 2, y0 + 1, "d_light")
    t.rect(x0 + 2, y0 + 2, x0 + 2, y1 - 1, "d_dark")


def _rail(t, y):
    t.rect(0, y, 15, y + 3, "outline")
    t.rect(0, y + 1, 15, y + 2, "d_base")
    t.rect(0, y + 1, 15, y + 1, "d_light")


def fence_h():
    t = Tile()
    _rail(t, 4)
    _rail(t, 9)
    _post(t, 6, 1, 14)
    t.rect(6, 14, 9, 14, "outline")
    return t


def fence_v():
    t = Tile()
    t.rect(6, 0, 9, 15, "outline")
    t.rect(7, 0, 8, 15, "d_base")
    t.rect(8, 0, 8, 15, "d_dark")
    for y in (2, 10):  # 가로대 끝이 살짝 보이게
        t.rect(5, y, 10, y + 3, "outline")
        t.rect(6, y + 1, 9, y + 2, "d_base")
        t.rect(6, y + 1, 9, y + 1, "d_light")
    return t


def fence_post():
    t = Tile()
    _post(t, 6, 3, 14)
    t.rect(7, 4, 8, 4, "d_hi")
    return t


TILES = {
    (0, 0): grass(1),
    (1, 0): grass(2, "tufts"),
    (2, 0): grass(3, "flowers"),
    (3, 0): dirt(7),
    (4, 0): stone_floor(),
    (5, 0): water(0),
    (6, 0): water(1),
    (0, 1): wall_top(),
    (1, 1): wall_face(),
    (2, 1): fence_h(),
    (3, 1): fence_v(),
    (4, 1): fence_post(),
}


def main():
    root = Path(__file__).resolve().parent.parent
    out = root / "assets" / "tiles"
    out.mkdir(parents=True, exist_ok=True)
    img = Image.new("RGBA", (COLS * T, ROWS * T), (0, 0, 0, 0))
    palette = {rgb(k) for k in P}
    for (cx, cy), tile in TILES.items():
        cols = tile.colors()
        assert len(cols) <= 8, f"tile {cx},{cy} has {len(cols)} colors"
        assert cols <= palette, f"tile {cx},{cy} uses off-palette colors"
        for y in range(T):
            for x in range(T):
                img.putpixel((cx * T + x, cy * T + y), tile.px[y][x])
    img.save(out / "basic_tiles.png")
    prev = root / "tools" / "preview"
    prev.mkdir(exist_ok=True)
    img.resize((img.width * 4, img.height * 4), Image.NEAREST).save(prev / "basic_tiles_x4.png")
    print("ok", {k: len(v.colors()) for k, v in TILES.items()})


if __name__ == "__main__":
    main()
