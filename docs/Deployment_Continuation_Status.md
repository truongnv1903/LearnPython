# Deployment Continuation Status

Ngày cập nhật: 2026-07-29 (Asia/Ho_Chi_Minh).

## 1. Trạng thái ban đầu

- Commit: `422d6074df1a88f8e1917a23e0e3da9f5bbb3b92`.
- Branch: `main`.
- Git remote: chưa có.
- Staged changes: không có.
- Working tree: có thay đổi RBAC/account management, migration `0003`, frontend
  account UI và tài liệu chưa commit; tất cả được bảo toàn.
- Database local: Alembic `0003_account_management_rbac`, 1 Admin, 5 level,
  50 bài, 300 ví dụ, 400 bài tập và 100 nguồn.
- Điểm công việc bị dừng: chưa có Pages workflow/base path/hash routing hoàn
  chỉnh; cấu hình/tài liệu cũ còn dùng Vercel và Neon pooled URL; chưa có remote,
  credential hoặc URL production.

## 2. Công việc đã tiếp tục

| Hạng mục | File liên quan | Kết quả |
| --- | --- | --- |
| GitHub Pages CI/CD | `.github/workflows/deploy-frontend-pages.yml` | Build từ lockfile, validate API HTTPS `/api/v1`, tự tính base path, upload/deploy Pages artifact. |
| Pages base path | `frontend/vite.config.ts`, `frontend/.env.example` | Hỗ trợ project site và user site, không hard-code repository. |
| SPA routing | `frontend/src/main.tsx`, `frontend/src/style.css` | Hash route cho public/Admin/Teacher/Student/Profile; refresh và Back/Forward; anchor bài học không xung đột hash. |
| Backend production | `backend/app/database.py`, `backend/app/main.py`, `backend/app/scripts/deploy_database.py`, `render.yaml` | PostgreSQL TLS/direct endpoint, advisory lock, CORS/host validation, health/readiness và Uvicorn production command. |
| RBAC/account management | migration/model/router/auth/frontend/tests | Admin CRUD, teacher scope, student denial, audit log, token revocation và last-admin invariant. |
| Secret hygiene | `.gitignore`, env examples, secret scans | Bỏ qua env/key/backup; không phát hiện production credential; chỉ có CI test-only values. |
| Documentation | `docs/Deployment_*.md`, `README.md` | Kiến trúc, Pages, backend, env, troubleshooting, verification và bước thủ công. |

## 3. Lỗi đã sửa

| Lỗi | Nguyên nhân | Cách sửa | Kết quả |
| --- | --- | --- | --- |
| Pages asset 404 dưới repository subpath | Vite base `/` cố định | `VITE_APP_BASE_PATH` được workflow tính và Vite normalize | Build dùng `/THCS_Python/assets/...`. |
| Direct route/refresh Pages 404 | History path được gửi tới static host | Chuyển sang Hash Router | Không cần `404.html` fallback. |
| Hash route bị menu bài học ghi đè | `href="#theory"` dùng cùng hash | Dùng button + `scrollIntoView` | Hash chỉ còn dành cho app route. |
| Production frontend có thể gọi URL sai | API URL chưa được validate | Workflow từ chối rỗng, HTTP, localhost hoặc thiếu `/api/v1` | Build fail sớm khi cấu hình sai. |
| Neon pooler làm advisory lock không an toàn | PgBouncer transaction mode không giữ session state | Bắt buộc Neon direct TLS URL; thêm fail-fast | Migration lock nhất quán. |
| Production có thể nhận DB local/non-TLS | Validation chưa đủ chặt | Từ chối localhost/loopback và PostgreSQL thiếu TLS | Có test hồi quy. |
| `ALLOWED_HOSTS` có thể là URL/path | Chỉ kiểm tra wildcard | Validate hostname/wildcard hostname | Misconfiguration fail lúc startup. |
| Account race có thể trả 500 | `flush` có thể ném `IntegrityError` trước commit | Bọc flush/commit và trả HTTP 409 | Các điểm tạo/update/assignment dùng helper. |
| CLI Admin thoát bằng traceback khi password yếu | Chỉ validate sau khi nhập | Hiển thị chính sách và lặp lại tương tác | 3 test CLI đạt. |
| Tài liệu deployment mâu thuẫn Vercel/pooled URL | Phương án cũ | Chuyển tài liệu chuẩn sang GitHub Pages + Neon direct | Không dùng config Vercel để deploy. |

## 4. Kiểm thử

| Kiểm thử | Kết quả | Ghi chú |
| --- | --- | --- |
| `npm --prefix frontend ci` | PASS | 26 package audited, 0 vulnerability. |
| Frontend lint | N/A | Project chưa khai báo lint script; workflow dùng `--if-present`. |
| Frontend unit test | N/A | Project chưa khai báo test script; typecheck/build là cổng hiện có. |
| `npm --prefix frontend run typecheck` | PASS | TypeScript không lỗi. |
| Production Pages build | PASS | API HTTPS mô phỏng + base `/THCS_Python/`; bundle không có localhost/test password. |
| Backend `python -m pytest -q` | PASS | 28 test trong 69.52 giây, gồm auth/RBAC/migration/production config/CLI. |
| `alembic current` / `alembic heads` | PASS | Cùng là `0003_account_management_rbac (head)`. |
| Seed idempotent | PASS | 5/50/300/400/100. |
| Course validator | PASS | Không lesson/example lỗi hoặc exact duplicate. |
| YAML parse | PASS | CI, Pages workflow và Render Blueprint parse được. |
| Markdown local links | PASS | Không có link file nội bộ bị thiếu trong README/docs. |
| `git diff --check` | PASS | Không có whitespace error ở staged hoặc unstaged diff. |
| Secret pattern scan | PASS | Không phát hiện credential production; URL PostgreSQL duy nhất là placeholder trong `.env.example`. |
| `TODO` / `FIXME` scan | PASS | Không còn marker chưa xử lý ngoài dependency/build output đã loại khỏi scan. |
| GitHub Actions thực tế | PENDING | Chưa có remote/repository nên workflow chưa thể chạy trên GitHub. |
| Local health/readiness | PASS | HTTP 200; readiness báo DB OK và revision `0003`. |
| Local CORS | PASS | Origin Pages mô phỏng được cho phép; origin không tin cậy trả 400, không có allow-origin. |
| API chưa xác thực | PASS | `/api/v1/auth/me` trả 401. |
| Docker build | NOT RUN | Máy hiện tại không có Docker CLI/daemon. |
| Live PostgreSQL | PENDING | Không có Neon database/credential. |
| Browser production | PENDING | Không có browser session hoặc URL Internet. |

## 5. Deployment

- Frontend URL: **Chưa triển khai hoặc chưa xác minh.**
- Backend URL: **Chưa triển khai hoặc chưa xác minh.**
- Health-check URL: **Chưa triển khai hoặc chưa xác minh.**
- Database: Neon PostgreSQL được chọn nhưng chưa tạo/xác minh.
- Commit triển khai: chưa có; thay đổi hiện chưa commit/push.
- Index/worktree: case-only rename
  `docs/production_verification.md` → `docs/Production_Verification.md` đang
  được stage để Git theo dõi đúng trên filesystem macOS; nội dung báo cáo và
  các thay đổi còn lại vẫn chưa commit.

## 6. Bước thủ công còn lại

| Bước | Vị trí | Giá trị/cách xác minh |
| --- | --- | --- |
| Chọn GitHub owner/repository và public/private | GitHub | Cần quyết định của chủ sở hữu; GitHub Free Pages yêu cầu public repo. |
| Thêm remote, commit và push `main` | Local/GitHub | Secret scan trước push; ghi commit SHA. |
| Tạo Neon database | Neon Console | Dùng direct TLS URL, không gửi URL qua chat. |
| Tạo Render Blueprint | Render Dashboard | Kết nối repo, nhập tất cả `sync: false`, theo dõi migration/seed. |
| Xác minh backend | Internet | `/health`, `/health/ready`, CORS, login/RBAC; ghi URL thật. |
| Tạo `VITE_API_BASE_URL` | GitHub repository variables | URL Render HTTPS kèm `/api/v1`. |
| Bật Pages source | GitHub Settings → Pages | Chọn GitHub Actions và chạy workflow. |
| Kiểm thử ba role/browser/mobile | URL thật | Ghi bằng chứng vào `Production_Verification.md`. |

Không yêu cầu hoặc lưu secret trong cuộc trò chuyện.

## 7. Vấn đề còn tồn tại

- **High/Policy:** GitHub Pages nói không nên dùng cho giao dịch nhạy cảm như
  gửi password. Kiến trúc bắt buộc chỉ phù hợp demo/giáo dục tin cậy; dữ liệu
  học sinh thật cần đánh giá nền tảng khác và quyền riêng tư.
- **High/Functionality:** `CODE_RUNNER_ENABLED=false` trên Render; chức năng
  chạy code trả 503 cho đến khi có runner sandbox riêng.
- **Medium:** Render Free/Neon Free có cold start, quota thấp và không có SLA.
- **Medium:** JWT hiện ở `localStorage`; cần tránh XSS/script bên thứ ba và cân
  nhắc kiến trúc token an toàn hơn trước sử dụng rộng.
- **Medium:** PostgreSQL production và persistence qua redeploy chưa thể test
  khi chưa có Neon/Render.
- **Low:** Docker image chưa build được trong môi trường không có Docker.
- **External blocker:** Không có Git remote, GitHub/Render/Neon credential hoặc
  browser session trong môi trường hiện tại; chưa thể tạo resource, push hay
  lấy URL thật mà không có quyết định repository/quyền của chủ sở hữu.

## 8. Danh mục thay đổi chưa commit

### File mới

- Pages CI/CD: `.github/workflows/deploy-frontend-pages.yml`.
- Backend/RBAC: migration `0003`, `account_management.py`, `auth.py`,
  `authorization.py`, `create_initial_admin.py`.
- Backend tests: `test_account_migration.py`,
  `test_create_initial_admin_cli.py`, `test_production_configuration.py`,
  `test_rbac_accounts.py`.
- Tài liệu account: `Account_Permission_Analysis.md`,
  `Account_Permission_Matrix.md`, `Account_Management_Implementation.md`,
  `Account_Management_API.md`, `Account_Management_Test_Report.md`.
- Tài liệu deployment: `Deployment_Architecture_Analysis.md`,
  `GitHub_Pages_Frontend_Deployment.md`, `Backend_Deployment.md`,
  `Production_Environment_Variables.md`, `Deployment_Troubleshooting.md`,
  `Deployment_Continuation_Status.md`.

### File đã sửa

- Repository/CI: `.github/workflows/test.yml`, `.gitignore`, `README.md`,
  `render.yaml`, `Dockerfile`.
- Backend: `.env.example`, `Dockerfile`, `alembic/env.py`, `app/database.py`,
  `app/main.py`, `app/models.py`, `app/scripts/deploy_database.py`,
  `tests/test_api.py`.
- Frontend: `.env.example`, `src/main.tsx`, `src/style.css`, `vite.config.ts`.
- Tài liệu hiện có: `api.md`, `architecture.md`, `backup_and_restore.md`,
  `deployment.md`, `free_tier_limitations.md`, `student_guide.md`,
  `teacher_guide.md`.

### File đổi tên hoặc loại bỏ

- Đổi tên case-only `docs/production_verification.md` thành
  `docs/Production_Verification.md` và viết lại báo cáo cho kiến trúc hiện tại.
- Loại bỏ `vercel.json` và `frontend/vercel.json` của phương án Vercel cũ để
  tránh triển khai nhầm.
