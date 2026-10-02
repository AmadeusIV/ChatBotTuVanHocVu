import { useEffect, useRef, useState } from 'react';
import { ChatApiError, sendMessage } from '../api/chatApi';
import ChatMessage from '../components/ChatMessage';
import ChatComposer from '../components/ChatComposer';
import LoadingMessage from '../components/LoadingMessage';
import ExampleQuestions from '../components/ExampleQuestions';

const configuredLimit = Number(import.meta.env.VITE_CHAT_MAX_MESSAGE_LENGTH || 2000);
const maxLength = Number.isInteger(configuredLimit) && configuredLimit > 0 ? configuredLimit : 2000;

export default function ChatPage() {
  const [messages, setMessages] = useState([]);
  const [value, setValue] = useState('');
  const [pending, setPending] = useState(false);
  const [longWait, setLongWait] = useState(false);
  const controller = useRef(null);
  const inputRef = useRef(null);
  const bottomRef = useRef(null);

  useEffect(() => () => controller.current?.abort(), []);
  useEffect(() => {
    if (!messages.length) return;
    const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    bottomRef.current?.scrollIntoView({ behavior: reducedMotion ? 'auto' : 'smooth', block: 'end' });
  }, [messages, pending]);
  useEffect(() => {
    if (!pending) { setLongWait(false); return; }
    const timer = setTimeout(() => setLongWait(true), 8000);
    return () => clearTimeout(timer);
  }, [pending]);

  async function submit(event) {
    event.preventDefault();
    const text = value.trim();
    // Ref guard prevents duplicate submits before React's next render.
    if (!text || controller.current || Array.from(text).length > maxLength) return;
    const request = new AbortController();
    controller.current = request;
    setPending(true);
    setValue('');
    setMessages(previous => [...previous, { id: crypto.randomUUID(), role: 'user', content: text }]);
    try {
      const result = await sendMessage(text, { signal: request.signal });
      setMessages(previous => [...previous, { id: crypto.randomUUID(), role: 'assistant', content: result.answer, status: 'success', ...result }]);
    } catch (error) {
      const aborted = error?.name === 'AbortError';
      setMessages(previous => [...previous, { id: crypto.randomUUID(), role: 'assistant', status: aborted ? 'cancelled' : 'error',
        content: aborted ? 'Đã dừng chờ phản hồi. Bạn có thể gửi câu hỏi khác.' : error instanceof ChatApiError ? error.message : 'Không thể xử lý yêu cầu. Vui lòng thử lại sau.',
        requestId: error instanceof ChatApiError ? error.requestId : null }]);
    } finally {
      controller.current = null;
      setPending(false);
      inputRef.current?.focus();
    }
  }

  return <>
    <header className="site-header"><div className="header-inner">
      <div className="brand"><span className="brand-mark" aria-hidden="true">VLU</span><div><strong>Tư vấn học vụ</strong><span>Academic Advising Chatbot</span></div></div>
      <span className="session-note">Phiên tạm thời</span>
    </div></header>
    <main className="chat-layout">
      <div className="scope"><span className="scope-dot" aria-hidden="true" />Đại học Văn Lang <span> / </span>Kỹ thuật phần mềm · K30</div>
      {!messages.length && <section className="welcome">
        <span className="eyebrow">TRỢ LÝ HỌC VỤ CỦA BẠN</span>
        <h1>Cùng bạn hiểu rõ<br />hành trình học tập.</h1>
        <p>Tra cứu chương trình đào tạo, quy chế và thông tin học vụ.<br className="desktop-break" /> Câu trả lời đi kèm nguồn để bạn đối chiếu.</p>
        <ExampleQuestions onSelect={question => { setValue(question); inputRef.current?.focus(); }} />
      </section>}
      <section className="conversation" aria-label="Cuộc trao đổi" aria-live="polite" aria-busy={pending}>
        {messages.map(message => <ChatMessage key={message.id} message={message} />)}
        {pending && <LoadingMessage longWait={longWait} />}
        <div ref={bottomRef} />
      </section>
      <div className="composer-wrap"><ChatComposer value={value} onChange={setValue} onSubmit={submit} pending={pending}
        maxLength={maxLength} inputRef={inputRef} onCancel={() => controller.current?.abort()} />
        <p className="disclaimer">Thông tin mang tính hỗ trợ. Hãy đối chiếu nguồn và liên hệ đơn vị phụ trách khi cần xác nhận.</p>
      </div>
    </main>
    <footer className="site-footer">Không lưu lịch sử sau khi tải lại trang · Mỗi câu hỏi được xử lý độc lập</footer>
  </>;
}
