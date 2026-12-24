"""The web app: daily run, WhatsApp webhook (your OK / EDIT / SKIP), and image hosting."""
import datetime
import json
import os
import threading
import time
import traceback

from fastapi import FastAPI, Request, Response, BackgroundTasks, HTTPException
from fastapi.staticfiles import StaticFiles

import config
import brief as brief_mod
import slides
import whatsapp as wa
import instagram as ig

os.makedirs(os.path.join(config.DATA_DIR, "media"), exist_ok=True)
STATE_FILE = os.path.join(config.DATA_DIR, "state.json")
LOCK = threading.Lock()
SEEN = set()

app = FastAPI()


@app.on_event("startup")
def _link_whatsapp_account():
    """Make sure Meta forwards incoming WhatsApp messages (your OK/SKIP) to this app."""
    def go():
        import requests
        try:
            r = requests.post(
                f"https://graph.facebook.com/{config.GRAPH_VERSION}/{config.WA_BUSINESS_ACCOUNT_ID}/subscribed_apps",
                params={"access_token": config.WA_TOKEN}, timeout=30)
            print(f"[startup] link WhatsApp account to app: {r.status_code} {r.text[:200]}", flush=True)
        except Exception as e:
            print(f"[startup] link WhatsApp account failed: {e}", flush=True)
    threading.Thread(target=go, daemon=True).start()
app.mount("/media", StaticFiles(directory=os.path.join(config.DATA_DIR, "media")), name="media")

AUTO = ", ".join("@" + a["name"] for a in config.IG_ACCOUNTS if a.get("auto"))
MANUAL = ", ".join("@" + a["name"] for a in config.IG_ACCOUNTS if not a.get("auto"))
HOLD_HELP = "\n*HOLD* – pause everything  ·  *RESUME* – start again"
HELP = ((f"{AUTO} auto-posts at 8:00 am unless you reply SKIP." if AUTO else "Nothing is posted automatically.")
        + (f" {MANUAL} posts only after your OK." if MANUAL else "") + "\n"
        "Reply:\n*OK* – post to all accounts now\n*OK " + (config.IG_ACCOUNTS[0]["name"] if config.IG_ACCOUNTS else "name") + "* – post to one account only\n*EDIT: your instruction* – e.g. EDIT: make slide 2 shorter\n"
        "*SKIP* – don't post today\n*PREVIEW* – send the preview again\n*RUN* – make a fresh brief now" + HOLD_HELP)


# ---------- state ----------
def load():
    try:
        with open(STATE_FILE) as f:
            return json.load(f)
    except Exception:
        return {}


def held(state=None):
    """Posting is on hold until you reply RESUME. After a redeploy it starts held unless env HOLD=0."""
    state = load() if state is None else state
    if "hold" not in state:
        return os.environ.get("HOLD", "1") != "0"
    return bool(state["hold"])


def save(state):
    with open(STATE_FILE, "w") as f:
        json.dump(state, f, ensure_ascii=False, indent=1)


# ---------- core steps ----------
def build(b, state):
    version = str(int(time.time()))
    outdir = os.path.join(config.DATA_DIR, "media", version)
    paths = slides.render(b, outdir)
    state.update(status="pending", brief=b, version=version, posted={},
                 images=[f"{config.PUBLIC_BASE_URL}/media/{version}/{os.path.basename(p)}" for p in paths])
    save(state)


def caption_of(b):
    cap = b.get("caption", "").strip()
    mcqs = [m for m in (b.get("mcqs") or []) if isinstance(m, dict) and m.get("answer")][:3]
    if mcqs:
        cap += "\n\nQuiz answers: " + ", ".join(f"Q{i}-{str(m['answer']).strip().lower()[:1]}" for i, m in enumerate(mcqs, 1))
    return cap + "\n\n" + " ".join(b.get("hashtags", [])[:30])


def post_accounts(state, accounts, label="Posted"):
    """Post today's carousel to the given accounts, skipping ones already done."""
    posted = state.setdefault("posted", {})
    for acc in accounts:
        if acc["name"] in posted:
            continue
        try:
            _, link = ig.publish_carousel(state["images"], caption_of(state["brief"]), acc["id"], acc.get("page_id"))
            posted[acc["name"]] = link
            save(state)
            wa.send_text(f"✅ {label} to @{acc['name']}: {link}")
        except Exception as e:
            wa.send_text(f"⚠️ Posting to @{acc['name']} failed: {e}\nReply OK {acc['name']} to retry.")
    if all(a["name"] in posted for a in config.IG_ACCOUNTS):
        state["status"] = "posted"
    save(state)


def send_preview(state):
    r = wa.send_text(f"📰 Today's brief is ready ({state['brief'].get('date', '')}). Preview below 👇")
    if wa.window_closed(r):
        wa.send_template()           # WhatsApp needs a template outside the 24h window
        state["awaiting_reply"] = True
        save(state)
        return
    for i, url in enumerate(state["images"]):
        wa.send_image(url, f"Slide {i + 1}/{len(state['images'])}")
        time.sleep(1)
    wa.send_text("*Caption:*\n\n" + caption_of(state["brief"]))
    wa.send_text(HELP)
    state["awaiting_reply"] = False
    save(state)


def daily_run():
    with LOCK:
        state = load()
        try:
            history = state.get("history") or [  # seed after a redeploy (server disk is wiped)
                {"title": "IMF $1.2 billion tranche for Pakistan", "points": "IMF approval and release of the tranche"}]
            history = history[-40:]
            recent = [h["title"] + (" — " + h["points"] if h.get("points") else "") for h in history]
            b = brief_mod.generate_brief(recent)
            build(b, state)
            for it in b.get("slides", []):
                history.append({"date": b.get("date", ""), "title": it.get("title", ""),
                                "points": "; ".join(it.get("points", [])[:2])})
            state["history"] = history[-40:]   # about the last 5-6 days
            save(state)
            send_preview(state)
        except Exception as e:
            traceback.print_exc()
            wa.send_text(f"⚠️ Today's brief failed: {e}\nReply RUN to try again.")


def handle_command(text):
    cmd = text.strip()
    low = cmd.lower()
    with LOCK:
        state = load()
        if state.get("awaiting_reply") and state.get("status") == "pending" and low not in ("skip",):
            send_preview(state)  # first reply after a template just opens the chat window
            return
        words = low.split()
        if low in ("hold", "pause", "stop"):
            state["hold"] = True
            save(state)
            wa.send_text("⏸️ On hold. No briefs, reminders or posts until you reply RESUME.")
            return
        if low in ("resume", "start"):
            state["hold"] = False
            save(state)
            wa.send_text("▶️ Resumed. The next brief comes at 7:00 am. (Reply HOLD to pause again.)")
            return
        if words and words[0] in ("ok", "yes", "post", "haan", "ji"):
            if state.get("status") != "pending":
                wa.send_text("Nothing is waiting to be posted. Reply RUN to make a new brief.")
                return
            target = words[1].lstrip("@") if len(words) > 1 else ""
            accounts = [a for a in config.IG_ACCOUNTS if not target or target in a["name"]]
            if not accounts:
                wa.send_text("I don't know that account. Accounts: " + ", ".join(a["name"] for a in config.IG_ACCOUNTS))
                return
            wa.send_text("Posting to Instagram…")
            post_accounts(state, accounts)
        elif low.startswith("edit"):
            if not state.get("brief"):
                wa.send_text("No brief to edit yet. Reply RUN.")
                return
            wa.send_text("Revising… (about a minute)")
            try:
                b = brief_mod.revise_brief(state["brief"], cmd[4:].lstrip(" :-"))
                build(b, state)
                send_preview(state)
            except Exception as e:
                wa.send_text(f"⚠️ Revision failed: {e}")
        elif low == "skip":
            state["status"] = "skipped"
            save(state)
            wa.send_text("Okay, nothing will be posted today.")
        elif low == "preview" and state.get("images"):
            send_preview(state)
        elif low == "run":
            pass  # handled outside the lock below
        elif low in ("👍", "hi", "hello", "ok👍", "thanks", "thank you", "yes!", "done", "salam", "aoa"):
            wa.send_text("✅ Noted. Tomorrow's brief will reach you at 7:00 am.")
        else:
            wa.send_text(HELP)
    if low == "run":
        wa.send_text("Making a fresh brief… (2–4 minutes)")
        daily_run()


# ---------- routes ----------
@app.get("/")
def home():
    s = load()
    return {"ok": True, "status": s.get("status", "none"), "hold": held(s)}


PRIVACY_HTML = """<!DOCTYPE html><html><head><meta charset="utf-8">
<title>CSS Brief Bot - Privacy Policy</title></head>
<body style="font-family:sans-serif;max-width:720px;margin:40px auto;line-height:1.6">
<h1>Privacy Policy - CSS Brief Bot</h1>
<p>CSS Brief Bot is a personal tool run by Rizwan Qadir. It prepares a daily
newspaper highlights post for CSS/PMS aspirants, sends a preview to its owner
on WhatsApp, and publishes to the owner's own Instagram account after approval.</p>
<h2>Data we use</h2>
<p>The bot only processes messages sent by its owner's WhatsApp number. Messages
from anyone else are ignored and not stored. It does not collect, sell or share
personal data of Instagram or WhatsApp users.</p>
<h2>Storage</h2>
<p>Only the current day's draft post is kept temporarily on the server and is
overwritten the next day.</p>
<h2>Data deletion</h2>
<p>To request deletion of any data, contact iadnanqadir@gmail.com. Any data will
be deleted within 7 days.</p>
<p>Last updated: 10 December 2026</p>
</body></html>"""


@app.get("/privacy")
def privacy():
    return Response(content=PRIVACY_HTML, media_type="text/html")


def _today_pkt():
    return datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=5))).date()


def _has_todays_brief(state):
    try:
        d = datetime.datetime.strptime(state["brief"].get("date", ""), "%d %B %Y").date()
    except (ValueError, KeyError, AttributeError):
        return False
    return d == _today_pkt()


@app.get("/run")
def run(key: str, bg: BackgroundTasks, backup: int = 0):
    """backup=1 is used by the 7:15 / 7:30 safety runs: they only act if today's brief is missing."""
    if key != config.RUN_SECRET:
        raise HTTPException(403)
    if held():
        return {"started": False, "reason": "on hold"}
    if backup and _has_todays_brief(load()):
        return {"started": False, "reason": "today's brief already exists"}
    bg.add_task(daily_run)
    return {"started": True}


def auto_post():
    """Called by a second cron (e.g. 7:45). Posts today's brief if you haven't replied SKIP."""
    with LOCK:
        state = load()
        if state.get("status") != "pending":
            return
        # Only auto-post today's brief, never an old one left over from a failed day.
        today = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=5))).date()
        try:
            bday = datetime.datetime.strptime(state["brief"].get("date", ""), "%d %B %Y").date()
        except (ValueError, KeyError):
            bday = None
        if bday != today:
            return
        post_accounts(state, [a for a in config.IG_ACCOUNTS if a.get("auto")], "Auto-posted")
        waiting = [a["name"] for a in config.IG_ACCOUNTS if a["name"] not in state.get("posted", {})]
        if waiting:
            wa.send_text("Still waiting for your OK: " + ", ".join("@" + w for w in waiting)
                         + "\nReply OK to post there too, or SKIP.")


def custom_run(b):
    """Send a ready-made special post (e.g. one topic in depth) for your OK, like the daily brief."""
    with LOCK:
        state = load()
        try:
            build(b, state)
            send_preview(state)
        except Exception as e:
            traceback.print_exc()
            wa.send_text(f"⚠️ Special post failed: {e}")


@app.post("/custom")
async def custom(key: str, request: Request, bg: BackgroundTasks):
    if key != config.RUN_SECRET:
        raise HTTPException(403)
    b = await request.json()
    if not b.get("slides"):
        raise HTTPException(400, "no slides")
    bg.add_task(custom_run, b)
    return {"started": True}


NUDGE = "🌙 Reply 👍 to receive tomorrow's 7:00 am brief. (WhatsApp only lets the bot message you if you've replied in the last 24 hours.)"


@app.get("/nudge")
def nudge(key: str):
    """Evening reminder that keeps WhatsApp's 24-hour window open (free; it only arrives if the window is open)."""
    if key != config.RUN_SECRET:
        raise HTTPException(403)
    if held():
        return {"sent": False, "reason": "on hold"}
    r = wa.send_text(NUDGE)
    return {"sent": not wa.window_closed(r)}


# CSS 2027 written exam begins 27 Jan 2027: one revision post a day from 1 to 26 January.
COUNTDOWN = {
    1: "Top 10 Pakistan events of 2026",
    2: "Pakistan's economy in 2026: key numbers",
    3: "International summits of 2026",
    4: "Pakistan's foreign relations in 2026",
    5: "Climate change and COP31 (2026)",
    6: "Global economy and trade in 2026",
    7: "UN and international organisations in 2026",
    8: "Science and technology breakthroughs of 2026",
    9: "Global health in 2026",
    10: "Pakistan's energy sector in 2026",
    11: "Water security in Pakistan",
    12: "Education and human development indicators",
    13: "Gender and social indicators for Pakistan",
    14: "Governance and public-sector reforms in Pakistan, 2026",
    15: "Pakistan and the Muslim world: OIC and GCC",
    16: "CPEC and China-Pakistan economic ties in 2026",
    17: "Great-power competition: US, China, Russia in 2026",
    18: "Regional organisations: SCO, ECO, SAARC",
    19: "Pakistan in global indices and rankings, 2026",
    20: "Important reports and firsts of 2026 (MCQ bank)",
    21: "Major international awards and appointments of 2026",
    22: "Afghanistan and Central Asian connectivity",
    23: "Food security and agriculture in Pakistan",
    24: "Population and urbanisation in Pakistan",
    25: "Top essay themes from the news of 2026",
    26: "Last-day rapid revision: 2026 in key facts",
}


def revision_run(day, topic):
    with LOCK:
        state = load()
        try:
            b = brief_mod.generate_revision(topic, day, 27 - day)
            b["label"] = f"CSS 2027 Countdown · Day {day}"
            build(b, state)
            send_preview(state)
        except Exception as e:
            traceback.print_exc()
            wa.send_text(f"⚠️ Countdown post failed: {e}")


@app.get("/revision")
def revision(key: str, bg: BackgroundTasks, day: int = 0):
    """Evening CSS 2027 countdown post (1-26 January only), sent to WhatsApp for your OK."""
    if key != config.RUN_SECRET:
        raise HTTPException(403)
    if held():
        return {"started": False, "reason": "on hold"}
    today = _today_pkt()
    if not day:
        if today.year != 2027 or today.month != 1:
            return {"started": False, "reason": "countdown runs 1-26 January 2027 only"}
        day = today.day
    topic = COUNTDOWN.get(day)
    if not topic:
        return {"started": False, "reason": "no countdown topic for this day"}
    bg.add_task(revision_run, day, topic)
    return {"started": True, "day": day, "topic": topic}


def monthly_run(year, month):
    import requests
    from PIL import Image, ImageDraw
    try:
        tz = datetime.timezone(datetime.timedelta(hours=5))
        since = datetime.datetime(year, month, 1, tzinfo=tz)
        until = datetime.datetime(year + (month == 12), month % 12 + 1, 1, tzinfo=tz)
        acct = next((a for a in config.IG_ACCOUNTS if a["name"] == "irizmemon"), config.IG_ACCOUNTS[0])
        posts = ig.list_carousel_images(acct["id"], acct.get("page_id"), since, until)
        if not posts:
            wa.send_text(f"No posts found for {since.strftime('%B %Y')}, so no monthly PDF.")
            return
        title = since.strftime("%B %Y")
        cover = Image.new("RGB", (1080, 1080), (12, 68, 124))
        d = ImageDraw.Draw(cover)
        f1, f2 = slides._font("Montserrat-ExtraBold.ttf", 92), slides._font("Inter-Regular.ttf", 44)
        for y, (txt, f) in zip((300, 420, 560, 640, 900), (("Current Affairs", f1), (title, f1),
                               ("for CSS & PMS aspirants", f2), (f"{len(posts)} daily briefs in one file", f2),
                               (slides._handle(), f2))):
            d.text(((1080 - d.textlength(txt, font=f)) / 2, y), txt, font=f, fill=(255, 255, 255))
        import io
        import img2pdf
        buf = io.BytesIO()
        cover.save(buf, "JPEG", quality=90)
        pages = [buf.getvalue()]          # keep JPEG bytes as they are: low memory on the free server
        for _, urls in posts:
            for u in urls:
                try:
                    data = requests.get(u, timeout=60).content
                    if data[:2] == b"\xff\xd8":
                        pages.append(data)
                except Exception:
                    pass
        name = f"Current-Affairs-{since.strftime('%B-%Y')}-irizmemon.pdf"
        folder = os.path.join(config.DATA_DIR, "media", "monthly")
        os.makedirs(folder, exist_ok=True)
        with open(os.path.join(folder, name), "wb") as fh:
            fh.write(img2pdf.convert(pages))
        url = f"{config.PUBLIC_BASE_URL.rstrip('/')}/media/monthly/{name}"
        r = wa.send_document(url, name, f"📚 {title} compilation: {len(posts)} briefs, {len(pages)} pages. "
                                         "Forward it to aspirants and groups.")
        if wa.window_closed(r):
            print("[monthly] WhatsApp window closed; PDF at " + url, flush=True)
    except Exception as e:
        traceback.print_exc()
        wa.send_text(f"⚠️ Monthly PDF failed: {e}")


@app.get("/monthly")
def monthly(key: str, bg: BackgroundTasks, month: str = ""):
    """PDF of a month's Instagram posts, sent to WhatsApp. Default: the month just ended if run on the 1st-3rd,
    otherwise the current month so far."""
    if key != config.RUN_SECRET:
        raise HTTPException(403)
    today = _today_pkt()
    if month:
        y, m = (int(x) for x in month.split("-"))
    elif today.day <= 3:
        y, m = (today.year - 1, 12) if today.month == 1 else (today.year, today.month - 1)
    else:
        y, m = today.year, today.month
    bg.add_task(monthly_run, y, m)
    return {"started": True, "month": f"{y}-{m:02d}"}


@app.get("/autopost")
def autopost(key: str, bg: BackgroundTasks):
    if key != config.RUN_SECRET:
        raise HTTPException(403)
    if held():
        return {"started": False, "reason": "on hold"}
    bg.add_task(auto_post)
    return {"started": True}


@app.get("/webhook")
def verify(request: Request):
    p = request.query_params
    if p.get("hub.mode") == "subscribe" and p.get("hub.verify_token") == config.WA_VERIFY_TOKEN:
        return Response(p.get("hub.challenge", ""), media_type="text/plain")
    raise HTTPException(403)


@app.post("/webhook")
async def incoming(request: Request, bg: BackgroundTasks):
    body = await request.json()
    try:
        for entry in body.get("entry", []):
            for change in entry.get("changes", []):
                for m in change.get("value", {}).get("messages", []):
                    print(f"[webhook] message from ...{str(m.get('from'))[-4:]}", flush=True)
                    if m.get("from") != config.OWNER_WHATSAPP or m.get("id") in SEEN:
                        continue  # only YOU can control the bot
                    SEEN.add(m["id"])
                    text = (m.get("text", {}).get("body")
                            or m.get("button", {}).get("text")
                            or m.get("interactive", {}).get("button_reply", {}).get("title") or "")
                    if text:
                        bg.add_task(handle_command, text)
    except Exception:
        traceback.print_exc()
    return {"ok": True}  # always answer Meta quickly
