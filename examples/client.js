/**
 * JavaScript client example for Ollama API via AWS API Gateway.
 * Can be used in Node.js or adapted for browser (keep API key server-side!).
 */

const API_URL = "https://YOUR_API_ID.execute-api.us-east-1.amazonaws.com/prod";
const API_KEY = "YOUR_API_KEY";

async function generate(prompt, model = "llama3.2") {
  const response = await fetch(`${API_URL}/api/generate`, {
    method: "POST",
    headers: {
      "x-api-key": API_KEY,
      "Content-Type": "application/json",
    },
    body: JSON.stringify({
      model: model,
      prompt: prompt,
      stream: false,
    }),
  });

  if (!response.ok) {
    throw new Error(`HTTP ${response.status}: ${response.statusText}`);
  }

  const data = await response.json();
  return data.response;
}

async function chat(messages, model = "llama3.2") {
  const response = await fetch(`${API_URL}/api/chat`, {
    method: "POST",
    headers: {
      "x-api-key": API_KEY,
      "Content-Type": "application/json",
    },
    body: JSON.stringify({
      model: model,
      messages: messages,
      stream: false,
    }),
  });

  if (!response.ok) {
    throw new Error(`HTTP ${response.status}: ${response.statusText}`);
  }

  const data = await response.json();
  return data.message.content;
}

async function listModels() {
  const response = await fetch(`${API_URL}/api/tags`, {
    headers: { "x-api-key": API_KEY },
  });

  if (!response.ok) {
    throw new Error(`HTTP ${response.status}: ${response.statusText}`);
  }

  const data = await response.json();
  return data.models;
}

// --- Main ---
(async () => {
  console.log("--- Text Generation ---");
  const text = await generate("Explain what Docker is in 2 sentences.");
  console.log(text);

  console.log("\n--- Chat ---");
  const reply = await chat([
    { role: "user", content: "What is AWS EC2?" },
  ]);
  console.log(reply);

  console.log("\n--- Available Models ---");
  const models = await listModels();
  models.forEach((m) => console.log(`  ${m.name}`));
})();
