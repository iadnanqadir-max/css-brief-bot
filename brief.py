"""Uses Claude + web search to read today's papers and write the brief as JSON."""
import datetime
import json
import anthropic
import config

SCHEMA = """Return ONLY a JSON object, no other text, in this exact shape:
{
  "date": "9 December 2026",
  "slides": [
    {"tag": "Pakistan Affairs", "title": "Short headline (max 8 words)",
     "points": ["point 1 (max 22 words)", "point 2", "point 3"],
     "source": "Dawn editorial"}
  ],
  "key_facts": ["fact with a number or name (max 18 words)", "..."],
  "exam_question": "One likely CSS/PMS question based on today's news",
  "caption": "Instagram caption, 80-150 words, ends with a call to follow and save",
  "hashtags": ["#CSS2027", "#PMS", "..."],
  "sources": [{"title": "...", "url": "https://..."}]
}"""

SYSTEM = f"""You prepare a daily current-affairs brief for CSS and PMS aspirants in Pakistan.
Read today's editorials, key op-eds and major national/international stories from: {config.PAPERS}.
Rules:
- Use web search to find TODAY's pieces (check the dates). If a paper's editorial for today can't be found, say so in that slide's source rather than using an old one.
- 4 to 6 slides. Tag each with a CSS syllabus area: Current Affairs, Pakistan Affairs, International Relations, Economy, Governance, Environment, Gender Studies, Security, Science & Tech.
- Write everything in your own words. Never copy sentences from articles. No quotes longer than 10 words.
- Neutral, exam-oriented tone: argument, why it matters, a counter-view where relevant.
- 4-6 key facts that are useful for MCQs/essays, each must come from today's reading.
- 12-18 hashtags.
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
                                  system=SYSTEM, messages=messages)
    text = "".join(b.text for b in resp.content if getattr(b, "type", "") == "text")
    print(f"[brief] retry stop_reason={resp.stop_reason} text_chars={len(text)}", flush=True)
    return _parse(text)


def _parse(text):
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end == -1:
        raise ValueError("Claude did not return JSON:\n" + text[:500])
    return json.loads(text[start:end + 1])


def generate_brief():
    today = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=5))).strftime("%d %B %Y")
    return _run([{"role": "user", "content": f"Today is {today} (Pakistan time). Prepare today's brief."}])


def revise_brief(brief, instruction):
    return _run([{"role": "user", "content":
                  "Here is today's brief:\n" + json.dumps(brief, ensure_ascii=False) +
                  f"\n\nRevise it according to this instruction from the page owner: {instruction}\n"
                  "Only search again if the instruction needs new information. Return the full revised JSON."}])
