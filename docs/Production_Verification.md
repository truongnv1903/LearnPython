# Xác minh production

Ngày cập nhật: 2026-07-29 (Asia/Ho_Chi_Minh).

## Trạng thái tổng thể

**Deployment: NOT DEPLOYED. Production verification: PENDING.**

Mã nguồn/config local đã qua kiểm thử, nhưng không có Git remote, credential,
Neon/Render resource, GitHub Pages deployment hoặc URL Internet để xác minh.
Không đổi trạng thái thành `SUCCESS` chỉ dựa trên kiểm thử local.

| Trường | Giá trị |
| --- | --- |
| Source checkpoint | `422d6074df1a88f8e1917a23e0e3da9f5bbb3b92` + working tree chưa commit |
| Branch | `main` |
| GitHub repository | PENDING — local chưa có remote |
| Frontend platform/URL | GitHub Pages / **chưa triển khai hoặc chưa xác minh** |
| Backend platform/URL | Render / **chưa triển khai hoặc chưa xác minh** |
| Health URL | **Chưa triển khai hoặc chưa xác minh** |
| Database | Neon PostgreSQL / chưa tạo hoặc xác minh |
| Commit đã deploy | PENDING |
| Người/thời điểm/browser production | PENDING |

## 1. Bằng chứng local đã đạt

| Kiểm tra | Kết quả | Bằng chứng |
| --- | --- | --- |
| Dependency frontend | PASS | `npm ci`: 26 package, 0 vulnerability |
| Frontend lint | N/A | Chưa có lint script; workflow chạy `--if-present` |
| Frontend unit test | N/A | Chưa có test script |
| TypeScript | PASS | `npm run typecheck` |
| GitHub Pages build | PASS | API HTTPS mô phỏng, base `/THCS_Python/` |
| Asset base | PASS | `index.html` dùng `/THCS_Python/assets/...` |
| Bundle scan | PASS | Có API HTTPS mô phỏng; không có localhost/test password |
| Backend tests | PASS | 28 test trong 69.52 giây |
| Auth/RBAC tests | PASS | Admin CRUD, teacher scope/IDOR, student denial, token revoke, last-admin |
| Production config tests | PASS | Direct/TLS accepted; pooler/local/non-TLS/CORS path/host URL rejected |
| Alembic | PASS | `current` và `heads` cùng `0003_account_management_rbac` |
| Seed idempotent | PASS | 5 level, 50 lesson, 300 example, 400 exercise, 100 source |
| Course validation | PASS | 0 invalid lesson, 0 failed example, 0 exact duplicate |
| YAML parse | PASS | Test workflow, Pages workflow, `render.yaml` |
| Markdown local links | PASS | README/docs không có link file nội bộ bị thiếu |
| Diff hygiene | PASS | Staged và unstaged `git diff --check` |
| Secret pattern scan | PASS | Không có credential production; chỉ có placeholder PostgreSQL trong env example |
| GitHub Actions run | PENDING | Không có remote/repository để chạy workflow |
| Local `/health` | PASS | HTTP 200, không lộ secret |
| Local `/health/ready` | PASS | HTTP 200, database OK, migration `0003` |
| Local CORS allow | PASS | `https://school-owner.github.io` được allow |
| Local CORS deny | PASS | Origin không tin cậy trả 400, không có allow-origin |
| API chưa login | PASS | `/api/v1/auth/me` trả 401 |
| Docker build | NOT RUN | Không có Docker CLI/daemon |
| Live PostgreSQL | PENDING | Không có Neon credential/resource |

## 2. Frontend production — PENDING

Sau khi workflow trả URL thật, kiểm tra và ghi bằng chứng:

| Kiểm tra | Trạng thái | Bằng chứng cần ghi |
| --- | --- | --- |
| URL Pages tải qua HTTPS | PENDING | URL từ deployment output |
| Không có màn hình trắng/asset 404 | PENDING | Network/Console |
| Base path đúng repository | PENDING | Asset request paths |
| Hash route refresh trực tiếp | PENDING | `#/profile`, Admin, Teacher |
| Back/Forward và route guard | PENDING | Ba role + ẩn danh |
| Mobile viewport | PENDING | Kích thước thiết bị/trình duyệt |
| API không gọi localhost/mixed content | PENDING | Network request URL |
| Login/logout | PENDING | HTTP status, không ghi credential |

## 3. Backend/database production — PENDING

| Kiểm tra | Trạng thái | Bằng chứng cần ghi |
| --- | --- | --- |
| Render deploy đúng commit | PENDING | Deploy ID + commit SHA |
| HTTPS `/health` 200 | PENDING | Status/body/thời gian cold start |
| HTTPS `/health/ready` 200 | PENDING | DB OK + revision `0003` |
| Neon direct TLS | PENDING | Chỉ ghi project/branch đã che thông tin |
| Migration/seed build thành công | PENDING | Deploy log không chứa secret |
| Dữ liệu còn sau restart/redeploy | PENDING | Record thử đã ẩn danh |
| Allowed Pages CORS | PENDING | Response headers |
| Untrusted CORS bị từ chối | PENDING | Không có allow-origin |
| API chưa login trả 401 | PENDING | Endpoint/status |
| API sai role trả 403/404 scope | PENDING | Endpoint/status |
| Không stack trace/secret trong response | PENDING | Response/log review |
| Backup và restore thử | PENDING | Checksum + branch tạm, không đính kèm dump |

## 4. Account/RBAC production — PENDING

Không dùng dữ liệu học sinh thật trong smoke test.

| Vai trò | Kiểm tra | Trạng thái |
| --- | --- | --- |
| Admin | Login; list/create/detail/update/lock/reset/role/delete account; audit | PENDING |
| Admin | Không tự xóa/khóa/đổi role; không xóa Admin cuối | PENDING |
| Teacher | Sửa profile/đổi password và quản lý đúng học sinh được gán | PENDING |
| Teacher | Không sửa Admin, teacher khác hoặc student ngoài scope | PENDING |
| Student | Học/xem profile read-only; không vào/call account management | PENDING |
| Tất cả | Password/hash/JWT không xuất hiện trong API response/log | PENDING |

## 5. Chức năng học và giới hạn

| Kiểm tra | Trạng thái | Ghi chú |
| --- | --- | --- |
| Hiển thị 5 level/50 bài | PENDING | Local đã đạt |
| Mở bài, ví dụ, nguồn | PENDING | |
| Lưu tiến độ/submission/grade | PENDING | Phải tồn tại sau redeploy |
| Chạy code Python | BLOCKED BY DESIGN | `CODE_RUNNER_ENABLED=false` trên Internet công cộng |

Runner chỉ được chuyển sang PASS sau khi có worker/container sandbox riêng hoặc
chủ vận hành phê duyệt rõ rủi ro cho nhóm tin cậy. Không bật âm thầm trên cùng
Web Service.

## 6. Free-tier và chính sách — PENDING/KNOWN LIMITATION

- Đo cold start Render + Neon và timeout/retry thực tế.
- Kiểm tra quota instance hours, bandwidth, build minutes, Neon CU/storage.
- Load test theo số học sinh dự kiến trước khi dùng thật.
- GitHub Pages nói không nên dùng cho giao dịch nhạy cảm như gửi password;
  deployment bắt buộc này chỉ nên coi là demo/giáo dục tin cậy cho đến khi chủ
  sở hữu đánh giá điều khoản, quyền riêng tư và static host phù hợp hơn.

## 7. Biên bản sau deployment

Chỉ điền khi có bằng chứng Internet:

| Trường | Giá trị |
| --- | --- |
| Deployment status | NOT DEPLOYED |
| Frontend URL | PENDING |
| Backend URL | PENDING |
| Health check | PENDING |
| Commit | PENDING |
| Migration/seed | PENDING |
| Login/RBAC | PENDING |
| CORS | PENDING |
| Persistence | PENDING |
| Lỗi còn lại | Runner/policy/free-tier; cập nhật sau test |
| Người phê duyệt | PENDING |

Khi có lỗi, ghi bước tái hiện, thời điểm, status, `X-Request-ID` và deploy ID;
không ghi token, password, database URL hoặc dữ liệu học sinh.
