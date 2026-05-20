"""
Flask Sunucusu - Elektrikli Araç Şarj İstasyonu Dashboard
AC/DC şarj üniteleri, kuyruktan vazgeçme, saatlik yoğunluk,
rezervasyon sistemi ile SSE gerçek zamanlı veri akışı.
"""

from flask import Flask, render_template, request, jsonify, Response
import threading
import json
import time
from simulation import ChargingStation, run_optimization

app = Flask(__name__)

station: ChargingStation = None
sim_thread: threading.Thread = None


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/start", methods=["POST"])
def start_simulation():
    global station, sim_thread
    if station and station.running:
        station.stop()
        if sim_thread:
            sim_thread.join(timeout=3)

    params = request.get_json() or {}
    station = ChargingStation(
        num_ac=int(params.get("num_ac", 2)),
        num_dc=int(params.get("num_dc", 3)),
        ac_power_kw=float(params.get("ac_power_kw", 22)),
        dc_power_kw=float(params.get("dc_power_kw", 150)),
        arrival_interval=float(params.get("arrival_interval", 5)),
        sim_duration_hours=float(params.get("sim_duration_hours", 8)),
        speed_multiplier=float(params.get("speed_multiplier", 5)),
        start_hour=int(params.get("start_hour", 6)),
    )
    sim_thread = threading.Thread(target=station.run_simulation, daemon=True)
    sim_thread.start()
    return jsonify({"status": "started"})


@app.route("/api/stop", methods=["POST"])
def stop_simulation():
    global station
    if station:
        station.stop()
        return jsonify({"status": "stopped"})
    return jsonify({"status": "not_running"})


@app.route("/api/pause", methods=["POST"])
def pause_simulation():
    global station
    if station:
        station.pause()
        return jsonify({"status": "paused" if station.paused else "resumed"})
    return jsonify({"status": "not_running"})


@app.route("/api/speed", methods=["POST"])
def set_speed():
    global station
    if station:
        data = request.get_json() or {}
        station.speed_multiplier = float(data.get("speed", 5))
        return jsonify({"speed": station.speed_multiplier})
    return jsonify({"status": "not_running"})


@app.route("/api/reservation", methods=["POST"])
def add_reservation():
    global station
    if station and station.running:
        data = request.get_json() or {}
        res = station.add_reservation(
            vehicle_type=data.get("vehicle_type", "Sedan"),
            charger_type=data.get("charger_type", "DC"),
            time_offset=float(data.get("time_offset", 30)),
        )
        return jsonify({"status": "ok", "reservation": res})
    return jsonify({"status": "not_running"})


@app.route("/api/stream")
def stream():
    def generate():
        last_idx = 0
        while True:
            if station and (station.running or station.env):
                snapshot = station.get_snapshot()
                new_events = station.get_events_since(last_idx)
                last_idx += len(new_events)
                data = {"snapshot": snapshot, "events": new_events,
                        "finished": not station.running and station.env is not None}
                yield f"data: {json.dumps(data, default=str)}\n\n"
            else:
                yield f"data: {json.dumps({'snapshot': None, 'events': []})}\n\n"
            time.sleep(0.3)
    return Response(generate(), mimetype="text/event-stream",
                    headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


@app.route("/api/optimize", methods=["POST"])
def optimize():
    params = request.get_json() or {}
    result = run_optimization(
        num_chargers_range=(1, int(params.get("max_dc_chargers", 10))),
        dc_power_kw=float(params.get("dc_power_kw", 150)),
        ac_power_kw=float(params.get("ac_power_kw", 22)),
        num_ac=int(params.get("num_ac", 2)),
        arrival_interval=float(params.get("arrival_interval", 5)),
        sim_duration_hours=float(params.get("sim_duration_hours", 8)),
        runs_per_config=int(params.get("runs", 3)),
    )
    return jsonify(result)


if __name__ == "__main__":
    app.run(debug=False, port=5000, threaded=True)
