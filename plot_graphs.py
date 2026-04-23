import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
import os
import sys

# ==========================================
# LẤY TÊN KỊCH BẢN TỪ LỆNH TERMINAL
# ==========================================
# Mặc định là "Mac_dinh" nếu người dùng không nhập gì
scenario_name = "Mac_dinh"
if len(sys.argv) > 1:
    # Lấy tham số người dùng nhập vào (ví dụ: 30_xe, 50_xe)
    scenario_name = sys.argv[1]

# ==========================================
# CẤU HÌNH FILE DỮ LIỆU
# ==========================================
file_normal = "timeseries_normal.csv"
file_dos = "timeseries_dos.csv"

# Kiểm tra xem file có tồn tại không
if not os.path.exists(file_normal) or not os.path.exists(file_dos):
    print("[LỖI] Khong tim thay file CSV! Hay chay lai mo phong ns-3 de tao data.")
    exit()

# Đọc dữ liệu từ file CSV
df_normal = pd.read_csv(file_normal)
df_dos = pd.read_csv(file_dos)

# Tìm thời gian mô phỏng lớn nhất để chia trục X tự động
max_time = int(max(df_normal['Time'].max(), df_dos['Time'].max()))

# Thiết lập kích thước khung hình (Rộng 10, Cao 8)
plt.figure(figsize=(10, 8))

# ==========================================
# BIỂU ĐỒ 1: THROUGHPUT (THÔNG LƯỢNG)
# ==========================================
plt.subplot(2, 1, 1)
plt.plot(df_normal['Time'], df_normal['Throughput'], label='Binh thuong (Normal)', color='blue', marker='o', linewidth=2)
plt.plot(df_dos['Time'], df_dos['Throughput'], label='Bi tan cong (DoS)', color='red', marker='x', linestyle='--', linewidth=2)

# TIÊU ĐỀ CÓ CHỨA TÊN KỊCH BẢN
plt.title('Thong luong (Throughput) cua mang VANET - Kich ban: {}'.format(scenario_name), fontsize=14, fontweight='bold')
plt.xlabel('Thoi gian mo phong (giay)', fontsize=12)
plt.ylabel('Throughput (Mbps)', fontsize=12)

# Chia khoảng cách trục X là 20s
plt.xticks(np.arange(0, max_time + 10, 20))

plt.grid(True, linestyle=':', alpha=0.7)
plt.legend(loc='lower right', fontsize=11)

# ==========================================
# BIỂU ĐỒ 2: PACKET LOSS (TỈ LỆ RỚT GÓI)
# ==========================================
plt.subplot(2, 1, 2)
plt.plot(df_normal['Time'], df_normal['PacketLoss'], label='Binh thuong (Normal)', color='blue', marker='o', linewidth=2)
plt.plot(df_dos['Time'], df_dos['PacketLoss'], label='Bi tan cong (DoS)', color='red', marker='x', linestyle='--', linewidth=2)

# TIÊU ĐỀ CÓ CHỨA TÊN KỊCH BẢN
plt.title('Ti le rot goi (Packet Loss) cua mang VANET - Kich ban: {}'.format(scenario_name), fontsize=14, fontweight='bold')
plt.xlabel('Thoi gian mo phong (giay)', fontsize=12)
plt.ylabel('Packet Loss (%)', fontsize=12)

# Chia khoảng cách trục X là 20s
plt.xticks(np.arange(0, max_time + 10, 20))

plt.grid(True, linestyle=':', alpha=0.7)
plt.legend(loc='upper right', fontsize=11)

# ==========================================
# LƯU VÀ HIỂN THỊ
# ==========================================
plt.tight_layout()
# Tên file ảnh sẽ tự động thay đổi theo tên kịch bản
output_img = "vanet_charts_{}.png".format(scenario_name)
plt.savefig(output_img, dpi=300)
print("[THANH CONG] Da luu bieu do thanh file anh: {}".format(output_img))