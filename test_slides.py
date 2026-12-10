"""Run `python test_slides.py` to preview the slide design with sample content (no APIs needed)."""
import slides

SAMPLE = {
    "date": "11 December 2026",
    "hook": "Two minutes. Four stories. Everything you need for today's prep.",
    "slides": [
        {"tag": "ECONOMY", "title": "Inflation falls to a two-year low",
         "points": ["Yearly inflation eased to 4.1% in November.",
                    "Food and fuel prices drove most of the decline.",
                    "Why it matters for CSS: links to monetary policy questions."],
         "source": "Dawn"},
        {"tag": "FOREIGN POLICY", "title": "Pakistan, Uzbekistan sign rail MoU",
         "points": ["Agreement covers a trans-Afghan railway feasibility study.",
                    "Aims to cut freight time to Central Asia.",
                    "Why it matters for CSS: regional connectivity and trade."],
         "source": "The Nation"},
        {"tag": "GOVERNANCE", "title": "New e-filing rules for tax returns",
         "points": ["Salaried filers get a simplified one-page form.",
                    "Deadline is set for 30 September each year.",
                    "Why it matters for CSS: tax reform and digital governance."],
         "source": "Dawn"},
        {"tag": "INTERNATIONAL", "title": "WHO: malaria progress has slowed",
         "points": ["An estimated 287 million cases occurred in 2025.",
                    "Only 25 of 93 countries met incidence goals.",
                    "Why it matters for CSS: SDG 3 and global health."],
         "source": "WHO"},
    ],
    "key_terms": [{"term": "Inflation", "meaning": "General rise in prices over time."},
                  {"term": "MoU", "meaning": "Non-binding agreement stating shared intentions."},
                  {"term": "SDG 3", "meaning": "UN goal for good health and well-being."}],
}

if __name__ == "__main__":
    for p in slides.render(SAMPLE, "sample_slides"):
        print(p)
