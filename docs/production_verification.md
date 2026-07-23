# Xác minh production

## Trạng thái tổng thể

**Deployment: NOT DEPLOYED. Production verification: PENDING — chưa có URL
production thực tế để kiểm tra.**

Tài liệu này không chứa URL mẫu. Chỉ cập nhật URL sau khi nền tảng đã cấp, HTTPS
hoạt động và một người kiểm thử đã mở được từ mạng Internet công cộng.

| Hạng mục | Trạng thái | Bằng chứng |
|---|---|---|
| Frontend URL | PENDING | Chưa được cung cấp |
| Backend URL | PENDING | Chưa được cung cấp |
| Swagger URL | PENDING | Chưa được cung cấp |
| GitHub repository | PENDING | Chưa có repository dành riêng được xác minh |
| Frontend provider | PENDING | Dự kiến Vercel, chưa tạo project |
| Backend provider | PENDING | Dự kiến Render, chưa tạo service |
| Database provider | PENDING | Dự kiến Neon, chưa tạo database được xác minh |
| Commit đã deploy | PENDING | Chưa deploy |
| Ngày deploy | PENDING | Chưa deploy |

Không đổi trạng thái tổng thể thành `SUCCESS` cho đến khi mọi tiêu chí bắt buộc
bên dưới đã đạt. Nếu một phần đã deploy nhưng còn lỗi chức năng, dùng `PARTIAL`
và ghi lỗi cụ thể.

## Kiểm tra release local ngày 24/07/2026

Các kết quả này chỉ xác nhận source/config local, không thay thế kiểm thử trên
Internet:

| Kiểm tra | Kết quả |
|---|---|
| Repository độc lập | PASS — nhánh local `main`, không còn thuộc repository cha |
| Backend test | PASS — 8/8 test |
| Alembic + seed trên database sạch | PASS |
| Seed chạy lặp lại | PASS — không nhân đôi dữ liệu |
| Số lượng seed | PASS — 5 level, 50 lesson, 300 example, 400 exercise, 100 source |
| PostgreSQL migration SQL offline | PASS — driver psycopg và URL percent-encoded được xử lý |
| Frontend dependency install | PASS — `npm ci` |
| Frontend TypeScript/build | PASS — `npm run typecheck`, `npm run build` |
| Bundle scan | PASS — không có URL localhost hoặc password demo |
| Tracked-file secret scan | PASS — không phát hiện credential production |
| Docker image build | NOT RUN — môi trường kiểm tra không có Docker daemon/CLI |
| Live PostgreSQL/Neon | PENDING — chưa có account/database production |
| GitHub Actions | PENDING — workflow đã tạo nhưng chưa có remote để chạy |
| Browser production test | PENDING — không có browser/account session |

## Người xác minh

| Trường | Giá trị |
|---|---|
| Người kiểm thử | PENDING |
| Thời điểm kiểm thử (UTC+7) | PENDING |
| Thiết bị/trình duyệt | PENDING |
| Mạng kiểm thử bên ngoài | PENDING |

## 1. Domain và HTTPS

| Kiểm tra | Trạng thái | Bằng chứng/ghi chú |
|---|---|---|
| Frontend truy cập được từ Internet | PENDING | |
| Backend truy cập được từ Internet | PENDING | |
| Cả hai dùng HTTPS hợp lệ | PENDING | |
| Không redirect về localhost | PENDING | |
| Không có mixed-content | PENDING | |
| Refresh route con không trả 404 | PENDING | |

## 2. Backend

| Kiểm tra | Trạng thái | Bằng chứng/ghi chú |
|---|---|---|
| `GET /health` trả HTTP 200 | PENDING | Ghi status, thời gian phản hồi và response đã che dữ liệu nhạy cảm |
| `GET /health/ready` trả HTTP 200 | PENDING | Xác minh database và Alembic revision |
| `GET /docs` tải Swagger | PENDING | |
| `GET /openapi.json` trả schema | PENDING | |
| API level trả status mong đợi | PENDING | |
| Không trả stack trace | PENDING | |
| Debug/reload đã tắt | PENDING | |
| CORS chỉ cho phép frontend production | PENDING | Kiểm tra cả origin hợp lệ và origin bị từ chối |
| Không có secret trong response/log | PENDING | |
| Cold start được xử lý thân thiện | PENDING | |

## 3. Database, migration và seed

| Kiểm tra | Trạng thái | Bằng chứng/ghi chú |
|---|---|---|
| Backend kết nối Neon qua TLS | PENDING | Không ghi connection string |
| `alembic current` trùng `alembic heads` | PENDING | Ghi revision, không ghi URL DB |
| Seed hoàn tất không lỗi | PENDING | |
| Seed chạy lại không nhân đôi dữ liệu | PENDING | |
| Có 5 level | PENDING | |
| Có 50 lesson | PENDING | |
| Ví dụ, bài luyện tập, homework và nguồn tồn tại | PENDING | |
| Submission còn sau restart/redeploy backend | PENDING | |
| SQLite/filesystem Render không chứa dữ liệu production | PENDING | |
| Backup đã tạo và thử restore | PENDING | Ghi checksum/vị trí an toàn, không đính kèm dump |

## 4. Frontend

| Kiểm tra | Trạng thái | Bằng chứng/ghi chú |
|---|---|---|
| Production build thành công | PENDING | Ghi commit và build ID |
| Trang chủ tải được | PENDING | |
| Không có console error nghiêm trọng | PENDING | |
| Bundle không chứa secret | PENDING | |
| Không gọi API localhost | PENDING | |
| Timeout/retry cold start có giới hạn | PENDING | |
| Runner được tách riêng hoặc rủi ro đã được phê duyệt | PENDING | Blueprint hiện tắt runner theo mặc định |
| Giao diện dùng được trên desktop | PENDING | |
| Giao diện dùng được trên điện thoại/tablet | PENDING | |

## 5. Luồng học sinh

Dùng tài khoản demo không chứa dữ liệu cá nhân thật. Không ghi mật khẩu vào
repository hoặc tài liệu này.

| Bước | Trạng thái | Bằng chứng/ghi chú |
|---|---|---|
| Đăng nhập học sinh | PENDING | |
| Thấy đủ 5 level | PENDING | |
| Mở Level 1, Bài 1 | PENDING | |
| Nội dung và 6 ví dụ hiển thị đúng | PENDING | |
| Chạy một ví dụ | PENDING | |
| Làm một bài luyện tập | PENDING | |
| Nộp homework lần đầu | PENDING | Ghi submission ID đã ẩn danh |
| Nộp lại bị từ chối đúng nghiệp vụ | PENDING | Ghi HTTP status/message, không ghi code riêng tư |
| Đăng xuất | PENDING | |

## 6. Luồng giáo viên và chấm điểm

| Bước | Trạng thái | Bằng chứng/ghi chú |
|---|---|---|
| Đăng nhập giáo viên | PENDING | |
| Học sinh không gọi được API giáo viên | PENDING | |
| Giáo viên thấy bài chưa chấm | PENDING | |
| Mở đúng bài nộp | PENDING | |
| Cho điểm và nhận xét | PENDING | |
| Điểm được lưu sau reload/restart | PENDING | |
| Học sinh xem được điểm và nhận xét | PENDING | |
| Dữ liệu học sinh khác không bị công khai | PENDING | |

## 7. Bảo mật và quyền riêng tư

| Kiểm tra | Trạng thái | Bằng chứng/ghi chú |
|---|---|---|
| Không có secret trong Git history | PENDING | |
| Mật khẩu được hash | PENDING | |
| JWT secret chỉ nằm trong backend secret store | PENDING | |
| Phân quyền được kiểm tra ở backend | PENDING | |
| Không công khai danh sách/điểm/bài làm | PENDING | |
| Login và chạy code có rate limit phù hợp | PENDING | |
| Runner code đã được cô lập cho Internet công cộng | PENDING | |
| Chính sách quyền riêng tư/quy trình xóa dữ liệu đã có | PENDING | |

## 8. Kết quả tải và free tier

| Kiểm tra | Trạng thái | Bằng chứng/ghi chú |
|---|---|---|
| Đã đo cold start Render | PENDING | Ghi p50/p95 nếu có |
| Đã kiểm thử số học sinh đồng thời dự kiến | PENDING | Ghi kịch bản và kết quả |
| Render RAM/CPU không vượt ngưỡng | PENDING | |
| Render outbound/build minutes còn đủ | PENDING | |
| Neon storage/CU-hours/egress còn đủ | PENDING | |
| Vercel transfer/build quota còn đủ | PENDING | |

## 9. Rollback

| Kiểm tra | Trạng thái | Bằng chứng/ghi chú |
|---|---|---|
| Commit tốt gần nhất được ghi nhận | PENDING | |
| Có backup trước migration | PENDING | |
| Restore thử sang database/branch tạm thành công | PENDING | |
| Quy trình rollback code đã được thử | PENDING | |

## Biên bản kết luận

Chỉ điền sau khi kiểm thử:

| Trường | Giá trị |
|---|---|
| Deployment status | NOT DEPLOYED |
| Health check | PENDING |
| Migration | PENDING |
| Seed | PENDING |
| Login học sinh | PENDING |
| Nộp bài một lần | PENDING |
| Giáo viên chấm điểm | PENDING |
| Học sinh xem điểm | PENDING |
| Lỗi còn lại | PENDING |
| Người phê duyệt | PENDING |

Nếu có lỗi, ghi bước tái hiện, thời điểm, status code và deployment/commit ID;
không dán JWT, password, database URL hoặc dữ liệu học sinh vào tài liệu.
