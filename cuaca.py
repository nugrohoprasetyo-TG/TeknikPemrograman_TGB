# cuaca.py
import os
from datetime import datetime, timedelta
import streamlit as st
import requests
import pandas as pd

# ========== CONFIG ==========
API_KEY = os.getenv("WEATHER_API_KEY") or "549911d3a6e7599cdc30e240d375e356"

st.set_page_config(page_title="Weather App", layout="centered")
st.title("🌤️ Weather App")
st.caption("Current weather + prediction. Pilih mode 'Hourly' atau 'Daily' lalu sesuaikan jumlah entri.")

# ========== HELPERS ==========
@st.cache_data(ttl=300)
def fetch_current(city_name: str):
    url = "https://api.openweathermap.org/data/2.5/weather"
    params = {"q": city_name, "appid": API_KEY, "units": "metric", "lang": "en"}
    r = requests.get(url, params=params, timeout=10)
    if r.status_code != 200:
        return None
    return r.json()

@st.cache_data(ttl=300)
def fetch_forecast(lat: float, lon: float):
    url = "https://api.openweathermap.org/data/2.5/forecast"
    params = {"lat": lat, "lon": lon, "appid": API_KEY, "units": "metric", "lang": "en"}
    r = requests.get(url, params=params, timeout=10)
    if r.status_code != 200:
        return None
    return r.json()

def to_local_datetime(dt_utc: int, tz_offset: int = 0):
    """Convert unix timestamp (seconds) to local datetime using tz offset (seconds)."""
    return datetime.utcfromtimestamp(dt_utc) + timedelta(seconds=tz_offset)

def build_forecast_dataframe(forecast_json):
    """Return DataFrame with columns: dt, date, datetime, temp, humidity, wind, desc, icon"""
    tz_offset = forecast_json.get("city", {}).get("timezone", 0)
    rows = []
    for entry in forecast_json.get("list", []):
        dt_utc = entry["dt"]
        dt_local = to_local_datetime(dt_utc, tz_offset)
        rows.append({
            "dt": dt_utc,
            "datetime": dt_local,
            "date": dt_local.date(),
            "temp": entry["main"]["temp"],
            "humidity": entry["main"]["humidity"],
            "wind": entry["wind"].get("speed", None),
            "desc": entry["weather"][0]["description"].capitalize(),
            "icon": entry["weather"][0]["icon"]
        })
    df = pd.DataFrame(rows)
    return df

# ========== UI: INPUT ==========
city = st.text_input("🔍 Search City..", placeholder="Masukkan nama kota...")

mode = st.radio("Mode prediksi:", options=["Hourly", "Daily"], index=0, horizontal=True)

# slider configuration depends on mode
if mode == "Hourly":
    # OpenWeather forecast provides up to 40 entries (5 days * 8)
    n_entries = st.slider("Jumlah entri prediksi (hourly, tiap 3 jam):", min_value=1, max_value=40, value=8)
else:
    n_days = st.slider("Jumlah hari untuk ringkasan harian:", min_value=1, max_value=5, value=3)

if st.button("Search"):
    if not city or city.strip() == "":
        st.warning("Silakan masukkan nama kota terlebih dahulu.")
        st.stop()

    curr = fetch_current(city.strip())
    if curr is None or curr.get("cod") != 200:
        st.error("⚠️ Kota tidak ditemukan atau API error. Cek ejaan atau API key.")
        st.stop()

    # parse current
    desc = curr["weather"][0]["description"].capitalize()
    icon = curr["weather"][0]["icon"]
    temp = curr["main"]["temp"]
    pressure = curr["main"]["pressure"]
    humidity = curr["main"]["humidity"]
    windspeed = curr["wind"].get("speed", 0)
    lat = curr["coord"]["lat"]
    lon = curr["coord"]["lon"]

    # display current
    st.markdown("---")
    st.subheader(f"📍 Cuaca di **{city.strip().title()}**")
    st.caption(f"Koordinat: {lat:.4f}°, {lon:.4f}°")

    c1, c2, c3, c4, c5, c6 = st.columns([1.6, 1, 1, 1, 1, 1])
    with c1:
        st.markdown("**Weather**")
        st.write(desc)
    with c2:
        st.markdown("**Icon**")
        st.image(f"https://openweathermap.org/img/wn/{icon}@2x.png", width=64)
    with c3:
        st.markdown("**Temp (°C)**")
        st.metric(label="", value=f"{temp:.1f}")
    with c4:
        st.markdown("**Pressure (hPa)**")
        st.metric(label="", value=f"{pressure}")
    with c5:
        st.markdown("**Humidity (%)**")
        st.metric(label="", value=f"{humidity}")
    with c6:
        st.markdown("**Wind (m/s)**")
        st.metric(label="", value=f"{windspeed}")

    # ========== FORECAST ==========
    st.markdown("---")
    st.subheader("🔮 Weather Prediction")

    forecast_json = fetch_forecast(lat, lon)
    if not forecast_json or "list" not in forecast_json:
        st.info("Prediksi tidak tersedia.")
        st.stop()

    df = build_forecast_dataframe(forecast_json)

    if mode == "Hourly":
        # take first n_entries rows
        df_hour = df.head(n_entries).copy()
        df_hour_plot = df_hour.set_index("datetime")[["temp"]]

        st.markdown(f"### Hourly forecast — next {len(df_hour)} entries (interval 3 jam)")
        # chart
        st.line_chart(df_hour_plot)

        # show table with icon/desc and values
        for _, row in df_hour.iterrows():
            col_t, col_i, col_d, col_temp, col_h, col_w = st.columns([1.2, 0.8, 2, 1, 1, 1])
            with col_t:
                st.markdown(f"**{row['datetime'].strftime('%Y-%m-%d %H:%M')}**")
            with col_i:
                st.image(f"https://openweathermap.org/img/wn/{row['icon']}@2x.png", width=48)
            with col_d:
                st.write(row["desc"])
            with col_temp:
                st.markdown("Temp")
                st.write(f"{row['temp']:.1f} °C")
            with col_h:
                st.markdown("Hum")
                st.write(f"{row['humidity']} %")
            with col_w:
                st.markdown("Wind")
                st.write(f"{row['wind']} m/s")

    else:  # Daily mode: aggregate by date (min/max/mean)
        # group by date
        agg = df.groupby("date").agg(
            min_temp=("temp", "min"),
            max_temp=("temp", "max"),
            mean_temp=("temp", "mean"),
            mean_hum=("humidity", "mean"),
            mean_wind=("wind", "mean")
        ).reset_index()

        # choose representative icon/desc for each day (most frequent)
        rep = df.groupby("date").agg({
            "icon": lambda x: x.mode().iloc[0] if not x.mode().empty else x.iloc[0],
            "desc": lambda x: x.mode().iloc[0] if not x.mode().empty else x.iloc[0]
        }).reset_index()

        daily = pd.merge(agg, rep, on="date")
        daily["date_str"] = daily["date"].astype(str)

        # limit to requested days
        daily = daily.head(n_days)

        # plot mean temp + min/max
        df_plot = daily.set_index("date_str")[["mean_temp", "min_temp", "max_temp"]]
        st.markdown(f"### Daily summary — next {len(daily)} day(s)")
        st.line_chart(df_plot)

        # show daily cards
        for _, row in daily.iterrows():
            col_date, col_icon, col_desc, col_min, col_max, col_mean = st.columns([1.2, 0.6, 2, 1, 1, 1])
            with col_date:
                st.markdown(f"**{row['date_str']}**")
            with col_icon:
                st.image(f"https://openweathermap.org/img/wn/{row['icon']}@2x.png", width=48)
            with col_desc:
                st.write(row["desc"])
            with col_min:
                st.markdown("Min")
                st.write(f"{row['min_temp']:.1f} °C")
            with col_max:
                st.markdown("Max")
                st.write(f"{row['max_temp']:.1f} °C")
            with col_mean:
                st.markdown("Mean")
                st.write(f"{row['mean_temp']:.1f} °C")

    st.caption("Sumber data: OpenWeatherMap (forecast 5 hari / 3 jam).")
    st.markdown("---")
    st.caption("Catatan: Gunakan API key sendiri di variabel WEATHER_API_KEY atau environment variable. Jangan commit API key ke repo publik.")
