# server.py - License Server
from flask import Flask, request, jsonify
import sqlite3
import json
from datetime import datetime, timedelta

app = Flask(__name__)
DATABASE = "licenses.db"

def init_db():
    with sqlite3.connect(DATABASE) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS licenses (
                key TEXT PRIMARY KEY,
                expires TEXT NOT NULL,
                max_machines INTEGER DEFAULT 1,
                current_machines TEXT DEFAULT '[]'
            )
        """)
    print("✅ Database ready")

@app.route('/api/validate-license', methods=['POST'])
def validate_license():
    data = request.json
    license_key = data.get("license_key")
    machine_id = data.get("machine_id")

    if not license_key or not machine_id:
        return jsonify({"valid": False, "message": "Missing data"}), 400

    with sqlite3.connect(DATABASE) as conn:
        row = conn.execute(
            "SELECT expires, max_machines, current_machines FROM licenses WHERE key = ?", 
            (license_key,)
        ).fetchone()

    if not row:
        return jsonify({"valid": False, "message": "Invalid license key"}), 400

    expires_str, max_machines, current_machines_json = row
    expiry_date = datetime.fromisoformat(expires_str)
    now = datetime.now()

    if now > expiry_date:
        return jsonify({"valid": False, "message": "License expired"}), 400

    current_machines = json.loads(current_machines_json) if current_machines_json else []

    if machine_id in current_machines:
        return jsonify({"valid": True, "expires": expires_str}), 200

    if len(current_machines) >= max_machines:
        return jsonify({"valid": False, "message": "Max devices reached"}), 400

    # Register new machine
    current_machines.append(machine_id)
    with sqlite3.connect(DATABASE) as conn:
        conn.execute(
            "UPDATE licenses SET current_machines = ? WHERE key = ?",
            (json.dumps(current_machines), license_key)
        )

    return jsonify({"valid": True, "expires": expires_str}), 200

if __name__ == '__main__':
    init_db()
    app.run(host='0.0.0.0', port=5000)