import requests
import json

BASE_URL = "http://localhost:8003"

def run_test(name, method, endpoint, payload=None):
    print(f"\n--- {name} ---")
    url = f"{BASE_URL}{endpoint}"
    try:
        if method == "POST":
            response = requests.post(url, json=payload)
        else:
            response = requests.get(url)
        print(f"Status: {response.status_code}")
        print(json.dumps(response.json(), indent=2, ensure_ascii=False))
    except Exception as e:
        print(f"Error: {e}")

# Test 1: POST /recommend
run_test("Test 1: POST /recommend (kidney stones)", "POST", "/recommend", {
    "symptoms": "I have kidney stones and urinary pain",
    "prakriti_type": "Kapha"
})

# Test 2: POST /recommend
run_test("Test 2: POST /recommend (anxiety/sleep)", "POST", "/recommend", {
    "symptoms": "feeling anxious cannot sleep dry skin",
    "prakriti_type": "Vata"
})

# Test 3: GET /herbs
run_test("Test 3: GET /herbs", "GET", "/herbs")

# Test 4: GET /herb/gokshura
run_test("Test 4: GET /herb/gokshura", "GET", "/herb/gokshura")

# Test 5: POST /translate-query
run_test("Test 5: POST /translate-query", "POST", "/translate-query", {
    "text": "मुझे नींद नहीं आती और चिंता होती है"
})
