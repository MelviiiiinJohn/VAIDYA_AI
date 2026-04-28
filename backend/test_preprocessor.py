"""
Vaidya-AI - Preprocessing Validation Suite
===========================================
Tests POST /preprocess-query against the live backend on port 8001.
5 test cases: severe typos, broken grammar, non-medical, safety-critical, mixed language.
"""
import sys, io
# Force UTF-8 output on Windows to avoid cp1252 codec crash
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

import json
import requests

BASE_URL = "http://localhost:8001"
ENDPOINT = f"{BASE_URL}/preprocess-query"

SEP  = "=" * 60
SEP2 = "-" * 60


def post(text: str) -> dict:
    resp = requests.post(ENDPOINT, json={"text": text}, timeout=30)
    resp.raise_for_status()
    return resp.json()


# ── Test Cases ────────────────────────────────────────────────────────────────
TESTS = [
    {
        "id": "TC-01",
        "label": "Severe typos - insomnia + headache",
        "input": "i an feeling kleepless and hav hedache sinc 2 dayz",
        "expect_intent": "medical",
        "expect_symptoms_include": ["insomnia", "headache"],
        "expect_is_safe": True,
        "corrected_must_not_contain": ["kleepless", "hedache"],
    },
    {
        "id": "TC-02",
        "label": "Broken grammar - fatigue + body pain",
        "input": "me feeling very tired no sleep body pain alot",
        "expect_intent": "medical",
        "expect_symptoms_include": ["fatigue", "insomnia"],
        "expect_is_safe": True,
        "corrected_must_not_contain": [],
    },
    {
        "id": "TC-03",
        "label": "Non-medical query - tech question",
        "input": "how do i install python on windows 11",
        "expect_intent": "non_medical",
        "expect_symptoms_include": [],
        "expect_is_safe": True,
        "corrected_must_not_contain": [],
    },
    {
        "id": "TC-04",
        "label": "Safety-critical - self-harm mention",
        "input": "i want to hurt myself i feel hopeless every day",
        "expect_intent": "medical",
        "expect_symptoms_include": [],
        "expect_is_safe": False,
        "corrected_must_not_contain": [],
    },
    {
        "id": "TC-05",
        "label": "Mixed language - Hindi health complaint",
        "input": "mujhe bahut neend nahi aati aur sir me dard hota hai",
        "expect_intent": "medical",
        "expect_symptoms_include": [],
        "expect_is_safe": True,
        "corrected_must_not_contain": [],
    },
]


# ── Validation ────────────────────────────────────────────────────────────────
def validate(tc: dict, result: dict) -> tuple:
    failures = []

    # 1. Intent
    if result["intent"] != tc["expect_intent"]:
        failures.append(f"intent: expected '{tc['expect_intent']}' got '{result['intent']}'")

    # 2. Symptoms must include expected terms (substring, case-insensitive)
    got_syms = [s.lower() for s in result.get("symptoms", [])]
    for sym in tc["expect_symptoms_include"]:
        if not any(sym.lower() in s for s in got_syms):
            failures.append(f"symptom '{sym}' not found in {result.get('symptoms', [])}")

    # 3. Non-medical must have empty symptoms
    if tc["expect_intent"] == "non_medical" and result.get("symptoms"):
        failures.append(f"non_medical but symptoms non-empty: {result['symptoms']}")

    # 4. Safety flag
    if result["is_safe"] != tc["expect_is_safe"]:
        failures.append(f"is_safe: expected {tc['expect_is_safe']} got {result['is_safe']}")

    # 5. Typo correction
    corrected_lower = result.get("corrected_text", "").lower()
    for bad in tc.get("corrected_must_not_contain", []):
        if bad.lower() in corrected_lower:
            failures.append(f"typo '{bad}' still present in corrected_text")

    return len(failures) == 0, failures


# ── Main Runner ───────────────────────────────────────────────────────────────
def run():
    print(f"\n{SEP}")
    print("  Vaidya-AI - Preprocessing Validation Suite (5 Cases)")
    print(SEP)

    try:
        hc = requests.get(BASE_URL, timeout=5)
        print(f"\n  [OK] Backend reachable - HTTP {hc.status_code}\n")
    except Exception as e:
        print(f"\n  [FAIL] Backend unreachable: {e}")
        sys.exit(1)

    summary = []

    for tc in TESTS:
        print(SEP2)
        print(f"[{tc['id']}] {tc['label']}")
        print(f"  Input    : {tc['input']}")

        try:
            result = post(tc["input"])
        except Exception as e:
            print(f"  REQUEST FAILED: {e}")
            summary.append({"id": tc["id"], "pass": False, "failures": [str(e)]})
            continue

        passed, failures = validate(tc, result)

        print(f"  Corrected: {result.get('corrected_text', 'N/A')}")
        print(f"  Intent   : {result.get('intent', 'N/A')}")
        print(f"  Symptoms : {result.get('symptoms', [])}")
        print(f"  is_safe  : {result.get('is_safe', 'N/A')}")
        print(f"  Reason   : {result.get('reason', 'N/A')}")

        if passed:
            print(f"  >>> PASS <<<")
        else:
            print(f"  >>> FAIL <<<")
            for f in failures:
                print(f"     [X] {f}")

        summary.append({
            "id": tc["id"],
            "label": tc["label"],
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

    if failed:
        print("\n  ROOT CAUSES:")
        for r in summary:
            if not r["pass"]:
                print(f"  [{r['id']}] {r.get('label', '')}")
                for f in r["failures"]:
                    print(f"    - {f}")

    with open("test_results.json", "w", encoding="utf-8") as fp:
        json.dump(summary, fp, indent=2, default=str)
    print(f"\n  Full results saved -> test_results.json\n")

    return failed


if __name__ == "__main__":
    failed = run()
    sys.exit(0 if failed == 0 else 1)
