# Phase 4.9.1 — Gemini reliability and citation hardening

## 1. Retry architecture

`GeminiRetryRunner` is injected into the Gemini adapter. It surrounds only
`model.invoke` with identical prompt messages on every attempt. The installed
LangChain integration/SDK is configured with one attempt; the application adds
at most two retries. There is no model substitution or provider failover.
No new dependency was required in this phase.

Configuration added:

```dotenv
GEMINI_MAX_RETRIES=2
GEMINI_RETRY_BASE_SECONDS=1.0
GEMINI_RETRY_MAX_DELAY_SECONDS=10.0
```

The model remains gemini-3.1-flash-lite in both experiments. Temperature 0,
768 output tokens, evidence, questions and expected labels remain unchanged.
The application still defaults to Ollama; the benchmark overrides only its own
process. The local .env is not modified and remains ignored by Git.

## 2. Error classification and bounded waits

Retryable: HTTP 408/429/500/502/503/504, timeout and transient transport errors.
An explicit daily quota indication is not considered transient. Permanent
authentication, invalid request, unsupported model and unknown SDK errors are
not retried. Parsing/malformed output, empty content, safety block, citation,
concrete-value, scope and sufficiency checks are outside transport retries.

Backoff defaults to 1 then 2 seconds. A valid numeric or HTTP-date Retry-After,
or google.rpc.RetryInfo delay, is preferred. A requested delay above the cap
stops safely rather than waiting indefinitely or retrying earlier than instructed.
No jitter dependency was introduced. The timeout is per attempt: the worst case
may include three timeouts plus bounded waits, not a guaranteed 60-second total.

Diagnostics export only category, HTTP code, attempt count, timing, wait and
quota indication booleans. No raw exception messages, keys or provider payloads
are retained. The policy follows Google's documented recommendation for bounded
[transient-error backoff](https://ai.google.dev/gemini-api/docs/troubleshooting).

## 3. ans-rag-05 citation root cause

Phase 4.9 rejected final text was redacted, so its original exact marker cannot
be recovered. We do not retrospectively claim proof of its specific formatting.

The unchanged-prompt Phase 4.9.1 run reproduced the rejection. The final answer
contained a supported passing threshold, but ended with **[Nguồn 1, Nguồn 2]**.
The unchanged regex found zero valid markers because each marker must contain
one source number. Exact category: **B — malformed marker** (model instruction
format failure), not a missing source or an overly strict source-identity check.
The three deterministic source identities were available in the evidence.

The smallest prompt clarification was appended to rule 6: one source number
per marker; use `[Nguồn 1] [Nguồn 2]`, not the combined form. All other prompt
rules remain unchanged. No regex normalization or validator modification was
made. A regression test proves combined markers still fail and separate markers
pass. The final text of this diagnostic case is saved only after the unchanged
cleanliness guard; no thinking trace is stored.

## 4. Focused 12-question experiments

Both experiments use exactly the saved Phase 4.7 normalized evidence used in
Phase 4.8/4.9. Corpus and retrieval are not changed or re-run in focused cases.

| Metric | Retry only, original prompt | Retry + format clarification |
|---|---:|---:|
| Execution completion | 12/12 | 12/12 |
| Accepted generation | 11/12 (91.67%) | 12/12 (100%) |
| Required-fact coverage | 83.33% | 100% |
| Citation validity, all cases | 91.67% | 100% |
| Citation validity, accepted answers | 100% | 100% |
| Empty output | 0 | 0 |
| Model-caused safe fallback / false refusal | 1 | 0 |
| Explicit model refusal | 0 | 0 |
| Validation rejection | 1 citation | 0 |
| Detected hallucination | 0 | 0 |
| Reasoning/system/context leakage | 0/0/0 | 0/0/0 |
| Provider calls | 13 | 12 |
| Failed provider attempts | 1 HTTP 503 | 0 |
| Terminal provider errors | 0 | 0 |
| Retries attempted/succeeded/exhausted | 1/1/0 | 0/0/0 |
| Gate passed | No | Yes |

Original-prompt fact coverage also missed ans-rag-16's literal expected phrase;
an accepted answer is not automatically perfect fact coverage. Rejected output
counts as zero fact coverage. A provider failure is never a model false refusal.

| Generation latency | Original prompt | Clarified prompt |
|---|---:|---:|
| Average | 3.945 s | 3.482 s |
| Median | 2.489 s | 3.229 s |
| P95 | 10.891 s | 5.256 s |
| Maximum | 14.763 s | 5.409 s |

Provider timing (including any backoff), average/median/P95/max:

- Original prompt, successful first attempt: 2.961/2.419/5.917/7.723 s.
- Original prompt, requiring retry: 14.759 s for all four statistics (one case).
- Original prompt, overall: 3.944/2.489/10.889/14.759 s.
- Clarified prompt, first-attempt and overall: 3.481/3.229/5.255/5.408 s.
- Clarified prompt, requiring retry: not applicable (zero cases), not zero latency.

The original and clarified runs are saved separately:
phase491_gemini_generation_benchmark.json and
phase491_gemini_citation_clarification_benchmark.json. Both store prompt hashes.
Phase 4.9 partial results remain untouched.

## 5. Full unchanged 44-question evaluation

Only after the clarified focused run passed the existing gate, the full dataset
was evaluated and saved to phase491_gemini_answer_results.json.

| Full metric | Qwen3 8B, Phase 4.8 | Gemini 3.1, Phase 4.9.1 |
|---|---:|---:|
| Questions completed | 44/44 | 44/44 |
| Routing accuracy | 100% | 100% |
| Structured fact accuracy | 100% | 100% |
| RAG required-fact coverage | 80.56% | 100% |
| Citation validity | 100% | 100% |
| Refusal accuracy | 100% | 100% |
| False refusals | 0 | 0 |
| Detected hallucination/leakage | 0 | 0 |
| RAG average latency | 91.132 s | 8.745 s |
| RAG median latency | 92.806 s | 3.744 s |
| RAG P95 latency | 116.997 s | 31.222 s |
| RAG maximum latency | 160.379 s | 60.036 s |

The historical focused Qwen8 benchmark had 100% accepted generation, 75% fact
coverage and 92.385 s average latency. Gemini's clarified focused run reached
100%/100% and 3.482 s. These are measured results, not a general provider-quality
claim. Qwen's historical prompt differs only by the newly documented citation
format clarification; byte-identical prompt fairness is not claimed.

Full provider reliability: 18 generation requests, 20 API calls, 16 successful
first attempts, 2 calls requiring retry, 2 retries successful, no exhaustion,
no terminal errors. Attempt error rate: 2/20 (10%); terminal request-error rate:
0/18 (0%). Retry success: 2/2 (100%), a small sample, not an availability SLA.
Both errors were HTTP 503. No 429, Retry-After or quota/daily-limit indication
was observed. No permanent free-tier limit or eligibility can be inferred.

Provider latency average/median/P95/max:

- Successful first attempt: 5.309/3.368/15.447/25.994 s.
- Requiring retry: 34.964/34.964/57.403/59.896 s.
- Overall including backoff: 8.604/3.598/31.079/59.896 s.

The slowest request spent approximately 55 seconds on a failed 503 attempt,
then waited 1 second and succeeded on the second attempt. Reliability improved,
but long-tail latency remains a UX risk.

Full RAG breakdown, milliseconds (P95 linear interpolation):

| Stage | Average | Median | P95 | Maximum |
|---|---:|---:|---:|---:|
| Local retrieval | 139.363 | 140.261 | 148.764 | 149.076 |
| Prompt construction | 0.342 | 0.321 | 0.448 | 0.461 |
| Provider round trip including retry | 8603.948 | 3598.015 | 31079.291 | 59895.788 |
| Validation remeasurement | 0.331 | 0.299 | 0.526 | 0.578 |
| Total RAG request | 8745.032 | 3743.970 | 31222.424 | 60036.155 |

Validation timing is a remeasurement after the actual service validation, not
instrumentation of the original validation call. Focused cases have no live
retrieval timing. Automated literal fact/concrete-value checks do not prove
general semantic correctness or absence of all hallucinations.

## 6. Regression and changed files

Provider/retry/citation/advisor/evaluation coverage is included in the full
backend suite: 227 passed, zero failures or skips. compileall, pip check and
git diff --check passed (only Git CRLF notices). Routing remains 36/36, and retrieval remains Hit@1
0.771429, Hit@3 0.971429, Hit@5 1.0, MRR 0.864286, FactRecall@5 1.0.
The regression artifacts are phase491_routing_regression.json and
retrieval_regression_phase491.json. No embeddings/index/corpus changes were made.

Created in this phase: advisor/gemini_retry.py, evaluation/gemini.py,
test_gemini_retry.py, test_gemini_citation_diagnostic.py,
scripts/evaluate_gemini_reliability.py, this report and five Phase 4.9.1 artifacts.
Modified: config.py, gemini.py, prompts.py (one rule), evaluate_gemini.py,
evaluate_answers.py (safe diagnostics), .env.example, .gitignore, architecture.md.
Earlier uncommitted Phase 4.9 files were preserved; no commit/push performed.

## 7. Recommendation and API readiness

Recommend Gemini 3.1 Flash Lite as the primary-provider candidate for the next
local-demo API phase, based on these measurements, with public documents only.
Keep Qwen3 8B as an explicit/manual local fallback candidate: it is reliable but
slow on the target laptop. Do not activate automatic failover. Application
defaults remain Ollama and require deliberate configuration for Gemini.

There is no blocker to proposing the next API phase, but this phase does NOT
implement or validate a chat HTTP endpoint or frontend. Next work requires
approval and should address async execution of blocking inference, timeout/503
UX, safe HTTP error mapping and the external-provider privacy boundary. Residual
risks include provider quota/availability, long-tail latency, small evaluation
sample, literal matching limits and irrecoverable original Phase 4.9 rejected
text. No primary-provider rollout or permanent free quota is claimed.

PHASE 4.9.1 COMPLETE
