# Xử lý sự cố triển khai

Ngày cập nhật: 2026-07-29. Không dán JWT, password, database URL hoặc dữ liệu
học sinh vào issue/log khi chẩn đoán.

## GitHub Pages

| Triệu chứng | Nguyên nhân thường gặp | Cách xử lý |
| --- | --- | --- |
| Workflow dừng ở “Validate production configuration” | Thiếu/sai `VITE_API_BASE_URL` | Tạo repository variable là URL Render HTTPS kết thúc `/api/v1`; không dùng secret hoặc localhost. |
| JS/CSS trả 404 | Base path không trùng repository | Xem dòng “GitHub Pages base path”, kiểm tra artifact dùng `/<repo>/assets/...`, rồi chạy lại workflow. |
| Refresh route trả 404 | Dùng path route thay vì hash route | Dùng `/<repo>/#/admin/accounts` hoặc route hash tương ứng; không thêm đồng thời `404.html` fallback. |
| Back/Forward không đổi màn hình | Bundle cũ hoặc hash bị anchor nội dung ghi đè | Xác nhận commit mới đã deploy và URL dùng hash route; hard-refresh rồi kiểm tra lại. |
| Trang trắng nhưng asset 200 | Lỗi JavaScript/API config | Mở Console và Network, xác nhận bundle không gọi localhost và biến API có `/api/v1`. |
| Pages workflow không chạy | Push không chạm path filter hoặc Pages source sai | Chạy `workflow_dispatch`; trong Settings → Pages chọn **GitHub Actions**. |

## Frontend gọi backend

| Triệu chứng | Nguyên nhân thường gặp | Cách xử lý |
| --- | --- | --- |
| `Failed to fetch`/mixed content | API dùng HTTP | Đặt `VITE_API_BASE_URL=https://.../api/v1`, build/deploy lại. |
| Login 404 | Thiếu `/api/v1` trong API base | Sửa GitHub repository variable rồi chạy workflow thủ công. |
| CORS error | `CORS_ORIGINS` chứa repository path hoặc origin khác | Dùng `https://<owner>.github.io`, không có `/<repo>/` hoặc dấu `/` cuối; redeploy backend. |
| Request đầu tiên timeout | Render/Neon cold start | Chờ khoảng một phút và thử lại có giới hạn; không dùng keep-alive để né chính sách free tier. |
| API trả 401 | Thiếu/hết hạn/revoked JWT | Đăng nhập lại; không log token. |
| API trả 403 | Role hoặc phạm vi tài nguyên không đủ | Kiểm tra role/teacher assignment; backend cố ý từ chối, không chỉ ẩn nút frontend. |

## Render/FastAPI

| Triệu chứng | Nguyên nhân thường gặp | Cách xử lý |
| --- | --- | --- |
| Uvicorn chỉ hiện “Waiting for application startup” | Database không kết nối hoặc chưa ở Alembic head | Xem deploy log, kiểm tra Neon hoạt động, `DATABASE_URL`, TLS và migration. |
| Host header 400 | `ALLOWED_HOSTS` sai | Nhập exact `<service>.onrender.com`, không có `https://`/path. |
| `/health` 200 nhưng `/health/ready` 503 | DB/revision chưa sẵn sàng | Kiểm tra Neon và chạy `alembic current`; không stamp head theo phỏng đoán. |
| Build báo Neon pooler không hỗ trợ | URL có `-pooler` | Chọn Neon **Direct connection** có `sslmode=require`. Advisory lock theo session không chạy qua transaction pooler. |
| Build báo thiếu Admin | Database trống và thiếu bootstrap secret | Nhập `INITIAL_ADMIN_USERNAME`, `INITIAL_ADMIN_FULL_NAME`, `INITIAL_ADMIN_PASSWORD`, hoặc bootstrap tương tác từ máy quản trị. |
| Seed báo password yếu | Không đạt chính sách | Dùng password riêng dài 12–72 byte, có hoa, thường, số, ký tự đặc biệt; không gửi qua chat. |
| Readiness chậm hơn 5 giây | Cold start/DB connection chậm | Kiểm tra Neon scale-to-zero, connection timeout/quota; nâng gói nếu lịch học cần ổn định. |
| Runner trả 503 | `CODE_RUNNER_ENABLED=false` | Đây là mặc định an toàn. Không bật công khai cho đến khi runner được tách vào sandbox cô lập. |

## Database/migration

1. Xác nhận đúng project/branch/database mà không in URL:

   ```bash
   cd backend
   alembic current
   alembic heads
   ```

2. `current` phải là `0003_account_management_rbac (head)`.
3. Trước migration có dữ liệu, tạo backup và thử restore theo
   `backup_and_restore.md`.
4. Không dùng `drop`, `reset`, `stamp head`, `pg_restore --clean` hoặc downgrade
   production khi chưa có backup và thử nghiệm staging.
5. Nếu deploy đồng thời, `deploy_database.py` chờ advisory lock tối đa 15 phút;
   xem build nào đang giữ lock trước khi chạy lại.

## GitHub/Render chưa thể thao tác

Repository local hiện không có remote và môi trường Codex không có GitHub,
Render hoặc Neon credential/session. Đây không phải lỗi source. Chủ repository
cần tạo/chọn repository, quyết định public/private, cấp OAuth cho Render, tạo
Neon và nhập secret trực tiếp. Không gửi secret trong cuộc trò chuyện.

## Thu thập bằng chứng an toàn

- Ghi commit SHA, workflow/deploy ID, HTTP status, thời điểm và `X-Request-ID`.
- Chỉ ghi hostname/database project name khi cần; che username và toàn bộ query
  string của database URL.
- Với CORS, lưu headers nhưng không lưu `Authorization`.
- Sau khi sửa, cập nhật `Production_Verification.md`; không đổi trạng thái thành
  success nếu chưa truy cập URL Internet thật.
