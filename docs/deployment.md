# Triển khai website

## Trạng thái

Tài liệu này mô tả cấu hình triển khai đã chuẩn bị cho dự án. Hiện chưa có URL
production hoặc repository GitHub dành riêng cho dự án được xác minh, vì vậy
trạng thái triển khai là **NOT DEPLOYED** và kiểm thử production là **PENDING**.
Không coi các bước chuẩn bị local là bằng chứng website đã hoạt động trên
Internet.

Kết quả kiểm thử sau khi có URL phải được ghi vào
[`production_verification.md`](production_verification.md).

## Kiến trúc

```mermaid
flowchart LR
    Student[Học sinh] --> Frontend[Vercel<br/>React + Vite]
    Teacher[Giáo viên] --> Frontend
    Frontend -->|HTTPS REST /api/v1| Backend[Render<br/>FastAPI]
    Backend -->|TLS PostgreSQL| Database[(Neon PostgreSQL)]
    GitHub[GitHub repository] -->|deploy main| Frontend
    GitHub -->|deploy main| Backend
```

Ứng dụng thực tế có các điểm vào sau:

| Thành phần | Cấu hình |
|---|---|
| Frontend/Vercel root | `frontend/` |
| Vercel config | `frontend/vercel.json` |
| Frontend | React + TypeScript + Vite |
| Cài frontend | `npm ci` |
| Build frontend | `npm run build` |
| Output frontend | `dist/` tính từ Vercel root (`frontend/dist/` trong repository) |
| Backend root | `backend/` |
| FastAPI entry point | `app.main:app` |
| Cài backend | `python -m pip install -r requirements.txt` |
| Start production | `python -m uvicorn app.main:app --host 0.0.0.0 --port "$PORT" --workers 1` |
| Migration | `alembic upgrade head` (local/manual, chạy trong `backend/`) |
| Seed | `python -m app.scripts.seed_database` (local/manual, chạy trong `backend/`) |
| Render DB deploy | `python -m app.scripts.deploy_database` (migration + seed có PostgreSQL advisory lock) |
| Liveness / readiness | `GET /health` / `GET /health/ready` |
| API | `/api/v1` |
| Swagger / OpenAPI | `/docs` và `/openapi.json` |
| Python | 3.12.8 theo `render.yaml` |
| Node.js | `^20.19.0` hoặc `>=22.12.0` theo `frontend/package.json` |

Backend dùng SQLAlchemy và Alembic. SQLite chỉ dành cho local; production phải
dùng PostgreSQL bền vững. Seed là idempotent và được chạy bằng lệnh riêng sau
migration. Lifespan production không dùng `create_all()` và không seed lại mỗi
lần khởi động.

Frontend gửi JWT trong header `Authorization: Bearer ...`; hệ thống không dùng
cookie cross-site. Không có thư mục upload bền vững. Code Python của học sinh
hiện được chạy ở backend bằng runner giới hạn cục bộ; xem cảnh báo bảo mật trong
phần “Điều kiện trước khi chia sẻ rộng”.

## Tài khoản cần có

Cần đăng nhập thủ công vào:

1. GitHub để chứa repository dành riêng cho dự án.
2. Neon để tạo PostgreSQL production.
3. Render để tạo Web Service cho backend.
4. Vercel để tạo project frontend.

Không tạo gói trả phí, nhập thẻ hoặc nâng cấp dịch vụ nếu chưa được chủ sở hữu
cho phép. Vercel Hobby chỉ phù hợp khi website này thực sự phục vụ mục đích
phi thương mại.

## 1. Chuẩn bị repository GitHub

Thư mục `THCS_Python` hiện phải được quản lý như một repository độc lập. Trước
khi push, kiểm tra `git rev-parse --show-toplevel`; nếu kết quả trỏ tới một dự
án cha không liên quan thì không được push remote của dự án cha.

Từ thư mục `THCS_Python`, tạo repository độc lập nếu cần:

```bash
git init -b main
git status --short
git add .
git commit -m "Prepare Python learning platform for deployment"
```

Trong GitHub chọn **New repository**, tạo repository trong tài khoản cá nhân,
không khởi tạo thêm README nếu source local đã có commit. Sau đó thêm đúng
remote do GitHub cấp và push nhánh `main`. Không tự chuyển repository thành
public nếu chủ sở hữu chưa đồng ý. Vercel Hobby không kết nối repository thuộc
GitHub Organization, vì vậy dùng repository cá nhân hoặc chọn gói/phương án
khác.

Trước mỗi lần commit:

```bash
git status --short
git diff --cached
git grep -n -I -E \
  'postgres(ql)?://[^ ]+:[^ ]+@|JWT_SECRET_KEY=.+|DATABASE_URL=.+'
```

Rà soát mọi kết quả; chỉ cấu hình mẫu không chứa secret mới được phép tồn tại.
Không commit `.env`, URL database production, JWT secret, token deploy, cookie,
file backup hoặc dữ liệu học sinh.

## 2. Kiểm tra local trước khi deploy

Backend dùng Conda `base` trong môi trường phát triển hiện tại:

Trước khi seed một database trống, đặt `DEMO_TEACHER_PASSWORD` và
`DEMO_STUDENT_PASSWORD` khác nhau, dài ít nhất 12 ký tự trong Conda `base` hoặc
biến môi trường tạm. Lưu chúng trong password manager nếu cần đăng nhập kiểm
thử; không ghi giá trị vào Git hay tài liệu.

```bash
conda activate base
python -m pip install -r backend/requirements.txt
cd backend
python -m pytest
alembic upgrade head
python -m app.scripts.seed_database
python -m app.scripts.validate_course_content
```

Frontend:

```bash
cd frontend
npm ci
npm run typecheck
npm run build
```

Project hiện không khai báo script `lint` hoặc test frontend riêng. Lệnh
`npm run build` cũng chạy TypeScript build trước Vite build. Không ghi “đã kiểm
thử” nếu bất kỳ lệnh áp dụng nào ở trên chưa thành công.

## 3. Tạo PostgreSQL trên Neon

1. Tạo Neon project trong region phù hợp với người dùng và backend.
2. Tạo database/role production riêng cho ứng dụng.
3. Lấy connection string có TLS. Render dùng pooled connection string cho
   runtime và build migration; máy quản trị dùng direct connection string cho
   migration thủ công, backup và restore.
4. Không lưu connection string vào repository, Vercel hoặc frontend bundle.
5. Trước lần deploy đầu tiên, có thể kiểm tra migration rồi seed từ máy quản trị
   bằng direct URL. Không chạy bước này đồng thời với Render build:

```bash
read -rs "PRODUCTION_DATABASE_URL?Neon direct DATABASE_URL: "
export PRODUCTION_DATABASE_URL
cd backend
DATABASE_URL="$PRODUCTION_DATABASE_URL" alembic upgrade head
DATABASE_URL="$PRODUCTION_DATABASE_URL" python -m app.scripts.seed_database
DATABASE_URL="$PRODUCTION_DATABASE_URL" alembic current
alembic heads
unset PRODUCTION_DATABASE_URL
```

`PRODUCTION_DATABASE_URL` trong ví dụ là biến tạm trên máy quản trị và phải chứa
direct connection string do Neon cấp. Không dán giá trị thật vào tài liệu, shell
history hoặc log. Revision từ `alembic current` phải trùng revision duy nhất từ
`alembic heads`.

Migration phải hoàn tất trước seed. Không cho nhiều tiến trình chạy migration
đồng thời. Seed tạo nội dung khóa học và dữ liệu khởi tạo theo cấu hình hiện có;
chạy lại không được nhân đôi dữ liệu.

Trong Neon Console, chọn **New Project**, chọn region, rồi vào **Connect** để
lấy pooled/direct connection strings. Không chụp màn hình hoặc chia sẻ trang
Connect vì URL chứa password. Ghi lại project/branch/database name trong sổ vận
hành nhưng không ghi password.

## 4. Deploy backend lên Render

Sau khi đã có URL Vercel thật từ lần deploy frontend khởi tạo, trong Render
Dashboard chọn **New → Blueprint**, kết nối GitHub, chọn repository và nhánh
`main`, rồi cho Render đọc `render.yaml`. Nhập tất cả biến có
`sync: false` ngay trong form trước deploy đầu tiên; không dán chúng vào source
hoặc deploy log. Cấu hình thực tế dùng backend Python với:

- Root directory: `backend`
- Build: cài dependencies rồi chạy `python -m app.scripts.deploy_database`;
  script giữ PostgreSQL advisory lock trong suốt migration và seed
- Start: Uvicorn bind `0.0.0.0` và cổng từ biến `PORT`
- Health check: `/health/ready`
- Một instance duy nhất trên free tier

Blueprint chỉ auto-deploy sau khi GitHub checks đạt. Advisory lock ngăn hai
build cùng sửa schema/dữ liệu một lúc. Nếu sau này dùng gói có pre-deploy job,
chuyển command database sang release/pre-deploy job độc quyền thay vì build.

### Biến môi trường backend

| Biến | Bắt buộc | Giá trị/cách đặt |
|---|---:|---|
| `DATABASE_URL` | Có | Pooled PostgreSQL URL có TLS do Neon cấp |
| `JWT_SECRET_KEY` | Có | Secret ngẫu nhiên tối thiểu 64 byte; chỉ lưu ở Render |
| `CORS_ORIGINS` | Có | Origin Vercel thực tế, không có dấu `/` cuối; danh sách phân tách bằng dấu phẩy nếu có nhiều origin |
| `ALLOWED_HOSTS` | Có | Hostname Render được phép; Blueprint ban đầu cho phép subdomain Render |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Có | Thời hạn token phù hợp chính sách lớp học, ví dụ số phút dạng số nguyên |
| `ENVIRONMENT` | Có | `production` |
| `PYTHON_VERSION` | Theo Blueprint | `3.12.8` |
| `DEMO_TEACHER_PASSWORD` | Có khi seed DB mới | Mật khẩu demo riêng, tối thiểu 12 ký tự; chỉ lưu ở Render/password manager |
| `DEMO_STUDENT_PASSWORD` | Có khi seed DB mới | Mật khẩu demo khác, tối thiểu 12 ký tự; chỉ lưu ở Render/password manager |
| `DB_POOL_SIZE` | Theo Blueprint | `3`, giữ số kết nối thấp cho Neon Free |
| `DB_MAX_OVERFLOW` | Theo Blueprint | `1` |
| `DB_POOL_RECYCLE_SECONDS` | Tùy chọn | Mặc định `300` |
| `DB_POOL_TIMEOUT_SECONDS` | Tùy chọn | Mặc định `10` |
| `LOGIN_RATE_LIMIT_MAX_FAILURES` | Tùy chọn | Mặc định `10` lần thất bại |
| `LOGIN_RATE_LIMIT_WINDOW_SECONDS` | Tùy chọn | Mặc định `300` giây |
| `MAX_REQUEST_BODY_BYTES` | Tùy chọn | Mặc định `65536` byte |
| `CODE_RUNNER_ENABLED` | Theo quyết định vận hành | Blueprint mặc định `false`; chỉ bật cho nhóm tin cậy sau khi chấp nhận rõ rủi ro runner |
| `CODE_RUNNER_MAX_CONCURRENCY` | Theo Blueprint | `1` trên free instance |
| `CODE_RUNNER_RATE_MAX_REQUESTS` | Tùy chọn | Mặc định `20` request mỗi cửa sổ |
| `CODE_RUNNER_RATE_WINDOW_SECONDS` | Tùy chọn | Mặc định `60` giây |
| `PRACTICE_ATTEMPT_RETENTION` | Tùy chọn | Mặc định giữ 100 lần chạy gần nhất cho mỗi học sinh/bài |

Không đặt `DATABASE_URL` hoặc `JWT_SECRET_KEY` ở Vercel. Không bật `--reload`
trong production. Tạo JWT secret cục bộ rồi dán trực tiếp vào dashboard:

```bash
python -c "import secrets; print(secrets.token_urlsafe(64))"
```

Không ghi lại giá trị lệnh này trong tài liệu hoặc log.

Tạo hai mật khẩu demo khác nhau bằng password manager. Seed chỉ đọc các biến
này khi tạo user chưa tồn tại; đổi biến về sau không tự đổi password hash của
user đã có. Không công bố mật khẩu trong Git, Vercel hoặc tài liệu.

### CORS

Sau khi Vercel cấp URL thật, đặt `CORS_ORIGINS` đúng origin đó và redeploy
backend. Backend đọc danh sách origin phân tách bằng dấu phẩy. Chỉ thêm origin
development khi thực sự cần; không dùng wildcard. URL phải có scheme HTTPS,
không có path và không có dấu `/` cuối.

`ALLOWED_HOSTS` là hostname, không phải URL và không có scheme/path. Blueprint
khởi tạo với wildcard chỉ trong namespace Render; sau khi có hostname thật nên
thu hẹp về hostname service thực tế.

Xác minh preflight từ chính origin frontend. Một request từ origin khác phải
không nhận header CORS cho phép.

### Kiểm tra backend

Chỉ sau khi Render báo deploy thành công, kiểm tra trên URL thật:

- `GET /health` trả HTTP 200 và không lộ secret.
- `GET /health/ready` trả HTTP 200, `database=ok` và đúng Alembic revision.
- `GET /docs` và `GET /openapi.json` tải được qua HTTPS.
- `GET /api/v1/levels` hoạt động theo cơ chế xác thực thực tế.
- Login hợp lệ và login sai trả status phù hợp.
- Log không có lỗi migration, seed hoặc kết nối PostgreSQL.

Render có thể cold start. Không dùng dịch vụ ping liên tục để né cơ chế sleep.

## 5. Deploy frontend lên Vercel

Trong Vercel Dashboard chọn **Add New → Project**, import repository GitHub cá
nhân, rồi cấu hình:

- Root Directory: `frontend`
- Framework Preset: Vite
- Install Command: `npm ci`
- Build Command: `npm run build`
- Output Directory: `dist`
- Production branch: `main`

Lần deploy khởi tạo có thể chưa đặt API để Vercel cấp domain thật. Website chưa
được coi là hoạt động ở bước này. Sau khi backend Render đã có URL, đặt biến
public duy nhất cần thiết:

| Biến | Giá trị |
|---|---|
| `VITE_API_BASE_URL` | URL backend Render thực tế kèm path `/api/v1`; nhập trong Vercel Project Settings → Environment Variables |

Mọi biến `VITE_` đều xuất hiện trong bundle trình duyệt. Không đặt secret, mật
khẩu demo, JWT key hoặc database URL trong các biến này.

Sau khi cấu hình biến, redeploy frontend. SPA rewrite phải làm cho refresh trực
tiếp ở các route ứng dụng trả về `index.html` mà không rewrite nhầm static
assets. Kiểm tra Network tab để chắc chắn không request nào gọi `localhost` và
không có mixed content.

## 6. Thứ tự triển khai lần đầu

1. Hoàn tất test/build local và kiểm tra secret.
2. Push repository độc lập lên GitHub.
3. Tạo Neon database và lưu riêng direct/pooled connection strings.
4. Tạo/deploy project Vercel lần đầu để nhận frontend URL thật; chưa công bố
   website và chưa coi đây là deployment hoàn tất.
5. Nếu cần preflight, chạy migration và seed thủ công bằng direct connection;
   không chạy đồng thời với deploy.
6. Deploy backend Render với pooled connection và `CORS_ORIGINS` là frontend
   URL thật; build command có advisory lock sẽ migrate và seed idempotent.
7. Kiểm tra health, Swagger, OpenAPI và dữ liệu khóa học.
8. Đặt `VITE_API_BASE_URL` bằng URL backend thật rồi redeploy frontend.
9. Kiểm tra CORS ở cả origin được phép và origin khác.
10. Chạy toàn bộ luồng production và ghi bằng chứng vào
    `production_verification.md`.

Không điền URL theo mẫu và không tạo QR code trước khi URL thật đã được xác
minh.

## 7. Migration, seed và cập nhật phiên bản

Với mỗi bản cập nhật:

1. Chạy test và frontend build.
2. Nếu có migration, tạo backup trước khi deploy.
3. Kiểm tra migration trên database staging/Neon branch.
4. Push commit lên `main`.
5. Theo dõi build/deploy Render và Vercel.
6. Xác minh `alembic current`, health và các smoke test.
7. Cập nhật commit hash và kết quả trong `production_verification.md`.

Không sửa schema bằng `Base.metadata.create_all()` trong production. Không seed
trong lifespan của FastAPI.

## 8. Rollback

### Chỉ rollback code

Redeploy commit tốt gần nhất trên Render và deployment tương ứng trên Vercel.
Chỉ làm vậy nếu schema mới vẫn tương thích ngược với code cũ.

### Có thay đổi schema hoặc dữ liệu

1. Ngừng thao tác ghi của người dùng.
2. Tạo backup hiện trạng để phục vụ điều tra.
3. Chọn một trong hai phương án đã thử trên staging:
   - chạy `alembic downgrade` về revision cụ thể nếu migration có downgrade an
     toàn; hoặc
   - phục hồi bản backup vào database/branch mới rồi đổi `DATABASE_URL`.
4. Deploy lại commit tương thích.
5. Chạy smoke test trước khi mở lại website.

Không chạy `alembic downgrade -1` hoặc `pg_restore --clean` trên production chỉ
dựa vào phỏng đoán. Quy trình đầy đủ nằm trong
[`backup_and_restore.md`](backup_and_restore.md).

## 9. Log và vận hành

- Render: xem Events, Deploy logs và Logs của Web Service; tìm startup,
  migration, seed, lỗi database và request lỗi.
- Vercel: xem Deployments, Build Logs và Runtime/Network diagnostics.
- Neon: xem Monitoring, storage/compute usage và connection activity.

Không sao chép secret hoặc source code bài làm đầy đủ vào ticket/log. Khi chia
sẻ log, che JWT, cookie, username nhạy cảm và database URL.

Giới hạn và cách ứng xử khi cold start được ghi tại
[`free_tier_limitations.md`](free_tier_limitations.md).

## 10. Backup và khôi phục

Backup thủ công bằng direct PostgreSQL connection trước migration và theo lịch
vận hành. Không lưu dump trong Git hoặc filesystem tạm của Render. Xem lệnh,
kiểm tra backup và quy trình restore tại
[`backup_and_restore.md`](backup_and_restore.md).

## Điều kiện trước khi chia sẻ rộng

Stack miễn phí này phù hợp demo hoặc một lớp nhỏ, không phải hạ tầng có cam kết
production. Ngoài các smoke test, phải:

- load test với số học sinh dự kiến;
- giới hạn tốc độ login và request chạy code;
- không công khai danh sách học sinh, điểm hoặc bài làm;
- có quy trình tạo/xóa tài khoản và dữ liệu học sinh;
- tách runner code sang worker/container không có network, filesystem chỉ đọc,
  user không phải root và giới hạn CPU/RAM ở cấp hệ điều hành trước khi mở cho
  người dùng không tin cậy;
- công bố chính sách quyền riêng tư phù hợp quy định áp dụng.

`render.yaml` cố ý tắt runner mặc định vì subprocess trong cùng Web Service
không phải sandbox đủ mạnh cho Internet công cộng. Khi tắt, endpoint chạy thử
trả HTTP 503 và bước chạy code trong checklist không thể đạt. Bật lại chỉ phù
hợp lớp học tin cậy/quy mô nhỏ sau khi chủ vận hành chấp nhận rủi ro; để chia sẻ
rộng phải tách runner như yêu cầu trên. Đây là giới hạn chức năng đã biết, không
được che giấu khi bàn giao.

Cho đến khi các mục này và checklist production được xác minh, trạng thái triển
khai vẫn là **NOT DEPLOYED** và kiểm chứng production là **PENDING**.
