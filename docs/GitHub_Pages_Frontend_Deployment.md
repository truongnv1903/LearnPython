# Triển khai frontend lên GitHub Pages

Ngày cập nhật: 2026-07-29.

## Trạng thái và giá trị cần thay

**NOT DEPLOYED.** Repository local chưa có remote, vì vậy chưa biết GitHub
owner/repository và chưa có Pages URL thật.

| Trường | Giá trị hiện tại |
| --- | --- |
| Repository | `<github-owner>/<repository-name>` — chưa xác minh |
| Branch deploy | `main` |
| Workflow | `.github/workflows/deploy-frontend-pages.yml` |
| Pages URL | `https://<github-owner>.github.io/<repository-name>/` — dự kiến, chưa xác minh |
| Backend variable | `VITE_API_BASE_URL` |
| Build output | `frontend/dist/` |

Nếu repository có tên chính xác `<github-owner>.github.io`, đây là user site và
URL/base path là `/`. Workflow tự nhận biết hai trường hợp; không hard-code tên
thư mục dự án.

GitHub Free chỉ hỗ trợ Pages từ public repository. Pages của private repository
cần plan hỗ trợ, nhưng site xuất bản vẫn công khai. Không push repository trước
khi đã rà secret và được chủ sở hữu đồng ý công khai source.

## 1. Chuẩn bị backend trước

Pages workflow từ chối build nếu `VITE_API_BASE_URL`:

- rỗng;
- không bắt đầu bằng `https://`;
- chứa `localhost` hoặc `127.0.0.1`.

Deploy/xác minh Render trước để có URL API thật:

```text
https://<render-service-name>.onrender.com/api/v1
```

Không dùng `/health` làm API base và không bỏ `/api/v1`.

Trong Render đặt:

```text
CORS_ORIGINS=https://<github-owner>.github.io
```

Origin không có repository path và không có dấu `/` cuối.

## 2. Push repository

Repository local hiện chưa có remote. Tạo một repository GitHub đúng dự án,
sau đó dùng URL GitHub cung cấp:

```bash
git remote add origin <github-repository-url>
git push -u origin main
```

Trước khi push:

```bash
git status --short
git diff --cached
git grep -n -I -E \
  'postgres(ql)?://[^ ]+:[^ ]+@|JWT_SECRET_KEY=.+|INITIAL_ADMIN_PASSWORD=.+'
```

Không push `.env`, database URL, JWT secret, Admin/demo password, dump database
hoặc dữ liệu học sinh.

## 3. Tạo repository variable

Trên GitHub:

1. Mở repository.
2. Chọn **Settings → Secrets and variables → Actions**.
3. Chọn tab **Variables**.
4. Chọn **New repository variable**.
5. Tạo:

```text
Name: VITE_API_BASE_URL
Value: https://<render-service-name>.onrender.com/api/v1
```

Đây là biến public được nhúng vào bundle, không phải secret. Không tạo
`DATABASE_URL`, `JWT_SECRET_KEY` hoặc password trong frontend variables.

`VITE_APP_BASE_PATH` không cần tạo trên GitHub. Workflow tự tính:

```text
/<repository-name>/    project site
/                      <owner>.github.io user site
```

Khi build local có thể đặt thủ công theo `frontend/.env.example`.

## 4. Bật GitHub Pages

Người có quyền Admin/Maintainer:

1. Mở **Settings → Pages**.
2. Trong **Build and deployment**, chọn **Source: GitHub Actions**.
3. Không chọn “Deploy from a branch”; workflow upload trực tiếp artifact.
4. Mở **Settings → Environments → github-pages** và, nếu phù hợp, chỉ cho
   nhánh `main` deploy.

GitHub sẽ tạo/nhận environment `github-pages` khi workflow chạy.

## 5. Workflow thực tế

Workflow chạy khi:

- push vào `main` có thay đổi dưới `frontend/**`;
- thay đổi chính workflow;
- người vận hành chọn `workflow_dispatch`.

Build job:

1. Checkout bằng `actions/checkout`.
2. Cài Node 22 và cache npm.
3. Kiểm tra API URL production.
4. Tính Pages base path từ `GITHUB_REPOSITORY`.
5. Chạy `npm ci`.
6. Chạy lint/test nếu package khai báo.
7. Chạy `npm run typecheck`.
8. Chạy `npm run build`.
9. Upload `frontend/dist`.

Deploy job dùng environment `github-pages` và trả Pages URL qua deployment
output. Quyền workflow được giới hạn:

```text
contents: read
pages: write
id-token: write
```

Docs-only push không nằm trong path filter. Khi chỉ đổi variable hoặc muốn
redeploy cùng commit, chạy thủ công.

## 6. Chạy và đọc log

Tự động: push thay đổi frontend/workflow vào `main`.

Thủ công:

1. Mở tab **Actions**.
2. Chọn **Deploy frontend to GitHub Pages**.
3. Chọn **Run workflow → main → Run workflow**.
4. Theo dõi cả job `build` và `deploy`.
5. Lấy URL từ environment/deployment output, không tự suy đoán.

Nếu build thất bại, mở step đầu tiên màu đỏ. Không dán log chứa credential vào
issue công khai.

## 7. Base path và asset

`frontend/vite.config.ts` normalize `VITE_APP_BASE_PATH` thành path bắt đầu và
kết thúc bằng `/`. Vite dùng nó cho JS/CSS/assets.

Ví dụ project site:

```text
VITE_APP_BASE_PATH=/THCS_Python/
```

Kiểm tra DevTools → Network:

- asset phải tải từ `/<repository-name>/assets/...`;
- không có request `/assets/...` tại domain root;
- không có `localhost`;
- API dùng HTTPS Render.

### Asset 404

1. Mở log step “GitHub Pages base path”.
2. So sánh repository name, kể cả chữ hoa/thường.
3. Xác nhận artifact chứa `index.html` và `assets/`.
4. Không đặt `VITE_APP_BASE_PATH` thành full URL.
5. Chạy lại workflow sau khi sửa.

Nếu chuyển sang custom domain tại root, workflow hiện vẫn tính project path.
Phải đổi logic base path/biến trước khi bật custom domain và build lại.

## 8. SPA routing

Ứng dụng dùng Hash Router để tương thích trực tiếp với GitHub Pages:

```text
https://<owner>.github.io/<repository>/#/
https://<owner>.github.io/<repository>/#/profile
https://<owner>.github.io/<repository>/#/admin/accounts
https://<owner>.github.io/<repository>/#/admin/audit
https://<owner>.github.io/<repository>/#/teacher/students
https://<owner>.github.io/<repository>/#/privacy
```

Phần sau `#` không được gửi tới server, nên refresh/deep link vẫn tải
`/<repository>/index.html`. Không cần `404.html` redirect.

URL kiểu dưới đây không phải route hợp lệ của deployment này:

```text
https://<owner>.github.io/<repository>/admin/accounts
```

Checklist:

- mở URL gốc;
- đăng nhập ba role;
- copy/paste và refresh URL hash Admin/Teacher/Profile;
- Back/Forward;
- đăng xuất trở về `/<repository>/#/`;
- route guard sau refresh;
- privacy/terms khi chưa đăng nhập.

## 9. Thay backend URL

1. Cập nhật repository variable `VITE_API_BASE_URL`.
2. Chạy workflow thủ công hoặc push thay đổi frontend.
3. Xác nhận log validation/build dùng URL mới nhưng không in secret.
4. Kiểm tra Network.
5. Cập nhật `CORS_ORIGINS` của backend nếu **origin frontend** thay đổi.

Đổi path API nhưng không đổi Pages origin thì không cần đổi CORS.

## 10. Rollback frontend

Phương án phục hồi nhanh:

1. Trong **Actions**, tìm workflow Pages thành công của commit tốt trước đó.
2. Chọn **Re-run all jobs**; rerun dùng source của commit workflow đó.
3. Xác minh deployment output và smoke test.

Phương án giữ lịch sử rõ ràng:

1. `git revert` commit gây lỗi.
2. Push revert lên `main`.
3. Đợi Pages workflow deploy.

Không dùng force-push/reset nhánh production. Nếu frontend cũ cần API/schema cũ,
phải phối hợp rollback backend/database theo `Backend_Deployment.md`.

## 11. Giới hạn và bảo mật

Theo tài liệu GitHub kiểm tra ngày 2026-07-29:

- Pages là static hosting; không chạy FastAPI/database;
- project site mặc định ở `https://<owner>.github.io/<repository>/`;
- published site tối đa 1 GB, source repository được khuyến nghị tối đa 1 GB;
- deployment timeout sau 10 phút;
- soft bandwidth limit 100 GB/tháng;
- Pages không dành cho thương mại/SaaS hoặc giao dịch nhạy cảm như gửi
  password.

Ứng dụng có login. Vì GitHub Pages là yêu cầu bắt buộc, deployment này chỉ nên
được coi là demo giáo dục/nhóm tin cậy với tài khoản demo, chưa dành cho dữ liệu
học sinh thật. Chủ sở hữu phải đánh giá GitHub Terms, quyền riêng tư và phương
án static host khác trước khi dùng thực tế.

Pages không cho cấu hình security headers tùy chỉnh ở tầng static host. Không
thêm script bên thứ ba không tin cậy vì JWT nằm trong `localStorage`.

Nguồn chính thức:

- [What is GitHub Pages?](https://docs.github.com/en/pages/getting-started-with-github-pages/what-is-github-pages)
- [Publishing source](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site)
- [Custom Pages workflows](https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages)
- [GitHub Pages limits](https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits)
