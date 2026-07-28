# Triển khai backend và database

Ngày cập nhật: 2026-07-29.

## Trạng thái

**NOT DEPLOYED.** Render service, Neon database và URL dưới đây chưa được tạo
hoặc xác minh trong môi trường hiện tại.

| Thuộc tính | Cấu hình repository |
| --- | --- |
| Backend platform | Render Web Service, Blueprint |
| Database | Neon PostgreSQL |
| Repository | `<github-owner>/<repository-name>` |
| Branch | `main` |
| Blueprint | `render.yaml` ở repository root |
| Service name | `python-school-api` |
| Region | Singapore |
| Plan | Render Free |
| Root directory | `backend` |
| Runtime | Python 3.12.8 |
| Health check | `/health/ready` |
| Backend URL | `https://<render-service-name>.onrender.com` — placeholder |

Render + Neon được chọn vì repository đã có `render.yaml`, FastAPI bind
`PORT/0.0.0.0`, PostgreSQL driver, Alembic và quy trình backup Neon. Không dùng
SQLite hoặc filesystem Render cho production.

## 1. Command thực tế

Build command trong Blueprint:

```bash
python -m pip install --upgrade pip && \
python -m pip install -r requirements.txt && \
python -m app.scripts.deploy_database
```

Start command:

```bash
python -m uvicorn app.main:app \
  --host 0.0.0.0 \
  --port "$PORT" \
  --workers 1 \
  --no-server-header \
  --timeout-keep-alive 5
```

Không dùng `--reload`. Render tự cung cấp `PORT`.

`backend/Dockerfile` là phương án container dự phòng và chạy non-root, nhưng
Blueprint hiện dùng native Python runtime; không cấu hình service thành Docker
nếu vẫn dùng command trên.

## 2. Tạo Neon PostgreSQL

1. Tạo Neon project trong region gần Render Singapore nếu danh sách region tài
   khoản cho phép.
2. Tạo database và role riêng cho ứng dụng.
3. Mở **Connect** và chọn **Direct connection**, không chọn pooled endpoint.
4. Bật/yêu cầu TLS; connection string thường có `sslmode=require`.
5. Lưu URL trong secret manager, không dán vào source/tài liệu/ticket.
6. Tạo một branch/database tạm để thử migration trước production.

### Vì sao dùng direct URL

`deploy_database.py` giữ PostgreSQL session-level advisory lock trong lúc chạy
Alembic và seed. Neon PgBouncer dùng transaction pooling, không giữ session
state và Neon khuyên migration ORM dùng direct connection. Code hiện chưa có
biến migration URL riêng, nên:

```text
DATABASE_URL = Neon direct TLS URL
DB_POOL_SIZE = 3
DB_MAX_OVERFLOW = 1
workers = 1
```

Không thay `DATABASE_URL` bằng hostname có `-pooler` cho deployment hiện tại.
Muốn dùng pooled runtime sau này phải bổ sung và kiểm thử
`DATABASE_MIGRATION_URL` direct riêng trước.

## 3. Preflight migration trên Neon

Thực hiện từ máy quản trị tin cậy, không ghi URL vào shell history:

```bash
cd backend
read -rs "NEON_DIRECT_URL?Neon direct DATABASE_URL: "
export DATABASE_URL="$NEON_DIRECT_URL"
alembic upgrade head
python -m app.scripts.seed_database
alembic current
alembic heads
unset DATABASE_URL NEON_DIRECT_URL
```

Revision current phải trùng head duy nhất. Không chạy preflight đồng thời với
Render build. Trước migration production có dữ liệu, backup theo
`backup_and_restore.md`.

## 4. Tạo Render Blueprint

Yêu cầu: repository đã push lên GitHub và CI của `main` đạt.

1. Đăng nhập Render.
2. Chọn **New → Blueprint**.
3. Kết nối đúng GitHub account/repository.
4. Chọn branch `main`.
5. Xác nhận Render đọc `render.yaml` tại root.
6. Kiểm tra service root là `backend`, runtime Python, plan Free.
7. Nhập mọi biến có `sync: false` trước deploy đầu.
8. Chọn apply/deploy và theo dõi build log.

`autoDeployTrigger: checksPass` yêu cầu GitHub checks đạt trước auto-deploy.
Không kết nối nhầm repository hoặc branch chứa dữ liệu thử nghiệm.

## 5. Biến bắt buộc lần deploy đầu

Danh sách đầy đủ nằm trong `Production_Environment_Variables.md`. Tối thiểu:

```text
DATABASE_URL=<NEON_DIRECT_TLS_URL>
JWT_SECRET_KEY=<RANDOM_SECRET>
ENVIRONMENT=production
CORS_ORIGINS=https://<github-owner>.github.io
ALLOWED_HOSTS=<render-service-name>.onrender.com
INITIAL_ADMIN_USERNAME=<admin-username>
INITIAL_ADMIN_FULL_NAME=<admin-full-name>
INITIAL_ADMIN_PASSWORD=<strong-bootstrap-password>
DEMO_TEACHER_PASSWORD=<different-strong-password>
DEMO_STUDENT_PASSWORD=<different-strong-password>
```

Ba password phải khác nhau, dài 12–72 byte và có chữ hoa, chữ thường, số, ký
tự đặc biệt. `JWT_SECRET_KEY` tối thiểu 32 ký tự; nên tạo token ngẫu nhiên dài:

```bash
python -c "import secrets; print(secrets.token_urlsafe(64))"
```

Không paste output vào Git hoặc chat.

`CORS_ORIGINS` là origin Pages, không phải full project URL:

```text
Đúng: https://<github-owner>.github.io
Sai:  https://<github-owner>.github.io/<repository-name>/
```

`ALLOWED_HOSTS` chỉ là hostname, không có `https://` hoặc path. Trong
`render.yaml`, biến này là `sync: false`: chọn service name trước, nhập exact
`<service-name>.onrender.com` ngay lần deploy đầu và không dùng wildcard toàn
cục.

## 6. Migration, seed và Admin đầu tiên

Render build chạy `python -m app.scripts.deploy_database`:

1. lấy advisory lock;
2. `alembic upgrade head`;
3. chạy seed idempotent;
4. tạo Admin đầu tiên khi database chưa có Admin và `INITIAL_ADMIN_*` hợp lệ;
5. tạo tài khoản/nội dung demo nếu chưa tồn tại.

Không chạy migration hoặc seed trong FastAPI startup. Build sẽ fail rõ ràng nếu
thiếu password bootstrap ở database trống.

Sau khi Admin đầu tiên và demo users được xác nhận:

- xóa `INITIAL_ADMIN_PASSWORD` khỏi Render;
- có thể xóa demo password khỏi Render nếu chắc chắn các demo user đã tồn tại
  và quy trình sau không cần tạo lại;
- lưu credential trong password manager;
- đổi/reset password bằng API Admin, không đổi env để mong cập nhật hash cũ.

### Bootstrap từ máy quản trị

Nếu không muốn giữ initial password trong Render lần đầu:

1. migrate Neon bằng direct URL;
2. chạy:

```bash
DATABASE_URL="$NEON_DIRECT_URL" \
  python -m app.scripts.create_initial_admin
```

3. sau đó deploy Render với database đã có Admin.

Render Free không có shell/one-off job. Không ghi password vào command line;
ưu tiên interactive `getpass` hoặc secret environment tạm.

## 7. Kiểm tra sau deploy

Chỉ dùng URL do Render cấp:

```bash
curl -fsS https://<render-service-name>.onrender.com/health
curl -fsS https://<render-service-name>.onrender.com/health/ready
```

Kỳ vọng:

```json
{"status":"ok","course_version":"2.0","python_version":"3.12+"}
```

Readiness phải trả `status=ready`, `database=ok` và revision
`0003_account_management_rbac`.

Kiểm tra CORS:

```bash
curl -i \
  -H "Origin: https://<github-owner>.github.io" \
  https://<render-service-name>.onrender.com/health
```

Preflight:

```bash
curl -i -X OPTIONS \
  -H "Origin: https://<github-owner>.github.io" \
  -H "Access-Control-Request-Method: POST" \
  -H "Access-Control-Request-Headers: authorization,content-type" \
  https://<render-service-name>.onrender.com/api/v1/auth/login
```

Lặp lại với `https://untrusted.example`; response không được có
`Access-Control-Allow-Origin` cho origin đó.

Không ghi JWT/password vào terminal transcript công khai.

## 8. Log, restart và deploy

Trong Render service:

- **Events**: deploy/restart/rollback history.
- **Logs**: startup, request và runtime error.
- **Deploy logs**: dependency, migration và seed.
- **Manual Deploy → Deploy latest commit**: chạy lại bản mới nhất.
- **Manual Deploy → Clear build cache & deploy**: chỉ dùng khi cache dependency
  thực sự gây lỗi.

Tìm request bằng `X-Request-ID`. Backend không log body/token, nhưng vẫn phải
che username, database URL và dữ liệu học sinh trước khi chia sẻ log.

## 9. Rollback

### Code-only, schema tương thích

Render Free hỗ trợ rollback hai deploy trước gần nhất. Chọn deployment tốt đã
biết, rollback/redeploy, rồi kiểm tra health và ba role.

### Có migration/data change

1. Dừng hoặc chặn thao tác ghi.
2. Backup trạng thái lỗi để điều tra.
3. Restore backup vào Neon branch/database mới, hoặc dùng Alembic downgrade
   chỉ khi đã thử trên staging.
4. Đổi `DATABASE_URL` sang direct URL của database đã restore.
5. Deploy commit tương thích.
6. Chạy toàn bộ smoke test.

Không chạy `pg_restore --clean` hoặc `alembic downgrade` trên production theo
phỏng đoán. Xem `backup_and_restore.md`.

## 10. Giới hạn hiện hành

Theo tài liệu chính thức kiểm tra ngày 2026-07-29:

### Render Free

- Render nói Free instances không dành cho production, phù hợp hobby/demo.
- Web service sleep sau 15 phút không có inbound traffic.
- Cold start khoảng một phút.
- 750 free instance-hours/workspace/tháng.
- Filesystem tạm; dữ liệu/file local mất khi restart/redeploy/spin-down.
- Không persistent disk, scale nhiều instance, shell/SSH hoặc one-off job.
- Rollback chỉ hai deploy trước gần nhất.
- Outbound bandwidth/build pipeline dùng quota workspace; vượt quota có thể
  dừng service/build nếu không có payment method.

Không dùng ping liên tục để né sleep.

### Neon Free

- 0 USD, không giới hạn thời gian và không yêu cầu thẻ;
- 100 CU-hours/tháng cho mỗi project;
- 0,5 GB storage/project;
- compute tối đa 2 CU/8 GB RAM;
- scale-to-zero sau 5 phút idle;
- 5 GB public egress/tháng;
- restore/time travel tối đa 6 giờ hoặc 1 GB thay đổi;
- metrics/log retention 1 ngày.

Quota có thể thay đổi; kiểm tra pricing/dashboard trước mỗi kỳ học.

### Runner code

Blueprint đặt `CODE_RUNNER_ENABLED=false`; endpoint chạy code trả 503. Không bật
cho Internet công cộng trên cùng API process. Muốn có đầy đủ chức năng này,
tách runner sang worker/container không network, filesystem read-only và giới
hạn CPU/RAM trước.

## 11. Nâng cấp khi vượt giới hạn

- Nâng Render lên paid instance để bỏ sleep, có thêm compute/disk/shell theo
  plan.
- Nâng Neon khi storage/CU-hour/restore window không đủ.
- Tách migration thành pre-deploy/release job dùng direct URL.
- Tách code runner khỏi API.
- Thêm staging database/service trước migration lớn.

Nguồn chính thức:

- [Render Free](https://render.com/docs/free)
- [Render Web Services](https://render.com/docs/web-services)
- [Neon pricing](https://neon.com/pricing)
- [Neon connection pooling](https://neon.com/docs/connect/connection-pooling)
