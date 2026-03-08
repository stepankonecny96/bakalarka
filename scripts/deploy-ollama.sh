#!/bin/bash
# Manual deployment script for Ollama container
# Use this if user_data didn't run or you need to redeploy

set -e

echo "=== Verifying NVIDIA GPU ==="
nvidia-smi || { echo "ERROR: NVIDIA driver not found"; exit 1; }

echo "=== Verifying Docker + GPU support ==="
docker run --rm --gpus all nvidia/cuda:12.0-base nvidia-smi || { echo "ERROR: NVIDIA Container Toolkit not working"; exit 1; }

echo "=== Stopping existing Ollama container (if any) ==="
docker stop ollama 2>/dev/null || true
docker rm ollama 2>/dev/null || true

echo "=== Starting Ollama ==="
docker volume create ollama 2>/dev/null || true
docker run -d \
  --gpus all \
  -v ollama:/root/.ollama \
  -p 11434:11434 \
  --name ollama \
  --restart unless-stopped \
  ollama/ollama

echo "=== Waiting for Ollama to start ==="
sleep 10

echo "=== Pulling model ==="
docker exec ollama ollama pull llama3.2

echo "=== Verifying ==="
curl -s http://localhost:11434/api/tags | python3 -m json.tool

echo "=== Done! Ollama is running ==="
