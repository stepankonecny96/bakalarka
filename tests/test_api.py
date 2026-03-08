"""
Functional tests for Ollama API through API Gateway.
Tests connectivity, authentication, text generation and error handling.
"""

import requests
import sys
import time

API_URL = sys.argv[1] if len(sys.argv) > 1 else "https://YOUR_API_ID.execute-api.us-east-1.amazonaws.com/prod"
API_KEY = sys.argv[2] if len(sys.argv) > 2 else "YOUR_API_KEY"

HEADERS = {
    "x-api-key": API_KEY,
    "Content-Type": "application/json"
}


def test_connectivity():
    """Test basic connectivity through API Gateway -> ALB -> Ollama."""
    print("[TEST] Basic connectivity...")
    resp = requests.get(f"{API_URL}/api/tags", headers=HEADERS, timeout=30)
    assert resp.status_code == 200, f"Expected 200, got {resp.status_code}"
    data = resp.json()
    assert "models" in data, "Response missing 'models' key"
    print(f"  OK - {len(data['models'])} models available")
    return True


def test_text_generation():
    """Test text generation with llama3.2."""
    print("[TEST] Text generation...")
    payload = {
        "model": "llama3.2",
        "prompt": "What is 2+2? Answer in one word.",
        "stream": False
    }
    start = time.time()
    resp = requests.post(f"{API_URL}/api/generate", headers=HEADERS, json=payload, timeout=60)
    elapsed = time.time() - start

    assert resp.status_code == 200, f"Expected 200, got {resp.status_code}"
    data = resp.json()
    assert "response" in data, "Response missing 'response' key"
    print(f"  OK - Response: {data['response'][:100]}")
    print(f"  Latency: {elapsed:.2f}s")
    return True


def test_chat_completion():
    """Test chat completion endpoint."""
    print("[TEST] Chat completion...")
    payload = {
        "model": "llama3.2",
        "messages": [
            {"role": "user", "content": "Say hello in one word."}
        ],
        "stream": False
    }
    start = time.time()
    resp = requests.post(f"{API_URL}/api/chat", headers=HEADERS, json=payload, timeout=60)
    elapsed = time.time() - start

    assert resp.status_code == 200, f"Expected 200, got {resp.status_code}"
    data = resp.json()
    assert "message" in data, "Response missing 'message' key"
    print(f"  OK - Response: {data['message']['content'][:100]}")
    print(f"  Latency: {elapsed:.2f}s")
    return True


def test_invalid_api_key():
    """Test that request without valid API key returns 403."""
    print("[TEST] Invalid API key...")
    bad_headers = {"x-api-key": "invalid-key", "Content-Type": "application/json"}
    resp = requests.get(f"{API_URL}/api/tags", headers=bad_headers, timeout=10)
    assert resp.status_code == 403, f"Expected 403, got {resp.status_code}"
    print("  OK - Got 403 Forbidden")
    return True


def test_missing_api_key():
    """Test that request without API key returns 403."""
    print("[TEST] Missing API key...")
    resp = requests.get(f"{API_URL}/api/tags", headers={"Content-Type": "application/json"}, timeout=10)
    assert resp.status_code == 403, f"Expected 403, got {resp.status_code}"
    print("  OK - Got 403 Forbidden")
    return True


def test_invalid_model():
    """Test request for nonexistent model."""
    print("[TEST] Invalid model...")
    payload = {
        "model": "nonexistent-model",
        "prompt": "test",
        "stream": False
    }
    resp = requests.post(f"{API_URL}/api/generate", headers=HEADERS, json=payload, timeout=30)
    assert resp.status_code != 200, f"Expected error, got 200"
    print(f"  OK - Got {resp.status_code}")
    return True


if __name__ == "__main__":
    tests = [
        test_connectivity,
        test_text_generation,
        test_chat_completion,
        test_invalid_api_key,
        test_missing_api_key,
        test_invalid_model,
    ]

    passed = 0
    failed = 0

    print(f"\n{'='*50}")
    print(f"Ollama API Functional Tests")
    print(f"Endpoint: {API_URL}")
    print(f"{'='*50}\n")

    for test in tests:
        try:
            test()
            passed += 1
        except Exception as e:
            print(f"  FAILED - {e}")
            failed += 1
        print()

    print(f"{'='*50}")
    print(f"Results: {passed} passed, {failed} failed")
    print(f"{'='*50}")
    sys.exit(1 if failed > 0 else 0)
