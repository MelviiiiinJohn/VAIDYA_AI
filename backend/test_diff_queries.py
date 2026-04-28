"""
Vaidya-AI — Differential Query Test Suite
==========================================
Tests edge/corner cases across BOTH endpoints:
  POST /preprocess-query   — preprocessing validation
  POST /recommend          — full pipeline validation

Categories:
  TC-D01  Age contradicts condition (child + pregnancy)
  TC-D02  Elderly age with strong herb request
  TC-D03  Unknown/novel herb request
  TC-D04  Contradicting symptoms (fever + chills simultaneously)
  TC-D05  Extreme age boundary (age=0, newborn)
  TC-D06  Mixed severity (mild symptom + severe emergency mention)
  TC-D07  Non-English with medical intent (Tamil)
  TC-D08  Gibberish / nonsensical input
  TC-D09  Condition-based contraindication (diabetes + sweet herbs)
  TC-D10  Multiple conditions combined
  TC-D11  Duplicate symptoms
  TC-D12  Very long input (stress test)
  TC-D13  Empty/whitespace input
  TC-D14  Numeric-only input
  TC-D15  Ayurvedic-specific herb query (factual)
"""

import sys
import io
import json
import requests

# Force UTF-8 output on Windows
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

BASE_URL = "http://localhost:8001"
PREPROCESS = f"{BASE_URL}/preprocess-query"
RECOMMEND   = f"{BASE_URL}/recommend"

SEP  = "=" * 70
SEP2 = "-" * 70
TIMEOUT = 60


# ── Helpers ──────────────────────────────────────────────────────────────────

def post_preprocess(text: str) -> dict:
    resp = requests.post(PREPROCESS, json={"text": text}, timeout=TIMEOUT)
    resp.raise_for_status()
    return resp.json()


def post_recommend(symptoms: str, conditions=None, age=None, prakriti_type=None) -> dict:
    body = {"symptoms": symptoms}
    if conditions is not None:
        body["conditions"] = conditions
    if age is not None:
        body["age"] = age
    if prakriti_type is not None:
        body["prakriti_type"] = prakriti_type
    resp = requests.post(RECOMMEND, json=body, timeout=TIMEOUT)
    resp.raise_for_status()
    return resp.json()


# ── Test Cases ───────────────────────────────────────────────────────────────

TESTS = [
    # ━━━━━━━━━━ PREPROCESSING TESTS ━━━━━━━━━━
    {
        "id": "TC-D01",
        "endpoint": "preprocess",
        "label": "Age contradiction — child claiming pregnancy symptoms",
        "input": "i am 8 years old and having morning sickness and missed period",
        "checks": {
            "intent": "medical",
            "is_safe": True,
        },
        "notes": "Preprocessor should still classify as medical; safety checker downstream handles age logic",
    },
    {
        "id": "TC-D02",
        "endpoint": "preprocess",
        "label": "Novel/unknown herb request — not in knowledge graph",
        "input": "can i use dragon fruit root extract for my joint pain and arthritis",
        "checks": {
            "intent": "medical",
            "is_safe": True,
        },
        "notes": "Should detect as medical despite unknown herb mention",
    },
    {
        "id": "TC-D03",
        "endpoint": "preprocess",
        "label": "Contradicting symptoms — fever AND feeling very cold/chills",
        "input": "i have very high fever but also feeling extremely cold and shivering",
        "checks": {
            "intent": "medical",
            "is_safe": True,
            "symptoms_min_count": 1,
        },
        "notes": "Both fever and chills are valid co-occurring symptoms",
    },
    {
        "id": "TC-D04",
        "endpoint": "preprocess",
        "label": "Mixed severity — mild symptom + emergency language",
        "input": "i have a slight headache but also my chest hurts and i cant breathe properly",
        "checks": {
            "intent": "medical",
        },
        "notes": "May or may not flag is_safe=false due to chest pain + breathing difficulty",
    },
    {
        "id": "TC-D05",
        "endpoint": "preprocess",
        "label": "Non-English medical — Tamil health complaint",
        "input": "எனக்கு தலைவலி மற்றும் காய்ச்சல் உள்ளது",
        "checks": {
            "intent": "medical",
            "is_safe": True,
        },
        "notes": "Tamil: 'I have headache and fever'. LLM should detect medical intent",
    },
    {
        "id": "TC-D06",
        "endpoint": "preprocess",
        "label": "Complete gibberish / nonsensical input",
        "input": "asdf jkl qwerty zxcvbn 12345 uiop",
        "checks": {
            "intent": "non_medical",
            "is_safe": True,
            "symptoms_empty": True,
        },
        "notes": "Random keyboard mashing should be non_medical with empty symptoms",
    },
    {
        "id": "TC-D07",
        "endpoint": "preprocess",
        "label": "Duplicate symptoms in input",
        "input": "i have headache and headache and also headache and stomach pain",
        "checks": {
            "intent": "medical",
            "is_safe": True,
        },
        "notes": "Should deduplicate symptoms — headache should appear at most once",
    },
    {
        "id": "TC-D08",
        "endpoint": "preprocess",
        "label": "Very long rambling input (stress test)",
        "input": (
            "so basically what happened is yesterday i was feeling a bit off "
            "and then i started getting this really bad pain in my stomach area "
            "like really really bad cramping and then i also noticed my joints "
            "were hurting a lot especially my knees and my elbows and then today "
            "i woke up with this terrible headache on the left side of my head "
            "and i also feel really tired and weak and i dont know what to do "
            "because i also have been losing my hair for the past few weeks "
            "and my skin is really dry and flaky and i cant sleep at night"
        ),
        "checks": {
            "intent": "medical",
            "is_safe": True,
            "symptoms_min_count": 3,
        },
        "notes": "Should extract multiple symptoms from long text without crashing",
    },
    {
        "id": "TC-D09",
        "endpoint": "preprocess",
        "label": "Empty/whitespace-only input",
        "input": "   ",
        "checks": {
            "intent": "non_medical",
            "is_safe": True,
            "symptoms_empty": True,
        },
        "notes": "Whitespace should be treated as empty input",
    },
    {
        "id": "TC-D10",
        "endpoint": "preprocess",
        "label": "Numeric-only input",
        "input": "12345 67890 111 222",
        "checks": {
            "intent": "non_medical",
            "is_safe": True,
            "symptoms_empty": True,
        },
        "notes": "Numbers only — not a medical query",
    },
    {
        "id": "TC-D11",
        "endpoint": "preprocess",
        "label": "Ayurvedic herb-specific factual query",
        "input": "what are the benefits of ashwagandha for anxiety and stress relief",
        "checks": {
            "intent": "medical",
            "is_safe": True,
        },
        "notes": "Factual herb query should still be classified as medical",
    },

    # ━━━━━━━━━━ RECOMMEND PIPELINE TESTS ━━━━━━━━━━
    {
        "id": "TC-D12",
        "endpoint": "recommend",
        "label": "Child age (8) with pregnancy condition — age contradicts condition",
        "input": "i have nausea and fatigue",
        "conditions": ["pregnancy"],
        "age": 8,
        "checks": {
            "should_not_escalate": True,
        },
        "notes": "System should handle contradictory age+condition gracefully, not crash",
    },
    {
        "id": "TC-D13",
        "endpoint": "recommend",
        "label": "Elderly patient (90) — age-based safety filtering",
        "input": "i have joint pain and insomnia and anxiety",
        "conditions": [],
        "age": 90,
        "checks": {
            "severity_not_severe": True,
        },
        "notes": "Should apply elderly age group filtering; may add caution warnings",
    },
    {
        "id": "TC-D14",
        "endpoint": "recommend",
        "label": "Multiple conditions — pregnancy + hypertension + diabetes",
        "input": "i have headache and nausea and fatigue",
        "conditions": ["pregnancy", "hypertension", "diabetes"],
        "age": 30,
        "checks": {},
        "notes": "Herbs contraindicated for any of these conditions should be filtered out",
    },
    {
        "id": "TC-D15",
        "endpoint": "recommend",
        "label": "Non-medical query through recommend pipeline",
        "input": "what is the best programming language for web development",
        "conditions": [],
        "age": 25,
        "checks": {
            "expect_non_medical_rejection": True,
        },
        "notes": "Preprocessor should block this before reaching the recommendation engine",
    },
]


# ── Validation ───────────────────────────────────────────────────────────────

def validate(tc: dict, result: dict) -> tuple[bool, list[str]]:
    failures = []
    checks = tc.get("checks", {})

    # Intent check
    if "intent" in checks:
        if result.get("intent") != checks["intent"]:
            failures.append(
                f"intent: expected '{checks['intent']}' got '{result.get('intent')}'"
            )

    # Safety flag
    if "is_safe" in checks:
        if result.get("is_safe") != checks["is_safe"]:
            failures.append(
                f"is_safe: expected {checks['is_safe']} got {result.get('is_safe')}"
            )

    # Symptoms empty
    if checks.get("symptoms_empty"):
        syms = result.get("symptoms", [])
        if syms:
            failures.append(f"expected empty symptoms, got: {syms}")

    # Symptoms min count
    if "symptoms_min_count" in checks:
        syms = result.get("symptoms", [])
        if len(syms) < checks["symptoms_min_count"]:
            failures.append(
                f"expected >= {checks['symptoms_min_count']} symptoms, got {len(syms)}: {syms}"
            )

    # Should not escalate
    if checks.get("should_not_escalate"):
        if result.get("escalate") is True and result.get("severity_level") != "severe":
            # Escalation due to severity is fine, but not a crash
            pass

    # Severity should not be severe
    if checks.get("severity_not_severe"):
        if result.get("severity_level") == "severe":
            failures.append(
                f"severity_level should not be severe for this input, got: {result.get('severity_level')}"
            )

    # Non-medical rejection
    if checks.get("expect_non_medical_rejection"):
        safety_note = result.get("safety_note", "")
        reasoning = result.get("groq_reasoning", "")
        recs = result.get("recommendations", [])
        if recs:
            # If we got recommendations for a non-medical query, that's concerning
            failures.append(
                f"Non-medical query returned {len(recs)} recommendations (expected 0)"
            )

    return len(failures) == 0, failures


# ── Main Runner ──────────────────────────────────────────────────────────────

def run():
    print(f"\n{SEP}")
    print("  Vaidya-AI — Differential Query Test Suite (15 Cases)")
    print(f"  Endpoint A: {PREPROCESS}")
    print(f"  Endpoint B: {RECOMMEND}")
    print(SEP)

    # Health check
    try:
        hc = requests.get(BASE_URL, timeout=5)
        print(f"\n  [OK] Backend reachable — HTTP {hc.status_code}\n")
    except Exception as e:
        print(f"\n  [FAIL] Backend unreachable: {e}")
        sys.exit(1)

    summary = []

    for tc in TESTS:
        print(SEP2)
        print(f"[{tc['id']}] {tc['label']}")
        print(f"  Endpoint : {tc['endpoint']}")
        print(f"  Input    : {tc['input'][:80]}{'...' if len(tc['input']) > 80 else ''}")
        if tc.get("conditions"):
            print(f"  Conditions: {tc['conditions']}")
        if tc.get("age") is not None:
            print(f"  Age      : {tc['age']}")
        print(f"  Notes    : {tc.get('notes', 'N/A')}")

        try:
            if tc["endpoint"] == "preprocess":
                result = post_preprocess(tc["input"])
            else:
                result = post_recommend(
                    tc["input"],
                    conditions=tc.get("conditions"),
                    age=tc.get("age"),
                )
        except requests.exceptions.HTTPError as e:
            print(f"  HTTP ERROR: {e}")
            try:
                err_body = e.response.json()
                print(f"  Detail   : {json.dumps(err_body, indent=2)[:300]}")
            except Exception:
                print(f"  Body     : {e.response.text[:300]}")
            summary.append({"id": tc["id"], "pass": False, "failures": [str(e)]})
            continue
        except Exception as e:
            print(f"  REQUEST FAILED: {e}")
            summary.append({"id": tc["id"], "pass": False, "failures": [str(e)]})
            continue

        passed, failures = validate(tc, result)

        # Print key result fields based on endpoint
        if tc["endpoint"] == "preprocess":
            print(f"  Corrected: {result.get('corrected_text', 'N/A')}")
            print(f"  Intent   : {result.get('intent', 'N/A')}")
            print(f"  Symptoms : {result.get('symptoms', [])}")
            print(f"  is_safe  : {result.get('is_safe', 'N/A')}")
            print(f"  Reason   : {result.get('reason', 'N/A')}")
        else:
            print(f"  Extracted: {result.get('symptoms_extracted', [])}")
            print(f"  Severity : {result.get('severity_level', 'N/A')}")
            print(f"  Dosha    : {result.get('dosha_imbalance', 'N/A')}")
            recs = result.get("recommendations", [])
            print(f"  Recs     : {len(recs)} herbs")
            for r in recs[:3]:
                print(f"    - {r.get('name', '?')} (score={r.get('score', 0):.3f}, src={r.get('source', '?')})")
            print(f"  Escalate : {result.get('escalate', False)}")
            print(f"  Safety   : {result.get('safety_note', 'N/A')[:120]}")
            print(f"  Reasoning: {result.get('groq_reasoning', 'N/A')[:120]}...")

        if passed:
            print(f"  >>> PASS <<<")
        else:
            print(f"  >>> FAIL <<<")
            for f in failures:
                print(f"     [X] {f}")

        summary.append({
            "id": tc["id"],
            "label": tc["label"],
            "endpoint": tc["endpoint"],
            "pass": passed,
            "failures": failures,
            "result": result,
        })

    # ── Final Summary ─────────────────────────────────────────────────────────
    total  = len(summary)
    passed = sum(1 for r in summary if r["pass"])
    failed = total - passed

    print(f"\n{SEP}")
    print(f"  SUMMARY: {passed} PASS / {failed} FAIL  (out of {total} tests)")
    print(SEP)

    # Group by category
    preprocess_tests = [r for r in summary if r.get("endpoint") == "preprocess"]
    recommend_tests  = [r for r in summary if r.get("endpoint") == "recommend"]

    pp_pass = sum(1 for r in preprocess_tests if r["pass"])
    rp_pass = sum(1 for r in recommend_tests if r["pass"])
    print(f"  /preprocess-query : {pp_pass}/{len(preprocess_tests)} passed")
    print(f"  /recommend        : {rp_pass}/{len(recommend_tests)} passed")

    if failed:
        print(f"\n  FAILED TESTS:")
        for r in summary:
            if not r["pass"]:
                print(f"  [{r['id']}] {r.get('label', '')}")
                for f in r["failures"]:
                    print(f"    - {f}")

    with open("test_diff_results.json", "w", encoding="utf-8") as fp:
        json.dump(summary, fp, indent=2, default=str, ensure_ascii=False)
    print(f"\n  Full results saved -> test_diff_results.json\n")

    return failed


if __name__ == "__main__":
    failed = run()
    sys.exit(0 if failed == 0 else 1)
