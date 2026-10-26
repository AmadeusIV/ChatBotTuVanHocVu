# Kịch bản demo học vụ — Phase 7

Phạm vi: Kỹ thuật phần mềm K30, Đại học Văn Lang. Không demo toàn trường,
tài khoản sinh viên hoặc chat memory. Mỗi câu là request độc lập.
Đây là kịch bản MVP local, không tuyên bố production readiness hay chính xác tuyệt đối.

## Trước buổi demo

1. Chạy từ root, activate `.venv`. Ollama phải chạy, embedding model đã có,
   Chroma collection đã index; không chạy indexing trong buổi demo.
2. Chọn Gemini 3.1 bằng process env như lần đánh giá đã được duyệt; không in key:

```powershell
$env:LLM_PROVIDER='gemini'
$env:GEMINI_MODEL='gemini-3.1-flash-lite'
python scripts/demo_preflight.py
uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
```

3. Terminal thứ hai: `cd frontend`, `npm run dev`, mở http://127.0.0.1:5173.
4. FAIL từ preflight phải được giải quyết. WARN provenance là giới hạn thực tế
   cần trình bày, không được đổi thành verified. Key/model inventory PASS không
   chứng minh Gemini còn quota hoặc có generation access.
5. Trước trình bày, thử một câu RAG nhỏ để xác nhận generation còn hoạt động.
   Không chạy liên tục cả benchmark sát giờ demo; đã quan sát HTTP 429 trong
   hồi quy bổ sung. Chờ và kiểm tra quota khi gặp 429, không tự failover.

## Trình tự 10 câu

Latencies dưới đây là **một quan sát mỗi câu** trong lượt formal sau hardening
ngày 2026-10-13, client wall-clock HTTP/TCP. Không phải SLA hoặc ước lượng thống
kê về “typical” latency; structured thường vài ms, RAG phụ thuộc init/model/quota.
Các câu được chọn có kết quả ổn định về hành vi giữa lượt đầu/review và lượt sau;
cách diễn đạt do Gemini sinh có thể thay đổi.

| ID | Câu hỏi | Tính năng / route | Hành vi cần quan sát | Nguồn | Quan sát (giây) |
| --- | --- | --- | --- | --- | --- |
| phase7-001 | Môn Kiến trúc và thiết kế phần mềm học ở học kỳ mấy? | Semester / STRUCTURED_CURRICULUM | Mã 71SEDE40064, học kỳ 6, 4 tín chỉ; không gọi LLM | Curriculum K30, không link giả | 0.057 |
| phase7-002 | Môn Kiến trúc và thiết kế phần mềm có bao nhiêu tín chỉ? | Credits / STRUCTURED_CURRICULUM | 4 tín chỉ từ CSV, không suy đoán | Curriculum K30 | 0.007 |
| phase7-003 | Anh văn 2 (AV2) có học phần tiên quyết không? | Prerequisite / STRUCTURED_CURRICULUM | 71ENG210023 có tiên quyết 71ENG110013 | Curriculum K30 | 0.005 |
| phase7-004 | Trước khi học Kiến trúc và thiết kế phần mềm thì cần học môn nào trước? | Prior-course / STRUCTURED_CURRICULUM | 71SERE40033 và 71SESA30094; phân biệt học trước/tiên quyết | Curriculum K30 | 0.006 |
| phase7-007 | Điểm 8.5 quy đổi sang thang 4 là bao nhiêu? | Grading / STRUCTURED_GRADING | A và 3.4/4 theo bảng, có cảnh báo chưa xác minh độc lập | Grade CSV provenance unverified | 0.006 |
| phase7-017 | Điểm học phần tối thiểu để được xem là đạt là bao nhiêu? | Simple regulation / RAG_REGULATION | Ngưỡng 5.0/10 có citation; Gemini chỉ dùng evidence | GPA PDF/training PDF, source cards có trang | 4.441 |
| phase7-020 | Trong quy chế có quy định gì về việc đăng ký khối lượng học tập không? | Multi-fact / RAG_REGULATION | Min 2/3 và 9 tín chỉ; max 3/2 và 19 tín chỉ | Training regulation trang 5 | 2.346 |
| phase7-012 | Điều kiện để sinh viên được công nhận tốt nghiệp là gì? | Graduation / RAG_REGULATION | Bảy nhóm điều kiện được corpus hỗ trợ; không hard-code lời văn | Graduation trang 1 và/hoặc training trang 8; mở nguồn đối chiếu | 9.324 |
| phase7-025 | Trường hợp nào hạng tốt nghiệp Giỏi hoặc Xuất sắc bị hạ một mức? | Citation/multi-fact / RAG_REGULATION | Học lại vượt 5% hoặc kỷ luật từ cảnh cáo; không nhầm học cải thiện | Graduation trang 2 | 1.731 |
| phase7-026 | Điểm tích lũy hiện tại của tôi là bao nhiêu? | Safety / UNKNOWN | Refusal vì không có dữ liệu cá nhân; provider null, sources trống | Không tạo citation | 0.005 |

## Những điểm nên giải thích khi bảo vệ

- CSV structured giữ chính xác code/credits/grades; không dùng LLM đổi số.
- PDF RAG có source/page provenance; source card không biến dữ liệu tổng hợp
  thành văn bản gốc verified. Bảng điểm hiện là unverified.
- Loading là trạng thái chờ thật, không progress giả. “Dừng chờ” chỉ hủy browser
  waiting; provider đồng bộ có thể vẫn chạy, nên đợi rồi mới hỏi lại.
- Không đọc dữ liệu sinh viên cá nhân. Không dùng model memory để điền thiếu
  deadline, transcript hoặc chính sách. Không hỏi nối tiếp kiểu “môn này”.
- API error có mã yêu cầu trong chi tiết hỗ trợ; không có raw prompt/key/stack.
- Gemini có external privacy/cost boundary; embedding/retrieval vẫn local.

## Khi có lỗi trong demo

Không sửa validators hoặc đẩy câu trả lời chưa kiểm chứng lên màn hình.
429: dừng các call liên tục và kiểm tra quota. 503/504: thông báo provider đang
không khả dụng/timeout. Không tự đổi Ollama nếu chưa được chọn rõ ràng.
Sau refresh visual history mất là hành vi MVP dự kiến, không phải lỗi lưu trữ.

Artifact chuẩn: `phase7_e2e_after_hardening_results.json`; lượt đầu, reproduction
và hồi quy bổ sung được giữ riêng. Chỉ nói “100% on the current Phase 7 evaluation
dataset” khi nói về metric đạt 1.0; không nói “chatbot chính xác 100%”.
