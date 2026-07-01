# Live Weather App

Interactive Streamlit weather app powered by OpenWeatherMap.

## What's new vs. the original

- **Security fix**: API key moved out of the source code into
  `st.secrets` — the old key was hardcoded and exposed. Regenerate it
  on OpenWeatherMap and never hardcode a new one.
- **Real city search**: uses the OpenWeatherMap Geocoding API instead
  of a hardcoded alternative-names dictionary, so it works for any
  place on Earth, not just a handful of Pakistani cities.
- **6-day forecast** with an interactive high/low temperature +
  rain-probability chart (Plotly), plus per-day cards.
- **Wind compass** — interactive polar chart showing live wind
  direction and speed.
- **Air Quality Index** tile (via the Air Pollution API).
- **Map** showing the searched location.
- **Sunrise/sunset and local day length**, computed in the place's
  own timezone.
- **Favorites list** — save cities and jump back to them with one
  click (kept in session, per user).
- **Dynamic theme** — background gradient and accent color shift
  based on current conditions (clear, rain, snow, storm, fog...).
- **Metric/Imperial toggle**.
- Responses are cached for 10 minutes (`st.cache_data`) so repeated
  clicks don't burn through your API quota.

## Setup

1. Install dependencies:
   ```
   pip install -r requirements.txt
   ```
2. Get a free API key at https://home.openweathermap.org/api_keys
3. Copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml`
   and paste your key in. This file is already in `.gitignore` — do
   not remove it from there.
4. Run locally:
   ```
   streamlit run weather_app.py
   ```

## Deploying to Streamlit Community Cloud

1. Push this folder to a GitHub repo — **make sure
   `.streamlit/secrets.toml` is not included** (check `.gitignore`).
2. On https://share.streamlit.io, create a new app pointing at
   `weather_app.py`.
3. In the app's **Settings → Secrets**, paste:
   ```
   OWM_API_KEY = "your_real_key"
   ```
4. Deploy.

## Note on API tiers

Current weather, 5-day/3-hour forecast, geocoding, and air pollution
are all on OpenWeatherMap's free tier. UV index / minute-level data
require the paid One Call 3.0 subscription and aren't used here.
