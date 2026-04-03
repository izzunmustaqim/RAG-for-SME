#!/bin/bash
# =============================================================================
# Initialize Ollama Models
# =============================================================================
# Run this after the Ollama container is running to pull required models.
# Usage: docker exec rag-ollama bash /scripts/init_models.sh
# =============================================================================

set -e

echo "🔄 Pulling LLM model: llama3.1..."
ollama pull llama3.1

echo "🔄 Pulling embedding model: nomic-embed-text..."
ollama pull nomic-embed-text

echo "✅ All models pulled successfully!"
echo ""
echo "Available models:"
ollama list
