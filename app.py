import os
import json
import shutil
import subprocess
import sys
from datetime import datetime, timedelta, date
from pathlib import Path

from flask import Flask, jsonify, render_template, request, send_file
from platformdirs import user_data_dir

APP_NAME = "RegHor"
FILE_NAME = "reghor-dades.json"
app = Flask(__name__)


def data_dir() -> Path:
    env_path = os.environ.get("REGHOR_DATA_FILE")
    if env_path:
        return Path(env_path).expanduser()
    return Path(user_data_dir(APP_NAME, APP_NAME)) / FILE_NAME


def pad(value: int) -> str:
    return str(value).zfill(2)


def time_now() -> str:
    now = datetime.now()
    return f"{pad(now.hour)}:{pad(now.minute)}"


def seed_data() -> dict:
    today = date.today()
    users = [
        {"id": "u-ana", "nom": "Ana Martí", "rol": "admin", "colorAvatar": "#7c3aed", "actiu": True},
        {"id": "u-pau", "nom": "Pau Soler", "rol": "usuari", "colorAvatar": "#0ea5a4", "actiu": True},
    ]
    task_types = [
        {"id": "tt-desenvol", "nomCa": "Desenvolupament", "nomEs": "Desarrollo", "color": "#6c5ce7", "actiu": True},
        {"id": "tt-reunio", "nomCa": "Reunions", "nomEs": "Reuniones", "color": "#ec4899", "actiu": True},
        {"id": "tt-suport", "nomCa": "Suport", "nomEs": "Soporte", "color": "#f59e0b", "actiu": True},
        {"id": "tt-doc", "nomCa": "Documentació", "nomEs": "Documentación", "color": "#22c55e", "actiu": True},
        {"id": "tt-admin", "nomCa": "Administració", "nomEs": "Administración", "color": "#64748b", "actiu": True},
    ]
    journeys = []
    tasks = []
    descriptions = ["Implementació de funcionalitats", "Revisió i coordinació", "Atenció i resolució", "Informe i documentació"]
    for user_index, user in enumerate(users):
        for day_index in range(7):
            day = today - timedelta(days=day_index)
            journey_id = f"jd-{user['id']}-{day_index}"
            journeys.append({
                "id": journey_id,
                "usuariId": user["id"],
                "data": day.isoformat(),
                "horaIniciJornada": "08:45" if day_index == 0 else "09:00",
                "horaFiJornada": None if day_index == 0 else "17:30",
                "pauses": [{"inici": "13:15", "fi": None if day_index == 0 else "13:45"}],
                "estat": "en_curs" if day_index == 0 else "finalitzada",
            })
            for task_index in range(4):
                hour = 9 + task_index * 2
                start_minutes = (day_index * 7 + user_index * 13) % 60
                start = f"{pad(hour)}:{pad(start_minutes)}"
                end = None if day_index == 0 and task_index == 3 else f"{pad(hour + 1)}:{pad((start_minutes + 35) % 60)}"
                tasks.append({
                    "id": f"task-{user['id']}-{day_index}-{task_index}",
                    "usuariId": user["id"],
                    "jornadaId": journey_id,
                    "tipusTascaId": task_types[(task_index + day_index + user_index) % len(task_types)]["id"],
                    "horaInici": start,
                    "horaFi": end,
                    "duradaMinuts": 65 + ((task_index * 15 + day_index * 5) % 45),
                    "descripcio": descriptions[task_index],
                })
    return {
        "versio": "1.0",
        "sistemaUltimaModificacio": sys.platform,
        "ultimaActualitzacio": datetime.now().isoformat(),
        "usuaris": users,
        "tipusTasques": task_types,
        "jornades": journeys,
        "tasques": tasks,
    }


def get_data() -> dict:
    path = data_dir()
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        atomic_save(seed_data())
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def atomic_save(data: dict) -> None:
    path = data_dir()
    path.parent.mkdir(parents=True, exist_ok=True)
    data["ultimaActualitzacio"] = datetime.now().isoformat()
    temp = path.with_suffix(path.suffix + ".tmp")
    with temp.open("w", encoding="utf-8") as handle:
        json.dump(data, handle, ensure_ascii=False, indent=2)
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(temp, path)


@app.get("/")
def index():
    return render_template("index.html")


@app.get("/api/data")
def api_data():
    return jsonify(get_data())


@app.post("/api/save")
def api_save():
    data = request.get_json(force=True)
    atomic_save(data)
    return jsonify({"ok": True, "path": str(data_dir())})


@app.post("/api/import")
def api_import():
    source = request.files.get("file")
    if not source:
        return jsonify({"error": "No s'ha rebut cap fitxer"}), 400
    incoming = json.loads(source.read().decode("utf-8-sig"))
    base = get_data()

    def merge(items_name):
        merged = {item["id"]: item for item in base[items_name]}
        for item in incoming.get(items_name, []):
            merged[item["id"]] = item
        base[items_name] = list(merged.values())

    for key in ("usuaris", "tipusTasques", "jornades", "tasques"):
        merge(key)
    atomic_save(base)
    return jsonify(base)


@app.get("/api/export/csv")
def export_csv():
    data = get_data()
    separator = ";"
    lines = ["Usuari;Data;Hora inici;Hora fi;Durada (min);Tipus;Descripció"]
    for task in data["tasques"]:
        user = next((u for u in data["usuaris"] if u["id"] == task["usuariId"]), None)
        journey = next((j for j in data["jornades"] if j["id"] == task["jornadaId"]), None)
        task_type = next((t for t in data["tipusTasques"] if t["id"] == task["tipusTascaId"]), None)
        row = [
            user["nom"] if user else "",
            journey["data"] if journey else "",
            task["horaInici"],
            task["horaFi"] or "",
            str(task["duradaMinuts"]),
            task_type["nomCa"] if task_type else "",
            task["descripcio"],
        ]
        lines.append(separator.join(f'"{value.replace(chr(34), chr(34) * 2)}"' for value in row))
    path = Path("reghor-export.csv")
    path.write_text("\ufeff" + "\r\n".join(lines), encoding="utf-8")
    return send_file(path, as_attachment=True, download_name=f"reghor-{date.today().isoformat()}.csv")


@app.get("/api/info")
def api_info():
    platform = "Windows 11" if sys.platform.startswith("win") else "GNU/Linux" if sys.platform.startswith("linux") else sys.platform
    mode = "desktop" if os.environ.get("REGHOR_DESKTOP") else "navegador web"
    return jsonify({"environment": platform, "mode": mode, "path": str(data_dir())})


class NativeApi:
    def choose_directory(self):
        try:
            import webview
            result = webview.windows[0].create_file_dialog(webview.FileDialog.FOLDER)
            if not result:
                return None
            folder = Path(result[0] if isinstance(result, (list, tuple)) else result)
            target = folder / FILE_NAME
            old_path = data_dir()
            os.environ["REGHOR_DATA_FILE"] = str(target)
            if old_path.exists():
                shutil.copy2(old_path, target)
            elif not target.exists():
                atomic_save(seed_data())
            return str(target)
        except Exception:
            return None

    def open_folder(self, path):
        folder = str(Path(path).expanduser().parent)
        if sys.platform.startswith("win"):
            os.startfile(folder)
        elif sys.platform == "darwin":
            subprocess.Popen(["open", folder])
        else:
            subprocess.Popen(["xdg-open", folder])
        return True

    def choose_import(self):
        try:
            import webview
            result = webview.windows[0].create_file_dialog(
                webview.FileDialog.OPEN,
                file_types=("Fitxer JSON (*.json)",),
            )
            if not result:
                return None
            source = Path(result[0] if isinstance(result, (list, tuple)) else result)
            incoming = json.loads(source.read_text(encoding="utf-8-sig"))
            base = get_data()

            def merge(items_name):
                merged = {item["id"]: item for item in base[items_name]}
                for item in incoming.get(items_name, []):
                    merged[item["id"]] = item
                base[items_name] = list(merged.values())

            for key in ("usuaris", "tipusTasques", "jornades", "tasques"):
                merge(key)
            atomic_save(base)
            return base
        except Exception:
            return None


if __name__ == "__main__":
    port = int(os.environ.get("REGHOR_PORT", "5000"))
    os.environ["REGHOR_DESKTOP"] = "1"
    try:
        import webview
        window = webview.create_window("RegHor", f"http://127.0.0.1:{port}", js_api=NativeApi(), width=1280, height=820, min_size=(360, 600))

        def start_server():
            app.run(host="127.0.0.1", port=port, threaded=True, use_reloader=False)

        import threading
        threading.Thread(target=start_server, daemon=True).start()
        webview.start()
    except Exception:
        app.run(host="127.0.0.1", port=port, debug=False)
