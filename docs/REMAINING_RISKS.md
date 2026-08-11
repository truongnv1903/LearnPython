# Rủi ro và công việc còn lại

Ngày đánh giá: 2026-07-29.

| Rủi ro | Mức ảnh hưởng | Trạng thái / phụ thuộc | Khuyến nghị |
|---|---|---|---|
| Không có frontend lint | Trung bình | `package.json` không có `lint` | Thêm ESLint + React/TypeScript rules và bắt buộc trong CI |
| Không có frontend unit/component test | Cao | Chưa có Vitest/Testing Library | Tách API client/feature khỏi `main.tsx`, test 401/403, form, role navigation và error states |
| Không có browser E2E tự động | Cao | Chưa có Playwright/Cypress | Thêm E2E cho login từng role, student submit, teacher grade, admin account CRUD và direct-URL denial |
| Responsive/a11y mới được rà tĩnh | Trung bình | Chưa chạy viewport/keyboard/screen-reader audit | Chạy Playwright tại desktop/tablet/mobile, axe và keyboard-only; lưu ảnh/báo cáo CI |
| Frontend tập trung trong một file lớn | Trung bình | `frontend/src/main.tsx` chứa nhiều feature | Tách API client, auth/session, pages và reusable form theo từng PR nhỏ có test |
| JWT chỉ thu hồi theo user-wide `token_version` | Thấp–Trung bình | Không có refresh token/session registry | Nếu cần multi-device session management, thêm bảng session hash + revoke theo phiên; không lưu raw token |
| Rate limit login lưu trong memory | Trung bình khi scale ngang | Mỗi worker/instance có bộ đếm riêng | Dùng Redis/gateway rate limit cho production nhiều instance |
| Code runner không phải sandbox hệ điều hành hoàn chỉnh | Cao nếu bật public | Production mặc định `CODE_RUNNER_ENABLED=false` | Giữ tắt cho đến khi tách worker/container sandbox có CPU/memory/time/network isolation |
| Chưa xác minh deployment thật | Cao | Thiếu Git remote, URL Render/Pages/Neon và quyền truy cập | Sau deploy, chạy checklist `Production_Verification.md`, smoke test RBAC và backup/restore drill |
| PostgreSQL parity chỉ dựa vào CI | Trung bình | Local audit dùng cấu hình hiện có; không có production DB | Xem kết quả CI PostgreSQL trước release; chạy migration trên clone/staging với backup |

## Thứ tự xử lý đề xuất

1. Thêm frontend component/integration test và E2E RBAC.
2. Thêm lint/a11y/responsive checks vào CI.
3. Xác minh staging PostgreSQL và migration/restore.
4. Chỉ sau đó mới chạy production smoke test với URL và tài khoản kiểm thử được
   cấp qua secret store.

Không rủi ro nào ở đây cho phép bật code runner hoặc triển khai/thay đổi dữ liệu
production mà không có phê duyệt và môi trường cô lập phù hợp.
