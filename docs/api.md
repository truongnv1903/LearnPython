# API

Swagger tương tác có tại `/docs`. Các endpoint bên dưới dùng prefix `/api/v1`.

## Xác thực và khóa học

- `POST /auth/login`, `GET /auth/me`
- `GET /profile` — cả ba vai trò; học sinh chỉ đọc
- `PATCH /profile`, `PATCH /profile/password` — Admin/Giáo viên
- `GET /levels`
- `GET /levels/{level_id}/lessons`
- `GET /lessons/{lesson_id}`
- `GET /lessons/{lesson_id}/sources`
- `GET /lessons/{lesson_id}/examples`
- `GET /lessons/{lesson_id}/examples/{example_id}`
- `GET /lessons/{lesson_id}/exercises`
- `GET /exercises/{exercise_id}`

Học sinh chỉ truy cập được bài có trạng thái `PUBLISHED`, đã được giáo viên
duyệt và đã mở theo tiến độ trong level.

## Quản trị tài khoản

Chỉ Admin được dùng:

- `GET /accounts`, `POST /accounts`
- `GET /accounts/{account_id}`, `PATCH /accounts/{account_id}`
- `DELETE /accounts/{account_id}` — xóa mềm
- `PATCH /accounts/{account_id}/password`
- `PATCH /accounts/{account_id}/status`
- `GET /accounts/audit-logs`

Danh sách hỗ trợ `q`, `role`, `class_name`, `status`,
`managed_by_teacher_id`, `limit`, `offset`. DTO tạo/sửa/reset/trạng thái tách
riêng và từ chối field ngoài schema. Chi tiết request, response và mã lỗi nằm
trong [Account_Management_API.md](Account_Management_API.md).

## Học sinh

- `GET /student/dashboard`
- `GET /student/submissions`
- `POST /student/exercises/{exercise_id}/run`
- `GET /student/exercises/{exercise_id}/attempts`
- `POST /student/exercises/{exercise_id}/submit`

`/run` chỉ áp dụng cho bảy bài luyện tập có chính sách `UNLIMITED`; mỗi lần chạy
tạo một `practice_attempt`. `/submit` chỉ nhận bài `HOMEWORK` có chính sách
`SINGLE_SUBMISSION`. Nộp lần hai trả HTTP 409 với mã
`HOMEWORK_ALREADY_SUBMITTED`.

## Giáo viên

- `GET /teacher/dashboard`
- `GET /teacher/students`
- `GET /teacher/submissions`
- `PATCH /teacher/submissions/{submission_id}/grade`
- `GET /teacher/content-sources`
- `POST /teacher/lessons/{lesson_id}/sources`
- `PATCH /teacher/sources/{source_id}`
- `DELETE /teacher/sources/{source_id}` — vô hiệu hóa, không xóa vật lý
- `POST /teacher/sources/{source_id}/check`
- `PATCH /teacher/lessons/{lesson_id}/status`
- `GET /teacher/content-validation`
- `GET /teachers/me/students`
- `GET /teachers/me/students/{student_id}`
- `PATCH /teachers/me/students/{student_id}`
- `PATCH /teachers/me/students/{student_id}/password`
- `PATCH /teachers/me/students/{student_id}/status`

Các endpoint dashboard, học sinh, bài nộp, chấm bài và quản lý tài khoản học
sinh của giáo viên đều chỉ trả/cho phép thao tác với học sinh được phân công.
Đối tượng ngoài phạm vi trả `404` để không làm lộ sự tồn tại của tài khoản hay
bài nộp.

Gửi `Authorization: Bearer <token>` cho mọi endpoint cần đăng nhập. Các request
body từ chối field ngoài schema; học sinh không thể tự đặt loại bài, điểm,
student ID hoặc chính sách nộp.
