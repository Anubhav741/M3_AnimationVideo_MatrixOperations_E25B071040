"""Render the six-scene M3 matrix animation. Run with Python 3.10+ and FFmpeg."""
import argparse
from functools import cache
from itertools import groupby
from pathlib import Path
import subprocess
import sys

from PIL import Image, ImageColor, ImageDraw, ImageFont

FONTS = Path(__file__).with_name("fonts")
WIDTH, HEIGHT = 1920, 1080
SCALE = WIDTH / 1280
FPS, DURATION = 24, 300
NAME = "Anubhav Gupta"
STUDENT_ID = "E25B071040"

BG = "#101A23"
PANEL = "#172631"
CELL = "#203340"
RULE = "#344957"
WHITE = "#F4F8FA"
MUTED = "#ABC0CA"
CYAN = "#70D9ED"
AMBER = "#FFD18B"
MINT = "#A4EDBC"
LILAC = "#CDC1FF"

ITEMS = ("Cups", "Wraps", "Trays")
BOOTHS = ("North", "South")
PLANS = ("Standard", "Discount")
A = ((2, 1, 3), (1, 4, 2))
D = ((1, 2, 0), (0, 1, 2))
B = ((3, 2), (4, 3), (2, 1))
A_PLUS_D = tuple(tuple(a + d for a, d in zip(row, extra)) for row, extra in zip(A, D))
DOUBLE_A = tuple(tuple(2 * a for a in row) for row in A)


def products(i, j):
    return tuple(a * b for a, b in zip(A[i], (row[j] for row in B)))


C = tuple(tuple(sum(products(i, j)) for j in range(2)) for i in range(2))
INDEX_CHARACTERS = "0123456789ij"
INDEX_GLYPHS = "₀₁₂₃₄₅₆₇₈₉ᵢⱼ"
SUBSCRIPTS = str.maketrans(INDEX_CHARACTERS, INDEX_GLYPHS)
PLAIN_INDEX = str.maketrans(INDEX_GLYPHS, INDEX_CHARACTERS)
CHAPTERS = (
    (0, "The question"),
    (27, "Reading a matrix"),
    (74, "Addition and scaling"),
    (125, "Matrix multiplication"),
    (235, "Interpreting the result"),
    (272, "Recap and credits"),
    (300, ""),
)


def sub(value):
    return str(value).translate(SUBSCRIPTS)


def ease(t, start, duration=0.7):
    progress = min(1, max(0, (t - start) / duration))
    return progress * progress * (3 - 2 * progress)


@cache
def rgb(color):
    return ImageColor.getrgb(color)


def blend(base, target, p):
    return tuple(round(a + (b - a) * p) for a, b in zip(rgb(base), rgb(target)))


def px(value):
    return round(value * SCALE)


@cache
def font(size, bold):
    file = "LiberationSans-Bold.ttf" if bold else "LiberationSans-Regular.ttf"
    return ImageFont.truetype(str(FONTS / file), px(size))


class Canvas:
    def __init__(self):
        self.image = Image.new("RGB", (WIDTH, HEIGHT), BG)
        self.draw = ImageDraw.Draw(self.image)

    def text(self, x, y, value, size=24, color=WHITE, bold=False, anchor="lm"):
        value = str(value)
        if not any(glyph in value for glyph in INDEX_GLYPHS):
            self.draw.text((px(x), px(y)), value, font=font(size, bold),
                           fill=color, anchor=anchor)
            return

        # Draw indices with the same typeface, including fonts without subscript glyphs.
        position = px(x)
        for indexed, chars in groupby(value, key=INDEX_GLYPHS.__contains__):
            run = "".join(chars)
            face = font(round(size * .65) if indexed else size, bold)
            if indexed:
                run = run.translate(PLAIN_INDEX)
            baseline = px(y + (.30 if indexed else 0) * size)
            self.draw.text((position, baseline), run, font=face, fill=color, anchor="lm")
            position += face.getlength(run)

    def rect(self, x, y, w, h, fill, radius=14, outline=None, line_width=1):
        self.draw.rounded_rectangle((px(x), px(y), px(x + w), px(y + h)),
                                    radius=px(radius), fill=fill, outline=outline,
                                    width=max(1, px(line_width)))

    def line(self, points, fill=RULE, width=1):
        self.draw.line([(px(x), px(y)) for x, y in points],
                       fill=fill, width=max(1, px(width)))

    def arrow(self, x1, x2, y, progress, color=CYAN):
        end = x1 + (x2 - x1) * progress
        if end - x1 > 11:
            self.line(((x1, y), (end, y)), color, 2)
            self.line(((end - 8, y - 6), (end, y), (end - 8, y + 6)), color, 2)

    def icon(self, x, y, item, color):
        if item == 0:
            self.line(((x - 10, y - 13), (x - 6, y + 12), (x + 6, y + 12),
                       (x + 10, y - 13), (x - 10, y - 13)), color, 2)
            self.line(((x - 4, y - 5), (x + 5, y - 5)), color, 2)
        elif item == 1:
            self.line(((x - 12, y + 9), (x - 8, y - 8), (x + 8, y - 8),
                       (x + 12, y + 9), (x - 12, y + 9)), color, 2)
            self.line(((x - 3, y - 8), (x + 3, y + 9)), color, 2)
        else:
            self.rect(x - 12, y - 9, 24, 18, None, 4, color, 2)
            self.line(((x - 6, y), (x + 6, y)), color, 2)

    def note(self, title, detail, color=CYAN, y=566):
        self.rect(64, y, 1152, 66, PANEL, outline=RULE)
        self.rect(64, y + 9, 4, 48, color, radius=2)
        self.text(87, y + 33, title, 23, color, True)
        self.text(429, y + 33, detail, 22)

    def matrix(self, x, y, values, *, cw=70, ch=58, rows=(), cols=(),
               highlights=None, shown=None, show_brackets=True):
        """Place a matrix with optional row/column labels and highlighted cells."""
        h, w = len(values), len(values[0])
        if show_brackets:
            left, right = x - 12, x + w * cw + 12
            y0, y1 = y + 1, y + h * ch - 1
            self.line(((left + 8, y0), (left, y0), (left, y1), (left + 8, y1)), MUTED, 1.5)
            self.line(((right - 8, y0), (right, y0), (right, y1), (right - 8, y1)), MUTED, 1.5)
        for j, label in enumerate(cols):
            self.text(x + (j + .5) * cw, y - 19, label, 17, MUTED, True, "mm")
        for i, label in enumerate(rows):
            self.text(x - 25, y + (i + .5) * ch, label, 17, MUTED, True, "rm")
        for i, row in enumerate(values):
            for j, value in enumerate(row):
                accent, strength = (highlights or {}).get((i, j), (CYAN, 0))
                left, top = x + j * cw + 3, y + i * ch + 3
                self.rect(left, top, cw - 6, ch - 6, blend(CELL, accent, .23 * strength),
                          7, blend(RULE, accent, strength))
                visible = shown is None or (i, j) in shown
                color = blend(WHITE, accent, strength) if visible else RULE
                self.text(left + (cw - 6) / 2, top + (ch - 6) / 2,
                          value if visible else "·", 31, color, True, "mm")

    def frame(self, t, chapter, title=None, subheading=None):
        self.text(64, 42, "M3  /  LINEAR ALGEBRA", 19, CYAN, True)
        self.text(1216, 42, CHAPTERS[chapter][1], 19, MUTED, anchor="rm")
        self.line(((64, 69), (1216, 69)))
        if title:
            self.text(64, 118, title, 53, bold=True)
        if subheading:
            self.text(66, 168, subheading, 23, MUTED)
        for idx, ((start, _), (end, _)) in enumerate(zip(CHAPTERS, CHAPTERS[1:])):
            x = 64 + idx * 168
            self.rect(x, 664, 159, 3, RULE, radius=1)
            fraction = min(1, max(0, (t - start) / (end - start)))
            if fraction > 0:
                self.rect(x, 664, 159 * fraction, 3, CYAN, radius=1)
        self.text(1216, 667, f"{int(t) // 60:02d}:{int(t) % 60:02d}  /  05:00",
                  16, MUTED, anchor="rm")


def hook(c, t):
    c.frame(t, 0)
    c.text(64, 155, "Matrices &", 78, bold=True)
    c.text(64, 235, "Matrix Operations", 69, bold=True)
    c.text(68, 301, "From item counts to total costs", 27, CYAN)
    c.line(((68, 353), (598, 353)))
    c.text(68, 404, "How can two tables tell us the budget", 25, MUTED)
    c.text(68, 437, "for both booths at a campus fair?", 25, MUTED)
    c.text(68, 560, NAME, 29, bold=True)
    c.text(68, 595, f"Student ID  {STUDENT_ID}", 21, MUTED)
    c.rect(714, 122, 502, 491, PANEL, 24, RULE)
    c.text(746, 158, "Campus fair supplies", 25, bold=True)
    for j, (item, color) in enumerate(zip(ITEMS, (CYAN, AMBER, LILAC))):
        x = 898 + j * 116
        c.icon(x, 216, j, color)
        c.text(x, 248, item, 18, color, True, "mm")
    for i, booth in enumerate(BOOTHS):
        y = 273 + i * 68
        c.text(746, y + 27, booth, 20, MUTED, True)
        for j, quantity in enumerate(A[i]):
            progress = ease(t, 2.6 + i * 1.15 + j * .25)
            x = 850 + j * 116
            c.rect(x, y, 96, 53, CELL, 9)
            if progress:
                c.text(x + 48, y + 26 + 8 * (1 - progress), quantity, 31,
                       blend(CELL, WHITE, progress), True, "mm")
    c.line(((746, 424), (1184, 424)))
    c.text(746, 456, "Supply counts", 23, CYAN, True)
    c.arrow(910, 998, 456, ease(t, 8, 1.3))
    progress = ease(t, 8.9, 1)
    c.text(1025, 456, "Total costs?", 24, blend(PANEL, MINT, progress), True)
    progress = ease(t, 14, 1)
    c.text(746, 520, "Standard and discount prices", 23,
           blend(PANEL, MUTED, progress))
    c.text(746, 551, "for the same three items", 23, blend(PANEL, MUTED, progress))


def introduction(c, t):
    c.frame(t, 1, "Read a matrix", "A matrix is a rectangular array of numbers arranged in rows and columns.")
    local = t - 27
    c.rect(64, 210, 634, 322, PANEL, outline=RULE)
    c.text(92, 244, "A", 32, CYAN, True)
    c.text(128, 244, "Supply counts", 25, bold=True)
    if local < 16:
        highlights = {(0, j): (CYAN, ease(local, 4)) for j in range(3)}
    elif local < 28:
        highlights = {(i, 2): (AMBER, ease(local, 16)) for i in range(2)}
    else:
        highlights = {(1, 2): (MINT, ease(local, 28))}
    c.matrix(222, 327, A, cw=136, ch=72, rows=BOOTHS, cols=ITEMS, highlights=highlights)
    c.rect(724, 210, 492, 322, PANEL, outline=RULE)
    c.text(754, 246, "Shape of A", 21, MUTED, True)
    c.text(754, 307, "2", 60, CYAN, True)
    c.text(845, 307, "×", 43, MUTED, anchor="mm")
    c.text(919, 307, "3", 60, AMBER, True)
    c.text(754, 356, "rows", 21, CYAN)
    c.text(919, 356, "columns", 21, AMBER)
    c.line(((754, 391), (1186, 391)))
    p = ease(local, 27.8)
    c.text(754, 435, f"a{sub(23)} = 2", 41, blend(PANEL, MINT, p), True)
    c.text(754, 479, "Row 2, column 3", 22, blend(PANEL, MUTED, p))
    if local < 16:
        c.note("Rows run across", "Each row represents one booth.")
    elif local < 28:
        c.note("Columns run down", "Each column represents one type of supply.", AMBER)
    else:
        c.note("a" + sub(23) + " is one entry", "The South booth needs 2 trays.", MINT)


def elementwise(c, t):
    local = t - 74
    adding = local < 26
    elapsed = local if adding else local - 26
    title = "Add matching entries" if adding else "Scale every entry"
    subtitle = ("A and D have the same dimensions and use the same row and column labels."
                if adding else "A scalar is a single number. Here the scalar 2 doubles the quantities.")
    c.frame(t, 2, title, subtitle)
    cell_order = ((0, 0), (0, 1), (0, 2), (1, 0), (1, 1), (1, 2))
    start_times = (3.3, 9, 10.35, 11.7, 13.05, 14.4)
    strengths = [ease(elapsed, start, .48) * (1 - .8 * ease(elapsed, start + 1.05, .62))
                 for start in start_times]
    hl = {cell: (AMBER if adding else CYAN, strength)
          for cell, strength in zip(cell_order, strengths)}
    result_hl = {cell: (MINT, strength) for cell, strength in zip(cell_order, strengths)}
    shown = {cell for cell, start in zip(cell_order, start_times) if elapsed >= start + .68}
    panels = ((64, "A", "Original quantities"), (464, "D", "Extra quantities"),
              (864, "A + D", "Combined quantities"))
    if not adding:
        panels = ((64, "2", "Scalar"), (464, "A", "Original quantities"),
                  (864, "2A", "Doubled quantities"))
    for x, symbol, caption in panels:
        c.rect(x, 213, 352, 297, PANEL, outline=RULE)
        c.text(x + 25, 249, symbol, 33, MINT if x == 864 else WHITE, True)
        c.text(x + 25, 284, caption, 20, MUTED)
    if adding:
        c.matrix(113, 337, A, cw=84, ch=64, highlights=hl)
        c.matrix(513, 337, D, cw=84, ch=64, highlights=hl)
    else:
        c.text(240, 396, "2", 96, CYAN, True, "mm")
        c.matrix(513, 337, A, cw=84, ch=64, highlights=hl)
    c.text(440, 391, "+" if adding else "×", 32, MUTED, True, "mm")
    c.text(840, 391, "=", 32, MUTED, True, "mm")
    c.matrix(913, 337, A_PLUS_D if adding else DOUBLE_A, cw=84, ch=64,
             highlights=result_hl, shown=shown)
    if adding:
        detail = "2 + 1 = 3 cups for the North booth" if elapsed < 17 else "The result is still 2 rows × 3 columns."
        c.note("A + D", detail, AMBER)
    else:
        detail = "2 × 2 = 4 cups for the North booth" if elapsed < 17 else "The result is still 2 rows × 3 columns."
        c.note("2A", detail)


def multiplication(c, t):
    local = t - 125
    c.frame(t, 3, "Multiply a row by a column",
            "C = AB gives the total cost for each booth under each price plan.")
    panels = ((64, 390, "A  /  Quantities", "items", CYAN),
              (473, 361, "B  /  Unit prices", "credits per item", AMBER),
              (853, 363, "C  /  Total cost", "credits", MINT))
    for x, w, title, units, color in panels:
        c.rect(x, 207, w, 271, PANEL, outline=RULE)
        c.text(x + 22, 238, title, 24, color, True)
        c.text(x + w - 20, 238, units, 16, MUTED, anchor="rm")
    steps = ((21, 0, 0, 4), (53, 0, 1, 2.7), (70, 1, 0, 2.7), (87, 1, 1, 2.7))
    finished = set()
    active = None
    for start, i, j, delay in steps:
        if local >= start:
            active = (i, j, local - start, delay)
        if local - start >= delay * 3 + 3:
            finished.add((i, j))
    row_hl, col_hl, out_hl = {}, {}, {}
    for j in range(3):
        if active is not None:
            i, plan, elapsed, delay = active
            base = .6 * ease(elapsed, .1)
            pair = ease(elapsed, (j + 1) * delay, .5)
            row_hl[i, j] = (CYAN, base + .4 * pair)
            col_hl[j, plan] = (AMBER, base + .4 * pair)
            out_hl[i, plan] = (MINT, max(base, ease(elapsed, 3 * delay + 3)))
    c.matrix(161, 311, A, cw=82, ch=58, rows=BOOTHS, cols=ITEMS, highlights=row_hl)
    c.matrix(566, 289, B, cw=114, ch=56, rows=ITEMS, cols=PLANS, highlights=col_hl)
    c.matrix(948, 311, C, cw=112, ch=58, rows=BOOTHS, cols=PLANS,
             highlights=out_hl, shown=finished)

    c.rect(64, 496, 1152, 132, PANEL, outline=RULE)
    if active is None:
        c.text(88, 532, "Check the dimensions", 23, bold=True)
        c.text(88, 581, "(", 36)
        c.text(104, 581, "2", 38, CYAN, True)
        c.text(133, 581, "×", 26, MUTED)
        c.text(158, 581, "3", 38, AMBER, True)
        c.text(181, 581, ")(", 36)
        c.text(205, 581, "3", 38, AMBER, True)
        c.text(232, 581, "×", 26, MUTED)
        c.text(256, 581, "2", 38, MINT, True)
        c.text(279, 581, ")", 36)
        p = ease(local, 4.5)
        c.line(((170, 605), (170, 614), (215, 614), (215, 605)), blend(PANEL, AMBER, p), 2)
        c.arrow(309, 357, 581, ease(local, 9.5))
        c.text(373, 581, "2 × 2", 39, blend(PANEL, MINT, ease(local, 9.7)), True)
        if local < 10:
            c.text(620, 550, "A columns and B rows must match.", 25, WHITE, True)
            c.text(620, 590, "Their shared order is cups, wraps, trays.", 22, MUTED)
        else:
            c.text(620, 550, "Output rows come from A. Columns come from B.", 23, WHITE, True)
            c.text(620, 590, "For c" + sub("ij") + ", pair row i with column j, then add the products.", 21, MUTED)
        return

    i, j, elapsed, delay = active
    c.text(88, 529, f"c{sub(str(i + 1) + str(j + 1))}", 37, MINT, True)
    c.text(164, 529, f"{BOOTHS[i]} booth  ·  {PLANS[j]} prices", 23, WHITE, True)
    for k, item in enumerate(ITEMS):
        x = 164 + k * 236
        progress = ease(elapsed, (k + 1) * delay, .5)
        c.text(x, 565, item, 17, blend(PANEL, MUTED, progress), True)
        c.text(x, 598, f"{A[i][k]} × {B[k][j]} = {products(i, j)[k]}", 26,
               blend(PANEL, WHITE, progress), True)
        if k < 2:
            c.line(((x + 204, 560), (x + 204, 608)), RULE)
    progress = ease(elapsed, 3 * delay + 3)
    c.text(872, 563, "Add the three products", 17, blend(PANEL, MUTED, progress))
    expression = " + ".join(str(value) for value in products(i, j))
    c.text(872, 598, f"{expression} = {C[i][j]}", 28, blend(PANEL, MINT, progress), True)


def interpretation(c, t):
    local = t - 235
    c.frame(t, 4, "What do the totals tell us?", "Each entry is the cost of one booth under one price plan.")
    c.rect(64, 207, 456, 321, PANEL, outline=RULE)
    c.text(89, 247, "C  /  Total cost in credits", 25, MINT, True)
    p = ease(local, 3)
    c.matrix(167, 341, C, cw=144, ch=65, rows=BOOTHS, cols=PLANS,
             highlights={(0, 1): (MINT, p), (1, 1): (MINT, p)})
    c.rect(544, 207, 672, 321, PANEL, outline=RULE)
    c.text(572, 247, "Cost by booth (credits)", 25, bold=True)
    c.text(1000, 247, "Standard", 17, AMBER, True)
    c.text(1095, 247, "Discount", 17, MINT, True)
    for i, booth in enumerate(BOOTHS):
        y = 306 + i * 110
        c.text(572, y + 21, booth, 20, MUTED, True)
        for j, color in enumerate((AMBER, MINT)):
            bar_y = y + 35 * j
            pixels = 15 * C[i][j] * ease(local, .8 + i * 1.8 + j * .4, 1.15)
            if pixels > 0:
                c.rect(665, bar_y, pixels, 24, color, 5)
                c.text(677 + pixels, bar_y + 12, C[i][j], 19, color, True)
        saving = C[i][0] - C[i][1]
        p = ease(local, 12 + i * 3)
        c.text(1180, y + 51, f"Save {saving}", 21, blend(PANEL, MINT, p), True, "rm")
    if local < 17:
        c.note("Read c" + sub(12) + " = 10", "The North booth costs 10 credits at discount prices.", MINT)
    elif local < 26:
        c.note("Discount saves money", "North saves 6 credits and South saves 7 credits.", MINT)
    else:
        std, discount = (sum(row[j] for row in C) for j in range(2))
        c.note("Combined budget", f"Both booths cost {std} at standard prices or {discount} at discount prices.", MINT)


def recap(c, t):
    c.frame(t, 5, "Three things to remember")
    rows = (
        ("Read the shape", "A 2 × 3 matrix has 2 rows and 3 columns.", CYAN, "2 × 3"),
        ("Work entry by entry", "Addition uses matching positions. A scalar multiplies every entry.", AMBER, "A + D    2A"),
        ("Multiply row by column", "Match the inner dimensions, pair entries, then add the products.", MINT, "AB"),
    )
    for i, (title, detail, color, tag) in enumerate(rows):
        y = 182 + i * 96
        p = ease(t, 272 + i * 1.7)
        c.rect(64, y, 1152, 84, PANEL, outline=RULE)
        c.text(88, y + 25, title, 24, blend(PANEL, color, p), True)
        c.text(88, y + 58, detail, 21, blend(PANEL, WHITE, p))
        c.text(1187, y + 42, tag, 29, blend(PANEL, color, p), True, "rm")
    p = ease(t, 281, 1)
    c.line(((64, 490), (1216, 490)))
    credits = (
        "Reference  ·  OpenStax, College Algebra 2e, §7.5 Matrices and Matrix Operations",
        "AI disclosure  ·  OpenAI Codex assisted with planning, visuals and animation code.",
        "Music  ·  None",
    )
    for i, line in enumerate(credits):
        c.text(68, 521 + i * 35, line, 21, blend(BG, MUTED, p))
    c.text(1216, 622, f"{NAME}  /  {STUDENT_ID}", 19,
           blend(BG, WHITE, p), True, "rm")


SCENES = (hook, introduction, elementwise, multiplication, interpretation, recap)


def frame(t):
    chapter = next(i for i in range(len(SCENES)) if CHAPTERS[i + 1][0] > t)
    canvas = Canvas()
    SCENES[chapter](canvas, t)
    return canvas.image


def render(output, seconds, fps):
    output.parent.mkdir(parents=True, exist_ok=True)
    # Sample the designed motion at 12 Hz and encode the video at the requested playback rate.
    sample_rate = min(12, fps)
    args = [
        "ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "rawvideo",
        "-pix_fmt", "rgb24", "-s", f"{WIDTH}x{HEIGHT}", "-framerate", str(sample_rate),
        "-i", "pipe:0", "-vf", f"fps={fps}", "-c:v", "libx264", "-preset", "veryfast",
        "-crf", "18", "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-an", str(output),
    ]
    with subprocess.Popen(args, stdin=subprocess.PIPE) as encoder:
        try:
            for index in range(round(seconds * sample_rate)):
                if index % (sample_rate * 30) == 0:
                    print(f"Rendering {index // sample_rate:03d}s of {seconds:g}s", flush=True)
                encoder.stdin.write(frame(index / sample_rate).tobytes())
        except BrokenPipeError:
            encoder.wait()
            raise SystemExit("FFmpeg exited before all frames were written.") from None
        finally:
            encoder.stdin.close()
        if encoder.wait():
            raise SystemExit("FFmpeg could not write the video.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("-o", "--output", type=Path, default=Path("_Video.mp4"))
    parser.add_argument("--frame", type=float, help="Render one timestamp to a PNG instead.")
    parser.add_argument("--seconds", type=float, default=DURATION, help="Shorten a preview.")
    parser.add_argument("--fps", type=int, default=FPS)
    args = parser.parse_args()
    if args.frame is not None:
        if not 0 <= args.frame < DURATION:
            parser.error("--frame must be at least 0 and less than 300")
        args.output.parent.mkdir(parents=True, exist_ok=True)
        frame(args.frame).save(args.output)
    elif not 0 < args.seconds <= DURATION or args.fps < 1:
        parser.error("duration must be in (0, 300] and fps must be positive")
    else:
        try:
            render(args.output, args.seconds, args.fps)
        except FileNotFoundError:
            sys.exit("Install FFmpeg and make sure it is on PATH.")


if __name__ == "__main__":
    main()
