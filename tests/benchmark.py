"""
Performance benchmark for Ollama API.
Measures latency, throughput, and time-to-first-token.
"""

import requests
import sys
import time
import statistics
import concurrent.futures

API_URL = sys.argv[1] if len(sys.argv) > 1 else "https://YOUR_API_ID.execute-api.us-east-1.amazonaws.com/prod"
API_KEY = sys.argv[2] if len(sys.argv) > 2 else "YOUR_API_KEY"

HEADERS = {
    "x-api-key": API_KEY,
    "Content-Type": "application/json"
}


def measure_latency(prompt, label):
    """Send a single request and measure latency."""
    payload = {
        "model": "llama3.2",
        "prompt": prompt,
        "stream": False
    }
    start = time.time()
    resp = requests.post(f"{API_URL}/api/generate", headers=HEADERS, json=payload, timeout=60)
    elapsed = time.time() - start

    if resp.status_code != 200:
        return None, resp.status_code

    data = resp.json()
    tokens = data.get("eval_count", 0)
    return {
        "label": label,
        "latency": elapsed,
        "tokens": tokens,
        "tokens_per_sec": tokens / elapsed if elapsed > 0 else 0
    }, 200


def measure_time_to_first_token(prompt):
    """Measure time to first token using streaming."""
    payload = {
        "model": "llama3.2",
        "prompt": prompt,
        "stream": True
    }
    start = time.time()
    resp = requests.post(
        f"{API_URL}/api/generate",
        headers=HEADERS,
        json=payload,
        timeout=60,
        stream=True
    )
    first_token_time = None
    for line in resp.iter_lines():
        if line and first_token_time is None:
            first_token_time = time.time() - start
            break

    return first_token_time


def throughput_request(prompt):
    """Single request for throughput test."""
    payload = {
        "model": "llama3.2",
        "prompt": prompt,
        "stream": False
    }
    start = time.time()
    try:
        resp = requests.post(f"{API_URL}/api/generate", headers=HEADERS, json=payload, timeout=60)
        return time.time() - start, resp.status_code == 200
    except Exception:
        return time.time() - start, False


def run_latency_tests():
    """Test latency with different prompt sizes."""
    print("\n--- Latency Tests ---\n")

    prompts = [
        ("Short prompt", "What is 2+2?"),
        ("Medium prompt", "Explain the concept of machine learning in 3 sentences. Include examples of supervised and unsupervised learning."),
        ("Long prompt", "Write a detailed comparison of Python and JavaScript programming languages. " * 10 + " Summarize in 3 bullet points."),
    ]

    for label, prompt in prompts:
        results = []
        print(f"  {label} ({len(prompt)} chars):")

        for i in range(5):
            result, status = measure_latency(prompt, label)
            if result:
                results.append(result)
                print(f"    Run {i+1}: {result['latency']:.2f}s ({result['tokens']} tokens, {result['tokens_per_sec']:.1f} tok/s)")
            else:
                print(f"    Run {i+1}: FAILED (HTTP {status})")

        if results:
            latencies = [r["latency"] for r in results]
            print(f"    Avg: {statistics.mean(latencies):.2f}s | "
                  f"Min: {min(latencies):.2f}s | "
                  f"Max: {max(latencies):.2f}s | "
                  f"Stdev: {statistics.stdev(latencies):.2f}s" if len(latencies) > 1 else "")
        print()


def run_ttft_tests():
    """Test time to first token."""
    print("\n--- Time to First Token ---\n")

    ttft_results = []
    for i in range(5):
        ttft = measure_time_to_first_token("Hello, how are you?")
        if ttft:
            ttft_results.append(ttft)
            print(f"  Run {i+1}: {ttft*1000:.0f} ms")

    if ttft_results:
        print(f"\n  Avg TTFT: {statistics.mean(ttft_results)*1000:.0f} ms")
        print(f"  Min TTFT: {min(ttft_results)*1000:.0f} ms")


def run_throughput_test():
    """Test concurrent request throughput."""
    print("\n--- Throughput Test ---\n")

    concurrent_levels = [1, 2, 5, 10]
    prompt = "Say hello in one word."

    for n in concurrent_levels:
        start = time.time()
        successes = 0

        with concurrent.futures.ThreadPoolExecutor(max_workers=n) as executor:
            futures = [executor.submit(throughput_request, prompt) for _ in range(n)]
            for f in concurrent.futures.as_completed(futures):
                elapsed, success = f.result()
                if success:
                    successes += 1

        total_time = time.time() - start
        rps = successes / total_time if total_time > 0 else 0
        print(f"  {n} concurrent: {successes}/{n} succeeded | "
              f"{total_time:.2f}s total | {rps:.1f} req/s")


if __name__ == "__main__":
    print(f"\n{'='*50}")
    print(f"Ollama API Performance Benchmark")
    print(f"Endpoint: {API_URL}")
    print(f"Model: llama3.2")
    print(f"{'='*50}")

    run_latency_tests()
    run_ttft_tests()
    run_throughput_test()

    print(f"\n{'='*50}")
    print("Benchmark complete")
    print(f"{'='*50}")
