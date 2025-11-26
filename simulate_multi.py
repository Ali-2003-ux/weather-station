import requests
import time
import random
from datetime import datetime
import threading

SERVER_URL = "http://localhost:5000/weatherstation/updateweatherstation.php"

def simulate_station(station_id):
    print(f"Starting simulation for {station_id}...")
    while True:
        data = {
            "ID": station_id,
            "dateutc": datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S"),
            "tempf": round(random.uniform(60, 90), 1),
            "humidity": round(random.uniform(30, 80), 0),
            "dewptf": round(random.uniform(50, 70), 1),
            "windchillf": round(random.uniform(60, 90), 1),
            "winddir": random.randint(0, 360),
            "windspeedmph": round(random.uniform(0, 15), 1),
            "windgustmph": round(random.uniform(0, 25), 1),
            "rainin": round(random.uniform(0, 0.1), 2),
            "dailyrainin": round(random.uniform(0, 1.0), 2),
            "baromin": round(random.uniform(29.80, 30.20), 2),
            "solarradiation": round(random.uniform(0, 1000), 1),
            "UV": round(random.uniform(0, 10), 1),
            "action": "updateraw"
        }
        try:
            requests.get(SERVER_URL, params=data)
            print(f"[{station_id}] Data sent: Temp={data['tempf']}F")
        except Exception as e:
            print(f"[{station_id}] Error: {e}")
        time.sleep(5)

if __name__ == "__main__":
    t1 = threading.Thread(target=simulate_station, args=("ID_HOME",))
    t2 = threading.Thread(target=simulate_station, args=("ID_FARM",))
    t1.start()
    t2.start()
