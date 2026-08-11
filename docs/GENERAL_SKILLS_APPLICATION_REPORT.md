# Báo cáo áp dụng General Full-stack Skills

Ngày rà soát: 2026-07-29.

## Phạm vi và hiện trạng ban đầu

Dự án là ứng dụng học Python full-stack gồm React 19, TypeScript và Vite ở
frontend; FastAPI, Pydantic, SQLAlchemy và Alembic ở backend; SQLite cho local,
PostgreSQL/Neon cho production. Xác thực dùng JWT HS256 và bcrypt. Ba vai trò
nghiệp vụ là `ADMIN`, `TEACHER`, `STUDENT`.

Worktree sạch trước khi rà soát. Các migration hiện tại là `0001` đến `0003`;
CI chạy migration/seed/test backend trên PostgreSQL 16 và type-check/build
frontend. Production chưa có URL hoặc thông tin truy cập để xác minh trực tiếp.

## Tính hợp lệ của bộ skills

Đã đọc đầy đủ bốn `SKILL.md`, `README.md` và tài liệu dùng chung. Mỗi skill có
front matter gồm `name`, `description`; không có thư mục `scripts/` hay
`assets/` cần phân giải. Tham chiếu
`../shared/references/definition-of-done.md` từ từng skill đều tồn tại và có thể
đọc độc lập. Không cần sửa bộ skills.

## Bản đồ áp dụng

| Skill | Phạm vi trong THCS_PYTHON | Thành phần liên quan | Công việc thực hiện | Tiêu chí hoàn thành |
|---|---|---|---|---|
| `fullstack-product-orchestrator` | Luồng học, chấm bài, quản lý tài khoản | `frontend/src/main.tsx`, API `/api/v1`, models, migrations, CI | Đối chiếu luồng UI → authn → authz → service/query → DB → response; tổng hợp gap và xác minh | Hợp đồng đồng bộ, test quan trọng đạt, giới hạn được ghi nhận |
| `backend-data-service` | API, dữ liệu học tập, migration, vận hành | `backend/app`, `backend/alembic`, `backend/tests` | Rà schema/constraint, validation, scope query, migration và error handling | Migration/test đạt; không lộ trường nhạy cảm; query danh sách có giới hạn |
| `account-access-control` | Login, hồ sơ, RBAC, teacher scope, audit | `auth.py`, `authorization.py`, `account_management.py`, RBAC tests | Đối chiếu ma trận quyền; kiểm tra 401/403, IDOR, mass assignment, token revoke, last-admin invariant | Backend default-deny theo dependency/permission và test positive/negative đạt |
| `frontend-user-interface` | UI theo vai trò, form, API integration, responsive/a11y | `frontend/src/main.tsx`, `style.css`, Vite config | Rà role routing, loading/error, labels/focus, responsive CSS, endpoint theo môi trường | Type-check/build đạt; các giới hạn test trình duyệt được công khai |

## Luồng end-to-end trọng yếu

```text
Người dùng thao tác
  → React kiểm tra form và khóa submit khi đang gửi
  → fetch tới VITE_API_BASE_URL
  → FastAPI xác minh JWT, user active và token_version
  → dependency role/permission + query scope theo teacher/student
  → transaction SQLAlchemy và audit nếu là thao tác tài khoản
  → DTO loại password_hash và dữ liệu nội bộ
  → UI cập nhật state hoặc hiển thị lỗi 401/403/validation/server
```

## Phân tích khoảng cách

| Khu vực | Trạng thái | Bằng chứng / khoảng cách |
|---|---|---|
| Backend authorization | Đã đáp ứng | Permission dependency ở backend; teacher query ràng buộc assignment; student API tách riêng |
| Account lifecycle | Đã đáp ứng | bcrypt, `token_version`, lock/soft-delete, last-admin invariant, audit redaction |
| API/data integrity | Đã đáp ứng | Pydantic strict DTO, constraints/index, pagination, Alembic và migration tests |
| Frontend role-aware UI | Đã đáp ứng | Ba application shell theo role; student profile read-only; admin/teacher feature tách biệt |
| Loading/error/form states | Đáp ứng phần lớn | Có loading, notice, timeout, 401 handling và submit guards; chưa có component test tự động |
| Frontend lint/unit/E2E | Chưa đáp ứng | `package.json` chưa định nghĩa `lint` hoặc `test`; chưa có Playwright/Cypress/Vitest |
| Browser console/a11y/responsive | Bị chặn một phần | CSS có breakpoint/focus/semantic labels; chưa có phiên kiểm thử trình duyệt và viewport tự động trong môi trường rà soát |
| Production verification | Bị chặn | Chưa có URL/deployment credential; không thực hiện deploy hoặc thay đổi dữ liệu production |
| Secret management | Đã đáp ứng trong repository | `.env` bị ignore, example để trống secret, production fail-fast; CI chỉ dùng giá trị test |

## Thay đổi thực hiện

- Không đổi schema, migration, API hay UI vì khảo sát và baseline test không phát
  hiện lỗi chức năng/bảo mật có thể tái hiện. Việc tạo thay đổi giả sẽ tăng rủi ro
  và trái nguyên tắc thay đổi nhỏ có căn cứ.
- Tạo bộ tài liệu bàn giao thống nhất: báo cáo này,
  `AUTHORIZATION_MATRIX.md`, `VERIFICATION_REPORT.md`, `REMAINING_RISKS.md`.
- Giữ nguyên các tài liệu chuyên sâu hiện có; tài liệu mới là bản tổng hợp theo
  Definition of Done, không thay thế đặc tả API hay runbook deployment.

## Quyết định kỹ thuật

- Giữ capability mapping tập trung và dependency backend làm nguồn cưỡng chế.
- Giữ soft delete cho account và `token_version` để thu hồi JWT sau đổi quyền,
  reset password, khóa hoặc xóa.
- Không thêm migration vì không có thay đổi schema.
- Không tự ý thêm test framework frontend/dependency mới trong một đợt audit;
  đây là hạng mục riêng được ưu tiên trong `REMAINING_RISKS.md`.

