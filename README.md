<p align="center"><img src="docs/assets/title_bar.svg" alt="Enterprise RAG Platform: upload documents, ask questions, get answers within your permissions" width="100%"></p>

<div align="center">

[![Status](https://img.shields.io/badge/Status-In%20Development-D98E04?style=for-the-badge&logo=checkmarx&logoColor=white)](#-current-status)
[![Project](https://img.shields.io/badge/Project-Enterprise%20RAG%20Platform-4F8FD9?style=for-the-badge&logo=academia&logoColor=white)](#)
[![Embeddings](https://img.shields.io/badge/Embeddings-BGE--small--en--v1.5-2E9E6B?style=for-the-badge&logo=huggingface&logoColor=white)](https://huggingface.co/BAAI/bge-small-en-v1.5)
[![LLM](https://img.shields.io/badge/LLM-Ollama%20(local)-8E75B2?style=for-the-badge&logo=ollama&logoColor=white)](#-about-this-project)

![Python](https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=flat-square&logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-61DAFB?style=flat-square&logo=react&logoColor=black)
![Vite](https://img.shields.io/badge/Vite-646CFF?style=flat-square&logo=vite&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-4169E1?style=flat-square&logo=postgresql&logoColor=white)
![Qdrant](https://img.shields.io/badge/Qdrant-DC244C?style=flat-square&logo=qdrant&logoColor=white)
![LangGraph](https://img.shields.io/badge/LangGraph-1C3C3C?style=flat-square&logo=langchain&logoColor=white)
![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy-D71F00?style=flat-square&logo=sqlalchemy&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-2496ED?style=flat-square&logo=docker&logoColor=white)

**[🚀 Quick Start](#-quick-start)** · **[🧩 App Guide](#-app-guide)** · **[📊 Current Status](#-current-status)** · **[🧠 Glossary](#-glossary-for-beginners)** · **[📚 Documentation](#-documentation)** · **[❓ FAQ](#-faq)** · **[🔧 Troubleshooting](#-troubleshooting)**

</div>

<p align="center"><img src="docs/assets/stat_cards.svg" alt="The project in four numbers" width="100%"></p>

## 🧭 Start Here

| I want to... | Go to |
|:---|:---|
| Run the platform locally | [🚀 Quick Start](#-quick-start) |
| Understand every page and role | [🧩 App Guide](#-app-guide) |
| See how a question becomes an answer | [🔁 The chat flow](#-the-chat-flow) |
| Know what works and what does not yet | [📊 Current Status](#-current-status) |
| Learn words like *chunk* or *RRF* | [🧠 Glossary](#-glossary-for-beginners) |
| Fix an error message | [🔧 Troubleshooting](#-troubleshooting) |

<p align="center"><img src="docs/assets/divider.svg" alt="" width="100%"></p>

## 🎯 About This Project

> A company's knowledge lives in policies, spreadsheets and PDFs, but not everyone should see everything. The goal is to let people **ask questions in plain language** and get answers **only from the documents they are allowed to read**.

**Enterprise RAG Platform** (internal name *Enterprise AI Knowledge Intelligence Platform*, UI name *KnowledgeAI*) is a full-stack Retrieval-Augmented Generation system. It answers from your documents with a **local LLM** and **trains nothing**.

<div align="center">

| 1️⃣ Upload | 2️⃣ Ask | 3️⃣ Control |
|:---:|:---:|:---:|
| Add **PDF, DOCX, TXT, XLSX or CSV** files. They are split into chunks, embedded and stored in Qdrant | Chat with an **agentic RAG** pipeline that rewrites, routes, retrieves, grades and answers | **Roles, permissions and departments** decide what each person can search. Admin actions are written to an **audit log** |

</div>

### 🧭 How the pieces fit

<p align="center"><img src="docs/assets/architecture.svg" alt="How the Enterprise RAG Platform works" width="100%"></p>

### 🔁 The chat flow

<p align="center"><img src="docs/assets/query_flow.svg" alt="The chat flow in five steps" width="100%"></p>

Each step is a node in a LangGraph graph (`backend/app/agents/`). Conversation memory is saved in a local SQLite file, and each thread is namespaced by the signed-in user (`user-{id}:{thread}`), so one user cannot read another user's history.

<p align="center"><img src="docs/assets/divider.svg" alt="" width="100%"></p>

## 🚀 Quick Start

You need **Python 3.12**, **Node 22**, a **PostgreSQL** database (the setup scripts target [Neon](https://neon.tech), but any PostgreSQL URL works), a running **Qdrant** and a running **Ollama**.

<details open>
<summary><b>Step by step: local development (about 20 minutes)</b></summary>

**1. Start Qdrant and Ollama**
```bash
docker run -d --name qdrant -p 6333:6333 -v qdrant_data:/qdrant/storage qdrant/qdrant
ollama list                      # the app expects the model named in OLLAMA_MODEL
```
The default model is `qwen3.5:4b-32k`. If you use another installed model, set `OLLAMA_MODEL` in `.env` (step 2).

**2. Create the `.env` file** in the project root (it is git-ignored, never commit it)
```env
DATABASE_URL=postgresql+psycopg://USER:PASSWORD@HOST/DBNAME
JWT_SECRET_KEY=a-long-random-secret
JWT_ACCESS_TOKEN_EXPIRE_MINUTES=30

# Optional (defaults shown)
# QDRANT_URL=http://localhost:6333
# QDRANT_API_KEY=
# OLLAMA_BASE_URL=http://127.0.0.1:11434
# OLLAMA_MODEL=qwen3.5:4b-32k
```
`DATABASE_URL` and `JWT_SECRET_KEY` are required: the backend refuses to start without them.

**3. Install the backend**
```bash
cd backend
python -m venv venv
venv\Scripts\activate            # Windows (Mac/Linux: source venv/bin/activate)
pip install -r requirements.txt
```
The first upload or question downloads the embedding model `BAAI/bge-small-en-v1.5` from Hugging Face.

**4. Prepare the database and Qdrant** (run once, from `backend/`)
```bash
python -m app.database.init_db           # creates tables and the 3 roles
python -m scripts.initialize_neon        # permissions, role mapping, 4 departments (asks for the DB URL)
python -m scripts.create_neon_admin      # creates your first admin account
python -c "from app.services.vector_store import create_collection; print(create_collection())"
```

**5. Run the backend**
```bash
uvicorn app.main:app --reload --port 8000
```
Interactive API docs: <http://127.0.0.1:8000/docs>

**6. Run the frontend** (new terminal)
```bash
cd frontend
npm ci
npm run dev                      # http://localhost:5173 (proxies /api to port 8000)
```
Sign in with the admin account from step 4.
</details>

<details>
<summary><b>🐳 Run with Docker Compose</b></summary>

```bash
docker network create eakip_network
docker run -d --name qdrant --network eakip_network -v qdrant_data:/qdrant/storage qdrant/qdrant
docker compose up --build
```

- The compose file defines only the **backend** and the **frontend** (nginx). Qdrant must be reachable as `qdrant` on `eakip_network`, and Ollama must run on the **host** (the backend reaches it through `host.docker.internal:11434`).
- Database and JWT settings come from `.env.docker`. Uploaded files, processed JSON and chat memory persist in `backend/app/storage/`. The embedding model is cached in the `eakip_model_cache` volume.
- Open <http://127.0.0.1:8080>. nginx serves the UI and proxies `/api/` to the backend.
- Run the one-time setup inside the container:

```bash
docker exec -it eakip_backend python -m app.database.init_db
docker exec -it eakip_backend python -m scripts.initialize_neon
docker exec -it eakip_backend python -m scripts.create_neon_admin
docker exec -it eakip_backend python -c "from app.services.vector_store import create_collection; print(create_collection())"
```
</details>

<details>
<summary><b>✅ How do I know it works?</b></summary>

- <http://127.0.0.1:8000/api/v1/health> returns `{"status": "healthy", ...}`.
- The app opens on a sign-in page, and after signing in the top bar shows **Backend connected**.
- **Administration → Overview** shows the health of the database, Qdrant, Ollama and storage. All four should say `ok`.
- Upload a small `.txt` file under **Documents**, then ask about it in **AI Knowledge Chat**. The answer should come from your file and list its sources.
</details>

<p align="center"><img src="docs/assets/divider.svg" alt="" width="100%"></p>

## 🧩 App Guide

```mermaid
flowchart TD
  A([I sign in]) --> B{What do I want to do?}
  B -->|Ask a question| C[AI Knowledge Chat]
  B -->|Add or remove files| D[Documents]
  B -->|Manage accounts| E[User Management]
  B -->|Settings, roles, logs| F[Administration]
  B -->|Need help| G[Help Center]
  D --> C
```

### 🔑 Roles and permissions

New accounts are created as **employee** with no department. An administrator assigns the role and department in **User Management**. The default mapping is seeded by `backend/scripts/initialize_neon.py` and can be changed in **Administration → Roles & Permissions**.

| Permission | admin | manager | employee |
|:---|:---:|:---:|:---:|
| `chat:use` | ✅ | ✅ | ✅ |
| `document:read` | ✅ | ✅ | ✅ |
| `document:upload` | ✅ | ✅ | ❌ |
| `document:delete` | ✅ | ✅ | ❌ |
| `user:manage` | ✅ | ❌ | ❌ |
| `role:manage` | ✅ | ❌ | ❌ |
| `department:manage` | ✅ | ❌ | ❌ |
| `audit:read` | ✅ | ❌ | ❌ |

### 🛡️ Who can see which document

| Document access | Who can search and read it |
|:---|:---|
| **Company-wide** (`company`) | Every signed-in user with `document:read` / `chat:use` |
| **Department** (`department`) | Users in that department, and admins |
| **No access value** (older records) | Admins only. The list shows these as `legacy_restricted` |

Only admins can choose the scope on upload. Everyone else uploads into their **own department** automatically.

### 🗂️ The pages

The sidebar shows only the pages your permissions allow.

| Page | What you do there |
|:---|:---|
| **Dashboard** | See your access summary, quick actions and backend connectivity |
| **AI Knowledge Chat** | Ask questions (up to 2,000 characters). Each answer shows its route, the number of relevant chunks and retrieval attempts, and a **View sources** list. **New conversation** starts a fresh memory thread |
| **Documents** | Upload (PDF, DOCX, TXT, XLSX, CSV, max 10 MB), browse the documents you may see, delete if permitted. Admins pick company-wide or a department |
| **User Management** | Search users, change role, department or active status, and reset a password (minimum 12 characters) |
| **Administration** | Admin only. Tabs: **Overview** (counts and service health), **Users**, **Departments**, **Roles & Permissions**, **Documents**, **Audit Logs** |
| **Help Center** | Guides, administrator contacts and an issue form (login, permissions, documents, chat, other) |

<details>
<summary><b>🎓 A 5-minute tour for beginners</b></summary>

1. Sign in as the admin you created.
2. Open **Documents** and upload `datasets/company_policy.txt` as **Company-wide**.
3. Open **AI Knowledge Chat** and ask *"How many days can employees work from home?"*.
4. Open **View sources** under the answer to see which chunk was used.
5. Open **Administration → Audit Logs** to see what was recorded.
6. In **User Management**, create a second account in another department and compare what it can see.
</details>

<p align="center"><img src="docs/assets/divider.svg" alt="" width="100%"></p>

## 📍 Full Project Journey

<p align="center"><img src="docs/assets/journey.svg" alt="The twelve phases" width="100%"></p>

<div align="center">

| Phase | Focus | Key Output |
|:---:|:---|:---|
| 🚀 **1** | Environment and foundation | FastAPI app, health endpoint, React (Vite) app |
| 📄 **2** | Document ingestion | PDF, DOCX, TXT, XLSX and CSV extraction (`document_loader.py`) |
| ✂️ **3** | Chunking and embeddings | 500-character chunks, 100 overlap, `bge-small-en-v1.5` vectors |
| 🗄️ **4** | Vector database | Qdrant collection `enterprise_documents`, cosine similarity |
| 💬 **5** | Basic RAG | Prompt builder, Ollama client, grounded-answer prompt |
| 🔎 **6** | Advanced RAG | BM25 + vector hybrid search with RRF, query rewriting, context compressor |
| 🤖 **7** | Agentic RAG | LangGraph routing graph and corrective RAG graph with SQLite memory |
| 🔐 **8** | PostgreSQL and authentication | Users, roles, permissions, Argon2id hashing, JWT |
| 🛡️ **9** | Enterprise security | Department filters in Qdrant, document access scopes, audit logs |
| 🖥️ **10** | React frontend | Chat, documents, user management, administration, help center |
| 🧪 **11** | Testing and evaluation | pytest suites, retrieval metrics (precision@k, recall@k, reciprocal rank) |
| 🐳 **12** | Docker and deployment | Backend and frontend Dockerfiles, nginx proxy, `docker-compose.yml` |

</div>

<p align="center"><img src="docs/assets/divider.svg" alt="" width="100%"></p>

## 📊 Current Status

> [!NOTE]
> Retrieval and answer quality have **not been benchmarked yet**. The metric functions exist in `backend/app/evaluation/metrics.py`, but no RAGAS run or benchmark results are stored in this repository, so none are reported here.

### What was checked

| Check | Result |
|:---|:---:|
| Frontend `npm ci` and `npm run build` | ✅ Builds |
| Frontend lint (`oxlint`) | ✅ 0 errors, 6 warnings |
| Backend Python files compile | ✅ Yes |
| Backend started against PostgreSQL, Qdrant and Ollama | ⏳ Not run in this review |
| Backend `pytest` suite | ⚠️ See below |

### Known limitations

<details>
<summary><b>⚠️ Backend and frontend/tests are not fully in sync</b></summary>
<br>

| Area | What is happening |
|:---|:---|
| **Change a document's access** | The Documents page calls `PATCH /api/v1/documents/{id}/access`, but the backend has no such endpoint yet |
| **Help Center API** | `backend/app/api/support.py` exists but is **not registered** in `main.py`, so `/api/v1/support/*` returns 404 |
| **Chat source details** | The UI can show file name and access label per source, but the API returns only document ID, chunk ID and scores |
| **Tests** | `backend/tests/conftest.py` imports `ensure_default_permissions` from `app.database.init_db`, which does not exist yet, so the pytest suite stops at import. The tests also expect an `ALLOWED_EMAIL_DOMAINS` registration limit and a `SKIP_STARTUP_TASKS` flag that are not implemented |
| **Access field name** | `scripts/migrate_document_access.py` writes `access_level`, while uploads and Qdrant use `access_scope` |
| **Qdrant collection** | It is **not created automatically**. Run `create_collection()` once (see Quick Start) |
| **Permissions** | They are **not seeded automatically** at startup. Run `scripts.initialize_neon` once, or every request returns 403 |
</details>

<details>
<summary><b>⚙️ Design limits worth knowing</b></summary>
<br>

| Topic | Detail |
|:---|:---|
| Hybrid search | BM25 is rebuilt on every question from all chunks the user may access, so it slows down as the collection grows |
| Relevance grading | One LLM call per retrieved chunk |
| Answer length | `num_predict` is 256 tokens, so long answers can be cut off |
| Employees without a department | Can use general questions, but document search returns a 403 until a department is assigned |
| Document list and metadata | Read from JSON files in `backend/app/storage/processed/`, not from PostgreSQL |
</details>

<p align="center"><img src="docs/assets/divider.svg" alt="" width="100%"></p>

## 🔬 Key Design Decisions

<table>
<tr>
<td width="50%" valign="top">

### 🔐 Security Lives Inside the Query
The department filter is built once (`build_department_filter`) and applied **inside Qdrant** for both the vector search and the scroll that feeds BM25. Chunks a user may not read are never retrieved, so they can never reach the LLM prompt.

</td>
<td width="50%" valign="top">

### 🔀 Meaning Plus Keywords
Vector search finds similar meaning, and BM25 finds exact words. Their ranked lists are merged with **Reciprocal Rank Fusion** (`k = 60`). A chunk must also reach a vector score of **0.65**, which keeps keyword-only noise out.

</td>
</tr>
<tr>
<td width="50%" valign="top">

### ♻️ Corrective, Not Blind
Every retrieved chunk is graded by the LLM. If none is relevant, the query is rewritten (with validation against placeholders and repeats) and retrieval runs **once more**. After two attempts the app says *"I could not find this information in the available documents."* rather than guessing.

</td>
<td width="50%" valign="top">

### 🧯 Deletes That Can Roll Back
A delete first **moves** the files into `.deletion_pending/`, then removes the document's vectors from Qdrant. If Qdrant fails, the files are restored. Only after Qdrant succeeds are the staged files removed.

</td>
</tr>
</table>


<p align="center"><img src="docs/assets/divider.svg" alt="" width="100%"></p>

## 🏆 Which Component for Which Job

<div align="center">

| Component | Good for | Watch out for |
|:---|:---|:---|
| **Query router** | Sending general questions away from the document store | Falls back to `document_search` if the LLM answer is not an exact category |
| **Follow-up rewriter** | Turning *"and for managers?"* into a standalone question | Uses only the last 6 messages |
| **Hybrid search** | Finding both paraphrases and exact terms | BM25 is rebuilt per question |
| **Relevance grader** | Filtering out look-alike but unrelated chunks | One LLM call per chunk |
| **Corrective retry** | Recovering from a poor first search | Limited to 2 attempts |
| **Role and department checks** | Keeping answers inside a person's access | Documents without an access value are admin-only |

</div>

*The basic pipeline in `services/rag.py` (with the context compressor) is kept in the code base but the chat API uses the LangGraph graphs instead.*

<p align="center"><img src="docs/assets/divider.svg" alt="" width="100%"></p>

## 🧠 Glossary for Beginners

| Word | Plain meaning |
|:---|:---|
| **RAG** | Retrieval-Augmented Generation: find relevant text first, then let the LLM answer from it |
| **Chunk** | A small piece of a document (here about 500 characters) that is searched on its own |
| **Embedding** | A list of numbers (384 here) that captures the meaning of a text |
| **Vector database** | A database (Qdrant) that finds the embeddings closest to a question |
| **Cosine similarity** | A score for how close two meanings are, from 0 to 1 |
| **BM25** | A keyword-matching score that rewards rare words found in a chunk |
| **Hybrid search** | Vector search and BM25 used together |
| **RRF** | Reciprocal Rank Fusion: merges two ranked lists by position, not by raw score |
| **LangGraph** | A library that runs the steps of an AI workflow as a graph of nodes |
| **Corrective RAG** | Checking retrieved text and searching again when it is not useful |
| **Ollama** | A tool that runs LLMs on your own machine |
| **JWT** | A signed token the browser sends to prove who you are |
| **RBAC** | Role-based access control: permissions come from your role |
| **Argon2id** | The algorithm used to store passwords as one-way hashes |
| **Audit log** | A record of who did what and when |

<p align="center"><img src="docs/assets/divider.svg" alt="" width="100%"></p>

## 📚 Documentation

| Doc | Phase | What is inside |
|:---|:---:|:---|
| [Implementation roadmap](12-phase%20implementation%20roadmap.txt) | 1-12 | The 12 phases of the project |
| [Interactive API docs](http://127.0.0.1:8000/docs) | 1-10 | Swagger UI of the running backend (local only) |
| [Backend dependencies](backend/requirements.txt) | 1-9 | Pinned Python packages |
| [Compose file](docker-compose.yml) | 12 | Services, volumes, environment and network |
| [nginx config](frontend/nginx.conf) | 12 | `/api` proxy, 300 s timeouts, 12 MB upload limit |
| [Setup scripts](backend/scripts) | 8-9 | Seeding, admin creation, access migration |
| [Frontend README](frontend/README.md) | 10 | Notes on the Vite and React template |

<p align="center"><img src="docs/assets/divider.svg" alt="" width="100%"></p>

## 📂 Project Structure

```text
Enterprise-RAG-Platform/
├── README.md                       this file (pictures load from docs/assets/)
├── backend/
│   ├── app/
│   │   ├── main.py                 FastAPI app, routers, CORS, startup
│   │   ├── api/                    auth, chat, documents, users, admin, support, dependencies
│   │   ├── agents/                 basic_graph, corrective_rag_graph, routing_graph (LangGraph)
│   │   ├── services/               loader, chunking, embedding, vector_store, llm, security, audit ...
│   │   ├── models/                 User, Role, Permission, Department, AuditLog
│   │   ├── schemas/                request and response models
│   │   ├── database/               engine, session, create tables and default roles
│   │   ├── evaluation/             precision@k, recall@k, reciprocal rank
│   │   └── storage/                uploads, processed JSON, chat memory (git-ignored)
│   ├── scripts/                    seed data, create admin, migrate access, permission checks
│   ├── tests/                      pytest suites
│   ├── Dockerfile
│   ├── pytest.ini
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── App.jsx                 shell, navigation, permission-based menu
│   │   ├── components/             Auth, Chat, Documents, Users, Admin, Help pages
│   │   └── services/api.js         API client (JWT in localStorage)
│   ├── Dockerfile
│   ├── nginx.conf
│   └── vite.config.js              dev proxy: /api -> http://127.0.0.1:8000
├── scripts/                        44 manual test, demo and setup scripts from the build phases
├── datasets/                       sample policy text, CSV, DOCX, PDF and XLSX files
├── docs/
│   ├── make_assets.py              redraws every picture below (python docs/make_assets.py)
│   └── assets/                     all README pictures live in this one folder
│       ├── title_bar.svg           animated top banner
│       ├── stat_cards.svg          the project in four numbers
│       ├── divider.svg             dotted line between sections
│       ├── architecture.svg        how the pieces fit
│       ├── query_flow.svg          the five-step chat flow
│       └── journey.svg             the twelve phases
├── docker-compose.yml
├── .env                            local secrets (never commit)
├── .env.docker                     Docker secrets (never commit)
└── 12-phase implementation roadmap.txt
```


<p align="center"><img src="docs/assets/divider.svg" alt="" width="100%"></p>

## 🧰 Command Cheat Sheet

| I want to... | Command |
|:---|:---|
| Install backend packages | `cd backend && pip install -r requirements.txt` |
| Create tables and default roles | `python -m app.database.init_db` |
| Seed permissions and departments | `python -m scripts.initialize_neon` |
| Create the first admin | `python -m scripts.create_neon_admin` |
| Reset an admin password | `python -m scripts.reset_neon_admin_password` |
| Create the Qdrant collection | `python -c "from app.services.vector_store import create_collection; print(create_collection())"` |
| Start the backend | `uvicorn app.main:app --reload --port 8000` |
| Install frontend packages | `cd frontend && npm ci` |
| Start the frontend | `npm run dev` |
| Build the frontend | `npm run build` |
| Lint the frontend | `npm run lint` |
| Run backend tests | `cd backend && pytest` (see [Known limitations](#-current-status)) |
| Start everything in Docker | `docker compose up --build` |
| Redraw the README pictures | `python docs/make_assets.py` |

<details>
<summary><b>📦 Requirements and tools used</b></summary>
<br>

```
fastapi==0.168.1            uvicorn==0.57.0             SQLAlchemy==2.1.10
psycopg[binary]==3.3.10     python-dotenv==1.2.4        PyJWT==2.15.1
argon2-cffi==25.1.0         email-validator==2.4.0      python-multipart==0.0.34
langchain-text-splitters==1.2.0                         langgraph==1.3.4
langgraph-checkpoint-sqlite==3.2.0                      sentence-transformers==6.3.0
qdrant-client==1.20.1       rank-bm25==0.2.2            requests==2.34.2
PyMuPDF==2.2                python-docx==1.2.0          openpyxl==3.1.5
sympy==1.14.0
```

| Tool | Used For |
|:---|:---|
| Python 3.12 / FastAPI / Uvicorn | Backend API |
| SQLAlchemy + PostgreSQL (`psycopg`) | Users, roles, permissions, departments, audit logs |
| PyJWT + Argon2id | Access tokens and password hashing |
| PyMuPDF, python-docx, openpyxl | Reading PDF, DOCX and XLSX files |
| LangChain text splitters | `RecursiveCharacterTextSplitter` for chunking |
| sentence-transformers | Local embeddings with `BAAI/bge-small-en-v1.5` |
| Qdrant + rank-bm25 | Vector search and keyword search |
| LangGraph (+ SQLite checkpointer) | Routing, corrective RAG and conversation memory |
| Ollama | Local LLM served over HTTP |
| React 19, Vite, lucide-react, react-markdown, remark-gfm | Frontend |
| nginx, Docker, Docker Compose | Serving and deployment |

The Docker image installs CPU-only PyTorch (`torch==2.15.0`) before the other packages.
</details>

<details>
<summary><b>📚 Models and sample data</b></summary>
<br>

| Item | Detail |
|:---|:---|
| **Embedding model** | `BAAI/bge-small-en-v1.5`, 384 dimensions, normalised vectors |
| **Vector index** | Qdrant collection `enterprise_documents`, cosine distance |
| **Chunking** | `RecursiveCharacterTextSplitter`, size 500, overlap 100 |
| **LLM** | Any model served by Ollama. Default `qwen3.5:4b-32k`. Temperature 0.2, up to 256 output tokens, 180 s timeout |
| **Search settings** | Vector threshold 0.65, RRF constant 60, candidates = max(limit × 3, 10), default 5 results (1 to 10) |
| **Upload limits** | 10 MB per file, formats `.pdf` `.docx` `.txt` `.xlsx` `.csv` |
| **Sample data** | `datasets/` holds a short work-from-home policy and small test files in each supported format |

No documents are sent to an external AI service: embeddings and answers are produced locally.
</details>

<details>
<summary><b>🔌 API endpoints</b></summary>
<br>

| Method and path | Needs | Purpose |
|:---|:---|:---|
| `GET /api/v1/health` | none | Health check |
| `POST /api/v1/auth/register` | none | Create an employee account |
| `POST /api/v1/auth/login` | none | Get a JWT access token |
| `GET /api/v1/auth/me` | sign-in | Profile, role, permissions, department |
| `POST /api/v1/chat/ask` | `chat:use` | Ask a question (`question`, `limit`, `thread_id`) |
| `GET /api/v1/documents/` | `document:read` | List documents you may see |
| `POST /api/v1/documents/upload` | `document:upload` | Upload, chunk, embed and store |
| `DELETE /api/v1/documents/{id}` | `document:delete` | Delete a document and its vectors |
| `GET /api/v1/users/`, `/options`, `/{id}` | `user:manage` + admin | List and read users |
| `PATCH /api/v1/users/{id}` | `user:manage` + admin | Change role, department or status |
| `POST /api/v1/users/{id}/reset-password` | `user:manage` + admin | Set a new password |
| `GET /api/v1/admin/overview` | admin | Counts and service health |
| `GET/POST/PATCH/DELETE /api/v1/admin/departments` | admin | Manage departments |
| `GET /api/v1/admin/roles`, `PUT /roles/{id}/permissions` | admin | Manage role permissions |
| `GET /api/v1/admin/audit-logs` | admin | Search and page audit events |
| `GET /api/v1/support/contacts`, `POST /report` | sign-in | Help Center (code exists, router not yet registered) |
</details>

<details>
<summary><b>🗒️ Roadmap map (where to find each phase in the code)</b></summary>
<br>

| Phase | Where |
|:---|:---|
| 1 Foundation | `backend/app/main.py`, `frontend/` |
| 2 Ingestion | `backend/app/services/document_loader.py` |
| 3 Chunking and embeddings | `services/chunking.py`, `services/embedding.py` |
| 4 Vector database | `services/vector_store.py` |
| 5 Basic RAG | `services/rag.py`, `prompt_builder.py`, `llm.py` |
| 6 Advanced RAG | `search_hybrid_chunks()`, `query_rewriter.py`, `context_compressor.py` |
| 7 Agentic RAG | `backend/app/agents/` |
| 8 Authentication | `models/`, `services/auth_service.py`, `services/security.py`, `api/auth.py` |
| 9 Enterprise security | `services/access.py`, `services/audit.py`, `api/dependencies.py`, `api/admin.py` |
| 10 Frontend | `frontend/src/` |
| 11 Testing | `backend/tests/`, `backend/app/evaluation/metrics.py`, `scripts/test_*.py` |
| 12 Deployment | `docker-compose.yml`, both `Dockerfile`s, `frontend/nginx.conf` |
</details>

<p align="center"><img src="docs/assets/divider.svg" alt="" width="100%"></p>

## ❓ FAQ

<details>
<summary><b>Do my documents leave my machine?</b></summary>

No. Text extraction, embeddings (sentence-transformers) and answers (Ollama) all run locally. The only external download is the embedding model from Hugging Face on first use. PostgreSQL may be hosted (for example on Neon), and then user and audit data live there.
</details>

<details>
<summary><b>Which file types can I upload?</b></summary>

PDF, DOCX, TXT, XLSX and CSV, up to 10 MB each. There is no OCR step, so a scanned PDF without a text layer gives no usable text to search.
</details>

<details>
<summary><b>Why does my employee account say it cannot find anything?</b></summary>

Employees see company-wide documents and documents in their own department. Ask an administrator to assign a department in **User Management**, and check that the document's access scope allows you to see it.
</details>

<details>
<summary><b>How do I use a different Ollama model?</b></summary>

Set `OLLAMA_MODEL` in `.env` (or in `docker-compose.yml` for Docker) to a model shown by `ollama list`, then restart the backend. **Administration → Overview** reports whether the model is installed.
</details>

<details>
<summary><b>How do I use a different embedding model?</b></summary>

Change `MODEL_NAME` in `backend/app/services/embedding.py`. The Qdrant collection is fixed at 384 dimensions (`VECTOR_SIZE` in `vector_store.py`), so a model with another size needs a new collection and every document must be uploaded again.
</details>

<details>
<summary><b>Where is my data stored?</b></summary>

Accounts, roles, departments and audit logs are in PostgreSQL. Vectors are in Qdrant. Original files, processed JSON (including chunks and embeddings) and the chat memory database are in `backend/app/storage/`, which `.gitignore` keeps out of Git.
</details>

<details>
<summary><b>Where are the secrets kept?</b></summary>

Only in `.env` and `.env.docker`, both ignored by Git. If either file was ever shared or committed, rotate the database credentials and `JWT_SECRET_KEY`.
</details>


<p align="center"><img src="docs/assets/divider.svg" alt="" width="100%"></p>

## 🔧 Troubleshooting

<details>
<summary><b>The backend stops with "DATABASE_URL is not configured" or "JWT_SECRET_KEY is missing"</b></summary>

Create the `.env` file in the project root with both values (see Quick Start, step 2) and start the backend again.
</details>

<details>
<summary><b>Every request returns "Permission denied: chat:use is required" (or another permission)</b></summary>

The permission tables are empty. Run `python -m scripts.initialize_neon` once. Admins can then adjust role permissions in **Administration → Roles & Permissions**.
</details>

<details>
<summary><b>Upload fails with a Qdrant error</b></summary>

The collection does not exist yet. Run the `create_collection()` command from Quick Start, and make sure Qdrant is reachable at `QDRANT_URL` (default `http://localhost:6333`).
</details>

<details>
<summary><b>503 "Could not connect to Ollama"</b></summary>

Start Ollama and confirm the model in `OLLAMA_MODEL` is installed. In Docker, the backend uses `host.docker.internal:11434`, so Ollama on the host must accept connections from containers (it may need to listen on `0.0.0.0` instead of only `127.0.0.1`).
</details>

<details>
<summary><b>504 Gateway Timeout or 413 Request Entity Too Large in Docker</b></summary>

`frontend/nginx.conf` already allows 300 s for `/api/` and 12 MB uploads. If you still see these, rebuild the frontend image (`docker compose up --build`) so the current config is used.
</details>

<details>
<summary><b><code>docker compose up</code> says the network <code>eakip_network</code> was not found</b></summary>

The network is declared as external. Create it once with `docker network create eakip_network`.
</details>

<details>
<summary><b>"I could not find this information in the available documents"</b></summary>

No chunk passed the vector threshold (0.65) and the relevance check after two attempts. Try wording closer to the document, confirm the document was uploaded, and confirm you have access to it.
</details>

<details>
<summary><b>The Help Center report or the "change access" dropdown shows an error</b></summary>

These parts of the UI call endpoints that the backend does not provide yet. See [Known limitations](#-current-status).
</details>

<p align="center"><img src="docs/assets/divider.svg" alt="" width="100%"></p>

## 👤 Author

<div align="center">

### **Ayush Isamaliya**
*Generative AI · RAG · Python · FastAPI · React*

[![GitHub](https://img.shields.io/badge/GitHuB-181717?style=for-the-badge&logo=github&logoColor=white)](https://github.com/isamaliya16/)
[![LinkedIn](https://img.shields.io/badge/LinkedIn-0A66C2?style=for-the-badge&logo=linkedin&logoColor=white)](https://www.linkedin.com/in/ayush-isamaliya-686533312/)

</div>

<div align="center"><sub>Made with ❤️ | Enterprise RAG Platform: Documents, Hybrid Search, Agentic RAG and Access Control</sub></div>
