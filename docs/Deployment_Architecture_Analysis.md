# Phân tích kiến trúc triển khai

Ngày rà soát: 2026-07-29.

## Trạng thái

**NOT DEPLOYED.** Repository local chưa có Git remote, chưa xác định GitHub
owner/repository, chưa có URL GitHub Pages, Render hoặc Neon đã được kiểm
chứng. Nhánh local là `main`; `HEAD` trước các thay đổi chưa commit hiện tại là
`422d607`. Không dùng commit này như bằng chứng deployment.

Các URL dạng `<...>` trong bộ tài liệu là placeholder bắt buộc phải thay bằng
giá trị do nền tảng cấp. Không công bố website hoặc đổi trạng thái thành
`DEPLOYED` trước khi hoàn thành checklist trong `Production_Verification.md`.

## 1. Cấu trúc repository

```text
THCS_Python/
├── frontend/                    React/Vite static frontend
├── backend/                     FastAPI/SQLAlchemy/Alembic API
├── .github/workflows/           CI và Pages deployment
├── render.yaml                  Render Blueprint
└── docs/
```

Frontend và backend đã tách thư mục, không cần đổi cấu trúc lớn. GitHub Pages
chỉ nhận artifact tĩnh `frontend/dist`; backend và database không được copy vào
artifact Pages.

## 2. Frontend

| Thuộc tính | Giá trị |
| --- | --- |
| Framework | React + TypeScript |
| Build tool | Vite |
| Thư mục | `frontend/` |
| Package manager | npm với `package-lock.json` |
| Cài dependency | `npm ci` |
| Typecheck | `npm run typecheck` |
| Build | `npm run build` |
| Output | `frontend/dist/` |
| Node | `^20.19.0` hoặc `>=22.12.0`; workflow dùng Node 22 |
| API variable | `VITE_API_BASE_URL` |
| Pages base variable | `VITE_APP_BASE_PATH` |

API client tập trung trong `frontend/src/main.tsx`. Production build không có
fallback localhost: nếu thiếu `VITE_API_BASE_URL`, giao diện báo chưa kết nối
server. Giá trị phải là URL HTTPS của Render kèm `/api/v1`.

Ứng dụng là SPA tự quản lý route bằng hash và `window.location`, không dùng
React Router. Các route gồm `#/profile`, `#/teacher/*`, `#/admin/*`,
`#/privacy` và `#/terms`. GitHub Pages project site thêm prefix
`/<repository-name>/`; workflow tự tính `VITE_APP_BASE_PATH` và Vite dùng giá
trị đó cho asset URL. Hash routing tránh phụ thuộc vào server fallback
`404.html`.

JWT được giữ trong `localStorage` theo kiến trúc hiện có và gửi qua
`Authorization: Bearer`. Không có cookie cross-site. Biến `VITE_*` được nhúng
vào JavaScript công khai và tuyệt đối không phải nơi lưu secret.

Hai cấu hình `vercel.json` của phương án cũ đã được loại bỏ để tránh deploy
nhầm. GitHub Pages không hỗ trợ các rewrite/security header kiểu Vercel; ứng
dụng dùng hash routing và không phụ thuộc server-side SPA fallback.

## 3. Backend

| Thuộc tính | Giá trị |
| --- | --- |
| Ngôn ngữ/framework | Python 3.12, FastAPI 0.115.6 |
| ORM/migration | SQLAlchemy 2.0.36, Alembic 1.14.1 |
| PostgreSQL driver | psycopg 3 |
| Thư mục | `backend/` |
| ASGI entry | `app.main:app` |
| API prefix | `/api/v1` |
| Production start | `python -m uvicorn app.main:app --host 0.0.0.0 --port $PORT --workers 1 --no-server-header --timeout-keep-alive 5` |
| Liveness | `GET /health` |
| Readiness | `GET /health/ready` |
| Migration/seed deploy | `python -m app.scripts.deploy_database` |
| Auth | JWT HS256 + bcrypt + token version |
| RBAC | `ADMIN`, `TEACHER`, `STUDENT` tại backend và frontend |

Backend đọc `PORT`, bind `0.0.0.0` và không dùng `--reload` trong production.
Lifespan chỉ kiểm tra database/revision; không tự `create_all` hoặc seed khi
server khởi động.

CORS đọc danh sách exact origin từ `CORS_ORIGINS`. Với URL project site
`https://<owner>.github.io/<repository>/`, origin đúng là
`https://<owner>.github.io`, không có path hoặc dấu `/` cuối. Allowed methods
và headers đã giới hạn cho REST/JWT hiện tại.

`ALLOWED_HOSTS` bảo vệ Host header. Blueprint yêu cầu nhập exact
`<service-name>.onrender.com` ngay lần deploy đầu; không dùng URL, path hoặc
wildcard toàn cục.

Không có upload API, WebSocket, background worker hoặc cron job. Runner Python
dùng subprocess/file tạm và chưa phải sandbox đủ an toàn cho Internet công
cộng; `render.yaml` đặt `CODE_RUNNER_ENABLED=false`.

## 4. Database

Local dùng SQLite. Production được đề xuất dùng Neon PostgreSQL vì:

- SQLAlchemy và Alembic đã hỗ trợ PostgreSQL/psycopg;
- Render Free có filesystem tạm, không thể giữ file SQLite;
- `render.yaml` và tài liệu backup hiện tại đã chuẩn bị cho PostgreSQL;
- Neon Free không có giới hạn hết hạn 30 ngày như Render Free Postgres hiện
  tại.

Schema hiện ở Alembic revision `0003_account_management_rbac`. Seed tạo 5
level, 50 bài và tài khoản bootstrap/demo khi các biến bắt buộc được cấp.

Với code hiện tại, Render phải dùng **Neon direct TLS connection string** cho
`DATABASE_URL`. `deploy_database.py` dùng session-level PostgreSQL advisory
lock; Neon PgBouncer transaction pooling không giữ session state và Neon khuyên
dùng direct connection cho ORM migrations. App chỉ chạy một worker với pool
nhỏ `3 + 1`, nên direct endpoint là lựa chọn nhất quán hiện tại. Chỉ chuyển
runtime sang pooled URL sau khi code hỗ trợ một
`DATABASE_MIGRATION_URL` direct riêng.

Backup/restore dùng direct URL và `pg_dump`/`pg_restore`; không lưu dump trong
Git hoặc filesystem Render.

## 5. Kiến trúc production đề xuất

```mermaid
flowchart LR
    U[Trình duyệt] -->|HTTPS| P[GitHub Pages\nReact/Vite static]
    P -->|HTTPS REST + Bearer JWT| R[Render Web Service\nFastAPI/Uvicorn]
    R -->|TLS direct PostgreSQL\npool 3+1| N[(Neon PostgreSQL)]
    G[GitHub main] -->|Pages Actions| P
    G -->|Render auto-deploy\nafter checks pass| R
```

URL dự kiến, chưa xác minh:

- Frontend: `https://<github-owner>.github.io/<repository-name>/`
- Backend: `https://<render-service-name>.onrender.com`
- API: `https://<render-service-name>.onrender.com/api/v1`
- Health: `https://<render-service-name>.onrender.com/health`

## 6. Dependency triển khai

- GitHub repository có nhánh `main`.
- GitHub Pages publishing source là GitHub Actions.
- Repository variable `VITE_API_BASE_URL`.
- Workflow Pages có `pages: write` và `id-token: write`.
- Render account kết nối đúng repository/branch và đọc `render.yaml`.
- Neon project/database/role với direct TLS connection string.
- Secret manager/password manager cho JWT, database và password bootstrap.
- PostgreSQL client trên máy quản trị để backup/restore.

## 7. Vấn đề và rủi ro

1. Chưa có remote nên không thể suy ra owner, repository name hoặc URL Pages.
2. GitHub Free chỉ cấp Pages từ public repository; private repository cần plan
   hỗ trợ. Site Pages luôn công khai.
3. GitHub nêu Pages không dành cho giao dịch nhạy cảm như gửi password. Với yêu
   cầu bắt buộc Pages, chỉ nên dùng tài khoản demo/nhóm học tin cậy, không dùng
   dữ liệu học sinh thật trước khi chủ sở hữu đánh giá điều khoản và quyền
   riêng tư.
4. GitHub Pages không cho cấu hình header CSP/HSTS tùy chỉnh ở tầng static host.
5. Render Free sleep sau 15 phút không có inbound traffic; cold start khoảng
   một phút và filesystem là ephemeral.
6. Neon Free scale-to-zero; cold start có thể cộng dồn với Render.
7. `CODE_RUNNER_ENABLED=false` làm API chạy code trả 503 theo chủ đích. Không
   thể tuyên bố toàn bộ chức năng học tập production hoàn chỉnh cho đến khi có
   runner cô lập hoặc phê duyệt rủi ro.
8. Migration/seed trong Render build cần direct DB URL và có thể làm build thất
   bại nếu bootstrap secrets thiếu.
9. JWT trong localStorage tăng tác động của XSS; không đưa script bên thứ ba
   không tin cậy vào frontend.
10. Free tiers không có SLA và chính sách/quota có thể thay đổi.

## 8. File deployment

File cấu hình liên quan:

- `.github/workflows/deploy-frontend-pages.yml`
- `.github/workflows/test.yml`
- `frontend/vite.config.ts`
- `frontend/.env.example`
- `render.yaml`
- `backend/Dockerfile`
- `backend/.env.example`
- `.gitignore`

Tài liệu bắt buộc:

- `docs/GitHub_Pages_Frontend_Deployment.md`
- `docs/Backend_Deployment.md`
- `docs/Production_Environment_Variables.md`
- `docs/Production_Verification.md`
- `docs/Deployment_Troubleshooting.md`

## 9. Kế hoạch và cổng thủ công

1. Hoàn tất test/build và secret scan local.
2. Tạo GitHub remote đúng dự án, push `main`.
3. Tạo Neon, lấy direct TLS URL và thử migration trên branch/database tạm.
4. Tạo Render Blueprint, nhập secret, deploy và xác minh health/readiness.
5. Đặt repository variable `VITE_API_BASE_URL`.
6. Chọn Pages source “GitHub Actions”, chạy workflow.
7. Lấy URL thật từ deployment output; không suy đoán URL.
8. Đặt `CORS_ORIGINS` bằng exact Pages origin và `ALLOWED_HOSTS` bằng exact
   Render host, redeploy backend.
9. Kiểm tra route, CORS, đăng nhập và RBAC từ Internet.
10. Ghi bằng chứng vào `Production_Verification.md`.

Các bước tạo account, nhập secret, bật Pages và tạo dịch vụ là thao tác thủ
công vì môi trường hiện tại không có phiên đăng nhập GitHub/Render/Neon.

## Nguồn chính thức đã kiểm tra

Kiểm tra ngày 2026-07-29:

- [GitHub Pages là static hosting và cấu trúc URL site](https://docs.github.com/en/pages/getting-started-with-github-pages/what-is-github-pages)
- [GitHub Pages custom workflow](https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages)
- [GitHub Pages limits](https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits)
- [Render Free](https://render.com/docs/free)
- [Render Web Services](https://render.com/docs/web-services)
- [Neon pricing](https://neon.com/pricing)
- [Neon connection pooling và giới hạn migration](https://neon.com/docs/connect/connection-pooling)
