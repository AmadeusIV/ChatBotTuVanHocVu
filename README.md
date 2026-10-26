# ChatBotTuVanHocVu — Trợ lý tư vấn học vụ VLU

Chatbot tư vấn học vụ tiếng Việt cho **chương trình Kỹ thuật phần mềm, khóa K30**,
thuộc **Khoa Kỹ thuật Cơ điện và Máy tính, Trường Đại học Văn Lang**.
Dự án kết hợp **React, FastAPI, LangChain và Retrieval-Augmented Generation (RAG)**
để trả lời từ tài liệu học vụ và dữ liệu có cấu trúc, kèm nguồn để người dùng đối chiếu.

Đây là đồ án Software Engineering: ưu tiên tính đúng đắn, khả năng kiểm thử,
giải thích và bảo trì. MVP chạy local, **không bao phủ toàn trường**, không thay thế
xác nhận chính thức từ đơn vị phụ trách học vụ.

## Mục lục

- [Tính năng và phạm vi](#tính-năng-và-phạm-vi)
- [Công nghệ](#công-nghệ)
- [Kiến trúc](#kiến-trúc)
- [Cấu trúc repository](#cấu-trúc-repository)
- [Cài đặt và chạy local](#cài-đặt-và-chạy-local)
- [Dữ liệu và tạo vector index](#dữ-liệu-và-tạo-vector-index)
- [Cấu hình](#cấu-hình)
- [API](#api)
- [Kiểm thử và đánh giá](#kiểm-thử-và-đánh-giá)
- [Tiến độ và tài liệu](#tiến-độ-và-tài-liệu)
- [Giới hạn và bảo mật](#giới-hạn-và-bảo-mật)
- [Xử lý sự cố](#xử-lý-sự-cố)

## Tính năng và phạm vi

- Tra cứu curriculum K30: mã/tên môn, học kỳ, tín chỉ, loại học phần,
  học phần tiên quyết/học trước và thông tin tự chọn.
- Quy đổi điểm từ CSV; hiển thị cảnh báo nếu nguồn chưa xác minh độc lập.
- Hỏi đáp quy chế, tín chỉ, đăng ký học phần, GPA, học lại/cải thiện điểm,
  điều kiện tốt nghiệp **khi tài liệu hiện có cung cấp đủ bằng chứng**.
- Đọc PDF có text, DOCX, TXT; làm sạch Unicode tiếng Việt, chunking cấu hình,
  bảo toàn metadata nguồn/trang/section khi có.
- Embedding local với Ollama; lưu và truy vấn vector bằng **ChromaDB**.
- Tạo câu trả lời RAG với Ollama hoặc Gemini được chọn bằng cấu hình;
  không tự động chuyển provider.
- API stateless; React hiển thị nguồn, loading, lỗi an toàn và hủy chờ.
  Enter gửi, Shift+Enter xuống dòng; ví dụ điền câu hỏi vào composer.

Không có authentication, persistent history, OCR, admin/upload UI, WebSocket,
PostgreSQL, agents, hybrid search hay reranking trong MVP.

**Chất lượng nguồn:** manifest hiện là `partially_verified`. Một số tài liệu
được tổng hợp từ website chính thức, không phải bản văn gốc; bảng quy đổi điểm
có provenance `unverified`. Citation đúng không đồng nghĩa nguồn đã được
xác minh hoàn toàn. Thông tin thiếu ngày hiệu lực/version không được tự suy đoán.

## Công nghệ

| Thành phần | Công nghệ hiện tại |
| --- | --- |
| Frontend | React/React DOM 19.3.0, Vite 8.3.2, JSX, CSS thuần |
| Backend | Python 3.11+, FastAPI, Pydantic Settings, Uvicorn |
| Generation local mặc định | Ollama — `qwen3:4b` |
| Generation tùy chọn | Gemini Developer API — `gemini-3.1-flash-lite` |
| Embedding | Ollama — `qwen3-embedding:0.6b` |
| Vector database | ChromaDB persistent local, cosine similarity |
| Prompt/generation integration | LangChain |
| Document parsing | pypdf, python-docx; TXT UTF-8 |
| Dữ liệu structured | Curriculum và bảng quy đổi điểm CSV |
| Kiểm thử | pytest; Node built-in test runner với fetch mock |

Môi trường demo mục tiêu: Windows, RAM 16 GB, RTX 3060 6 GB VRAM.
Tốc độ và mức offload phụ thuộc model/runtime; không cam kết mọi model nằm
hoàn toàn trong VRAM. Qwen3 8B là model so sánh tùy chọn, không phải mặc định.

## Kiến trúc

Backend là modular monolith; browser chỉ gọi FastAPI.

```text
React → POST /api/chat → ChatApplicationService → AcademicAdvisorService
                                                   ↓
                                            Deterministic router
                           ┌───────────────────────┼───────────────────┐
                           ↓                       ↓                   ↓
                    Curriculum / grading      RAG regulation        UNKNOWN
                      CSV → deterministic     Local retrieval       Safe refusal
                           answer                  ↓
                                           Ollama embedding → Chroma
                                                   ↓
                                      Evidence sufficiency → prompt
                                                   ↓
                                      Ollama hoặc Gemini generation
                                                   ↓
                                       Validation → answer + sources
```

Structured lookup không gọi LLM hoặc vector search. Nhánh RAG lấy kiến thức
từ retrieved evidence, không bổ sung chính sách bằng trí nhớ model.
Thiếu bằng chứng hoặc output không hợp lệ được xử lý bằng safe refusal/lỗi an toàn.

```text
Manifest + PDF/DOCX/TXT
  → validation → extraction → cleaning → chunking + metadata
  → Ollama embeddings → deterministic indexing → ChromaDB

Curriculum / grading CSV → typed validation → structured lookup
                          (không embedding vào Chroma)
```

## Cấu trúc repository

```text
ChatBotTuVanHocVu/
├── README.md
├── .env.example
├── requirements.txt
├── pytest.ini
├── backend/
│   ├── app/
│   │   ├── api/                 # Routes, dependencies, safe HTTP errors
│   │   ├── core/                # Settings và logging
│   │   ├── schemas/             # Public API schemas
│   │   ├── services/
│   │   │   ├── document/        # Parser, cleaner, chunker, manifest
│   │   │   ├── embedding/       # Ollama embeddings
│   │   │   ├── indexing/        # Deterministic re-index
│   │   │   ├── vector_store/    # ChromaDB
│   │   │   ├── retrieval/       # Similarity search
│   │   │   ├── curriculum/     # Structured academic data
│   │   │   ├── grading/
│   │   │   ├── routing/
│   │   │   ├── structured/
│   │   │   ├── advisor/        # Evidence, prompts, providers, validation
│   │   │   └── evaluation/
│   │   └── main.py
│   └── tests/
├── frontend/
│   ├── src/
│   │   ├── api/
│   │   ├── components/
│   │   └── pages/
│   ├── tests/
│   └── package.json
├── data/
│   ├── manifests/
│   ├── raw/                   # Tài liệu nguồn local
│   ├── processed/             # Generated data
│   ├── vector_store/          # Chroma local
│   └── evaluation/            # Questions + selected result artifacts
├── scripts/                   # Dataset validation và evaluation
└── docs/
```

## Cài đặt và chạy local

### 1. Chuẩn bị

Cần Python 3.11+, Git, Ollama và Node.js tương thích Vite
(Node 20.x từ 20.19, hoặc Node 22.12+; demo đã dùng Node 24.12.0).

```powershell
git clone https://github.com/AmadeusIV/ChatBotTuVanHocVu.git
cd ChatBotTuVanHocVu
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

Nếu PowerShell chặn activate, có thể gọi trực tiếp
`.\.venv\Scripts\python.exe` và `.\.venv\Scripts\uvicorn.exe`;
không cần thay đổi security policy của máy.

### 2. Chuẩn bị Ollama

Cài/chạy Ollama trước; mặc định service ở `http://127.0.0.1:11434`.

```powershell
ollama pull qwen3-embedding:0.6b
ollama pull qwen3:4b
ollama list
```

Nếu chỉ generation bằng Gemini, không cần tải Qwen để chạy nhánh đó, nhưng
Ollama và embedding model vẫn cần cho indexing/retrieval.

### 3. Chuẩn bị dữ liệu

**Fresh clone chưa đủ để chạy RAG:** raw PDF/DOCX/TXT và Chroma không được
commit. Bổ sung các file đúng đường dẫn trong
[data manifest](data/manifests/software-engineering-k30.json), kiểm tra nguồn
và tạo index theo phần dưới. API `/health` không chứng minh dữ liệu đã sẵn sàng;
manifest loader còn kiểm tra các file tham chiếu khi khởi tạo advisor.

### 4. Chạy FastAPI

Từ thư mục gốc, dùng một worker cho demo laptop:

```powershell
uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
```

- Liveness: http://127.0.0.1:8000/health
- Swagger: http://127.0.0.1:8000/docs
- OpenAPI: http://127.0.0.1:8000/openapi.json

### 5. Chạy React

Mở terminal thứ hai từ thư mục gốc:

```powershell
cd frontend
npm ci
if (-not (Test-Path .env.local)) { Copy-Item .env.example .env.local }
npm run dev
```

Mở http://127.0.0.1:5173. Vite giữ cổng 5173 bằng `--strictPort`.
Frontend và backend phải cùng giới hạn câu hỏi; reload Vite sau khi sửa env,
build lại nếu dùng production bundle.

## Dữ liệu và tạo vector index

### Kiểm tra dataset (read-only)

```powershell
python scripts/validate_dataset.py data/manifests/software-engineering-k30.json
```

Manifest lưu provenance, scope, version/ngày hiệu lực khi có và checksum tùy chọn.
Technical metadata lấy từ parser; semantic metadata từ manifest được ưu tiên.
Chunk size/overlap baseline tính theo **ký tự Unicode**, không phải token.

### Index qua service hiện có

Repository chưa có CLI `index_documents.py` hoặc indexing HTTP endpoint.
Ví dụ sau dùng trực tiếp các service đã triển khai, từ thư mục gốc, với
`.venv` đã activate. **Lệnh có ghi vector vào Chroma**; chỉ chạy sau khi
đối chiếu manifest/tài liệu, không chạy song song với backend đang phục vụ chat.

```powershell
@'
import sys
from pathlib import Path
sys.path.insert(0, str(Path("backend").resolve()))

from app.core.config import Settings
from app.services.document.manifest import load_dataset_manifest
from app.services.document.ingestion_service import DocumentIngestionService
from app.services.embedding.ollama import OllamaEmbeddingService
from app.services.vector_store.chroma_store import ChromaVectorStore
from app.services.indexing.service import IndexingService

settings = Settings()
manifest = load_dataset_manifest(settings.dataset_manifest_path)
ingestion = DocumentIngestionService(settings)
chunks = []
for entry in manifest.manifest.documents:
    if entry.document_type not in {"curriculum", "grade_conversion_table"}:
        chunks.extend(ingestion.ingest_manifest_document(manifest, entry.document_id).chunks)

embeddings = OllamaEmbeddingService.from_settings(settings)
embeddings.validate_local_model()
store = ChromaVectorStore.from_settings(settings)
result = IndexingService(
    embedding_service=embeddings,
    vector_store=store,
    embedding_batch_size=settings.embedding_batch_size,
).index(chunks)
print(result.model_dump_json(indent=2))
if result.failed_chunks:
    raise SystemExit(1)
'@ | python -
```

Index dùng deterministic chunk IDs, upsert rồi xóa stale chunks của cùng document;
không tự xóa document đã bị bỏ khỏi manifest. Không reset collection để sửa lỗi.
Đổi embedding model/dimension phải lập kế hoạch re-index riêng, không trộn vectors.

## Cấu hình

`.env.example` chứa danh sách đầy đủ, Settings tập trung ở backend.
Không ghi secret vào code.

| Biến backend | Giá trị mẫu / mặc định | Mục đích |
| --- | --- | --- |
| `LLM_PROVIDER` | `ollama` | `ollama` hoặc `gemini`, chọn thủ công |
| `LLM_MODEL` | `qwen3:4b` | Model Ollama |
| `OLLAMA_BASE_URL` | `http://127.0.0.1:11434` | Ollama local |
| `GEMINI_MODEL` | `gemini-3.1-flash-lite` | Model Gemini tùy chọn |
| `GEMINI_API_KEY` | Trống | Secret backend; cần khi chọn Gemini |
| `GEMINI_TIMEOUT_SECONDS` / `GEMINI_MAX_RETRIES` | `60` / `2` | Timeout mỗi attempt và bounded retry |
| `EMBEDDING_MODEL` | `qwen3-embedding:0.6b` | Embedding Ollama |
| `VECTOR_DB` | `chroma` | Một vector database |
| `CHROMA_PERSIST_DIRECTORY` | `./data/vector_store` | Local persistence |
| `CHROMA_COLLECTION_NAME` | `vlu_software_engineering` | Collection |
| `DATASET_MANIFEST_PATH` | `./data/manifests/software-engineering-k30.json` | Dataset |
| `CHUNK_SIZE` / `CHUNK_OVERLAP` | `800` / `100` | Ký tự Unicode |
| `RETRIEVAL_TOP_K` | `5` | Số chunks baseline |
| `RETRIEVAL_SCORE_THRESHOLD` | Chưa bật | Chỉ cấu hình sau calibration |
| `MAX_CONTEXT_TOKENS` | `4000` | Context budget |
| `LLM_MAX_OUTPUT_TOKENS` | `768` | Output budget |
| `CHAT_MAX_MESSAGE_LENGTH` | `2000` | Giới hạn câu hỏi sau trim |
| `CORS_ORIGINS` | JSON list localhost/127.0.0.1:5173 | Origins được phép |

Cấu hình local hoàn toàn là mặc định:

```dotenv
LLM_PROVIDER=ollama
LLM_MODEL=qwen3:4b
EMBEDDING_PROVIDER=ollama
EMBEDDING_MODEL=qwen3-embedding:0.6b
VECTOR_DB=chroma
```

Chọn Gemini để demo bằng cách tự sửa `.env` backend:

```dotenv
LLM_PROVIDER=gemini
GEMINI_MODEL=gemini-3.1-flash-lite
GEMINI_API_KEY=<key-local-cua-ban>
```

Gemini là API ngoài, phụ thuộc access/quota/chi phí của tài khoản; không cam kết
miễn phí hay khả dụng lâu dài. Question, prompt và selected evidence được gửi
đến provider. Embeddings, retrieval và Chroma vẫn local. Không dùng dữ liệu
sinh viên cá nhân trong demo này.

Frontend `frontend/.env.local` chỉ chứa cấu hình công khai:

```dotenv
VITE_API_BASE_URL=http://127.0.0.1:8000
VITE_CHAT_MAX_MESSAGE_LENGTH=2000
```

**`GEMINI_API_KEY` chỉ thuộc `.env` backend. Không tạo
`VITE_GEMINI_API_KEY` hoặc secret client-side tương đương.**
Mọi `VITE_*` có thể xuất hiện công khai trong build.

## API

`POST /api/chat`, `Content-Type: application/json`:

```json
{"message": "Điều kiện công nhận tốt nghiệp là gì?"}
```

Public response có dạng sau (ví dụ refusal, không phải đáp án học vụ):

```json
{
  "answer": "Hiện tại tôi chưa tìm thấy đủ thông tin trong dữ liệu học vụ đã được xác minh để trả lời chính xác câu hỏi này.",
  "route": "UNKNOWN",
  "sources": [],
  "provider": null,
  "response_time_ms": 0.5
}
```

Routes: `STRUCTURED_CURRICULUM`, `STRUCTURED_GRADING`,
`RAG_REGULATION`, `UNKNOWN`. Provider chỉ là `gemini`/`ollama`
khi đã gọi generation; structured/refusal không gọi LLM trả `null`.

Sources gồm document ID/title, page, URL, provenance, program/cohort,
version/effective date khi có; thiếu thông tin giữ null.
Header `X-Request-ID` dùng đối chiếu log và được expose qua CORS.

| HTTP | Hành vi |
| --- | --- |
| 200 | Answer hoặc safe refusal do advisor |
| 422 | Input/schema không hợp lệ |
| 429 | Rate/quota limit được phân loại |
| 503 | Provider/retrieval không khả dụng |
| 504 | Provider timeout |
| 502 | Generation validation error thoát khỏi fallback |
| 500 | Lỗi nội bộ không dự kiến |

Không trả raw evidence, prompt, provider JSON, reasoning hoặc stack trace.
Chi tiết contract và queue/timeout: [API documentation](docs/api.md).

## Kiểm thử và đánh giá

### Tests không cần live provider

Từ root với `.venv`:

```powershell
python -m pytest backend/tests -q
python -m pytest backend/tests/api -q
python -m compileall -q backend scripts
python -m pip check
git diff --check
```

Trong `frontend/`:

```powershell
npm test
npm run build
```

Snapshot kiểm thử Phase 6 ngày **2026-10-02**: 255 backend tests
(trong đó 29 API tests), 15 frontend API-client tests passed; build,
compileall, pip check và diff check thành công. Đây là kết quả lần chạy đã ghi
nhận, không phải cam kết mọi lần cài sẽ giống nhau. Frontend chưa có lint hoặc
component-test framework; UI đã kiểm thử thủ công qua browser/TCP thật.
Xem [báo cáo frontend](docs/frontend.md).

### Live evaluation — cần dữ liệu/index/provider

```powershell
python scripts/evaluate_routing.py
python scripts/evaluate_retrieval.py
python scripts/evaluate_answers.py
```

Datasets ở `data/evaluation/`, kết quả ở `data/evaluation/results/`.
Metrics deterministic: routing, Hit@K/MRR/precision/recall, expected facts,
citation/refusal/hallucination checks và latency; không dùng LLM-as-judge.

Benchmark Gemini riêng (có gửi selected evidence ra ngoài và có thể phát sinh phí):

```powershell
python scripts/evaluate_gemini_reliability.py --output data/evaluation/results/phase491_gemini_citation_clarification_benchmark.json
```

Không overwrite baseline chỉ để thử cấu hình mới; dùng output artifact riêng.
Báo cáo lịch sử Qwen/Gemini mô tả cấu hình, dataset, kết quả và giới hạn,
không được hiểu là độ chính xác trên mọi câu hỏi học vụ.

`python scripts/smoke_chat_api.py` dùng ASGI TestClient **in-process**,
không thay thế browser/TCP smoke. Để kiểm tra end-to-end: khởi chạy cả hai server,
hỏi curriculum, grading, quy chế, câu ngoài phạm vi; kiểm tra sources, loading,
CORS, request ID, lỗi và layout mobile. Gemini live không nằm trong unit suite.

## Tiến độ và tài liệu

| Phase | Đã triển khai |
| --- | --- |
| 1 | Backend foundation, settings, logging, health và tests |
| 2–2.6 | PDF/DOCX/TXT ingestion, Unicode cleaning, chunks, manifest, curriculum CSV |
| 3–3.5 | Ollama embeddings, ChromaDB, indexing, retrieval và evaluation baseline |
| 4A–4B | Deterministic routing, structured lookup, grounded generation và sources |
| 4.5–4.8 | Evaluation, evidence/output hardening, Qwen budget/model experiments |
| 4.9–4.9.1 | Gemini provider, bounded retry, citation clarification và benchmark |
| 5 | Stateless Chat API, validation, safe errors, request ID, CORS |
| 6 | React frontend MVP, citations/provenance, loading/cancel và responsive demo |
| 7 | E2E qua HTTP/TCP, review labels, routing hardening nhỏ, demo preflight và kịch bản bảo vệ |

- [Kiến trúc và quyết định kỹ thuật](docs/architecture.md)
- [Backend API](docs/api.md)
- [Frontend và browser verification](docs/frontend.md)
- [Phase 7: E2E evaluation và giới hạn demo](docs/phase7-e2e-evaluation.md)
- [Kịch bản 10 câu demo và preflight](docs/demo-script.md)
- [Gemini benchmark Phase 4.9](docs/phase49-gemini-benchmark.md)
- [Gemini reliability Phase 4.9.1](docs/phase491-gemini-reliability.md)
- [Dataset manifest](data/manifests/software-engineering-k30.json)

## Giới hạn và bảo mật

- Chat history chỉ ở React memory, mất sau refresh; mỗi câu xử lý độc lập.
  Câu nối tiếp như “môn này” không có conversational memory để tự giải nghĩa.
- “Dừng chờ” hủy ở browser; synchronous backend/provider work có thể tiếp tục.
  Một worker và lock phù hợp demo, chưa dành cho public high-concurrency.
- Không streaming, frontend retry hay automatic provider failover.
- Answer render dạng text an toàn, chưa có Markdown renderer.
- Nguồn/version/ngày hiệu lực chưa đủ phải kiểm chứng thêm; không suy luận
  thời hạn, prerequisite hoặc giá trị tín chỉ khi thiếu tài liệu.
- RAG/evaluation nhỏ không bảo đảm không hallucinate; đáp án cần đối chiếu nguồn.
- Không commit `.env`, API keys, raw documents hoặc Chroma.
  `AGENTS.md` và `.agents/` là cấu hình làm việc local, không thuộc bản public.
  Ignore không tự xóa những file đã xuất hiện trong lịch sử Git.
- Không có giấy phép phần mềm trong repository tại thời điểm viết; không tự
  suy diễn quyền phân phối lại tài liệu học vụ. Kiểm tra quyền trước khi chia sẻ.

Bước tiếp theo: duyệt demo, đối chiếu văn bản học vụ gốc và đánh giá với câu hỏi
đại diện trước khi mở rộng phạm vi hoặc public deployment.

Phase 7 dùng `scripts/demo_preflight.py` để kiểm tra local stack mà không gọi
generation; `scripts/evaluate_e2e.py` chạy benchmark thật qua TCP, yêu cầu process
đã chọn Gemini 3.1 Flash Lite và backend tương ứng. Không sửa `.env`, không tự
failover và không overwrite result artifact đã có. Xem báo cáo Phase 7 để biết
kết quả 30 câu, label review trước/sau, 429 trong hồi quy bổ sung và browser
smoke còn partial; không coi một metric 100% trên dataset nhỏ là chính xác chung.

## Xử lý sự cố

| Triệu chứng | Kiểm tra |
| --- | --- |
| Missing manifest file/reference | Bổ sung raw file đúng đường dẫn trong manifest; clone không chứa raw PDFs |
| Empty Chroma / thiếu evidence | Validate dataset và index qua service; kiểm tra collection/directory |
| Ollama lỗi kết nối/model | Ollama đang chạy, `ollama list`, base URL và model embedding |
| Gemini 503/429/504 | Backend key/model/access/quota/timeouts; không đưa key vào frontend |
| CORS/network error | Backend cổng 8000, frontend 5173, URL và allowed origins khớp |
| Env frontend đổi nhưng chưa áp dụng | Restart Vite hoặc build lại |
| Câu hỏi dài không gửi được | Đồng bộ limit frontend/backend; trim và kiểm tra ký tự |
