# <span style="color:#7dd3fc;">AI Roadmap Backend</span>

<p align="center">
  <b>An AI-first FastAPI backend for chat, memory-aware conversation, and PDF Q&A with vector search.</b>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/FastAPI-Backend-0f172a?style=for-the-badge&logo=fastapi&logoColor=00f5d4" alt="FastAPI">
  <img src="https://img.shields.io/badge/OpenAI-LLM-111827?style=for-the-badge&logo=openai&logoColor=7dd3fc" alt="OpenAI">
  <img src="https://img.shields.io/badge/FAISS-Vector%20Search-1f2937?style=for-the-badge&logoColor=38bdf8" alt="FAISS">
  <img src="https://img.shields.io/badge/Python-3.14+-111827?style=for-the-badge&logo=python&logoColor=facc15" alt="Python">
</p>

---

## <span style="color:#a5f3fc;">What This Project Does</span>

This service exposes three AI workflows:

- `General Chat`: Single-turn chat without memory.
- `Memory Chat`: Shared in-process conversational memory for follow-up questions.
- `PDF Chat`: Upload a PDF, split it into chunks, create embeddings, store them in FAISS, retrieve relevant chunks, and answer from document context only.

The backend is built with FastAPI and OpenAI APIs, and it keeps the current memory state and PDF vector index in-process.

---

## <span style="color:#c4b5fd;">Feature Surface</span>

| Capability | Route | Method | Purpose |
|---|---|---|---|
| Health / welcome | `/` | `GET` | Basic landing response |
| General chat | `/chat-api` | `GET` | Simple one-question chat |
| Memory-aware chat | `/memmory-chat-api` | `GET` | Shared in-memory multi-turn chat |
| Upload PDF | `/documents-upload` | `POST` | Extract text, chunk it, embed it, and index it |
| Ask uploaded PDF | `/chat-with-docs` | `POST` | Search similar chunks and answer from retrieved context |

Interactive API docs are available at:

- `http://127.0.0.1:8000/docs`
- `http://127.0.0.1:8000/redoc`

---

## <span style="color:#f9a8d4;">Clone And Setup</span>

### 1. Clone the repository

```bash
git clone <your-repo-url>
cd ai-roadmap-backend
```

### 2. Install dependencies

This project already uses `uv` with `pyproject.toml` and `uv.lock`, so `uv` is the cleanest setup path.

```bash
uv sync
```

### 3. Configure environment variables

The app requires an OpenAI API key.

```bash
export OPENAI_API_KEY="your_api_key_here"
```

If you prefer a local `.env` file, make sure your shell loads it before starting the app because this codebase reads environment variables from the process environment.

Example:

```bash
set -a
source .env
set +a
```

### 4. Python requirement

This project currently targets:

```text
Python >= 3.14
```

That requirement comes directly from [`pyproject.toml`](./pyproject.toml).

---

## <span style="color:#86efac;">Run The Application</span>

Start the FastAPI server in development mode:

```bash
uv run uvicorn main:app --reload
```

The server will usually be available at:

```text
http://127.0.0.1:8000
```

Useful pages:

- `http://127.0.0.1:8000/`
- `http://127.0.0.1:8000/docs`
- `http://127.0.0.1:8000/redoc`

---

## <span style="color:#fcd34d;">Quick Usage</span>

### General chat

```bash
curl "http://127.0.0.1:8000/chat-api?questions=What%20is%20an%20LLM%3F"
```

### Memory-aware chat

```bash
curl "http://127.0.0.1:8000/memmory-chat-api?questions=My%20name%20is%20Sagar"
curl "http://127.0.0.1:8000/memmory-chat-api?questions=What%20is%20my%20name%3F"
```

### Upload a PDF

```bash
curl -X POST "http://127.0.0.1:8000/documents-upload" \
  -F "file=@sample.pdf"
```

### Ask questions about the uploaded PDF

```bash
curl -X POST "http://127.0.0.1:8000/chat-with-docs?questions=Summarize%20the%20main%20idea"
```

---

## <span style="color:#7dd3fc;">Project Architecture</span>

```text
User Request
   |
   v
FastAPI Router Layer
   |
   +--> Chat Router ----------> OpenAI Chat Completion
   |
   +--> Memory Router --------> Shared In-Process Conversation Context
   |
   +--> PDF Router
          |
          +--> PDF Text Extraction
          +--> Manual Text Chunking
          +--> OpenAI Embeddings
          +--> FAISS Vector Index
          +--> Similar Chunk Retrieval
          +--> Context Assembly
          +--> OpenAI Answer Generation
```

---

## <span style="color:#c084fc;">Components And Responsibilities</span>

### Entry point

- [`main.py`](./main.py)
  Starts the FastAPI app and registers all API routers.

### API layer

- [`src/apis/chat_app.py`](./src/apis/chat_app.py)
  Handles single-turn general chat requests with no memory.

- [`src/apis/memory_chat_app.py`](./src/apis/memory_chat_app.py)
  Handles memory-aware chat using a shared in-process `MEMORY_CONTEXT` list.

- [`src/apis/pdf_chat.py`](./src/apis/pdf_chat.py)
  Handles PDF upload, text extraction, chunking, embeddings, vector indexing, retrieval, and document-grounded Q&A.

### AI / integration components

- [`src/components/openai.py`](./src/components/openai.py)
  Wraps OpenAI chat completion calls used by the chat endpoints.

- [`src/components/langchains.py`](./src/components/langchains.py)
  Despite the file name, this module now contains the app's manual chunking logic, embedding helpers, FAISS vector-store setup, and similarity search helpers.

### Configuration

- [`src/config/settings.py`](./src/config/settings.py)
  Stores model names and upload-size configuration.

- [`src/config/context.py`](./src/config/context.py)
  Stores system prompts for the chat, memory chat, and PDF chat flows.

### Data models

- [`src/models/models.py`](./src/models/models.py)
  Defines request and response schemas using Pydantic models.

### Dependency / environment files

- [`pyproject.toml`](./pyproject.toml)
  Declares project dependencies and Python version requirement.

- [`uv.lock`](./uv.lock)
  Locks exact package versions for reproducible installs with `uv`.

---

## <span style="color:#fda4af;">PDF Chat Flow</span>

The document workflow in this project is:

1. User uploads a PDF to `/documents-upload`.
2. The PDF is validated and readable text is extracted.
3. Extracted text is split into overlapping chunks.
4. Each chunk is converted into an embedding using OpenAI embeddings.
5. Chunks and embeddings are stored in an in-process FAISS index.
6. User asks a question on `/chat-with-docs`.
7. The question is embedded.
8. Similar chunks are retrieved from FAISS.
9. Retrieved chunks are joined into a `context` string.
10. The LLM answers using only the retrieved document context.

This gives you a lightweight RAG-style flow without an external database.

---

## <span style="color:#93c5fd;">Important Runtime Notes</span>

- Memory chat is `shared`, not per-user.
- Memory chat state resets when the process restarts.
- PDF chat uses in-process globals, so uploaded document context resets on restart.
- PDF upload currently accepts only PDF files.
- Maximum upload size is `10 MB`.
- PDF answers are intended to stay grounded in retrieved chunks only.

---

## <span style="color:#67e8f9;">Tech Stack</span>

- FastAPI
- OpenAI Python SDK
- FAISS (`faiss-cpu`)
- PyPDF
- NumPy
- Pydantic
- Uvicorn
- uv

---

## <span style="color:#e9d5ff;">Recommended Development Flow</span>

```bash
git clone <your-repo-url>
cd ai-roadmap-backend
uv sync
export OPENAI_API_KEY="your_api_key_here"
uv run uvicorn main:app --reload
```

Then open `http://127.0.0.1:8000/docs` and test the routes from Swagger UI.

---

## <span style="color:#a7f3d0;">Current Limitations</span>

- No persistent memory store yet
- No per-user session isolation
- No persistent vector database yet
- No authentication layer
- No background task pipeline for large document processing

---

## <span style="color:#f5d0fe;">Future Upgrade Ideas</span>

- Add Redis or database-backed memory
- Add per-user conversations and session IDs
- Replace in-process FAISS state with persistent storage
- Add streaming responses
- Add authentication and rate limiting
- Add evaluation and test coverage for retrieval quality

