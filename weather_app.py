"""
Live Weather App — advanced edition
Built on Streamlit + OpenWeatherMap.

Run locally:
    pip install -r requirements.txt
    streamlit run weather_app.py

Before running, add your API key to .streamlit/secrets.toml (see
.streamlit/secrets.toml.example) — NEVER hardcode it in this file or
commit a real key to GitHub.
"""

import math
from datetime import datetime, timedelta
from collections import defaultdict

import requests
import streamlit as st
import plotly.graph_objects as go

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------

st.set_page_config(
    page_title="Live Weather App",
    page_icon="⛅",
    layout="wide",
    initial_sidebar_state="expanded",
)

API_KEY = st.secrets.get("OWM_API_KEY", "")

GEO_URL = "https://api.openweathermap.org/geo/1.0/direct"
NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"
CURRENT_URL = "https://api.openweathermap.org/data/2.5/weather"
FORECAST_URL = "https://api.openweathermap.org/data/2.5/forecast"
AIR_URL = "https://api.openweathermap.org/data/2.5/air_pollution"
ICON_URL = "https://openweathermap.org/img/wn/{icon}@2x.png"

CONDITION_THEMES = {
    "Clear": {"gradient": "linear-gradient(160deg,#2b6ea8,#7fc3ec)", "accent": "#ffd166"},
    "Clouds": {"gradient": "linear-gradient(160deg,#57606f,#a4b0be)", "accent": "#dfe4ea"},
    "Rain": {"gradient": "linear-gradient(160deg,#243447,#4b6584)", "accent": "#70a1ff"},
    "Drizzle": {"gradient": "linear-gradient(160deg,#2f3640,#57606f)", "accent": "#7bed9f"},
    "Thunderstorm": {"gradient": "linear-gradient(160deg,#1e1e2f,#3d3d5c)", "accent": "#ffa502"},
    "Snow": {"gradient": "linear-gradient(160deg,#465c6e,#c9d6df)", "accent": "#f1f2f6"},
    "Mist": {"gradient": "linear-gradient(160deg,#485460,#808e9b)", "accent": "#d2dae2"},
    "Fog": {"gradient": "linear-gradient(160deg,#485460,#808e9b)", "accent": "#d2dae2"},
    "Haze": {"gradient": "linear-gradient(160deg,#57606f,#a4b0be)", "accent": "#eccc68"},
    "default": {"gradient": "linear-gradient(160deg,#2b2b52,#0f3460)", "accent": "#ffd166"},
}

AQI_LABELS = {
    1: ("Good", "#2ecc71"),
    2: ("Fair", "#a3cf3c"),
    3: ("Moderate", "#f1c40f"),
    4: ("Poor", "#e67e22"),
    5: ("Very Poor", "#e74c3c"),
}

COMPASS_POINTS = [
    "N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE",
    "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW",
]


# ---------------------------------------------------------------------------
# Styling
# ---------------------------------------------------------------------------

def inject_theme(condition: str):
    theme = CONDITION_THEMES.get(condition, CONDITION_THEMES["default"])
    st.markdown(
        f"""
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Poppins:wght@300;400;600;700&display=swap');

        html, body, [class*="css"] {{
            font-family: 'Poppins', sans-serif;
        }}

        .stApp {{
            background: {theme['gradient']};
            background-attachment: fixed;
        }}

        [data-testid="stSidebar"] {{
            background: #10182b;
            border-right: 1px solid rgba(255,255,255,0.08);
        }}

        [data-testid="stSidebar"] * {{
            color: #f1f2f6 !important;
        }}

        [data-testid="stSidebar"] .stCaption, [data-testid="stSidebar"] small {{
            color: #b2bec3 !important;
        }}

        [data-testid="stSidebar"] input {{
            background-color: #ffffff !important;
            color: #000000 !important;
        }}

        [data-testid="stSidebar"] [data-baseweb="select"] * {{
            color: #000000 !important;
        }}

        .glass-card {{
            background: rgba(0, 0, 0, 0.35);
            backdrop-filter: blur(10px);
            padding: 24px;
            border-radius: 16px;
            margin-bottom: 20px;
            border: 1px solid rgba(255, 255, 255, 0.15);
            box-shadow: 0 8px 32px rgba(0, 0, 0, 0.25);
        }}

        h1, h2, h3, h4, h5, h6, p, span, label, div {{
            color: #ffffff;
        }}

        h1, h2, h3 {{
            color: {theme['accent']} !important;
            text-shadow: 1px 1px 3px rgba(0,0,0,0.5);
        }}

        [data-testid="stSidebar"] h1, [data-testid="stSidebar"] h2 {{
            color: {theme['accent']} !important;
        }}

        .stButton > button {{
            background-color: {theme['accent']};
            color: #000000;
            font-weight: 600;
            border-radius: 10px;
            padding: 8px 20px;
            border: none;
            transition: 0.2s;
        }}

        .stButton > button:hover {{
            filter: brightness(1.1);
            transform: translateY(-1px);
        }}

        .metric-tile {{
            background: rgba(255,255,255,0.08);
            border-radius: 12px;
            padding: 14px 16px;
            text-align: center;
        }}

        .metric-tile .value {{
            font-size: 1.5rem;
            font-weight: 700;
        }}

        .metric-tile .label {{
            font-size: 0.8rem;
            opacity: 0.8;
        }}

        .compass {{
            display: flex;
            align-items: center;
            justify-content: center;
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


# ---------------------------------------------------------------------------
# API calls (cached so repeated interactions don't burn quota)
# ---------------------------------------------------------------------------

@st.cache_data(ttl=600, show_spinner=False)
def geocode_city(query: str, limit: int = 8):
    """Find places matching the query. Tries OpenWeatherMap's geocoder
    first; if it comes back empty (common for small villages/hamlets),
    falls back to OpenStreetMap's Nominatim, which has much deeper
    worldwide coverage of small places."""
    if not query:
        return []

    try:
        resp = requests.get(
            GEO_URL, params={"q": query, "limit": limit, "appid": API_KEY}, timeout=10
        )
        resp.raise_for_status()
        results = resp.json()
    except requests.exceptions.RequestException:
        results = []

    if results:
        return results

    try:
        resp = requests.get(
            NOMINATIM_URL,
            params={
                "q": query,
                "format": "jsonv2",
                "addressdetails": 1,
                "limit": limit,
            },
            headers={"User-Agent": "LiveWeatherApp/1.0 (streamlit weather app)"},
            timeout=10,
        )
        resp.raise_for_status()
        osm_results = resp.json()
    except requests.exceptions.RequestException:
        return []

    normalized = []
    for item in osm_results:
        address = item.get("address", {})
        name = (
            address.get("neighbourhood")
            or address.get("suburb")
            or address.get("quarter")
            or address.get("residential")
            or address.get("village")
            or address.get("town")
            or address.get("city_district")
            or address.get("city")
            or address.get("municipality")
            or address.get("hamlet")
            or address.get("county")
            or item.get("display_name", "").split(",")[0]
        )
        normalized.append(
            {
                "name": name,
                "state": address.get("state", ""),
                "country": address.get("country_code", "").upper(),
                "lat": float(item["lat"]),
                "lon": float(item["lon"]),
            }
        )
    return normalized


@st.cache_data(ttl=600, show_spinner=False)
def get_current_weather(lat: float, lon: float, units: str):
    resp = requests.get(
        CURRENT_URL,
        params={"lat": lat, "lon": lon, "appid": API_KEY, "units": units},
        timeout=10,
    )
    resp.raise_for_status()
    return resp.json()


@st.cache_data(ttl=600, show_spinner=False)
def get_forecast(lat: float, lon: float, units: str):
    resp = requests.get(
        FORECAST_URL,
        params={"lat": lat, "lon": lon, "appid": API_KEY, "units": units},
        timeout=10,
    )
    resp.raise_for_status()
    return resp.json()


@st.cache_data(ttl=600, show_spinner=False)
def get_air_quality(lat: float, lon: float):
    resp = requests.get(
        AIR_URL, params={"lat": lat, "lon": lon, "appid": API_KEY}, timeout=10
    )
    resp.raise_for_status()
    return resp.json()


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def deg_to_compass(deg: float) -> str:
    idx = round(deg / 22.5) % 16
    return COMPASS_POINTS[idx]


def unit_labels(units: str):
    if units == "imperial":
        return "°F", "mph"
    return "°C", "m/s"


def daily_summary_from_forecast(forecast_json):
    """Collapse OpenWeatherMap's 3-hour forecast list into one row per day."""
    buckets = defaultdict(list)
    for entry in forecast_json.get("list", []):
        day = datetime.utcfromtimestamp(entry["dt"]).strftime("%Y-%m-%d")
        buckets[day].append(entry)

    days = []
    for day, entries in list(buckets.items())[:6]:
        temps = [e["main"]["temp"] for e in entries]
        pops = [e.get("pop", 0) for e in entries]
        # pick the entry closest to midday as representative for the icon/description
        midday = min(
            entries,
            key=lambda e: abs(datetime.utcfromtimestamp(e["dt"]).hour - 13),
        )
        days.append(
            {
                "date": day,
                "label": datetime.strptime(day, "%Y-%m-%d").strftime("%a %d %b"),
                "temp_min": min(temps),
                "temp_max": max(temps),
                "pop": max(pops) * 100,
                "icon": midday["weather"][0]["icon"],
                "description": midday["weather"][0]["description"].title(),
            }
        )
    return days


def render_metric_tile(col, label, value):
    col.markdown(
        f"""
        <div class="metric-tile">
            <div class="value">{value}</div>
            <div class="label">{label}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_wind_compass(deg: float, speed: float, speed_unit: str):
    fig = go.Figure()
    fig.add_trace(
        go.Scatterpolar(
            r=[0, 1],
            theta=[deg, deg],
            mode="lines+markers",
            line=dict(color="#ffd166", width=4),
            marker=dict(size=[0, 14], symbol="arrow", angleref="previous"),
            showlegend=False,
        )
    )
    fig.update_layout(
        polar=dict(
            radialaxis=dict(visible=False, range=[0, 1]),
            angularaxis=dict(
                direction="clockwise",
                rotation=90,
                tickmode="array",
                tickvals=[0, 45, 90, 135, 180, 225, 270, 315],
                ticktext=["N", "NE", "E", "SE", "S", "SW", "W", "NW"],
                gridcolor="rgba(255,255,255,0.2)",
            ),
            bgcolor="rgba(0,0,0,0)",
        ),
        paper_bgcolor="rgba(0,0,0,0)",
        font=dict(color="white"),
        margin=dict(l=20, r=20, t=20, b=20),
        height=260,
        annotations=[
            dict(
                text=f"{speed} {speed_unit}<br>{deg_to_compass(deg)}",
                showarrow=False,
                x=0.5,
                y=0.5,
                font=dict(size=16, color="white"),
            )
        ],
    )
    return fig


def render_forecast_chart(days, temp_unit):
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=[d["label"] for d in days],
            y=[d["temp_max"] for d in days],
            name=f"High ({temp_unit})",
            mode="lines+markers",
            line=dict(color="#ff7675", width=3),
        )
    )
    fig.add_trace(
        go.Scatter(
            x=[d["label"] for d in days],
            y=[d["temp_min"] for d in days],
            name=f"Low ({temp_unit})",
            mode="lines+markers",
            line=dict(color="#74b9ff", width=3),
            fill="tonexty",
            fillcolor="rgba(255,255,255,0.08)",
        )
    )
    fig.add_trace(
        go.Bar(
            x=[d["label"] for d in days],
            y=[d["pop"] for d in days],
            name="Rain chance (%)",
            yaxis="y2",
            marker=dict(color="rgba(116,185,255,0.35)"),
        )
    )
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="white"),
        legend=dict(orientation="h", y=1.15),
        yaxis=dict(title=f"Temp ({temp_unit})", gridcolor="rgba(255,255,255,0.1)"),
        yaxis2=dict(
            title="Rain chance (%)", overlaying="y", side="right", range=[0, 100],
            showgrid=False,
        ),
        margin=dict(l=10, r=10, t=40, b=10),
        height=340,
    )
    return fig


# ---------------------------------------------------------------------------
# Session state
# ---------------------------------------------------------------------------

if "favorites" not in st.session_state:
    st.session_state.favorites = []
if "selected_place" not in st.session_state:
    st.session_state.selected_place = None


# ---------------------------------------------------------------------------
# Sidebar — search, units, favorites
# ---------------------------------------------------------------------------

with st.sidebar:
    st.markdown("## ⛅ Live Weather App")
    st.caption("Search any city on Earth for real-time, interactive weather.")

    units = st.radio("Units", ["Metric (°C)", "Imperial (°F)"], horizontal=True)
    units_param = "imperial" if "Imperial" in units else "metric"
    temp_unit, speed_unit = unit_labels(units_param)

    st.divider()
    query = st.text_input("Search city", placeholder="e.g. Islamabad, Tokyo, London")

    if query and API_KEY:
        matches = geocode_city(query)
        if matches:
            options = {
                f"{m['name']}, {m.get('state', '')} {m['country']}".replace("  ", " "): m
                for m in matches
            }
            picked = st.selectbox("Matches", list(options.keys()))
            if st.button("🌤 Show weather", type="primary", use_container_width=True):
                st.session_state.selected_place = options[picked]
        else:
            st.warning(
                "No matches found in either geocoder. Try a different "
                "spelling, or add the country/region, e.g. 'Daggar, Buner, PK'."
            )

    if st.session_state.selected_place:
        if st.button("⭐ Add to favorites", use_container_width=True):
            place = st.session_state.selected_place
            key = (place["name"], place["country"])
            if key not in [(f["name"], f["country"]) for f in st.session_state.favorites]:
                st.session_state.favorites.append(place)

    if st.session_state.favorites:
        st.divider()
        st.markdown("### ⭐ Favorites")
        for fav in st.session_state.favorites:
            if st.button(f"{fav['name']}, {fav['country']}", key=f"fav-{fav['name']}-{fav['lat']}"):
                st.session_state.selected_place = fav

    if not API_KEY:
        st.divider()
        st.error(
            "No API key found. Add OWM_API_KEY to .streamlit/secrets.toml "
            "(see the .example file) — never hardcode it in the script."
        )


# ---------------------------------------------------------------------------
# Main content
# ---------------------------------------------------------------------------

place = st.session_state.selected_place

if not place:
    inject_theme("default")
    st.markdown(
        """
        <div class="glass-card" style="text-align:center;">
            <h1>⛅ Live Weather App</h1>
            <h4>Search any place on Earth in the sidebar to get started 🌎</h4>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.stop()

if not API_KEY:
    st.stop()

try:
    current = get_current_weather(place["lat"], place["lon"], units_param)
    forecast = get_forecast(place["lat"], place["lon"], units_param)
    air = get_air_quality(place["lat"], place["lon"])
except requests.exceptions.RequestException as e:
    st.error(f"Couldn't reach the weather service: {e}")
    st.stop()

condition_main = current["weather"][0]["main"]
inject_theme(condition_main)

# --- Header / current conditions -------------------------------------------------
st.markdown('<div class="glass-card">', unsafe_allow_html=True)
col_icon, col_main, col_extra = st.columns([1, 2, 2])

with col_icon:
    st.image(ICON_URL.format(icon=current["weather"][0]["icon"]), width=120)

with col_main:
    country_code = current.get("sys", {}).get("country") or place.get("country", "")
    st.markdown(f"## 📍 {place['name']}, {country_code}")
    st.markdown(f"### {current['main']['temp']:.1f}{temp_unit}")
    st.markdown(f"**{current['weather'][0]['description'].title()}** · feels like {current['main']['feels_like']:.1f}{temp_unit}")

with col_extra:
    sys_data = current.get("sys", {})
    local_now = datetime.utcfromtimestamp(current["dt"] + current["timezone"])
    st.markdown(f"🕒 Local time: **{local_now.strftime('%H:%M')}**")

    if "sunrise" in sys_data and "sunset" in sys_data:
        sunrise = datetime.utcfromtimestamp(sys_data["sunrise"] + current["timezone"])
        sunset = datetime.utcfromtimestamp(sys_data["sunset"] + current["timezone"])
        st.markdown(f"🌅 Sunrise: **{sunrise.strftime('%H:%M')}**  ·  🌇 Sunset: **{sunset.strftime('%H:%M')}**")
        day_length = sunset - sunrise
        st.markdown(f"☀️ Day length: **{day_length.seconds // 3600}h {(day_length.seconds % 3600) // 60}m**")
    else:
        st.markdown("🌅 Sunrise/sunset data isn't available for this location.")

st.markdown("</div>", unsafe_allow_html=True)

# --- Metric tiles -----------------------------------------------------------------
st.markdown('<div class="glass-card">', unsafe_allow_html=True)
tiles = st.columns(5)
render_metric_tile(tiles[0], "Humidity", f"{current['main']['humidity']}%")
render_metric_tile(tiles[1], "Pressure", f"{current['main']['pressure']} hPa")
render_metric_tile(tiles[2], "Visibility", f"{current.get('visibility', 0) / 1000:.1f} km")
render_metric_tile(tiles[3], "Wind", f"{current['wind']['speed']} {speed_unit}")
aqi_val = air["list"][0]["main"]["aqi"] if air.get("list") else None
aqi_label, aqi_color = AQI_LABELS.get(aqi_val, ("N/A", "#ffffff"))
render_metric_tile(tiles[4], "Air Quality", aqi_label)
st.markdown("</div>", unsafe_allow_html=True)

# --- Wind compass + map ------------------------------------------------------------
col_wind, col_map = st.columns([1, 2])
with col_wind:
    st.markdown('<div class="glass-card">', unsafe_allow_html=True)
    st.markdown("#### 🧭 Wind direction")
    st.plotly_chart(
        render_wind_compass(current["wind"].get("deg", 0), current["wind"]["speed"], speed_unit),
        use_container_width=True,
        config={"displayModeBar": False},
    )
    st.markdown("</div>", unsafe_allow_html=True)

with col_map:
    st.markdown('<div class="glass-card">', unsafe_allow_html=True)
    st.markdown("#### 🗺️ Location")
    st.map({"lat": [place["lat"]], "lon": [place["lon"]]}, zoom=8)
    st.markdown("</div>", unsafe_allow_html=True)

# --- 6-day forecast -----------------------------------------------------------------
days = daily_summary_from_forecast(forecast)

st.markdown('<div class="glass-card">', unsafe_allow_html=True)
st.markdown("#### 📅 6-day outlook")
st.plotly_chart(render_forecast_chart(days, temp_unit), use_container_width=True, config={"displayModeBar": False})

forecast_cols = st.columns(len(days))
for col, day in zip(forecast_cols, days):
    with col:
        st.markdown(f"**{day['label']}**")
        st.image(ICON_URL.format(icon=day["icon"]), width=60)
        st.markdown(f"{day['temp_max']:.0f}{temp_unit} / {day['temp_min']:.0f}{temp_unit}")
        st.caption(f"💧 {day['pop']:.0f}%")
st.markdown("</div>", unsafe_allow_html=True)

st.caption("🌐 Powered by OpenWeatherMap API | Designed by Abu Bakkar")