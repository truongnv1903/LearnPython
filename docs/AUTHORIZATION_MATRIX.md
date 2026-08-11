# Ma trận xác thực và phân quyền

Ngày xác minh: 2026-07-29. Backend là nguồn cưỡng chế quyền; việc ẩn navigation
hoặc nút ở frontend chỉ phục vụ trải nghiệm.

Ký hiệu: **Cho phép**, **Từ chối (401)** khi chưa xác thực, **Từ chối (403)**
khi đã xác thực nhưng sai vai trò; **Theo phạm vi** nghĩa là backend phải xác
minh assignment/ownership từ database.

| Chức năng | API | Admin | Giáo viên | Học sinh |
|---|---|---|---|---|
| Đăng nhập | `POST /auth/login` | Cho phép nếu active | Cho phép nếu active | Cho phép nếu active |
| Xem identity/hồ sơ bản thân | `GET /auth/me`, `GET /profile` | Cho phép | Cho phép | Cho phép |
| Sửa hồ sơ bản thân | `PATCH /profile` | Cho phép | Cho phép | Từ chối (403) |
| Đổi mật khẩu bản thân | `PATCH /profile/password` | Cho phép | Cho phép | Từ chối (403) |
| Liệt kê/xem tài khoản | `GET /accounts`, `GET /accounts/{id}` | Cho phép | Từ chối (403) | Từ chối (403) |
| Tạo/sửa/xóa tài khoản | `POST /accounts`, `PATCH/DELETE /accounts/{id}` | Cho phép, có invariant admin cuối | Từ chối (403) | Từ chối (403) |
| Reset password/khóa tài khoản | `PATCH /accounts/{id}/password`, `/status` | Cho phép, không tự reset/khóa | Từ chối (403) | Từ chối (403) |
| Xem audit tài khoản | `GET /accounts/audit-logs` | Cho phép | Từ chối (403) | Từ chối (403) |
| Xem học sinh được giao | `GET /teachers/me/students[/{id}]` | Từ chối theo route role | Theo phạm vi | Từ chối (403) |
| Sửa/reset/khóa học sinh | `PATCH /teachers/me/students/{id}[/password|/status]` | Từ chối theo route role | Theo phạm vi | Từ chối (403) |
| Học/chạy bài/nộp bài | `/student/*` | Từ chối (403) | Từ chối (403) | Cho phép với chính dữ liệu của mình |
| Dashboard/bài nộp/chấm điểm | `/teacher/dashboard`, `/teacher/submissions*` | Từ chối theo route role | Theo phạm vi | Từ chối (403) |
| Quản lý nội dung/nguồn | `/teacher/content-*`, `/teacher/lessons/*`, `/teacher/sources/*` | Từ chối theo route role hiện tại | Cho phép | Từ chối (403) |

## Quy tắc theo trường và phạm vi

| Actor | Có thể thay đổi | Không thể gán qua request |
|---|---|---|
| Admin | Identity, role, trạng thái, assignment/lớp; reset password người khác | Tự đổi role, tự khóa/xóa, tự reset password qua API admin; xóa admin active cuối |
| Giáo viên | Identity bản thân; identity/trạng thái/password học sinh được phân công | Role, owner/teacher assignment, dữ liệu học sinh ngoài phạm vi |
| Học sinh | Không có API sửa account; chỉ tạo dữ liệu học tập cho chính user trong token | User ID, role, permission, account identity, bài làm của học sinh khác |

## Cơ chế cưỡng chế và test

- JWT lấy `sub` và `token_version`; backend tải lại user, kiểm tra active và
  deleted trước mỗi request được bảo vệ.
- `ROLE_PERMISSIONS` là mapping capability tập trung cho quản lý tài khoản;
  dependencies `Student`/`Teacher` bảo vệ API học tập theo vai trò.
- Teacher scope được ràng buộc bằng `teacher_student_assignments`, không nhận
  ownership từ client. Truy cập ID ngoài scope trả 404 để hạn chế dò tài nguyên.
- Strict Pydantic DTO dùng `extra="forbid"` ngăn mass assignment.
- Test bao phủ unauthenticated/invalid/expired token, đúng/sai role, IDOR,
  mass assignment, revoke session, last-admin invariant, teacher grading scope
  và không lộ `password_hash`.

