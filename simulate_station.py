import requests
import time
import random
from datetime import datetime

# Configuration
SERVER_URL = "http://localhost:5000/weatherstation/updateweatherstation.php"
STATION_ID = "TEST_STATION_001"
PASSWORD = "password"

def generate_fake_data():
    """Generates random weather data."""
    return {
        "ID": STATION_ID,
        "PASSWORD": PASSWORD,
        "dateutc": datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S"),
        "tempf": round(random.uniform(60, 90), 1),
        "humidity": round(random.uniform(30, 80), 0),
        "dewptf": round(random.uniform(50, 70), 1),
        "windchillf": round(random.uniform(60, 90), 1),
        "winddir": random.randint(0, 360),
        "windspeedmph": round(random.uniform(0, 15), 1),
        "windgustmph": round(random.uniform(0, 25), 1),
        "rainin": round(random.uniform(0, 0.5), 2),
        "dailyrainin": round(random.uniform(0, 1.0), 2),
        "baromin": round(random.uniform(29.80, 30.20), 2),
        "solarradiation": round(random.uniform(0, 1000), 1),
        "UV": round(random.uniform(0, 10), 1),
        "action": "updateraw" # Standard WU parameter
    }

def send_data():
    """Sends fake data to the server."""
    data = generate_fake_data()
    try:
        response = requests.get(SERVER_URL, params=data)
        if response.status_code == 200:
            print(f"[{datetime.now()}] Data sent successfully: Temp={data['tempf']}F")
        else:
            print(f"[{datetime.now()}] Failed to send data. Status: {response.status_code}")
    except Exception as e:
        print(f"[{datetime.now()}] Connection error: {e}")

if __name__ == "__main__":
    print(f"Starting simulation. Sending data to {SERVER_URL} every 5 seconds...")
    try:
        while True:
            send_data()
            time.sleep(5)
    except KeyboardInterrupt:
        print("\nSimulation stopped.")
