import sqlite3
import pandas as pd

conn = sqlite3.connect ("geofisika.db")
cursor = conn.cursor()

query = """
SELECT s.nama_survey, s.lokasi, d.titik_x, d.titik_y, d.amplitudo, d.waktu_tiba
FROM Data_Seismik d
JOIN survey s ON d.id_survey = s.id_survey;
"""

df = pd.read_sql_query(query, conn)

conn.close()
df.head()
 