#!/bin/sh
set -e

echo "Starting Ollama server..."
ollama serve &
SERVER_PID=$!

echo "Waiting for Ollama to be ready..."
until curl -sf http://localhost:11434/api/tags > /dev/null 2>&1; do
  sleep 2
done

echo "Ollama ready. Pulling model: ${OLLAMA_MODEL:-llama3.2}"
ollama pull "${OLLAMA_MODEL:-llama3.2}"
echo "Model ${OLLAMA_MODEL:-llama3.2} ready."

wait $SERVER_PID
