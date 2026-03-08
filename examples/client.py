"""
Python client example for Ollama API via AWS API Gateway.
"""

import requests

API_URL = "https://YOUR_API_ID.execute-api.us-east-1.amazonaws.com/prod"
API_KEY = "YOUR_API_KEY"

HEADERS = {
    "x-api-key": API_KEY,
    "Content-Type": "application/json"
}


def generate(prompt, model="llama3.2"):
    """Generate text using the /api/generate endpoint."""
    payload = {
        "model": model,
        "prompt": prompt,
        "stream": False
    }
    response = requests.post(f"{API_URL}/api/generate", headers=HEADERS, json=payload)
    response.raise_for_status()
    return response.json()["response"]


def chat(messages, model="llama3.2"):
    """Chat using the /api/chat endpoint."""
    payload = {
        "model": model,
        "messages": messages,
        "stream": False
    }
    response = requests.post(f"{API_URL}/api/chat", headers=HEADERS, json=payload)
    response.raise_for_status()
    return response.json()["message"]["content"]


def list_models():
    """List available models."""
    response = requests.get(f"{API_URL}/api/tags", headers=HEADERS)
    response.raise_for_status()
    return response.json()["models"]


if __name__ == "__main__":
    # Text generation
    print("--- Text Generation ---")
    result = generate("Explain what Docker is in 2 sentences.")
    print(result)

    # Chat
    print("\n--- Chat ---")
    messages = [
        {"role": "user", "content": "What is AWS EC2?"},
    ]
    result = chat(messages)
    print(result)

    # List models
    print("\n--- Available Models ---")
    for model in list_models():
        print(f"  {model['name']} ({model.get('size', 'unknown')} bytes)")
