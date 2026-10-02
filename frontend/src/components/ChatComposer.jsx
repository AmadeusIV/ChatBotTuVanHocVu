export default function ChatComposer({ value, onChange, onSubmit, pending, maxLength, inputRef, onCancel }) {
  const count = Array.from(value).length;
  const invalid = !value.trim() || count > maxLength;
  return <form className="composer" onSubmit={onSubmit}>
    <label htmlFor="question">Câu hỏi của bạn</label>
    <div className="composer-input">
      <textarea id="question" ref={inputRef} value={value} rows={2} placeholder="Hỏi về chương trình đào tạo, quy chế hoặc quy đổi điểm…"
        onChange={event => onChange(event.target.value)}
        aria-describedby="composer-hint" aria-invalid={count > maxLength}
        onKeyDown={event => {
          if (event.key === 'Enter' && !event.shiftKey && !event.nativeEvent.isComposing) {
            event.preventDefault();
            if (!pending && !invalid) onSubmit(event);
          }
        }} />
      <button type="submit" className="send-button" disabled={pending || invalid}>Gửi <span aria-hidden="true">↑</span></button>
    </div>
    <div className="composer-footer">
      <span id="composer-hint">Enter để gửi · Shift + Enter để xuống dòng</span>
      {count >= maxLength * .8 && <span className={count > maxLength ? 'over-limit' : ''} aria-live="polite">{count}/{maxLength}</span>}
      {pending && <button type="button" className="cancel-button" onClick={onCancel}>Dừng chờ</button>}
    </div>
  </form>;
}
