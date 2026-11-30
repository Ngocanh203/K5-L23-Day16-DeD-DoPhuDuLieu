# Báo cáo Day 16 · Đề D

**Nhóm thực hiện** · Trần Thị Ngọc Ánh (2A202603157), Trương Mỹ Tâm (2A202603106), Lương Quốc Việt (2A202603127)
## Độ phủ dữ liệu camera giao thông và ảnh gần trùng

### Câu hỏi và giả thuyết

Khi nhiều khung hình liên tiếp đến từ cùng một chuyến, tổng số ảnh và số tệp khác nhau có thể làm lô dữ liệu trông đa dạng hơn thực tế. Thử nghiệm đối chiếu số ảnh, số tệp duy nhất theo SHA-256 và số nhóm dHash với số chuyến có mã nguồn gốc xác định. Đơn vị nghiệm thu là **lượt thu theo mã chuyến KITTI trong mỗi điều kiện**. Một mã chuyến có thể đi qua nhiều cảnh.

### Nghiên cứu và lựa chọn dữ liệu

Tài liệu ImageHash của Johannes Buchner mô tả dHash theo chênh lệch sáng ngang sau khi chuyển ảnh xám và giảm kích thước. Cách này phù hợp để sàng lọc ảnh liên tiếp vì thay đổi nhỏ ở mức pixel có thể vẫn giữ cấu trúc sáng tối tổng quát. SHA-256 dùng làm đối chứng để kiểm tra tệp trùng byte. dHash giúp sinh ứng viên để rà soát, còn mã chuyến là tham chiếu để đếm lượt thu. [Mã nguồn ImageHash](https://github.com/JohannesBuchner/imagehash/blob/master/imagehash/__init__.py)

Lô kiểm toán gồm 60 khung hình KITTI Raw, lấy 20 frame đầu (0–19) từ camera màu trước bên trái `image_02` của từng chuyến 0005, 0011 và 0048, ngày 26/09/2011. Ba đoạn ngắn cho phép so sánh các ảnh liên tiếp và ảnh khác chuyến trong cùng một phép đo. Nhãn điều kiện là quan sát hình ảnh, với **khô** được hiểu là không thấy mưa hoặc dấu hiệu mặt đường ướt. Nguồn ghi hình quanh Karlsruhe, Đức. Bản quyền thuộc nhóm KITTI, giấy phép CC BY-NC-SA 3.0. Ảnh minh họa được thu nhỏ và thêm chú thích. [KITTI Raw](https://www.cvlibs.net/datasets/kitti/raw_data.php) · [KITTI trên AWS](https://registry.opendata.aws/kitti/) · [Giấy phép](https://creativecommons.org/licenses/by-nc-sa/3.0/)

### Thiết kế kiểm chứng

- Chốt chỉ tiêu minh họa 3 chuyến ở mỗi ô ngày/đêm × khô/mưa. Cả bốn cách đếm dùng cùng 60 ảnh. Thứ tự xử lý theo mã chuyến và số frame, nên seed không áp dụng.
- Đối chứng đếm ảnh và đếm SHA-256 duy nhất. PoC tạo dHash 64 bit từ ảnh xám kích thước 9 × 8. Với mỗi frame, so Hamming với ảnh đại diện trong cùng ô điều kiện. Ghép vào nhóm gần nhất nếu khoảng cách tối đa 8 bit, hoặc tạo nhóm mới.
- Kiểm tra riêng các cặp frame kế tiếp trong cùng chuyến và các cặp khác chuyến. Hai loại cặp này là tham chiếu theo metadata, không phải nhãn thủ công cho toàn bộ cặp gần trùng. Hình minh họa kiểm tra thêm các trường hợp cụ thể.
- Đây là kiểm toán một lô, dùng split `audit`. Không huấn luyện mô hình hoặc điều chỉnh ngưỡng trên tập test. Bảng độ nhạy là phân tích bổ sung trên chính lô này.

### Kết quả chạy PoC

| Điều kiện | Ảnh | SHA-256 duy nhất | Nhóm dHash ≤8 | Chuyến KITTI | Chỉ tiêu | Thiếu |
|---|---:|---:|---:|---:|---:|---:|
| Ngày khô | 60 | 60 | 25 | 3 | 3 | 0 |
| Ngày mưa | 0 | 0 | 0 | 0 | 3 | 3 |
| Đêm khô | 0 | 0 | 0 | 0 | 3 | 3 |
| Đêm mưa | 0 | 0 | 0 | 0 | 3 | 3 |

Cả 60 ảnh đều có SHA-256 khác nhau. dHash gộp lô từ 60 ảnh xuống 25 nhóm, giảm 35/60 đơn vị đếm (58,3%). Metadata xác nhận chỉ có 3 chuyến trong ô ngày khô. Bảng cho thấy hai vấn đề riêng: nhiều ảnh từ cùng một lượt thu và ba điều kiện hoàn toàn chưa có dữ liệu.

| Ngưỡng Hamming | Cặp liên tiếp được gắn cờ | Cặp khác chuyến được gắn cờ |
|---:|---:|---:|
| 4 | 20/57 | 0/1.200 |
| 8, PoC chính | 49/57 (86,0%) | 0/1.200 |
| 12 | 57/57 | 0/1.200 |
| 16 | 57/57 | 4/1.200 |

Ở ngưỡng 8, cả 35 lượt gộp vào ảnh đại diện đều nằm trong cùng chuyến. Khi tăng lên 16, bộ lọc cặp bắt đầu gắn cờ ảnh khác chuyến. Đây là phép thử độ nhạy tại chỗ. Muốn chọn ngưỡng dùng cho lô khác, cần kiểm chứng độc lập bằng các cặp ảnh đã được rà soát.

### Rà soát ca đúng và ca sai

![Ba cặp ảnh KITTI để kiểm tra dHash](results/examples.jpg)

| Cặp frame | Hamming | Nhận xét sau khi xem ảnh |
|---|---:|---|
| 0005/0 và 0005/1 | 0 | Cùng giao lộ và cùng bố cục. Xe đạp dịch nhẹ, nên SHA-256 khác nhau còn dHash giống nhau. |
| 0011/14 và 0011/15 | 11 | Cùng đoạn đường rợp bóng cây, hai frame kề nhau. Bố cục và biển ở mép phải thay đổi nhẹ. Ngưỡng 8 bỏ qua cặp gần trùng này. |
| 0011/14 và 0048/4 | 16 | Một cảnh đường có hàng cây, một cảnh có cửa hàng và xe tải cam. Quy tắc so cặp ở ngưỡng 16 sẽ gộp nhầm hai cảnh nếu dùng riêng dHash. |

### Giới hạn và kế hoạch thu bù

Mẫu chỉ gồm camera trước bên trái, ba đoạn khoảng hai giây ở cùng ngày và một khu vực. Chuyến 0019 được thử tải nhưng nguồn trả lỗi HTTP 503 giữa chừng nên loại toàn bộ chuyến khỏi lô đo. Lô chính giữ 20 frame đồng đều cho mỗi chuyến thành công. Các cảnh thiếu phản ánh phạm vi lô kiểm toán này. Số nhóm dHash phụ thuộc thứ tự ảnh và ngưỡng, còn số chuyến phụ thuộc ID gốc đi kèm.

Theo chỉ tiêu lab, cần bổ sung 9 lượt thu: 3 ngày mưa, 3 đêm khô và 3 đêm mưa. Ưu tiên đêm mưa khi cần kiểm tra tầm nhìn thấp. Chọn đoạn camera trước từ các chuyến khác nhau, ghi nguồn, quyền sử dụng và mã chuyến, rà lại điều kiện bằng hình ảnh. Trên lô bổ sung, kiểm tra độ phủ theo mã chuyến và rà cặp sát ngưỡng trước khi loại ảnh. Nếu tiếp tục đánh giá mô hình, giữ riêng các chuyến dùng cho tập kiểm tra cuối.

### Phân công trình bày và kiểm chứng

| Thành viên | Mã học viên | Phần phụ trách trong buổi demo |
|---|---|---|
| Trần Thị Ngọc Ánh | 2A202603157 | Giới thiệu bài toán, giả thuyết, đơn vị đếm và kết luận về độ phủ. |
| Trương Mỹ Tâm | 2A202603106 | Trình bày nguồn KITTI, giấy phép, cách chọn 60 ảnh và cách truy vết bằng manifest. |
| Lương Quốc Việt | 2A202603127 | Chạy PoC, giải thích đối chứng SHA-256 và dHash, minh họa các cặp ảnh đúng và sai. |

Phân công trên dành cho phần trình bày và kiểm chứng. Mã và bản thảo báo cáo được chuẩn bị với sự hỗ trợ của Codex.

### Kịch bản demo

1. Mở `results/coverage.csv` để giải thích vì sao 60 khung hình tương ứng với 3 lượt thu.
2. Mở `results/examples.jpg` để đối chiếu cặp gần trùng bị bỏ sót ở ngưỡng 8 với cặp khác cảnh bị gắn cờ ở ngưỡng 16.
3. Chạy lại `python poc.py` sau khi chuẩn bị dữ liệu theo README, rồi nêu kế hoạch bổ sung 9 lượt thu.
