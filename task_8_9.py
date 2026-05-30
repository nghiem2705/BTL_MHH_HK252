import time as tm
import pandas as pd
from pulp import *
from task_6_7 import preprocess_iap_data 

def evaluate_baseline(data):
    I, J, c, k, g, baseline = data['I'], data['J'], data['c'], data['k'], data['g'], data['baseline']
    
    total_shifts = sum(c.values())
    W_avg = total_shifts / len(I)
    
    workload = {i: 0 for i in I}
    penalty_score = 0
    
    for staff, shift in baseline:
        if staff in workload:
            workload[staff] += 1
            campus = k.get(shift)
            pref = g.get(staff)
            if (pref == 1 and campus == 'CS2') or (pref == 2 and campus == 'CS1'):
                penalty_score += 1
                
    fairness_score = sum(abs(workload[i] - W_avg) for i in I)
    return fairness_score, penalty_score

def tuning_and_analysis(file_path):
    print("\n" + "="*50)
    print("BẮT ĐẦU PHÂN TÍCH HIỆU NĂNG VÀ TUNING (REQ 8 & 9)")
    print("="*50)
    
    data = preprocess_iap_data(file_path)
    I, J, c, k, g, O, L = data['I'], data['J'], data['c'], data['k'], data['g'], data['O'], data['L']
    W_avg = sum(c.values()) / len(I)
    B = int(W_avg * 2.0) 
    
    base_fairness, base_penalty = evaluate_baseline(data)
    print(f"\n[BASELINE] Lịch phân công gốc:")
    print(f" - Độ lệch Workload: {base_fairness:.2f}")
    print(f" - Số ca xếp trái sở thích: {base_penalty}")
    
    scenarios = [
        {"name": "Scenario 1: Ưu tiên Công bằng", "alpha": 1.0, "beta": 0.0},
        {"name": "Scenario 2: Ưu tiên Sở thích", "alpha": 0.1, "beta": 1.0},
        {"name": "Scenario 3: Cân bằng (Balanced)", "alpha": 1.0, "beta": 0.5}
    ]
    
    for s in scenarios:
        print(f"\n[{s['name']}] alpha={s['alpha']}, beta={s['beta']}")
        prob = LpProblem(f"IAP_{s['name'].replace(' ', '_')}", LpMinimize)
        x = LpVariable.dicts("x", (I, J), cat=LpBinary)
        d_plus = LpVariable.dicts("d_plus", I, lowBound=0, cat=LpContinuous)
        d_minus = LpVariable.dicts("d_minus", I, lowBound=0, cat=LpContinuous)
        
        P = {i: {j: 1 if (g[i]==1 and k[j]=='CS2') or (g[i]==2 and k[j]=='CS1') else 0 for j in J} for i in I}
        
        prob += s['alpha'] * lpSum([d_plus[i] + d_minus[i] for i in I]) + s['beta'] * lpSum([P[i][j] * x[i][j] for i in I for j in J])
        
        for j in J: prob += lpSum([x[i][j] for i in I]) == c[j]
        for i in I: prob += lpSum([x[i][j] for j in J]) <= B
        for i in I:
            for (j1, j2) in O: prob += x[i][j1] + x[i][j2] <= 1
            for (j1, j2) in L: prob += x[i][j1] + x[i][j2] <= 1
        for i in I: prob += lpSum([x[i][j] for j in J]) - W_avg == d_plus[i] - d_minus[i]
        
        start_time = tm.time()
        prob.solve(PULP_CBC_CMD(msg=0, timeLimit=60)) 
        exec_time = tm.time() - start_time
        
        if LpStatus[prob.status] == 'Optimal':
            opt_fairness = sum(d_plus[i].varValue + d_minus[i].varValue for i in I)
            opt_penalty = sum(P[i][j] * x[i][j].varValue for i in I for j in J)
            print(f" -> Trạng thái: Tối ưu (Time: {exec_time:.2f}s)")
            print(f" -> Độ lệch Workload: {opt_fairness:.2f}")
            print(f" -> Số ca xếp trái sở thích: {opt_penalty}")
            
            # --- THÊM PHẦN XUẤT EXCEL CHO SCENARIO 3 ---
            if s['name'] == "Scenario 3: Cân bằng (Balanced)":
                print(" -> Đang trích xuất lịch phân công tối ưu...")
                danh_sach_phan_cong = []
                for i in I:
                    for j in J:
                        if x[i][j].varValue == 1.0:
                            pref_str = 'Thích CS1' if g[i]==1 else ('Thích CS2' if g[i]==2 else 'Không ưu tiên')
                            penalty_str = 'Có' if P[i][j] == 1 else 'Không'
                            danh_sach_phan_cong.append({
                                'MS Cán bộ': i,
                                'MS Ca thi': j,
                                'Cơ sở': k[j],
                                'Sở thích cán bộ': pref_str,
                                'Trái sở thích?': penalty_str
                            })
                
                if danh_sach_phan_cong:
                    df_result = pd.DataFrame(danh_sach_phan_cong)
                    file_out = "Lich_Phan_Cong_Toi_Uu.xlsx"
                    df_result.to_excel(file_out, index=False)
                    print(f" -> ĐÃ LƯU THÀNH CÔNG RA FILE: {file_out}\n")
                    
        else:
            print(f" -> Trạng thái: {LpStatus[prob.status]} (Cần nới lỏng thêm ràng buộc)")

if __name__ == "__main__":
    tuning_and_analysis("dataset.xlsx")
