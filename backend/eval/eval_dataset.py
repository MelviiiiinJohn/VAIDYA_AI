"""
Vaidya-AI Evaluation Dataset
─────────────────────────────
25 hardcoded Ayurvedic ground-truth queries for systematic evaluation.

Each entry contains:
  - query    : natural-language question or symptom description
  - symptoms : list of Ayurvedic/clinical symptoms (as passed to hybrid_search)
  - relevant_herbs : gold-standard herb list (order-insensitive relevance)

Coverage:
  • Vata queries     (5)
  • Pitta queries    (5)
  • Kapha queries    (5)
  • Multi-symptom    (5)
  • Factual queries  (3)
  • Explanatory      (2)
"""

from __future__ import annotations

EVAL_DATASET: list[dict] = [
    # ── Vata Queries ───────────────────────────────────────────────
    {
        "query": "What herbs help with anxiety and insomnia?",
        "symptoms": ["Anxiety", "Insomnia"],
        "relevant_herbs": ["Ashwagandha", "Brahmi", "Shatavari"],
    },
    {
        "query": "I have dry skin and joint pain. Which Ayurvedic herbs should I use?",
        "symptoms": ["Dry skin", "Joint pain"],
        "relevant_herbs": ["Ashwagandha", "Shatavari", "Guduchi"],
    },
    {
        "query": "Remedy for constipation and bloating in Vata dosha",
        "symptoms": ["Constipation", "Bloating"],
        "relevant_herbs": ["Triphala", "Haritaki", "Ashwagandha"],
    },
    {
        "query": "Which herbs calm the nervous system and relieve stress?",
        "symptoms": ["Anxiety", "Joint pain"],
        "relevant_herbs": ["Ashwagandha", "Brahmi", "Shatavari"],
    },
    {
        "query": "Ayurvedic treatment for poor memory and brain fog",
        "symptoms": ["Poor Memory", "Brain Fog"],
        "relevant_herbs": ["Brahmi", "Ashwagandha", "Guduchi"],
    },

    # ── Pitta Queries ──────────────────────────────────────────────
    {
        "query": "What herbs reduce acidity and heartburn?",
        "symptoms": ["Acidity", "Heartburn"],
        "relevant_herbs": ["Guduchi", "Brahmi", "Shatavari", "Neem"],
    },
    {
        "query": "I have skin rashes and inflammation. What Ayurvedic herbs can help?",
        "symptoms": ["Skin rashes", "Inflammation"],
        "relevant_herbs": ["Neem", "Guduchi", "Brahmi", "Tulsi"],
    },
    {
        "query": "Herbs for excessive body heat and mood swings",
        "symptoms": ["Excessive heat", "Mood Swings"],
        "relevant_herbs": ["Brahmi", "Neem", "Shatavari", "Guduchi"],
    },
    {
        "query": "Which herbs help with acne and eczema?",
        "symptoms": ["Acne", "Eczema"],
        "relevant_herbs": ["Neem", "Guduchi", "Tulsi"],
    },
    {
        "query": "Ayurvedic herbs for fever and liver detox",
        "symptoms": ["Fever", "Inflammation"],
        "relevant_herbs": ["Guduchi", "Neem", "Tulsi"],
    },

    # ── Kapha Queries ──────────────────────────────────────────────
    {
        "query": "What helps with lethargy, weight gain, and poor appetite?",
        "symptoms": ["Lethargy", "Weight gain", "Poor Appetite"],
        "relevant_herbs": ["Triphala", "Tulsi", "Guduchi", "Punarnava"],
    },
    {
        "query": "Herbs for congestion and excessive mucus",
        "symptoms": ["Congestion", "Excessive mucus"],
        "relevant_herbs": ["Tulsi", "Guduchi", "Triphala"],
    },
    {
        "query": "How to treat sluggish digestion in Kapha dosha?",
        "symptoms": ["Sluggish digestion", "Weight Gain"],
        "relevant_herbs": ["Triphala", "Haritaki", "Tulsi", "Gokshura"],
    },
    {
        "query": "Ayurvedic remedy for depression and fatigue",
        "symptoms": ["Depression", "Fatigue"],
        "relevant_herbs": ["Ashwagandha", "Brahmi", "Guduchi", "Shatavari"],
    },
    {
        "query": "Which herbs improve metabolism and reduce water retention?",
        "symptoms": ["Weight Gain", "Lethargy"],
        "relevant_herbs": ["Punarnava", "Gokshura", "Triphala", "Guduchi"],
    },

    # ── Multi-symptom Queries ──────────────────────────────────────
    {
        "query": "I have anxiety, acidity, and chronic fatigue. What herbs should I take?",
        "symptoms": ["Anxiety", "Acidity", "Fatigue"],
        "relevant_herbs": ["Ashwagandha", "Guduchi", "Brahmi", "Shatavari"],
    },
    {
        "query": "Herbs for joint pain, constipation, and hair loss",
        "symptoms": ["Joint pain", "Constipation", "Hair Loss"],
        "relevant_herbs": ["Ashwagandha", "Triphala", "Neem", "Shatavari"],
    },
    {
        "query": "What herbs treat insomnia, skin rashes, and bloating together?",
        "symptoms": ["Insomnia", "Skin rashes", "Bloating"],
        "relevant_herbs": ["Ashwagandha", "Neem", "Triphala", "Brahmi"],
    },
    {
        "query": "Ayurvedic treatment for kidney stones and urinary pain",
        "symptoms": ["Kidney Stones", "Urinary Pain"],
        "relevant_herbs": ["Gokshura", "Punarnava", "Guduchi"],
    },
    {
        "query": "Herbs for weight gain, depression, and brain fog",
        "symptoms": ["Weight Gain", "Depression", "Brain Fog"],
        "relevant_herbs": ["Brahmi", "Ashwagandha", "Triphala", "Guduchi"],
    },

    # ── Factual Queries ───────────────────────────────────────────
    {
        "query": "What herb is recommended for Vata dosha?",
        "symptoms": ["Anxiety", "Insomnia"],
        "relevant_herbs": ["Ashwagandha", "Shatavari", "Guduchi"],
    },
    {
        "query": "Which Ayurvedic herb is used for kidney health and diuresis?",
        "symptoms": ["Urinary Issues", "Kidney Stones"],
        "relevant_herbs": ["Gokshura", "Punarnava"],
    },
    {
        "query": "What is Triphala used for in Ayurveda?",
        "symptoms": ["Constipation", "Sluggish digestion"],
        "relevant_herbs": ["Triphala", "Haritaki"],
    },

    # ── Explanatory Queries ───────────────────────────────────────
    {
        "query": "Explain how Ashwagandha works as an adaptogen and why it helps stress",
        "symptoms": ["Anxiety", "Fatigue"],
        "relevant_herbs": ["Ashwagandha", "Brahmi", "Shatavari"],
    },
    {
        "query": "Describe the role of Brahmi in cognitive function and memory formation",
        "symptoms": ["Poor Memory", "Brain Fog"],
        "relevant_herbs": ["Brahmi", "Ashwagandha", "Shatavari"],
    },
]


def get_eval_dataset() -> list[dict]:
    """Return the full 25-query ground-truth evaluation dataset."""
    return EVAL_DATASET


if __name__ == "__main__":
    print(f"Evaluation dataset loaded: {len(EVAL_DATASET)} queries")
    for i, entry in enumerate(EVAL_DATASET, 1):
        print(f"  [{i:02d}] {entry['query'][:60]}...")
