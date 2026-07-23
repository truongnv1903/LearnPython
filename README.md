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

Tạo ba secret/password khác nhau bằng lệnh sau (chạy ba lần và lưu kết quả ở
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
  DEMO_TEACHER_PASSWORD='<MAT_KHAU_GIAO_VIEN>' \
  DEMO_STUDENT_PASSWORD='<MAT_KHAU_HOC_SINH>'
```

Mỗi password seed phải dài ít nhất 12 ký tự và có chữ hoa, chữ thường, số, ký
tự đặc biệt. Kích hoạt lại môi trường để nhận biến mới:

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

Username seed là `teacher01`, `student01` và `student02`; password chính là các
giá trị đã lưu trong Conda, không được hardcode trong source.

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

## Triển khai

Kiến trúc miễn phí được chuẩn bị là Vercel Hobby (frontend), Render Free
(backend) và Neon Free (PostgreSQL). Xem hướng dẫn từng bước tại
[docs/deployment.md](docs/deployment.md), quy trình backup tại
[docs/backup_and_restore.md](docs/backup_and_restore.md) và các giới hạn tại
[docs/free_tier_limitations.md](docs/free_tier_limitations.md).

Không ghi URL public vào tài liệu cho đến khi deployment thật sự thành công.
Không commit secret, password, connection string production hoặc file database.

## Tài liệu

- [Kiến trúc](docs/architecture.md)
- [API](docs/api.md)
- [Bản đồ chương trình](docs/curriculum_map.md)
- [Hướng dẫn học sinh](docs/student_guide.md)
- [Hướng dẫn giáo viên](docs/teacher_guide.md)
