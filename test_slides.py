"""Run `python test_slides.py` to preview the slide design with sample content (no APIs needed)."""
import slides

SAMPLE = {
    "date": "9 December 2026",
    "slides": [
        {"tag": "Economy", "title": "Tax base must widen, not deepen",
         "points": ["Editorial argues the burden keeps falling on salaried and formal-sector taxpayers.",
                    "Retail, agriculture and real estate remain largely outside the net.",
                    "Why it matters: IMF targets and fiscal space for development spending.",
                    "Counter-view: rapid enforcement could push more activity into the informal economy."],
         "source": "Dawn editorial"},
        {"tag": "International Relations", "title": "Regional diplomacy after the summit",
         "points": ["The Nation calls for a trade-first approach with neighbours.",
                    "Connectivity projects are framed as tools of stability.",
                    "Exam angle: geo-economics vs geo-strategy in Pakistan's foreign policy."],
         "source": "The Nation editorial"},
    ],
    "key_facts": ["Sample fact one with a figure, e.g. a percentage or a report name.",
                  "Sample fact two naming an institution or an index.",
                  "Sample fact three with a date or a treaty."],
    "exam_question": "Critically evaluate the shift from geo-strategy to geo-economics in Pakistan's foreign policy.",
}

if __name__ == "__main__":
    for p in slides.render(SAMPLE, "sample_slides"):
        print(p)
