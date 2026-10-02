# VLU Software Engineering Academic Advising Chatbot

Chatbot tư vấn học vụ cho chương trình Software Engineering thuộc Faculty of
Mechanical, Electrical and Computer Engineering, Van Lang University.

MVP sử dụng FastAPI, LangChain, Ollama, Qwen3, Chroma và một frontend chạy cục
bộ. Tài liệu học vụ chính thức là nguồn tri thức chính; mô hình không được dùng
kiến thức nền để tự bổ sung quy định còn thiếu.

## Trạng thái

Phase 1 cung cấp nền tảng backend, cấu hình tập trung, logging, health endpoint
và test infrastructure. Phase 2–2.6 cung cấp pipeline đọc, làm sạch và chia
chunk cho PDF, DOCX và TXT; manifest dataset có kiểm tra SHA-256 tùy chọn; và
loader dữ liệu chương trình đào tạo CSV có cấu trúc. Phase 3 bổ sung local
embedding qua Ollama, ChromaDB persistence, deterministic indexing và baseline
similarity search.
Phase 3.5 thiết lập bộ đánh giá retrieval chính thức bằng câu hỏi tiếng Việt,
metric xác định và kết quả baseline có thể kiểm tra lại; chưa sử dụng LLM judge.
Phase 4A bổ sung deterministic query routing cùng tra cứu curriculum và bảng
quy đổi điểm ở dạng cấu trúc. Phase 4B bổ sung service-level grounded answer
orchestration: câu structured được render quyết định, còn câu quy chế dùng
LangChain và Qwen3 local trên bằng chứng lấy từ Chroma. Phase 4.9–4.9.1 bổ sung
Gemini generation và bounded retry. Phase 5 cung cấp `POST /api/chat`.
Phase 6 cung cấp React frontend một trang, hiển thị câu trả lời và nguồn,
loading, lỗi an toàn và hủy chờ ở browser. Chưa có authentication hoặc
persistent chat history.

## Yêu cầu

- Python 3.11+
- Ollama
- Model `qwen3:4b`
- Embedding model `qwen3-embedding:0.6b`

## Thiết lập backend

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

Chạy API:

```powershell
uvicorn app.main:app --app-dir backend --reload
```

Kiểm tra health endpoint:

```text
GET http://127.0.0.1:8000/health
```

Chạy test:

```powershell
pytest
```

## Ollama

Sau khi cài Ollama, xác nhận các model local trước khi triển khai RAG:

```powershell
ollama list
```

Không commit `.env`, tài liệu học vụ gốc hoặc dữ liệu Chroma.

Model LLM local phải được cài trước khi chạy nhánh tạo câu trả lời:

```powershell
ollama pull qwen3:4b
```

Model embedding local phải được cài trước khi indexing:

```powershell
ollama pull qwen3-embedding:0.6b
```

## Document ingestion

Pipeline hiện tại nhận đường dẫn PDF, DOCX hoặc TXT cùng URL/nguồn tùy chọn,
sau đó trả về các chunk sẵn sàng cho bước embedding. `CHUNK_SIZE` và
`CHUNK_OVERLAP` được đo theo số ký tự Unicode trong baseline này.

Manifest JSON là nguồn metadata provenance/semantic đáng tin cậy. Khi có xung
đột, metadata manifest được ưu tiên; các trường kỹ thuật như tên file, loại
file, số trang và section vẫn lấy từ parser. Giá trị chưa biết giữ nguyên là
`null`.

Curriculum CSV được đọc thành các course record có kiểu dữ liệu rõ ràng, không
được chuyển thành text chunk. Có thể kiểm tra toàn bộ dataset theo chế độ chỉ
đọc, không embedding và không vector indexing:

```powershell
python scripts/validate_dataset.py data/manifests/software-engineering-k30.json
```

## Embedding và vector storage

`OllamaEmbeddingService` gọi endpoint local `/api/embed`; không sử dụng API trả
phí. `ChromaVectorStore` lưu vector tại `CHROMA_PERSIST_DIRECTORY` và dùng
`chunk_id` làm vector ID. Metadata có giá trị `null` được bỏ khỏi Chroma thay vì
thay bằng chuỗi giả.

Re-index dùng upsert deterministic theo từng document. Chunk hiện tại được
upsert trước, sau đó stale chunk ID của cùng document mới bị xóa. Document bị
gỡ khỏi manifest phải được xóa bằng thao tác explicit; collection chỉ được tạo
lại khi caller truyền `confirm=True`.

## Đánh giá retrieval baseline

Bộ câu hỏi nằm tại `data/evaluation/retrieval_questions.json`. Mỗi câu có nhãn
tài liệu, trang và cụm bằng chứng được đối chiếu thủ công; câu ngoài phạm vi
không được gán tài liệu kỳ vọng. Chạy đánh giá bằng Ollama và collection Chroma
đã index:

```powershell
python scripts/evaluate_retrieval.py
```

Kết quả được ghi vào
`data/evaluation/results/baseline_retrieval_results.json`, gồm top-5 chunk,
distance, relevance score, rank, judgment và các metric Hit@K, MRR,
Precision@K, fact Recall@K. Relevance được xác định bằng metadata nguồn/trang
và cụm bằng chứng literal sau khi chuẩn hóa Unicode; không dùng LLM để chấm.

## Structured academic lookup

Curriculum K30 và bảng quy đổi điểm được đọc trực tiếp từ CSV, không embedding
và không lưu vào Chroma. Nhánh structured hỗ trợ tra cứu chính xác theo mã/tên
học phần, học kỳ, tín chỉ, loại học phần, nhóm tự chọn, môn tiên quyết/học trước,
điểm thang 10, điểm chữ và điểm thang 4. Kết quả giữ metadata nguồn từ manifest.

Router xác định một trong bốn route: `STRUCTURED_CURRICULUM`,
`STRUCTURED_GRADING`, `RAG_REGULATION`, hoặc `UNKNOWN`. Chạy evaluation:

```powershell
python scripts/evaluate_routing.py
```

Bộ câu hỏi và kết quả tương ứng nằm tại
`data/evaluation/routing_questions.json` và
`data/evaluation/results/baseline_routing_results.json`.

## Grounded answer service

`AcademicAdvisorService` nhận một câu hỏi độc lập và trả về `answer`, `route`,
`sources` và `evidence_count`. Hệ thống chưa lưu chat history.

- `STRUCTURED_CURRICULUM` và `STRUCTURED_GRADING`: trả lời quyết định từ CSV,
  không gọi LLM để tránh làm thay đổi mã môn, tín chỉ hoặc giá trị quy đổi.
- `RAG_REGULATION`: retrieval top-k hiện tại → kiểm tra đủ bằng chứng → prompt
  LangChain → `ChatOllama(qwen3:4b)` → câu trả lời tiếng Việt có `[Nguồn N]`.
- `UNKNOWN`, lookup không có dữ liệu, hoặc bằng chứng không đủ: trả về thông báo
  an toàn và không tạo citation.

LangChain chỉ được dùng ở generation layer qua `ChatPromptTemplate`,
`ChatOllama` và `StrOutputParser`. Loader, chunker, embedding, Chroma, retrieval
và structured lookup vẫn là các module Python độc lập. Qwen thinking được tắt
bằng tùy chọn provider `reasoning=False`; output rỗng hoặc chứa thinking marker
bị từ chối.

Các biến cấu hình chính: `LLM_PROVIDER`, `LLM_MODEL`, `OLLAMA_BASE_URL`,
`LLM_TEMPERATURE`, `LLM_MAX_OUTPUT_TOKENS` và
`LLM_REQUEST_TIMEOUT_SECONDS`. Baseline không bật similarity threshold toàn cục
vì chưa được hiệu chỉnh bằng dữ liệu đánh giá.

## Đánh giá chất lượng câu trả lời live

Bộ 44 câu hỏi Phase 4.5 nằm tại
`data/evaluation/answer_questions.json`. Bộ dữ liệu bao phủ bốn route, các facts
có nguồn kiểm chứng, citation, câu cần từ chối và nguồn bảng điểm `unverified`.
Chạy đánh giá khi Ollama, `qwen3:4b`, `qwen3-embedding:0.6b` và collection Chroma
đã sẵn sàng:

```powershell
python scripts/evaluate_retrieval.py --output data/evaluation/results/retrieval_regression_phase45.json
python scripts/evaluate_answers.py
```

Runner answer evaluation kiểm tra live stack trước, không tự tải model và không
thay đổi routing, retrieval, prompt hoặc sufficiency policy. Kết quả được ghi vào
`data/evaluation/results/baseline_answer_results.json` chỉ khi toàn bộ preflight
thành công. Metrics dùng luật deterministic, không dùng LLM-as-judge: routing,
fact coverage, citation, refusal, concrete-value hallucination, response
cleanliness và latency theo structured/RAG.

Baseline lịch sử Phase 4.5 đã chạy đủ 44 câu. Structured fact accuracy đạt 100%,
nhưng tại thời điểm đó pipeline chưa đủ tin cậy để mở API: routing accuracy 84,09%, RAG
required-fact coverage 50%, citation accuracy 67,65%, refusal accuracy 84,09%
và có một câu ngoài phạm vi K29 không bị từ chối. Cả 13 lần gọi Qwen đều phát
hiện reasoning leakage hoặc reasoning marker; nội dung này được redacted khỏi
artifact, không được lưu như câu trả lời người dùng. Xem artifact để biết chi
tiết từng câu và latency.

## Chat API — Phase 5

Chạy từ thư mục gốc, sau khi activate `.venv`:

```powershell
uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
```

Để demo Gemini, tự cấu hình trong `.env` (không commit key):

```dotenv
LLM_PROVIDER=gemini
GEMINI_MODEL=gemini-3.1-flash-lite
GEMINI_API_KEY=<key-local-cua-ban>
CHAT_MAX_MESSAGE_LENGTH=2000
```

Ollama vẫn cần chạy cho embeddings, Chroma phải được index trước khi hỏi RAG.
Nhánh structured không gọi LLM hoặc embeddings. Có thể chọn Ollama thủ công
bằng `LLM_PROVIDER=ollama`; không có automatic failover. Defaults chưa được đổi.

```http
POST /api/chat
Content-Type: application/json

{"message":"Điểm học phần tối thiểu để qua môn là bao nhiêu?"}
```

Response chứa `answer`, `route`, `sources`, `provider`, `response_time_ms`.
`provider` là null khi không gọi LLM. Sources đến từ metadata thật; trường chưa
biết giữ null. Header `X-Request-ID` giúp tra log. OpenAPI: `/docs` và
`/openapi.json`. Liveness `/health` không gọi model; chưa thêm readiness probe.

Mỗi câu hỏi độc lập, không lưu history/session. Không có debug/raw evidence API.
Lỗi input trả 422; quota 429; provider/retrieval không khả dụng 503; timeout 504;
lỗi bất ngờ 500. Validator của advisor có thể trả safe refusal với HTTP 200.
Xem [API docs](docs/api.md) cho schema, error behavior, timeout và giới hạn demo.

CORS cấu hình bằng `CORS_ORIGINS` dạng JSON list; mặc định chỉ localhost và
127.0.0.1 cổng 5173, không credentials. Request logging không lưu câu hỏi/prompt.
Với Gemini, chỉ question, prompt và selected evidence được gửi ngoài; Chroma,
raw corpus, full dataset, structured CSV và secrets không được upload làm context.
Key chỉ dùng cho authentication. Không dùng dữ liệu sinh viên cá nhân trong demo.

Smoke test tùy chọn (có gọi provider thật, không nằm trong unit suite):

```powershell
python scripts/smoke_chat_api.py
```

Smoke dùng HTTP ASGI TestClient in-process, không kiểm tra TCP/Uvicorn/browser.

## React frontend — Phase 6

Yêu cầu Node.js 20.19+ hoặc 22.12+ (đã kiểm tra với Node 24.12.0).
Mở terminal thứ hai từ thư mục gốc:

```powershell
cd frontend
npm install
Copy-Item .env.example .env.local
npm run dev
```

Mở http://127.0.0.1:5173. FastAPI ở http://127.0.0.1:8000 phải chạy bằng
lệnh trong phần Chat API ở trên. Ollama và collection Chroma đã index vẫn
cần cho câu hỏi RAG. Khi dùng Gemini, cấu hình provider ở backend như trên.

Cấu hình công khai của frontend:

```dotenv
VITE_API_BASE_URL=http://127.0.0.1:8000
VITE_CHAT_MAX_MESSAGE_LENGTH=2000
```

Giữ giới hạn frontend bằng `CHAT_MAX_MESSAGE_LENGTH` của backend. Khởi động
lại Vite sau khi đổi env; production build cần build lại.
`GEMINI_API_KEY` chỉ được đặt trong `.env` backend ở thư mục gốc.
Không tạo `VITE_GEMINI_API_KEY` hay bất kỳ client-side secret tương đương.
Mọi biến `VITE_*` đều công khai trong bundle; browser chỉ gọi FastAPI,
không gọi Gemini trực tiếp.

Enter gửi câu hỏi; Shift+Enter xuống dòng. Ví dụ điền vào ô nhập, không tự
gửi. Lịch sử chỉ ở React memory và mất khi tải lại trang; backend xử lý từng
câu độc lập. “Dừng chờ” chỉ hủy chờ ở browser, không đảm bảo hủy công việc
provider đồng bộ ở backend. Nguồn thiếu URL không có liên kết giả; dữ liệu
điểm chưa xác minh được ghi rõ cảnh báo.

```powershell
npm test
npm run build
```

Test client dùng Node test runner với fetch mock, không gọi model. Chưa có
lint hoặc component-test framework; UI được smoke test thủ công bằng browser
qua TCP thật. Xem [Frontend docs](docs/frontend.md) cho cấu trúc, bằng chứng
kiểm thử và giới hạn hiện tại.
