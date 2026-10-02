const examples = [
  ['Chương trình đào tạo', 'Môn Kiến trúc và thiết kế phần mềm học ở học kỳ nào?'],
  ['Điều kiện tốt nghiệp', 'Điều kiện công nhận tốt nghiệp là gì?'],
  ['Quy đổi điểm', 'Điểm 8.5 quy đổi sang thang 4 là bao nhiêu?'],
  ['Đăng ký học phần', 'Sinh viên được đăng ký tối đa bao nhiêu tín chỉ?'],
];

export default function ExampleQuestions({ onSelect }) {
  return <div className="examples" aria-label="Câu hỏi gợi ý">{examples.map(([label, question]) =>
    <button key={label} type="button" onClick={() => onSelect(question)}>
      <span>{label}</span><strong>{question}</strong><span className="example-arrow" aria-hidden="true">↗</span>
    </button>)}</div>;
}
