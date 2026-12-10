"""Draws the Instagram carousel (1080x1350 portrait JPGs) from the brief.

Palette: navy, burgundy, deep teal backgrounds with gold accents and cream cards.
Every slide carries the @handle in the header, the footer and as a faint diagonal watermark.
"""
import os
from PIL import Image, ImageDraw, ImageFont
import config

W, H = 1080, 1080
NAVY = (16, 31, 61)
BURGUNDY = (112, 24, 44)
TEAL = (17, 84, 92)
GOLD = (214, 172, 82)
CREAM = (250, 245, 234)
INK = (24, 30, 46)
WHITE = (255, 255, 255)
SOFT = (226, 220, 205)
BGS = [NAVY, BURGUNDY, TEAL]
M = 64  # side margin
HERE = os.path.dirname(os.path.abspath(__file__))
SANS, BOLD, SERIF = "DejaVuSans.ttf", "DejaVuSans-Bold.ttf", "DejaVuSerif-Bold.ttf"
_cache = {}


def _font(name, size):
    key = (name, size)
    if key not in _cache:
        _cache[key] = ImageFont.truetype(os.path.join(HERE, name), size)
    return _cache[key]


def _handle():
    h = config.BRAND_HANDLE.strip()
    return h if h.startswith("@") else "@" + h


def _shade(c, f):
    return tuple(max(0, min(255, int(v * f))) for v in c)


def _wrap(d, text, font, width):
    words, lines, line = str(text or "").split(), [], ""
    for w in words:
        test = (line + " " + w).strip()
        if d.textlength(test, font=font) <= width:
            line = test
        else:
            if line:
                lines.append(line)
            line = w
    if line:
        lines.append(line)
    return lines


def _block(d, x, y, text, font, color, width, gap=10, draw=True):
    for line in _wrap(d, text, font, width):
        if draw:
            d.text((x, y), line, font=font, fill=color)
        y += font.size + gap
    return y


def _watermark(img):
    """Faint diagonal @handle across the middle of the slide."""
    layer = Image.new("RGBA", (W, 260), (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    f = _font(BOLD, 120)
    t = _handle()
    ld.text(((W - ld.textlength(t, font=f)) / 2, 50), t, font=f, fill=(150, 150, 150, 34))
    layer = layer.rotate(32, expand=True, resample=Image.BICUBIC)
    base = img.convert("RGBA")
    base.alpha_composite(layer, ((W - layer.width) // 2, (H - layer.height) // 2))
    return base.convert("RGB")


def _frame(n, total, bg):
    img = Image.new("RGB", (W, H), bg)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 12], fill=GOLD)
    d.rectangle([0, H - 12, W, H], fill=GOLD)
    f = _font(BOLD, 26)
    d.text((M, 42), config.BRAND_NAME.upper(), font=f, fill=GOLD)
    t = _handle()
    d.text((W - M - d.textlength(t, font=f), 42), t, font=f, fill=GOLD)
    d.line([M, 86, W - M, 86], fill=_shade(GOLD, 0.6), width=2)
    return img, d


def _footer(d, n, total, left=""):
    f = _font(SANS, 24)
    y = H - 70
    if left:
        d.text((M, y), left[:60], font=f, fill=SOFT)
    t = _handle()
    fb = _font(BOLD, 26)
    d.text(((W - d.textlength(t, font=fb)) / 2, y - 1), t, font=fb, fill=GOLD)
    label = f"{n}/{total}"
    d.text((W - M - d.textlength(label, font=f), y), label, font=f, fill=SOFT)


def _pill(d, x, y, text, bg=GOLD, fg=INK, size=24):
    f = _font(BOLD, size)
    t = str(text).upper()
    w = d.textlength(t, font=f)
    d.rounded_rectangle([x, y, x + w + 40, y + size + 22], radius=(size + 22) // 2, fill=bg)
    d.text((x + 20, y + 10), t, font=f, fill=fg)
    return x + w + 40


def _topic_layout(d, s, scale):
    """Return fonts for a topic slide at a given scale (1.0 = largest)."""
    return {
        "title": _font(SERIF, int(60 * scale)),
        "line": _font(SANS, int(32 * scale)),
        "point": _font(SANS, int(33 * scale)),
        "ex": _font(SANS, int(29 * scale)),
    }


def _topic_height(d, s, f):
    cw = W - 2 * M
    y = 150 + 60  # pill
    y = _block(d, 0, y, s.get("title", ""), f["title"], 0, cw, 12, draw=False) + 14
    y = _block(d, 0, y, s.get("one_line", ""), f["line"], 0, cw, 8, draw=False) + 30
    if s.get("stat"):
        y += 108
    y += 40  # card padding
    for p in s.get("points", [])[:3]:
        y = _block(d, 0, y, p, f["point"], 0, cw - 140, 8, draw=False) + 28
    y += 20 + 40
    y = _block(d, 0, y + 50, s.get("example", ""), f["ex"], 0, cw - 80, 8, draw=False) + 40
    return y


def _topic(s, n, total, bg):
    img, d = _frame(n, total, bg)
    cw = W - 2 * M
    for scale in (1.3, 1.2, 1.1, 1.0, 0.93, 0.86, 0.8, 0.74, 0.68):
        f = _topic_layout(d, s, scale)
        if _topic_height(d, s, f) <= H - 110:
            break
    y = 120
    _pill(d, M, y, s.get("tag", "Current Affairs"))
    y += 70
    y = _block(d, M, y, s.get("title", ""), f["title"], WHITE, cw, 12) + 14
    y = _block(d, M, y, s.get("one_line", ""), f["line"], SOFT, cw, 8) + 30

    st = s.get("stat") or None
    if isinstance(st, dict) and st.get("value"):
        d.rounded_rectangle([M, y, W - M, y + 88], radius=20, fill=_shade(bg, 0.72), outline=GOLD, width=3)
        fv = _font(BOLD, 50)
        v = str(st.get("value"))[:12]
        d.text((M + 30, y + 16), v, font=fv, fill=GOLD)
        lx = M + 30 + d.textlength(v, font=fv) + 28
        lf = _font(SANS, 28)
        lab = str(st.get("label", ""))
        while d.textlength(lab, font=lf) > W - M - lx - 24 and len(lab) > 4:
            lab = lab[:-2]
        d.text((lx, y + 28), lab, font=lf, fill=WHITE)
        y += 108

    # cream card with numbered points
    pts = s.get("points", [])[:3]
    top = y
    yy = top + 40
    heights = []
    for p in pts:
        e = _block(d, 0, yy, p, f["point"], 0, cw - 140, 8, draw=False)
        heights.append((yy, e))
        yy = e + 28
    d.rounded_rectangle([M, top, W - M, yy + 12], radius=26, fill=CREAM)
    for i, (p, (py, _)) in enumerate(zip(pts, heights), 1):
        cx, cy = M + 56, py + f["point"].size // 2 + 2
        d.ellipse([cx - 26, cy - 26, cx + 26, cy + 26], fill=bg)
        nf = _font(BOLD, 28)
        d.text((cx - d.textlength(str(i), font=nf) / 2, cy - 17), str(i), font=nf, fill=GOLD)
        _block(d, M + 110, py, p, f["point"], INK, cw - 140, 8)
    y = yy + 12 + 34

    # easy example box
    ex = s.get("example", "")
    if ex:
        eh = _block(d, 0, 0, ex, f["ex"], 0, cw - 80, 8, draw=False)
        d.rounded_rectangle([M, y, W - M, y + eh + 84], radius=22, fill=_shade(bg, 0.72))
        d.rectangle([M, y + 18, M + 8, y + eh + 66], fill=GOLD)
        d.text((M + 36, y + 22), "EASY EXAMPLE", font=_font(BOLD, 24), fill=GOLD)
        _block(d, M + 36, y + 64, ex, f["ex"], WHITE, cw - 80, 8)

    img = _watermark(img)
    d = ImageDraw.Draw(img)
    _footer(d, n, total, "Source: " + s.get("source", "") if s.get("source") else "")
    return img


def _cover(brief, n, total):
    img, d = _frame(n, total, BURGUNDY)
    d.rounded_rectangle([M - 20, 120, W - M + 20, H - 110], radius=30, outline=GOLD, width=3)
    _pill(d, M + 20, 160, "For CSS  •  PMS  •  Competitive exams")
    y = _block(d, M + 20, 230, "Current Affairs", _font(SERIF, 80), WHITE, W - 2 * M - 40, 10)
    y = _block(d, M + 20, y, "in 2 minutes", _font(SERIF, 58), GOLD, W - 2 * M - 40, 10) + 6
    y = _block(d, M + 20, y, brief.get("date", ""), _font(SANS, 34), SOFT, W - 2 * M - 40) + 34
    d.text((M + 20, y), "TODAY'S TOPICS", font=_font(BOLD, 28), fill=GOLD)
    sw = "Swipe  →"
    sf = _font(BOLD, 30)
    d.text((W - M - 20 - d.textlength(sw, font=sf), y - 2), sw, font=sf, fill=GOLD)
    y += 52
    for i, s in enumerate(brief.get("slides", [])[:5], 1):
        d.rounded_rectangle([M + 20, y, W - M - 20, y + 64], radius=16, fill=_shade(BURGUNDY, 0.75))
        nf = _font(BOLD, 30)
        d.text((M + 46, y + 14), f"{i:02d}", font=nf, fill=GOLD)
        t = s.get("title", "")
        tf = _font(SANS, 29)
        while d.textlength(t, font=tf) > W - 2 * M - 190 and len(t) > 10:
            t = t[:-2].rstrip() + "…" if not t.endswith("…") else t[:-3].rstrip() + "…"
        d.text((M + 120, y + 16), t, font=tf, fill=WHITE)
        y += 76
    img = _watermark(img)
    d = ImageDraw.Draw(img)
    _footer(d, n, total, "Educational content")
    return img


def _facts(brief, n, total):
    img, d = _frame(n, total, NAVY)
    _pill(d, M, 120, "Key facts for MCQs")
    y = _block(d, M, 190, "Quick revision", _font(SERIF, 60), WHITE, W - 2 * M) + 20
    facts = brief.get("key_facts", [])[:6]
    for size in (31, 29, 27, 25):
        ff = _font(SANS, size)
        tot = y + sum(_block(d, 0, 0, t, ff, 0, W - 2 * M - 130, 6, draw=False) + 48 for t in facts)
        if tot <= H - 110:
            break
    for i, t in enumerate(facts, 1):
        h = _block(d, 0, 0, t, ff, 0, W - 2 * M - 130, 6, draw=False)
        d.rounded_rectangle([M, y, W - M, y + h + 30], radius=18, fill=CREAM)
        d.rounded_rectangle([M, y, M + 84, y + h + 30], radius=18, fill=GOLD)
        nf = _font(BOLD, 34)
        d.text((M + 42 - d.textlength(str(i), font=nf) / 2, y + (h + 30) / 2 - 20), str(i), font=nf, fill=INK)
        _block(d, M + 110, y + 15, t, ff, INK, W - 2 * M - 130, 6)
        y += h + 48
    img = _watermark(img)
    d = ImageDraw.Draw(img)
    _footer(d, n, total, "Save for revision")
    return img


def _question(brief, n, total):
    img, d = _frame(n, total, TEAL)
    _pill(d, M, 120, "Practice question")
    q = brief.get("exam_question", "")
    qf = _font(SERIF, 48)
    qh = _block(d, 0, 0, q, qf, 0, W - 2 * M - 80, 14, draw=False)
    d.rounded_rectangle([M, 210, W - M, 210 + qh + 90], radius=28, fill=CREAM)
    d.text((M + 36, 196), "“", font=_font(SERIF, 120), fill=GOLD)
    _block(d, M + 40, 260, q, qf, INK, W - 2 * M - 80, 14)
    y = 210 + qh + 140
    y = _block(d, M, y, "Write a short outline of your answer in the comments.", _font(SANS, 34), SOFT, W - 2 * M) + 50
    d.rounded_rectangle([M, y, W - M, y + 230], radius=28, fill=_shade(TEAL, 0.7), outline=GOLD, width=3)
    t = f"Follow {_handle()}"
    fb = _font(BOLD, 56)
    d.text(((W - d.textlength(t, font=fb)) / 2, y + 40), t, font=fb, fill=GOLD)
    t2 = "Daily current affairs  •  Save  •  Share"
    f2 = _font(SANS, 32)
    d.text(((W - d.textlength(t2, font=f2)) / 2, y + 130), t2, font=f2, fill=WHITE)
    _block(d, M, H - 170, "For educational purposes only. Personal page; views are not official.",
           _font(SANS, 24), SOFT, W - 2 * M)
    img = _watermark(img)
    d = ImageDraw.Draw(img)
    _footer(d, n, total, "")
    return img


def render(brief, outdir):
    os.makedirs(outdir, exist_ok=True)
    slides = brief.get("slides", [])
    total = len(slides) + 3
    paths = [_save(_cover(brief, 1, total), outdir, 1)]
    for i, s in enumerate(slides):
        n = i + 2
        paths.append(_save(_topic(s, n, total, BGS[i % len(BGS)]), outdir, n))
    n = len(slides) + 2
    paths.append(_save(_facts(brief, n, total), outdir, n))
    paths.append(_save(_question(brief, n + 1, total), outdir, n + 1))
    return paths


def _save(img, outdir, n):
    p = os.path.join(outdir, f"slide_{n:02d}.jpg")
    img.save(p, "JPEG", quality=92)
    return p
