# VLU Software Engineering Academic Advising Chatbot

Chatbot tư vấn học vụ cho chương trình Software Engineering thuộc Faculty of
Mechanical, Electrical and Computer Engineering, Van Lang University.

MVP sử dụng FastAPI, LangChain, Ollama, Qwen3, Chroma và một frontend chạy cục
bộ. Tài liệu học vụ chính thức là nguồn tri thức chính; mô hình không được dùng
kiến thức nền để tự bổ sung quy định còn thiếu.

## Trạng thái

Phase 1 cung cấp nền tảng backend, cấu hình tập trung, logging, health endpoint
và test infrastructure. Phase 2 cung cấp pipeline đọc, làm sạch và chia chunk
cho PDF, DOCX và TXT. Embedding, Chroma và RAG chưa được triển khai.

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

## Document ingestion

Pipeline hiện tại nhận đường dẫn PDF, DOCX hoặc TXT cùng URL/nguồn tùy chọn,
sau đó trả về các chunk sẵn sàng cho bước embedding. `CHUNK_SIZE` và
`CHUNK_OVERLAP` được đo theo số ký tự Unicode trong baseline này.
