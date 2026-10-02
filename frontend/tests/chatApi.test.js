import test from 'node:test';
import assert from 'node:assert/strict';
import { ChatApiError, safeSourceUrl, sendMessage } from '../src/api/chatApi.js';

const requestId = '3812a519-0131-40ec-a822-a41c908f922f';
const result = { answer: 'Điểm đạt từ 5,0 [Nguồn 1].', route: 'RAG_REGULATION', provider: 'gemini', response_time_ms: 3400,
  sources: [{ title: 'Quy chế đào tạo', document_id: 'regulation', page_number: 7, source_url: 'https://example.org/regulation', provenance_type: 'official_document' }] };
const respond = (body, status = 200) => async () => new Response(JSON.stringify(body), { status, headers: { 'X-Request-ID': requestId } });

test('sends only trimmed Vietnamese message to configurable FastAPI URL', async () => {
  let captured;
  const signal = new AbortController().signal;
  const answer = await sendMessage('  GPA là gì?  ', { baseUrl: 'http://localhost:8000/', signal,
    fetchImpl: async (url, init) => { captured = { url, init }; return respond(result)(); } });
  assert.equal(captured.url, 'http://localhost:8000/api/chat');
  assert.deepEqual(JSON.parse(captured.init.body), { message: 'GPA là gì?' });
  assert.equal(captured.init.credentials, 'omit');
  assert.equal(captured.init.signal, signal);
  assert.equal(answer.requestId, requestId);
  assert.equal(answer.sources[0].page_number, 7);
  assert.equal(answer.sources[0].cohort, null);
});
test('structured response preserves null provider and removes diagnostics', async () => {
  const answer = await sendMessage('Q', { fetchImpl: respond({ ...result, route: 'STRUCTURED_GRADING', provider: null, debug: { prompt: 'private' } }) });
  assert.equal(answer.provider, null);
  assert.equal(answer.debug, undefined);
});
test('empty input never invokes fetch', async () => {
  let called = false;
  await assert.rejects(sendMessage(' \n ', { fetchImpl: () => { called = true; } }), ChatApiError);
  assert.equal(called, false);
});
for (const status of [422, 429, 503, 504, 500, 502]) {
  test(`HTTP ${status} never renders untrusted error payload`, async () => {
    await assert.rejects(sendMessage('Q', { fetchImpl: respond({ detail: 'Lỗi API key=secret C:\\private Traceback' }, status) }), error => {
      assert.equal(error.status, status);
      assert.equal(error.requestId, requestId);
      assert.doesNotMatch(error.message, /secret|Traceback|private/);
      return true;
    });
  });
}
test('uses known safe Vietnamese backend detail', async () => {
  const detail = 'Hệ thống AI đang tạm thời bận. Vui lòng thử lại sau.';
  await assert.rejects(sendMessage('Q', { fetchImpl: respond({ detail }, 503) }), error => error.message === detail);
});
test('network and invalid JSON fail safely', async () => {
  await assert.rejects(sendMessage('Q', { fetchImpl: async () => { throw Error('secret'); } }), error => error instanceof ChatApiError && !error.message.includes('secret'));
  await assert.rejects(sendMessage('Q', { fetchImpl: async () => new Response('Traceback secret', { status: 500 }) }), error => error instanceof ChatApiError && !error.message.includes('secret'));
});
test('malformed success response is rejected', async () => {
  await assert.rejects(sendMessage('Q', { fetchImpl: respond({ ...result, provider: 'unknown' }) }), ChatApiError);
  await assert.rejects(sendMessage('Q', { fetchImpl: respond({ ...result, sources: null }) }), ChatApiError);
});
test('abort stays distinct from provider errors', async () => {
  const controller = new AbortController(); controller.abort();
  await assert.rejects(sendMessage('Q', { signal: controller.signal, fetchImpl: async (_, { signal }) => signal.throwIfAborted() }), error => error.name === 'AbortError');
});
test('source links allow http(s) only and never manufacture missing links', () => {
  for (const input of [null, '', 'javascript:alert(1)', 'data:text/html,test', 'file:///private', '/internal', 'https://user:secret@example.org']) assert.equal(safeSourceUrl(input), null);
  assert.equal(safeSourceUrl('https://example.org/regulation'), 'https://example.org/regulation');
});
test('abort while reading response body remains cancellation', async () => {
  await assert.rejects(sendMessage('Q', { fetchImpl: async () => ({
    headers: new Headers(), ok: true,
    json: async () => { throw new DOMException('Cancelled', 'AbortError'); },
  }) }), error => error.name === 'AbortError');
});
