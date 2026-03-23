"""
Ayurvedic Intelligence System — Prakriti Assessment Engine
───────────────────────────────────────────────────────────
Rule-based dosha constitution (Prakriti) assessment.

This module exposes a small questionnaire with dosha-weighted
options and a scoring engine that aggregates answers into a
Prakriti profile (single, dual, or tri-doshic).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Tuple

from models import PrakritiAnswer


@dataclass(frozen=True)
class OptionDef:
    option_id: str
    text: str
    dosha_weight: Dict[str, float]


@dataclass(frozen=True)
class QuestionDef:
    question_id: str
    question_text: str
    category: str
    options: List[OptionDef]


class PrakritiEngine:
    """
    Rule-based scoring engine for Prakriti (constitutional type).
    """

    def __init__(self) -> None:
        self._questions: Dict[str, QuestionDef] = {
            q.question_id: q for q in self._build_questions()
        }

    # ── Question catalogue ────────────────────────────────────────

    @staticmethod
    def _build_questions() -> List[QuestionDef]:
        q: List[QuestionDef] = []

        def opt(option_id: str, text: str, v: float, p: float, k: float) -> OptionDef:
            return OptionDef(
                option_id=option_id,
                text=text,
                dosha_weight={"vata": v, "pitta": p, "kapha": k},
            )

        # Digestion patterns (3)
        q.append(
            QuestionDef(
                question_id="q1",
                question_text="How is your usual digestion and bowel movement?",
                category="digestion",
                options=[
                    opt("a", "Irregular, sometimes constipated, gas and bloating", 1.0, 0.0, 0.0),
                    opt("b", "Sharp hunger, loose stools, tendency to acidity", 0.0, 1.0, 0.0),
                    opt("c", "Slow but steady, heavy feeling after meals", 0.0, 0.0, 1.0),
                ],
            )
        )
        q.append(
            QuestionDef(
                question_id="q2",
                question_text="How would you describe your appetite?",
                category="digestion",
                options=[
                    opt("a", "Variable; forget to eat then suddenly very hungry", 0.9, 0.1, 0.0),
                    opt("b", "Strong and regular; cannot skip meals", 0.1, 0.9, 0.0),
                    opt("c", "Mild; can skip meals without much discomfort", 0.1, 0.1, 0.8),
                ],
            )
        )
        q.append(
            QuestionDef(
                question_id="q3",
                question_text="How do you feel after eating a heavy meal?",
                category="digestion",
                options=[
                    opt("a", "Overstimulated, restless, or unable to focus", 0.7, 0.3, 0.0),
                    opt("b", "Heated, irritable, or acid reflux", 0.1, 0.9, 0.0),
                    opt("c", "Very sleepy, sluggish, desire to lie down", 0.0, 0.2, 0.8),
                ],
            )
        )

        # Sleep quality (2)
        q.append(
            QuestionDef(
                question_id="q4",
                question_text="How would you describe your sleep?",
                category="sleep",
                options=[
                    opt("a", "Light, easily disturbed, difficulty falling asleep", 1.0, 0.0, 0.0),
                    opt("b", "Moderate, may wake from heat or vivid dreams", 0.2, 0.8, 0.0),
                    opt("c", "Deep and long, hard to wake up", 0.0, 0.1, 0.9),
                ],
            )
        )
        q.append(
            QuestionDef(
                question_id="q5",
                question_text="How do you feel on waking in the morning?",
                category="sleep",
                options=[
                    opt("a", "Alert but sometimes anxious or wired", 0.9, 0.1, 0.0),
                    opt("b", "Ready to act, mind already planning the day", 0.2, 0.8, 0.0),
                    opt("c", "Heavy, slow, prefer to stay in bed", 0.0, 0.1, 0.9),
                ],
            )
        )

        # Skin type (2)
        q.append(
            QuestionDef(
                question_id="q6",
                question_text="How would you describe your skin?",
                category="skin",
                options=[
                    opt("a", "Dry, rough, cool, prone to cracking", 1.0, 0.0, 0.0),
                    opt("b", "Warm, reddish, prone to rashes or pimples", 0.0, 1.0, 0.0),
                    opt("c", "Smooth, moist, pale, prone to oiliness", 0.0, 0.0, 1.0),
                ],
            )
        )
        q.append(
            QuestionDef(
                question_id="q7",
                question_text="How does your skin react to weather changes?",
                category="skin",
                options=[
                    opt("a", "Dries and cracks quickly in cold or wind", 1.0, 0.0, 0.0),
                    opt("b", "Flares with redness or heat in sun", 0.0, 1.0, 0.0),
                    opt("c", "Becomes clammy or swollen in damp weather", 0.0, 0.1, 0.9),
                ],
            )
        )

        # Stress response (2)
        q.append(
            QuestionDef(
                question_id="q8",
                question_text="Under stress, what is your most typical response?",
                category="stress",
                options=[
                    opt("a", "Anxious, worried, overthinking, difficulty deciding", 1.0, 0.0, 0.0),
                    opt("b", "Irritable, angry, impatient with others", 0.0, 1.0, 0.0),
                    opt("c", "Withdrawn, lethargic, may comfort-eat or sleep", 0.0, 0.0, 1.0),
                ],
            )
        )
        q.append(
            QuestionDef(
                question_id="q9",
                question_text="How does your body feel under prolonged stress?",
                category="stress",
                options=[
                    opt("a", "Trembly, dry, losing weight or strength", 0.9, 0.1, 0.0),
                    opt("b", "Burning, hot, tension in head/neck, acidity", 0.1, 0.9, 0.0),
                    opt("c", "Heavy, swollen, tendency to weight gain", 0.0, 0.1, 0.9),
                ],
            )
        )

        # Appetite patterns (2)
        q.append(
            QuestionDef(
                question_id="q10",
                question_text="How are your eating patterns through the day?",
                category="appetite",
                options=[
                    opt("a", "Snacky, irregular meals, forgetfulness around food", 0.9, 0.1, 0.0),
                    opt("b", "Strong hunger at fixed times, cannot delay meals", 0.1, 0.9, 0.0),
                    opt("c", "Prefer fewer but heavier meals, snacking less", 0.0, 0.2, 0.8),
                ],
            )
        )
        q.append(
            QuestionDef(
                question_id="q11",
                question_text="How do you react to spicy or fried foods?",
                category="appetite",
                options=[
                    opt("a", "May cause gas or discomfort but not burning", 0.7, 0.3, 0.0),
                    opt("b", "Quickly leads to burning, loose stools, or anger", 0.1, 0.9, 0.0),
                    opt("c", "Tolerate well but may feel heavy or sleepy", 0.0, 0.2, 0.8),
                ],
            )
        )

        # Physical build (2)
        q.append(
            QuestionDef(
                question_id="q12",
                question_text="How would you describe your body frame and weight?",
                category="build",
                options=[
                    opt("a", "Slender, finds it hard to gain weight", 1.0, 0.0, 0.0),
                    opt("b", "Medium build, gains/loses weight easily", 0.0, 1.0, 0.0),
                    opt("c", "Broad, sturdy, gains weight easily, hard to lose", 0.0, 0.0, 1.0),
                ],
            )
        )
        q.append(
            QuestionDef(
                question_id="q13",
                question_text="How are your joints and muscles?",
                category="build",
                options=[
                    opt("a", "Prominent joints, cracking sounds, less muscle bulk", 1.0, 0.0, 0.0),
                    opt("b", "Moderate muscles, warm body, good definition", 0.1, 0.9, 0.0),
                    opt("c", "Well-padded joints, strong but stocky muscles", 0.0, 0.1, 0.9),
                ],
            )
        )

        # Energy levels (2)
        q.append(
            QuestionDef(
                question_id="q14",
                question_text="How would you describe your typical energy pattern?",
                category="energy",
                options=[
                    opt("a", "Variable; bursts of energy followed by crashes", 1.0, 0.0, 0.0),
                    opt("b", "Intense, focused energy, may push beyond limits", 0.0, 1.0, 0.0),
                    opt("c", "Steady and slow, good endurance when motivated", 0.0, 0.1, 0.9),
                ],
            )
        )
        q.append(
            QuestionDef(
                question_id="q15",
                question_text="How quickly do you recover from exertion or illness?",
                category="energy",
                options=[
                    opt("a", "Slow recovery, easily depleted", 0.9, 0.1, 0.0),
                    opt("b", "Moderate; pushes through but may burn out", 0.1, 0.9, 0.0),
                    opt("c", "Gradual but strong recovery, good stamina", 0.0, 0.2, 0.8),
                ],
            )
        )

        return q

    def get_questions(self) -> List[QuestionDef]:
        """Return all Prakriti questions in display order."""
        return list(self._questions.values())

    # ── Scoring ───────────────────────────────────────────────────

    def _aggregate_scores(
        self, answers: List[PrakritiAnswer]
    ) -> Tuple[Dict[str, float], int]:
        v = p = k = 0.0
        count = 0
        for ans in answers:
            q = self._questions.get(ans.question_id)
            if not q:
                continue
            opt = next(
                (o for o in q.options if o.option_id == ans.selected_option),
                None,
            )
            if not opt:
                continue
            w = opt.dosha_weight
            v += w.get("vata", 0.0)
            p += w.get("pitta", 0.0)
            k += w.get("kapha", 0.0)
            count += 1

        total = v + p + k or 1.0
        v_pct = round((v / total) * 100)
        p_pct = round((p / total) * 100)
        k_pct = round((k / total) * 100)

        return {"vata": v_pct, "pitta": p_pct, "kapha": k_pct}, count

    @staticmethod
    def _determine_prakriti_type(
        scores: Dict[str, int]
    ) -> Tuple[str, str, str | None]:
        # Determine primary, secondary, and constitution label
        ordered = sorted(scores.items(), key=lambda x: x[1], reverse=True)
        primary_dosha, primary_score = ordered[0]
        second_dosha, second_score = ordered[1]
        third_dosha, third_score = ordered[2]

        max_score = primary_score
        min_score = ordered[-1][1]

        # Tri-doshic: all within 10%
        if max_score - min_score <= 10:
            return "Tridosha", "tridosha", None

        secondary: str | None = None
        if primary_score - second_score <= 15:
            secondary = second_dosha

        def cap(name: str) -> str:
            return name.capitalize()

        if secondary is None:
            prakriti_type = cap(primary_dosha)
        else:
            prakriti_type = f"{cap(primary_dosha)}-{cap(secondary)}"

        return prakriti_type, primary_dosha, secondary

    @staticmethod
    def _descriptive_profile(prakriti_type: str) -> dict:
        """Return a human-readable profile for a given prakriti type."""
        base: Dict[str, dict] = {
            "Vata": {
                "description": (
                    "Vata-dominant constitution — creative, quick, light and mobile, "
                    "with sensitivity to cold, dryness, and irregular routines."
                ),
                "key_characteristics": [
                    "Quick-thinking, imaginative, and talkative",
                    "Slender frame, variable appetite and digestion",
                    "Tendency to dry skin, cold hands and feet",
                    "Light, easily disturbed sleep",
                    "Prone to anxiety, worry, and overload from change",
                ],
                "dietary_tendencies": [
                    "Benefits from warm, moist, oily foods",
                    "Does poorly with cold drinks, salads, and fasting",
                    "Feels better with regular mealtimes and grounding spices",
                ],
                "health_tendencies": [
                    "Prone to constipation, gas, and bloating",
                    "Can experience insomnia and nervous exhaustion",
                    "Stress may trigger weight loss and dryness",
                ],
            },
            "Pitta": {
                "description": (
                    "Pitta-dominant constitution — focused, driven, warm and sharp, "
                    "with sensitivity to heat, intensity, and competitiveness."
                ),
                "key_characteristics": [
                    "Strong intellect, leadership, and ambition",
                    "Medium build with good muscle tone",
                    "Warm body temperature and strong appetite",
                    "Tendency to irritability and impatience when stressed",
                    "Prone to redness, rashes, and inflammatory issues",
                ],
                "dietary_tendencies": [
                    "Benefits from cooling, mildly sweet and bitter foods",
                    "Aggravated by very spicy, oily, fried, and sour foods",
                    "Feels better avoiding overeating and caffeine excess",
                ],
                "health_tendencies": [
                    "Prone to acidity, heartburn, and loose stools",
                    "May develop inflammatory skin or joint conditions",
                    "Stress may trigger anger, perfectionism, and burnout",
                ],
            },
            "Kapha": {
                "description": (
                    "Kapha-dominant constitution — calm, steady, nurturing and strong, "
                    "with sensitivity to heaviness, dampness, and stagnation."
                ),
                "key_characteristics": [
                    "Stable, patient, and emotionally grounded",
                    "Broad frame with natural strength and endurance",
                    "Smooth, cool, often oily skin",
                    "Deep, heavy sleep and love of rest",
                    "Tendency to attachment, lethargy, and resistance to change",
                ],
                "dietary_tendencies": [
                    "Benefits from light, warm, and stimulating foods",
                    "Aggravated by heavy, oily, sweet, and cold foods",
                    "Feels better limiting dairy, refined carbs, and snacking",
                ],
                "health_tendencies": [
                    "Prone to weight gain and water retention",
                    "May develop congestion, allergies, or excess mucus",
                    "Low motivation can lead to sedentary habits",
                ],
            },
            "Tridosha": {
                "description": (
                    "Tridoshic constitution — relatively balanced expression of Vata, "
                    "Pitta, and Kapha with adaptability but also sensitivity to "
                    "strong imbalances in any direction."
                ),
                "key_characteristics": [
                    "Can display traits of all three doshas depending on lifestyle",
                    "Generally robust when routines are balanced",
                    "Flexible digestion but sensitive to extremes",
                    "Adaptable mind with both creativity and focus",
                    "Needs consistency to avoid swinging into imbalance",
                ],
                "dietary_tendencies": [
                    "Benefits from varied but moderate diet",
                    "Should avoid extremes of fasting, overeating, or junk foods",
                    "Regular meals with seasonal adjustments work best",
                ],
                "health_tendencies": [
                    "Imbalances can show up in multiple systems at once",
                    "Stress may shift expression toward one dosha temporarily",
                    "Sensitive to chronic overwork or irregular lifestyle",
                ],
            },
        }

        # Dual types inherit and blend from primaries.
        if prakriti_type in base:
            return base[prakriti_type]

        if "-" in prakriti_type:
            first, second = prakriti_type.split("-", 1)
            p1 = base.get(first, {})
            p2 = base.get(second, {})

            def blend_list(key: str, n: int) -> List[str]:
                items = (p1.get(key, []) + p2.get(key, []))[:n]
                return items

            return {
                "description": (
                    f"{prakriti_type} constitution — combined qualities of {first} and "
                    f"{second}, with both doshas influencing body and mind."
                ),
                "key_characteristics": blend_list("key_characteristics", 5),
                "dietary_tendencies": blend_list("dietary_tendencies", 3),
                "health_tendencies": blend_list("health_tendencies", 3),
            }

        # Fallback
        return base["Tridosha"]

    # ── Public API ────────────────────────────────────────────────

    def calculate_prakriti(self, answers: List[PrakritiAnswer]) -> dict:
        """
        Aggregate dosha weights and return a PrakritiResult-compatible dict.
        """
        scores, answered_count = self._aggregate_scores(answers)

        prakriti_type, primary_dosha, secondary_dosha = self._determine_prakriti_type(
            scores
        )

        profile = self._descriptive_profile(prakriti_type)

        result: dict = {
            "prakriti_type": prakriti_type,
            "dosha_scores": scores,
            "primary_dosha": primary_dosha,
            "secondary_dosha": secondary_dosha,
            "constitution_description": profile["description"],
            "key_characteristics": profile["key_characteristics"],
            "dietary_tendencies": profile["dietary_tendencies"],
            "health_tendencies": profile["health_tendencies"],
            "questions_answered": answered_count,
        }
        return result

    def get_prakriti_recommendations(self, prakriti_type: str) -> dict:
        """
        Return lifestyle recommendations for a given prakriti type.
        """
        prakriti_type = prakriti_type.strip().title()
        prakriti_type = prakriti_type.replace("pitta", "Pitta").replace(
            "vata", "Vata"
        ).replace("kapha", "Kapha")

        # Normalise common inputs
        if prakriti_type.lower() in {"vata", "vata-dominant"}:
            key = "Vata"
        elif prakriti_type.lower() in {"pitta", "pitta-dominant"}:
            key = "Pitta"
        elif prakriti_type.lower() in {"kapha", "kapha-dominant"}:
            key = "Kapha"
        elif "-" in prakriti_type:
            key = "-".join(part.capitalize() for part in prakriti_type.split("-", 1))
        else:
            key = "Tridosha"

        prof = self._descriptive_profile(key)

        # High-level lifestyle advice
        if key.startswith("Vata"):
            foods_favor = [
                "Warm, cooked grains like rice, oats, and quinoa with ghee",
                "Soups, stews, and root vegetables with mild spices",
                "Healthy oils (sesame, ghee) and grounding sweet tastes",
            ]
            foods_avoid = [
                "Cold salads, raw foods, and iced drinks",
                "Dry snacks, crackers, and frequent fasting",
                "Excess caffeine and stimulants late in the day",
            ]
            exercise = [
                "Gentle yoga, tai chi, and walking",
                "Short, regular practices rather than intense sessions",
                "Avoid exercising in cold, windy conditions without warmth",
            ]
            sleep = [
                "Consistent sleep and wake time each day",
                "Warm oil foot massage or light abhyanga before bed",
                "Avoid screens and stimulating content late evening",
            ]
            seasonal = [
                "During cold, dry, and windy seasons, prioritise warmth and oiliness",
                "Travel and irregular routines quickly disturb Vata — schedule grounding time",
                "Favour moist, nourishing foods in autumn and early winter",
            ]
        elif key.startswith("Pitta"):
            foods_favor = [
                "Cooling foods like cucumbers, coriander, and leafy greens",
                "Sweet, bitter, and astringent tastes in moderation",
                "Room-temperature water and herbal teas (fennel, mint)",
            ]
            foods_avoid = [
                "Very spicy, sour, fried, and oily foods",
                "Excess salt, fermented foods, and alcohol",
                "Skipping meals when hungry, which aggravates heat",
            ]
            exercise = [
                "Moderate-intensity exercise in the cooler times of day",
                "Swimming, walking in nature, non-competitive sports",
                "Avoid overtraining and intense midday workouts",
            ]
            sleep = [
                "Wind down with cooling, calming evening routines",
                "Avoid working on screens late into the night",
                "Keep bedroom cool and slightly dark to reduce heat",
            ]
            seasonal = [
                "In hot seasons, avoid direct midday sun and overheating",
                "Prioritise hydration and cooling herbs/foods",
                "Allow time for relaxation to reduce perfectionist drive",
            ]
        elif key.startswith("Kapha"):
            foods_favor = [
                "Light, warm, and spiced foods (ginger, black pepper, mustard seed)",
                "More bitter and astringent vegetables, less heavy grains",
                "Limited but regular meals, lighter dinners",
            ]
            foods_avoid = [
                "Heavy, oily, sweet, and dairy-rich foods",
                "Cold drinks, ice cream, and overeating",
                "Snacking late at night or frequent emotional eating",
            ]
            exercise = [
                "Daily brisk walking, jogging, or invigorating yoga",
                "Exercise until there is a mild sweat most days",
                "Avoid excessive daytime napping, move after meals",
            ]
            sleep = [
                "Wake early before sunrise to reduce heaviness",
                "Avoid sleeping during the day unless recovering from illness",
                "Keep bedroom light and airy rather than overly dark",
            ]
            seasonal = [
                "In damp or cold seasons, favour drying, warming spices",
                "Clear mucus-promoting foods when congestion appears",
                "Use saunas or steam cautiously to mobilise stagnation",
            ]
        else:  # Tridosha or dual types
            foods_favor = [
                "Balanced meals with all six tastes, emphasising seasonal produce",
                "Fresh, minimally processed foods with moderate spices",
                "Adjust towards warming or cooling depending on climate and symptoms",
            ]
            foods_avoid = [
                "Highly processed, packaged, and reheated foods",
                "Extreme diets that overemphasise one dosha's needs",
                "Irregular eating, very late dinners, or constant snacking",
            ]
            exercise = [
                "Regular moderate exercise most days of the week",
                "Blend of strength, flexibility, and endurance practices",
                "Adjust intensity with age, season, and stress levels",
            ]
            sleep = [
                "Aim for 7–8 hours of consistent sleep nightly",
                "Develop a calming pre-sleep routine (no screens, dim lights)",
                "Avoid heavy meals or intense work close to bedtime",
            ]
            seasonal = [
                "Observe which dosha flares in each season and adjust accordingly",
                "In summer, favour Pitta-pacifying; in winter, Vata-pacifying; in damp spring, Kapha-pacifying routines",
                "Maintain regular self-care practices across the year",
            ]

        return {
            "prakriti_type": key,
            "constitution_description": prof["description"],
            "foods_to_favor": foods_favor,
            "foods_to_avoid": foods_avoid,
            "exercise_recommendations": exercise,
            "sleep_recommendations": sleep,
            "seasonal_precautions": seasonal,
        }


_engine: PrakritiEngine | None = None


def get_engine() -> PrakritiEngine:
    """Return a module-level singleton PrakritiEngine."""
    global _engine
    if _engine is None:
        _engine = PrakritiEngine()
    return _engine

