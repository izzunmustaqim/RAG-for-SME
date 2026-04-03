# 📚 RAG Knowledge Base for SME Operations

> **Local-First AI Knowledge Base** — Chat with your internal PDFs and SOPs securely.
> All data stays on your network. No cloud dependency. Privacy guaranteed.

![Python](https://img.shields.io/badge/Python-3.11+-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115-green)
![LangChain](https://img.shields.io/badge/LangChain-0.3-orange)
![Docker](https://img.shields.io/badge/Docker-Compose-blue)
![License](https://img.shields.io/badge/License-MIT-yellow)

---

## 🎯 What This Does

Many SMEs (law firms, clinics, accounting shops) have thousands of internal PDFs and SOPs but no way to search them quickly. This RAG system lets staff **"chat" with their own data** securely:

- **Upload PDFs** → The system extracts, chunks, and indexes the content
- **Ask Questions** → The AI retrieves relevant sections and generates accurate answers
- **Source Citations** → Every answer comes with references to the exact document and page
- **Privacy Mode** → When using Ollama, zero data leaves your network

**Business Value**: Reduces time spent on internal "where is this document?" queries by up to **80%**.

---

## 🏗️ Architecture

```
┌──────────────┐     ┌──────────────────┐     ┌──────────────┐
│   Chat UI    │────▶│  FastAPI Backend  │────▶│   ChromaDB   │
│  (Browser)   │     │  (LangChain RAG)  │     │ (Vector DB)  │
└──────────────┘     └────────┬─────────┘     └──────────────┘
                              │
                     ┌────────▼─────────┐
                     │     Ollama       │
                     │  (Llama 3.1)     │
                     │  🔒 Local LLM    │
                     └──────────────────┘
```

**Three Docker containers**, one command to start:
1. **API** — FastAPI app with RAG pipeline and chat UI
2. **ChromaDB** — Vector database for document embeddings
3. **Ollama** — Local LLM server (privacy mode)

---

## ⚡ Quick Start

### Prerequisites
- [Docker Desktop](https://www.docker.com/products/docker-desktop/) installed
- Minimum **8GB RAM** (16GB+ recommended)

### 1. Clone & Configure

```bash
git clone <your-repo-url>
cd RAG-for-SME

# Copy environment template
cp .env.example .env
```

### 2. Start All Services

```bash
docker compose up --build
```

### 3. Pull AI Models (First Run Only)

```bash
# Wait for Ollama to start, then pull models:
docker exec rag-ollama ollama pull llama3.1
docker exec rag-ollama ollama pull nomic-embed-text
```

### 4. Open the App

Navigate to **http://localhost:8000** in your browser.

- **API Docs**: http://localhost:8000/docs (Swagger UI)
- **Health Check**: http://localhost:8000/health

---

## 📖 Usage

### Upload Documents
1. Click **"Upload PDF"** in the top-right corner
2. Drag & drop a PDF or click to browse
3. Optionally assign it to a collection
4. Wait for processing to complete

### Ask Questions
1. Type your question in the chat input
2. Optionally filter by collection using the dropdown
3. The AI will answer using only your documents
4. Source citations appear below each answer

### Organize with Collections
- Create collections like "Legal Contracts", "HR Policies", "Client Files"
- Assign documents to collections for filtered searches

---

## ⚙️ Configuration

All settings are in the `.env` file:

| Variable | Default | Description |
|----------|---------|-------------|
| `LLM_PROVIDER` | `ollama` | `ollama` (local/private) or `openai` (cloud) |
| `OLLAMA_MODEL` | `llama3.1` | Which Ollama model to use |
| `CHUNK_SIZE` | `1000` | Document chunk size (characters) |
| `CHUNK_OVERLAP` | `200` | Overlap between chunks |
| `TOP_K_RESULTS` | `5` | Number of chunks to retrieve per query |
| `MAX_UPLOAD_SIZE_MB` | `50` | Maximum upload file size |

### GPU Acceleration (Optional)

If you have an NVIDIA GPU, uncomment the deploy section in `docker-compose.yml` under the Ollama service to enable GPU acceleration.

---

## 🔒 Privacy Mode

When `LLM_PROVIDER=ollama` (default):
- ✅ All AI inference runs locally on your machine
- ✅ Documents are processed and stored locally
- ✅ Embeddings generated locally (no API calls)
- ✅ No data ever leaves your network
- ✅ No external telemetry

This makes the system ideal for law firms, medical practices, and any organization handling sensitive data.

---

## 🛠️ Tech Stack

| Component | Technology |
|-----------|-----------|
| Backend | FastAPI (Python 3.11) |
| RAG Pipeline | LangChain + LCEL |
| Vector DB | ChromaDB |
| Local LLM | Ollama (Llama 3.1) |
| Embeddings | nomic-embed-text |
| PDF Processing | PyMuPDF |
| Database | SQLite (async) |
| Frontend | Vanilla HTML/CSS/JS |
| Infrastructure | Docker + Docker Compose |

---

## 📂 Project Structure

```
RAG-for-SME/
├── app/                    # FastAPI backend
│   ├── api/                #   API routes (chat, documents, collections, health)
│   ├── core/               #   Business logic (RAG pipeline, document processor, LLM provider)
│   ├── models/             #   Pydantic schemas + SQLAlchemy models
│   ├── services/           #   Service layer (chat, document lifecycle)
│   └── utils/              #   Logging utilities
├── frontend/               # Chat UI (static files)
│   ├── css/                #   Glassmorphism dark theme
│   └── js/                 #   API client, chat, upload modules
├── scripts/                # Utility scripts
├── tests/                  # Test suite
├── docker-compose.yml      # Multi-service orchestration
├── Dockerfile              # Multi-stage build
└── requirements.txt        # Python dependencies
```

---

## 📜 License

MIT License — free for commercial and personal use.
