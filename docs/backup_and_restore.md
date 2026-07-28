# Sao lưu và khôi phục PostgreSQL

## Phạm vi

Tài liệu này áp dụng cho PostgreSQL production trên Neon. SQLite local không
được xem là database production và không thay thế quy trình backup này.

File backup có thể chứa username, bài làm, điểm và nhận xét. Đây là dữ liệu nhạy
cảm: không commit vào Git, không gửi qua kênh chat công khai và không lưu trên
filesystem tạm của Render.

## Chuẩn bị

- Cài PostgreSQL client (`pg_dump`, `pg_restore`, `psql`) có phiên bản tương
  thích với server Neon.
- Lấy **direct connection string** từ Neon. Không dùng pooled connection cho
  `pg_dump`/`pg_restore`.
- Chọn máy quản trị tin cậy với ổ đĩa được mã hóa và đủ dung lượng.
- Đóng quyền đọc thư mục backup cho người dùng khác trên máy.

Không ghi database URL vào file trong repository. Nạp nó vào biến môi trường
tạm thời theo cơ chế quản lý secret của máy, rồi xóa biến sau khi hoàn tất.

## Tạo backup

Trước tiên chuyển tới một ổ/thư mục mã hóa nằm ngoài repository, sau đó tạo thư
mục backup:

```bash
backup_dir="$PWD/private-backups"
mkdir -p "$backup_dir"
chmod 700 "$backup_dir"
```

Nạp direct connection string vào `DATABASE_URL` mà không hiển thị trên màn
hình, sau đó dump:

```bash
read -rs "DATABASE_URL?Neon direct DATABASE_URL: "
export DATABASE_URL
pg_dump \
  --dbname="$DATABASE_URL" \
  --format=custom \
  --compress=9 \
  --no-owner \
  --no-acl \
  --file="$backup_dir/python_school_$(date -u +%Y%m%dT%H%M%SZ).dump"
unset DATABASE_URL
```

Định dạng custom cho phép `pg_restore` kiểm tra danh mục và chọn đối tượng khi
cần. `--no-owner --no-acl` giúp restore bằng role khác mà không cố khôi phục
owner/quyền của môi trường nguồn.

## Xác minh backup

Không coi file tồn tại là backup hợp lệ. Kiểm tra:

```bash
pg_restore --list private-backups/python_school_TIMESTAMP.dump
sha256sum private-backups/python_school_TIMESTAMP.dump
```

Trên macOS có thể dùng:

```bash
shasum -a 256 private-backups/python_school_TIMESTAMP.dump
```

Ghi checksum, thời điểm UTC, Alembic revision, commit ứng dụng và người thực
hiện vào sổ vận hành riêng. Không đưa database URL vào metadata.

Mức xác minh tốt nhất là restore vào một Neon branch/database tạm:

1. Tạo branch/database trống trong Neon.
2. Restore theo phần tiếp theo.
3. Chạy `alembic current`.
4. Đăng nhập bằng tài khoản kiểm thử và kiểm tra level, lesson, submission,
   điểm/nhận xét.
5. Xóa branch kiểm thử sau khi hết thời hạn giữ và khi đã xác nhận không cần
   điều tra thêm.

## Khôi phục vào database hoặc branch mới

Đây là phương án ưu tiên vì database nguồn vẫn còn nguyên. Nạp direct connection
string của **đích**, kiểm tra tên project/branch hai lần, rồi chạy:

```bash
read -rs "TARGET_DATABASE_URL?Neon target direct DATABASE_URL: "
export TARGET_DATABASE_URL
pg_restore \
  --dbname="$TARGET_DATABASE_URL" \
  --no-owner \
  --no-acl \
  --exit-on-error \
  private-backups/python_school_TIMESTAMP.dump
```

Với database đích trống, không dùng `--clean`. Sau restore:

```bash
cd backend
DATABASE_URL="$TARGET_DATABASE_URL" alembic current
alembic heads
```

Revision current phải trùng head dự kiến. Sau đó kiểm tra tối thiểu, rồi xóa
biến bằng `unset TARGET_DATABASE_URL` khi toàn bộ xác minh hoàn tất:

```sql
SELECT COUNT(*) FROM levels;
SELECT COUNT(*) FROM lessons;
SELECT COUNT(*) FROM users;
SELECT COUNT(*) FROM submissions;
SELECT COUNT(*) FROM alembic_version;
```

Không đưa kết quả chứa dữ liệu cá nhân vào log công khai.

Khi database mới đã được kiểm thử:

1. Đặt website ở chế độ bảo trì hoặc dừng thao tác ghi.
2. Cập nhật `DATABASE_URL` của Render bằng **direct TLS URL** của
   database/branch mới; hostname không được có `-pooler` với quy trình advisory
   lock hiện tại.
3. Redeploy một backend instance.
4. Kiểm tra `/health`, `/health/ready`, login, đọc bài, submission và grade.
5. Giữ database cũ ở chế độ chỉ đọc trong thời gian rollback đã định.

## Khôi phục đè lên database hiện tại

Thao tác này phá hủy dữ liệu phát sinh sau thời điểm backup. Chỉ thực hiện khi
đã được chủ sở hữu phê duyệt và restore sang database mới là không khả thi.

1. Dừng backend hoặc chặn mọi request ghi.
2. Tạo thêm một backup của trạng thái hiện tại.
3. Xác minh checksum của file sẽ restore.
4. Nạp đúng direct URL production.
5. Chạy:

```bash
pg_restore \
  --dbname="$TARGET_DATABASE_URL" \
  --clean \
  --if-exists \
  --no-owner \
  --no-acl \
  --exit-on-error \
  private-backups/python_school_TIMESTAMP.dump
```

6. Xác minh Alembic revision và luồng nghiệp vụ trước khi mở lại website.

Không chạy lệnh trên khi biến đích chưa được kiểm tra. Không restore đồng thời
với migration hoặc seed.

## Backup trước migration

Trước mỗi migration production:

1. Ghi commit và Alembic revision hiện tại.
2. Tạo backup custom format.
3. Xác minh danh mục và checksum.
4. Thử restore trên branch staging nếu migration có thay đổi/xóa dữ liệu.
5. Chỉ sau đó chạy `alembic upgrade head`.
6. Chạy `python -m app.scripts.seed_database` nếu phiên bản nội dung yêu cầu.

Seed là idempotent nhưng không phải công cụ restore dữ liệu người dùng.

## Lịch giữ và bảo vệ dữ liệu

Với lớp học thật, chủ sở hữu cần quyết định lịch theo yêu cầu pháp lý và dung
lượng, ví dụ backup trước mỗi release và backup định kỳ trong thời gian học.
Mỗi backup phải:

- được mã hóa khi lưu và khi truyền;
- có checksum và ngày hết hạn;
- chỉ giáo viên/quản trị viên được phân quyền mới truy cập;
- được xóa an toàn khi hết thời hạn;
- có ít nhất một lần thử restore định kỳ.

Neon point-in-time restore/branching là lớp bảo vệ bổ sung, không thay thế bản
dump độc lập. Free tier có cửa sổ restore giới hạn và chính sách có thể thay
đổi.

## Xử lý sự cố restore

- `server version mismatch`: nâng PostgreSQL client tương thích rồi dump lại.
- Lỗi owner/ACL: chắc chắn dùng `--no-owner --no-acl`.
- Lỗi object đã tồn tại: ưu tiên database trống; chỉ dùng `--clean` sau khi đã
  phê duyệt thao tác phá hủy.
- Alembic revision không khớp: không tự stamp head; xác định backup thuộc commit
  nào và deploy code tương thích trước.
- Thiếu dữ liệu: giữ nguyên cả database nguồn và file dump, thu thập log không
  chứa secret, không chạy seed để che lấp sự cố.
