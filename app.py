from flask import Flask, request, jsonify, render_template
import requests, json, os, time
from threading import Thread
import sqlite3
from db import get_connection, init_db   # Import dari db.py

app = Flask(__name__)

# ===============================
# KONFIG ANTARES
# ===============================
ANTARES_APP = "Smart-Poultry-01"
ANTARES_DEVICE_MONITOR = "poultry-monitor"
ANTARES_DEVICE_CONTROL = "poultry-control"
ANTARES_KEY = "f4954d2c29afbda7:0666017d7ed0211c"

STATUS_FILE = 'static/data/last_status.json'

# ===============================
# Fetch data dari Antares & simpan ke SQLite
# ===============================
def fetch_and_save():
    while True:
        try:
            url = f"https://platform.antares.id:8443/~/antares-cse/antares-id/{ANTARES_APP}/{ANTARES_DEVICE_MONITOR}/la"
            headers = {"X-M2M-Origin": ANTARES_KEY, "Accept": "application/json"}
            res = requests.get(url, headers=headers, timeout=10)
            
            if res.status_code != 200:
                print("HTTP error:", res.status_code, res.text)
                time.sleep(10)
                continue

            data = res.json()
            print("Raw data dari Antares:", json.dumps(data, indent=2))  # debug

            cin = data.get('m2m:cin', None)
            if not cin:
                print("Data kosong")
                time.sleep(10)
                continue

            # pastikan selalu list
            if isinstance(cin, dict):
                cin = [cin]

            # ambil data terakhir
            last_cin = cin[-1]
            con_str = last_cin.get('con', None)
            if not con_str:
                print("Field 'con' kosong")
                time.sleep(10)
                continue

            # kadang con_str double-encoded JSON
            try:
                con = json.loads(con_str)
            except Exception as e:
                print("Gagal decode con, mencoba sekali lagi:", e)
                con = json.loads(json.loads(con_str))  # jika double encode

            print("Sensor data:", con)  # debug

            temperature = float(con.get('temperature', 0))
            humidity = float(con.get('humidity', 0))
            ammonia = float(con.get('ammonia', 0))
            lux = float(con.get('lux', 0))

                        # Simpan ke SQLite
            conn = get_connection()
            cursor = conn.cursor()

            # Insert data baru
            cursor.execute(
                "INSERT INTO sensor_data (temperature, humidity, ammonia, lux) VALUES (?, ?, ?, ?)",
                (temperature, humidity, ammonia, lux)
            )

            # Hapus data lama, sisakan 10 terbaru
            cursor.execute("""
                DELETE FROM sensor_data
                WHERE id NOT IN (
                    SELECT id FROM (
                        SELECT id FROM sensor_data
                        ORDER BY id DESC
                        LIMIT 10
                    ) AS temp
                )
            """)

            conn.commit()
            cursor.close()
            conn.close()


            kontrol_auto(temperature, humidity, ammonia, lux)

        except Exception as e:
            print("Fetch error:", e)

        time.sleep(10)


# ===============================
# Kontrol auto lampu & blower
# ===============================
def kontrol_auto(temp, hum, ammonia, lux):
    try:
        if os.path.exists(STATUS_FILE):
            with open(STATUS_FILE, 'r') as f:
                status = json.load(f)
        else:
            status = {'lampu':0, 'blower':0}

        status['lampu'] = 1 if hum < 50 else 0
        status['blower'] = 1 if ammonia > 5 else 0
        if lux < 100:
            status['lampu'] = 1
        elif lux > 300:
            status['lampu'] = 0

        os.makedirs(os.path.dirname(STATUS_FILE), exist_ok=True)
        with open(STATUS_FILE, 'w') as f:
            json.dump(status, f, indent=4)

        url = f"https://platform.antares.id:8443/~/antares-cse/antares-id/{ANTARES_APP}/{ANTARES_DEVICE_CONTROL}/la"
        payload = {"m2m:cin": {"con": json.dumps(status)}}
        headers = {"X-M2M-Origin": ANTARES_KEY, "Content-Type": "application/json;ty=4"}
        requests.post(url, headers=headers, data=json.dumps(payload))
    except Exception as e:
        print("Kontrol auto error:", e)

# ===============================
# Endpoint dashboard & API
# ===============================
@app.route('/')
def index():
    return render_template('index.html')

@app.route('/sensor_data', methods=['GET'])
def get_sensor_data():
    try:
        conn = get_connection()
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM sensor_data ORDER BY created_at DESC LIMIT 10")
        rows = cursor.fetchall()
        cursor.close()
        conn.close()
        return jsonify([dict(r) for r in reversed(rows)])
    except Exception as e:
        return jsonify({"error": str(e)})

@app.route('/update_status', methods=['POST'])
def update_status():
    data = request.json
    if os.path.exists(STATUS_FILE):
        with open(STATUS_FILE, 'r') as f:
            last = json.load(f)
    else:
        last = {'lampu':0, 'blower':0}

    for key in data:
        last[key] = data[key]

    os.makedirs(os.path.dirname(STATUS_FILE), exist_ok=True)
    with open(STATUS_FILE, 'w') as f:
        json.dump(last, f, indent=4)

    url = f"https://platform.antares.id:8443/~/antares-cse/antares-id/{ANTARES_APP}/{ANTARES_DEVICE_CONTROL}/la"
    payload = {"m2m:cin": {"con": json.dumps(last)}}
    headers = {"X-M2M-Origin": ANTARES_KEY, "Content-Type": "application/json;ty=4"}
    try:
        res = requests.post(url, headers=headers, data=json.dumps(payload))
        antares_resp = res.text
    except Exception as e:
        antares_resp = str(e)

    return jsonify({'status': 'ok', 'sent_data': last, 'antares_response': antares_resp})

# ===============================
# Jalankan fetch otomatis di background thread
# ===============================
def start_fetch_thread():
    thread = Thread(target=fetch_and_save)
    thread.daemon = True
    thread.start()

if __name__ == '__main__':
    init_db()   # buat tabel dulu
    start_fetch_thread()
    app.run(debug=True)
