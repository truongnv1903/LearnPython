# Python School

Nền tảng học Python bằng tiếng Việt cho học sinh THCS, gồm 5 level và 50 bài
học. Mỗi bài có lý thuyết, 6 ví dụ đã kiểm thử, 7 bài luyện tập, 1 bài tập về
nhà và ít nhất 2 nguồn tham khảo. Toàn khóa hiện có 300 ví dụ, 350 bài luyện
tập, 50 bài tập về nhà và 100 nguồn.

Ứng dụng gồm:

- Frontend React + TypeScript + Vite trong `frontend/`.
- Backend FastAPI + SQLAlchemy + Alembic trong `backend/`.
- SQLite khi phát triển local; PostgreSQL/Neon khi triển khai.

## Chạy local bằng Conda

Yêu cầu: Conda, Python 3.12, Node.js 22 và npm. Dự án dùng môi trường Conda
`base`; backend không đọc file `.env`.

Khởi tạo Conda cho Zsh một lần, sau đó mở terminal mới:

```bash
conda init zsh
```

Cài dependencies:

```bash
conda activate base
python -m pip install -r backend/requirements.txt
cd frontend
npm ci
cd ..
```

Tạo bốn secret/password khác nhau bằng lệnh sau (chạy bốn lần và lưu kết quả ở
nơi an toàn):

```bash
python -c 'import secrets; print(secrets.token_urlsafe(32))'
```

Thay các giá trị trong dấu `<...>` rồi lưu cấu hình backend vào Conda `base`:

```bash
conda env config vars set -n base \
  DATABASE_URL=sqlite:///./python_school.db \
  JWT_SECRET_KEY='<JWT_SECRET_NGAU_NHIEN>' \
  ACCESS_TOKEN_EXPIRE_MINUTES=60 \
  CORS_ORIGINS=http://localhost:5173 \
  ALLOWED_HOSTS=localhost,127.0.0.1 \
  ENVIRONMENT=development \
  INITIAL_ADMIN_USERNAME=admin \
  INITIAL_ADMIN_FULL_NAME='Quản trị viên hệ thống' \
  INITIAL_ADMIN_PASSWORD='<MAT_KHAU_ADMIN>' \
  DEMO_TEACHER_PASSWORD='<MAT_KHAU_GIAO_VIEN>' \
  DEMO_STUDENT_PASSWORD='<MAT_KHAU_HOC_SINH>' \
  DEMO_CLASS_NAME='Lớp Python THCS'
```

Mỗi password seed phải dài 12–72 byte và có chữ hoa, chữ thường, số, ký tự đặc
biệt. `INITIAL_ADMIN_EMAIL` là tùy chọn và có thể thêm bằng một lệnh
`conda env config vars set` riêng. Kích hoạt lại môi trường để nhận biến mới:

```bash
conda deactivate
conda activate base
```

Khởi tạo schema và nội dung. Hai lệnh này tách biệt khỏi quá trình khởi động
web server:

```bash
cd backend
alembic upgrade head
python -m app.scripts.seed_database
```

Migration không tự nâng quyền bất kỳ tài khoản cũ nào. Nếu muốn tạo Admin đầu
tiên tách khỏi bước seed, chạy `python -m app.scripts.create_initial_admin`
sau migration; lệnh sẽ lấy thông tin từ các biến `INITIAL_ADMIN_*` hoặc hỏi
trực tiếp trong terminal và không hiển thị mật khẩu. Sau khi Admin đầu tiên đã
được tạo thành công, có thể xóa password bootstrap khỏi Conda rồi kích hoạt lại
môi trường:

```bash
conda env config vars unset -n base INITIAL_ADMIN_PASSWORD
conda deactivate
conda activate base
```

Chạy backend:

```bash
python -m uvicorn app.main:app --reload
```

Ở terminal khác, chạy frontend:

```bash
cd frontend
npm run dev
```

- Website: `http://localhost:5173`
- API: `http://localhost:8000`
- Swagger: `http://localhost:8000/docs`
- Readiness: `http://localhost:8000/health/ready`

Username seed là `admin`, `teacher01`, `student01` và `student02`; password
chính là các giá trị đã lưu trong Conda, không được hardcode trong source.

## Kiểm tra

```bash
conda activate base
cd backend
python -m pytest
python -m app.scripts.validate_course_content
```

Kiểm tra URL nguồn và cập nhật trạng thái trong database:

```bash
cd backend
python -m app.scripts.check_lesson_sources
```

Kiểm tra frontend:

```bash
cd frontend
npm run typecheck
npm run build
```

GitHub Actions cũng chạy migration và seed thử trên PostgreSQL 16, backend
tests, kiểm tra nội dung, typecheck và frontend build.

## Production Deployment

### Frontend

- Platform: GitHub Pages.
- URL: **Chưa triển khai hoặc chưa xác minh.**
- CI/CD: `.github/workflows/deploy-frontend-pages.yml` build và deploy khi
  frontend/workflow được push lên `main`, hoặc khi chạy thủ công.

### Backend

- Platform: Render Web Service.
- URL: **Chưa triển khai hoặc chưa xác minh.**
- Health check: **Chưa có URL production để xác minh** (`/health/ready`).

### Database

- Platform: Neon PostgreSQL.
- Kết nối: direct TLS URL trong Render secret store; không dùng SQLite hoặc
  Neon `-pooler` cho quy trình advisory-lock/migration hiện tại.
- Trạng thái: **Chưa tạo hoặc chưa xác minh production database.**

### Deployment

Frontend sẽ tự động deploy bằng GitHub Actions sau khi repository có remote,
Pages source được chọn là **GitHub Actions** và repository variable
`VITE_API_BASE_URL` chứa URL Render HTTPS kèm `/api/v1`. Backend deploy bằng
Render Blueprint trong `render.yaml`; migration và seed chạy trước khi service
khởi động.

Môi trường hiện tại không có Git remote hoặc phiên đăng nhập GitHub/Render/Neon,
vì vậy chưa có URL thật và không tuyên bố deployment đã thành công. Không commit
secret, password, connection string production, database hoặc backup.

Xem:

- [Phân tích kiến trúc triển khai](docs/Deployment_Architecture_Analysis.md)
- [Triển khai frontend GitHub Pages](docs/GitHub_Pages_Frontend_Deployment.md)
- [Triển khai backend](docs/Backend_Deployment.md)
- [Biến môi trường production](docs/Production_Environment_Variables.md)
- [Xác minh production](docs/Production_Verification.md)
- [Xử lý sự cố deployment](docs/Deployment_Troubleshooting.md)
- [Trạng thái tiếp tục triển khai](docs/Deployment_Continuation_Status.md)
- [Backup và restore](docs/backup_and_restore.md)
- [Giới hạn free tier](docs/free_tier_limitations.md)

## Tài liệu

- [Kiến trúc](docs/architecture.md)
- [API](docs/api.md)
- [Bản đồ chương trình](docs/curriculum_map.md)
- [Hướng dẫn học sinh](docs/student_guide.md)
- [Hướng dẫn giáo viên](docs/teacher_guide.md)
- [Phân tích phân quyền tài khoản](docs/Account_Permission_Analysis.md)
- [Ma trận quyền tài khoản](docs/Account_Permission_Matrix.md)
- [Triển khai quản lý tài khoản](docs/Account_Management_Implementation.md)
- [API quản lý tài khoản](docs/Account_Management_API.md)
- [Báo cáo kiểm thử tài khoản](docs/Account_Management_Test_Report.md)
