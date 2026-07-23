# Giới hạn dịch vụ miễn phí

Thông tin dưới đây được đối chiếu với tài liệu chính thức ngày **24/07/2026**.
Quota và chính sách có thể thay đổi; phải kiểm tra lại trước khi mở lớp hoặc mỗi
học kỳ. Stack này phù hợp demo/website giáo dục phi thương mại quy mô nhỏ, không
có SLA và không nên mô tả là production-grade.

## Vercel Hobby — frontend

Vercel Hobby vẫn có giá 0 USD nhưng chỉ cho mục đích cá nhân, phi thương mại.
Tại thời điểm kiểm tra:

- 100 GB Fast Data Transfer;
- 6.000 build minutes;
- tối đa 200 project và 100 deploy mỗi ngày;
- không mua thêm usage trên Hobby; project/team có thể bị pause khi vượt quota;
- repository thuộc GitHub Organization không kết nối được trên Hobby; dùng
  repository thuộc tài khoản cá nhân nếu giữ gói này;
- mỗi deployment có subdomain Vercel và TLS do nền tảng quản lý.

Frontend Vite tĩnh của dự án phù hợp về mặt kỹ thuật. Nếu website thu phí, quảng
cáo hoặc được vận hành như dịch vụ thương mại, phải xem lại điều kiện gói.

Nguồn chính thức:

- [Vercel Hobby](https://vercel.com/docs/plans/hobby)
- [Vercel limits](https://vercel.com/docs/limits)
- [Vercel pricing](https://vercel.com/pricing)
- [Vercel domains](https://vercel.com/docs/domains/working-with-domains)

## Render Free Web Service — backend

Render mô tả free instance cho hobby/testing, không dành cho production. Tại
thời điểm kiểm tra:

- 512 MB RAM và 0,1 CPU;
- service ngủ sau 15 phút không có traffic;
- request đánh thức có thể chờ khoảng một phút;
- filesystem là tạm thời và mất dữ liệu khi restart, redeploy hoặc spin-down;
- 750 instance-hours cho mỗi workspace mỗi tháng;
- workspace Hobby mới: tối đa 25 service, 5 GB outbound/tháng, 500 build
  minutes/tháng và 2 custom domain;
- nếu không gắn phương thức thanh toán, vượt bandwidth có thể làm service bị
  spin down đến kỳ tiếp theo;
- service có subdomain Render và TLS.

Không lưu SQLite, file upload hoặc backup trên filesystem Render. Database và
dữ liệu người dùng phải ở Neon. Cold start có thể ảnh hưởng request đầu tiên;
frontend cần thông báo “Máy chủ đang khởi động. Vui lòng chờ trong giây lát và
thử lại”, timeout hợp lý và retry có giới hạn.

Không dùng ping liên tục để né sleep. Một backend instance là phù hợp với quy
trình migration/seed hiện tại; chưa được load test cho nhiều học sinh đồng thời.

Nguồn chính thức:

- [Render free instances](https://render.com/docs/free)
- [Render compute plans](https://render.com/docs/compute-plans)
- [Render workspace plans](https://render.com/docs/new-workspace-plans)
- [Render outbound bandwidth](https://render.com/docs/outbound-bandwidth)
- [Render build pipeline](https://render.com/docs/build-pipeline)
- [Render web services](https://render.com/docs/web-services)

## Neon Free — PostgreSQL

Neon Free vẫn có giá 0 USD, không giới hạn thời gian và không yêu cầu thẻ. Tại
thời điểm kiểm tra:

- tối đa 100 project;
- mỗi project có 100 CU-hour/tháng, 0,5 GB storage và 10 branch;
- compute tối đa 2 CU / 8 GB RAM;
- scale-to-zero sau 5 phút không hoạt động;
- 5 GB public egress/tháng;
- restore/time travel tối đa 6 giờ hoặc 1 GB thay đổi;
- metrics/logs được giữ 1 ngày.

Dùng pooled connection string cho SQLAlchemy runtime để hạn chế số kết nối.
Dùng direct connection cho Alembic, `pg_dump` và `pg_restore`. Cold start của
Neon có thể cộng thêm độ trễ vào cold start Render. Traffic public giữa Render
và Neon cũng góp vào quota outbound/egress tương ứng.

Nguồn chính thức:

- [Neon pricing](https://neon.com/pricing)
- [Neon project limit changelog](https://neon.com/docs/changelog/2025-12-19)

## Rủi ro vận hành chung

- Không có cam kết uptime như gói trả phí.
- Render và Neon đều có cold start; request đầu tiên có thể chậm hoặc timeout.
- CPU Render thấp; chạy code học sinh đồng thời có thể làm nghẽn API.
- Database 0,5 GB không phù hợp lưu log dài hạn, file lớn hoặc nhiều snapshot.
- Quota bandwidth có thể bị tiêu thụ bởi API response, deploy và traffic
  Render–Neon.
- Free tier có thể thay đổi hoặc bị thu hẹp mà không phù hợp lịch học.
- Website chưa phù hợp một khối/lớp lớn khi chưa đo tải thực tế.
- Không có môi trường staging riêng nếu toàn bộ quota được dùng cho production.

Runner Python hiện phù hợp development/lớp học tin cậy. Trước khi mở website
công khai cho code không tin cậy, cần tách runner sang container/worker không
network, filesystem chỉ đọc, user không phải root và giới hạn CPU/RAM ở cấp hệ
điều hành. Blueprint Render vì thế đặt `CODE_RUNNER_ENABLED=false` theo mặc
định; chạy thử sẽ trả HTTP 503 cho đến khi có quyết định vận hành phù hợp.

## Biện pháp giảm tác động

- Thông báo cold start rõ ràng; chỉ retry 1–2 lần với backoff, không polling liên
  tục.
- Giới hạn độ dài source code, input, thời gian chạy và số request chạy code.
- Rate-limit login và endpoint tốn CPU.
- Phân trang danh sách bài nộp; không trả toàn bộ lịch sử trong một response.
- Chỉ chạy một backend instance; migration và seed chạy một lần trong pipeline.
- Không seed ở startup, không chạy scheduler/job nền liên tục.
- Giữ log vừa đủ, che secret và không log toàn bộ bài làm.
- Theo dõi usage trên cả ba dashboard trước và trong giờ học.
- Backup trước migration và thử restore định kỳ.
- Chuẩn bị phương án nâng gói hoặc self-host nếu tải thực tế vượt free tier.

## Checklist trước mỗi buổi học

1. Kiểm tra dashboard không báo vượt quota.
2. Đánh thức backend trước giờ học bằng một health check thủ công hợp lệ, không
   dùng keep-alive liên tục.
3. Xác minh frontend, health, login và mở một bài học.
4. Kiểm tra Neon storage/compute và Render outbound.
5. Có bản backup đã xác minh nếu buổi học dùng dữ liệu thật.
6. Thông báo cho học sinh cách xử lý khi thấy cold-start message.
