# Day 16 · Đề D · Độ phủ và ảnh gần trùng

PoC kiểm tra xem việc đếm khung hình liên tiếp có làm đánh giá quá cao độ phủ dữ liệu camera giao thông hay không. Xem [báo cáo](REPORT.md), [notebook](Day16.ipynb) và [kết quả](results/).

## Chạy lại

Môi trường đã chạy: Python 3.12, Pillow 13.0.0. Có thể dùng PowerShell hoặc terminal. Giải nén và mở terminal trong thư mục chứa README.

```text
python -m pip install -r requirements.txt
python fetch_data.py
python poc.py
```

Trình tải kết nối kho AWS công khai của KITTI để lấy các phần ZIP cần thiết. Mỗi lần chạy lại sẽ dùng các ảnh đã có trong `data/`. Nếu đã có ba ZIP đồng bộ, có thể giải nén thủ công 20 PNG đầu tiên của camera `image_02` mỗi chuyến vào `data/<mã chuyến>/<tên ảnh>.png`. Notebook là điểm vào thay thế và dùng cùng mã nguồn.

Giữ thứ tự chuyến 0005, 0011, 0048, rồi theo frame 0–19. Chọn mẫu tất định nên seed không áp dụng. Ngưỡng dHash mặc định là 8/64 bit. PoC chạy CPU, không cần mô hình hay GPU.

## Tệp kiểm chứng

| Tệp | Nội dung |
|---|---|
| `results/manifest.csv` | ID, chuyến, điều kiện cảnh, SHA-256, dHash, đường dẫn thành viên ZIP, nguồn và giấy phép của từng ảnh |
| `results/coverage.csv` | Bốn ô ngày/đêm × khô/mưa, số ảnh, số hash, số nhóm dHash, số chuyến và khoảng thiếu |
| `results/assignments.csv` | Ảnh đại diện được gán và khoảng cách Hamming |
| `results/pair_metrics.csv` | Đếm cặp liên tiếp và cặp khác chuyến với mẫu số |
| `results/thresholds.csv` | So sánh số cặp được gắn cờ khi thay đổi ngưỡng Hamming |
| `results/examples.csv`, `results/examples.jpg` | ID, khoảng cách và ảnh đối chiếu của các ca minh họa |

## Nguồn

KITTI Vision Benchmark Suite, Geiger và cộng sự, Karlsruhe Institute of Technology và Toyota Technological Institute at Chicago. Dữ liệu nguồn và ảnh minh họa đã thu nhỏ, thêm chú thích dùng giấy phép CC BY-NC-SA 3.0. ZIP bàn giao chứa ảnh minh họa và kết quả tính toán. Ảnh PNG gốc được lấy từ nguồn theo manifest.

- [KITTI Raw Data](https://www.cvlibs.net/datasets/kitti/raw_data.php)
- [KITTI trên AWS Open Data](https://registry.opendata.aws/kitti/)
- [CC BY-NC-SA 3.0](https://creativecommons.org/licenses/by-nc-sa/3.0/)
- [Johannes Buchner, ImageHash, triển khai dHash](https://github.com/JohannesBuchner/imagehash/blob/master/imagehash/__init__.py)
