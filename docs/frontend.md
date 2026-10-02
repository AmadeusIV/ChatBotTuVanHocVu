# Phase 6 — React Frontend MVP

## Stack và cấu trúc

React/React DOM 19.3.0, Vite 8.3.2, React plugin 6.1.1; JavaScript JSX,
CSS thuần, fetch và Node test runner. Không router, UI framework hoặc
component-test framework. Không thêm dependency backend.

```text
frontend/
  package.json / package-lock.json
  .env.example / index.html / vite.config.js
  src/
    main.jsx / styles.css
    api/chatApi.js
    pages/ChatPage.jsx
    components/
      ChatComposer.jsx / ChatMessage.jsx / SourceList.jsx
      LoadingMessage.jsx / ExampleQuestions.jsx
  tests/chatApi.test.js
```

ChatPage quản lý state tạm thời; API client trim input, gửi duy nhất
`{message}` đến FastAPI, đọc `X-Request-ID`, kiểm tra contract và bỏ field debug.
Lỗi hiển thị theo status hoặc allowlist thông báo an toàn của backend; không
render raw JSON/stack/path/key. Request ID chỉ xuất hiện trong chi tiết lỗi.
Answer là text được React escape; chưa render Markdown/HTML.

Loading xuất hiện ngay; sau 8 giây đổi lời nhắc chờ, không suy đoán retry.
Ref guard và nút disabled ngăn double-submit. AbortController dùng cho nút
hủy chờ/unmount; backend synchronous work có thể tiếp tục. Không localStorage,
cookie, database, authentication, admin, upload, WebSocket hoặc provider UI.

Sources chỉ hiển thị field có thật, giữ thứ tự citation. URL null không có
link; http(s) mở tab mới với noopener/noreferrer, chặn protocol khác và URL
chứa credential. Provenance hiển thị tiếng Việt và cảnh báo dữ liệu unverified.
Desktop dùng source grid; mobile xếp dọc. Textarea có label/focus/Unicode count,
Enter gửi, Shift+Enter xuống dòng, guard IME và giới hạn cấu hình.

## Cấu hình và chạy

Xem README: FastAPI `127.0.0.1:8000`, Vite `127.0.0.1:5173`.
`VITE_API_BASE_URL` mặc định `http://127.0.0.1:8000`.
`VITE_CHAT_MAX_MESSAGE_LENGTH` mặc định 2000, phải đồng bộ backend
`CHAT_MAX_MESSAGE_LENGTH`; browser guard không thay thế backend validation.
Restart Vite/build lại sau thay đổi env. Không đưa secret vào biến `VITE_*`.
`GEMINI_API_KEY` chỉ ở `.env` backend, không trong frontend hoặc bundle.

## Kiểm thử ngày 2026-10-02

- `npm test`: 15 test pass. Fetch mock: Unicode/trim/URL/body/signal,
  contract/source/request ID, structured provider null, empty input,
  HTTP 422/429/503/504/500/502, safe detail, network/non-JSON,
  malformed success, abort ở fetch/body, safe source URL.
- `npm run build`: production build thành công; không có lint configured.
- Backend API: 29 passed; toàn bộ backend: 255 passed.
- compileall backend/scripts, pip check, git diff --check: thành công.

Browser smoke dùng Vite và Uvicorn TCP thật, không ASGI TestClient.
Backend chỉ override env trong process test: Gemini 3.1 Flash Lite;
không đổi `.env`, defaults, routing hoặc retrieval baseline.

| Ca browser | Quan sát thực tế |
| --- | --- |
| Curriculum | Môn Kiến trúc và thiết kế phần mềm: học kỳ 6, nguồn K30, không provider |
| Grading | 8.5 -> A và 3.4/4; cảnh báo chưa xác minh độc lập, không link giả |
| RAG | Điểm đạt từ 5.0, Gemini, citation và page/URL metadata; 11.8 giây |
| Graduation | Câu trả lời có citation và hai source cards; 3.3 giây |
| Unsupported | Thời tiết: safe refusal, không provider |
| Loading/submit | Loading thấy ngay; Gửi disabled; Shift+Enter tạo newline |
| Cancel | Dừng chờ trả thông báo browser đã dừng; không khẳng định hủy server |
| Network failure | Dừng riêng backend do agent khởi chạy: lỗi kết nối tiếng Việt |
| HTTP 422 | Backend test tạm limit 10: lỗi độ dài, chi tiết hiển thị UUID request ID |
| CORS | Các câu trả lời cross-origin và request ID đọc được từ header thật |

Backend test limit đã được khôi phục về 2000. Console không có warning/error
trong healthy flow; lỗi network/422 khi chủ động mô phỏng là dự kiến.
Mobile 390x844 và tablet 768x1024 không horizontal overflow; source cards
mobile xếp dọc. Desktop 1280x900 được kiểm tra riêng. Refresh xóa conversation.
Không tuyên bố automated component coverage hoặc kiểm định WCAG đầy đủ.
Lời nhắc sau 8 giây được triển khai nhưng chưa quan sát riêng trong smoke;
loading đầu và cancellation đã quan sát thực tế.

## Giới hạn và bước tiếp theo

MVP local, không production deployment/hardening. Lịch sử chỉ mang tính hiển
thị; câu hỏi nối tiếp dựa vào hội thoại không được hỗ trợ. Backend có thể còn
xử lý khi browser hủy chờ. Markdown từ model hiển thị như text. Nguồn không
verified vẫn cần kiểm chứng ngoài hệ thống; đánh giá model không thay thế việc
đối chiếu học vụ. Không streaming, retry frontend hoặc automatic failover.

Bước tiếp theo: người dùng duyệt demo và kiểm chứng tài liệu/đáp án trước
khi mở rộng hoặc triển khai phase mới. Không thay baseline chỉ để làm UI đẹp.
