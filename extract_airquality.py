import json
import os
import ssl
import time
import urllib.request
from datetime import datetime, timezone

try:
    import certifi
    SSL_CONTEXT = ssl.create_default_context(cafile=certifi.where())
except ImportError:
    SSL_CONTEXT = ssl.create_default_context()

BASE = os.path.dirname(os.path.abspath(__file__))
RAW_DIR = os.path.join(BASE, "data", "raw")
os.makedirs(RAW_DIR, exist_ok=True)

MAX_MB = 80
POLLUTANTS = "pm10,pm2_5,carbon_monoxide,nitrogen_dioxide,sulphur_dioxide,ozone"

CITIES = {
    "Delhi": (28.61, 77.21), "Mumbai": (19.08, 72.88), "Bangalore": (12.97, 77.59),
    "Hyderabad": (17.38, 78.48), "Chennai": (13.08, 80.27), "Kolkata": (22.57, 88.36),
    "Pune": (18.52, 73.86), "Ahmedabad": (23.02, 72.57), "Jaipur": (26.91, 75.79),
    "Lucknow": (26.85, 80.95), "Kanpur": (26.45, 80.35), "Nagpur": (21.15, 79.09),
    "Indore": (22.72, 75.86), "Bhopal": (23.26, 77.41), "Patna": (25.59, 85.14),
    "Vadodara": (22.31, 73.18), "Surat": (21.17, 72.83), "Visakhapatnam": (17.69, 83.22),
    "Coimbatore": (11.02, 76.96), "Kochi": (9.93, 76.27), "Thiruvananthapuram": (8.52, 76.94),
    "Chandigarh": (30.73, 76.78), "Amritsar": (31.63, 74.87), "Ludhiana": (30.90, 75.86),
    "Guwahati": (26.14, 91.74), "Bhubaneswar": (20.30, 85.82), "Ranchi": (23.34, 85.31),
    "Raipur": (21.25, 81.63), "Dehradun": (30.32, 78.03), "Tirupati": (13.63, 79.42),
    "Vijayawada": (16.51, 80.65), "Madurai": (9.93, 78.12), "Mysuru": (12.30, 76.64),
    "Varanasi": (25.32, 82.97), "Agra": (27.18, 78.02), "Meerut": (28.98, 77.71),
    "Ghaziabad": (28.67, 77.42), "Faridabad": (28.41, 77.31), "Gurugram": (28.46, 77.03),
    "Noida": (28.54, 77.39),
}


def fetch_json(url, retries=4, base_delay=2.0):
    last_err = None
    for attempt in range(1, retries + 1):
        try:
            req = urllib.request.Request(
                url,
                headers={"User-Agent": "india-airquality-pipeline/1.0"},
            )
            with urllib.request.urlopen(req, timeout=45, context=SSL_CONTEXT) as response:
                return json.loads(response.read().decode("utf-8"))
        except Exception as exc:
            last_err = exc
            if attempt == retries:
                break
            time.sleep(base_delay * attempt)
    raise last_err


total_bytes = 0
failed = []

for city, (lat, lon) in CITIES.items():
    if total_bytes / (1024 * 1024) > MAX_MB:
        print("Size limit reached, stopping.")
        break
    url = (
        "https://air-quality-api.open-meteo.com/v1/air-quality"
        f"?latitude={lat}&longitude={lon}"
        f"&hourly={POLLUTANTS}"
        "&past_days=92&forecast_days=1"
        "&timezone=Asia%2FKolkata"
    )
    try:
        data = fetch_json(url)
        data["city"] = city
        data["fetched_at"] = datetime.now(timezone.utc).isoformat()
        path = os.path.join(RAW_DIR, f"{city}.json")
        with open(path, "w") as f:
            json.dump(data, f)
        total_bytes += os.path.getsize(path)
        print(f"{city}: {len(data['hourly']['time'])} rows")
    except Exception as e:
        failed.append(city)
        print(f"{city}: FAILED ({e})")
    time.sleep(1.0)

print(f"Total size: {total_bytes / (1024 * 1024):.1f} MB")
if failed:
    print("Failed cities:", failed)