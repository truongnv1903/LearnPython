# Báo cáo xác minh General Full-stack Skills

Ngày chạy: 2026-07-29. Kết quả dưới đây chỉ ghi nhận lệnh thực sự chạy trong
workspace local; không suy diễn thành trạng thái production.

## Kết quả

| Nhóm | Lệnh | Kết quả |
|---|---|---|
| Backend unit/integration/API/RBAC | `cd backend && python -m pytest` | PASS — 28/28 test, 68.11 giây |
| Python syntax/static compilation | `cd backend && python -m compileall -q app tests` | PASS |
| Course content validator | `cd backend && python -m app.scripts.validate_course_content` | PASS — 5 level, 50 lesson, 300 example, 400 exercise, không có lesson/example lỗi |
| Migration round trip (SQLite tạm) | `alembic upgrade head` → `alembic downgrade base` → `alembic upgrade head` | PASS cả ba bước |
| Frontend static type-check | `cd frontend && npm run typecheck` | PASS |
| Frontend production build | `cd frontend && npm run build` | PASS; Vite tạo bundle production |
| Frontend lint | `npm run lint` | Không chạy: chưa có script lint |
| Frontend unit/component test | `npm test` | Không chạy: chưa có script/test framework |
| Browser E2E/console/responsive | Playwright/Cypress/browser session | Không chạy: dự án chưa có harness và không có phiên browser trong đợt audit |
| Production smoke test | URL public | Không chạy: chưa có URL production đã xác minh |

## Phạm vi backend tests hiện có

- Course seed/content count, example execution, unlock progression, practice và
  single-submit homework.
- Login/rate limiting, API role protection, source management và grading.
- Admin CRUD/filter/duplicate checks, last-admin invariant, soft delete, lock,
  password reset và token revocation.
- Teacher self-service và assigned-student scope; IDOR/mass assignment denial.
- Missing, invalid, expired JWT và sensitive-field/audit redaction.
- Migration upgrade/downgrade và production configuration fail-fast.

## Migration và dữ liệu

Migration hiện tại không bị thay đổi trong đợt rà soát. `test_account_migration`
kiểm tra đường upgrade/downgrade trên database riêng; CI cấu hình PostgreSQL 16
để chạy `alembic upgrade head`, seed, pytest và content validator. Không chạy
migration trên production và không thay đổi dữ liệu thật.

## Kết luận local

Toàn bộ bước kiểm tra hiện có của backend và frontend đều đạt. Không có lỗi build,
type-check, test, migration round trip, Python compilation hoặc content validation.
Các hạng mục chưa thể xác minh là frontend lint/unit/component/E2E, browser
console/responsive/a11y và production smoke test; nguyên nhân và mức rủi ro được
ghi trong `REMAINING_RISKS.md`.

Backend test local chạy trên Python 3.13.5, trong khi runtime/CI mục tiêu là
Python 3.12. CI PostgreSQL 16 vẫn là bằng chứng parity bắt buộc trước release.
