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
FPS, DURATION = 30, 300
NAME = "Anubhav Gupta"
STUDENT_ID = "E25B071040"

BG = "#111629"
PANEL = "#1A233A"
CELL = "#24324B"
RULE = "#3B4E6A"
WHITE = "#F4F8FA"
MUTED = "#ABC0CA"
CYAN = "#70D9ED"
AMBER = "#FFD18B"
MINT = "#A4EDBC"
LILAC = "#CDC1FF"

ITEMS = ("Cups", "Wraps", "Trays")
ITEM_COLORS = (CYAN, AMBER, LILAC)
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
    (22, "Reading a matrix"),
    (66, "Addition and scaling"),
    (118, "Matrix multiplication"),
    (229, "Interpreting the result"),
    (271, "Recap and credits"),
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


def mix(a, b, progress):
    return a + (b - a) * progress


def chip(c, center, label, color, width=56, height=42, *, size=25, strength=1):
    x, y = center
    c.rect(x - width / 2, y - height / 2, width, height, blend(CELL, color, .15 * strength),
           9, blend(RULE, color, strength), 1.3)
    c.text(x, y, label, size, blend(MUTED, color, strength), True, "mm")


def fly(c, origin, destination, value, color, t, start, duration=.85, arc=55, width=43):
    """Carry a copy of a value between its input cell and the current calculation."""
    progress = ease(t, start, duration)
    if not 0 < progress < 1:
        return
    path = []
    for fraction in (.72, .82, .91, 1):
        p = progress * fraction
        path.append((mix(origin[0], destination[0], p),
                     mix(origin[1], destination[1], p) - arc * 4 * p * (1 - p)))
    c.line(path, blend(BG, color, .62), 3)
    x, y = path[-1]
    c.rect(x - width / 2 + 2, y - 16 + 3, width, 32, BG, 8)
    chip(c, (x, y), value, color, width, 32, size=20)


def reveal(c, x, y, value, t, start, size=24, color=WHITE, *, base=PANEL,
           bold=False, anchor="lm"):
    progress = ease(t, start, .45)
    if progress:
        c.text(x, y + (1 - progress) * 10, value, size, blend(base, color, progress), bold, anchor)


def cell_center(x, y, cw, ch, i, j):
    return (x + cw * (j + .5), y + ch * (i + .5))


def hood(c, x, y, width, height, title, accent, detail=""):
    c.rect(x, y, width, height, PANEL, 18, RULE)
    c.rect(x + 18, y + 18, 4, 24, accent, 2)
    c.text(x + 32, y + 29, title, 22, accent, True)
    if detail:
        c.text(x + width - 16, y + 29, detail, 16, MUTED, anchor="rm")


def hook(c, t):
    c.frame(t, 0)
    c.text(64, 154, "Matrices &", 84, bold=True)
    c.text(64, 241, "Matrix Operations", 72, bold=True)
    c.text(66, 309, "Build a campus fair budget", 31, CYAN, True)
    c.line(((67, 355), (604, 355)))
    c.text(67, 550, NAME, 29, bold=True)
    c.text(67, 587, f"Student ID  {STUDENT_ID}", 21, MUTED)
    for index, (number, label, color) in enumerate(((2, "booths", CYAN), (3, "supplies", AMBER),
                                                 (2, "price plans", MINT))):
        x = 67 + index * 174
        p = ease(t, .55 + index * .92)
        if p:
            c.rect(x, 389 + 11 * (1 - p), 156, 92, PANEL, 14, RULE)
            reveal(c, x + 17, 422, number, t, .55 + index * .92, 32, color, bold=True)
            reveal(c, x + 17, 454, label, t, .75 + index * .92, 22, WHITE)
    hood(c, 710, 106, 506, 516, "Campus fair", CYAN)
    if t < 11.9:
        for i, booth in enumerate(BOOTHS):
            y = 251 + i * 99
            c.text(731, y, booth, 19, MUTED, True)
            for j, quantity in enumerate(A[i]):
                left = 808 + j * 126
                color = ITEM_COLORS[j]
                c.rect(left, y - 33, 112, 65, CELL, 12, RULE)
                if i == 0:
                    c.text(left + 56, 192, ITEMS[j], 18, color, True, "mm")
                for k in range(quantity):
                    appear = 2.5 + i * 2.3 + j * .62 + k * .14
                    p = ease(t, appear, .45)
                    if p:
                        c.icon(left + 17 + 25 * k, y - 10 + p * 10, j, blend(CELL, color, p))
        c.line(((734, 430), (1193, 430)))
        reveal(c, 735, 465, "Two booths need the same three supplies.", t, 6.5, 21)
        reveal(c, 735, 512, "How much will each booth spend?", t, 9, 27, MINT, bold=True)
    else:
        q = t - 11.9
        steps = ((770, "A", "Counts", CYAN), (928, "B", "Unit prices", AMBER),
                 (1086, "AB", "Total costs", MINT))
        for i, (x, letter, label, color) in enumerate(steps):
            start = .5 + i * 1.45
            p = ease(q, start, .5)
            if p:
                chip(c, (x + 36, 262 + 35 * (1 - p)), letter, color, 104, 93, size=35, strength=p)
                reveal(c, x + 36, 335, label, q, start + .30, 19, color, bold=True, anchor="mm")
        c.text(885, 261, "×", 29, blend(PANEL, WHITE, ease(q, 1.4)), True, "mm")
        c.text(1046, 261, "=", 29, blend(PANEL, WHITE, ease(q, 3.7)), True, "mm")
        c.line(((734, 389), (1193, 389)))
        reveal(c, 734, 440, "Use one matrix for the quantities", q, 4.8, 24)
        reveal(c, 734, 481, "and one matrix for both price plans.", q, 5.9, 24)
        reveal(c, 734, 548, "What goes in each cell of AB?", q, 7.3, 27, MINT, bold=True)


def introduction(c, t):
    local = t - 22
    c.frame(t, 1, "Turn a table into a matrix",
            "A matrix is a rectangular array. Keep one meaning for each row and each column.")
    hood(c, 64, 207, 692, 325, "A  /  Supply counts", CYAN)
    hood(c, 777, 207, 439, 325, "Read the shape", AMBER)
    x, y, cw, ch = 235, 335, 149, 75
    for j, color in enumerate(ITEM_COLORS):
        c.icon(x + cw * (j + .5), 280, j, color)
    shown = set()
    highlights = {}
    for i in range(2):
        for j in range(3):
            at = 1 + 2.5 * i + .68 * j
            if local >= at + .75:
                shown.add((i, j))
    cue = "Each cell records a quantity for one booth and one item."
    label, accent = "Assemble A", CYAN
    if 7 <= local < 18:
        i = 0 if local < 12.2 else 1
        beat = 7 if i == 0 else 12.2
        highlights = {(i, j): (CYAN, .66 + .34 * ease(local, beat + j * .25)) for j in range(3)}
        label, cue = f"Row {i + 1}", f"Follow the quantities for the {BOOTHS[i]} booth across."
    elif 18 <= local < 30:
        j = min(2, int((local - 18) / 3.8))
        highlights = {(i, j): (AMBER, .68 + .32 * ease(local, 18 + 3.8 * j + .33 * i)) for i in range(2)}
        label, cue, accent = f"Column {j + 1}", f"Follow the {ITEMS[j].lower()} quantities down both booths.", AMBER
    elif local >= 30:
        i, j = (1, 2) if local < 39 else (0, 1)
        highlights = {(i, k): (CYAN, .55) for k in range(3)}
        highlights.update({(k, j): (AMBER, .6) for k in range(2)})
        highlights[i, j] = (MINT, 1)
        label = f"a{sub(str(i + 1) + str(j + 1))} = {A[i][j]}"
        amount = A[i][j]
        item_name = ITEMS[j].lower()
        if amount == 1:
            item_name = item_name.removesuffix("s")
        cue, accent = f"The {BOOTHS[i]} booth needs {amount} {item_name}.", MINT
    c.matrix(x, y, A, cw=cw, ch=ch, rows=BOOTHS, cols=ITEMS, shown=shown, highlights=highlights)
    for i in range(2):
        for j in range(3):
            fly(c, (x + cw * (j + .5), 285), cell_center(x, y, cw, ch, i, j),
                A[i][j], ITEM_COLORS[j], local, 1 + 2.5 * i + .68 * j, .75, 12)
    for centre, text, detail, start, color in (
        ((854, 328), "2", "rows", 9, CYAN),
        ((1084, 328), "3", "columns", 20, AMBER),
    ):
        p = ease(local, start)
        if p:
            chip(c, (centre[0] + 15 * (1 - p), centre[1]), text, color, 100, 74, size=48, strength=p)
            reveal(c, centre[0], 388, detail, local, start + .5, 20, color, anchor="mm")
    reveal(c, 967, 327, "×", local, 20, 40, MUTED, anchor="mm")
    c.line(((805, 420), (1189, 420)))
    if local >= 30:
        start = 30 if local < 39 else 39
        reveal(c, 803, 451, label, local, start, 29, MINT, bold=True)
        reveal(c, 803, 491, f"Row {i + 1}, column {j + 1}", local, start + .6, 22, MUTED)
    c.note(label, cue, accent, y=557)


def elementwise(c, t):
    adding = t < 92
    local = t - (66 if adding else 92)
    title = "Add at the same position" if adding else "Double every position"
    subtitle = ("Match both the shape and the labels before you add the quantities."
                if adding else "Multiplying by a scalar applies the same number to every cell.")
    c.frame(t, 2, title, subtitle)
    panels = (
        ((64, "A  /  Original", CYAN), (464, "D  /  Extra", AMBER), (864, "A + D  /  Combined", MINT))
        if adding else
        ((64, "2  /  Scalar", AMBER), (464, "A  /  Original", CYAN), (864, "2A  /  Doubled", MINT))
    )
    for x, label, color in panels:
        hood(c, x, 207, 352, 262, label, color, "" if label.startswith("2  /") else "2 × 3")
    coords = ((144, 320, 78, 56), (544, 320, 78, 56), (944, 320, 78, 56))
    beat_times = (2.4, 7.4, 9.8, 12.2, 14.6, 17.0)
    cells = [(i, j) for i in range(2) for j in range(3)]
    results = A_PLUS_D if adding else DOUBLE_A
    active = max((index for index, at in enumerate(beat_times) if local >= at), default=0)
    shown = {cell for cell, at in zip(cells, beat_times) if local >= at + 1.6}
    i, j = cells[active]
    at = beat_times[active]
    p = ease(local, at - .3, .55)
    c.text(441, 361, "+" if adding else "×", 29, MUTED, True, "mm")
    c.text(841, 361, "=", 29, MUTED, True, "mm")
    c.matrix(*coords[1][:2], D if adding else A, cw=78, ch=56, rows=BOOTHS, cols=ITEMS,
             highlights={(i, j): (AMBER if adding else CYAN, p)})
    if adding:
        c.matrix(*coords[0][:2], A, cw=78, ch=56, rows=BOOTHS, cols=ITEMS,
                 highlights={(i, j): (CYAN, p)})
    else:
        chip(c, (240, 358), "2", AMBER, 106, 97, size=63, strength=.67 + .33 * p)
    c.matrix(*coords[2][:2], results, cw=78, ch=56, rows=BOOTHS, cols=ITEMS,
             highlights={(i, j): (MINT, p)}, shown=shown)
    hood(c, 64, 480, 1152, 145, "One matching position", MINT)
    c.text(91, 551, f"{BOOTHS[i]} booth  /  {ITEMS[j]}", 24, WHITE, True)
    if local >= 20.6:
        color = MINT
        message = "The layout stays 2 rows × 3 columns."
        reveal(c, 432, 553, message, local, 20.6, 28, color, bold=True)
        reveal(c, 432, 592, "Every output cell keeps its booth and supply labels.",
               local, 21.7, 21, MUTED)
        return
    first = A[i][j] if adding else 2
    second = D[i][j] if adding else A[i][j]
    if local >= at + .58:
        chip(c, (485, 558), first, CYAN if adding else AMBER)
    if local >= at + .91:
        c.text(553, 558, "+" if adding else "×", 30, MUTED, True, "mm")
        chip(c, (626, 558), second, AMBER if adding else CYAN)
    if local >= at + 1.17:
        c.text(698, 558, "=", 30, MUTED, True, "mm")
        chip(c, (773, 558), results[i][j], MINT)
    left_origin = cell_center(*coords[0], i, j) if adding else (240, 358)
    fly(c, left_origin, (485, 558), first, CYAN if adding else AMBER, local, at, .58, -35)
    fly(c, cell_center(*coords[1], i, j), (626, 558), second,
        AMBER if adding else CYAN, local, at + .29, .62, -36)
    fly(c, (773, 558), cell_center(*coords[2], i, j), results[i][j], MINT,
        local, at + 1.17, .43, 35)


MULT_STEPS = (143, 164, 181, 198)
COUNT_GRID = (162, 318, 78, 56)
PRICE_GRID = (563, 289, 104, 56)
RESULT_GRID = (943, 318, 109, 56)


def matrix_triplet(c, row_hl, col_hl, out_hl, shown):
    hood(c, 64, 207, 377, 260, "A  /  Quantities", CYAN, "items")
    hood(c, 454, 207, 351, 260, "B  /  Unit prices", AMBER, "credits per item")
    hood(c, 818, 207, 398, 260, "C  /  Total cost", MINT, "credits")
    for dims, values, rows, cols, highlights, visible in (
        (COUNT_GRID, A, BOOTHS, ITEMS, row_hl, None),
        (PRICE_GRID, B, ITEMS, PLANS, col_hl, None),
        (RESULT_GRID, C, BOOTHS, PLANS, out_hl, shown),
    ):
        x, y, cw, ch = dims
        c.matrix(x, y, values, cw=cw, ch=ch, rows=rows, cols=cols, highlights=highlights, shown=visible)


def dimensions(c, t):
    q = t - 118
    row_hl, col_hl = {}, {}
    if 4.5 <= q < 15.5:
        for k in range(3):
            progress = .45 + .55 * ease(q, 6.5 + k * 1.6)
            for i in range(2):
                row_hl[i, k] = (ITEM_COLORS[k], progress)
            for j in range(2):
                col_hl[k, j] = (ITEM_COLORS[k], progress)
    elif q >= 15.5:
        row_hl = {(0, k): (CYAN, .75) for k in range(3)}
        col_hl = {(k, 0): (AMBER, .75) for k in range(3)}
    out_hl = {(0, 0): (MINT, ease(q, 20.6))} if q >= 20.6 else {}
    matrix_triplet(c, row_hl, col_hl, out_hl, set())
    hood(c, 64, 480, 1152, 145, "Check the dimensions", MINT)
    for x, v, color, start in ((124, "2", CYAN, .8), (245, "3", AMBER, 1.25),
                                (379, "3", AMBER, 1.7), (501, "2", MINT, 2.15)):
        p = ease(q, start)
        if p:
            chip(c, (x, 561 + 16 * (1 - p)), v, color, strength=p)
    for x, symbol in ((86, "("), (185, "×"), (282, ")"), (338, "("), (440, "×"), (543, ")")):
        reveal(c, x, 561, symbol, q, 2.35, 28, MUTED, anchor="mm")
    b = ease(q, 5.5, .7)
    if b:
        end = mix(245, 379, b)
        c.line(((245, 586), (245, 597), (end, 597)), AMBER, 2)
        if b >= .98:
            c.line(((379, 597), (379, 586)), AMBER, 2)
    if q < 15.5:
        reveal(c, 630, 546, "3 columns of A match 3 rows of B.", q, 4.5, 24, AMBER, bold=True)
        reveal(c, 630, 586, "The items align in the same order in both matrices.",
               q, 9.5, 22, WHITE)
    else:
        reveal(c, 630, 542, "Output shape", q, 15.5, 22, MUTED, bold=True)
        if q >= 16.7:
            chip(c, (814, 542), "2", CYAN)
        if q >= 17.4:
            c.text(866, 542, "×", 23, MUTED, True, "mm")
            chip(c, (920, 542), "2", MINT)
        fly(c, (124, 561), (814, 542), "2", CYAN, q, 15.5, 1.2, -24)
        fly(c, (501, 561), (920, 542), "2", MINT, q, 16.25, 1.15, -23)
        detail = ("Keep A’s booth rows and B’s price-plan columns." if q < 21 else
                  f"For c{sub('ij')}, pair row i with column j and add the products.")
        reveal(c, 630, 586, detail, q, 18.1 if q < 21 else 21, 21, WHITE)


def multiply_entry(c, t):
    step = max(i for i, at in enumerate(MULT_STEPS) if t >= at)
    i, j = divmod(step, 2)
    elapsed = t - MULT_STEPS[step]
    launches = (2.4, 6.0, 9.5) if step == 0 else (1.1, 4.0, 7.0)
    total_at = 13.1 if step == 0 else 10.5
    values = products(i, j)
    shown = {divmod(index, 2) for index in range(step)}
    if elapsed >= total_at + 1.1:
        shown.add((i, j))
    row_hl, col_hl = {}, {}
    for k, at in enumerate(launches):
        base = .56 + .44 * ease(elapsed, at, .45)
        row_hl[i, k] = (CYAN, base)
        col_hl[k, j] = (AMBER, base)
    matrix_triplet(c, row_hl, col_hl, {(i, j): (MINT, .57 + .43 * ease(elapsed, total_at))}, shown)
    if elapsed >= total_at + 3.4:
        c.text(1192, 445, f"{BOOTHS[i]} at {PLANS[j].lower()} prices", 16, MINT, True, "rm")
    hood(c, 64, 480, 1152, 145, f"c{sub(str(i + 1) + str(j + 1))}  /  {BOOTHS[i]} at {PLANS[j].lower()} prices", MINT)
    for k, at in enumerate(launches):
        x = 93 + 228 * k
        c.text(x, 548, ITEMS[k], 17, ITEM_COLORS[k], True)
        if elapsed >= at + .64:
            chip(c, (x + 19, 588), A[i][k], CYAN, 38, 33, size=20)
        if elapsed >= at + .94:
            c.text(x + 49, 588, "×", 20, MUTED, True, "mm")
            chip(c, (x + 79, 588), B[k][j], AMBER, 38, 33, size=20)
        p = ease(elapsed, at + 1.3, .42)
        if p:
            c.text(x + 110, 588, "=", 20, MUTED, True, "mm")
            chip(c, (x + 148, 588), values[k], MINT, 47, 34, size=20, strength=p)
        fly(c, cell_center(*COUNT_GRID, i, k), (x + 19, 588), A[i][k], CYAN,
            elapsed, at, .64, -26)
        fly(c, cell_center(*PRICE_GRID, k, j), (x + 79, 588), B[k][j], AMBER,
            elapsed, at + .20, .74, 28)
    c.line(((766, 535), (766, 608)), RULE)
    reveal(c, 794, 550, "Add the three item costs", elapsed, total_at - .85, 19, MUTED, bold=True)
    equation = " + ".join(str(v) for v in values)
    reveal(c, 794, 590, f"{equation} = {C[i][j]}", elapsed, total_at, 30, MINT, bold=True)
    fly(c, (1054, 590), cell_center(*RESULT_GRID, i, j), C[i][j], MINT,
        elapsed, total_at + .22, .88, 31, width=56)


def item_order(c, t):
    q = t - 215
    hood(c, 64, 207, 1152, 416, "One row × one column", MINT)
    c.text(90, 285, "North quantities", 23, CYAN, True)
    c.text(90, 373, "Standard prices", 23, AMBER, True)
    c.text(90, 467, "Cost by item", 23, MINT, True)
    for k, (label, color) in enumerate(zip(ITEMS, ITEM_COLORS)):
        x = 430 + 220 * k
        c.text(x, 268, label, 20, color, True, "mm")
        chip(c, (x, 312), A[0][k], CYAN, 100, 54, size=27)
        chip(c, (x, 397), B[k][0], AMBER, 100, 54, size=27)
        p = ease(q, 1 + k * 1.6)
        if p:
            c.line(((x, 428), (x, mix(428, 453, p))), color, 2)
            chip(c, (x, 482), A[0][k] * B[k][0], MINT, 100, 52, size=25, strength=p)
    p = ease(q, 6.2)
    if p:
        c.arrow(928, 1004, 482, p, MINT)
        chip(c, (1081, 482), "16", MINT, 114, 65, size=34, strength=p)
    reveal(c, 90, 560, "Match cups with cups, wraps with wraps, and trays with trays.", q, .5, 23)
    reveal(c, 90, 590, "Reordering only one matrix would pair quantities with the wrong prices.",
           q, 8, 22, AMBER, bold=True)


def multiplication(c, t):
    c.frame(t, 3, "Build the product, one cell at a time",
            "C = AB gives the cost of each booth under each price plan.")
    if t < MULT_STEPS[0]:
        dimensions(c, t)
    elif t < 215:
        multiply_entry(c, t)
    else:
        item_order(c, t)


def interpretation(c, t):
    q = t - 229
    c.frame(t, 4, "Turn the results into a decision",
            "Compare each booth’s standard and discount prices, using the totals in C.")
    if q >= 27:
        combined_budget(c, q - 27)
        return
    hood(c, 64, 207, 456, 322, "C  /  Total cost", MINT, "credits")
    hood(c, 539, 207, 677, 322, "Cost by booth", CYAN, "credits")
    highlights = {}
    for i in range(2):
        for j in range(2):
            at = 1 + 5.4 * i + 2.3 * j
            strength = ease(q, at) if q < 13 else (.90 if j == 1 else .23)
            highlights[i, j] = ((AMBER, MINT)[j], strength)
    c.matrix(164, 330, C, cw=145, ch=66, rows=BOOTHS, cols=PLANS, highlights=highlights)
    for column, (label, color) in enumerate(zip(PLANS, (AMBER, MINT))):
        c.text(1001 + column * 93, 277, label, 17, color, True)
    for i, booth in enumerate(BOOTHS):
        y = 313 + i * 98
        c.text(569, y + 15, booth, 21, WHITE, True)
        for j, color in enumerate((AMBER, MINT)):
            at = 1 + 5.4 * i + 2.3 * j
            p = ease(q, at + .8, .95)
            by = y + 33 * j
            x = 661
            if p > 0:
                width = 15 * C[i][j] * p
                c.rect(x, by, width, 24, color, 6)
                c.text(x + width + 12, by + 12, round(C[i][j] * p), 19, color, True)
            fly(c, cell_center(164, 330, 145, 66, i, j), (681, by + 12), C[i][j], color,
                q, at, .8, -35)
        saving = C[i][0] - C[i][1]
        start = 14 + i * 3
        progress = ease(q, start, .8)
        if progress:
            left, right = (661 + 15 * C[i][j] for j in (1, 0))
            c.line(((left, y + 69), (mix(left, right, progress), y + 69)), MINT, 2)
            c.line(((left, y + 64), (left, y + 73)), MINT, 2)
            if progress > .97:
                c.line(((right, y + 64), (right, y + 73)), MINT, 2)
        reveal(c, 1183, y + 43, f"Save {saving}", q, start, 21, MINT, bold=True, anchor="rm")
    if q < 13:
        c.note(f"Read c{sub(12)} = 10", "North costs 10 credits at discount prices.", MINT, y=555)
    elif q < 20:
        c.note("Compare within each row", "North saves 6 credits. South saves 7 credits.", MINT, y=555)
    else:
        c.note("Discount wins for both booths", "How much will the two booths save together?", MINT, y=555)


def combined_budget(c, q):
    hood(c, 64, 207, 1152, 416, "Combine the two booths", MINT, "credits")
    x, scale = 346, 15.4
    for j, (label, color) in enumerate(zip(PLANS, (AMBER, MINT))):
        y = 301 + j * 106
        c.text(92, y + 25, label, 26, color, True)
        offset = 0
        for i, booth in enumerate(BOOTHS):
            show = .4 + j * 2.4 + i * .92
            progress = ease(q, show, .8)
            value = C[i][j]
            width = value * scale * progress
            if width > 0:
                c.rect(x + offset, y, width, 51, blend(PANEL, color, .79 if i == 0 else .47),
                       8, color)
                reveal(c, x + offset + 14, y + 25, f"{booth}  {value}", q, show + .45,
                       20, WHITE, base=CELL, bold=True)
            offset += value * scale
        total = sum(row[j] for row in C)
        reveal(c, x + offset + 17, y + 25, total, q, 2.2 + j * 2.4, 30, color, bold=True)
    c.line(((90, 512), (1190, 512)))
    reveal(c, 91, 562, "39 − 26 = 13 credits saved", q, 6.2, 34, MINT, bold=True)
    reveal(c, 91, 600, "This matches the two individual savings: 6 + 7 = 13.", q, 10.2, 20)


def recap(c, t):
    q = t - 271
    c.frame(t, 5, "Three things to remember")
    rows = (
        ("Read the dimensions", "Rows first, columns second.", CYAN, ("2 rows", "3 columns")),
        ("Work entry by entry", "Add matching entries or scale every entry.", AMBER, ("A + D", "2A")),
        ("Multiply row by column", "Pair the matching entries and sum their products.", MINT,
         ("Row × column", "Sum products")),
    )
    for i, (title, detail, color, tags) in enumerate(rows):
        at = .2 + i * 5
        p = ease(q, at, .78)
        if not p:
            continue
        y = 179 + i * 101 + 24 * (1 - p)
        emphasis = ease(q, 21 + i * 2.5) * (1 - ease(q, 22.5 + i * 2.5))
        c.rect(64, y, 1152, 85, PANEL, 17, blend(RULE, color, .65 * emphasis), 1.2)
        c.rect(79, y + 17, 4, 48, color, 2)
        reveal(c, 96, y + 26, title, q, at, 25, color, bold=True)
        reveal(c, 96, y + 59, detail, q, at + .63, 22)
        for j, tag in enumerate(tags):
            k = ease(q, at + 1.42 + j * .65)
            if k:
                chip(c, (875 + 208 * j + 20 * (1 - k), y + 42), tag, color,
                     188, 49, size=21, strength=k)
    c.line(((64, 489), (1216, 489)))
    lines = (
        "Reference  ·  OpenStax, College Algebra 2e, §7.5 Matrices and Matrix Operations",
        "AI disclosure  ·  OpenAI Codex assisted with planning, visuals and animation code.",
        "Music  ·  None",
    )
    for i, line in enumerate(lines):
        reveal(c, 67, 519 + i * 31, line, q, 15.5 + i * .8, 20, MUTED, base=BG)
    reveal(c, 1216, 624, f"{NAME}  /  {STUDENT_ID}", q, 19, 19, WHITE, base=BG,
           bold=True, anchor="rm")


SCENES = (hook, introduction, elementwise, multiplication, interpretation, recap)


def frame(t):
    chapter = next(i for i in range(len(SCENES)) if CHAPTERS[i + 1][0] > t)
    canvas = Canvas()
    SCENES[chapter](canvas, t)
    if chapter:
        age = t - CHAPTERS[chapter][0]
        transition = ease(age, 0, .43)
        if transition < 1:
            edge = 1280 * (1 - transition)
            canvas.rect(0, 82, edge, 552, BG, 0)
            canvas.rect(edge, 82, 6, 552, CYAN, 0)
    return canvas.image


def render(output, seconds, fps):
    output.parent.mkdir(parents=True, exist_ok=True)
    args = [
        "ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "rawvideo",
        "-pix_fmt", "rgb24", "-s", f"{WIDTH}x{HEIGHT}", "-framerate", str(fps),
        "-i", "pipe:0", "-c:v", "libx264", "-preset", "veryfast",
        "-crf", "18", "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-an", str(output),
    ]
    with subprocess.Popen(args, stdin=subprocess.PIPE) as encoder:
        try:
            for index in range(round(seconds * fps)):
                if index % (fps * 30) == 0:
                    print(f"Rendering {index // fps:03d}s of {seconds:g}s", flush=True)
                encoder.stdin.write(frame(index / fps).tobytes())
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
