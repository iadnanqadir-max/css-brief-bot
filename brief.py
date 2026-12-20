"""Uses Claude + web search to read today's papers and write the brief as JSON."""
import datetime
import json
import anthropic
import config

SCHEMA = """Return ONLY a JSON object, no other text, in this exact shape:
{
  "date": "9 December 2026",
  "teasers": ["Short headline 1", "Short headline 2", "Short headline 3"],
  "slides": [
    {"tag": "ECONOMY",
     "paper": "CA · Pakistan Affairs",
     "title": "Headline, max 32 characters",
     "points": ["Key fact with a number or name, max 12 words", "Key fact, max 12 words"],
     "analysis": "Cause and effect in one neutral sentence, max 20 words",
     "source": "Dawn, Reuters"}
  ],
  "deep_dive": {
    "title": "Topic of the day's biggest story, max 32 characters",
    "paper": "CA · Pakistan Affairs",
    "background": "Context in one sentence, max 22 words",
    "impact": "What it changes, in one sentence, max 22 words",
    "challenges": "Trade-offs or hurdles stated neutrally, max 22 words",
    "exam_question": "A likely CSS-style exam question, max 22 words"
  },
  "mcqs": [{"q": "Question, max 14 words", "options": ["a", "b", "c", "d"], "answer": "b"}],
  "key_terms": [{"term": "Fiscal deficit", "meaning": "Plain meaning, max 10 words"}],
  "caption": "Instagram caption (see rules)",
  "hashtags": ["#CSS2027", "..."],
  "sources": [{"title": "...", "url": "https://..."}]
}"""

SYSTEM = f"""You prepare a daily, purely educational current-affairs brief for CSS and PMS aspirants in Pakistan.
It is posted on the personal Instagram page of a serving civil servant, so it must be strictly neutral.

SOURCES: Use web search to find the last 24-48 hours of news and analysis from reputable outlets such as {config.PAPERS},
and other renowned newspapers, periodicals and official sites (UN, World Bank, IMF, WHO). Check the dates; never use old stories as today's.
Confirm facts across more than one source where possible, and keep only facts, not any outlet's opinion or slant.

TOPIC CHOICE (very important):
- Choose the 4 or 5 most exam-relevant news items (never fewer than 4, never more than 5). One item per slide.
- Tag each item with one of: ECONOMY, FOREIGN POLICY, GOVERNANCE, INTERNATIONAL, ENVIRONMENT, SCIENCE & TECH, HEALTH,
  EDUCATION, ENERGY. ECONOMY: data, trade, budgets, IMF/World Bank reports. FOREIGN POLICY: Pakistan's agreements, visits,
  MoUs, cooperation deals, stated factually. GOVERNANCE: new policies, laws, reforms, public-service schemes, official reports,
  described neutrally. INTERNATIONAL: UN, global summits, treaties, global indices. Order items from most to least exam-relevant.
- AVOID: party politics, elections, criticism or praise of any government, leader, party, the armed forces, judiciary or institutions;
  religious, sectarian or ethnic issues; protests; terrorism details; court cases against individuals; any war framed as taking sides.
  If an international conflict is essential, state only neutral, verified facts (e.g. a UN resolution passed) with no blame or opinion.
- Never express an opinion, judgement or prediction. No loaded words. Educational tone only.

WRITING (slides are read on a phone, in very large type):
- Headlines: max 32 characters, plain and factual. Teasers: the 3 most important headlines, max 30 characters each.
- Each item has exactly 2 fact points (max 12 words each, include a figure, name or date where possible),
  then one "analysis" sentence (max 20 words) that explains cause and effect or significance for Pakistan or the world.
  Analysis must be neutral and educational: explain mechanisms, trade-offs and implications; never praise or blame any
  government, party, leader or institution, and never predict political outcomes.
- "paper": the CSS paper(s) it serves, e.g. "CA · Pakistan Affairs", "CA · IR", "Economics", "Gender Studies",
  "Environmental Science", "Governance & Public Policy", "Everyday Science". Max 30 characters.
- deep_dive: take the day's biggest exam-relevant item and add background, impact, challenges (both sides of any
  trade-off, neutrally) and one likely CSS-style exam question (e.g. "Critically evaluate...", "Discuss...").
- mcqs: exactly 3 MCQs testing facts from today's items; 4 short options each (max 5 words); "answer" is the
  correct option's letter (a, b, c or d). Vary the correct letter.
- Key terms: 4 or 5, each meaning max 10 words, taken from today's items.
- Short words, short sentences. Write everything in your own words. Never copy sentences. No quotes.
- "source" = the outlet name(s) only.

CAPTION: 120-180 words. Hook line first, then a one-line summary of each item, then "Comment your quiz answers below 👇",
then "Save this post for revision and share it with a fellow aspirant.", then "Follow @irizmemon for daily current affairs.",
then "For educational purposes only. Personal page; views are not official." (Quiz answers are added automatically; do not include them.)
HASHTAGS: 22-28, mixing big reach tags (#education, #currentaffairs, #pakistan, #studygram, #generalknowledge, #worldnews)
with niche exam tags (#CSS2027, #CSS, #PMS, #FPSC, #PPSC, #SPSC, #cssaspirants, #pmsaspirants, #csspreparation) and 4-6 topic tags.
{SCHEMA}"""


def _client():
    return anthropic.Anthropic(api_key=config.ANTHROPIC_API_KEY)


def _run(messages):
    client = _client()
    tools = [{"type": config.WEB_SEARCH_TOOL, "name": "web_search", "max_uses": config.MAX_SEARCHES}]
    texts = []
    for _ in range(6):  # continue if the server pauses a long search turn
        resp = client.messages.create(model=config.CLAUDE_MODEL, max_tokens=8000,
                                      system=SYSTEM, tools=tools, messages=messages)
        texts.append("".join(b.text for b in resp.content if getattr(b, "type", "") == "text"))
        messages = messages + [{"role": "assistant", "content": resp.content}]
        print(f"[brief] stop_reason={resp.stop_reason} text_chars={len(texts[-1])}", flush=True)
        if resp.stop_reason == "pause_turn":
            continue
        break
    text = "\n".join(texts)
    try:
        return _parse(text)
    except (ValueError, json.JSONDecodeError):
        pass
    # No usable JSON yet: ask once more, without tools, to write it from what was found.
    messages = messages + [{"role": "user", "content":
                            "Now write the final brief from what you found. Return ONLY the JSON object."}]
    resp = client.messages.create(model=config.CLAUDE_MODEL, max_tokens=8000,
                                  system=SYSTEM, tools=tools, tool_choice={"type": "none"},
                                  messages=messages)
    text = "".join(b.text for b in resp.content if getattr(b, "type", "") == "text")
    print(f"[brief] retry stop_reason={resp.stop_reason} text_chars={len(text)}", flush=True)
    return _parse(text)


def _parse(text):
    """Find the JSON object in the reply (tolerates code fences and extra text)."""
    dec = json.JSONDecoder()
    best = None
    i = text.find("{")
    while i != -1:
        try:
            obj, _ = dec.raw_decode(text[i:])
            if isinstance(obj, dict) and obj.get("slides"):
                best = obj
        except json.JSONDecodeError:
            pass
        i = text.find("{", i + 1)
    if best is None:
        raise ValueError("Claude did not return JSON:\n" + text[:500])
    return best


def generate_brief(recent=None):
    today = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=5))).strftime("%d %B %Y")
    msg = f"Today is {today} (Pakistan time). Prepare today's brief."
    if recent:
        msg += ("\n\nThese stories were ALREADY covered in the last few days:\n- " + "\n- ".join(recent) +
                "\n\nDo NOT repeat any of them. Readers see the page daily, so every item must be new. "
                "Use a related story only if there is a genuinely new development reported in the last 24 hours, "
                "and then make the headline and points about what is new (not the same facts again). "
                "If a topic has no new development, pick a different story.")
    return _run([{"role": "user", "content": msg}])


def revise_brief(brief, instruction):
    return _run([{"role": "user", "content":
                  "Here is today's brief:\n" + json.dumps(brief, ensure_ascii=False) +
                  f"\n\nRevise it according to this instruction from the page owner: {instruction}\n"
                  "Only search again if the instruction needs new information. Return the full revised JSON."}])


def generate_revision(topic, day, days_left):
    """A CSS 2027 countdown revision post on a fixed topic (not today's news)."""
    return _run([{"role": "user", "content":
        f"Make a REVISION post, not today's news, for the CSS 2027 exam (written papers start 27 January 2027; "
        f"{days_left} days left). Topic: {topic}. Search the web to confirm facts from 2026 and late 2025. "
        "Use the same JSON format: 4-5 slides with the key facts and events on this topic (each with 2 facts, an "
        "analysis line and the CSS paper), a deep_dive with a likely exam question, 3 MCQs and key terms. "
        f"Set \"cover_title\" to a short title for the topic (max 32 characters) and \"hook\" to "
        f"\"CSS 2027 countdown: {days_left} days left\". Keep it strictly neutral, as in your rules."}])
