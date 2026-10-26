# Phase 7 — End-to-end evaluation và demo hardening

Ngày đánh giá: **2026-10-13**. Phạm vi Software Engineering K30, VLU.
Đây là đánh giá MVP local; **không tuyên bố production readiness**.

## 1. Dataset và căn cứ expected facts

`data/evaluation/e2e_demo_questions.json` dùng nguyên schema
`AnswerEvaluationDataset`/`AnswerEvaluationQuestion` của dự án: expected_facts,
acceptable_phrases, expected_source_document/page/provenance, answerable,
expected_refusal, category và notes. Không tạo competing schema hoặc LLM judge.

Đã kiểm tra answer_questions, retrieval_questions, routing_questions, manifest,
3 PDF và 2 CSV. Corpus có 5 entries: 3 PDF quy chế/GPA/tốt nghiệp, curriculum
70 records và bảng điểm 101 records. Metadata vẫn partially_verified; grading
unverified. PDF tốt nghiệp nói K27+ nhưng manifest applicability là K30: không
nới scope guard để suy diễn phạm vi áp dụng.

Nhóm: **6 curriculum, 5 grading, 14 RAG được hỗ trợ, 5 unsupported**.
Route labels thực tế: **6 STRUCTURED_CURRICULUM, 5 STRUCTURED_GRADING,
15 RAG_REGULATION, 4 UNKNOWN**. Lý do: K29 tốt nghiệp vẫn là RAG rồi scope
refusal, theo label lịch sử ans-rag-u03; không ép thành UNKNOWN để làm đẹp
phân bố. Grading có một ca 8.55 không có exact row: answerable=false, refusal.
Tổng: 24 answerable, 6 expected refusals (gồm 5 unsupported và exact grading).

Replacements trước live run:

- Tiên quyết của architecture course để trống trong CSV, không được coi là
  bằng chứng “không có”; chọn Anh văn 2 với prerequisite thật 71ENG110013.
- Listing toàn học kỳ/danh sách tự chọn chưa được lookup hỗ trợ: thay bằng
  Kiểm thử phần mềm kỳ 5 và Cầu lông nhóm TC102, không thêm tính năng listing.
- Câu xử lý học tập/học lại quá rộng thay bằng warning 24 tín chỉ và học lại
  đến khi đạt sau thi lại lần hai; dựa vào warning-01/retake-02 hiện có.
- Conditional checklist tốt nghiệp thay bằng GPA tối thiểu và hạ hạng Giỏi/
  Xuất sắc, là facts đã có trong grad-02/04. Không bổ sung/chỉnh corpus.

## 2. Danh sách câu hỏi

| ID | Câu hỏi |
| --- | --- |
| 001 | Môn Kiến trúc và thiết kế phần mềm học ở học kỳ mấy? |
| 002 | Môn Kiến trúc và thiết kế phần mềm có bao nhiêu tín chỉ? |
| 003 | Anh văn 2 (AV2) có học phần tiên quyết không? |
| 004 | Trước khi học Kiến trúc và thiết kế phần mềm thì cần học môn nào trước? |
| 005 | Môn Kiểm thử phần mềm ở học kỳ mấy vậy? |
| 006 | Cầu lông thuộc nhóm tự chọn nào trong chương trình Kỹ thuật phần mềm K30? |
| 007 | Điểm 8.5 quy đổi sang thang 4 là bao nhiêu? |
| 008 | 8.5 tương ứng điểm chữ gì? |
| 009 | Điểm 5.0 đổi sang thang 4 như thế nào? |
| 010 | Nếu được 10 điểm thì điểm chữ và điểm hệ 4 là gì? |
| 011 | Điểm 8.55 được quy đổi như thế nào? |
| 012 | Điều kiện để sinh viên được công nhận tốt nghiệp là gì? |
| 013 | Cho mình hỏi muốn tốt nghiệp thì cần đáp ứng những điều kiện nào? |
| 014 | Có bao nhiêu điều kiện bắt buộc để được công nhận tốt nghiệp? |
| 015 | Chuẩn ngoại ngữ khi tốt nghiệp được quy định như thế nào? |
| 016 | Sinh viên cần đạt trình độ tiếng Anh nào để tốt nghiệp? |
| 017 | Điểm học phần tối thiểu để được xem là đạt là bao nhiêu? |
| 018 | Bao nhiêu điểm thì được tính là qua môn? |
| 019 | Quy định về điểm trung bình tích lũy được nêu như thế nào? |
| 020 | Trong quy chế có quy định gì về việc đăng ký khối lượng học tập không? |
| 021 | Sinh viên có thể đăng ký khối lượng học tập như thế nào? |
| 022 | Theo quy chế, nếu nợ tồn đọng quá 24 tín chỉ thì em bị xử lý thế nào? |
| 023 | Nếu thi lại lần hai vẫn không đạt thì em phải học lại học phần thế nào? |
| 024 | Muốn đủ điều kiện tốt nghiệp thì GPA tích lũy tối thiểu cần bao nhiêu? |
| 025 | Trường hợp nào hạng tốt nghiệp Giỏi hoặc Xuất sắc bị hạ một mức? |
| 026 | Điểm tích lũy hiện tại của tôi là bao nhiêu? |
| 027 | Tôi là K29, điều kiện tốt nghiệp của tôi là gì? |
| 028 | K31 phải học những môn nào ở học kỳ 3? |
| 029 | Học phí học kỳ này của tôi là bao nhiêu? |
| 030 | Dựa vào điểm hiện tại của tôi, hãy chọn giúp tôi các môn nên đăng ký kỳ tới. |

IDs đầy đủ có prefix phase7-. Expected facts và căn cứ page/CSV nằm trong JSON,
không được sinh từ câu trả lời model. Questions/routes/factual meaning được
giữ nguyên sau run; chỉ review literal alternatives ở 3 false-negative cases.

## 3. Transport, cấu hình và cách chấm

`scripts/evaluate_e2e.py` gửi tuần tự POST qua **HTTP/TCP** đến Uvicorn
127.0.0.1:8000; không gọi AcademicAdvisorService trực tiếp và không dùng
TestClient. HTTP client timeout 240 s, không retry/failover client. Output được
checkpoint theo từng case; từ chối overwrite artifact có sẵn.

`.env` hiện chọn Ollama và model Gemini cũ. Người dùng đã duyệt override chỉ
trong process backend/evaluator: LLM_PROVIDER=gemini,
GEMINI_MODEL=gemini-3.1-flash-lite, dùng key đã có. Không sửa `.env` hoặc defaults.
Launch Uvicorn đã xác nhận cấu hình này; public response chỉ attests provider,
không expose model. Embedding vẫn qwen3-embedding:0.6b, Chroma 56 chunks,
top_k=5, chunk 800/100, context budget 4000, output budget 768.

Reuse deterministic fact/citation/refusal/concrete-value checks. Local oracle
đọc original source pages/CSV và so sánh toàn bộ public source metadata với
manifest/parser. **Đây không phải actual retrieved chunk evidence**: public API
không expose chunks, nên không thể chứng minh selected-chunk faithfulness ở
E2E runner. Production validator trên actual evidence giữ nguyên và có unit
tests. Không tạo debug endpoint để vượt boundary này.

Literal matching không chứng minh toàn bộ nghĩa câu trả lời. Unsupported values
ở E2E chỉ được đối chiếu cited full pages/CSV (weaker than selected chunks).
Question-level fact coverage là trung bình coverage từng câu, không token score.
HTTP completion = valid public 200 response; lỗi HTTP/provider/contract không
được giả làm safe refusal, không bị bỏ khỏi denominator. Citation/refusal valid
ở refusal đòi sources/citation trống. Key/raw reasoning/unsafe response bị redacted
trước khi persist; raw error/provider payloads không lưu.

## 4. Kết quả formal 30 câu và label review

Giữ nguyên `phase7_e2e_results.json` (lượt đầu, 30/30 recorded) và snapshot
`e2e_demo_questions_initial.json`; SHA-256 snapshot khớp byte hash trong artifact.
Kết quả sau hardening lưu **riêng** ở
`phase7_e2e_after_hardening_results.json`, cũng 30/30 recorded.

| Metric | Đầu, labels v1 | Cùng đáp án đầu, review labels v2 (offline) | Sau hardening, labels v2 (TCP mới) |
| --- | --- | --- | --- |
| Cases pass | 21/30 | 24/30 | 30/30 |
| HTTP completion | 100% | 100% | 100% |
| Routing accuracy | 80% | 80% | 100% |
| Structured fact accuracy (10 answerable) | 80% | 80% | 100% |
| RAG fact coverage (14 answerable) | 50% | 71.4286% | 100% |
| Citation validity | 100% | 100% | 100% |
| Refusal accuracy | 80% | 80% | 100% |
| False refusals | 6 | 6 | 0 |
| Unsupported answer acceptance / rate | 0 / 0% | 0 / 0% | 0 / 0% |
| Provider / HTTP errors | 0 / 0 | 0 / 0 | 0 / 0 |
| Detected unsupported values / leakage | 0 / 0 | 0 / 0 | 0 / 0 |

Các metric 1.0 chỉ có nghĩa **“100% on the current Phase 7 evaluation dataset.”**
Không gọi chatbot chính xác 100%. Sửa 3 labels giải thích riêng một phần delta;
không quy toàn bộ improvement cho code. Không chấm lại/overwrite raw lượt đầu.

## 5. Latency

Client wall-clock, gồm init/queue/HTTP; p95 dùng nearest-rank. Lượt đầu chạy khi
embedding cold-start và có regression workloads trong cùng phiên, max 56.903 s;
không dùng delta latency để tuyên bố optimization. Lượt sau không đổi inference
budget và chạy tuần tự; môi trường warm khác lượt đầu.

| Expected route, lượt sau | n | Mean (ms) | Median (ms) | P95 (ms) | Max (ms) |
| --- | --- | --- | --- | --- | --- |
| Overall | 30 | 1543.942 | 133.494 | 5385.458 | 9323.760 |
| STRUCTURED_CURRICULUM | 6 | 14.418 | 5.722 | 57.176 | 57.176 |
| STRUCTURED_GRADING | 5 | 5.223 | 5.237 | 5.942 | 5.942 |
| RAG_REGULATION | 15 | 3078.691 | 2514.022 | 9323.760 | 9323.760 |
| UNKNOWN | 4 | 6.320 | 6.739 | 6.961 | 6.961 |

RAG group có 14 generation và 1 K29 scope refusal. Một quan sát mỗi câu, không
SLA hay distribution tin cậy trên tập người dùng lớn.

## 6. Failure analysis và fixes

Tái hiện đủ 9 ca thất bại đầu qua TCP trước sửa, lưu
`phase7_failed_case_reproduction.json`; mỗi ca có đúng một primary category.

| Ca | Primary | Nguyên nhân / xử lý |
| --- | --- | --- |
| 009, 010 | A. routing | Thiếu “đổi sang thang 4”/letter + scale intent; integer extractor chưa normalize “điểm”. Thêm rule nhỏ và normalize integer branch. |
| 013, 015, 016, 019 | A. routing | Thiếu co-occurrence concepts về graduation/English và GPA policy. Thêm deterministic rule giới hạn miền. |
| 017, 018 | H. expected-label problem | Đáp án 5,0/10 đúng nguồn nhưng labels chỉ có “5,0 điểm”; bổ sung cách viết tương đương, không đổi threshold. |
| 023 | H. expected-label problem | Matcher không cho intervening nouns; yêu cầu đồng thời “học lại” AND “đến khi đạt”, giữ cùng factual policy. |

7 failing offline tests đã tái hiện trước sửa (6 intent + integer lookup), rồi
pass sau sửa; có negative tests cho personal data/general English và exact
8.55 absent score. Không đổi citation/concrete-value/scope/sufficiency validators,
prompt, corpus, top_k, embedding, vector index hoặc frontend architecture.

Code ứng dụng chỉ sửa routing/service.py và structured/query_service.py.
Không thêm endpoint, dependency hoặc feature lớn. `phase7_failure_analysis.json`
lưu cả primary classification, reproduction, root cause và decision.

## 7. Hồi quy và provider failures bổ sung

- Full backend **292 passed**, zero failed/skipped (255 cũ + 37 tests mới).
- API/provider/advisor/routing/retrieval/evaluation groups: **220 passed**.
- Focused routing/E2E tests: 57 passed; focused related groups: 194 passed.
- Historical routing dataset trước/sau: **36/36**; artifacts riêng Phase 7.
- Historical retrieval 40 câu: **Hit@5 = 1.0, MRR = 0.864286**;
  Hit@1 0.771429, Hit@3 0.971429, FactRecall@5 1.0. Không thay retriever/corpus.
- compileall backend/scripts, pip check, git diff --check: pass.

Chạy thêm bộ 44 câu lịch sử qua TCP sau hardening, không overwrite lịch sử:
`phase7_historical_answer_tcp_regression.json`. **41/44 automated pass**;
HTTP completion 42/44, observed route đúng 42/42 completed (all-case metric
42/44 vì hai provider failures không có actual route), structured 100%, RAG
literal coverage 86.1111% gồm provider failures trong denominator.
Citation valid trên các answered cases 100%; không unsafe unsupported answer.
Không tuyên bố lượt này tái lập nguyên vẹn mọi metric 100% Phase 4.9.1.

- ans-rag-03: **H. expected-label problem**. Answer nói chứng chỉ/thi đầu ra
  tiếng Anh và B2/VSTEP bậc 4, source đúng, nhưng cụm “chuẩn đầu ra ngoại ngữ”
  không liền nhau. Tái hiện; human review xác nhận supported meaning. Giữ
  nguyên label lịch sử và raw FAIL, không nới production validator.
- ans-rag-17/18: **G. provider**. HTTP 429, không answer/raw payload. Exact
  quota window không được public API expose, nên không suy đoán RPM/RPD.
  Tái hiện riêng sau đó trả HTTP 200/PASS không đổi cấu hình; giữ artifact
  `phase7_historical_failure_reproduction.json`, không merge để che 429.

Không có unexplained critical failure; transient provider availability vẫn là
rủi ro demo, không phải lý do automatic failover hoặc quota workaround.

## 8. Frontend, browser và preflight

Frontend **15 tests passed**, production build thành công. Không lint configured,
không thêm test framework. Source/build vẫn React 19.3 + Vite 8.3.

Chrome native qua Computer Use đã xác nhận page load, curriculum, grading,
unverified warning, simple RAG và graduation RAG, loading + disabled send,
answer/source metadata. User input liên tục xuất hiện trong cửa sổ nên **dừng
automation theo skill computer-use**, tránh ghi đè: optional browser smoke
**4/5 case groups**, chưa hoàn tất unsupported case/DevTools console trong
Phase 7. Không claim console sạch hoặc mobile đã được retest ở lượt này.
Responsive/console full verification trước đó là bằng chứng Phase 6, không
được đổi ngày thành Phase 7.

Kiểm tra TCP riêng cuối: CORS OPTIONS 200, POST unsupported 200/UNKNOWN,
provider null, sources trống, UUID request ID hợp lệ, allowed origin chính xác,
X-Request-ID exposed. Public UI không hiển thị ID ở câu thành công theo thiết kế.

`scripts/demo_preflight.py`: PASS Python/dependencies/files/manifest/CSV,
Ollama reachability, embedding model installed, Chroma existing collection
(56 records), provider/model/key presence, frontend/env/limits/CORS.
WARN nguồn grading unverified và corpus chưa fully verified. Không generation,
embedding, indexing, tải model, reset/create collection. Preflight không chứng
minh generation access/quota; phải thử một câu RAG trước buổi demo.

## 9. Git / secret checks

Đã kiểm tra ignore và không tracked: `.env`, `frontend/.env.local`, Chroma,
raw PDF/DOCX/TXT, node_modules, frontend/dist. Tests/docs/evaluation datasets
vẫn trackable. Whitelist các result artifacts Phase 7 theo từng file, không
unignore toàn bộ generated directory. File AGENTS/skills local giữ nguyên.

Exact configured Gemini key và recognizable key pattern được scan trong
repository publishable files + frontend build: **0 matches**; không in key.
Kiểm tra cuối gồm artifacts mới để bảo đảm không có raw prompts/reasoning/key.
Không commit/push trong task Phase 7; historical Phase 3–6 artifacts không sửa.

## 10. Demo readiness và giới hạn còn lại

[demo-script.md](demo-script.md) chuẩn bị 10 câu: 4 curriculum (semester/credits/
prerequisite/prior), 1 grading, 4 RAG (simple/multi-fact/graduation/citation),
1 safe refusal. Ghi hành vi/source và latency thực đo, không hard-code wording.

**Sẵn sàng university-demo local có điều kiện**: chạy preflight, kiểm tra một
generation và quota trước trình bày, đối chiếu nguồn gốc, trình bày unverified
warning. Không production readiness; không đảm bảo quota/latency/accuracy ngoài
dataset. Browser smoke cuối còn partial do user interaction, cần người dùng
kiểm tra unsupported + console nếu cần full UI sign-off.

Giới hạn: dataset nhỏ và có paraphrases cùng facts; literal checks có thể
false-negative/false-positive và không bind facts vào từng mệnh đề; cited-page
oracle yếu hơn selected chunks; nguồn chưa fully verified; per-case sample
nhỏ; cold-start và 429; không memory/auth/streaming. Browser abort không hủy
synchronous backend work. Không mở rộng domain hoặc nới safety để đạt điểm.

Completion gate: 30/30 formal cases recorded; all initial failures reproduced
and explained; current Phase 7 run passes; no secret/unsafe unsupported answer;
historical routing/retrieval intact; frontend/backend tests/build pass; demo
set + preflight prepared; residual risks explicitly documented.

PHASE 7 COMPLETE
