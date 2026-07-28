# Biến môi trường production

Ngày cập nhật: 2026-07-29.

Không ghi giá trị thật của secret vào Git, tài liệu, GitHub Pages variable hoặc
log. Frontend chỉ được nhận biến public; backend secret được nhập trực tiếp vào
Render và lưu trong password manager.

## Frontend — GitHub Actions/Vite

| Biến | Bắt buộc | Secret | Ví dụ an toàn | Mô tả |
| --- | ---: | ---: | --- | --- |
| `VITE_API_BASE_URL` | Có | Không | `https://<render-host>/api/v1` | Repository variable trong GitHub Actions. Phải là HTTPS, không có localhost và kết thúc bằng `/api/v1`. |
| `VITE_APP_BASE_PATH` | Có khi build | Không | `/<repository-name>/` | Workflow tự tính từ `GITHUB_REPOSITORY`; `/` cho user site `<owner>.github.io`. Không cần tạo thủ công trên GitHub. |

Mọi biến `VITE_*` được nhúng vào JavaScript công khai. Không đặt database URL,
JWT secret hoặc password vào nhóm này.

## Backend — Render

| Biến | Bắt buộc | Secret | Ví dụ an toàn | Mô tả |
| --- | ---: | ---: | --- | --- |
| `PORT` | Nền tảng cấp | Không | Không đặt thủ công | Render cấp; Uvicorn bind `0.0.0.0:$PORT`. |
| `PYTHON_VERSION` | Có | Không | `3.12.8` | Được khai báo trong `render.yaml`. |
| `ENVIRONMENT` | Có | Không | `production` | Bật kiểm tra production fail-fast và security headers. |
| `DATABASE_URL` | Có | Có | Không ghi URL thật | Neon **direct** PostgreSQL URL, TLS `sslmode=require`, hostname không có `-pooler`. |
| `JWT_SECRET_KEY` | Có | Có | Không ghi giá trị thật | Chuỗi ngẫu nhiên tối thiểu 32 ký tự; Blueprint tạo giá trị ban đầu. |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Có | Không | `60` | Thời hạn JWT theo chính sách lớp học. |
| `CORS_ORIGINS` | Có | Không | `https://<github-owner>.github.io` | Exact HTTPS origin, phân tách dấu phẩy, không có repository path hoặc dấu `/` cuối. |
| `ALLOWED_HOSTS` | Có | Không | `<render-service>.onrender.com` | Exact hostname Render, không có scheme/path. Nhập khi tạo Blueprint. |
| `INITIAL_ADMIN_USERNAME` | DB mới | Không | `<admin-username>` | Username Admin đầu tiên, không trùng user hiện có. |
| `INITIAL_ADMIN_FULL_NAME` | DB mới | Không | `<admin-full-name>` | Họ tên Admin đầu tiên. |
| `INITIAL_ADMIN_EMAIL` | Không | Không | `<admin-email>` | Email tùy chọn, phải duy nhất nếu đặt. |
| `INITIAL_ADMIN_PASSWORD` | DB mới | Có | Không ghi giá trị thật | Password bootstrap 12–72 byte, đủ độ phức tạp; xóa khỏi Render sau khi tạo Admin. |
| `DEMO_TEACHER_PASSWORD` | DB mới | Có | Không ghi giá trị thật | Password riêng cho `teacher01`. |
| `DEMO_STUDENT_PASSWORD` | DB mới | Có | Không ghi giá trị thật | Password riêng cho `student01`/`student02`; khác các password khác. |
| `DEMO_CLASS_NAME` | Không | Không | `Lớp Python THCS` | Tên lớp cho hai học sinh demo. |
| `DB_POOL_SIZE` | Có | Không | `3` | Pool ứng dụng nhỏ cho Neon direct endpoint. |
| `DB_MAX_OVERFLOW` | Có | Không | `1` | Số kết nối vượt pool tối đa. |
| `DB_POOL_RECYCLE_SECONDS` | Không | Không | `300` | Tái tạo kết nối cũ. |
| `DB_POOL_TIMEOUT_SECONDS` | Không | Không | `10` | Thời gian chờ lấy kết nối. |
| `DB_CONNECT_TIMEOUT_SECONDS` | Không | Không | `10` | Timeout mở kết nối PostgreSQL. |
| `DB_APPLICATION_NAME` | Không | Không | `python-school-api` | Nhãn connection trong PostgreSQL. |
| `LOGIN_RATE_LIMIT_MAX_FAILURES` | Không | Không | `10` | Số lần đăng nhập sai trong cửa sổ. |
| `LOGIN_RATE_LIMIT_WINDOW_SECONDS` | Không | Không | `300` | Cửa sổ rate-limit login. |
| `MAX_REQUEST_BODY_BYTES` | Không | Không | `65536` | Giới hạn body cho request ghi. |
| `CODE_RUNNER_ENABLED` | Có | Không | `false` | Tắt runner subprocess trên Internet công cộng cho đến khi có sandbox riêng. |
| `CODE_RUNNER_MAX_CONCURRENCY` | Không | Không | `1` | Giới hạn chạy code đồng thời nếu được bật. |
| `CODE_RUNNER_RATE_MAX_REQUESTS` | Không | Không | `20` | Số request chạy code trong mỗi cửa sổ. |
| `CODE_RUNNER_RATE_WINDOW_SECONDS` | Không | Không | `60` | Cửa sổ rate-limit runner. |
| `PRACTICE_ATTEMPT_RETENTION` | Không | Không | `100` | Số lần chạy gần nhất giữ cho mỗi học sinh/bài. |

## Nơi cấu hình

- GitHub: **Settings → Secrets and variables → Actions → Variables** chỉ tạo
  `VITE_API_BASE_URL`.
- Render: **Blueprint/Service → Environment** nhập các giá trị `sync: false`
  và backend secret.
- Neon: tạo database/role rồi sao chép direct TLS URL vào Render; không đưa URL
  qua GitHub Actions hay frontend.

Sau bootstrap thành công, xóa `INITIAL_ADMIN_PASSWORD` khỏi Render. Việc đổi
biến password không đổi hash của user đã tồn tại; dùng API quản trị/đổi mật khẩu.
