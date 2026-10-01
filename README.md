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
similarity search. LLM generation và chat API chưa được triển khai.
Phase 3.5 thiết lập bộ đánh giá retrieval chính thức bằng câu hỏi tiếng Việt,
metric xác định và kết quả baseline có thể kiểm tra lại; chưa sử dụng LLM judge.
Phase 4A bổ sung deterministic query routing cùng tra cứu curriculum và bảng
quy đổi điểm ở dạng cấu trúc. Phase 4B bổ sung service-level grounded answer
orchestration: câu structured được render quyết định, còn câu quy chế dùng
LangChain và Qwen3 local trên bằng chứng lấy từ Chroma. Chat API vẫn chưa được
triển khai.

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
Copy-Item .env.example .env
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

Baseline live Phase 4.5 đã chạy đủ 44 câu. Structured fact accuracy đạt 100%,
nhưng toàn pipeline chưa đủ tin cậy để mở API: routing accuracy 84,09%, RAG
required-fact coverage 50%, citation accuracy 67,65%, refusal accuracy 84,09%
và có một câu ngoài phạm vi K29 không bị từ chối. Cả 13 lần gọi Qwen đều phát
hiện reasoning leakage hoặc reasoning marker; nội dung này được redacted khỏi
artifact, không được lưu như câu trả lời người dùng. Xem artifact để biết chi
tiết từng câu và latency.
