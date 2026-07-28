# Triển khai quản lý tài khoản

## 1. Tổng quan thiết kế

RBAC gồm ba role `ADMIN`, `TEACHER`, `STUDENT` và ba lớp bảo vệ:

1. JWT xác thực user hiện hành.
2. Permission dependency kiểm tra action theo role.
3. Resource-scope query kiểm tra giáo viên có quản lý học sinh/submission mục
   tiêu hay không.

Frontend route guard và việc ẩn control là lớp UX bổ sung. Backend luôn là nơi
quyết định quyền.

## 2. File đã tạo

- `backend/app/auth.py`: bcrypt, JWT, current user, token revocation.
- `backend/app/authorization.py`: permission enum, role mapping và scope query.
- `backend/app/account_management.py`: DTO, account/profile APIs và audit.
- `backend/app/scripts/create_initial_admin.py`: bootstrap Admin đầu tiên.
- `backend/alembic/versions/0003_account_management_rbac.py`.
- `backend/tests/test_rbac_accounts.py`.
- `backend/tests/test_account_migration.py`.
- Năm tài liệu `docs/Account_*.md`.

## 3. File đã sửa

- `.github/workflows/test.yml`: thêm credential Admin chỉ dành cho CI seed.
- `README.md`: cấu hình Conda, bootstrap Admin và liên kết tài liệu.
- `backend/app/models.py`: role Admin, profile/security fields, assignment và
  audit models.
- `backend/app/main.py`: dùng auth chung, mount router, bootstrap Admin, seed
  demo assignment và scope API giáo viên.
- `backend/tests/test_api.py`: thêm secret bootstrap Admin cho test.
- `backend/.env.example` và `render.yaml`: khai báo `INITIAL_ADMIN_*`.
- `frontend/src/main.tsx`: role Admin, profile, Admin account/audit UI và
  teacher-managed-student UI.
- `frontend/src/style.css`: style cho màn hình mới.
- `docs/architecture.md`, `docs/api.md`, `docs/deployment.md`,
  `docs/teacher_guide.md`, `docs/student_guide.md`: đồng bộ kiến trúc, API và
  hướng dẫn theo RBAC mới.

## 4. Mô hình dữ liệu

### `users`

Các trường mới:

- `phone`, `avatar_url`;
- `must_change_password`;
- `token_version`;
- `deleted_at`;
- `last_password_changed_at`;
- `updated_at`.

`is_active=false` biểu thị LOCKED. `deleted_at != null` biểu thị DELETED.
DELETE account là soft delete để giữ submission, điểm, progress và lịch sử phê
duyệt.

### `teacher_student_assignments`

Mỗi dòng gán một Student cho một Teacher và có `class_name`. Unique constraint
trên `student_id` bảo đảm một học sinh chỉ có một giáo viên quản lý tại một thời
điểm.

Ứng dụng kiểm tra role của hai đầu quan hệ. Frontend không được chọn scope bằng
cách tự gửi teacher ID vào API giáo viên.

### `account_audit_logs`

Audit lưu actor, target, action, thời gian, IP, request ID và snapshot trước/sau
đã qua allowlist. Audit không lưu request body, password, password hash, JWT
hoặc Authorization header.

Audit được thêm vào cùng SQLAlchemy transaction với mutation. Nếu commit thất
bại, thay đổi account và audit cùng rollback.

## 5. Luồng xác thực và thu hồi phiên

1. Login normalize username và xác minh bcrypt hash.
2. Backend cấp JWT chứa `sub`, `role`, `ver`, `exp`.
3. Mỗi request nạp user từ DB.
4. Request bị từ chối nếu user bị khóa/xóa hoặc `ver` không khớp
   `token_version`.
5. Đổi/reset password, đổi role, lock/unlock và delete tăng `token_version`.

Password mới phải dài 12–72 byte, có chữ hoa, chữ thường, số và ký tự đặc biệt.
Password hiện tại chỉ được yêu cầu khi người dùng đổi password bản thân;
Admin/Teacher reset password dùng DTO riêng.

## 6. Luồng kiểm tra quyền

Admin APIs dùng dependencies như `account:list`, `account:create`,
`account:update:any`, `account:delete` và `audit-log:view`.

Teacher profile dùng `account:update:self`. Managed-student APIs trước tiên xác
nhận role Teacher, sau đó query:

```text
users.id = :student_id
AND users.role = 'STUDENT'
AND users.deleted_at IS NULL
AND teacher_student_assignments.student_id = users.id
AND teacher_student_assignments.teacher_id = :current_user_id
```

Không tìm thấy hoặc không thuộc scope đều trả 404. Dashboard, danh sách bài
nộp và chấm điểm cũ cũng dùng managed student subquery này.

Teacher không được cấp các permission generic `account:reset-password`,
`account:lock` hoặc `account:unlock`. Các thao tác tương ứng chỉ đi qua
permission/endpoint `*-managed-student`, sau khi resource-scope đã được kiểm
tra. Vì vậy Teacher gọi trực tiếp `/accounts/{id}/*` luôn nhận 403.

## 7. DTO và chống mass assignment

Backend tách riêng:

- `AdminAccountCreateIn`;
- `AdminAccountPatchIn`;
- `ProfilePatchIn`;
- `ManagedStudentPatchIn`;
- `ChangeOwnPasswordIn`;
- `ResetPasswordIn`;
- `AccountStatusIn`.

Tất cả kế thừa model có `extra="forbid"`. Field ngoài allowlist trả 422, ví dụ
Teacher gửi `role=ADMIN`, `teacher_id` hoặc `class_id`.

Responses dùng `AccountOut`/`AuditLogOut`; ORM object và password hash không
được serialize trực tiếp.

## 8. Admin đầu tiên

Không có password Admin hard-code. Sau migration, đặt:

```bash
export INITIAL_ADMIN_USERNAME='admin01'
export INITIAL_ADMIN_FULL_NAME='Quản trị viên'
export INITIAL_ADMIN_EMAIL='admin@example.edu.vn'
export INITIAL_ADMIN_PASSWORD='<PASSWORD_MẠNH>'
```

Chạy trong `backend/`:

```bash
alembic upgrade head
python -m app.scripts.create_initial_admin
```

Nếu chạy tương tác, script có thể hỏi giá trị thiếu và dùng `getpass` cho
password. Script từ chối chạy lại khi đã có Admin, không promote user cũ và
không in password/hash.

Seed/deploy database cũng yêu cầu `INITIAL_ADMIN_*` khi database chưa có Admin.
Sau lần bootstrap production thành công, xóa `INITIAL_ADMIN_PASSWORD` khỏi môi
trường quản lý và giữ credential trong password manager.

## 9. Migration

Từ thư mục `backend/`:

```bash
alembic current
alembic upgrade head
python -m app.scripts.seed_database
```

Migration `0003` chỉ thêm cột, index và bảng; không đổi role/password của user
hiện có, không tự cấp Admin và không xóa dữ liệu học tập.

Trước production migration:

1. Backup database.
2. Kiểm tra email trùng.
3. Chạy migration trên bản restore/staging.
4. Đối chiếu user, role, password hash, submission và progress counts.
5. Chạy test login theo ba role.

Rollback kỹ thuật:

```bash
alembic downgrade 0002_structured_course_content
```

Rollback sẽ xóa assignment/audit và các field mới. Sau khi production đã phát
sinh dữ liệu RBAC, ưu tiên restore backup thay vì downgrade phá dữ liệu.

## 10. Chạy và kiểm tra

```bash
conda activate base
cd backend
python -m pytest
python -m uvicorn app.main:app --reload
```

Frontend:

```bash
cd frontend
npm run typecheck
npm run build
npm run dev
```

Swagger: `http://localhost:8000/docs`.

## 11. Quyết định và giới hạn

- Một Student chỉ có một Teacher quản lý. Hỗ trợ đồng giảng cần đổi relation.
- `class_name` là nhãn trong assignment, chưa phải bảng Class độc lập.
- Audit là application audit, chưa dùng append-only storage hoặc chữ ký chống
  sửa bởi database administrator.
- JWT được lưu localStorage theo kiến trúc hiện có; CSP và tránh XSS vẫn là yêu
  cầu quan trọng.
- Rate limit login hiện ở bộ nhớ một process, không chia sẻ giữa nhiều replica.
- Xóa vật lý/purge user không được cung cấp trong public API.
- `must_change_password` hiện là cờ cảnh báo trên giao diện, chưa chặn các API
  khác. Nếu chính sách triển khai yêu cầu bắt buộc đổi ngay lần đăng nhập đầu,
  cần bổ sung guard chỉ cho phép `GET /profile` và `PATCH /profile/password`
  cho tới khi cờ được xóa.
- Admin vẫn được phép khóa ngay một Teacher đang có học sinh để xử lý sự cố;
  sau đó cần phân công lại học sinh cho Teacher đang hoạt động.
