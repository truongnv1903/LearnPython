# Chính sách nguồn tham khảo

Chính sách này áp dụng cho toàn bộ lý thuyết, ví dụ và bài tập của Python
School. Mục tiêu là bảo đảm kiến thức đúng với Python 3.12+, phù hợp học sinh
THCS, có thể truy vết và tôn trọng bản quyền.

## 1. Yêu cầu tối thiểu cho từng bài

- Có từ 2 đến 4 nguồn đang hoạt động.
- Ít nhất 1 nguồn là tài liệu chính thức của Python.
- Có ít nhất 1 nguồn thứ hai để đối chiếu, ưu tiên nguồn giáo dục dành cho
  người mới học.
- Nguồn phải liên quan trực tiếp đến kiến thức của bài.
- Cú pháp, hàm dựng sẵn và hành vi của Python phải được xác nhận bằng tài liệu
  chính thức.
- Mọi nguồn có URL HTTPS và ngày truy cập.
- Không dùng blog cá nhân làm nguồn duy nhất; không dùng diễn đàn, nội dung do
  AI tạo hoặc trang tổng hợp tự động làm căn cứ khẳng định kỹ thuật.

Nguồn là căn cứ biên soạn, không thay thế nội dung bài học. Học sinh không bắt
buộc phải mở liên kết ngoài để hoàn thành bài.

## 2. Phiên bản mục tiêu

Khóa học dùng:

```yaml
language: vi
python_version: "3.12+"
target_students: "Học sinh THCS"
```

Các ví dụ chỉ dùng tính năng có trong Python 3.12 và còn hợp lệ ở các bản Python
3 mới hơn được hỗ trợ. Khi tài liệu tại URL ổn định `/3/` hiển thị bản mới hơn,
người duyệt phải kiểm tra rằng cú pháp được chọn vẫn tương thích với Python
3.12. Không trộn cú pháp Python 2 vào nội dung.

## 3. Danh sách nguồn ưu tiên

### 3.1. Tài liệu chính thức của Python

| Tài liệu | URL | Dùng cho |
|---|---|---|
| The Python Tutorial | https://docs.python.org/3/tutorial/ | Khái niệm và cú pháp nền tảng |
| An Informal Introduction to Python | https://docs.python.org/3/tutorial/introduction.html | Số, chuỗi, danh sách và chương trình đầu tiên |
| More Control Flow Tools | https://docs.python.org/3/tutorial/controlflow.html | `if`, `for`, `range()`, `break`, `continue`, hàm |
| Data Structures | https://docs.python.org/3/tutorial/datastructures.html | Danh sách và kỹ thuật duyệt |
| Built-in Functions | https://docs.python.org/3/library/functions.html | `print()`, `input()`, `int()`, `float()`, `str()`, `range()`, `sum()`, `min()`, `max()` |
| Built-in Types | https://docs.python.org/3/library/stdtypes.html | Số, Boolean, chuỗi và danh sách |
| Language Reference | https://docs.python.org/3/reference/ | Đối chiếu hành vi ngôn ngữ khi cần độ chính xác cao |
| Python for Beginners | https://www.python.org/about/gettingstarted/ | Bối cảnh nhập môn |
| PEP 8 | https://peps.python.org/pep-0008/ | Quy ước trình bày code |

### 3.2. Nguồn giáo dục ưu tiên

| Tổ chức | Tài liệu | URL |
|---|---|---|
| Raspberry Pi Foundation | Introduction to Python | https://projects.raspberrypi.org/en/pathways/python-intro |
| Raspberry Pi Foundation | Python projects | https://projects.raspberrypi.org/en/collections/python |
| Raspberry Pi Foundation | Python technology projects | https://projects.raspberrypi.org/en/technology/python |
| Code Club | Learn to code | https://codeclub.org/en/learn-to-code |

Danh sách domain được duyệt sẵn:

```yaml
allowed_domains:
  - docs.python.org
  - python.org
  - www.python.org
  - peps.python.org
  - projects.raspberrypi.org
  - codeclub.org
```

Nguồn ngoài danh sách phải được giáo viên hoặc người phụ trách nội dung duyệt
trước khi sử dụng.

## 4. Tiêu chí chọn nguồn mới

Một nguồn mới chỉ được chấp nhận khi trả lời “có” cho tất cả tiêu chí:

- Tác giả hoặc tổ chức phát hành xác định được.
- Nội dung kỹ thuật phù hợp Python 3 và phiên bản mục tiêu.
- Mục đích giáo dục rõ ràng, không ngụy trang quảng cáo.
- Ngôn ngữ và tình huống phù hợp trẻ vị thành niên.
- Không yêu cầu học sinh cung cấp dữ liệu cá nhân.
- Có URL ổn định, dùng HTTPS và không chuyển hướng bất thường.
- Điều khoản sử dụng hoặc giấy phép có thể xác định; nếu trang không công bố,
  metadata ghi `UNKNOWN`, không tự suy đoán.
- Nội dung có thể kiểm tra chéo bằng tài liệu Python chính thức.

## 5. Metadata bắt buộc

Mỗi bản ghi nguồn phải lưu:

| Trường | Quy tắc |
|---|---|
| `title` | Tên tài liệu hoặc trang |
| `publisher` | Tổ chức phát hành |
| `author` | Tác giả nếu xác định được; nếu không, để trống |
| `url` | URL HTTPS gốc, bỏ tham số theo dõi không cần thiết |
| `source_type` | `OFFICIAL_DOCUMENTATION`, `EDUCATIONAL_PROJECT`, `STYLE_GUIDE`, `REFERENCE` hoặc `OTHER` |
| `python_version` | Phiên bản tài liệu được đối chiếu |
| `license` | Tên giấy phép như nguồn công bố hoặc `UNKNOWN` |
| `accessed_at` | Ngày truy cập `YYYY-MM-DD` |
| `last_checked_at` | Thời điểm kiểm tra liên kết gần nhất |
| `is_primary_source` | `true` cho nguồn chính thức làm căn cứ chính |
| `is_active` | `false` nếu nguồn không còn phù hợp hoặc không truy cập được |

Không lưu URL có `utm_source`, mã phiên hoặc thông tin nhận dạng người dùng.
URL không được trùng trong cùng một bài.

## 6. Cách ghi nguồn trong bài học

Nguồn đặt ở cuối bài, theo mẫu:

```markdown
## Nguồn tham khảo

1. Python Software Foundation, “Built-in Functions”.
   https://docs.python.org/3/library/functions.html
   Phiên bản đối chiếu: Python 3.12+.
   Truy cập ngày: 2026-07-24.
   Giấy phép: Python Software Foundation License Version 2;
   ví dụ code trong tài liệu còn áp dụng Zero Clause BSD License.

2. Raspberry Pi Foundation, “Introduction to Python”.
   https://projects.raspberrypi.org/en/pathways/python-intro
   Truy cập ngày: 2026-07-24.
   Giấy phép: ghi theo thông tin công bố tại nguồn.
```

Ngày trong ví dụ chỉ minh họa định dạng; người biên soạn phải ghi ngày truy cập
thực tế. Trên giao diện, hiển thị tiêu đề thay vì URL dài và mở liên kết bằng:

```html
target="_blank" rel="noopener noreferrer"
```

Đồng thời hiển thị lưu ý rằng nội dung bên ngoài có thể thay đổi.

## 7. Bản quyền và cách viết lại

Quy trình sử dụng nguồn:

1. Đọc nguồn chính thức.
2. Đọc ít nhất một nguồn đối chiếu.
3. Ghi lại ý chính bằng ghi chú riêng.
4. Viết lại bằng tiếng Việt đơn giản, tổ chức theo mục tiêu của khóa học.
5. Tạo ví dụ và bài tập mới.
6. So sánh bản thảo với nguồn để phát hiện sao chép gần nguyên văn.
7. Gắn metadata và nguồn ở cuối bài.

Không được:

- Sao chép hoặc dịch nguyên văn một đoạn dài.
- Sao chép toàn bộ ví dụ, bộ bài tập, hình ảnh hay sơ đồ.
- Ghép các câu lấy từ nhiều nguồn để tạo cảm giác là nội dung mới.
- Xóa thông báo bản quyền hoặc tuyên bố quyền tác giả.
- Suy diễn rằng nội dung “miễn phí” đồng nghĩa với được phép sao chép.

Chỉ trích dẫn ngắn khi cần phân tích chính xác và phải ghi nguồn ngay cạnh phần
trích dẫn. Phần lớn bài học phải do nhóm biên soạn diễn giải và tổ chức lại.
Giấy phép của từng nguồn được ghi đúng như nguồn công bố; khi không rõ, không
tái sử dụng nguyên văn hoặc tài sản của nguồn.

## 8. Kiểm tra liên kết

Liên kết được kiểm tra:

- Khi thêm hoặc sửa nguồn.
- Trước khi phát hành nội dung.
- Khi giáo viên yêu cầu.
- Theo lịch quản trị định kỳ.

Mỗi lần kiểm tra phải:

1. Xác nhận URL đúng định dạng và dùng HTTPS.
2. Xác nhận domain đã được duyệt.
3. Gửi yêu cầu giới hạn kích thước và thời gian chờ.
4. Ghi nhận mã HTTP và chuỗi chuyển hướng.
5. Từ chối chuyển hướng sang domain chưa duyệt.
6. Cập nhật `last_checked_at`.
7. Đánh dấu kết quả, nhưng không tự xóa nguồn hoặc tự sửa nội dung bài.

Không kiểm tra URL trong request của học sinh và không tải toàn bộ website
nguồn vào hệ thống.

## 9. Xử lý liên kết hỏng hoặc nguồn thay đổi

Khi một nguồn không truy cập được:

1. Giữ bản ghi và ghi kết quả kiểm tra; không xóa tự động.
2. Thử lại theo lịch để loại trừ lỗi tạm thời.
3. Nếu tiếp tục lỗi, đặt `is_active = false` và đưa bài về `REVIEWING`.
4. Tìm nguồn thay thế có cùng thẩm quyền; ưu tiên tài liệu chính thức.
5. Đối chiếu lại kiến thức, cập nhật metadata và chạy lại kiểm tra nội dung.
6. Giáo viên duyệt trước khi xuất bản lại.

Nếu nguồn thay đổi nội dung nhưng URL vẫn hoạt động, hệ thống không tự động sửa
bài. Người phụ trách phải so sánh thay đổi, đánh giá ảnh hưởng tới Python 3.12+
và thực hiện lại quy trình duyệt.

Một bài không được `PUBLISHED` khi còn dưới hai nguồn hoạt động hoặc không còn
nguồn Python chính thức.

## 10. Phân công trách nhiệm

- Người biên soạn chọn nguồn, ghi metadata, viết lại và chạy kiểm tra ban đầu.
- Người duyệt kỹ thuật xác nhận cú pháp, phiên bản và tính liên quan của nguồn.
- Giáo viên xác nhận độ tuổi, mục tiêu học tập và quyết định xuất bản.
- Quản trị viên vận hành công cụ kiểm tra liên kết, nhưng không tự thay đổi nội
  dung chuyên môn.
