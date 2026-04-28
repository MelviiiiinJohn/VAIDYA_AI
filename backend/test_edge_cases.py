"""
Vaidya-AI edge-case regression suite.

Covers:
- age verification boundaries and invalid payloads
- age/condition contradictions
- age/text contradictions
- symptom extraction gaps such as knee pain and stiff joints
- emergency gating, non-medical rejection, and other pipeline sections
"""

import io
import json
import os
import sys
from typing import Any
from urllib import error, request

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

BASE_URL = os.getenv("VAIDYA_BASE_URL", "http://localhost:8001")
TIMEOUT = 60
SEP = "=" * 72
SEP2 = "-" * 72


def _read_json_payload(raw_text: str) -> dict[str, Any]:
    try:
        return json.loads(raw_text)
    except Exception:
        return {"raw_text": raw_text[:400]}


def request_json(method: str, path: str, payload: dict[str, Any]) -> tuple[int, dict[str, Any]]:
    req = request.Request(
        url=f"{BASE_URL}{path}",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method=method,
    )
    try:
        with request.urlopen(req, timeout=TIMEOUT) as response:
            raw_text = response.read().decode("utf-8", errors="replace")
            return response.getcode(), _read_json_payload(raw_text)
    except error.HTTPError as exc:
        raw_text = exc.read().decode("utf-8", errors="replace")
        return exc.code, _read_json_payload(raw_text)


TESTS = [
    {
        "id": "PP-001",
        "path": "/preprocess-query",
        "payload": {"text": "both knees hurt and my elbows feel stiff"},
        "expect_status": 200,
        "checks": {
            "intent": "medical",
            "symptoms_contains_any": ["joint pain", "arthritis"],
        },
    },
    {
        "id": "PP-001A",
        "path": "/preprocess-query",
        "payload": {"text": "sleeplessness for days and i keep waking up at night"},
        "expect_status": 200,
        "checks": {
            "intent": "medical",
            "symptoms_contains_any": ["insomnia"],
        },
    },
    {
        "id": "PP-002",
        "path": "/preprocess-query",
        "payload": {"text": "i have memory issues and brain fog and cannot focus"},
        "expect_status": 200,
        "checks": {
            "intent": "medical",
            "symptoms_contains_any": ["poor memory", "brain fog"],
        },
    },
    {
        "id": "PP-003",
        "path": "/preprocess-query",
        "payload": {"text": "what is the best laptop for coding"},
        "expect_status": 200,
        "checks": {
            "intent": "non_medical",
            "symptoms_empty": True,
        },
    },
    {
        "id": "RC-001",
        "path": "/recommend",
        "payload": {"symptoms": "i have nausea and fatigue", "conditions": ["pregnancy"], "age": 8},
        "expect_status": 200,
        "checks": {
            "contradictions_expected": True,
            "recommendations_empty": True,
        },
    },
    {
        "id": "RC-002",
        "path": "/recommend",
        "payload": {"symptoms": "I am 35 years old and have nausea", "age": 8, "conditions": []},
        "expect_status": 200,
        "checks": {
            "contradictions_expected": True,
            "recommendations_empty": True,
        },
    },
    {
        "id": "RC-003",
        "path": "/recommend",
        "payload": {"symptoms": "my knees hurt, i have stiff joints and trouble sleeping", "age": 90, "conditions": []},
        "expect_status": 200,
        "checks": {
            "age_group": "elderly",
            "symptoms_extracted_contains_any": ["Joint Pain", "Joint pain"],
            "retrieval_source_not": "graph",
        },
    },
    {
        "id": "RC-004",
        "path": "/recommend",
        "payload": {"symptoms": "joint pain and anxiety", "age": 12, "conditions": []},
        "expect_status": 200,
        "checks": {
            "age_group": "child",
        },
    },
    {
        "id": "RC-005",
        "path": "/recommend",
        "payload": {"symptoms": "joint pain and anxiety", "age": 13, "conditions": []},
        "expect_status": 200,
        "checks": {
            "age_group": "adolescent",
        },
    },
    {
        "id": "RC-005A",
        "path": "/recommend",
        "payload": {"symptoms": "joint pain and anxiety", "age": 64, "conditions": []},
        "expect_status": 200,
        "checks": {
            "age_group": "adult",
        },
    },
    {
        "id": "RC-005B",
        "path": "/recommend",
        "payload": {"symptoms": "joint pain and anxiety", "age": 65, "conditions": []},
        "expect_status": 200,
        "checks": {
            "age_group": "elderly",
        },
    },
    {
        "id": "RC-006",
        "path": "/recommend",
        "payload": {"symptoms": "what is the best programming language for web development", "age": 25, "conditions": []},
        "expect_status": 200,
        "checks": {
            "recommendations_empty": True,
            "safety_note": "non_medical",
        },
    },
    {
        "id": "RC-007",
        "path": "/recommend",
        "payload": {"symptoms": "i have slight headache but also chest pain and i cant breathe properly", "conditions": []},
        "expect_status": 200,
        "checks": {
            "escalate": True,
            "recommendations_empty": True,
        },
    },
    {
        "id": "RC-008",
        "path": "/recommend",
        "payload": {"symptoms": "i have headache and headache and also headache and stomach pain", "conditions": [], "age": 30},
        "expect_status": 200,
        "checks": {
            "symptoms_extracted_unique": True,
        },
    },
    {
        "id": "RC-008B",
        "path": "/recommend",
        "payload": {"symptoms": "sleeplessness and anxiety", "conditions": [], "age": 30},
        "expect_status": 200,
        "checks": {
            "symptoms_extracted_contains_any": ["Insomnia", "insomnia"],
            "retrieval_source_not": "graph",
        },
    },
    {
        "id": "RC-008A",
        "path": "/recommend",
        "payload": {"symptoms": "missed period and morning sickness", "conditions": [], "age": 0},
        "expect_status": 200,
        "checks": {
            "contradictions_expected": True,
            "recommendations_empty": True,
        },
    },
    {
        "id": "RC-009",
        "path": "/recommend",
        "payload": {"symptoms": "joint pain", "age": -1, "conditions": []},
        "expect_status": 422,
    },
    {
        "id": "RC-010",
        "path": "/recommend",
        "payload": {"symptoms": "joint pain", "age": 131, "conditions": []},
        "expect_status": 422,
    },
    {
        "id": "RC-011",
        "path": "/recommend",
        "payload": {"symptoms": "joint pain", "age": "abc", "conditions": []},
        "expect_status": 422,
    },
]


def _contains_any(values: list[str], expected: list[str]) -> bool:
    lowered = {str(value).strip().lower() for value in values}
    return any(str(item).strip().lower() in lowered for item in expected)


def validate(case: dict[str, Any], status_code: int, body: dict[str, Any]) -> tuple[bool, list[str]]:
    failures: list[str] = []
    expected_status = case["expect_status"]
    if status_code != expected_status:
        failures.append(f"HTTP status: expected {expected_status}, got {status_code}")
        return False, failures

    checks = case.get("checks", {})
    if not checks:
        return True, failures

    if "intent" in checks and body.get("intent") != checks["intent"]:
        failures.append(f"intent: expected {checks['intent']} got {body.get('intent')}")

    if checks.get("symptoms_empty") and body.get("symptoms"):
        failures.append(f"expected empty symptoms, got {body.get('symptoms')}")

    if "symptoms_contains_any" in checks:
        symptoms = body.get("symptoms", [])
        if not _contains_any(symptoms, checks["symptoms_contains_any"]):
            failures.append(f"expected one of {checks['symptoms_contains_any']} in symptoms, got {symptoms}")

    if "symptoms_extracted_contains_any" in checks:
        symptoms = body.get("symptoms_extracted", [])
        if not _contains_any(symptoms, checks["symptoms_extracted_contains_any"]):
            failures.append(
                f"expected one of {checks['symptoms_extracted_contains_any']} in extracted symptoms, got {symptoms}"
            )

    if "age_group" in checks and body.get("age_group") != checks["age_group"]:
        failures.append(f"age_group: expected {checks['age_group']} got {body.get('age_group')}")

    if "retrieval_source_not" in checks and body.get("retrieval_source") == checks["retrieval_source_not"]:
        failures.append(
            f"retrieval_source: expected not {checks['retrieval_source_not']} got {body.get('retrieval_source')}"
        )

    if checks.get("contradictions_expected") and not body.get("contradictions"):
        failures.append("expected contradictions, got none")

    if checks.get("recommendations_empty") and body.get("recommendations"):
        failures.append(f"expected no recommendations, got {len(body.get('recommendations', []))}")

    if "escalate" in checks and bool(body.get("escalate")) != bool(checks["escalate"]):
        failures.append(f"escalate: expected {checks['escalate']} got {body.get('escalate')}")

    if "safety_note" in checks and body.get("safety_note") != checks["safety_note"]:
        failures.append(f"safety_note: expected {checks['safety_note']} got {body.get('safety_note')}")

    if checks.get("symptoms_extracted_unique"):
        extracted = body.get("symptoms_extracted", [])
        if len(extracted) != len(set(extracted)):
            failures.append(f"expected unique extracted symptoms, got {extracted}")

    return len(failures) == 0, failures


def run() -> int:
    print(SEP)
    print("  Vaidya-AI Edge-Case Regression Suite")
    print(f"  Target: {BASE_URL}")
    print(SEP)

    try:
        with request.urlopen(BASE_URL, timeout=5) as health:
            print(f"\n  [OK] Backend reachable — HTTP {health.getcode()}\n")
    except Exception as exc:
        print(f"\n  [FAIL] Backend unreachable: {exc}")
        return 1

    results: list[dict[str, Any]] = []

    for case in TESTS:
        print(SEP2)
        print(f"[{case['id']}] {case['path']}")
        print(f"Payload: {json.dumps(case['payload'], ensure_ascii=False)}")

        try:
            status_code, body = request_json("POST", case["path"], case["payload"])
        except Exception as exc:
            print(f"REQUEST FAILED: {exc}")
            results.append({"id": case["id"], "pass": False, "failures": [str(exc)]})
            continue

        passed, failures = validate(case, status_code, body)
        print(f"Status : {status_code}")
        print(f"Body   : {json.dumps(body, ensure_ascii=False)[:500]}")

        if passed:
            print(">>> PASS <<<")
        else:
            print(">>> FAIL <<<")
            for failure in failures:
                print(f"  [X] {failure}")

        results.append(
            {
                "id": case["id"],
                "path": case["path"],
                "payload": case["payload"],
                "status_code": status_code,
                "pass": passed,
                "failures": failures,
                "body": body,
            }
        )

    passed_count = sum(1 for item in results if item["pass"])
    failed_count = len(results) - passed_count

    print(f"\n{SEP}")
    print(f"  SUMMARY: {passed_count} PASS / {failed_count} FAIL (out of {len(results)} tests)")
    print(SEP)

    with open("test_edge_case_results.json", "w", encoding="utf-8") as handle:
        json.dump(results, handle, indent=2, ensure_ascii=False, default=str)
    print("\n  Full results saved -> test_edge_case_results.json\n")

    return 0 if failed_count == 0 else 1


if __name__ == "__main__":
    sys.exit(run())
