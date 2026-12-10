"""Draws the variable-length square Instagram carousel (1080 x 1080 JPGs) from the brief.

Design: flat navy #0C447C, Montserrat ExtraBold headlines, Inter body, 90 px padding,
small letter-spaced label top-left, content anchored to the bottom, "Swipe →" bottom-left.
"""
import datetime
import os
from PIL import Image, ImageDraw, ImageFont
import config

W = H = 1080
PAD = 90
BG = (0x0C, 0x44, 0x7C)
WHITE = (0xFF, 0xFF, 0xFF)
BODY = (0xE6, 0xF1, 0xFB)
LABEL = (0xB5, 0xD4, 0xF4)
ACCENT = (0x85, 0xB7, 0xEB)
HERE = os.path.dirname(os.path.abspath(__file__))
HEAD, REG, MED = "Montserrat-ExtraBold.ttf", "Inter-Regular.ttf", "Inter-Medium.ttf"
_cache = {}


def _font(name, size):
    key = (name, size)
    if key not in _cache:
        _cache[key] = ImageFont.truetype(os.path.join(HERE, name), size)
    return _cache[key]


def _handle():
    h = config.BRAND_HANDLE.strip()
    return h if h.startswith("@") else "@" + h


def _short_date(text):
    for fmt in ("%d %B %Y", "%d %b %Y"):
        try:
            return datetime.datetime.strptime(text.strip(), fmt).strftime("%d %b %Y").upper()
        except (ValueError, AttributeError):
            pass
    return str(text or "").upper()


def _spaced(d, xy, text, font, fill, spacing=4):
    """Draw text with letter-spacing (Pillow has none built in)."""
    x, y = xy
    for ch in text:
        d.text((x, y), ch, font=font, fill=fill)
        x += d.textlength(ch, font=font) + spacing
    return x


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


def _base(label):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    _spaced(d, (PAD, PAD), label.upper(), _font(MED, 36), LABEL)
    return img, d


def _bottom(d, left, show_handle=True):
    f = _font(MED, 38)
    y = H - PAD - 38
    d.text((PAD, y - 4), left, font=f, fill=ACCENT)
    if show_handle:
        t = _handle()
        d.text((W - PAD - d.textlength(t, font=f), y - 4), t, font=f, fill=ACCENT)


# ---- content block, measured then drawn, anchored above the bottom line ----

def _block_items(d, tag, title, body_lines, bullets, hsize, bsize):
    """Return a list of (kind, payload, height) rows for the content block."""
    width = W - 2 * PAD
    hf, bf = _font(HEAD, hsize), _font(REG, bsize)
    rows = []
    if tag:
        rows.append(("tag", tag, 36 + 30))
    hl = _wrap(d, title, hf, width)
    rows.append(("head", (hl, hf), int(len(hl) * hsize * 1.1) + 34))
    for t in body_lines:
        ls = _wrap(d, t, bf, width)
        rows.append(("body", (ls, bf), int(len(ls) * bsize * 1.5) + 8))
    for t in bullets:
        ls = _wrap(d, t, bf, width - 44)
        rows.append(("bullet", (ls, bf), int(len(ls) * bsize * 1.5) + 14))
    return rows, len(hl)


def _content(d, tag, title, body_lines=(), bullets=(), hmax=100):
    top_limit = PAD + 36 + 60          # below the label
    bottom_limit = H - PAD - 38 - 64   # above "Swipe →"
    avail = bottom_limit - top_limit
    best = None
    for bsize in (42, 40, 38, 36, 34):         # keep body text large first
        for hsize in range(hmax, 75, -4):      # then shrink the headline a little
            rows, nlines = _block_items(d, tag, title, body_lines, bullets, hsize, bsize)
            total = sum(r[2] for r in rows)
            if total <= avail and nlines <= 3:
                best = rows
                break
        if best:
            break
    if best is None:
        best = rows
    total = sum(r[2] for r in best)
    y = max(top_limit, bottom_limit - total)
    for kind, payload, h in best:
        if kind == "tag":
            _spaced(d, (PAD, y), payload.upper(), _font(MED, 36), ACCENT)
        elif kind == "head":
            lines, f = payload
            for i, ln in enumerate(lines):
                d.text((PAD, y + int(i * f.size * 1.1)), ln, font=f, fill=WHITE)
        elif kind == "body":
            lines, f = payload
            for i, ln in enumerate(lines):
                d.text((PAD, y + int(i * f.size * 1.5)), ln, font=f, fill=BODY)
        elif kind == "bullet":
            lines, f = payload
            d.text((PAD, y), "•", font=f, fill=ACCENT)
            for i, ln in enumerate(lines):
                d.text((PAD + 44, y + int(i * f.size * 1.5)), ln, font=f, fill=BODY)
        y += h


# ---- slides ----

def _cover(brief, label, n_items):
    img, d = _base(label)
    _content(d, None, f"{n_items} headlines every CSS aspirant should know",
             [brief.get("hook", "")], hmax=100)
    _bottom(d, "Swipe →")
    return img


def _news(item, label):
    img, d = _base(label)
    pts = [p for p in item.get("points", []) if p][:3]
    _content(d, item.get("tag", "INTERNATIONAL"), item.get("title", ""), bullets=pts, hmax=96)
    _bottom(d, "Swipe →")
    return img


def _terms(brief, label):
    img, d = _base(label)
    terms = brief.get("key_terms") or []
    lines = []
    for t in terms[:5]:
        if isinstance(t, dict):
            lines.append(f"{t.get('term', '')}: {t.get('meaning', '')}")
        else:
            lines.append(str(t))
    _content(d, None, "Key terms of the day", bullets=lines, hmax=96)
    _bottom(d, f"Follow {_handle()} for daily briefs", show_handle=False)
    return img


def render(brief, outdir):
    os.makedirs(outdir, exist_ok=True)
    label = f"Daily Brief · {_short_date(brief.get('date', ''))}"
    items = brief.get("slides", [])[:8]   # 3-8 news slides, as the day needs
    imgs = [_cover(brief, label, len(items))]
    imgs += [_news(s, label) for s in items]
    imgs.append(_terms(brief, label))
    paths = []
    for n, img in enumerate(imgs, 1):
        p = os.path.join(outdir, f"slide_{n:02d}.jpg")
        img.save(p, "JPEG", quality=94)
        paths.append(p)
    return paths
