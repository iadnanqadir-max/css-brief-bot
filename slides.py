"""Draws the square Instagram carousel (1080 x 1080 JPGs) from the brief.

Four looks rotate day by day (same day = same look, so edits keep the style):
  navy     Montserrat ExtraBold + Inter, flat navy, content anchored to the bottom
  ivory    Playfair Display + Lato, warm off-white with rust accents, centred block
  charcoal Bebas Neue + Open Sans, dark grey with red tag pill, centred block
  mint     Poppins, mint green, centred text, Urdu line on the cover
Every slide: 90 px padding, label top-left, slide number top-right, @handle bottom-right.
Set the THEME environment variable to force one look.
"""
import datetime
import os
from PIL import Image, ImageDraw, ImageFont
import config

W = H = 1080
PAD = 90
HERE = os.path.dirname(os.path.abspath(__file__))


def _hex(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


THEMES = {
    "navy": dict(
        bg="#0C447C", head="#FFFFFF", body="#E6F1FB", label="#B5D4F4", accent="#85B7EB",
        f_head="Montserrat-ExtraBold.ttf", f_cover="Montserrat-ExtraBold.ttf",
        f_body="Inter-Regular.ttf", f_label="Inter-Medium.ttf",
        head_max=100, head_lh=1.1, upper=False, tag="text", anchor="bottom", align="left", bullet="•"),
    "ivory": dict(
        bg="#F0EEE9", head="#26221E", body="#4A4540", label="#6B655E", accent="#8B3A1F",
        f_head="PlayfairDisplay-Bold.ttf", f_cover="PlayfairDisplay-SemiBoldItalic.ttf",
        f_body="Lato-Regular.ttf", f_label="Lato-Bold.ttf",
        head_max=92, head_lh=1.15, upper=False, tag="text", anchor="center", align="left", bullet="—",
        quote_mark=True),
    "charcoal": dict(
        bg="#2D2D2D", head="#FFFFFF", body="#DDDDDD", label="#A8A8A8", accent="#D0534A",
        f_head="BebasNeue-Regular.ttf", f_cover="BebasNeue-Regular.ttf",
        f_body="OpenSans-Regular.ttf", f_label="OpenSans-SemiBold.ttf",
        head_max=128, head_lh=1.0, upper=True, tag="pill", anchor="center", align="left", bullet="•"),
    "mint": dict(
        bg="#E3F2EC", head="#1F4D3A", body="#2E5E4B", label="#2E7D5B", accent="#2E7D5B",
        f_head="Poppins-Bold.ttf", f_cover="Poppins-Bold.ttf",
        f_body="Poppins-Regular.ttf", f_label="Poppins-SemiBold.ttf",
        head_max=88, head_lh=1.15, upper=False, tag="text", anchor="center", align="center", bullet="",
        urdu_cover="urdu_cover.png"),
}
ORDER = ["navy", "ivory", "charcoal", "mint"]
_cache = {}


def _font(name, size):
    key = (name, size)
    if key not in _cache:
        _cache[key] = ImageFont.truetype(os.path.join(HERE, name), size)
    return _cache[key]


def _handle():
    h = config.BRAND_HANDLE.strip()
    return h if h.startswith("@") else "@" + h


def _parse_date(text):
    for fmt in ("%d %B %Y", "%d %b %Y"):
        try:
            return datetime.datetime.strptime(str(text).strip(), fmt).date()
        except ValueError:
            pass
    return datetime.date.today()


def pick_theme(brief):
    forced = os.environ.get("THEME", "").strip().lower()
    if forced in THEMES:
        return forced
    return ORDER[_parse_date(brief.get("date", "")).toordinal() % len(ORDER)]


def _spaced_width(d, text, font, spacing):
    return sum(d.textlength(ch, font=font) + spacing for ch in text) - spacing


def _spaced(d, x, y, text, font, fill, spacing=4):
    for ch in text:
        d.text((x, y), ch, font=font, fill=fill)
        x += d.textlength(ch, font=font) + spacing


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


class Slide:
    def __init__(self, t, label, n, total):
        self.t = t
        self.img = Image.new("RGB", (W, H), _hex(t["bg"]))
        self.d = ImageDraw.Draw(self.img)
        lf = _font(t["f_label"], 32)
        _spaced(self.d, PAD, PAD, label.upper(), lf, _hex(t["label"]), 4)
        num = f"{n:02d} / {total:02d}"
        self.d.text((W - PAD - _spaced_width(self.d, num, lf, 2), PAD), "", font=lf)
        _spaced(self.d, W - PAD - _spaced_width(self.d, num, lf, 2), PAD, num, lf, _hex(t["label"]), 2)

    def bottom(self, left, show_handle=True):
        t, d = self.t, self.d
        f = _font(t["f_label"], 36)
        y = H - PAD - 40
        if t["align"] == "center" and not show_handle:
            d.text(((W - d.textlength(left, font=f)) / 2, y), left, font=f, fill=_hex(t["accent"]))
            return
        if left.endswith("→"):   # not every font has an arrow, so draw it with Inter
            word = left[:-1]
            d.text((PAD, y), word, font=f, fill=_hex(t["accent"]))
            af = _font("Inter-Medium.ttf", 36)
            d.text((PAD + d.textlength(word, font=f), y + 2), "→", font=af, fill=_hex(t["accent"]))
        else:
            d.text((PAD, y), left, font=f, fill=_hex(t["accent"]))
        if show_handle:
            h = _handle()
            d.text((W - PAD - d.textlength(h, font=f), y), h, font=f, fill=_hex(t["accent"]))

    # measure + draw the main block
    def _rows(self, tag, title, body, bullets, hsize, bsize, cover):
        t, d = self.t, self.d
        width = W - 2 * PAD
        hf = _font(t["f_cover"] if cover else t["f_head"], hsize)
        bf = _font(t["f_body"], bsize)
        rows = []
        if cover and t.get("urdu_cover"):
            rows.append(("urdu", None, 150))
        if cover and t.get("quote_mark"):
            rows.append(("quote", None, 110))
        if tag:
            rows.append(("tag", tag, 86 if t["tag"] == "pill" else 64))
        title = title.upper() if t["upper"] else title
        hl = _wrap(d, title, hf, width)
        rows.append(("head", (hl, hf), int(len(hl) * hsize * t["head_lh"]) + 36))
        for s in body:
            ls = _wrap(d, s, bf, width)
            rows.append(("body", (ls, bf), int(len(ls) * bsize * 1.5) + 8))
        indent = 0 if t["align"] == "center" or not t["bullet"] else 48
        for s in bullets:
            ls = []
            for part in str(s).split("\n"):   # a line break inside a bullet starts a new line
                ls += _wrap(d, part, bf, width - indent)
            rows.append(("bullet", (ls, bf, indent), int(len(ls) * bsize * 1.5) + 18))
        return rows, len(hl)

    def block(self, tag, title, body=(), bullets=(), cover=False):
        t, d = self.t, self.d
        top, bottom = PAD + 32 + 70, H - PAD - 40 - 60
        hmax = t["head_max"] + (8 if cover else 0)
        chosen = None
        for bsize in (42, 40, 38, 36, 34):
            for hsize in range(hmax, int(hmax * 0.74), -4):
                rows, nl = self._rows(tag, title, body, bullets, hsize, bsize, cover)
                if sum(r[2] for r in rows) <= bottom - top and nl <= (4 if t["upper"] else 3):
                    chosen = rows
                    break
            if chosen:
                break
        rows = chosen or rows
        total = sum(r[2] for r in rows)
        y = bottom - total if t["anchor"] == "bottom" else top + (bottom - top - total) // 2
        y = max(top, y)
        center = t["align"] == "center"

        def x_for(w):
            return (W - w) / 2 if center else PAD

        for kind, p, h in rows:
            if kind == "urdu":
                u = Image.open(os.path.join(HERE, t["urdu_cover"])).convert("RGBA")
                self.img.paste(u, (int(x_for(u.width)), y), u)
            elif kind == "quote":
                qf = _font(t["f_head"], 150)
                d.text((PAD - 4, y - 40), "“", font=qf, fill=_hex(t["accent"]))
            elif kind == "tag":
                txt = p.upper()
                if t["tag"] == "pill":
                    pf = _font(t["f_head"], 46)
                    w = d.textlength(txt, font=pf) + 40
                    d.rounded_rectangle([x_for(w), y, x_for(w) + w, y + 62], radius=8, fill=_hex(t["accent"]))
                    d.text((x_for(w) + 20, y + 7), txt, font=pf, fill=(255, 255, 255))
                else:
                    lf = _font(t["f_label"], 34)
                    _spaced(d, x_for(_spaced_width(d, txt, lf, 4)), y, txt, lf, _hex(t["accent"]), 4)
            elif kind == "head":
                lines, f = p
                for i, ln in enumerate(lines):
                    d.text((x_for(d.textlength(ln, font=f)), y + int(i * f.size * t["head_lh"])), ln,
                           font=f, fill=_hex(t["head"]))
            elif kind == "body":
                lines, f = p
                for i, ln in enumerate(lines):
                    d.text((x_for(d.textlength(ln, font=f)), y + int(i * f.size * 1.5)), ln,
                           font=f, fill=_hex(t["body"]))
            elif kind == "bullet":
                lines, f, indent = p
                if indent:
                    d.text((PAD, y), t["bullet"], font=f, fill=_hex(t["accent"]))
                for i, ln in enumerate(lines):
                    x = x_for(d.textlength(ln, font=f)) if center else PAD + indent
                    d.text((x, y + int(i * f.size * 1.5)), ln, font=f, fill=_hex(t["body"]))
            y += h


def render(brief, outdir):
    os.makedirs(outdir, exist_ok=True)
    t = THEMES[pick_theme(brief)]
    day = _parse_date(brief.get("date", ""))
    label = brief.get("label") or f"Daily Brief · {day.strftime('%d %b').upper()}"
    items = brief.get("slides", [])[:8]
    dd = brief.get("deep_dive") or {}
    mcqs = [m for m in (brief.get("mcqs") or []) if isinstance(m, dict) and m.get("q")][:3]
    total = len(items) + 2 + (1 if dd.get("title") else 0) + (1 if mcqs else 0)
    slides = []
    n = 1

    s = Slide(t, label, n, total)
    teasers = [x for x in (brief.get("teasers") or []) if x][:3]
    if brief.get("cover_title"):
        s.block(None, brief["cover_title"], [brief.get("hook", "")], cover=True)
    elif teasers:
        s.block(None, "Today for CSS aspirants", teasers, cover=True)
    else:
        s.block(None, f"{len(items)} headlines every CSS aspirant should know", [brief.get("hook", "")], cover=True)
    s.bottom("Swipe →")
    slides.append(s)

    for it in items:
        n += 1
        s = Slide(t, label, n, total)
        pts = [p for p in it.get("points", []) if p][:3]
        if it.get("analysis"):
            pts = pts[:2] + ["Analysis: " + it["analysis"]]
        tag = it.get("tag", "INTERNATIONAL")
        if it.get("paper"):
            tag = f"{tag} · {it['paper']}"
        s.block(tag, it.get("title", ""), bullets=pts)
        s.bottom("Swipe →")
        slides.append(s)

    if dd.get("title"):
        n += 1
        s = Slide(t, label, n, total)
        rows = []
        for key, name in (("background", "Background"), ("impact", "Impact"), ("challenges", "Challenges"),
                          ("exam_question", "Exam question")):
            if dd.get(key):
                rows.append(f"{name}: {dd[key]}")
        tag = "ANALYSIS OF THE DAY" + (f" · {dd['paper']}" if dd.get("paper") else "")
        s.block(tag, dd["title"], bullets=rows)
        s.bottom("Swipe →")
        slides.append(s)

    if mcqs:
        n += 1
        s = Slide(t, label, n, total)
        rows = []
        for i, m in enumerate(mcqs, 1):
            opts = "   ".join(f"({chr(97 + j)}) {o}" for j, o in enumerate((m.get("options") or [])[:4]))
            rows.append(f"Q{i}. {m['q']}\n{opts}")
        s.block("TEST YOURSELF", "Quick quiz", ["Answers in the caption. Comment yours!"], bullets=rows)
        s.bottom("Swipe →")
        slides.append(s)

    n += 1
    s = Slide(t, label, n, total)
    terms = []
    for k in (brief.get("key_terms") or [])[:5]:
        terms.append(f"{k.get('term', '')}: {k.get('meaning', '')}" if isinstance(k, dict) else str(k))
    s.block(None, brief.get("terms_title") or "Key terms of the day", bullets=terms)
    s.bottom(f"Follow {_handle()} for daily briefs", show_handle=False)
    slides.append(s)

    paths = []
    for n, s in enumerate(slides, 1):
        p = os.path.join(outdir, f"slide_{n:02d}.jpg")
        s.img.save(p, "JPEG", quality=94)
        paths.append(p)
    return paths
