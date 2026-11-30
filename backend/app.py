import os
import sqlite3
import time
from datetime import datetime
from flask import Flask, request, jsonify, send_from_directory
import requests

app = Flask(__name__, static_folder="../frontend")

# Sobrescribe ESP32_IP si cambia la direccion del punto de acceso.
ESP32_IP = os.environ.get("ESP32_IP", "192.168.4.1")
DB_PATH = "smarthome.db"
ultimo_registro_telemetria = 0.0

def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS telemetria (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fecha TEXT,
            temperatura REAL,
            presencia_puerta INTEGER,
            conteo_personas INTEGER
        )
    """)
    c.execute("""
        CREATE TABLE IF NOT EXISTS eventos_puerta (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fecha TEXT,
            total_acumulado INTEGER
        )
    """)
    c.execute("""
        CREATE TABLE IF NOT EXISTS bitacora_acciones (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fecha TEXT,
            origen TEXT,
            accion TEXT,
            habitacion TEXT,
            resultado TEXT,
            latencia_ms REAL
        )
    """)
    conn.commit()
    conn.close()

estado_actual = {
    "temperatura": 0.0,
    "presencia_puerta": False,
    "conteo_personas": 0,
    "hab1": False,
    "hab2": False,
    "hab3": False,
    "ultima_actualizacion": "Sin datos aún"
}

@app.route("/")
def index():
    return send_from_directory("../frontend", "index.html")

@app.route("/api/telemetria", methods=["POST"])
def recibir_telemetria():
    datos = request.json or {}
    ahora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    estado_actual["temperatura"] = datos.get("temperatura", estado_actual["temperatura"])
    estado_actual["presencia_puerta"] = datos.get("presencia_puerta", False)
    estado_actual["conteo_personas"] = datos.get("conteo_personas", estado_actual["conteo_personas"])
    estado_actual["hab1"] = datos.get("hab1", estado_actual["hab1"])
    estado_actual["hab2"] = datos.get("hab2", estado_actual["hab2"])
    estado_actual["hab3"] = datos.get("hab3", estado_actual["hab3"])
    estado_actual["ultima_actualizacion"] = ahora

    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute(
        "INSERT INTO telemetria (fecha, temperatura, presencia_puerta, conteo_personas) VALUES (?, ?, ?, ?)",
        (ahora, estado_actual["temperatura"], int(estado_actual["presencia_puerta"]), estado_actual["conteo_personas"])
    )
    if datos.get("nuevo_ingreso"):
        c.execute(
            "INSERT INTO eventos_puerta (fecha, total_acumulado) VALUES (?, ?)",
            (ahora, estado_actual["conteo_personas"])
        )
    conn.commit()
    conn.close()

    return jsonify({"ok": True})

@app.route("/api/estado", methods=["GET"])
def obtener_estado():
    global ultimo_registro_telemetria

    try:
        resp = requests.get(f"http://{ESP32_IP}/estado", timeout=3)
        resp.raise_for_status()
        datos = resp.json()
    except (requests.RequestException, ValueError) as e:
        return jsonify({"ok": False, "error": f"Error ESP32: {str(e)}"}), 502

    conteo_anterior = estado_actual["conteo_personas"]
    ahora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    estado_actual["temperatura"] = datos.get("temperatura", estado_actual["temperatura"])
    estado_actual["presencia_puerta"] = datos.get("presencia_puerta", False)
    estado_actual["conteo_personas"] = datos.get("conteo_personas", estado_actual["conteo_personas"])
    estado_actual["hab1"] = datos.get("hab1", estado_actual["hab1"])
    estado_actual["hab2"] = datos.get("hab2", estado_actual["hab2"])
    estado_actual["hab3"] = datos.get("hab3", estado_actual["hab3"])
    estado_actual["ultima_actualizacion"] = ahora

    conteo_actual = int(estado_actual["conteo_personas"])
    guardar_telemetria = time.monotonic() - ultimo_registro_telemetria >= 5
    if guardar_telemetria or conteo_actual > int(conteo_anterior):
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        if guardar_telemetria:
            c.execute(
                "INSERT INTO telemetria (fecha, temperatura, presencia_puerta, conteo_personas) VALUES (?, ?, ?, ?)",
                (ahora, estado_actual["temperatura"], int(estado_actual["presencia_puerta"]), conteo_actual)
            )
            ultimo_registro_telemetria = time.monotonic()
        for total in range(int(conteo_anterior) + 1, conteo_actual + 1):
            c.execute(
                "INSERT INTO eventos_puerta (fecha, total_acumulado) VALUES (?, ?)",
                (ahora, total)
            )
        conn.commit()
        conn.close()

    return jsonify(estado_actual)

@app.route("/api/luz", methods=["POST"])
def controlar_luz():
    inicio = time.perf_counter()
    datos = request.json or {}
    hab = datos.get("hab")
    estado = datos.get("estado")

    # Lista blanca (allowlist) estricta
    if hab not in [0, 1, 2, 3] or estado not in [0, 1]:
        return jsonify({"ok": False, "error": "Parámetros no permitidos"}), 400

    try:
        resp = requests.get(f"http://{ESP32_IP}/luz?hab={hab}&estado={estado}", timeout=3)
        resp.raise_for_status()
        res_json = resp.json()
        estado_actual["hab1"] = res_json.get("hab1", estado_actual["hab1"])
        estado_actual["hab2"] = res_json.get("hab2", estado_actual["hab2"])
        estado_actual["hab3"] = res_json.get("hab3", estado_actual["hab3"])
        resultado = "EXITO"
        codigo = 200
    except (requests.RequestException, ValueError) as e:
        resultado = f"ERROR_ESP32: {str(e)}"
        codigo = 502

    latencia_ms = round((time.perf_counter() - inicio) * 1000, 2)
    ahora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute(
        "INSERT INTO bitacora_acciones (fecha, origen, accion, habitacion, resultado, latencia_ms) VALUES (?, ?, ?, ?, ?, ?)",
        (ahora, "WEB_UI", "ENCENDER" if estado == 1 else "APAGAR", f"HAB_{hab}", resultado, latencia_ms)
    )
    conn.commit()
    conn.close()

    if codigo != 200:
        return jsonify({"ok": False, "error": resultado}), codigo
    return jsonify({"ok": True, "estado": estado_actual, "latencia_ms": latencia_ms})

if __name__ == "__main__":
    init_db()
    # host="0.0.0.0" permite que el ESP32 se conecte desde la red Wi-Fi
    app.run(host="0.0.0.0", port=5000, debug=True)