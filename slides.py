"""Draws the Instagram carousel (1080x1350 portrait JPGs) from the brief."""
import os
from PIL import Image, ImageDraw, ImageFont
import config

W, H = 1080, 1350
BG = (14, 27, 48)          # deep navy
CARD = (22, 40, 68)
ACCENT = (232, 182, 76)    # gold
TEXT = (240, 242, 245)
MUTED = (160, 172, 190)
HERE = os.path.dirname(os.path.abspath(__file__))


def _font(name, size):
    return ImageFont.truetype(os.path.join(HERE, name), size)


SANS, BOLD, SERIF = "DejaVuSans.ttf", "DejaVuSans-Bold.ttf", "DejaVuSerif-Bold.ttf"


def _wrap(draw, text, font, width):
    words, lines, line = text.split(), [], ""
    for w in words:
        test = (line + " " + w).strip()
        if draw.textlength(test, font=font) <= width:
            line = test
        else:
            if line:
                lines.append(line)
            line = w
    if line:
        lines.append(line)
    return lines


def _frame(n, total):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 14], fill=ACCENT)
    f = _font(SANS, 28)
    d.text((70, H - 80), config.BRAND_HANDLE, font=f, fill=MUTED)
    label = f"{n}/{total}"
    d.text((W - 70 - d.textlength(label, font=f), H - 80), label, font=f, fill=MUTED)
    return img, d


def _pill(d, x, y, text):
    f = _font(BOLD, 28)
    w = d.textlength(text.upper(), font=f)
    d.rounded_rectangle([x, y, x + w + 44, y + 54], radius=27, fill=ACCENT)
    d.text((x + 22, y + 11), text.upper(), font=f, fill=BG)
    return y + 54


def _block(d, x, y, text, font, color, width, gap=12):
    for line in _wrap(d, text, font, width):
        d.text((x, y), line, font=font, fill=color)
        y += font.size + gap
    return y


def _fit_points(d, title, points, top, bottom, width):
    """Shrink font until title + points fit."""
    for size in (40, 37, 34, 31, 28):
        tf, pf = _font(SERIF, size + 22), _font(SANS, size)
        y = top + len(_wrap(d, title, tf, width)) * (tf.size + 14) + 40
        for p in points:
            y += len(_wrap(d, p, pf, width - 50)) * (pf.size + 12) + 34
        if y <= bottom:
            return tf, pf
    return tf, pf


def render(brief, outdir):
    os.makedirs(outdir, exist_ok=True)
    slides = brief.get("slides", [])
    total = len(slides) + 3
    paths, n = [], 1

    # Cover
    img, d = _frame(n, total)
    d.text((70, 300), config.BRAND_NAME.upper(), font=_font(BOLD, 34), fill=ACCENT)
    y = _block(d, 70, 370, "Today's editorials, decoded for CSS & PMS", _font(SERIF, 76), TEXT, W - 140, 18)
    y = _block(d, 70, y + 40, brief.get("date", ""), _font(SANS, 40), MUTED, W - 140)
    _block(d, 70, y + 10, config.PAPERS, _font(SANS, 40), MUTED, W - 140)
    y = 1000
    for s in slides[:5]:
        d.text((70, y), "•  " + s.get("title", ""), font=_font(SANS, 30), fill=TEXT)
        y += 46
    paths.append(_save(img, outdir, n)); n += 1

    # Topic slides
    for s in slides:
        img, d = _frame(n, total)
        y = _pill(d, 70, 90, s.get("tag", "Current Affairs")) + 50
        tf, pf = _fit_points(d, s.get("title", ""), s.get("points", []), y, H - 220, W - 140)
        y = _block(d, 70, y, s.get("title", ""), tf, TEXT, W - 140, 14) + 40
        for p in s.get("points", []):
            d.ellipse([72, y + pf.size // 2 - 7, 86, y + pf.size // 2 + 7], fill=ACCENT)
            y = _block(d, 120, y, p, pf, TEXT, W - 190) + 34
        src = s.get("source", "")
        if src:
            d.text((70, H - 150), "Source: " + src, font=_font(SANS, 26), fill=MUTED)
        paths.append(_save(img, outdir, n)); n += 1

    # Key facts
    img, d = _frame(n, total)
    y = _pill(d, 70, 90, "Key facts") + 50
    y = _block(d, 70, y, "Note these down", _font(SERIF, 62), TEXT, W - 140) + 40
    for fct in brief.get("key_facts", [])[:6]:
        d.rounded_rectangle([70, y, W - 70, y + 8], radius=4, fill=CARD)
        y = _block(d, 70, y + 30, fct, _font(SANS, 33), TEXT, W - 140) + 26
    paths.append(_save(img, outdir, n)); n += 1

    # Exam question + CTA
    img, d = _frame(n, total)
    y = _pill(d, 70, 90, "Possible question") + 70
    d.rounded_rectangle([70, y, W - 70, y + 520], radius=30, fill=CARD)
    _block(d, 110, y + 50, brief.get("exam_question", ""), _font(SERIF, 46), TEXT, W - 220, 16)
    y += 600
    y = _block(d, 70, y, "Write your answer outline in the comments.", _font(SANS, 34), MUTED, W - 140)
    _block(d, 70, y + 30, f"Follow {config.BRAND_HANDLE} for a brief every morning. Save this post.",
           _font(BOLD, 36), ACCENT, W - 140)
    paths.append(_save(img, outdir, n))
    return paths


def _save(img, outdir, n):
    p = os.path.join(outdir, f"slide_{n:02d}.jpg")
    img.save(p, "JPEG", quality=92)
    return p
