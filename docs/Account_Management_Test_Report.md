# Báo cáo kiểm thử quản lý tài khoản

Ngày lập: 2026-07-28.

Tài liệu này chỉ đánh dấu PASS khi lệnh đã thực sự chạy thành công. Kết quả
production PostgreSQL phải được cập nhật từ CI/staging, không suy diễn từ
SQLite.

## 1. Phạm vi

- Bootstrap Admin đầu tiên.
- Xác thực và thu hồi JWT.
- Permission Admin/Teacher/Student.
- Scope giáo viên–học sinh và submission.
- CRUD, reset password, lock/unlock, soft delete.
- Mass assignment, IDOR và redaction.
- Audit log.
- Migration `0002 -> 0003 -> 0002`.
- Regression khóa học.
- Frontend typecheck/build.

## 2. Môi trường và lệnh

Backend local:

```bash
conda activate base
cd backend
python -m pytest
```

Chỉ chạy RBAC:

```bash
python -m pytest \
  tests/test_account_migration.py \
  tests/test_rbac_accounts.py -q
```

Frontend:

```bash
cd frontend
npm run typecheck
npm run build
```

PostgreSQL CI:

```bash
export API_TEST_DATABASE_URL="$DATABASE_URL"
alembic upgrade head
python -m app.scripts.seed_database
python -m pytest
```

Nếu `API_TEST_DATABASE_URL` không được đặt, test luôn dùng SQLite tạm và không
chạm `DATABASE_URL` phát triển. Workflow CI đặt biến này vào PostgreSQL 16
ephemeral để cùng bộ API test chạy trên cả backend database production.

## 3. Danh sách test tự động

### Migration

File `tests/test_account_migration.py`:

| Test | Mục tiêu | Kết quả |
| --- | --- | --- |
| `test_0003_upgrade_preserves_existing_user_and_supports_rollback` | Upgrade dữ liệu 0002, giữ role/hash, tạo bảng RBAC, FK check và rollback | PASS |

Test dùng database SQLite tạm, không chạm database phát triển.

### Admin, auth và audit

File `tests/test_rbac_accounts.py`:

| Test | Mục tiêu | Kết quả |
| --- | --- | --- |
| `test_initial_admin_bootstrap_is_hashed_and_audited_without_secrets` | Admin bootstrap, bcrypt, audit redaction | PASS |
| `test_admin_lists_filters_creates_updates_and_rejects_duplicates` | List/search/filter/pagination/create/update/conflict/mass assignment | PASS |
| `test_admin_self_protection_and_last_admin_invariant` | Chặn self delete/lock/role và Admin cuối | PASS |
| `test_admin_password_reset_revokes_old_token_and_redacts_audit` | Reset password, revoke JWT, không lộ secret | PASS |
| `test_admin_lock_unlock_and_soft_delete_revoke_sessions` | Vòng đời account và token | PASS |
| `test_missing_invalid_and_expired_tokens_return_401` | Token thiếu/sai/hết hạn | PASS |
| `test_account_and_audit_responses_never_expose_password_hash` | Response/audit allowlist | PASS |

### Teacher và Student

| Test | Mục tiêu | Kết quả |
| --- | --- | --- |
| `test_teacher_updates_own_profile_changes_password_and_cannot_escalate` | Self profile/password, chặn role escalation | PASS |
| `test_student_profile_is_read_only_and_management_apis_are_forbidden` | Student read-only, mọi mutation 403 | PASS |
| `test_teacher_scope_blocks_idor_and_mass_assignment` | Danh sách scoped, IDOR 404, field nguy hiểm 422, generic Admin APIs 403 | PASS |
| `test_teacher_can_manage_only_assigned_student_lifecycle` | Update/reset/lock/unlock học sinh đúng scope | PASS |
| `test_teacher_submission_queries_and_grading_are_scope_constrained` | Submission list/grade không vượt scope | PASS |

### Regression khóa học

`tests/test_api.py` giữ các test trước đây:

- đủ 5 level, 50 lesson, 300 example, 400 exercise, 100 source;
- metadata và cấu trúc từng bài;
- chạy toàn bộ example;
- mở bài theo level;
- practice lặp lại;
- homework chỉ nộp một lần;
- role protection nội dung;
- source soft delete.

Kết quả full suite cuối: **PASS — 21 tests trong 64.97 giây**. Tám regression khóa
học cũ tiếp tục đạt sau khi thêm 13 test migration/RBAC.

## 4. Ma trận security test

| Tình huống | Assertion |
| --- | --- |
| Không token | 401 |
| JWT malformed/hết hạn | 401 |
| JWT cũ sau reset/change password | 401 |
| JWT user locked/deleted | 401 |
| Student gọi account APIs | 403 |
| Teacher gọi generic `/accounts/*` | 403 |
| Teacher sửa Student ngoài scope | 404 |
| Teacher chấm submission ngoài scope | 404 |
| Teacher gửi `role=ADMIN`/status/teacher/class ID | 422 |
| Admin gửi password qua generic PATCH | 422 |
| Username/email trùng | 409 |
| Self delete/lock/change-role Admin | 409 |
| Admin cuối bị vô hiệu hóa | 409 |
| Password/hash trong response/audit | Không xuất hiện |

SQLAlchemy ORM dùng bind parameter cho search/filter. Test tự động gửi chuỗi
`' OR 1=1 --` vào `q` và xác nhận kết quả không bị mở rộng.

Frontend render dữ liệu hồ sơ bằng React text nodes, không dùng
`dangerouslySetInnerHTML`; chuỗi HTML phải hiển thị như text.

## 5. Kiểm tra thủ công theo role

### Admin

1. Login Admin, mở `/admin/accounts`.
2. Tìm kiếm và lọc role/lớp/status; kiểm tra pagination.
3. Tạo Teacher và Student; gán Student cho Teacher.
4. Sửa hồ sơ, đổi role của account không có quan hệ xung đột.
5. Reset password, khóa/mở và xác nhận token target cũ bị thu hồi.
6. Soft delete Student có lịch sử và xác nhận submission/điểm còn nguyên.
7. Thử tự xóa/tự khóa/tự đổi role và xác nhận bị chặn.
8. Mở audit log, xác nhận actor/target/action và không có password/hash.

### Giáo viên

1. Login Teacher, sửa hồ sơ và đổi password với current password.
2. Kiểm tra chỉ thấy Student được gán.
3. Sửa/reset/lock một Student thuộc scope.
4. Gọi URL của Student thuộc Teacher khác và xác nhận 404.
5. Gửi trực tiếp `PATCH /accounts/{student}/password` và xác nhận 403.
6. Kiểm tra dashboard, submission list và grade chỉ chứa Student thuộc scope.

### Học sinh

1. Login Student, xem profile read-only.
2. Xác nhận không có nút quản lý tài khoản hoặc chỉnh sửa.
3. Gọi PATCH profile/password và account APIs, xác nhận 403.
4. Kiểm tra các chức năng học tập cũ vẫn hoạt động.

## 6. Kết quả build/lint/test

| Hạng mục | Kết quả | Ghi chú |
| --- | --- | --- |
| Frontend typecheck | PASS | Lượt cuối chạy `npm run typecheck` |
| Frontend production build | PASS | Vite build thành công, JS gzip 77.34 kB |
| Frontend lint | N/A | Dự án chưa khai báo script lint |
| RBAC/migration tests | PASS | 13 passed trong 51.41 giây |
| Toàn bộ backend tests | PASS | Lượt cuối: 21 passed trong 64.97 giây |
| Python syntax/OpenAPI | PASS | AST parse đạt; 38 path, đủ account/profile/teacher scope |
| Whitespace check | PASS | `git diff --check` |
| Nội dung khóa học | PASS | 5 level, 50 bài; không có bài/example lỗi hay duplicate chính xác |
| PostgreSQL offline DDL | PASS | Alembic sinh đủ SQL `0001 -> 0003` |
| PostgreSQL migration/API live | Đã cấu hình, chờ CI | Workflow truyền `API_TEST_DATABASE_URL` vào PostgreSQL 16 ephemeral |

## 7. Vấn đề còn cần xác minh

- Chạy migration và API tests trên PostgreSQL 16 trong CI.
- Cập nhật bảng kết quả bằng số test pass/fail, thời lượng và commit SHA.
- Thực hiện smoke test ba role trên deployment thật.
- Nếu thêm frontend test runner sau này, tự động hóa route guard, confirmation
  dialog và xử lý 401/403/404/409/422.

## 8. Nhật ký chạy

Lượt targeted cuối:

```text
tests/test_account_migration.py tests/test_rbac_accounts.py
13 passed in 51.41s
```

Full backend suite:

```text
21 passed in 64.97s
```

Lượt migration đầu tiên đã phát hiện SQLite không cho `ADD COLUMN` với default
`CURRENT_TIMESTAMP` không hằng. Migration được đổi sang add nullable, backfill
từ `created_at`, rồi batch-alter thành NOT NULL/default. Targeted suite sau sửa
đã đạt hoàn toàn.

Migration cũng được chạy trên bản sao database phát triển ở revision `0002`.
Kết quả giữ nguyên 3 user cũ (cả role và password hash), 3 progress, 1
submission; sau seed có 1 Admin, 2 assignment, revision `0003` và
`PRAGMA foreign_key_check` không có lỗi. Database thật không bị thay đổi.
