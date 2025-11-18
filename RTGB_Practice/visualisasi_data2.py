import pandas as pd  # import library pandas untuk bekerja dengan DataFrame (tabel data)
import matplotlib.pyplot as plt  # import modul plotting matplotlib (alias plt) untuk visualisasi
import numpy as np  # import numpy untuk operasi numerik dan pembuatan grid

# 1. Buat DataFrame langsung dari data sample
data = pd.DataFrame({  # membuat DataFrame dari dictionary kolom -> nilai
    'X (m)': [0, 0, 50, 50, 100, 100],  # posisi X dalam meter
    'Y (m)': [0, 50, 0, 50, 0, 50],     # posisi Y dalam meter
    'Total_Field (nT)': [43210, 43280, 43100, 43420, 43050, 43500]  # nilai medan total (nanotesla)
})

# 2. Ubah jadi grid untuk visualisasi kontur
pivot = data.pivot_table(index='Y (m)', columns='X (m)', values='Total_Field (nT)')  
# pivot_table: susun ulang DataFrame sehingga baris = Y, kolom = X, dan isi = nilai medan -> membentuk grid

X, Y = np.meshgrid(pivot.columns, pivot.index)  
# meshgrid: buat matriks koordinat X dan Y dari vektor kolom dan indeks (untuk fungsi plotting yang butuh grid 2D)

Z = pivot.values  # ambil array 2D nilai dari pivot untuk menjadi data ketinggian/level pada kontur

# 3. Plot kontur peta anomali magnetik
plt.figure(figsize=(6,5))  # buat figure baru dengan ukuran 6x5 inci

cont = plt.contourf(X, Y, Z, cmap='coolwarm', levels=15)  
# contourf: gambar kontur terisi; cmap mengatur palet warna; levels=15 menentukan jumlah level kontur

plt.colorbar(cont, label='Total Field (nT)')  # tambahkan colorbar dengan label satuan

plt.xlabel('X (m)')  # beri label sumbu X
plt.ylabel('Y (m)')  # beri label sumbu Y

plt.title('Peta Anomali Medan Magnetik')  # beri judul plot

plt.show()  # tampilkan plot di layar / notebook