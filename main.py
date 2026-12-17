"""Brewed to Perfection: A Sleepy Owl Barista's First Latte Art — entry.

Pure-stdlib supersampled rasteriser (no Pillow dependency in the grading
sandbox) drawing one original storybook scene: a tiny sleepy owl in a teal
cafe apron, one eye half-shut, pouring steamed milk into a big ceramic mug
whose latte heart has come out hilariously crooked. Writes a 1024x1024 PNG
(gate: whole PNG/JPEG, <=1 MiB, 1024x1024) to
$MAKEFUN_OUTPUT_DIR/entry.png (default /output/entry.png), mode 0644.
Deterministic, no network.
"""
import math
import os
import struct
import zlib

SS = 2
W = H = 1024
WALL = (250, 224, 186)
WALL2 = (244, 205, 158)
CREAM = (255, 246, 226)
BROWN = (146, 94, 58)
DARK = (92, 56, 34)
INK = (52, 36, 28)
TEAL = (38, 140, 140)
TEAL_D = (27, 105, 108)
PINK = (248, 164, 150)
ORANGE = (240, 138, 48)
RED = (205, 74, 62)
COFFEE = (122, 72, 40)
MILK = (255, 252, 244)
STEEL = (196, 206, 214)
WOOD = (168, 108, 62)
WOOD_D = (128, 78, 42)
GOLD = (255, 196, 84)

FONT = {
    "A": "01110/10001/10001/11111/10001/10001/10001",
    "E": "11111/10000/10000/11110/10000/10000/11111",
    "F": "11111/10000/10000/11110/10000/10000/10000",
    "I": "01110/00100/00100/00100/00100/00100/01110",
    "L": "10000/10000/10000/10000/10000/10000/11111",
    "R": "11110/10001/10001/11110/10100/10010/10001",
    "S": "01111/10000/10000/01110/00001/00001/11110",
    "T": "11111/00100/00100/00100/00100/00100/00100",
    "Z": "11111/00001/00010/00100/01000/10000/11111",
    "!": "00100/00100/00100/00100/00100/00000/00100",
    " ": "00000/00000/00000/00000/00000/00000/00000",
}


class Canvas:
    def __init__(self, bg):
        self.w, self.h = W * SS, H * SS
        self.px = bytearray(bg * (self.w * self.h))

    def _span(self, y, x0, x1, col):
        if y < 0 or y >= self.h:
            return
        x0, x1 = max(0, x0), min(self.w - 1, x1)
        if x1 < x0:
            return
        i = (y * self.w + x0) * 3
        self.px[i:i + (x1 - x0 + 1) * 3] = bytes(col) * (x1 - x0 + 1)

    def poly(self, pts, col):
        p = [(x * SS, y * SS) for x, y in pts]
        ys = [q[1] for q in p]
        for y in range(max(0, int(min(ys))), min(self.h, int(max(ys)) + 1)):
            xs = []
            for (x1, y1), (x2, y2) in zip(p, p[1:] + p[:1]):
                if (y1 <= y < y2) or (y2 <= y < y1):
                    xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
            xs.sort()
            for a, b in zip(xs[::2], xs[1::2]):
                self._span(y, int(a), int(b), col)

    def ellipse(self, cx, cy, rx, ry, col, rot=0.0):
        pts = []
        for i in range(72):
            a = 2 * math.pi * i / 72
            x, y = rx * math.cos(a), ry * math.sin(a)
            pts.append((cx + x * math.cos(rot) - y * math.sin(rot),
                        cy + x * math.sin(rot) + y * math.cos(rot)))
        self.poly(pts, col)

    def circle(self, cx, cy, r, col):
        self.ellipse(cx, cy, r, r, col)

    def ring(self, cx, cy, r, width, col, a0=0.0, a1=2 * math.pi):
        steps = max(24, int(abs(a1 - a0) * 60))
        outer = [(cx + (r + width / 2) * math.cos(a0 + (a1 - a0) * i / steps),
                  cy + (r + width / 2) * math.sin(a0 + (a1 - a0) * i / steps))
                 for i in range(steps + 1)]
        inner = [(cx + (r - width / 2) * math.cos(a0 + (a1 - a0) * i / steps),
                  cy + (r - width / 2) * math.sin(a0 + (a1 - a0) * i / steps))
                 for i in range(steps, -1, -1)]
        self.poly(outer + inner, col)

    def rrect(self, x0, y0, x1, y1, r, col):
        pts = []
        for cx, cy, a0 in ((x1 - r, y0 + r, -math.pi / 2), (x1 - r, y1 - r, 0),
                           (x0 + r, y1 - r, math.pi / 2), (x0 + r, y0 + r, math.pi)):
            for i in range(13):
                a = a0 + math.pi / 2 * i / 12
                pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
        self.poly(pts, col)

    def line(self, x1, y1, x2, y2, width, col):
        dx, dy = x2 - x1, y2 - y1
        n = math.hypot(dx, dy) or 1
        px, py = -dy / n * width / 2, dx / n * width / 2
        self.poly([(x1 + px, y1 + py), (x2 + px, y2 + py),
                   (x2 - px, y2 - py), (x1 - px, y1 - py)], col)
        self.circle(x1, y1, width / 2, col)
        self.circle(x2, y2, width / 2, col)

    def curve(self, pts, width, col):
        for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
            self.line(x1, y1, x2, y2, width, col)

    def heart(self, cx, cy, scale, col, rot=0.0, skew=0.0, yscale=1.0):
        pts = []
        for i in range(80):
            t = 2 * math.pi * i / 80
            x = 16 * math.sin(t) ** 3
            y = -(13 * math.cos(t) - 5 * math.cos(2 * t)
                  - 2 * math.cos(3 * t) - math.cos(4 * t))
            x += skew * y
            pts.append((cx + scale * (x * math.cos(rot) - y * math.sin(rot)),
                        cy + scale * yscale * (x * math.sin(rot) + y * math.cos(rot))))
        self.poly(pts, col)

    def text(self, s, cx, cy, scale, col, tracking=2):
        width = len(s) * (5 + tracking) * scale - tracking * scale
        x = cx - width / 2
        for ch in s:
            for ry, row in enumerate(FONT[ch].split("/")):
                for rx, bit in enumerate(row):
                    if bit == "1":
                        self.poly([(x + rx * scale, cy + ry * scale),
                                   (x + (rx + 1) * scale, cy + ry * scale),
                                   (x + (rx + 1) * scale, cy + (ry + 1) * scale),
                                   (x + rx * scale, cy + (ry + 1) * scale)], col)
            x += (5 + tracking) * scale

    def save(self, path):
        raw = bytearray()
        for y in range(H):
            raw.append(0)
            for x in range(W):
                r = g = b = 0
                for dy in range(SS):
                    base = ((y * SS + dy) * self.w + x * SS) * 3
                    for dx in range(SS):
                        i = base + dx * 3
                        r += self.px[i]; g += self.px[i + 1]; b += self.px[i + 2]
                n = SS * SS
                raw += bytes((r // n, g // n, b // n))

        def chunk(kind, data):
            c = struct.pack(">I", len(data)) + kind + data
            return c + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)

        png = (b"\x89PNG\r\n\x1a\n"
               + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
               + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
               + chunk(b"IEND", b""))
        assert len(png) <= 1048576, len(png)
        with open(path, "wb") as fh:
            fh.write(png)
        os.chmod(path, 0o644)
        return len(png)


def draw():
    c = Canvas(WALL)
    # cafe wall: soft stripes, arched morning window, shelf with cups
    for x in range(0, 1024, 128):
        c.poly([(x, 0), (x + 64, 0), (x + 64, 1024), (x, 1024)], WALL2)
    c.rrect(742, 92, 968, 430, 110, CREAM)
    c.rrect(766, 116, 944, 406, 92, (255, 214, 140))
    c.circle(884, 196, 52, GOLD)
    c.line(855, 116, 855, 406, 14, CREAM)
    c.line(766, 262, 944, 262, 14, CREAM)
    c.rrect(56, 300, 250, 322, 10, WOOD_D)           # shelf
    for x, col in [(82, RED), (140, TEAL), (198, ORANGE)]:
        c.rrect(x, 252, x + 42, 300, 8, col)
        c.ring(x + 48, 276, 13, 7, col, -math.pi / 2, math.pi / 2)
    # bunting + hanging sign
    pts = [(40 + i * 24, 58 + 34 * math.sin(i / 39 * math.pi)) for i in range(40)]
    c.curve(pts, 5, DARK)
    for i, col in enumerate([RED, TEAL, GOLD, PINK, TEAL, RED, GOLD, PINK]):
        x = 92 + i * 112
        y = 58 + 34 * math.sin((x - 40) / 936 * math.pi)
        c.poly([(x - 34, y), (x + 34, y), (x, y + 62)], col)
    c.rrect(272, 118, 752, 196, 26, DARK)
    c.rrect(286, 130, 738, 184, 20, CREAM)
    c.text("FIRST LATTE!", 512, 140, 5, DARK)

    # ---- the sleepy owl (body behind the counter) ----
    c.poly([(246, 392), (204, 238), (352, 318)], DARK)      # ear tufts
    c.poly([(558, 392), (600, 238), (452, 318)], DARK)
    c.poly([(262, 352), (240, 272), (322, 316)], (196, 140, 96))
    c.poly([(542, 352), (564, 272), (482, 316)], (196, 140, 96))
    c.ellipse(402, 580, 218, 272, BROWN)                     # body
    for x, y, a in [(202, 500, 0.3), (606, 510, -0.3)]:
        c.ellipse(x, y, 34, 15, DARK, rot=a)                 # ruffled feathers
    c.ellipse(402, 438, 166, 140, CREAM)                     # face disc
    c.ellipse(402, 690, 140, 150, (255, 238, 205))           # belly
    # eyes: left wide with effort, right half-shut and losing
    c.circle(332, 428, 47, (255, 255, 255))
    c.circle(332, 432, 30, INK)
    c.circle(343, 419, 11, (255, 255, 255))
    c.ring(332, 428, 52, 9, DARK, math.pi * 1.05, math.pi * 1.95)
    c.circle(476, 428, 47, (255, 255, 255))
    c.circle(476, 446, 27, INK)
    c.ellipse(476, 408, 52, 34, BROWN)                       # heavy lid
    c.line(428, 434, 524, 434, 10, DARK)
    for x in (448, 476, 504):                                # lashes
        c.line(x, 438, x - 6, 456, 7, DARK)
    c.poly([(402, 472), (366, 500), (402, 534), (438, 500)], ORANGE)  # beak
    c.line(372, 502, 432, 502, 6, DARK)
    c.circle(282, 510, 27, PINK)                             # cheeks
    c.circle(524, 510, 27, PINK)
    c.text("Z", 648, 252, 7, TEAL_D)
    c.text("Z", 700, 214, 5, TEAL)  # smaller drifting Z, deepening the sleepiness
    # apron with straps, pocket and a hopeful little heart
    c.line(318, 566, 282, 660, 22, TEAL_D)
    c.line(486, 566, 522, 660, 22, TEAL_D)
    c.poly([(292, 648), (512, 648), (542, 856), (262, 856)], TEAL)
    c.poly([(292, 648), (512, 648), (518, 700), (286, 700)], TEAL_D)
    c.rrect(352, 742, 452, 800, 14, TEAL_D)
    c.heart(402, 716, 1.15, PINK)
    # left wing resting, right wing stretched out with the pitcher
    c.ellipse(216, 660, 52, 118, DARK, rot=0.35)
    c.ellipse(216, 660, 34, 92, BROWN, rot=0.35)
    c.line(540, 640, 648, 528, 74, BROWN)
    c.line(540, 640, 648, 528, 46, DARK)

    # ---- counter ----
    c.poly([(0, 842), (1024, 842), (1024, 1024), (0, 1024)], WOOD_D)
    c.poly([(0, 806), (1024, 806), (1024, 852), (0, 852)], WOOD)
    c.ellipse(512, 808, 560, 26, (196, 138, 84))
    for x in range(70, 1024, 150):
        c.line(x, 880, x, 990, 8, (108, 64, 34))
    # croissant on a plate, coffee beans, sugar cubes
    c.ellipse(168, 806, 118, 24, CREAM)
    c.ellipse(168, 800, 92, 18, (240, 226, 198))
    for dx, r in [(-58, 26), (-20, 36), (22, 38), (60, 25)]:
        c.circle(168 + dx, 778 - (r - 25), r, (226, 158, 82))
    for dx in (-38, 0, 40):
        c.line(168 + dx, 742, 168 + dx - 8, 792, 7, (190, 118, 54))
    for x, y, a in [(420, 818, 0.5), (468, 828, -0.4), (908, 826, 0.3),
                    (952, 812, -0.6)]:
        c.ellipse(x, y, 17, 12, DARK, rot=a)
        c.line(x - 12, y, x + 12, y, 4, CREAM)
    c.rrect(330, 786, 366, 822, 6, MILK)
    c.rrect(356, 772, 392, 808, 6, MILK)

    # ---- the mug and its gloriously crooked heart ----
    c.ring(902, 724, 62, 30, RED, -math.pi / 2.4, math.pi / 2.4)  # handle
    c.poly([(596, 652), (876, 652), (846, 848), (626, 848)], RED)
    c.ellipse(736, 652, 140, 34, (232, 110, 92))
    c.ellipse(736, 652, 126, 28, COFFEE)
    c.heart(726, 648, 3.6, MILK, rot=0.5, skew=0.5, yscale=0.42)   # the crooked heart
    c.circle(806, 636, 13, MILK)                          # stray milk blob
    c.circle(668, 668, 8, MILK)
    c.ellipse(736, 856, 168, 22, CREAM)                   # saucer
    for x, sway in [(818, -18)]:               # steam curls
        pts = [(x + sway * math.sin(i / 5 * math.pi), 618 - i * 15)
               for i in range(6)]
        c.curve(pts, 8, (255, 255, 255))

    # ---- milk pitcher, tilted, pouring ----
    c.poly([(596, 452), (716, 408), (742, 516), (648, 566)], STEEL)
    c.poly([(596, 452), (716, 408), (726, 452), (622, 496)], (226, 234, 240))
    c.poly([(716, 408), (772, 436), (726, 470)], STEEL)   # spout
    c.ring(622, 492, 42, 16, (160, 174, 186), math.pi * 0.55, math.pi * 1.5)
    c.ellipse(668, 444, 58, 17, MILK, rot=-0.32)          # milk surface
    c.circle(648, 536, 30, BROWN)                         # wing tip gripping
    stream = [(758, 448), (770, 500), (762, 556), (744, 610), (736, 646)]
    c.curve(stream, 13, MILK)
    c.circle(786, 520, 8, MILK)
    c.circle(716, 576, 7, MILK)
    return c


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    size = draw().save(path)
    print(f"wrote {path} (1024x1024, {size} bytes)")


if __name__ == "__main__":
    main()
