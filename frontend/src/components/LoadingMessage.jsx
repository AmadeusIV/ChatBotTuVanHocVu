export default function LoadingMessage({ longWait }) {
  return <div className="loading-message" role="status">
    <span className="loading-dot" aria-hidden="true" />
    {longWait ? 'Đang xử lý, vui lòng chờ thêm một chút…' : 'Đang tra cứu thông tin học vụ…'}
  </div>;
}
