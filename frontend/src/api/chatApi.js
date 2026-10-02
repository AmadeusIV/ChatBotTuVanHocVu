const statusMessages = {
  422: 'Vui lòng kiểm tra lại nội dung câu hỏi.',
  429: 'Hệ thống đang đạt giới hạn sử dụng. Vui lòng thử lại sau.',
  503: 'Hệ thống AI đang tạm thời bận. Vui lòng thử lại sau.',
  504: 'Yêu cầu xử lý mất quá nhiều thời gian. Vui lòng thử lại.',
  500: 'Đã xảy ra lỗi hệ thống. Vui lòng thử lại sau.',
};
const safeDetails = new Set([
  'Dữ liệu yêu cầu không hợp lệ. Vui lòng kiểm tra câu hỏi.',
  'Câu hỏi vượt quá độ dài cho phép.',
  'Hệ thống AI đang đạt giới hạn yêu cầu. Vui lòng thử lại sau.',
  'Yêu cầu xử lý mất quá nhiều thời gian. Vui lòng thử lại.',
  'Dữ liệu tra cứu đang tạm thời không khả dụng. Vui lòng thử lại sau.',
  'Hệ thống AI đang tạm thời bận. Vui lòng thử lại sau.',
  'Hệ thống chưa tạo được câu trả lời an toàn. Vui lòng thử lại.',
  'Hệ thống gặp lỗi xử lý. Vui lòng thử lại sau.',
]);
const routes = new Set(['STRUCTURED_CURRICULUM', 'STRUCTURED_GRADING', 'RAG_REGULATION', 'UNKNOWN']);

export class ChatApiError extends Error {
  constructor(message, { status = null, requestId = null } = {}) {
    super(message);
    this.name = 'ChatApiError';
    this.status = status;
    this.requestId = requestId;
  }
}

export function safeSourceUrl(value) {
  try {
    const url = new URL(value);
    return ['http:', 'https:'].includes(url.protocol) && !url.username && !url.password ? url.href : null;
  } catch { return null; }
}

export async function sendMessage(message, {
  signal, fetchImpl = globalThis.fetch,
  baseUrl = import.meta.env?.VITE_API_BASE_URL || 'http://127.0.0.1:8000',
} = {}) {
  if (typeof message !== 'string' || !message.trim()) {
    throw new ChatApiError(statusMessages[422], { status: 422 });
  }
  let response;
  try {
    response = await fetchImpl(`${baseUrl.replace(/\/+$/, '')}/api/chat`, {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ message: message.trim() }), signal,
      credentials: 'omit',
    });
  } catch (error) {
    if (error?.name === 'AbortError') throw error;
    throw new ChatApiError('Không thể kết nối máy chủ. Vui lòng kiểm tra kết nối và thử lại.');
  }
  const id = response.headers.get('X-Request-ID');
  const requestId = typeof id === 'string' && /^[a-f0-9-]{36}$/i.test(id) ? id : null;
  let data;
  try { data = await response.json(); } catch (error) {
    if (error?.name === 'AbortError') throw error;
    data = null;
  }
  if (!response.ok) {
    throw new ChatApiError(safeDetails.has(data?.detail) ? data.detail :
      statusMessages[response.status] || 'Không thể xử lý yêu cầu. Vui lòng thử lại sau.',
    { status: response.status, requestId });
  }
  if (!data || typeof data.answer !== 'string' || !data.answer.trim() ||
      !routes.has(data.route) || !['gemini', 'ollama', null].includes(data.provider) ||
      !Number.isFinite(data.response_time_ms) || data.response_time_ms < 0 || !Array.isArray(data.sources)) {
    throw new ChatApiError('Phản hồi máy chủ không hợp lệ. Vui lòng thử lại.', { requestId });
  }
  const fields = ['document_id', 'title', 'source_url', 'provenance_type', 'program', 'cohort', 'version', 'effective_date'];
  const sources = data.sources.map(source => {
    if (!source || typeof source !== 'object') return {};
    const clean = Object.fromEntries(fields.map(field => [field, typeof source[field] === 'string' ? source[field] : null]));
    clean.page_number = Number.isInteger(source.page_number) && source.page_number > 0 ? source.page_number : null;
    return clean;
  });
  return { answer: data.answer, route: data.route, provider: data.provider,
    responseTime: data.response_time_ms, sources, requestId };
}
