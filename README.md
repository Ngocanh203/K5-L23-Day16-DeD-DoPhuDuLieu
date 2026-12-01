# Day 16 · Đề D · Độ phủ và ảnh gần trùng

PoC kiểm tra xem việc đếm khung hình liên tiếp có làm đánh giá quá cao độ phủ dữ liệu camera giao thông hay không. Lô kiểm toán gồm 240 ảnh từ 12 lượt thu KITTI và BDD100K, đủ 3 lượt thu trong mỗi ô ngày/đêm × khô/mưa. Xem [báo cáo](REPORT.md), [notebook](Day16.ipynb) và [kết quả](results/).

## Chạy lại

Kết quả mở rộng đã được kiểm tra với Python 3.14, Pillow 13.0.0 và OpenCV 5.0.0.93. Mở PowerShell hoặc terminal trong thư mục chứa README.

```text
python -m pip install -r requirements.txt
python fetch_data.py
python bdd100k_data.py
python poc.py
```

Hai trình tải dùng yêu cầu theo khoảng byte để lấy đúng phần ZIP KITTI và đúng các video BDD100K đã chọn. Khi kết nối bị gián đoạn hoặc gặp lỗi HTTP tạm thời như 503, trình tải thử lại đoạn bị lỗi tối đa hai lần, chờ 1 rồi 2 giây. Các lần chạy sau dùng lại ảnh trong `data/`. Nếu đã có ba ZIP KITTI đồng bộ, có thể giải nén 20 PNG đầu của camera `image_02` mỗi chuyến vào `data/<mã chuyến>/<tên ảnh>.png`. Notebook chạy cùng ba script.

PoC xử lý KITTI theo thứ tự 0005, 0011, 0048 rồi BDD100K theo thứ tự trong [danh sách clip](bdd100k_clips.json). Mỗi lượt thu đóng góp 20 ảnh. Với BDD100K, giải mã và lưu các frame gốc 270, 273, …, 327 ra PNG, lấy quanh mốc nhãn 10 giây với nhịp xấp xỉ 10 Hz. Danh sách clip ghi nhãn nguồn, `rideID`, thời điểm bắt đầu, khoảng byte và SHA-256 của video. Ngưỡng dHash mặc định là 8/64 bit. PoC chạy trên CPU.

## Tệp kiểm chứng

| Tệp | Nội dung |
|---|---|
| `results/manifest.csv` | ID ảnh, ID lượt thu, mã clip, chỉ số frame gốc, điều kiện cảnh, hash, giấy phép và đường dẫn dữ liệu, nhãn, metadata nguồn |
| `results/coverage.csv` | Bốn ô ngày/đêm × khô/mưa, số ảnh, số hash, số nhóm dHash, số chuyến và khoảng thiếu |
| `results/assignments.csv` | Ảnh đại diện được gán và khoảng cách Hamming |
| `results/pair_metrics.csv` | Đếm cặp ảnh kề nhau trong mẫu và cặp khác lượt thu trong cùng ô điều kiện, kèm mẫu số |
| `results/thresholds.csv` | So sánh số cặp được gắn cờ khi thay đổi ngưỡng Hamming |
| `results/examples.csv`, `results/examples.jpg` | ID, khoảng cách và ảnh đối chiếu của ba ca KITTI trong PoC ban đầu |
| `results/supplemental_examples.jpg` | Một frame tại mốc xấp xỉ 10 giây từ mỗi clip BDD100K bổ sung |

## Nguồn

KITTI Vision Benchmark Suite, Geiger và cộng sự, Karlsruhe Institute of Technology và Toyota Technological Institute at Chicago. Ảnh minh họa KITTI đã được thu nhỏ và thêm chú thích theo CC BY-NC-SA 3.0. Ảnh minh họa BDD100K cũng được thu nhỏ và thêm chú thích, với thông báo bản quyền và điều khoản trong [BDD100K Data License](BDD100K_LICENSE.rst). Manifest ghi nguồn để tái lập các ảnh đầu vào.

- [KITTI Raw Data](https://www.cvlibs.net/datasets/kitti/raw_data.php)
- [KITTI trên AWS Open Data](https://registry.opendata.aws/kitti/)
- [CC BY-NC-SA 3.0](https://creativecommons.org/licenses/by-nc-sa/3.0/)
- [BDD100K, Yu và cộng sự](https://openaccess.thecvf.com/content_CVPR_2020/html/Yu_BDD100K_A_Diverse_Driving_Dataset_for_Heterogeneous_Multitask_Learning_CVPR_2020_paper.html) · [Tài liệu tải dữ liệu và metadata](https://github.com/bdd100k/bdd100k/blob/master/doc/source/download.rst)
- [Johannes Buchner, ImageHash, triển khai dHash](https://github.com/JohannesBuchner/imagehash/blob/master/imagehash/__init__.py)
