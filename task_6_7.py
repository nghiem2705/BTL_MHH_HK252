from pulp import *
import pandas as pd
import numpy as np
import random
from datetime import datetime, timedelta


def preprocess_iap_data(file_path):
    print("Đang đọc và xử lý dữ liệu...")
    # 1. Đọc dữ liệu từ file Excel
    # Chú ý: Đảm bảo tên các cột trong file Excel khớp với chuỗi bên dưới
    df = pd.read_excel(file_path)

    campus_mapping = {
        'Cơ sở 1': 'CS1',
        'Cơ sở 2': 'CS2',
        'DiAn': 'CS2',  # Đề phòng data có lúc ghi là DiAn
        'LTK': 'CS1'  # Đề phòng data có lúc ghi là LTK
    }

    df['Cơ sở'] = df['Cơ sở'].replace(campus_mapping)
    # 2. TẠO ĐỊNH DANH DUY NHẤT (Khắc phục lỗi 1 ca ở 2 cơ sở)
    # Ví dụ: '20260518_5' + 'Cơ sở 1' -> '20260518_5_Cơ sở 1'
    df['Unique_Shift_ID'] = df['MS Ca thi'].astype(str) + '_' + df['Cơ sở'].astype(str)

    # 3. TRÍCH XUẤT CÁC TẬP HỢP I, J
    I = df['MS của CÁN BỘ COI THI'].dropna().unique().tolist()
    J = df['Unique_Shift_ID'].unique().tolist()

    # 4. TRÍCH XUẤT THAM SỐ c_j VÀ k_j
    # Đếm số lượng cán bộ cần cho mỗi ca (c_j)
    c = df.groupby('Unique_Shift_ID').size().to_dict()

    # Lấy thông tin cơ sở của từng ca (k_j)
    unique_shifts_df = df.drop_duplicates(subset=['Unique_Shift_ID']).copy()
    k = unique_shifts_df.set_index('Unique_Shift_ID')['Cơ sở'].to_dict()

    # 5. SINH DỮ LIỆU SỞ THÍCH GIẢ LẬP g_i
    # Giả định: 1 (Thích CS1), 2 (Thích CS2), 3 (Không ưu tiên)
    random.seed(42)
    g = {staff: random.choice([1, 2, 3]) for staff in I}
    
    # 6. XỬ LÝ THỜI GIAN ĐỂ TÌM XUNG ĐỘT
    # Chuyển đổi chuỗi giờ '18g15' thành định dạng thời gian
    unique_shifts_df['Giờ_chuẩn'] = unique_shifts_df['GIỜ'].str.replace('g', ':') + ':00'

    # Ghép cột Ngày và Giờ (lấy phần yyyy-mm-dd của cột Ngày nếu có kèm giờ 00:00:0)
    unique_shifts_df['Ngày_str'] = unique_shifts_df['Ngày'].astype(str).str.split(' ').str[0]
    unique_shifts_df['Start_Time'] = pd.to_datetime(unique_shifts_df['Ngày_str'] + ' ' + unique_shifts_df['Giờ_chuẩn'])

    # Tính giờ kết thúc = Giờ bắt đầu + số phút làm bài
    unique_shifts_df['End_Time'] = unique_shifts_df['Start_Time'] + pd.to_timedelta(unique_shifts_df['Thời gian'],
                                                                                    unit='m')

    # Lưu thông tin thời gian vào dictionary để tra cứu nhanh
    shift_info = unique_shifts_df.set_index('Unique_Shift_ID')[['Start_Time', 'End_Time', 'Cơ sở', 'Ngày_str']].to_dict(
        'index')

    # 7. XÂY DỰNG TẬP O (Trùng giờ) VÀ TẬP L (Liên cơ sở)
    O = []
    L = []

    for i in range(len(J)):
        for j in range(i + 1, len(J)):
            id1, id2 = J[i], J[j]
            info1, info2 = shift_info[id1], shift_info[id2]

            # Kiểm tra Tập O: Thời gian chồng lấn nhau
            if info1['Start_Time'] < info2['End_Time'] and info2['Start_Time'] < info1['End_Time']:
                O.append((id1, id2))
            else:
                # Kiểm tra Tập L: Cùng ngày, khác cơ sở
                if info1['Ngày_str'] == info2['Ngày_str'] and info1['Cơ sở'] != info2['Cơ sở']:
                    # Tính khoảng thời gian nghỉ giữa 2 ca
                    if info1['Start_Time'] < info2['Start_Time']:
                        gap = (info2['Start_Time'] - info1['End_Time']).total_seconds() / 60
                    else:
                        gap = (info1['Start_Time'] - info2['End_Time']).total_seconds() / 60

                    # Nếu thời gian nghỉ <= 120 phút thì coi là không di chuyển kịp
                    if 0 <= gap <= 120:
                        L.append((id1, id2))

    # 8. LƯU LẠI LỊCH BASELINE (Để đối chiếu ở Task 9)
    baseline = []
    for index, row in df.iterrows():
        baseline.append((row['MS của CÁN BỘ COI THI'], row['Unique_Shift_ID']))

    print(f"Xử lý xong! Tìm thấy {len(I)} cán bộ, {len(J)} ca thi.")
    print(f"Phát hiện {len(O)} cặp trùng giờ và {len(L)} cặp liên cơ sở.")

    # Trả về toàn bộ dữ liệu dưới dạng 1 Dictionary
    return {
        'I': I,
        'J': J,
        'c': c,  # c_j
        'k': k,  # k_j
        'g': g,  # g_i
        'O': O,
        'L': L,
        'baseline': baseline
    }


def solve_iap_model(file_path):
    print("1. Đang nạp dữ liệu từ Task 6...")
    data = preprocess_iap_data(file_path)

    I = data['I']  # Tập cán bộ
    J = data['J']  # Tập ca thi
    c = data['c']  # Tham số c_j (số người cần)
    k = data['k']  # Tham số k_j (cơ sở của ca)
    g = data['g']  # Sở thích g_i
    O = data['O']  # Tập trùng giờ
    L = data['L']  # Tập xung đột di chuyển

    # Tính số ca trung bình mỗi người phải coi (W_avg)
    total_shifts_needed = sum(c.values())
    W_avg = total_shifts_needed / len(I)
    print(f" -> Trung bình mỗi cán bộ phải coi: {W_avg:.2f} ca.")

    print("\n2. Khởi tạo mô hình Toán học (PuLP)...")
    prob = LpProblem("Invigilator_Assignment", LpMinimize)

    # --- KHAI BÁO BIẾN QUYẾT ĐỊNH ---
    # x_ij: Biến nhị phân (1 nếu i coi j, 0 nếu không)
    x = LpVariable.dicts("x", (I, J), cat=LpBinary)

    # d_plus, d_minus: Biến liên tục không âm đo độ lệch workload
    d_plus = LpVariable.dicts("d_plus", I, lowBound=0, cat=LpContinuous)
    d_minus = LpVariable.dicts("d_minus", I, lowBound=0, cat=LpContinuous)

    # --- TÍNH MA TRẬN HÌNH PHẠT VỊ TRÍ P_ij ---
    # Giả định: Phạt 1 điểm nếu phải đi trái sở thích, 0 điểm nếu đúng hoặc không có sở thích
    P = {}
    for i in I:
        P[i] = {}
        for j in J:
            penalty = 0
            if g[i] == 1 and k[j] == 'CS2':  # Thích CS1 nhưng bị xếp CS2
                penalty = 1
            elif g[i] == 2 and k[j] == 'CS1':  # Thích CS2 nhưng bị xếp CS1
                penalty = 1
            P[i][j] = penalty

    # --- HÀM MỤC TIÊU (Objective) ---
    # Siêu tham số (Tuning - Có thể điều chỉnh sau)
    alpha = 1.0  # Trọng số công bằng workload
    beta = 0.5  # Trọng số thỏa mãn sở thích vị trí

    # min Z = alpha * sum(d+ + d-) + beta * sum(P_ij * x_ij)
    fairness_obj = lpSum([d_plus[i] + d_minus[i] for i in I])
    preference_obj = lpSum([P[i][j] * x[i][j] for i in I for j in J])
    prob += alpha * fairness_obj + beta * preference_obj, "Objective_Function"

    # --- RÀNG BUỘC CỨNG (Hard Constraints) ---
    print("3. Đang nạp các phương trình ràng buộc...")

    # (C1) Đủ người: Tổng x_ij theo i = c_j
    for j in J:
        prob += lpSum([x[i][j] for i in I]) == c[j], f"C1_Req_{j}"

    # (C2) Giới hạn tối đa (B): Mỗi người không quá B ca
    B = int(W_avg * 1.5)  # Giả sử B = 1.5 lần trung bình, bạn có thể chỉnh lại
    print(f" -> Mỗi cán bộ coi không quá: {B:.2f} ca.")
    for i in I:
        prob += lpSum([x[i][j] for j in J]) <= B, f"C2_Max_{i}"

    # (C3) Không trùng giờ: x_ij + x_ij' <= 1 với mọi (j, j') thuộc O
    for i in I:
        for (j1, j2) in O:
            prob += x[i][j1] + x[i][j2] <= 1, f"C3_Overlap_{i}_{j1}_{j2}"

    # (C4) Không di chuyển liên cơ sở: x_ij + x_ij' <= 1 với mọi (j, j') thuộc L
    for i in I:
        for (j1, j2) in L:
            prob += x[i][j1] + x[i][j2] <= 1, f"C4_Travel_{i}_{j1}_{j2}"

    # (C5) Tính độ lệch Workload: W_i - W_avg = d_plus - d_minus
    for i in I:
        prob += lpSum([x[i][j] for j in J]) - W_avg == d_plus[i] - d_minus[i], f"C5_Dev_{i}"

    # --- GIẢI BÀI TOÁN ---
    print("\n4. Đang gọi bộ giải (Solver) tìm phương án tối ưu...")
    prob.solve(PULP_CBC_CMD(msg=0))  # msg=0 để ẩn log của C++

    # --- IN KẾT QUẢ ---
    print(f"\n--- KẾT QUẢ TỐI ƯU ---")
    print(f"Trạng thái: {LpStatus[prob.status]}")

    if LpStatus[prob.status] == 'Optimal':
        print(f"Giá trị hàm mục tiêu (Độ lệch & Hình phạt): {value(prob.objective):.2f}")

        # In thử lịch trực của 3 thầy cô đầu tiên
        print("\nLịch phân công mẫu:")
        for i in I:#[:3]:
            assigned_shifts = [j for j in J if value(x[i][j]) == 1.0]
            print(f" - Thầy/Cô {i} (Sở thích {g[i]}): Cần coi {len(assigned_shifts)} ca.")
            for j in assigned_shifts:
                print(f"    + {j}")
    else:
        print("Mô hình không tìm được nghiệm khả thi (Infeasible). Cần nới lỏng các tham số như B.")


# ==========================================
if __name__ == "__main__":
    # Nhớ cài thư viện PuLP trước: pip install pulp
    solve_iap_model("dataset.xlsx")

