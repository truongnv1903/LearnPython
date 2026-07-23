# Checklist duyệt nội dung bài học

Sao chép checklist này cho từng bài. Người biên soạn hoàn tất vòng đầu; người
duyệt kỹ thuật kiểm tra code và nguồn; giáo viên quyết định xuất bản. Không
đánh dấu đạt nếu chưa kiểm tra bằng nội dung và kết quả chạy thực tế.

## 1. Phiếu kiểm soát

| Trường | Giá trị |
|---|---|
| Level / bài | |
| Tên bài | |
| Phiên bản Python đã kiểm tra | |
| Người biên soạn | |
| Người duyệt kỹ thuật | |
| Giáo viên duyệt | |
| Ngày cập nhật | |
| Ngày duyệt | |
| Trạng thái trước duyệt | |
| Trạng thái sau duyệt | |

## 2. Phạm vi và metadata

- [ ] Tên và số thứ tự khớp [bản đồ chương trình](curriculum_map.md).
- [ ] Có mô tả ngắn, rõ trọng tâm.
- [ ] Phiên bản mục tiêu ghi `Python 3.12+`.
- [ ] Có thời lượng dự kiến cho lý thuyết, ví dụ, luyện tập và bài tập về nhà.
- [ ] Độ khó phù hợp với level.
- [ ] Kiến thức cần biết trước được liệt kê chính xác.
- [ ] Ngày cập nhật dùng định dạng `YYYY-MM-DD`.
- [ ] Người biên soạn và người duyệt được ghi nhận.

## 3. Mục tiêu

- [ ] Có từ 3 đến 5 mục tiêu.
- [ ] Mỗi mục tiêu bắt đầu bằng hành động quan sát hoặc đo lường được.
- [ ] Mục tiêu bao phủ kiến thức, thực hành và nhận biết/sửa lỗi.
- [ ] Mục tiêu có thể kiểm tra bằng ví dụ hoặc bài tập trong bài.
- [ ] Không có mục tiêu mơ hồ hoặc vượt quá phạm vi bài.

## 4. Lý thuyết

- [ ] Dài khoảng 300–700 từ.
- [ ] Mỗi đoạn tập trung vào một ý.
- [ ] Thuật ngữ được giải thích ở lần xuất hiện đầu tiên.
- [ ] Mỗi khái niệm nêu: định nghĩa, thời điểm dùng, cú pháp, ví dụ, kết quả,
  giải thích và lỗi thường gặp.
- [ ] Có tình huống gần gũi với học sinh THCS.
- [ ] Có khối `Em cần nhớ`.
- [ ] Có khối `Dễ nhầm`.
- [ ] Có ít nhất một câu hỏi dự đoán hoặc tự kiểm tra.
- [ ] Code minh họa và output khớp nhau.
- [ ] Không chứa cú pháp Python 2 hoặc tính năng không tương thích Python 3.12.
- [ ] Không phụ thuộc nguồn ngoài để truyền đạt kiến thức cốt lõi.

## 5. Kiểm soát kiến thức trước đó

- [ ] Đã lập danh sách mọi cú pháp, hàm, kiểu và phương thức xuất hiện trong bài.
- [ ] Mọi mục trong danh sách thuộc bài hiện tại hoặc đã được học trước.
- [ ] Ví dụ không sử dụng kiến thức của bài sau.
- [ ] Bài tập không buộc học sinh tự tìm hiểu thư viện/chủ đề ngoài chương trình.
- [ ] Bài ôn tập chỉ tổng hợp bài trong level hiện tại và level trước.
- [ ] Starter code có kiến thức chưa học, nếu có, được cung cấp trọn vẹn và
  không phải phần cần suy luận.

## 6. Sáu ví dụ

### 6.1. Đủ loại và không trùng lặp

- [ ] Có ít nhất 6 ví dụ đang hoạt động.
- [ ] Có ít nhất một ví dụ nền tảng loại `INTRODUCTION`.
- [ ] Có ít nhất một ví dụ luồng dữ liệu loại `INPUT_OUTPUT`.
- [ ] Có ít nhất một ví dụ gần gũi loại `REAL_LIFE`.
- [ ] Có ít nhất một ví dụ kết hợp kiến thức cũ loại `REVIEW`.
- [ ] Có ít nhất một ví dụ tìm/sửa lỗi loại `DEBUGGING`.
- [ ] Có ít nhất một ví dụ nâng cao vừa sức loại `CHALLENGE`.
- [ ] Các ví dụ khác nhau về mục tiêu hoặc cách suy luận, không chỉ đổi dữ liệu.
- [ ] `order_index` không trùng và thứ tự tăng dần hợp lý.

### 6.2. Cấu trúc từng ví dụ

- [ ] Mỗi ví dụ có tên, mục tiêu và tình huống.
- [ ] Có source code đầy đủ.
- [ ] Có input mẫu nếu chương trình gọi `input()`.
- [ ] Có expected output chính xác.
- [ ] Có giải thích từng bước.
- [ ] Có danh sách kiến thức sử dụng.
- [ ] Có câu hỏi mở rộng.
- [ ] Ví dụ sửa lỗi có code sai, nguyên nhân và phiên bản đã sửa.

### 6.3. Kết quả kiểm thử

- [ ] Tất cả code đúng đã chạy bằng phiên bản Python mục tiêu.
- [ ] Tất cả chương trình kết thúc trong giới hạn thời gian.
- [ ] Output thực tế khớp expected output, kể cả xuống dòng.
- [ ] Không có truy cập mạng, file system hoặc tiến trình ngoài.
- [ ] Không có vòng lặp vô hạn hoặc thao tác tốn tài nguyên quá mức.
- [ ] Không dùng dữ liệu cá nhân thật.

Ghi kết quả:

| Chỉ số | Kết quả |
|---|---|
| Ví dụ đã kiểm tra | /6 |
| Code chạy thành công | /6 |
| Output khớp | /6 |
| Lỗi cần xử lý | |

## 7. Tám bài tập

### 7.1. Cơ cấu

- [ ] Có đúng 3 bài `BASIC`.
- [ ] Có đúng 2 bài `APPLICATION`.
- [ ] Có ít nhất 1 bài `DEBUGGING`.
- [ ] Có ít nhất 1 bài `CHALLENGE`.
- [ ] Có đúng 1 bài `HOMEWORK`.
- [ ] Tổng số bài tập ít nhất là 8.
- [ ] `order_index` không trùng.

### 7.2. Chất lượng bài luyện tập

- [ ] Ba bài cơ bản luyện ba thao tác có ý nghĩa khác nhau.
- [ ] Bài cơ bản có thể hoàn thành trong 3–7 phút.
- [ ] Hai bài vận dụng kết hợp ít nhất hai kỹ năng đã học.
- [ ] Bài vận dụng có bối cảnh, input/output mẫu và ràng buộc.
- [ ] Bài sửa lỗi không tiết lộ ngay vị trí lỗi.
- [ ] Bài sửa lỗi có gợi ý theo tầng và lời giải được kiểm tra.
- [ ] Bài thử thách khó hơn nhưng không dùng kiến thức ngoài phạm vi.
- [ ] Bài thử thách không bắt buộc để mở bài tiếp theo.
- [ ] Bảy bài luyện tập dùng `retry_policy = UNLIMITED`.
- [ ] Chạy bài luyện tập không tạo submission chính thức.

### 7.3. Bài tập về nhà

- [ ] Có tên và bối cảnh.
- [ ] Yêu cầu, input, output và ràng buộc rõ ràng.
- [ ] Có đúng hai bộ input/output minh họa.
- [ ] Có starter code nếu cần.
- [ ] Có từ 1 đến 3 gợi ý.
- [ ] Có thời gian dự kiến.
- [ ] Có danh sách kiến thức được đánh giá.
- [ ] Có rubric và thang điểm 10.
- [ ] Lời giải tham chiếu đã chạy và tạo đúng output mẫu.
- [ ] `exercise_type = HOMEWORK`.
- [ ] `retry_policy = SINGLE_SUBMISSION`.
- [ ] Nộp lần hai trả lỗi thống nhất và không tạo bản ghi mới.
- [ ] Chỉ giáo viên có quyền chấm; học sinh không thể gửi `score`.

## 8. Lỗi thường gặp và tóm tắt

- [ ] Có các lỗi thực sự liên quan đến bài.
- [ ] Mỗi lỗi có dấu hiệu, nguyên nhân và cách tự kiểm tra.
- [ ] Giọng văn hỗ trợ, không chê trách học sinh.
- [ ] Tóm tắt nhắc lại 3–5 ý cốt lõi.
- [ ] Tóm tắt không giới thiệu kiến thức mới.

## 9. Nguồn tham khảo

- [ ] Có từ 2 đến 4 nguồn đang hoạt động.
- [ ] Có ít nhất 1 nguồn Python chính thức với `is_primary_source = true`.
- [ ] Nguồn thứ hai phù hợp mục tiêu giáo dục của bài.
- [ ] URL dùng HTTPS, không có tham số theo dõi và không trùng trong bài.
- [ ] Domain được duyệt hoặc có phê duyệt riêng.
- [ ] Có đủ tên, tổ chức, URL, loại nguồn, phiên bản, giấy phép, ngày truy cập
  và ngày kiểm tra gần nhất.
- [ ] Ngày truy cập và ngày kiểm tra dùng `YYYY-MM-DD`.
- [ ] Liên kết đã qua kiểm tra định dạng, phản hồi và chuyển hướng.
- [ ] Nguồn không hoạt động không được hiển thị cho học sinh.
- [ ] Link ngoài dùng `target="_blank"` và `rel="noopener noreferrer"`.
- [ ] Có thông báo rằng nội dung nguồn ngoài có thể thay đổi.
- [ ] Việc sử dụng nguồn tuân thủ [chính sách nguồn](source_policy.md).

Ghi kết quả:

| Nguồn | Chính thức | HTTP/redirect | Kiểm tra ngày | Trạng thái |
|---|---|---|---|---|
| 1 | | | | |
| 2 | | | | |
| 3 (nếu có) | | | | |
| 4 (nếu có) | | | | |

## 10. Bản quyền, an toàn và ngôn ngữ

- [ ] Nội dung được diễn giải và tổ chức lại bằng tiếng Việt.
- [ ] Không có đoạn dài sao chép hoặc dịch sát nguồn.
- [ ] Ví dụ và bài tập không sao chép nguyên bộ từ nguồn.
- [ ] Không dùng hình ảnh/tài sản khi chưa rõ quyền sử dụng.
- [ ] Không chứa thông tin cá nhân thật.
- [ ] Không có bạo lực, kỳ thị, cờ bạc, mua bán hoặc nội dung không phù hợp trẻ em.
- [ ] Không yêu cầu học sinh mở tài khoản hoặc gửi dữ liệu cho dịch vụ ngoài.
- [ ] Câu ngắn, thuật ngữ được giải thích và giọng văn khích lệ.
- [ ] Ví dụ đa dạng, không gán giới tính hoặc năng lực theo khuôn mẫu.
- [ ] Không có quảng cáo hoặc lời mời mua sản phẩm.

## 11. Kiểm tra trùng lặp

- [ ] Lý thuyết không lặp nguyên đoạn từ bài khác.
- [ ] Sáu ví dụ không trùng mục tiêu/code với ví dụ bài khác.
- [ ] Tám bài tập không phải biến thể chỉ đổi tên hoặc số.
- [ ] Bối cảnh được phân bố đa dạng trong toàn level.
- [ ] Báo cáo phát hiện trùng lặp đã được xem xét.
- [ ] Mọi trường hợp trùng hợp có chủ đích đều có lý do sư phạm được ghi lại.

## 12. Điều kiện xuất bản

Bài chỉ được chuyển sang `PUBLISHED` khi:

- [ ] Tất cả mục bắt buộc ở trên đã được đánh dấu.
- [ ] 6/6 ví dụ đúng đã chạy thành công và khớp output.
- [ ] Có ít nhất 8 bài tập, đúng cơ cấu và đúng chính sách thử lại.
- [ ] Có đúng 1 bài tập về nhà chỉ nộp một lần.
- [ ] Có ít nhất 2 nguồn hoạt động và 1 nguồn chính thức.
- [ ] Không còn lỗi mức chặn phát hành.
- [ ] Người duyệt kỹ thuật đã ký xác nhận.
- [ ] Giáo viên đã ký xác nhận.

Nếu sửa lý thuyết kỹ thuật, code, expected output, bài tập, rubric hoặc nguồn sau
khi duyệt, phải bỏ trạng thái `PUBLISHED` và thực hiện lại các phần checklist bị
ảnh hưởng.

## 13. Kết luận duyệt

| Mục | Kết quả |
|---|---|
| Mục tiêu | Đạt / Không đạt |
| Lý thuyết | Đạt / Không đạt |
| Kiến thức theo tiến trình | Đạt / Không đạt |
| Ví dụ | Đạt / Không đạt |
| Bài tập | Đạt / Không đạt |
| Nguồn | Đạt / Không đạt |
| Bản quyền và an toàn | Đạt / Không đạt |
| Trùng lặp | Đạt / Không đạt |
| Quyết định | `APPROVED` / Trả lại `DRAFT` |

**Lỗi chặn phát hành:**

-

**Yêu cầu chỉnh sửa:**

-

**Xác nhận người duyệt kỹ thuật:** ____________________  **Ngày:** __________

**Xác nhận giáo viên:** ______________________________  **Ngày:** __________
