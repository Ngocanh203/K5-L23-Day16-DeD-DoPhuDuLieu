# Báo cáo Day 16 · Đề D

**Nhóm thực hiện** · Trần Thị Ngọc Ánh (2A202603157), Trương Mỹ Tâm (2A202603106), Lương Quốc Việt (2A202603127)
## Độ phủ dữ liệu camera giao thông và ảnh gần trùng

### Câu hỏi và giả thuyết

Khi nhiều khung hình liên tiếp đến từ cùng một chuyến, tổng số ảnh và số tệp khác nhau có thể làm lô dữ liệu trông đa dạng hơn thực tế. Thử nghiệm đối chiếu số ảnh, số tệp duy nhất theo SHA-256 và số nhóm dHash với số chuyến có mã nguồn gốc xác định. Đơn vị nghiệm thu là **lượt thu theo mã chuyến KITTI hoặc `rideID` BDD100K trong mỗi điều kiện**. Một lượt thu có thể đi qua nhiều cảnh.

### Nghiên cứu và lựa chọn dữ liệu

Tài liệu ImageHash của Johannes Buchner mô tả dHash theo chênh lệch sáng ngang sau khi chuyển ảnh xám và giảm kích thước. Cách này phù hợp để sàng lọc ảnh liên tiếp vì thay đổi nhỏ ở mức pixel có thể vẫn giữ cấu trúc sáng tối tổng quát. SHA-256 dùng làm đối chứng để kiểm tra tệp trùng byte. dHash giúp sinh ứng viên để rà soát, còn mã chuyến là tham chiếu để đếm lượt thu. [Mã nguồn ImageHash](https://github.com/JohannesBuchner/imagehash/blob/master/imagehash/__init__.py)

Lô ban đầu gồm 60 khung hình KITTI Raw, lấy 20 frame đầu (0–19) từ camera màu trước bên trái `image_02` của từng chuyến 0005, 0011 và 0048, ngày 26/09/2011. Nhãn **khô** dựa trên quan sát, với tiêu chí không thấy mưa hoặc dấu hiệu mặt đường ướt. Nguồn ghi hình quanh Karlsruhe, Đức. Ảnh minh họa được thu nhỏ và thêm chú thích theo CC BY-NC-SA 3.0. [KITTI Raw](https://www.cvlibs.net/datasets/kitti/raw_data.php) · [KITTI trên AWS](https://registry.opendata.aws/kitti/) · [Giấy phép](https://creativecommons.org/licenses/by-nc-sa/3.0/)

Lô bổ sung gồm 180 khung hình camera trước từ chín video BDD100K thuộc split `val` của nguồn. Mỗi video đóng góp 20 frame gốc, lấy từ frame 270 đến 327 với bước 3, quanh mốc ảnh gán nhãn 10 giây. Đối chiếu `timeofday` và `weather` với JSON nhãn gốc, đồng thời xem các frame đầu, giữa và cuối đoạn lấy mẫu. Các cảnh mưa có dấu hiệu như giọt nước trên kính, gạt mưa hoặc mặt đường ướt phản chiếu. Các cảnh đêm khô có nhãn nguồn `clear` và mặt đường không thấy dấu hiệu ướt rõ trong đoạn chọn. Chín `rideID` khác nhau được đối chiếu với các mục tương ứng trong `bdd100k_info.zip` của Berkeley. Split `audit` trong manifest là vai trò của ảnh trong bài lab. [BDD100K](https://openaccess.thecvf.com/content_CVPR_2020/html/Yu_BDD100K_A_Diverse_Driving_Dataset_for_Heterogeneous_Multitask_Learning_CVPR_2020_paper.html) · [Tài liệu dữ liệu](https://github.com/bdd100k/bdd100k/blob/master/doc/source/download.rst) · [Danh sách clip và mã chuyến](bdd100k_clips.json) · [Giấy phép BDD100K](BDD100K_LICENSE.rst)

### Thiết kế kiểm chứng

- Chốt chỉ tiêu minh họa 3 chuyến ở mỗi ô ngày/đêm × khô/mưa. Cả bốn cách đếm dùng cùng 60 ảnh trong lô ban đầu và cùng 240 ảnh trong lô mở rộng. Thứ tự xử lý cố định theo danh sách nguồn và số frame.
- Đối chứng đếm ảnh và đếm SHA-256 duy nhất. PoC tạo dHash 64 bit từ ảnh xám kích thước 9 × 8. Với mỗi frame, so Hamming với ảnh đại diện trong cùng ô điều kiện. Ghép vào nhóm gần nhất nếu khoảng cách tối đa 8 bit, hoặc tạo nhóm mới.
- Kiểm tra riêng các cặp ảnh kề nhau trong mẫu của cùng clip và các cặp khác chuyến trong cùng ô điều kiện. Hai loại cặp dùng metadata làm tham chiếu. Hình minh họa kiểm tra thêm các trường hợp cụ thể.
- Đây là kiểm toán một lô, dùng split `audit`. Không huấn luyện mô hình hoặc điều chỉnh ngưỡng trên tập test. Bảng độ nhạy là phân tích bổ sung trên chính lô này.

### Kết quả lô KITTI ban đầu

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

### Kết quả sau khi bổ sung dữ liệu

| Điều kiện | Ảnh | SHA-256 duy nhất | Nhóm dHash ≤8 | Lượt thu | Chỉ tiêu | Thiếu |
|---|---:|---:|---:|---:|---:|---:|
| Ngày khô | 60 | 60 | 25 | 3 | 3 | 0 |
| Ngày mưa | 60 | 60 | 28 | 3 | 3 | 0 |
| Đêm khô | 60 | 60 | 19 | 3 | 3 | 0 |
| Đêm mưa | 60 | 60 | 15 | 3 | 3 | 0 |

Lô mở rộng đạt chỉ tiêu **4/4 ô**, với 12 lượt thu, 240 tệp duy nhất và 87 nhóm dHash. Ở ngưỡng 8, dHash gắn cờ **197/228 cặp ảnh kề nhau** và **0/4.800 cặp khác lượt thu trong cùng ô**. Ở ngưỡng 16, số cặp gắn cờ lần lượt là 224/228 và 6/4.800. Các thống kê này mô tả hành vi gắn cờ trên lô hiện tại. [Độ phủ](results/coverage.csv) · [Độ nhạy theo ngưỡng](results/thresholds.csv)

![Chín ảnh đại diện cho các lượt thu BDD100K bổ sung, xếp theo điều kiện](results/supplemental_examples.jpg)

### Giới hạn

Lô KITTI ban đầu chỉ gồm ba đoạn ngắn cùng ngày và cùng khu vực. Chuyến KITTI 0019 gặp HTTP 503 trong lần chuẩn bị lô ban đầu và bị loại. Lô mở rộng dùng KITTI cho ô ngày khô và BDD100K cho ba ô bổ sung, nên khác biệt giữa các ô có thể chịu ảnh hưởng từ cả điều kiện cảnh lẫn nguồn và camera. Các đoạn lấy mẫu chỉ khoảng hai giây mỗi lượt. Nhãn `rainy` và dấu hiệu mặt đường ướt hoặc giọt nước trên kính phản ánh điều kiện quan sát trong clip, với mức độ mưa chưa được đo. Số nhóm dHash phụ thuộc thứ tự ảnh và ngưỡng.

### Phân công trình bày và kiểm chứng

| Thành viên | Mã học viên | Phần phụ trách trong buổi demo |
|---|---|---|
| Trần Thị Ngọc Ánh | 2A202603157 | Giới thiệu bài toán, giả thuyết, đơn vị đếm và kết luận về độ phủ. |
| Trương Mỹ Tâm | 2A202603106 | Trình bày nguồn KITTI, giấy phép, cách chọn 60 ảnh và cách truy vết bằng manifest. |
| Lương Quốc Việt | 2A202603127 | Chạy PoC, giải thích đối chứng SHA-256 và dHash, minh họa các cặp ảnh đúng và sai. |

Phân công trên dành cho phần trình bày và kiểm chứng. Mã và bản thảo báo cáo được chuẩn bị với sự hỗ trợ của Codex.

### Kịch bản demo

1. Mở `results/coverage.csv` để giải thích vì sao mỗi ô có 60 khung hình tương ứng với 3 lượt thu.
2. Mở `results/examples.jpg` để đối chiếu cặp gần trùng bị bỏ sót ở ngưỡng 8 với cặp khác cảnh bị gắn cờ ở ngưỡng 16.
3. Mở `results/supplemental_examples.jpg` để đối chiếu ba điều kiện bổ sung. Chạy lại `python poc.py` sau khi chuẩn bị dữ liệu theo README để kiểm tra bảng độ phủ.
