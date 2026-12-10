"""Run `python test_slides.py` to preview the slide design with sample content (no APIs needed)."""
import slides

SAMPLE = {
    "date": "10 December 2026",
    "slides": [
        {"tag": "Economy", "title": "Inflation eases to a two-year low",
         "one_line": "Prices are still rising, but more slowly than last year.",
         "points": ["Inflation measures how fast prices rise over a year.",
                    "Lower inflation lets the central bank consider cutting interest rates.",
                    "Food and fuel prices drove most of the change."],
         "example": "If a naan cost Rs 20 last year and Rs 21 now, prices rose 5%. Prices still rise, just slower.",
         "stat": {"value": "4.1%", "label": "yearly inflation rate"},
         "source": "Dawn, Reuters"},
        {"tag": "Environment", "title": "Glaciers melting faster in the Himalayas",
         "one_line": "A new report finds ice loss has sped up in the last decade.",
         "points": ["Glaciers feed the Indus river system.",
                    "Faster melting raises the risk of glacial lake floods.",
                    "Countries are sharing early-warning data."],
         "example": "Think of a glacier as a water bank account: we are withdrawing faster than it refills.",
         "stat": None, "source": "BBC, The Nation"},
        {"tag": "Science & Tech", "title": "UN adopts global AI safety principles",
         "one_line": "Member states agreed on common, non-binding rules for safe AI.",
         "points": ["Principles focus on transparency and human oversight.",
                    "They are voluntary, not a binding treaty.",
                    "Developing countries asked for help to build AI skills."],
         "example": "Like traffic rules everyone agrees to follow so all drivers stay safe on the same road.",
         "stat": {"value": "193", "label": "UN member states"}, "source": "The New York Times"},
    ],
    "key_facts": ["The Indus river system is fed largely by glacier melt.",
                  "Inflation is measured by the Consumer Price Index (CPI).",
                  "The UN has 193 member states.",
                  "Non-binding resolutions are recommendations, not law."],
    "exam_question": "How can developing countries balance economic growth with climate resilience?",
}

if __name__ == "__main__":
    for p in slides.render(SAMPLE, "sample_slides"):
        print(p)
