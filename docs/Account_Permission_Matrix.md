# Ma trận phân quyền quản lý tài khoản

Đây là ma trận quyền chính thức. Mọi ô “Không” phải được backend từ chối, không
chỉ ẩn trên giao diện.

## 1. Ma trận chức năng

| Chức năng | Admin | Giáo viên | Học sinh |
| --- | --- | --- | --- |
| Xem danh sách toàn bộ tài khoản | Có | Không | Không |
| Tìm kiếm/lọc/phân trang tài khoản | Có | Chỉ học sinh được quản lý | Không |
| Xem chi tiết Admin | Có | Không | Không |
| Xem chi tiết giáo viên | Có | Chỉ bản thân | Không |
| Xem chi tiết học sinh | Có | Chỉ học sinh được quản lý | Chỉ bản thân |
| Tạo tài khoản | Có | Không | Không |
| Sửa hồ sơ Admin | Có | Không | Không |
| Sửa hồ sơ giáo viên | Có | Chỉ bản thân | Không |
| Sửa hồ sơ học sinh | Có | Chỉ học sinh được quản lý | Không |
| Đổi password bản thân | Có | Có | Không |
| Reset password tài khoản | Có | Chỉ học sinh được quản lý | Không |
| Thay đổi role | Có | Không | Không |
| Gán giáo viên/lớp cho học sinh | Có | Không | Không |
| Khóa/mở tài khoản | Có | Chỉ học sinh được quản lý | Không |
| Xóa tài khoản | Có, soft delete | Không | Không |
| Xem audit log | Có | Không | Không |
| Quản lý nội dung khóa học | Không | Có | Theo luồng học hiện tại |
| Xem/chấm bài nộp | Không | Chỉ học sinh được quản lý | Chỉ xem bài của bản thân |

## 2. Permission backend

| Permission | Admin | Giáo viên | Học sinh |
| --- | :---: | :---: | :---: |
| `account:list` | Có | Không | Không |
| `account:view` | Có | Không | Không |
| `account:create` | Có | Không | Không |
| `account:update:any` | Có | Không | Không |
| `account:update:self` | Có | Có | Không |
| `account:update:managed-student` | Có | Có | Không |
| `account:delete` | Có | Không | Không |
| `account:change-role` | Có | Không | Không |
| `account:reset-password` | Có | Không | Không |
| `account:reset-managed-student-password` | Có | Có, kèm scope | Không |
| `account:lock` | Có | Không | Không |
| `account:unlock` | Có | Không | Không |
| `account:lock-managed-student` | Có | Có, kèm scope | Không |
| `account:unlock-managed-student` | Có | Có, kèm scope | Không |
| `audit-log:view` | Có | Không | Không |

Permission chỉ là lớp coarse-grained. Giáo viên vẫn phải qua
`teacher_student_assignments.teacher_id == current_user.id`.

## 3. Quyền theo trường

### Admin tạo/sửa tài khoản

Admin có thể đặt:

- username, full name, email, phone, avatar URL;
- role;
- giáo viên quản lý và lớp đối với Student;
- trạng thái khi tạo.

Password chỉ được nhận ở create/reset-password DTO. API PATCH thông tin không
nhận `password` hoặc `password_hash`.

### Giáo viên sửa bản thân

Giáo viên chỉ sửa:

- username;
- full name;
- email;
- phone;
- avatar URL.

Giáo viên không thể gửi role, status, teacher ID, class ID hoặc
`must_change_password`.

### Giáo viên sửa học sinh

Giáo viên chỉ sửa các trường hồ sơ:

- username;
- full name;
- email;
- phone;
- avatar URL.

Reset password và lock/unlock dùng endpoint/DTO riêng. Giáo viên không thể đổi
role, lớp hoặc giáo viên quản lý.

### Học sinh

Học sinh chỉ có quyền đọc `/profile`. Mọi trường hồ sơ ở chế độ read-only và
không có quyền đổi password.

## 4. Invariant bắt buộc

- Admin không được tự xóa, tự khóa hoặc tự đổi role.
- Không được xóa, khóa hoặc đổi role làm hệ thống hết Admin active,
  non-deleted.
- Teacher còn học sinh được gán phải chuyển học sinh trước khi đổi role/xóa.
- Chỉ Student mới có assignment giáo viên/lớp.
- Mỗi Student có tối đa một giáo viên quản lý.
- Soft-deleted user không đăng nhập và không xuất hiện trong danh sách mặc
  định.
- Đổi role/password/status hoặc soft delete tăng `token_version`.
- Password/hash/token không xuất hiện trong account response hoặc audit log.

## 5. Mã lỗi thống nhất

| Tình huống | HTTP |
| --- | ---: |
| Thiếu, sai hoặc hết hạn token | 401 |
| Đã đăng nhập nhưng role không có quyền | 403 |
| Tài khoản không tồn tại | 404 |
| Học sinh/submission ngoài scope giáo viên | 404 |
| Request rỗng hoặc current password sai | 400 |
| Username/email trùng | 409 |
| Vi phạm invariant Admin hoặc quan hệ | 409 |
| DTO sai, field ngoài allowlist, password yếu | 422 |
