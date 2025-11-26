from flask import Flask, request, jsonify, render_template, send_file
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime, timedelta
import pandas as pd
import io
import os
import random
import string
import requests

app = Flask(__name__)

# --- Telegram Configuration ---
# For demo purposes, we use placeholders. User should set these env vars or edit code.
TELEGRAM_BOT_TOKEN = os.environ.get('TELEGRAM_BOT_TOKEN', 'YOUR_BOT_TOKEN_HERE')
TELEGRAM_CHAT_ID = os.environ.get('TELEGRAM_CHAT_ID', 'YOUR_CHAT_ID_HERE')

# --- Database Configuration ---
basedir = os.path.abspath(os.path.dirname(__file__))
database_url = os.environ.get('DATABASE_URL')
if database_url:
    # Fix for Render/Heroku postgres:// deprecation
    if database_url.startswith("postgres://"):
        database_url = database_url.replace("postgres://", "postgresql://", 1)
    app.config['SQLALCHEMY_DATABASE_URI'] = database_url
else:
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(basedir, 'weather.db')

app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# --- Database Models ---

class Station(db.Model):
    id = db.Column(db.String(50), primary_key=True)
    name = db.Column(db.String(100))
    station_key = db.Column(db.String(50))
    location = db.Column(db.String(100), nullable=True)
    last_seen = db.Column(db.DateTime, default=datetime.utcnow)
    last_alert = db.Column(db.DateTime, nullable=True) # Track last alert time
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'station_key': self.station_key,
            'location': self.location,
            'last_seen': self.last_seen.isoformat() if self.last_seen else None
        }

class WeatherReading(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    station_id = db.Column(db.String(50), db.ForeignKey('station.id'), nullable=False)
    
    # Weather Data
    tempf = db.Column(db.Float)
    humidity = db.Column(db.Float)
    dewptf = db.Column(db.Float)
    windchillf = db.Column(db.Float)
    winddir = db.Column(db.Integer)
    windspeedmph = db.Column(db.Float)
    windgustmph = db.Column(db.Float)
    rainin = db.Column(db.Float)
    dailyrainin = db.Column(db.Float)
    baromin = db.Column(db.Float)
    solarradiation = db.Column(db.Float)
    UV = db.Column(db.Float)
    
    def to_dict(self):
        return {
            'timestamp': self.timestamp.isoformat(),
            'station_id': self.station_id,
            'tempf': self.tempf,
            'humidity': self.humidity,
            'windspeedmph': self.windspeedmph,
            'windgustmph': self.windgustmph,
            'winddir': self.winddir,
            'baromin': self.baromin,
            'rainin': self.rainin,
            'solarradiation': self.solarradiation,
            'UV': self.UV,
            'dewptf': self.dewptf,
            'windchillf': self.windchillf
        }

# Create tables
with app.app_context():
    db.create_all()

# --- Helpers ---

def generate_id():
    return 'ST-' + ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))

def generate_key():
    return ''.join(random.choices(string.ascii_lowercase + string.digits, k=8))

def send_telegram_alert(message):
    """Sends a message to the configured Telegram chat."""
    if TELEGRAM_BOT_TOKEN == 'YOUR_BOT_TOKEN_HERE':
        return # Not configured
    
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    payload = {
        "chat_id": TELEGRAM_CHAT_ID,
        "text": message,
        "parse_mode": "Markdown"
    }
    try:
        requests.post(url, json=payload, timeout=5)
    except Exception as e:
        print(f"Failed to send Telegram alert: {e}")

def check_and_alert(station, data):
    """Checks weather conditions and sends alerts if needed."""
    # Cooldown: Don't alert more than once every 30 minutes
    if station.last_alert and (datetime.utcnow() - station.last_alert) < timedelta(minutes=30):
        return

    alerts = []
    
    # 1. Rain Alert
    if data.rainin > 0.1:
        alerts.append(f"🌧️ *Rain Detected!* Rate: {data.rainin} in/hr")
        
    # 2. High Wind Alert
    if data.windgustmph > 20:
        alerts.append(f"💨 *High Wind Warning!* Gusts: {data.windgustmph} mph")
        
    # 3. Storm Alert (Low Pressure)
    if data.baromin < 29.5:
        alerts.append(f"⚠️ *Storm Warning!* Pressure dropped to {data.baromin} inHg")

    if alerts:
        full_msg = f"🚨 *Weather Alert for {station.name}*\n\n" + "\n".join(alerts)
        send_telegram_alert(full_msg)
        station.last_alert = datetime.utcnow()
        db.session.commit()

# --- Routes ---

@app.route('/')
def index():
    return render_template('index.html')

# --- Station Management APIs ---

@app.route('/api/stations', methods=['GET'])
def get_stations():
    stations = Station.query.order_by(Station.created_at.desc()).all()
    return jsonify([s.to_dict() for s in stations])

@app.route('/api/stations', methods=['POST'])
def create_station():
    # Generate unique ID and Key
    new_id = generate_id()
    while Station.query.get(new_id):
        new_id = generate_id()
    
    new_key = generate_key()
    
    station = Station(
        id=new_id,
        name=f"New Station ({new_id})",
        station_key=new_key
    )
    db.session.add(station)
    db.session.commit()
    return jsonify(station.to_dict())

@app.route('/api/stations/<station_id>', methods=['PUT'])
def update_station(station_id):
    station = Station.query.get(station_id)
    if not station:
        return jsonify({'error': 'Station not found'}), 404
    
    data = request.json
    if 'name' in data:
        station.name = data['name']
    
    db.session.commit()
    return jsonify(station.to_dict())

@app.route('/api/stations/<station_id>', methods=['DELETE'])
def delete_station(station_id):
    station = Station.query.get(station_id)
    if not station:
        return jsonify({'error': 'Station not found'}), 404
    
    db.session.delete(station)
    db.session.commit()
    return jsonify({'message': 'Station deleted'})

# --- Data Ingestion (Wunderground Protocol) ---

@app.route('/weatherstation/updateweatherstation.php', methods=['GET'])
def update_weather_station():
    try:
        s_id = request.args.get('ID')
        s_pass = request.args.get('PASSWORD')
        
        if not s_id or not s_pass:
            print("Missing ID or PASSWORD")
            return "error"

        station = Station.query.get(s_id)
        
        # Security Check
        if not station:
            print(f"Unknown station attempted to connect: {s_id}")
            return "error" # Station must be registered first
        
        if station.station_key != s_pass:
            print(f"Invalid password for station {s_id}")
            return "error" # Invalid key

        station.last_seen = datetime.utcnow()

        data = WeatherReading(
            station_id=s_id,
            tempf=float(request.args.get('tempf', 0)),
            humidity=float(request.args.get('humidity', 0)),
            dewptf=float(request.args.get('dewptf', 0)),
            windchillf=float(request.args.get('windchillf', 0)),
            winddir=int(request.args.get('winddir', 0)),
            windspeedmph=float(request.args.get('windspeedmph', 0)),
            windgustmph=float(request.args.get('windgustmph', 0)),
            rainin=float(request.args.get('rainin', 0)),
            dailyrainin=float(request.args.get('dailyrainin', 0)),
            baromin=float(request.args.get('baromin', 0)),
            solarradiation=float(request.args.get('solarradiation', 0)),
            UV=float(request.args.get('UV', 0))
        )
        
        dateutc = request.args.get('dateutc')
        if dateutc:
            try:
                data.timestamp = datetime.strptime(dateutc, '%Y-%m-%d %H:%M:%S')
            except:
                pass

        db.session.add(data)
        
        # Check for Alerts
        check_and_alert(station, data)
        
        db.session.commit()
        
        print(f"Received authenticated data for {s_id}")
        return "success"
    except Exception as e:
        print(f"Error receiving data: {e}")
        return "error"

# --- Data APIs ---

@app.route('/api/current')
def get_current_weather():
    station_id = request.args.get('station_id')
    query = WeatherReading.query
    
    if station_id:
        query = query.filter_by(station_id=station_id)
        
    reading = query.order_by(WeatherReading.timestamp.desc()).first()
    
    if reading:
        # Fetch station name to include in response
        station = Station.query.get(reading.station_id)
        resp = reading.to_dict()
        resp['station_name'] = station.name if station else reading.station_id
        return jsonify(resp)
    else:
        return jsonify({})

@app.route('/api/history')
def get_history():
    limit = request.args.get('limit', 24, type=int)
    station_id = request.args.get('station_id')
    
    query = WeatherReading.query
    if station_id:
        query = query.filter_by(station_id=station_id)
        
    readings = query.order_by(WeatherReading.timestamp.desc()).limit(limit).all()
    return jsonify([r.to_dict() for r in readings])

@app.route('/export/excel')
def export_excel():
    station_id = request.args.get('station_id')
    query = WeatherReading.query
    if station_id:
        query = query.filter_by(station_id=station_id)
        
    readings = query.order_by(WeatherReading.timestamp.desc()).all()
    
    # Convert to DataFrame
    data = []
    for r in readings:
        data.append({
            'Date/Time': r.timestamp,
            'Station ID': r.station_id,
            'Temperature (F)': r.tempf,
            'Humidity (%)': r.humidity,
            'Wind Speed (mph)': r.windspeedmph,
            'Wind Gust (mph)': r.windgustmph,
            'Wind Dir': r.winddir,
            'Pressure (inHg)': r.baromin,
            'Rain Rate (in/hr)': r.rainin,
            'Solar Rad (w/m2)': r.solarradiation,
            'UV Index': r.UV
        })
    
    df = pd.DataFrame(data)
    
    # Create Excel file in memory
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df.to_excel(writer, index=False, sheet_name='Weather Data')
    
    output.seek(0)
    
    filename = f'weather_data_{datetime.now().strftime("%Y%m%d")}'
    if station_id:
        filename += f'_{station_id}'
    filename += '.xlsx'

    return send_file(
        output,
        mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        as_attachment=True,
        download_name=filename
    )

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
