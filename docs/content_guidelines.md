# Hướng dẫn biên soạn nội dung khóa học

Tài liệu này là chuẩn bắt buộc khi viết, sửa và duyệt nội dung cho 50 bài học
Python School. Khóa học dùng tiếng Việt, hướng đến học sinh THCS và chỉ sử dụng
cú pháp tương thích Python 3.12 trở lên.

## 1. Nguyên tắc chung

- Mỗi bài chỉ tập trung vào một nhóm kiến thức vừa sức trong 60–95 phút.
- Nội dung phải tự đủ nghĩa; học sinh không cần mở nguồn ngoài mới làm được bài.
- Kiến thức mới phải dựa trên kiến thức đã xuất hiện trong các bài trước theo
  [bản đồ chương trình](curriculum_map.md).
- Giải thích bằng lời của nhóm biên soạn, không sao chép hoặc dịch nguyên văn
  tài liệu nguồn.
- Mỗi khái niệm kỹ thuật phải được đối chiếu với tài liệu Python chính thức và
  ít nhất một nguồn giáo dục phù hợp.
- Ví dụ, bài luyện tập và bài tập về nhà phải là nội dung mới, không tạo biến
  thể máy móc bằng cách chỉ đổi tên hoặc đổi số.
- Không đưa dữ liệu cá nhân thật, nội dung nguy hiểm, quảng cáo hoặc yêu cầu
  học sinh đăng ký tài khoản bên ngoài vào bài học.

## 2. Cấu trúc bắt buộc của một bài

Mỗi bài học phải có đủ mười phần theo thứ tự sau:

1. Thông tin bài học.
2. Mục tiêu.
3. Kiến thức cần biết trước.
4. Lý thuyết.
5. Sáu ví dụ minh họa.
6. Bảy bài luyện tập.
7. Một bài tập về nhà được chấm điểm.
8. Lỗi thường gặp.
9. Tóm tắt.
10. Tối thiểu hai nguồn tham khảo.

### 2.1. Thông tin bài học

Metadata tối thiểu gồm:

- Level và số thứ tự bài trong level.
- Tên và mô tả ngắn.
- Phiên bản mục tiêu: `Python 3.12+`.
- Thời lượng dự kiến cho lý thuyết, ví dụ, luyện tập và bài tập về nhà.
- Độ khó: `CƠ BẢN`, `TRUNG BÌNH` hoặc `THỬ THÁCH`.
- Kiến thức cần biết trước.
- Ngày cập nhật nội dung theo định dạng `YYYY-MM-DD`.
- Trạng thái: `DRAFT`, `REVIEWING`, `APPROVED`, `PUBLISHED` hoặc `ARCHIVED`.
- Người biên soạn và giáo viên duyệt.

Thời lượng tham khảo:

| Hoạt động | Thời lượng |
|---|---:|
| Lý thuyết | 10–15 phút |
| Ví dụ | 15–20 phút |
| Luyện tập | 20–30 phút |
| Bài tập về nhà | 15–30 phút |

### 2.2. Mục tiêu

Mỗi bài có từ 3 đến 5 mục tiêu đo lường được. Bắt đầu bằng hành động mà học
sinh có thể thực hiện sau bài học, chẳng hạn `viết`, `chạy`, `giải thích`,
`phân biệt`, `dự đoán`, `sửa` hoặc `kiểm tra`.

Không dùng mục tiêu mơ hồ như “hiểu Python tốt hơn”. Một mục tiêu đạt yêu cầu
cần nêu rõ kiến thức, hành động và kết quả quan sát được, ví dụ:

> Viết được câu lệnh `if...else` để phân loại một số nguyên là chẵn hoặc lẻ.

### 2.3. Kiến thức cần biết trước

- Liệt kê đúng các bài hoặc kỹ năng đã học mà bài hiện tại sử dụng.
- Không ghi một chủ đề thuộc bài sau làm điều kiện tiên quyết.
- Bài đầu tiên không yêu cầu kinh nghiệm lập trình; chỉ cần thao tác bàn phím
  và đọc hướng dẫn.
- Bài ôn tập chỉ tổng hợp kiến thức trong level hiện tại và các level trước.

## 3. Cách viết lý thuyết

Phần lý thuyết dài khoảng 300–700 từ, chia thành các đoạn ngắn. Mỗi khái niệm
được trình bày theo nhịp:

```text
Khái niệm là gì?
→ Dùng khi nào?
→ Cú pháp
→ Ví dụ ngắn
→ Kết quả
→ Giải thích
→ Lỗi thường gặp
```

Yêu cầu trình bày:

- Mỗi đoạn chỉ giải quyết một ý.
- Mở đầu bằng tình huống gần gũi như điểm số, sách, môn học hoặc trò chơi.
- Giải thích thuật ngữ ngay lần đầu xuất hiện.
- Dùng khối `Em cần nhớ` cho quy tắc cốt lõi.
- Dùng khối `Dễ nhầm` cho lỗi có khả năng xảy ra.
- Có ít nhất một câu hỏi dự đoán hoặc tự kiểm tra.
- Nêu đúng output khi minh họa code.
- Không giới thiệu thư viện, cú pháp rút gọn hoặc thuật ngữ chưa cần thiết.

Ví dụ về cách dùng từ:

| Tránh | Nên dùng |
|---|---|
| “Khởi tạo một thực thể chuỗi” | “Tạo một chuỗi ký tự” |
| “Iterator dịch chuyển” | “Vòng lặp lấy lần lượt từng phần tử” |
| “Cast dữ liệu” | “Chuyển đổi kiểu dữ liệu” |
| “Đoạn này rất dễ” | “Hãy thử từng bước; em có thể xem gợi ý khi cần” |

Không gắn năng lực học tập với giới tính, hoàn cảnh hoặc điểm số. Không dùng
giọng chê trách khi mô tả lỗi; lỗi là dữ liệu để học sinh tìm nguyên nhân.

## 4. Sáu ví dụ bắt buộc

Mỗi bài có đúng sáu loại ví dụ tối thiểu sau; có thể thêm tối đa hai ví dụ khi
thực sự mang lại góc nhìn mới:

| Thứ tự | Loại | Mục đích |
|---:|---|---|
| 1 | `INTRODUCTION` | Minh họa cú pháp cơ bản nhất |
| 2 | `INPUT_OUTPUT` | Cho thấy dữ liệu đầu vào đi qua chương trình và tạo đầu ra |
| 3 | `REAL_LIFE` | Áp dụng vào tình huống gần gũi với học sinh |
| 4 | `REVIEW` | Kết hợp kiến thức hiện tại với một hoặc hai kiến thức đã học |
| 5 | `DEBUGGING` | Phân tích code sai, nguyên nhân và phiên bản đã sửa |
| 6 | `CHALLENGE` | Bài toán nhiều bước nhưng không vượt quá level |

Mỗi ví dụ phải có:

- Tên, mục tiêu và tình huống.
- Code Python hoàn chỉnh.
- Input mẫu nếu chương trình nhận input.
- Output chính xác.
- Giải thích từng bước.
- Danh sách kiến thức sử dụng.
- Một câu hỏi mở rộng.

Không tính một đoạn code là ví dụ hoàn chỉnh nếu thiếu output hoặc giải thích.
Trong ví dụ sửa lỗi, code sai được hiển thị để phân tích nhưng phải kèm phiên
bản đúng đã chạy kiểm tra.

### 4.1. Kiểm tra code ví dụ

Trước khi chuyển bài sang `REVIEWING`:

- Chạy từng chương trình bằng Python thuộc dòng phiên bản mục tiêu.
- Với code nhận input, chạy bằng bộ input mẫu đã khai báo.
- So sánh toàn bộ stdout với output dự kiến, bao gồm xuống dòng.
- Đặt giới hạn thời gian để phát hiện vòng lặp vô hạn.
- Xác nhận chương trình không dùng mạng, không đọc/ghi file và không gọi tiến
  trình ngoài.
- Xác nhận ví dụ không dùng kiến thức xuất hiện sau bài hiện tại.

## 5. Tám bài tập bắt buộc

Mỗi bài có đúng cơ cấu tối thiểu sau:

| Loại | Số lượng | Làm lại | Bắt buộc | Giáo viên chấm |
|---|---:|---|---|---|
| `BASIC` | 3 | Không giới hạn | Có | Không bắt buộc |
| `APPLICATION` | 2 | Không giới hạn | Có | Không bắt buộc |
| `DEBUGGING` | 1 | Không giới hạn | Có | Không bắt buộc |
| `CHALLENGE` | 1 | Không giới hạn | Không | Không bắt buộc |
| `HOMEWORK` | 1 | Chỉ nộp một lần | Có | Có |

### 5.1. Bài cơ bản

- Mỗi bài luyện đúng một kỹ năng và hoàn thành trong 3–7 phút.
- Có yêu cầu ngắn, tiêu chí hoàn thành và gợi ý vừa đủ.
- Ba bài phải khác nhau về thao tác, không chỉ khác dữ liệu.

### 5.2. Bài vận dụng

- Kết hợp ít nhất hai kỹ năng đã học.
- Có bối cảnh gần gũi, input/output mẫu và ràng buộc rõ.
- Chấp nhận nhiều cách giải hợp lệ nếu kết quả và ràng buộc được đáp ứng.

### 5.3. Bài tìm và sửa lỗi

- Cung cấp code có một hoặc một nhóm lỗi cùng nguyên nhân.
- Nêu kết quả mong muốn nhưng không chỉ ngay dòng lỗi.
- Có gợi ý theo tầng và lời giải chỉ hiện sau khi học sinh hoàn thành hoặc giáo
  viên cho phép.
- Chọn lỗi phù hợp bài: cú pháp, tên biến, kiểu dữ liệu, thụt lề, điều kiện,
  phạm vi lặp hoặc logic đơn giản.

### 5.4. Bài thử thách

- Nhiều bước hơn bài vận dụng nhưng chỉ dùng kiến thức đã học.
- Không bắt buộc để mở bài tiếp theo và không làm giảm điểm khi bỏ qua.
- Cho phép thử lại, khuyến khích nhiều cách giải.

### 5.5. Bài tập về nhà

Mỗi bài có đúng một `HOMEWORK` với `retry_policy = SINGLE_SUBMISSION`. Bài phải
có tên, bối cảnh, yêu cầu, mô tả input/output, ràng buộc, hai bộ mẫu,
starter code nếu cần, 1–3 gợi ý, thời gian dự kiến, kiến thức đánh giá và
rubric 10 điểm.

Quy tắc nộp một lần chỉ áp dụng cho bài tập về nhà. Bảy bài luyện tập luôn dùng
`retry_policy = UNLIMITED`.

## 6. Độ khó theo level

| Level | Trọng tâm | Giới hạn kiến thức |
|---:|---|---|
| 1 | Câu lệnh tuần tự, `print()`, biến, kiểu cơ bản, `input()` và chuyển kiểu | Không dùng điều kiện, vòng lặp, danh sách hay hàm tự định nghĩa |
| 2 | Phép toán, so sánh, Boolean và các nhánh `if` | Không dùng vòng lặp để giải bài chính |
| 3 | `for`, `range()`, `while`, biến đếm, `break`, `continue` | Chỉ dùng danh sách trong ví dụ nếu đã được cung cấp sẵn và không yêu cầu thao tác danh sách |
| 4 | Danh sách, duyệt danh sách, hàm dựng sẵn và xử lý chuỗi | Không yêu cầu tự định nghĩa hàm để giải bài chính |
| 5 | Hàm, tham số, `return`, phạm vi biến và bài toán tổng hợp | Chỉ tổng hợp kiến thức đã xuất hiện trong khóa |

Trong cùng một level, tăng dần số bước xử lý, mức tự chủ và yêu cầu giải thích;
không tăng độ khó bằng kiến thức nằm ngoài bản đồ chương trình.

## 7. Quy tắc chống “học trước”

Trước khi duyệt một bài, lập danh sách mọi cú pháp, hàm dựng sẵn, phương thức và
kiểu dữ liệu xuất hiện trong lý thuyết, ví dụ và bài tập. Mỗi mục phải:

1. Là nội dung chính của bài hiện tại; hoặc
2. Đã được giới thiệu trong bài trước; hoặc
3. Được cung cấp như khung code và không phải kỹ năng cần suy luận.

Nếu không thuộc ba trường hợp trên, chuyển nội dung về bài phù hợp hoặc bổ sung
bài giới thiệu trước đó. Không dùng cách “giải thích nhanh” một chủ đề của bài
sau để vượt qua kiểm tra này.

## 8. Quy trình biên soạn và xuất bản

```text
Xác định mục tiêu
→ Kiểm tra kiến thức trước đó
→ Chọn nguồn chính thức và nguồn giáo dục
→ Đối chiếu kiến thức
→ Viết lý thuyết
→ Tạo sáu ví dụ mới
→ Tạo tám bài tập mới
→ Chạy kiểm tra code và output
→ Rà soát độ tuổi, an toàn và trùng lặp
→ Gắn nguồn
→ Giáo viên duyệt
→ Xuất bản
```

Chỉ chuyển sang `PUBLISHED` khi mọi mục bắt buộc trong
[checklist duyệt nội dung](content_review_checklist.md) đã đạt. Mọi thay đổi
kiến thức, code, output, bài tập hoặc nguồn sau khi duyệt đều phải quay lại ít
nhất trạng thái `REVIEWING`.
