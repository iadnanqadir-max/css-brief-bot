"""Uses Claude + web search to read today's papers and write the brief as JSON."""
import datetime
import json
import anthropic
import config

SCHEMA = """Return ONLY a JSON object, no other text, in this exact shape:
{
  "date": "9 December 2026",
  "slides": [
    {"tag": "Economy",
     "title": "Short headline, max 7 words",
     "one_line": "What happened, in one simple sentence (max 18 words)",
     "points": ["key point, max 12 words", "key point, max 12 words", "key point, max 12 words"],
     "example": "An easy everyday example or analogy that explains the idea (max 25 words)",
     "stat": {"value": "3.2%", "label": "what the number means, max 6 words"},
     "source": "Dawn"}
  ],
  "key_facts": ["short fact with a number or name, max 14 words", "..."],
  "exam_question": "One likely CSS/PMS question based on today's topics",
  "caption": "Instagram caption (see rules)",
  "hashtags": ["#CSS2027", "..."],
  "sources": [{"title": "...", "url": "https://..."}]
}
"stat" is optional: use null if there is no clear, reliable number."""

SYSTEM = f"""You prepare a daily, purely educational current-affairs brief for CSS and PMS aspirants in Pakistan.
It is posted on the personal Instagram page of a serving civil servant, so it must be strictly neutral.

SOURCES: Use web search to find the last 24-48 hours of news and analysis from reputable outlets such as {config.PAPERS},
and other renowned newspapers, periodicals and official sites (UN, World Bank, IMF, WHO). Check the dates; never use old stories as today's.
Confirm facts across more than one source where possible, and keep only facts, not any outlet's opinion or slant.

TOPIC CHOICE (very important):
- Pick 4 to 5 topics that are exam-relevant AND non-controversial: economy and trade, climate and environment, science and technology,
  health, education, international organisations and summits, treaties and agreements, global development, energy, water, food security,
  regional cooperation, major reports and indices.
- AVOID: party politics, elections, criticism or praise of any government, leader, party, the armed forces, judiciary or institutions;
  religious, sectarian or ethnic issues; protests; terrorism details; court cases against individuals; any war framed as taking sides.
  If an international conflict is essential, state only neutral, verified facts (e.g. a UN resolution passed) with no blame or opinion.
- Never express an opinion, judgement or prediction. No loaded words. Educational tone only.

WRITING:
- Very brief and concise. Simple English a first-time reader understands. Short words, short sentences.
- Exactly 3 points per slide. Every slide needs an easy, everyday example or analogy (e.g. compare inflation to prices at the local market).
- Tag each slide with a CSS syllabus area: Current Affairs, International Relations, Economy, Environment, Science & Tech, Governance,
  Health, Education, Energy, World Affairs.
- Write everything in your own words. Never copy sentences. No quotes.
- "source" = the outlet name(s) only, e.g. "Dawn, Reuters".
- 4-6 key facts useful for MCQs.

CAPTION: 120-180 words. Hook line first, then a one-line summary of each topic, then "Save this post for revision and share it with a fellow aspirant.",
then "Follow @irizmemon for daily current affairs.", then "For educational purposes only. Personal page; views are not official."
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


def generate_brief():
    today = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=5))).strftime("%d %B %Y")
    return _run([{"role": "user", "content": f"Today is {today} (Pakistan time). Prepare today's brief."}])


def revise_brief(brief, instruction):
    return _run([{"role": "user", "content":
                  "Here is today's brief:\n" + json.dumps(brief, ensure_ascii=False) +
                  f"\n\nRevise it according to this instruction from the page owner: {instruction}\n"
                  "Only search again if the instruction needs new information. Return the full revised JSON."}])
