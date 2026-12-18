"""질감을 풍부하게 그린 바닥 타일 (16x16): 풀/흙 코너 타일 16장 + 풀/물 코너 타일 16장 + 변형.

경계 모양은 make_teal_tiles.py의 field/is_grass를 그대로 쓴다.
명암 얼룩은 16px 주기 노이즈라서 어떤 타일끼리 붙여도 얼룩이 이어진다.
디테일(풀잎, 풀포기, 꽃, 돌, 물결)은 타일 안에서 잘리지 않게 그린다.

아틀라스 배치 (8x6 칸):
  (0..3, 0..3) 풀/흙 코너 타일. 번호 i = TL*1 + TR*2 + BL*4 + BR*8 (1=풀), 위치 (i%4, i//4)
  (4..7, 0..3) 풀/물 코너 타일. 같은 번호 규칙, 위치 (4 + i%4, i//4)
  (0..2, 4) 풀 변형, (3..4, 4) 흙 변형, (5, 4) 물 변형

실행: python tools/make_ground_tiles.py
결과: assets/tiles/ground_tiles.png (게임용 아틀라스), tools/preview/ground_tiles.png, ground_tiles_x6.png, ground_demo_x4.png, ground_lit_x4.png
"""
import math
import random
from pathlib import Path

from PIL import Image

from make_teal_tiles import T, corners_of, field, is_grass

HEX = {
    # 풀: 어두운 쪽은 청록/남색으로, 밝은 쪽은 노란 연두로
    "g0": "17332a", "g1": "1f4a2e", "g2": "2b5e31", "g3": "3a7334", "g4": "4c8a37", "g5": "66a33e", "g6": "93c255",
    # 흙
    "d0": "4a3430", "d1": "6e4a33", "d2": "8e6639", "d3": "a8803f", "d4": "c19a4c", "d5": "d8b45c", "d6": "efd58a",
    # 돌, 꽃
    "s0": "5d5a62", "s1": "8d8a8f", "s2": "b9b6b2", "f0": "f3e9c6", "f1": "e8836b", "f2": "b5a3e0",
    # 물
    "w0": "142b4d", "w1": "1b3c69", "w2": "244f86", "w3": "28568f", "w4": "4580bd", "w5": "8fc0e6",
}
RGB = {k: (int(v[0:2], 16), int(v[2:4], 16), int(v[4:6], 16), 255) for k, v in HEX.items()}

# 16px 주기 노이즈 두 겹 (큰 얼룩 8px, 작은 얼룩 4px)
_r = random.Random(23)
N8 = [[_r.random() for _ in range(2)] for _ in range(2)]
N4 = [[_r.random() for _ in range(4)] for _ in range(4)]
N2 = [[_r.random() for _ in range(8)] for _ in range(8)]
BAYER = [[0, 2], [3, 1]]


def _lerp_grid(g, cell, x, y):
    n = len(g)
    gx, gy = x / cell, y / cell
    x0, y0 = math.floor(gx), math.floor(gy)
    fx, fy = gx - x0, gy - y0
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    v = lambda a, b: g[b % n][a % n]
    top = v(x0, y0) + (v(x0 + 1, y0) - v(x0, y0)) * fx
    bot = v(x0, y0 + 1) + (v(x0 + 1, y0 + 1) - v(x0, y0 + 1)) * fx
    return top + (bot - top) * fy


def tone(x, y):
    """0..1 명암 얼룩, 16px 주기."""
    return 0.5 * _lerp_grid(N8, 8, x, y) + 0.32 * _lerp_grid(N4, 4, x, y) + 0.18 * _lerp_grid(N2, 2, x, y)


def shade(x, y, ramp, lo, hi, dither=True):
    """tone을 ramp[lo..hi] 단계로 나누고 경계는 2x2 디더링 (dither=False면 매끈한 띠)."""
    steps = hi - lo
    t = tone(x % T, y % T) * steps
    if dither:
        t += (BAYER[y % 2][x % 2] + 0.5) / 4 - 0.5
    i = max(0, min(steps, round(t)))
    return ramp + str(lo + i)


class Canvas:
    def __init__(self):
        self.px = [[None] * T for _ in range(T)]
        self.kind = [[None] * T for _ in range(T)]

    def put(self, x, y, c, kinds):
        if 0 <= x < T and 0 <= y < T and self.kind[y][x] in kinds:
            self.px[y][x] = c
            return True
        return False

    def free(self, x, y, w, h, kind):
        return all(0 <= x + dx < T and 0 <= y + dy < T and self.kind[y + dy][x + dx] == kind
                   for dx in range(w) for dy in range(h))

    def image(self):
        img = Image.new("RGBA", (T, T))
        for y in range(T):
            for x in range(T):
                img.putpixel((x, y), RGB[self.px[y][x]])
        return img


# ---------- 디테일 ----------

def grass_detail(cv, r, dense=1.0):
    # 잔풀잎: 2~3px 세로획, 위는 밝고 아래는 어둡게
    for _ in range(int(26 * dense)):
        x, y = r.randrange(T), r.randrange(1, T)
        h = r.choice([2, 2, 3])
        hi = r.choice(["g4", "g5", "g5", "g6"])
        cv.put(x, y, "g1", {"grass"})
        for k in range(1, h):
            cv.put(x + (1 if k == 2 and r.random() < 0.4 else 0), y - k, hi if k == h - 1 else "g4", {"grass"})
    # 풀포기: 크기 다양하게
    for _ in range(r.choice([1, 1, 2, 2, 3])):
        size = r.choice(["s", "m", "m", "l"])
        if size == "s":
            shape = [(0, -1, "g5"), (-1, 0, "g4"), (1, 0, "g4"), (0, 0, "g5"), (-1, 1, "g1"), (0, 1, "g1"), (1, 1, "g1")]
        elif size == "m":
            shape = [(0, -3, "g6"), (-2, -2, "g5"), (0, -2, "g5"), (2, -2, "g5"), (-1, -1, "g5"), (0, -1, "g4"),
                     (1, -1, "g5"), (-2, 0, "g4"), (-1, 0, "g4"), (0, 0, "g3"), (1, 0, "g4"), (2, 0, "g4"),
                     (-2, 1, "g1"), (-1, 1, "g0"), (0, 1, "g0"), (1, 1, "g0"), (2, 1, "g1")]
        else:
            shape = [(-1, -4, "g6"), (1, -4, "g6"), (-2, -3, "g5"), (-1, -3, "g5"), (1, -3, "g5"), (2, -3, "g6"),
                     (-3, -2, "g5"), (-1, -2, "g4"), (0, -2, "g6"), (1, -2, "g4"), (3, -2, "g5"),
                     (-2, -1, "g4"), (-1, -1, "g4"), (0, -1, "g5"), (1, -1, "g4"), (2, -1, "g4"),
                     (-3, 0, "g3"), (-2, 0, "g4"), (-1, 0, "g3"), (0, 0, "g4"), (1, 0, "g3"), (2, 0, "g4"), (3, 0, "g3"),
                     (-3, 1, "g1"), (-2, 1, "g0"), (-1, 1, "g0"), (0, 1, "g0"), (1, 1, "g0"), (2, 1, "g0"), (3, 1, "g1")]
        xs = [d[0] for d in shape]; ys = [d[1] for d in shape]
        for _try in range(12):
            x, y = r.randrange(-min(xs), T - max(xs)), r.randrange(-min(ys), T - max(ys))
            if all(cv.kind[y + dy][x + dx] == "grass" for dx, dy, _ in shape):
                for dx, dy, c in shape:
                    cv.put(x + dx, y + dy, c, {"grass"})
                break
    # 가끔 작은 꽃
    if r.random() < 0.35:
        for _try in range(8):
            x, y = r.randrange(1, T - 1), r.randrange(1, T - 2)
            if cv.free(x - 1, y - 1, 3, 4, "grass"):
                c = r.choice(["f0", "f1", "f2"])
                for dx, dy in ((0, -1), (-1, 0), (1, 0), (0, 1)):
                    cv.put(x + dx, y + dy, c, {"grass"})
                cv.put(x, y, "d6", {"grass"})
                cv.put(x, y + 2, "g1", {"grass"})
                break


def dirt_detail(cv, r, dense=1.0):
    # 잔자갈/얼룩
    for _ in range(int(16 * dense)):
        x, y = r.randrange(T), r.randrange(T)
        cv.put(x, y, r.choice(["d2", "d2", "d3", "d5"]), {"dirt"})
    # 작은 꽃잎 무더기 (참고 이미지의 흩날린 잎)
    for _ in range(r.choice([1, 2, 2, 3])):
        x, y = r.randrange(1, T - 1), r.randrange(1, T - 2)
        if cv.free(x - 1, y - 1, 3, 4, "dirt"):
            for dx, dy in ((0, -1), (-1, 0), (1, 0), (0, 1)):
                cv.put(x + dx, y + dy, "d6", {"dirt"})
            cv.put(x, y, "d5", {"dirt"})
            cv.put(x - 1, y + 1, "d2", {"dirt"}); cv.put(x, y + 2, "d2", {"dirt"}); cv.put(x + 1, y + 1, "d2", {"dirt"})
    # 돌: 작은 것(2x1)과 큰 것(3x2)
    for _ in range(r.choice([0, 0, 0, 1])):
        big = r.random() < 0.4
        w, h = (3, 2) if big else (2, 1)
        for _try in range(8):
            x, y = r.randrange(1, T - w - 1), r.randrange(1, T - h - 2)
            if cv.free(x - 1, y - 1, w + 2, h + 3, "dirt"):
                for dx in range(w):
                    cv.put(x + dx, y, "s2", {"dirt"})
                    for dy in range(1, h):
                        cv.put(x + dx, y + dy, "s1", {"dirt"})
                    cv.put(x + dx, y + h, "s0", {"dirt"})
                    cv.put(x + dx, y + h + 1, "d1", {"dirt"})
                break


def water_detail(cv, r):
    for _ in range(4):  # 물결: 밝은 가로줄 + 아래 진한 줄
        for _try in range(6):
            x, y, n = r.randrange(T - 4), r.randrange(T - 1), r.choice([2, 3, 4])
            if cv.free(x, y, n, 2, "water"):
                for d in range(n):
                    cv.put(x + d, y, "w4", {"water"})
                    cv.put(x + d, y + 1, "w1", {"water"})
                break
    if r.random() < 0.5:  # 반짝임
        cv.put(r.randrange(T), r.randrange(T), "w5", {"water"})


# ---------- 타일 ----------

def ground_tile(corners, seed, ox=0, oy=0):
    """풀(1)/흙(0). ox, oy는 노이즈 위상 (변형 타일이 같은 얼룩으로 보이지 않게)."""
    r = random.Random(seed)
    g = lambda x, y: is_grass(corners, x, y)
    cv = Canvas()
    for y in range(T):
        for x in range(T):
            if g(x, y):
                cv.kind[y][x] = "grass"
                rim = not (g(x - 1, y) and g(x + 1, y) and g(x, y - 1) and g(x, y + 1))
                below_rim = not g(x, y + 1) or not g(x, y + 2)
                cv.px[y][x] = "g1" if rim else ("g2" if below_rim else shade(x + ox, y + oy, "g", 2, 4))
            else:
                cv.kind[y][x] = "dirt"
                if g(x, y - 1):
                    cv.px[y][x] = "d0"; cv.kind[y][x] = "edge"
                elif g(x, y - 2):
                    cv.px[y][x] = "d1"; cv.kind[y][x] = "edge"
                elif g(x, y - 3) or g(x - 1, y - 1) or g(x + 1, y - 1):
                    cv.px[y][x] = "d2"; cv.kind[y][x] = "edge"
                else:
                    cv.px[y][x] = shade(x + ox, y + oy, "d", 3, 5, dither=False)
    grass_detail(cv, r)
    dirt_detail(cv, r)
    return cv.image()


def water_tile(corners, seed, ox=0, oy=0):
    """풀(1)/물(0). 풀 가장자리 바깥으로 흙 둑이 보이다 물로 이어진다."""
    r = random.Random(seed)
    g = lambda x, y: is_grass(corners, x, y)

    def raw(x, y):
        if g(x, y):
            return "grass"
        if any(corners) and (field(corners, x, y) > 0.3 or g(x, y - 1) or g(x, y - 2) or g(x, y - 3)):
            return "bank"
        return "water"

    def kind(x, y):
        k = raw(x, y)
        if k == "bank" and [raw(x + dx, y + dy) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))].count("water") >= 3:
            return "water"
        return k

    cv = Canvas()
    for y in range(T):
        for x in range(T):
            k = kind(x, y)
            near = [kind(x + dx, y + dy) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))]
            cv.kind[y][x] = k
            if k == "grass":
                rim = any(n != "grass" for n in near)
                cv.px[y][x] = "g1" if rim else shade(x + ox, y + oy, "g", 2, 4)
            elif k == "bank":
                if "water" in near:
                    cv.px[y][x] = "d1"
                elif kind(x, y - 1) == "grass":
                    cv.px[y][x] = "d2"
                else:
                    cv.px[y][x] = "d4" if kind(x, y + 1) == "bank" else "d3"
            else:
                d = 0  # 둑에서 멀어질수록 깊은 색이 옅어진다
                if kind(x, y - 1) == "bank":
                    cv.px[y][x] = "w0"
                elif kind(x, y - 2) == "bank" or "bank" in near:
                    cv.px[y][x] = "w1"
                else:
                    cv.px[y][x] = shade(x + ox, y + oy, "w", 2, 3, dither=False)
    grass_detail(cv, r, dense=0.8)
    water_detail(cv, r)
    return cv.image()


# ---------- 미리보기 ----------

def light(img, lights, amb=(0.22, 0.26, 0.40)):
    W, H = img.size
    src = img.convert("RGB").load()
    out = Image.new("RGB", (W, H)); o = out.load()
    for y in range(H):
        for x in range(W):
            lr, lg, lb = amb
            for (cx, cy), rad, (cr, cg, cb) in lights:
                d = math.hypot(x - cx, y - cy) / rad
                if d < 1:
                    f = (1 - d * d) ** 2
                    lr += cr * f; lg += cg * f; lb += cb * f
            o[x, y] = tuple(min(255, int(c * m)) for c, m in zip(src[x, y], (lr, lg, lb)))
    return out


def main():
    out = Path(__file__).resolve().parent / "preview"
    out.mkdir(exist_ok=True)

    gt = {i: ground_tile(corners_of(i), 100 + i) for i in range(16)}
    gv = [gt[15]] + [ground_tile((1, 1, 1, 1), s, ox, oy) for s, ox, oy in ((7, 5, 3), (21, 11, 9), (33, 3, 12))]
    dv = [gt[0]] + [ground_tile((0, 0, 0, 0), s, ox, oy) for s, ox, oy in ((8, 7, 2), (41, 13, 6))]
    wt = {i: water_tile(corners_of(i), 300 + i) for i in range(16)}
    wv = [wt[0], water_tile((0, 0, 0, 0), 9, 6, 10)]

    atlas = Image.new("RGBA", (8 * T, 6 * T), (0, 0, 0, 0))
    for i in range(16):
        atlas.paste(gt[i], ((i % 4) * T, (i // 4) * T))
        atlas.paste(wt[i], ((4 + i % 4) * T, (i // 4) * T))
    for k, t in enumerate(gv[1:] + dv[1:] + wv[1:]):
        atlas.paste(t, (k * T, 4 * T))
    atlas.save(out / "ground_tiles.png")
    assets = Path(__file__).resolve().parent.parent / "assets" / "tiles"
    assets.mkdir(parents=True, exist_ok=True)
    atlas.save(assets / "ground_tiles.png")  # 게임에서 쓰는 아틀라스
    atlas.resize((atlas.width * 6, atlas.height * 6), Image.NEAREST).save(out / "ground_tiles_x6.png")

    # 데모 맵: 0=흙, 1=풀, 2=물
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
    for y in range(H + 1):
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
            i = sum((c == 1) << b for b, c in enumerate(cs))
            if 2 in cs:
                t = r.choice(wv) if i == 0 else wt[i]
            else:
                t = r.choice(gv) if i == 15 else (r.choice(dv) if i == 0 else gt[i])
            demo.paste(t, (x * T, y * T))
    big = demo.resize((demo.width * 4, demo.height * 4), Image.NEAREST)
    big.save(out / "ground_demo_x4.png")
    lit = light(big, [((200, 200), 340, (1.15, 0.95, 0.6)), ((760, 470), 300, (1.05, 0.9, 0.6)),
                      ((1060, 620), 220, (0.95, 0.78, 0.5))])
    lit.save(out / "ground_lit_x4.png")
    print("ok")


if __name__ == "__main__":
    main()
