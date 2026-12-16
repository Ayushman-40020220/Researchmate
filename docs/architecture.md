# ResearchMate architecture

## System overview

React/Vite calls a FastAPI REST service using JSON and bearer JWT authentication. FastAPI owns access control and business logic. PostgreSQL stores normalized metadata; PDFs are stored locally in development and in persistent object storage in deployment. PDF extraction creates page-aware chunks. Sentence Transformer embeddings feed a rebuildable FAISS index. Search retrieves evidence chunks for an optional LLM; without a configured provider, the app returns an explicit local-mode response.

```mermaid
flowchart LR
  U[Researcher] --> FE[React and Vite]
  FE -->|REST and JWT| API[FastAPI]
  API --> AUTH[Authentication and ownership checks]
  API --> DB[(PostgreSQL)]
  API --> STORE[PDF object storage]
  STORE --> PDF[PyMuPDF extraction and chunking]
  PDF --> DB
  PDF --> EMB[Sentence Transformer]
  EMB --> IDX[FAISS index]
  API --> IDX
  IDX -->|Evidence and page references| API
  API --> LLM[Optional LLM provider]
  API --> FE
```

## Entity relationships

```mermaid
erDiagram
 USERS ||--o{ PAPERS : owns
 USERS ||--o{ COLLECTIONS : owns
 USERS ||--o{ COMPARISONS : saves
 USERS ||--o{ CITATIONS : owns
 PAPERS ||--o{ PAPER_CATEGORIES : classified_by
 CATEGORIES ||--o{ PAPER_CATEGORIES : includes
 PAPERS ||--o{ PAPER_CHUNKS : split_into
 PAPER_CHUNKS ||--o| EMBEDDINGS : embedded_as
 PAPERS ||--o{ PAPER_REFERENCES : cites
 COLLECTIONS ||--o{ COLLECTION_PAPERS : includes
 PAPERS ||--o{ COLLECTION_PAPERS : grouped_in
 PAPERS ||--o{ CITATIONS : cited_as
 USERS { uuid id PK; string email UK; string password_hash; string full_name; datetime created_at; datetime updated_at }
 PAPERS { uuid id PK; uuid user_id FK; string title; json authors; text abstract; int publication_year; string venue; json keywords; string file_key; string extraction_status }
 CATEGORIES { uuid id PK; string name UK }
 PAPER_CATEGORIES { uuid paper_id PK,FK; uuid category_id PK,FK; boolean is_manual }
 PAPER_CHUNKS { uuid id PK; uuid paper_id FK; int chunk_index; int page_start; int page_end; text content }
 EMBEDDINGS { uuid chunk_id PK,FK; json vector_data; string model_name }
 PAPER_REFERENCES { uuid id PK; uuid paper_id FK; text reference_text }
 COLLECTIONS { uuid id PK; uuid user_id FK; string name }
 COLLECTION_PAPERS { uuid collection_id PK,FK; uuid paper_id PK,FK }
 COMPARISONS { uuid id PK; uuid user_id FK; json paper_ids; json result_json }
 CITATIONS { uuid id PK; uuid user_id FK; uuid paper_id FK; string style; text citation_text }
```

## Planned API surface

All personal resources require JWT authentication and ownership checks.

| Module | Endpoints |
|---|---|
| Health | `GET /api/health` |
| Auth/profile | `POST /api/auth/register`, `POST /api/auth/login`, `GET /api/auth/me`, `PATCH /api/auth/me` |
| Papers | `GET /api/papers`, `POST /api/papers`, `GET /api/papers/{id}`, `PATCH /api/papers/{id}`, `DELETE /api/papers/{id}`, `GET /api/papers/{id}/download` |
| Categories | `GET /api/categories` |
| Collections | `GET/POST /api/collections`, `PATCH/DELETE /api/collections/{id}`, `PUT/DELETE /api/collections/{id}/papers/{paper_id}` |
| Search and assistant | `POST /api/search/semantic`, `POST /api/assistant/chat` |
| Comparison | `POST /api/comparisons`, `GET /api/comparisons`, `GET /api/comparisons/{id}`, `GET /api/comparisons/{id}/export` |
| Literature review | `POST /api/literature-review`, `POST /api/literature-review/export` |
| References/citations | `GET/POST /api/papers/{id}/references`, `PATCH/DELETE /api/references/{id}`, `GET /api/citations`, `POST /api/citations/export` |

Implemented routes also include `GET/POST /api/categories`, paper-category assignment, collection CRUD and paper membership, comparison history and CSV export, and `PATCH /api/auth/me`. Category names are private to their owner. The optional embedding module stores vectors in PostgreSQL and constructs a FAISS inner-product index for each query; the default installation keeps the lexical fallback.

## Delivery status

1. Backend foundation, schema, migrations, and health check: implemented.
2. Authentication, JWT, profile updates, and ownership enforcement: implemented.
3. Frontend routing, auth forms, shared navigation, and API client: implemented.
4. Upload, PDF extraction, library, metadata editing API, and download: implemented. OCR and full metadata correction UI remain future enhancements.
5. Personal categories and collections: implemented.
6. Chunking, optional embeddings/FAISS search, lexical fallback, and evidence display: implemented when optional packages are installed.
7. Evidence-passage assistant and heuristic paper comparisons: implemented. LLM synthesis is not included.
8. Literature review tables, references, citation generation, and CSV exports: implemented with metadata/heuristic evidence limits.
9. Live dashboard and responsive workspace: implemented.
10. Deployment instructions: documented. Actual hosting, secrets, and persistent storage provisioning must be configured in the user's provider accounts.
