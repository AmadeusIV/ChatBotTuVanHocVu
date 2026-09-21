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
