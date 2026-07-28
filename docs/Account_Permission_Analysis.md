# Phân tích phân quyền quản lý tài khoản

Ngày rà soát: 2026-07-28.

## 1. Kiến trúc hiện tại

Ứng dụng gồm:

- Frontend React, TypeScript và Vite trong `frontend/`.
- Backend FastAPI trong `backend/app/`.
- SQLAlchemy 2 quản lý dữ liệu, Alembic quản lý migration.
- SQLite cho phát triển và PostgreSQL/Neon cho production.
- REST API dùng prefix `/api/v1`.
- Frontend giữ JWT trong `localStorage` và gửi bằng header
  `Authorization: Bearer <token>`.

Trước thay đổi RBAC, model `User` có username, password hash, họ tên, email,
role, `is_active` và ngày tạo. Hai role duy nhất là `TEACHER` và `STUDENT`.
Backend dùng dependency `require(role)` để chặn endpoint theo role.

## 2. Xác thực

`POST /api/v1/auth/login` kiểm tra bcrypt password hash rồi cấp JWT HS256.
Payload token hiện gồm:

- `sub`: ID user.
- `role`: role tại thời điểm cấp.
- `ver`: phiên bản token của user.
- `exp`: thời gian hết hạn.

`current_user` luôn nạp lại user từ database và từ chối token khi:

- token thiếu, sai chữ ký hoặc hết hạn;
- user không tồn tại, bị khóa hoặc soft delete;
- role trong database không hợp lệ;
- `ver` khác `users.token_version`.

Do đó đổi/reset mật khẩu, đổi role, khóa hoặc xóa tài khoản có thể vô hiệu hóa
mọi JWT cũ bằng cách tăng `token_version`.

## 3. Phân quyền trước khi triển khai

Backend trước đây chỉ có kiểm tra coarse-grained:

- `Student = Depends(require(STUDENT))`.
- `Teacher = Depends(require(TEACHER))`.

Không có role Admin, permission matrix, API hồ sơ hoặc API quản lý tài khoản.
Các API giáo viên lấy toàn bộ học sinh và bài nộp, không có quan hệ dữ liệu để
xác định học sinh thuộc giáo viên nào.

Frontend chỉ phân nhánh màn hình Student/Teacher. Việc ẩn nút không thể bảo vệ
API nếu người dùng tự gửi request.

## 4. Mô hình dữ liệu liên quan

Các bảng đã có liên kết tới `users`:

- `lesson_progress.student_id`;
- `practice_attempts.student_id`;
- `submissions.student_id` và `submissions.graded_by`;
- `lessons.approved_by`;
- dữ liệu cũ trong `legacy_submissions`.

Vì vậy xóa vật lý user có thể phá lịch sử học tập, điểm và phê duyệt nội dung.
Thiết kế chọn soft delete bằng `is_active=false` và `deleted_at`, giữ nguyên các
khóa ngoại và lịch sử.

Migration `0003_account_management_rbac` bổ sung:

- hồ sơ: `phone`, `avatar_url`;
- vòng đời: `must_change_password`, `deleted_at`, `updated_at`;
- bảo mật: `token_version`, `last_password_changed_at`;
- bảng `teacher_student_assignments`;
- bảng `account_audit_logs`;
- index cho email, role, trạng thái và phạm vi quản lý.

`is_active` được tái sử dụng làm trạng thái ACTIVE/LOCKED, tránh tạo hai trường
trạng thái mâu thuẫn.

## 5. Phạm vi giáo viên – học sinh

Trước thay đổi không có lớp hoặc quan hệ ownership. Phạm vi mới được xác định
bởi một dòng trong `teacher_student_assignments`:

```text
teacher_id -> users.id có role TEACHER
student_id -> users.id có role STUDENT
class_name -> tên lớp tùy chọn
```

Mỗi học sinh có tối đa một giáo viên quản lý tại một thời điểm. Backend lấy
`teacher_id` từ JWT/current user và join trực tiếp bảng quan hệ. Backend không
tin `teacher_id`, `student_id` hoặc `class_id` do frontend tự khai báo.

Các API danh sách học sinh, danh sách bài nộp, dashboard và chấm điểm của giáo
viên đều phải dùng cùng truy vấn scope. Tài nguyên ngoài scope trả 404 để không
tiết lộ sự tồn tại.

## 6. Rủi ro đã phát hiện và biện pháp xử lý

| Rủi ro ban đầu | Mức độ | Biện pháp |
| --- | --- | --- |
| Giáo viên xem toàn bộ học sinh | Nghiêm trọng | Join `teacher_student_assignments` theo current user |
| Giáo viên chấm submission bất kỳ qua ID | Nghiêm trọng | Scope submission theo managed student trước khi đọc/chấm |
| Tự gửi `role=ADMIN` | Nghiêm trọng | DTO riêng, `extra="forbid"`, permission backend |
| Mass assignment status/password/manager | Cao | DTO riêng cho từng nghiệp vụ |
| Token cũ còn dùng được sau reset password | Cao | `token_version` trong JWT và database |
| Xóa user làm mất lịch sử | Cao | Soft delete |
| Xóa/khóa/đổi role Admin cuối | Cao | Kiểm tra invariant trong transaction và khóa row |
| Password/hash lọt response hoặc audit | Cao | Response model allowlist và audit snapshot allowlist |
| Không có Admin ban đầu | Cao | CLI/bootstrap bằng secret `INITIAL_ADMIN_*` |
| Username/email trùng | Trung bình | Normalize, kiểm tra service, unique constraint/index |
| Chỉ chặn ở frontend | Cao | Permission dependency và resource-scope query tại backend |

REST JSON không thực thi HTML. Frontend không dùng `dangerouslySetInnerHTML`
cho dữ liệu hồ sơ; tên có chuỗi HTML được render như text, giảm nguy cơ XSS.

## 7. File liên quan

Backend:

- `backend/app/models.py`
- `backend/app/auth.py`
- `backend/app/authorization.py`
- `backend/app/account_management.py`
- `backend/app/main.py`
- `backend/app/scripts/create_initial_admin.py`
- `backend/alembic/versions/0003_account_management_rbac.py`
- `backend/tests/test_api.py`
- `backend/tests/test_rbac_accounts.py`
- `backend/tests/test_account_migration.py`

Frontend:

- `frontend/src/main.tsx`
- `frontend/src/style.css`

Cấu hình:

- `backend/.env.example`
- `render.yaml`

## 8. Kế hoạch triển khai

1. Migration không mất dữ liệu và thêm model RBAC.
2. Tách auth/permission/scope dùng lại.
3. Tạo Admin đầu tiên bằng secret, không hard-code.
4. Tạo DTO và API Admin/Profile/Managed Student.
5. Scope lại toàn bộ API giáo viên liên quan học sinh/submission.
6. Thêm audit trong cùng transaction mutation.
7. Thêm giao diện và route guard cho ba role.
8. Chạy migration test, API/security test, regression test, typecheck và build.

Ma trận quyền chính thức nằm trong
`docs/Account_Permission_Matrix.md`.
