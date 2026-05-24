# Interview Assessment Platform (IAP) - Multi-Objective Scheduling Optimization

Dự án này triển khai mô hình tối ưu hóa tuyến tính bằng thư viện `pulp` để giải quyết bài toán phân công lịch làm việc cho nhân viên (Interview Assessment Platform - IAP). Mục tiêu chính là cân bằng giữa hai yếu tố: **Độ công bằng về khối lượng công việc (Fairness)** và **Sở thích làm việc tại các cơ sở của nhân viên (Preferences)**.

## 1. Cấu trúc thư mục dự án

- `dataset.xlsx` : File dữ liệu cấu hình đầu vào (Nhân viên, ca trực, sở thích, định biên)
- `main.py` : Xử lý đọc dữ liệu từ file Excel và chuyển đổi thành cấu trúc toán học
- `task_8_9.py` : Script thực hiện chạy mô phỏng tối ưu hóa qua 3 kịch bản (Scenarios)
- `README.md` : Hướng dẫn thiết lập môi trường và thực thi chương trình (File này)
- `rep.txt` : Báo cáo phân tích kỹ thuật và kết quả tối ưu hóa toán học

## 2. Hướng dẫn cài đặt và thiết lập môi trường

### Yêu cầu hệ thống
* Python 3.8 trở lên
* Trình quản lý gói `pip`

### Cài đặt các thư viện cần thiết
Mô hình toán học sử dụng solver mặc định COIN-OR CBC thông qua thư viện `pulp`, kết hợp với `pandas` và `openpyxl` để xử lý dữ liệu Excel. Chạy lệnh sau trong Terminal/Command Prompt để cài đặt:

    pip install pulp pandas openpyxl

## 3. Hướng dẫn chạy chương trình

Để thực hiện chạy phân tích hiệu năng và tuning các tham số trọng số hàm mục tiêu (Task 8 & Task 9), thực hiện lệnh sau:

    python task_8_9.py

### Kết quả đầu ra dự kiến (Console Log):
Chương trình sẽ tự động in kết quả đánh giá lịch phân công gốc (Baseline) và kết quả tối ưu hóa của 3 kịch bản:
1. **Scenario 1:** Ưu tiên tuyệt đối cho tính Công bằng (alpha=1.0, beta=0.0).
2. **Scenario 2:** Ưu tiên tuyệt đối cho việc chiều theo Sở thích (alpha=0.1, beta=1.0).
3. **Scenario 3:** Kịch bản Cân bằng toàn diện (alpha=1.0, beta=0.5).