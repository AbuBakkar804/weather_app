import streamlit as st
import requests
from datetime import datetime

API_KEY = "32f5de34d0d5d639596ddaa3ea7fe8d8"  # Your OpenWeatherMap API Key

# ---------------------- Styling and Background ----------------------
def set_background():
    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Poppins:ital,wght@300;400;600&display=swap');

        html, body, [class*="css"] {
            font-family: 'Poppins', sans-serif;
            font-style: italic;
            color: #fffc65;
        }

        .stApp {
            background-image: url("https://i.ytimg.com/vi/GHqA2Ruhz1E/hq720.jpg");
            background-size: cover;
            background-position: center;
            background-repeat: no-repeat;
            background-attachment: fixed;
        }

        .custom-box {
            background-color: rgba(0, 0, 0, 0.6);
            padding: 30px;
            border-radius: 15px;
            margin-bottom: 25px;
            box-shadow: 0px 0px 15px rgba(255,255,255,0.3);
        }

        .weather-section {
            background-color: rgba(255, 255, 255, 0.1);
            padding: 25px;
            border-radius: 12px;
            margin-top: 20px;
            box-shadow: 0px 0px 10px rgba(255,255,255,0.2);
        }

        .stButton > button {
            background-color: #ffc789;
            color: black;
            font-weight: bold;
            border-radius: 10px;
            padding: 10px 20px;
            font-size: 16px;
            transition: 0.3s;
        }

        .stButton > button:hover {
            background-color: #21040C;
        }

        .stTextInput > div > input {
            background-color: #ffffffaa;
            
            color: #000;
            border-radius: 10px;
            padding: 10px;
        }

        .stMetric {
            margin-top: 20px;
        }
        </style>
        """,
        unsafe_allow_html=True
    )

# ---------------------- Weather API Call ----------------------
def get_weather(city):
    base_url = f"http://api.openweathermap.org/data/2.5/weather?q={city}&appid={API_KEY}&units=metric"
    response = requests.get(base_url)
    if response.status_code == 200:
        return response.json()
    else:
        return None

# ---------------------- Main App ----------------------
def main():
    st.set_page_config(page_title="Live Weather App", page_icon="⛅", layout="centered")
    set_background()

    # Title Section
    st.markdown('<div class="custom-box"><h1 style="color:#fff176;">☁ Live Weather Web App</h1><h4>Get real-time weather updates with beautiful design 🌎</h4></div>', unsafe_allow_html=True)

    # Input Section
    st.markdown('<div class="custom-box"><h3>🏙 Enter your city:</h3>', unsafe_allow_html=True)
    city = st.text_input("Type the name of your city")
    st.markdown('</div>', unsafe_allow_html=True)

    # Button and Weather Info Section
    if st.button("🌤 Show Weather"):
        if city:
            data = get_weather(city)
            if data:
                weather = data['weather'][0]
                temp = data['main']['temp']
                humidity = data['main']['humidity']
                wind_speed = data['wind']['speed']
                pressure = data['main']['pressure']
                feels_like = data['main']['feels_like']
                visibility = data.get('visibility', 'N/A')
                icon = weather['icon']
                description = weather['description']
                country = data['sys']['country']
                time = datetime.utcfromtimestamp(data['dt']).strftime('%Y-%m-%d %H:%M:%S')

                st.markdown('<div class="weather-section">', unsafe_allow_html=True)
                st.success(f"📍 Weather in *{city.title()}, {country}*")
                st.image(f"http://openweathermap.org/img/wn/{icon}@2x.png", width=100)
                st.metric("🌡 Temperature", f"{temp} °C", f"Feels like {feels_like} °C")
                st.metric("💧 Humidity", f"{humidity} %")
                st.metric("🌬 Wind Speed", f"{wind_speed} m/s")
                st.metric("🔵 Pressure", f"{pressure} hPa")
                st.metric("👀 Visibility", f"{visibility} m")
                st.info(f"🌈 Condition: *{description.title()}*")
                st.caption(f"🕒 Last updated: {time} UTC")
                st.markdown('</div>', unsafe_allow_html=True)
            else:
                st.error("❌ City not found. Please check the name.")
        else:
            st.warning("⚠ Please enter a city name.")

    # Footer
    st.markdown('<br><div class="custom-box"><h6>🌐 Powered by OpenWeatherMap API | Designed by Abu Bakkar</h6></div>', unsafe_allow_html=True)

if __name__ == "__main__":
    main()