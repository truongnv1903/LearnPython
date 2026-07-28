# API quản lý tài khoản

Base URL: `/api/v1`.

Mọi endpoint trừ login yêu cầu:

```http
Authorization: Bearer <JWT>
Content-Type: application/json
```

Response account không bao giờ có password hoặc password hash.

## 1. Xác thực

### `POST /auth/login`

Không cần role.

```json
{
  "username": "teacher01",
  "password": "<PASSWORD>"
}
```

Response 200:

```json
{
  "access_token": "<JWT>",
  "token_type": "bearer",
  "user": {
    "id": 2,
    "username": "teacher01",
    "full_name": "Cô Nguyễn Minh Anh",
    "role": "TEACHER",
    "email": null,
    "phone": null,
    "avatar_url": null,
    "must_change_password": false
  }
}
```

Sai thông tin, user khóa/xóa: 401.

### `GET /auth/me`

Role: mọi user active đã đăng nhập. Trả identity cơ bản của current user.

## 2. Hồ sơ

### `GET /profile`

Role: Admin, Teacher, Student.

Student chỉ đọc. Response:

```json
{
  "id": 3,
  "username": "student01",
  "full_name": "Nguyễn Văn An",
  "email": null,
  "phone": null,
  "avatar_url": null,
  "role": "STUDENT",
  "status": "ACTIVE",
  "is_active": true,
  "must_change_password": false,
  "managed_by_teacher_id": 2,
  "managed_by_teacher_name": "Cô Nguyễn Minh Anh",
  "class_name": "Lớp Python THCS",
  "created_at": "2026-07-28T00:00:00Z",
  "updated_at": "2026-07-28T00:00:00Z",
  "deleted_at": null,
  "last_password_changed_at": null
}
```

### `PATCH /profile`

Role: Admin, Teacher. Student nhận 403.

Các field tùy chọn:

```json
{
  "username": "teacher.updated",
  "full_name": "Nguyễn Minh Anh",
  "email": "teacher@example.edu.vn",
  "phone": "0900000000",
  "avatar_url": "https://example.edu.vn/avatar.png"
}
```

Không nhận role, status, class, manager hoặc password. Field ngoài schema: 422.
Body rỗng: 400. Username/email trùng: 409.

### `PATCH /profile/password`

Role: Admin, Teacher. Student nhận 403.

```json
{
  "current_password": "<PASSWORD_HIỆN_TẠI>",
  "new_password": "<PASSWORD_MỚI>",
  "confirm_password": "<PASSWORD_MỚI>"
}
```

Thành công:

```json
{
  "message": "Đổi mật khẩu thành công. Vui lòng đăng nhập lại.",
  "reauthentication_required": true
}
```

Token hiện tại và token cũ bị thu hồi. Current password sai: 400. Password yếu
hoặc confirmation sai: 422.

## 3. API Admin

Mọi endpoint trong mục này chỉ dành cho Admin. Teacher/Student gọi trực tiếp
đều nhận 403, kể cả target là học sinh thuộc giáo viên đó.

### `GET /accounts`

Query:

| Tham số | Ý nghĩa |
| --- | --- |
| `q` | Tìm theo username hoặc full name |
| `role` | `ADMIN`, `TEACHER`, `STUDENT` |
| `class_name` | Lọc tên lớp |
| `status` | `ACTIVE`, `LOCKED`, `DELETED` |
| `managed_by_teacher_id` | Lọc theo giáo viên quản lý |
| `limit` | 1–100, mặc định 25 |
| `offset` | Từ 0, mặc định 0 |

Mặc định không trả soft-deleted user.

```json
{
  "items": [],
  "total": 0,
  "limit": 25,
  "offset": 0
}
```

### `POST /accounts`

```json
{
  "username": "student03",
  "full_name": "Lê Minh",
  "email": "student03@example.edu.vn",
  "phone": "0900000000",
  "avatar_url": "https://example.edu.vn/student03.png",
  "role": "STUDENT",
  "password": "<PASSWORD_MẠNH>",
  "confirm_password": "<PASSWORD_MẠNH>",
  "managed_by_teacher_id": 2,
  "class_name": "Lớp 8A",
  "is_active": true
}
```

`managed_by_teacher_id` và `class_name` chỉ hợp lệ với Student. `class_name`
yêu cầu có giáo viên. Response 201 là account object.

Username/email trùng: 409. Giáo viên quản lý không hợp lệ hoặc DTO sai: 422.

### `GET /accounts/{account_id}`

Trả account object. Không tồn tại: 404.

### `PATCH /accounts/{account_id}`

Các field tùy chọn:

```json
{
  "username": "student03.updated",
  "full_name": "Lê Minh Anh",
  "email": "student03.updated@example.edu.vn",
  "phone": "0911111111",
  "avatar_url": "https://example.edu.vn/student03-new.png",
  "role": "STUDENT",
  "managed_by_teacher_id": 4,
  "class_name": "Lớp 8B"
}
```

Đổi role thu hồi token cũ. Admin không được tự đổi role. Teacher còn học sinh
được gán phải chuyển học sinh trước khi đổi role. Vi phạm invariant: 409.

### `PATCH /accounts/{account_id}/password`

```json
{
  "new_password": "<PASSWORD_MỚI>",
  "confirm_password": "<PASSWORD_MỚI>"
}
```

Thu hồi token cũ của target. Không trả password. Teacher không được dùng
endpoint generic này; Teacher phải dùng endpoint scoped bên dưới.

### `PATCH /accounts/{account_id}/status`

```json
{
  "is_active": false
}
```

Khóa/mở và thu hồi token target. Admin không được tự khóa. Không được khóa
Admin cuối: 409.

### `DELETE /accounts/{account_id}`

Soft delete: đặt `is_active=false`, `deleted_at` và thu hồi token. Submission,
điểm, progress và audit được giữ nguyên.

Admin không được tự xóa; không xóa Admin cuối; Teacher còn học sinh được gán
phải chuyển học sinh trước. Các trường hợp này trả 409.

### `GET /accounts/audit-logs`

Query tùy chọn:

- `action`;
- `target_user_id`;
- `limit` 1–100, mặc định 50;
- `offset` từ 0.

Response:

```json
[
  {
    "id": 15,
    "actor_user_id": 1,
    "target_user_id": 3,
    "action": "PASSWORD_RESET",
    "before": {"id": 3, "token_version": 0},
    "after": {
      "id": 3,
      "token_version": 1,
      "must_change_password": false
    },
    "ip_address": "127.0.0.1",
    "request_id": "request-123",
    "created_at": "2026-07-28T00:00:00Z"
  }
]
```

Password/password hash không được lưu trong `before`/`after`.

## 4. API Teacher scoped

Các endpoint này tự dùng ID của Teacher đang đăng nhập. Student/Admin không
được giả làm Teacher. Học sinh ngoài scope luôn trả 404.

### `GET /teachers/me/students`

Query:

- `q`: username hoặc full name;
- `limit`: 1–100, mặc định 25;
- `offset`: từ 0.

Response có `items`, `total`, `limit`, `offset`.

### `GET /teachers/me/students/{student_id}`

Xem account Student thuộc scope.

### `PATCH /teachers/me/students/{student_id}`

Chỉ nhận:

```json
{
  "username": "student.updated",
  "full_name": "Học sinh Đã Sửa",
  "email": "student.updated@example.edu.vn",
  "phone": "0900000000",
  "avatar_url": "https://example.edu.vn/avatar.png"
}
```

Không nhận role, status, teacher/class ID hoặc password.

### `PATCH /teachers/me/students/{student_id}/password`

```json
{
  "new_password": "<PASSWORD_MỚI>",
  "confirm_password": "<PASSWORD_MỚI>"
}
```

Thu hồi token cũ của Student.

### `PATCH /teachers/me/students/{student_id}/status`

```json
{
  "is_active": false
}
```

Teacher có thể khóa/mở Student thuộc scope, không được xóa Student.

## 5. Scope API học tập của Teacher

Các API cũ sau cũng bị giới hạn bởi `teacher_student_assignments`:

- `GET /teacher/dashboard`;
- `GET /teacher/students`;
- `GET /teacher/submissions`;
- `PATCH /teacher/submissions/{submission_id}/grade`.

Submission ngoài scope trả 404 khi chấm, dù ID hợp lệ.

## 6. Quy tắc lỗi và validation

| HTTP | Trường hợp |
| ---: | --- |
| 400 | Body rỗng, current password sai, trạng thái yêu cầu trùng trạng thái hiện tại |
| 401 | Thiếu/sai/hết hạn/revoked token; user khóa/xóa |
| 403 | Role không có permission |
| 404 | Target không tồn tại hoặc ngoài scope |
| 409 | Trùng identity hoặc vi phạm invariant |
| 422 | Field ngoài DTO, format sai, password yếu |

Username được trim/lowercase và chỉ nhận 3–40 ký tự chữ thường, số, `.`, `_`,
`-`. Email được normalize lowercase. Avatar phải là URL HTTPS. Phone dài 7–30
ký tự và chỉ dùng các ký tự điện thoại thông dụng.
