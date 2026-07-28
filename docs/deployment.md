# Triển khai website

Tài liệu này là điểm vào tương thích cho các link cũ. Bộ tài liệu deployment
chuẩn hiện dùng:

- Frontend: GitHub Pages.
- Backend: Render Web Service.
- Database: Neon PostgreSQL direct TLS.
- Trạng thái: **NOT DEPLOYED** — chưa có Git remote, resource hoặc URL Internet
  được xác minh.

## Kiến trúc

```mermaid
flowchart LR
    U[Người dùng] -->|HTTPS| P[GitHub Pages\nReact/Vite]
    P -->|HTTPS REST + Bearer JWT| R[Render\nFastAPI/Uvicorn]
    R -->|TLS PostgreSQL| N[(Neon)]
    G[GitHub main] -->|Pages Actions| P
    G -->|CI checks pass| R
```

GitHub Pages chỉ nhận `frontend/dist`. FastAPI chạy trên Render và dữ liệu nằm
ở Neon; không copy backend/database vào Pages artifact.

## Command chính

Frontend:

```bash
npm --prefix frontend ci
npm --prefix frontend run typecheck
VITE_API_BASE_URL=https://<render-host>/api/v1 \
VITE_APP_BASE_PATH=/<repository-name>/ \
npm --prefix frontend run build
```

Backend build/deploy database, chạy trong `backend/`:

```bash
python -m pip install -r requirements.txt
python -m app.scripts.deploy_database
```

Backend start production:

```bash
exec python -m uvicorn app.main:app \
  --host 0.0.0.0 \
  --port "$PORT" \
  --workers 1 \
  --no-server-header \
  --timeout-keep-alive 5
```

## Thứ tự triển khai

1. Rà secret, commit và push `main` lên repository GitHub đã được chủ sở hữu
   chọn.
2. Tạo Neon database/role và lấy **direct TLS URL**. Không dùng hostname
   `-pooler`: deployment giữ advisory lock theo session.
3. Tạo Render Blueprint từ `render.yaml`, nhập các biến `sync: false`, chạy
   migration/seed và xác minh `/health` + `/health/ready`.
4. Tạo GitHub repository variable `VITE_API_BASE_URL` là URL Render HTTPS kèm
   `/api/v1`.
5. Trong Settings → Pages chọn **GitHub Actions**, chạy workflow Pages và lấy
   URL từ deployment output.
6. Đặt `CORS_ORIGINS=https://<owner>.github.io` và `ALLOWED_HOSTS` là exact
   Render hostname, redeploy backend.
7. Kiểm tra CORS, login, ba role, hash routes và persistence; ghi bằng chứng vào
   `Production_Verification.md`.

Không nhập secret vào chat hoặc Git. Không chạy migration production phá hủy,
không dùng SQLite trên filesystem Render và không tuyên bố thành công trước khi
có URL thật.

## Tài liệu chi tiết

- [Phân tích kiến trúc](Deployment_Architecture_Analysis.md)
- [GitHub Pages](GitHub_Pages_Frontend_Deployment.md)
- [Render + Neon](Backend_Deployment.md)
- [Biến môi trường](Production_Environment_Variables.md)
- [Xác minh production](Production_Verification.md)
- [Xử lý sự cố](Deployment_Troubleshooting.md)
- [Trạng thái continuation](Deployment_Continuation_Status.md)
- [Backup/restore](backup_and_restore.md)
- [Giới hạn free tier](free_tier_limitations.md)

`CODE_RUNNER_ENABLED=false` là giới hạn production có chủ đích cho đến khi có
runner sandbox riêng. GitHub Pages cũng không được GitHub khuyến nghị cho giao
dịch nhạy cảm như gửi password; kiến trúc bắt buộc này chỉ nên dùng demo/nhóm
giáo dục tin cậy trước khi đánh giá nền tảng phù hợp hơn cho dữ liệu thật.
