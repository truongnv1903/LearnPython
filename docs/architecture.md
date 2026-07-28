# Kiến trúc

React/Vite gọi REST API FastAPI qua `/api/v1`. FastAPI dùng SQLAlchemy với
SQLite local hoặc PostgreSQL khi đặt `DATABASE_URL`. JWT xác thực và RBAC tập
trung cho ba vai trò `ADMIN`, `TEACHER`, `STUDENT`. Token chứa
`token_version`; đổi/reset mật khẩu, đổi vai trò, khóa hoặc xóa mềm tài khoản
sẽ làm mọi token cũ mất hiệu lực.

## Tài khoản và phạm vi dữ liệu

- `users` lưu danh tính, vai trò, trạng thái khóa, `deleted_at` và phiên bản
  token; API không bao giờ trả `password_hash`.
- `teacher_student_assignments` gán mỗi học sinh cho tối đa một giáo viên và
  lưu tên lớp. Mọi truy vấn danh sách, bài nộp và chấm điểm của giáo viên đều
  lọc qua bảng này; ID do frontend gửi không quyết định quyền.
- `account_audit_logs` ghi người thực hiện, tài khoản đích, request ID, IP và
  ảnh chụp các trường không nhạy cảm trước/sau thay đổi.
- Xóa tài khoản là xóa mềm để giữ bài làm, điểm, tiến độ và audit log. Admin
  không thể tự khóa/tự xóa/tự đổi vai trò, và hệ thống bảo vệ Admin hoạt động
  cuối cùng.

## Mô hình nội dung

- `levels` → `lessons`
- `lessons` → `lesson_examples`, `exercises`, `lesson_sources`
- `exercises` → `practice_attempts` cho bài luyện tập
- `exercises` → `submissions` cho bài tập về nhà
- `lesson_progress` lưu trạng thái mở khóa của học sinh

Mỗi bài xuất bản có 6 ví dụ, 7 bài luyện tập có thể chạy lại, đúng 1 homework
chỉ nộp một lần và ít nhất 2 nguồn. Unique constraint
`(exercise_id, student_id)` trong `submissions` là lớp bảo vệ cuối cùng chống
nộp lặp/race condition.

## Chạy code

Runner local phân tích AST, chặn import/file/network cùng các built-in nguy hiểm,
chạy Python isolated với giới hạn thời gian, CPU và bộ nhớ. Đây là runner dành
cho development/lớp học local. Production phải tách việc chạy code sang worker
hoặc container không có network, filesystem chỉ đọc, user không phải root và
giới hạn tài nguyên ở mức hệ điều hành.

## Nguồn tham khảo

Nguồn chỉ chấp nhận HTTPS. Domain ưu tiên được kiểm tra chính xác theo allowlist;
domain khác cần giáo viên duyệt. Script kiểm tra phân giải DNS, chặn IP
private/link-local, giới hạn redirect và dùng request `HEAD` để không tải nội
dung lớn. Xóa nguồn qua API là soft delete.

## Dữ liệu cũ

Bootstrap v2 nâng cấp database prototype theo hướng không mất dữ liệu. Bảng
submission cũ được giữ ở `legacy_submissions`; bài nộp, điểm, nhận xét và trạng
thái khóa được chuyển sang homework mới. Migration Alembic `0001` đã được đóng
băng, `0002` mô tả schema nội dung có cấu trúc, còn `0003` bổ sung RBAC quản
lý tài khoản, phân công giáo viên–học sinh và audit log mà không đổi vai trò
của tài khoản cũ.
