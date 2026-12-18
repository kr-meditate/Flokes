"""연두 풀 + 연갈색 흙 바닥 타일 시안 (16x16).

모서리 매칭(코너 4칸이 풀인지 흙인지) 방식 16장 + 풀 변형 2장, 흙 변형 1장.
경계는 타일 전체에 걸친 하나의 연속 필드로 계산하므로 어떤 조합으로 붙여도 이어진다.

실행: python tools/make_teal_tiles.py
결과: tools/preview/teal_tiles.png (원본 아틀라스), teal_tiles_x6.png, teal_demo_x4.png
"""
import random
from pathlib import Path

from PIL import Image

T = 16
# 연두 풀 + 연갈색 흙 (Resurrect 64 밖의 색, 사용자가 고른 방향)
C = {
    "g_base": "3f7a35", "g_dark": "2b5a2e", "g_light": "5c9a3c", "g_tip": "86bb4c",
    "d_base": "c4974f", "d_dark": "a2783e", "d_light": "e2bd66", "d_deep": "6e4a33",
    "w_base": "2d5e94", "w_dark": "1f4474", "w_light": "4f86c0",
}
RGB = {k: (int(v[0:2], 16), int(v[2:4], 16), int(v[4:6], 16), 255) for k, v in C.items()}

# 16px 주기로 반복되는 블록 노이즈 (경계를 들쭉날쭉하게)
_r = random.Random(11)
NOISE = [[_r.uniform(-1, 1) for _ in range(8)] for _ in range(8)]


def noise(x, y):
    # 4px 격자 값을 부드럽게 보간 + 1px 톱니 (풀잎이 삐죽 나온 느낌)
    gx, gy = x / 4.0, y / 4.0
    x0, y0 = int(gx // 1), int(gy // 1)
    fx, fy = gx - x0, gy - y0
    n = lambda a, b: NOISE[b % 8][a % 8]
    top = n(x0, y0) + (n(x0 + 1, y0) - n(x0, y0)) * fx
    bot = n(x0, y0 + 1) + (n(x0 + 1, y0 + 1) - n(x0, y0 + 1)) * fx
    smooth = top + (bot - top) * fy
    tooth = 0.3 if x % 3 == 1 else 0.0
    return smooth + tooth


def field(corners, x, y):
    """corners = (tl, tr, bl, br) 0/1. 타일 안 (x, y) 픽셀(-1..16 허용)의 풀 값."""
    tl, tr, bl, br = corners
    u, v = (x + 0.5) / T, (y + 0.5) / T
    if tl == br and tr == bl and tl != tr:
        # 대각선 두 칸만 풀: 쌍선형 보간은 가운데가 애매해지므로 모서리별 원 두 개로 그린다.
        # 타일 가장자리에서는 쌍선형과 값이 같아서 이웃 타일과 그대로 이어진다.
        pts = [(0, 0), (1, 1)] if tl else [(1, 0), (0, 1)]
        base = max(1 - ((u - a) ** 2 + (v - b) ** 2) ** 0.5 for a, b in pts)
    else:
        top = tl + (tr - tl) * u
        bot = bl + (br - bl) * u
        base = top + (bot - top) * v
    return base + 0.22 * noise(x, y)


def is_grass(corners, x, y):
    if all(corners):
        return True
    if not any(corners):
        return False
    if field(corners, x, y) > 0.5:
        return True
    # 풀 속에 외따로 남는 흙 한 칸은 풀로 메운다
    around = sum(field(corners, x + dx, y + dy) > 0.5 for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
    return around >= 3


def tile(corners, seed):
    r = random.Random(seed)
    g = lambda x, y: is_grass(corners, x, y)
    img = Image.new("RGBA", (T, T))
    px = [[None] * T for _ in range(T)]
    for y in range(T):
        for x in range(T):
            if g(x, y):
                # 풀: 흙과 맞닿은 가장자리는 진하게
                edge = not (g(x - 1, y) and g(x + 1, y) and g(x, y - 1) and g(x, y + 1))
                px[y][x] = "g_dark" if edge else "g_base"
            else:
                # 흙: 바로 위가 풀이면 그림자
                if g(x, y - 1):
                    px[y][x] = "d_deep"
                elif g(x, y - 2) or g(x - 1, y - 1) or g(x + 1, y - 1):
                    px[y][x] = "d_dark"
                else:
                    px[y][x] = "d_base"

    def put(x, y, c, need):
        x %= T; y %= T
        if px[y][x] == need:
            px[y][x] = c

    # 풀포기: 가운데 잎 + 양옆으로 벌어진 잎 (안쪽 풀에만)
    for _ in range(r.choice([0, 1, 1, 2])):
        x, y = r.randrange(2, T - 2), r.randrange(3, T - 1)
        if all(px[y + dy][x + dx] == "g_base" for dx in (-2, -1, 0, 1, 2) for dy in (-3, -2, -1, 0, 1)):
            for dx, dy, c in [(0, -2, "g_tip"), (0, -1, "g_light"), (0, 0, "g_light"),
                              (-2, -2, "g_light"), (-1, -1, "g_light"), (-1, 0, "g_light"),
                              (2, -1, "g_light"), (1, 0, "g_light"),
                              (-1, 1, "g_dark"), (0, 1, "g_dark"), (1, 1, "g_dark")]:
                put(x + dx, y + dy, c, "g_base")
    for _ in range(14):  # 촘촘한 풀 질감: 진한 점 + 밝은 점
        x, y = r.randrange(T), r.randrange(T)
        put(x, y, "g_dark", "g_base")
        put(x, y - 1, "g_light", "g_base")
    for _ in range(4):
        put(r.randrange(T), r.randrange(T), "g_light", "g_base")
    # 흙: 촘촘한 얼룩 + 작은 꽃잎(밝은 십자)
    for _ in range(12):
        put(r.randrange(T), r.randrange(T), "d_dark", "d_base")
    for _ in range(2):
        x, y = r.randrange(1, T - 1), r.randrange(1, T - 1)
        for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
            put(x + dx, y + dy, "d_light", "d_base")
        put(x, y + 2, "d_dark", "d_base")

    for y in range(T):
        for x in range(T):
            img.putpixel((x, y), RGB[px[y][x]])
    return img


def water_tile(corners, seed):
    """풀(1)과 물(0) 경계 타일. 풀 가장자리 바깥으로 흙 둑이 살짝 보이다가 물로 이어진다."""
    r = random.Random(seed)
    g = lambda x, y: is_grass(corners, x, y)

    def kind(x, y):
        k = raw_kind(x, y)
        if k == "bank":  # 물 속에 외따로 튀어나온 둑 조각은 물로
            around = [raw_kind(x + dx, y + dy) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))]
            if around.count("water") >= 3:
                return "water"
        return k

    def raw_kind(x, y):
        if g(x, y):
            return "grass"
        if any(corners) and (field(corners, x, y) > 0.3 or g(x, y - 1) or g(x, y - 2) or g(x, y - 3)):
            return "bank"  # 둑: 풀 둘레 + 풀 아래쪽은 둑 옆면이 조금 더 두껍게 보인다
        return "water"

    px = [[None] * T for _ in range(T)]
    for y in range(T):
        for x in range(T):
            k = kind(x, y)
            near = [kind(x + dx, y + dy) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))]
            if k == "grass":
                px[y][x] = "g_dark" if any(n != "grass" for n in near) else "g_base"
            elif k == "bank":
                px[y][x] = "d_dark" if "water" in near else "d_base"
            else:
                px[y][x] = "w_dark" if kind(x, y - 1) == "bank" else "w_base"

    def put(x, y, c, need):
        x %= T; y %= T
        if px[y][x] == need:
            px[y][x] = c

    for _ in range(r.choice([0, 1, 1])):  # 풀포기 (색 수를 맞추려고 끝 색은 빼고)
        x, y = r.randrange(2, T - 2), r.randrange(3, T - 1)
        if all(px[y + dy][x + dx] == "g_base" for dx in (-2, -1, 0, 1, 2) for dy in (-3, -2, -1, 0, 1)):
            for dx, dy, c in [(0, -2, "g_light"), (0, -1, "g_light"), (0, 0, "g_light"),
                              (-2, -2, "g_light"), (-1, -1, "g_light"), (-1, 0, "g_light"),
                              (2, -1, "g_light"), (1, 0, "g_light"),
                              (-1, 1, "g_dark"), (0, 1, "g_dark"), (1, 1, "g_dark")]:
                put(x + dx, y + dy, c, "g_base")
    for _ in range(3):  # 물결: 밝은 가로줄 + 아래 진한 점
        x, y = r.randrange(T), r.randrange(T)
        if all(px[y][(x + d) % T] == "w_base" for d in range(4)):
            for d in range(3):
                put(x + d, y, "w_light", "w_base")
            put(x + 1, y + 1, "w_dark", "w_base")
    for _ in range(3):
        put(r.randrange(T), r.randrange(T), "w_dark", "w_base")

    img = Image.new("RGBA", (T, T))
    for y in range(T):
        for x in range(T):
            img.putpixel((x, y), RGB[px[y][x]])
    return img


def corners_of(i):  # 비트: TL=1, TR=2, BL=4, BR=8
    return (i & 1, (i >> 1) & 1, (i >> 2) & 1, (i >> 3) & 1)


def main():
    root = Path(__file__).resolve().parent.parent
    out = root / "tools" / "preview"
    out.mkdir(parents=True, exist_ok=True)

    tiles = {i: tile(corners_of(i), 100 + i) for i in range(16)}
    tiles["grass2"] = tile((1, 1, 1, 1), 7)
    tiles["grass3"] = tile((1, 1, 1, 1), 21)
    tiles["dirt2"] = tile((0, 0, 0, 0), 8)
    for k, t in tiles.items():
        n = len({p for p in t.get_flattened_data()})
        assert n <= 8, (k, n)

    # 아틀라스: 4x4 코너 타일 + 아래 줄에 변형 2장
    atlas = Image.new("RGBA", (4 * T, 5 * T), (0, 0, 0, 0))
    for i in range(16):
        atlas.paste(tiles[i], ((i % 4) * T, (i // 4) * T))
    atlas.paste(tiles["grass2"], (0, 4 * T))
    atlas.paste(tiles["grass3"], (T, 4 * T))
    atlas.paste(tiles["dirt2"], (2 * T, 4 * T))
    atlas.save(out / "teal_tiles.png")
    atlas.resize((atlas.width * 6, atlas.height * 6), Image.NEAREST).save(out / "teal_tiles_x6.png")

    # 물가 아틀라스: 풀/물 코너 타일 16장 + 물 변형 1장
    wtiles = {i: water_tile(corners_of(i), 300 + i) for i in range(16)}
    wtiles["water2"] = water_tile((0, 0, 0, 0), 9)
    for k, t in wtiles.items():
        n = len({p for p in t.get_flattened_data()})
        assert n <= 8, ("water", k, n)
    watlas = Image.new("RGBA", (4 * T, 5 * T), (0, 0, 0, 0))
    for i in range(16):
        watlas.paste(wtiles[i], ((i % 4) * T, (i // 4) * T))
    watlas.paste(wtiles["water2"], (0, 4 * T))
    watlas.save(out / "water_tiles.png")
    watlas.resize((watlas.width * 6, watlas.height * 6), Image.NEAREST).save(out / "water_tiles_x6.png")

    # 데모 맵: 코너 격자 값 0=흙, 1=풀, 2=물. 물은 항상 풀로 둘러싼다.
    W, H = 20, 12
    r = random.Random(3)
    cg = [[1] * (W + 1) for _ in range(H + 1)]
    dirt = [(3, 3, 2.6), (8, 1, 2.0), (16, 10, 3.0), (2, 11, 2.2)]
    pond = [(13, 4, 3.3), (10, 6, 2.0)]
    for y in range(H + 1):
        for x in range(W + 1):
            if any((x - bx) ** 2 + (y - by) ** 2 * 1.2 < rr * rr for bx, by, rr in dirt):
                cg[y][x] = 0
            if any((x - bx) ** 2 + (y - by) ** 2 * 1.3 < rr * rr for bx, by, rr in pond):
                cg[y][x] = 2
    for y in range(H + 1):  # 물 둘레 한 칸은 풀로
        for x in range(W + 1):
            if cg[y][x] == 2:
                for dy in (-1, 0, 1):
                    for dx in (-1, 0, 1):
                        if 0 <= y + dy <= H and 0 <= x + dx <= W and cg[y + dy][x + dx] == 0:
                            cg[y + dy][x + dx] = 1
    demo = Image.new("RGBA", (W * T, H * T))
    for y in range(H):
        for x in range(W):
            cs = [cg[y][x], cg[y][x + 1], cg[y + 1][x], cg[y + 1][x + 1]]
            assert not (0 in cs and 2 in cs), (x, y)
            if 2 in cs:
                i = sum((c == 1) << b for b, c in enumerate(cs))
                t = wtiles[i]
                if i == 0 and r.random() < 0.4:
                    t = wtiles["water2"]
            else:
                i = sum((c == 1) << b for b, c in enumerate(cs))
                t = tiles[i]
                if i == 15:
                    t = r.choice([tiles[15], tiles["grass2"], tiles["grass3"]])
                if i == 0 and r.random() < 0.35:
                    t = tiles["dirt2"]
            demo.paste(t, (x * T, y * T))
    demo.resize((demo.width * 4, demo.height * 4), Image.NEAREST).save(out / "teal_demo_x4.png")
    print("ok")


if __name__ == "__main__":
    main()
