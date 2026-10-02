import SourceList from './SourceList';

const routeLabels = {
  STRUCTURED_CURRICULUM: 'Chương trình đào tạo', STRUCTURED_GRADING: 'Quy đổi điểm',
  RAG_REGULATION: 'Quy định học vụ', UNKNOWN: 'Không đủ dữ liệu',
};

export default function ChatMessage({ message }) {
  const user = message.role === 'user';
  return <article className={`message ${user ? 'user-message' : 'assistant-message'} ${message.status === 'error' ? 'error-message' : ''}`}>
    <div className="message-label">{user ? 'Bạn' : 'Trợ lý học vụ'}</div>
    <div className="message-content">{message.content}</div>
    {!user && message.route && <div className="message-info">
      <span className="route-badge">{routeLabels[message.route]}</span>
      {message.provider && <span>{message.provider === 'gemini' ? 'Gemini' : 'Mô hình cục bộ'}</span>}
      {message.responseTime != null && <span>Phản hồi trong {(message.responseTime / 1000).toFixed(1)} giây</span>}
    </div>}
    {!user && <SourceList sources={message.sources || []} />}
    {message.status === 'error' && message.requestId && <details className="error-detail"><summary>Chi tiết hỗ trợ</summary><p>Mã yêu cầu: {message.requestId}</p></details>}
  </article>;
}
