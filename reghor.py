import csv
import json
import math
import os
import platform
import shutil
import tempfile
import time
import uuid
from datetime import date, datetime, timedelta
from pathlib import Path

APP_NAME = "RegHor"
FILE_NAME = "reghor-dades.json"
BACKUP_DIRECTORY = "Backups"
BACKUP_RETENTION_DEFAULTS = {
    "daily": 7,
    "weekly": 4,
    "monthly": 12,
    "quarterly": 4,
    "yearly": 3,
}
BACKUP_DIRECTORY_NAMES = {
    "daily": "Daily",
    "weekly": "Weekly",
    "monthly": "Monthly",
    "quarterly": "Quarterly",
    "yearly": "Yearly",
}


class PomodoroTimer:
    def __init__(
        self,
        work_minutes: int = 25,
        short_break_minutes: int = 5,
        long_break_minutes: int = 15,
        cycles_before_long_break: int = 4,
    ):
        self.work_minutes = max(1, int(work_minutes))
        self.short_break_minutes = max(1, int(short_break_minutes))
        self.long_break_minutes = max(1, int(long_break_minutes))
        self.cycles_before_long_break = max(1, int(cycles_before_long_break))
        self.phase = "idle"
        self.paused = False
        self.deadline = None
        self.remaining = 0
        self.completed_cycles = 0

    def start(self, now: float | None = None) -> None:
        if self.phase != "idle":
            raise ValueError("El temporitzador ja té un cicle actiu.")
        now = time.monotonic() if now is None else now
        self.phase = "work"
        self.paused = False
        self.remaining = self.work_minutes * 60
        self.deadline = now + self.remaining

    def toggle_pause(self, now: float | None = None) -> None:
        if self.phase == "idle":
            raise ValueError("No hi ha cap temporitzador actiu.")
        now = time.monotonic() if now is None else now
        if self.paused:
            self.deadline = now + self.remaining
            self.paused = False
        else:
            self.remaining = max(0, math.ceil(self.deadline - now))
            self.deadline = None
            self.paused = True

    def tick(self, now: float | None = None) -> str | None:
        if self.phase == "idle" or self.paused:
            return None
        now = time.monotonic() if now is None else now
        self.remaining = max(0, math.ceil(self.deadline - now))
        if self.remaining:
            return None
        if self.phase == "work":
            self.completed_cycles += 1
            is_long_break = self.completed_cycles % self.cycles_before_long_break == 0
            self.phase = "long_break" if is_long_break else "short_break"
            self.remaining = (
                self.long_break_minutes if is_long_break else self.short_break_minutes
            ) * 60
            self.deadline = now + self.remaining
            return self.phase
        completed_phase = self.phase
        if completed_phase == "long_break":
            self.completed_cycles = 0
        self.phase = "idle"
        self.deadline = None
        self.remaining = 0
        return "cycle_complete"

    def reset(self) -> None:
        self.phase = "idle"
        self.paused = False
        self.deadline = None
        self.remaining = 0
        self.completed_cycles = 0


def default_data_path() -> Path:
    if os.name == "nt":
        root = Path(os.environ.get("APPDATA", Path.home() / "AppData" / "Roaming"))
        return root / APP_NAME / FILE_NAME
    root = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share"))
    return root / "reghor" / FILE_NAME


def current_time() -> str:
    return datetime.now().strftime("%H:%M")


def format_date(value: str, format_key: str = "european") -> str:
    formats = {
        "english": "%m/%d/%Y",
        "european": "%d/%m/%Y",
        "iso": "%Y-%m-%d",
    }
    try:
        parsed = date.fromisoformat(str(value)[:10])
    except ValueError:
        return str(value)
    return parsed.strftime(formats.get(format_key, formats["european"]))


def parse_date(value: str, format_key: str = "european") -> date:
    formats = {
        "english": "%m/%d/%Y",
        "european": "%d/%m/%Y",
        "iso": "%Y-%m-%d",
    }
    parsed = datetime.strptime(value.strip(), formats.get(format_key, formats["european"]))
    return parsed.date()


def format_time(value: str, format_key: str = "european", seconds: bool = False) -> str:
    input_format = "%H:%M:%S" if len(value) >= 8 else "%H:%M"
    output_format = (
        "%I:%M:%S %p" if seconds else "%I:%M %p"
    ) if format_key == "english" else (
        "%H:%M:%S" if seconds else "%H:%M"
    )
    try:
        parsed = datetime.strptime(value, input_format)
    except ValueError:
        return value
    return parsed.strftime(output_format).lstrip("0") if format_key == "english" else parsed.strftime(output_format)


def parse_time(value: str, format_key: str = "european") -> str:
    input_format = "%I:%M %p" if format_key == "english" else "%H:%M"
    return datetime.strptime(value.strip(), input_format).strftime("%H:%M")


def minutes_between(start: str, end: str | None) -> int:
    if not start or not end:
        return 0
    start_minutes = sum(int(part) * factor for part, factor in zip(start.split(":"), (60, 1)))
    end_minutes = sum(int(part) * factor for part, factor in zip(end.split(":"), (60, 1)))
    if end_minutes < start_minutes:
        end_minutes += 24 * 60
    return end_minutes - start_minutes


def task_minutes(task: dict) -> int:
    end = task.get("horaFi") or current_time()
    elapsed = minutes_between(task.get("horaInici", ""), end)
    paused = sum(
        minutes_between(item.get("inici", ""), item.get("fi") or end)
        for item in task.get("pauses", [])
    )
    if task.get("horaFi") and not task.get("pauses"):
        stored_minutes = int(task.get("duradaMinuts", 0))
        if stored_minutes > 0:
            return stored_minutes
    return max(0, elapsed - paused)


def cumulative_task_minutes(
    data: dict,
    user_id: str,
    task_type_id: str,
    description: str,
) -> int:
    return sum(
        task_minutes(task)
        for task in data.get("tasques", [])
        if task.get("usuariId") == user_id
        and task.get("tipusTascaId") == task_type_id
        and task.get("descripcio", "") == description
    )


def recent_task_groups(data: dict, user_id: str, limit: int = 3) -> list[dict]:
    journeys = {item["id"]: item for item in data.get("jornades", [])}
    active_type_ids = {
        item["id"]
        for item in data.get("tipusTasques", [])
        if item.get("actiu", True)
    }
    groups = {}
    for task in data.get("tasques", []):
        if (
            task.get("usuariId") != user_id
            or task.get("tipusTascaId") not in active_type_ids
        ):
            continue
        key = (task.get("tipusTascaId"), task.get("descripcio", ""))
        journey = journeys.get(task.get("jornadaId"), {})
        sort_key = (journey.get("data", ""), task.get("horaInici", ""))
        group = groups.setdefault(
            key,
            {
                "tipusTascaId": key[0],
                "descripcio": key[1],
                "ultimaUtilitzacio": sort_key,
            },
        )
        group["ultimaUtilitzacio"] = max(group["ultimaUtilitzacio"], sort_key)
    latest = sorted(
        groups.values(), key=lambda item: item["ultimaUtilitzacio"], reverse=True
    )[:limit]
    for group in latest:
        group["duradaAcumulada"] = cumulative_task_minutes(
            data, user_id, group["tipusTascaId"], group["descripcio"]
        )
    return latest


def save_task_type(data: dict, task_type: dict | None, values: dict) -> dict:
    name_ca = values.get("nomCa", "").strip()
    name_es = values.get("nomEs", "").strip()
    color = values.get("color", "").strip()
    if not name_ca or not name_es:
        raise ValueError("Cal indicar el nom en català i castellà.")
    if len(color) != 7 or not color.startswith("#"):
        raise ValueError("El color ha de ser un codi hexadecimal.")
    try:
        int(color[1:], 16)
    except ValueError as error:
        raise ValueError("El color ha de ser un codi hexadecimal.") from error
    active = bool(values.get("actiu", True))
    if not active and not any(
        item is not task_type and item.get("actiu", True)
        for item in data["tipusTasques"]
    ):
        raise ValueError("Cal mantenir com a mínim una categoria activa.")
    if task_type is None:
        task_type = {"id": f"tt-{uuid.uuid4().hex[:12]}"}
        data["tipusTasques"].append(task_type)
    task_type.update(
        {"nomCa": name_ca, "nomEs": name_es, "color": color, "actiu": active}
    )
    return task_type


def delete_task_type(data: dict, task_type_id: str) -> str:
    task_type = next(
        (item for item in data["tipusTasques"] if item["id"] == task_type_id),
        None,
    )
    if task_type is None:
        raise ValueError("La categoria no existeix.")
    if task_type.get("actiu", True) and not any(
        item.get("actiu", True)
        for item in data["tipusTasques"]
        if item["id"] != task_type_id
    ):
        raise ValueError("Cal mantenir com a mínim una categoria activa.")
    used = any(
        task.get("tipusTascaId") == task_type_id for task in data["tasques"]
    )
    if used:
        task_type["actiu"] = False
        return "archived"
    data["tipusTasques"].remove(task_type)
    return "deleted"


def user_display_name(user: dict) -> str:
    return " ".join(
        part.strip()
        for part in (user.get("nom", ""), user.get("cognoms", ""))
        if part and part.strip()
    )


def save_user_profile(data: dict, user: dict | None, values: dict) -> dict:
    name = str(values.get("nom", "")).strip()
    surnames = str(values.get("cognoms", "")).strip()
    address = str(values.get("adreca", "")).strip()
    birthday = str(values.get("aniversari", "")).strip()
    photo = str(values.get("fotoBase64", "")).strip()
    if not name:
        raise ValueError("Cal indicar el nom de l'empleat.")
    if birthday:
        try:
            parsed_birthday = date.fromisoformat(birthday)
        except ValueError as error:
            raise ValueError("La data d'aniversari no és vàlida.") from error
        if parsed_birthday > date.today():
            raise ValueError("La data d'aniversari no pot ser futura.")
    if len(photo) > 500_000:
        raise ValueError("La fotografia supera la mida permesa.")
    if user is None:
        user = {
            "id": f"user-{uuid.uuid4().hex[:12]}",
            "rol": "usuari",
            "colorAvatar": "#6857df",
            "actiu": True,
        }
        data["usuaris"].append(user)
    user.update(
        {
            "nom": name,
            "cognoms": surnames,
            "adreca": address,
            "aniversari": birthday,
            "fotoBase64": photo,
            "mostrarAdreca": bool(values.get("mostrarAdreca", False)),
            "mostrarAniversari": bool(values.get("mostrarAniversari", False)),
        }
    )
    return user


def set_user_active(data: dict, user_id: str, active: bool) -> dict:
    user = next((item for item in data["usuaris"] if item.get("id") == user_id), None)
    if user is None:
        raise ValueError("L'empleat no existeix.")
    if not active and user.get("actiu", True) and not any(
        item.get("actiu", True) and item.get("id") != user_id
        for item in data["usuaris"]
    ):
        raise ValueError("Cal mantenir com a mínim un empleat actiu.")
    user["actiu"] = bool(active)
    return user


def delete_user(data: dict, user_id: str) -> dict:
    user = next((item for item in data["usuaris"] if item.get("id") == user_id), None)
    if user is None:
        raise ValueError("L'empleat no existeix.")
    if user.get("actiu", True) and not any(
        item.get("actiu", True) and item.get("id") != user_id
        for item in data["usuaris"]
    ):
        raise ValueError("Cal mantenir com a mínim un empleat actiu.")
    journey_ids = {
        item.get("id")
        for item in data.get("jornades", [])
        if item.get("usuariId") == user_id
    }
    data["tasques"] = [
        item for item in data.get("tasques", [])
        if item.get("usuariId") != user_id and item.get("jornadaId") not in journey_ids
    ]
    data["jornades"] = [
        item for item in data.get("jornades", [])
        if item.get("usuariId") != user_id
    ]
    data["usuaris"] = [
        item for item in data["usuaris"] if item.get("id") != user_id
    ]
    return user


def employee_summary(data: dict, user_id: str) -> dict:
    user_journeys = [
        item for item in data["jornades"] if item.get("usuariId") == user_id
    ]
    worked_minutes = 0
    for journey in user_journeys:
        elapsed = minutes_between(
            journey.get("horaIniciJornada", ""),
            journey.get("horaFiJornada") or current_time(),
        )
        pauses = sum(
            minutes_between(pause.get("inici", ""), pause.get("fi") or current_time())
            for pause in journey.get("pauses", [])
        )
        worked_minutes += max(0, elapsed - pauses)
    tasks = [item for item in data["tasques"] if item.get("usuariId") == user_id]
    totals = {}
    types = {item["id"]: item for item in data["tipusTasques"]}
    for task in tasks:
        type_id = task.get("tipusTascaId")
        totals[type_id] = totals.get(type_id, 0) + task_minutes(task)
    by_type = [
        {
            "id": type_id,
            "name": types.get(type_id, {}).get("nomCa", ""),
            "minutes": minutes,
        }
        for type_id, minutes in sorted(totals.items(), key=lambda item: item[1], reverse=True)
    ]
    return {
        "workedMinutes": worked_minutes,
        "taskCount": len(tasks),
        "byType": by_type,
    }


def seed_data(today: date | None = None) -> dict:
    today = today or date.today()
    users = [
        {
            "id": "u-ana", "nom": "Ana", "cognoms": "Martí", "adreca": "",
            "aniversari": "", "fotoBase64": "", "mostrarAdreca": False,
            "mostrarAniversari": False, "rol": "admin",
            "colorAvatar": "#7c3aed", "actiu": True,
        },
        {
            "id": "u-pau", "nom": "Pau", "cognoms": "Soler", "adreca": "",
            "aniversari": "", "fotoBase64": "", "mostrarAdreca": False,
            "mostrarAniversari": False, "rol": "usuari",
            "colorAvatar": "#0ea5a4", "actiu": True,
        },
    ]
    task_types = [
        {"id": "tt-desenvol", "nomCa": "Desenvolupament", "nomEs": "Desarrollo", "color": "#6c5ce7", "actiu": True},
        {"id": "tt-reunio", "nomCa": "Reunions", "nomEs": "Reuniones", "color": "#ec4899", "actiu": True},
        {"id": "tt-suport", "nomCa": "Suport", "nomEs": "Soporte", "color": "#f59e0b", "actiu": True},
        {"id": "tt-doc", "nomCa": "Documentació", "nomEs": "Documentación", "color": "#22c55e", "actiu": True},
        {"id": "tt-admin", "nomCa": "Administració", "nomEs": "Administración", "color": "#64748b", "actiu": True},
    ]
    descriptions = [
        "Implementació de funcionalitats",
        "Revisió i coordinació",
        "Atenció i resolució",
        "Informe i documentació",
    ]
    journeys = []
    tasks = []
    for user_index, user in enumerate(users):
        for day_index in range(7):
            work_date = today - timedelta(days=day_index)
            journey_id = f"jd-{user['id']}-{day_index}"
            journeys.append(
                {
                    "id": journey_id,
                    "usuariId": user["id"],
                    "data": work_date.isoformat(),
                    "horaIniciJornada": "08:45" if day_index == 0 else "09:00",
                    "horaFiJornada": "17:30",
                    "pauses": [
                        {
                            "inici": "13:15",
                            "fi": "13:45",
                        }
                    ],
                    "estat": "finalitzada",
                }
            )
            for task_index, description in enumerate(descriptions):
                hour = 9 + task_index * 2
                minute = (day_index * 7 + user_index * 13) % 60
                start = f"{hour:02d}:{minute:02d}"
                end = f"{hour + 1:02d}:{(minute + 35) % 60:02d}"
                tasks.append(
                    {
                        "id": f"task-{user['id']}-{day_index}-{task_index}",
                        "usuariId": user["id"],
                        "jornadaId": journey_id,
                        "tipusTascaId": task_types[
                            (task_index + day_index + user_index) % len(task_types)
                        ]["id"],
                        "horaInici": start,
                        "horaFi": end,
                        "duradaMinuts": 65
                        + ((task_index * 15 + day_index * 5) % 45),
                        "descripcio": description,
                    }
                )
    return {
        "versio": "1.0",
        "sistemaUltimaModificacio": platform.system(),
        "ultimaActualitzacio": datetime.now().isoformat(),
        "usuaris": users,
        "tipusTasques": task_types,
        "jornades": journeys,
        "tasques": tasks,
        "configuracioPomodoro": {
            "treballMinuts": 25,
            "pausaCurtaMinuts": 5,
            "pausaLlargaMinuts": 15,
            "ciclesAbansPausaLlarga": 4,
        },
    }


def empty_data() -> dict:
    data = seed_data()
    administrator = data["usuaris"][0]
    administrator.update(
        {
            "id": "u-admin",
            "nom": "Administrador",
            "cognoms": "",
            "adreca": "",
            "aniversari": "",
            "fotoBase64": "",
            "mostrarAdreca": False,
            "mostrarAniversari": False,
        }
    )
    data["usuaris"] = [administrator]
    data["jornades"] = []
    data["tasques"] = []
    data["preferencies"] = {
        "backupRetention": dict(BACKUP_RETENTION_DEFAULTS),
    }
    return data


def normalize_backup_retention(values: dict | None) -> dict[str, int]:
    values = values if isinstance(values, dict) else {}
    retention = {}
    for period, default in BACKUP_RETENTION_DEFAULTS.items():
        try:
            count = int(values.get(period, default))
        except (TypeError, ValueError):
            count = default
        retention[period] = min(3650, max(0, count))
    return retention


def backup_directory(path: Path | str | None = None) -> Path:
    data_path = Path(path) if path else default_data_path()
    return data_path.parent / BACKUP_DIRECTORY


def _backup_period_key(period: str, now: datetime) -> str:
    if period == "daily":
        return now.strftime("%Y-%m-%d")
    if period == "weekly":
        iso_year, iso_week, _weekday = now.isocalendar()
        return f"{iso_year}-W{iso_week:02d}"
    if period == "monthly":
        return now.strftime("%Y-%m")
    if period == "quarterly":
        return f"{now.year}-Q{((now.month - 1) // 3) + 1}"
    return now.strftime("%Y")


def _atomic_copy(source: Path, target: Path) -> Path:
    target.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary_name = tempfile.mkstemp(
        prefix=f".{target.name}.", suffix=".tmp", dir=target.parent
    )
    temporary = Path(temporary_name)
    try:
        with source.open("rb") as source_file, os.fdopen(descriptor, "wb") as target_file:
            shutil.copyfileobj(source_file, target_file)
            target_file.flush()
            os.fsync(target_file.fileno())
        os.replace(temporary, target)
    except Exception:
        temporary.unlink(missing_ok=True)
        raise
    return target


def _prune_backups(root: Path, retention: dict[str, int]) -> None:
    for period, directory_name in BACKUP_DIRECTORY_NAMES.items():
        directory = root / directory_name
        if not directory.is_dir():
            continue
        files = sorted(
            directory.glob("*.json"),
            key=lambda item: item.name,
            reverse=True,
        )
        for stale in files[retention[period]:]:
            stale.unlink()


def create_periodic_backups(
    path: Path | str,
    retention: dict | None = None,
    now: datetime | None = None,
) -> list[Path]:
    source = Path(path)
    if not source.is_file():
        return []
    counts = normalize_backup_retention(retention)
    now = now or datetime.now()
    root = backup_directory(source)
    created = []
    for period, directory_name in BACKUP_DIRECTORY_NAMES.items():
        if counts[period] == 0:
            continue
        period_key = _backup_period_key(period, now)
        target = root / directory_name / f"{period_key}.json"
        created.append(_atomic_copy(source, target))
    _prune_backups(root, counts)
    return created


def list_backups(path: Path | str | None = None) -> list[dict]:
    root = backup_directory(path)
    backups = []
    directories = dict(BACKUP_DIRECTORY_NAMES)
    directories["before_restore"] = "BeforeRestore"
    for period, directory_name in directories.items():
        directory = root / directory_name
        if not directory.is_dir():
            continue
        for backup in directory.glob("*.json"):
            backups.append(
                {
                    "period": period,
                    "key": backup.stem,
                    "path": backup,
                    "modified": datetime.fromtimestamp(backup.stat().st_mtime),
                }
            )
    return sorted(
        backups,
        key=lambda item: item["modified"],
        reverse=True,
    )


def restore_backup(
    backup_path: Path | str,
    data_path: Path | str,
    now: datetime | None = None,
) -> Path | None:
    source = Path(backup_path).resolve()
    target = Path(data_path)
    root = backup_directory(target).resolve()
    if not source.is_relative_to(root):
        raise ValueError("La còpia seleccionada no és dins de la carpeta Backups.")
    if not source.is_file():
        raise FileNotFoundError(source)
    restored_data = load_data(source)
    before_restore = None
    if target.is_file():
        timestamp = (now or datetime.now()).strftime("%Y%m%d-%H%M%S-%f")
        before_restore = _atomic_copy(
            target,
            root / "BeforeRestore" / f"abans-restauracio-{timestamp}.json",
        )
    atomic_save(restored_data, target)
    return before_restore


def atomic_save(data: dict, path: Path | str | None = None) -> Path:
    target = Path(path) if path else default_data_path()
    target.parent.mkdir(parents=True, exist_ok=True)
    data["ultimaActualitzacio"] = datetime.now().isoformat()
    descriptor, temporary_name = tempfile.mkstemp(
        prefix=f".{target.name}.", suffix=".tmp", dir=target.parent
    )
    temporary = Path(temporary_name)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8", newline="\n") as handle:
            json.dump(data, handle, ensure_ascii=False, indent=2)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, target)
    except Exception:
        temporary.unlink(missing_ok=True)
        raise
    return target


def load_data(path: Path | str | None = None) -> dict:
    target = Path(path) if path else default_data_path()
    if not target.exists():
        return empty_data()
    with target.open("r", encoding="utf-8") as handle:
        data = json.load(handle)
    if not isinstance(data, dict) or not all(
        isinstance(data.get(key), list)
        for key in ("usuaris", "tipusTasques", "jornades", "tasques")
    ):
        raise ValueError(f"El fitxer de dades no té un format RegHor vàlid: {target}")
    return data


def merge_data(base: dict, incoming: dict) -> dict:
    merged = dict(base)
    for key in ("usuaris", "tipusTasques", "jornades", "tasques"):
        items = {item["id"]: item for item in base.get(key, [])}
        items.update({item["id"]: item for item in incoming.get(key, [])})
        merged[key] = list(items.values())
    merged["sistemaUltimaModificacio"] = incoming.get(
        "sistemaUltimaModificacio", platform.system()
    )
    merged["ultimaActualitzacio"] = datetime.now().isoformat()
    return merged


def export_csv(
    data: dict,
    target: Path | str,
    language: str = "ca",
    date_format: str = "european",
) -> Path:
    path = Path(target)
    types = {item["id"]: item for item in data["tipusTasques"]}
    users = {item["id"]: item for item in data["usuaris"]}
    journeys = {item["id"]: item for item in data["jornades"]}
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.writer(handle, delimiter=";")
        writer.writerow(
            ["Usuari", "Data", "Hora inici", "Hora fi", "Durada (min)", "Tipus", "Descripció"]
        )
        for task in data["tasques"]:
            journey = journeys.get(task["jornadaId"], {})
            task_type = types.get(task["tipusTascaId"], {})
            type_name = task_type.get("nomEs" if language == "es" else "nomCa", "")
            writer.writerow(
                [
                    user_display_name(users.get(task["usuariId"], {})),
                    format_date(journey.get("data", ""), date_format),
                    format_time(task.get("horaInici", ""), date_format),
                    format_time(task.get("horaFi", ""), date_format)
                    if task.get("horaFi") else "",
                    task_minutes(task),
                    type_name,
                    task.get("descripcio", ""),
                ]
            )
    return path


def export_pdf(
    data: dict,
    target: Path | str,
    title: str,
    language: str = "ca",
    date_format: str = "european",
) -> Path:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.lib.units import mm
    from reportlab.graphics.charts.piecharts import Pie
    from reportlab.graphics.shapes import Drawing
    from reportlab.platypus import (
        Paragraph,
        SimpleDocTemplate,
        Spacer,
        Table,
        TableStyle,
    )

    path = Path(target)
    styles = getSampleStyleSheet()
    styles["Title"].textColor = colors.HexColor("#5949c8")
    types = {item["id"]: item for item in data["tipusTasques"]}
    journeys = {item["id"]: item for item in data["jornades"]}
    totals = {}
    counts = {}
    for task in data["tasques"]:
        minutes = task_minutes(task)
        type_id = task["tipusTascaId"]
        totals[type_id] = totals.get(type_id, 0) + minutes
        counts[type_id] = counts.get(type_id, 0) + 1
    total_minutes = sum(totals.values())
    summary_rows = [[
        "",
        "Tipus" if language == "ca" else "Tipo",
        "Hores" if language == "ca" else "Horas",
        "Tasques" if language == "ca" else "Tareas",
        "%",
    ]]
    chart_types = []
    for task_type in data["tipusTasques"]:
        minutes = totals.get(task_type["id"], 0)
        if not minutes:
            continue
        name = task_type.get("nomEs" if language == "es" else "nomCa", "")
        percentage = round(minutes / total_minutes * 100) if total_minutes else 0
        summary_rows.append(
            ["", name, f"{minutes / 60:.2f}", str(counts[task_type["id"]]), f"{percentage}%"]
        )
        chart_types.append((task_type, minutes))

    chart = Drawing(178 * mm, 55 * mm)
    if chart_types:
        pie = Pie()
        pie.x = 64 * mm
        pie.y = 2 * mm
        pie.width = 52 * mm
        pie.height = 52 * mm
        pie.data = [minutes for _task_type, minutes in chart_types]
        pie.labels = ["" for _task_type, _minutes in chart_types]
        pie.slices.strokeWidth = 0
        for index, (task_type, _minutes) in enumerate(chart_types):
            pie.slices[index].fillColor = colors.HexColor(task_type["color"])
        chart.add(pie)

    rows = [
        ["Data", "Inici", "Fi", "Minuts", "Tipus", "Descripció"]
        if language == "ca"
        else ["Fecha", "Inicio", "Fin", "Minutos", "Tipo", "Descripción"]
    ]
    for task in data["tasques"]:
        journey = journeys.get(task["jornadaId"], {})
        task_type = types.get(task["tipusTascaId"], {})
        type_name = task_type.get("nomEs" if language == "es" else "nomCa", "")
        rows.append(
            [
                format_date(journey.get("data", ""), date_format),
                format_time(task.get("horaInici", ""), date_format),
                format_time(task.get("horaFi", ""), date_format)
                if task.get("horaFi") else "—",
                str(task_minutes(task)),
                type_name,
                task.get("descripcio", ""),
            ]
        )
    report_period = data.get("reportPeriod")
    period_paragraphs = []
    if isinstance(report_period, (tuple, list)) and len(report_period) == 2:
        period_start, period_end = report_period
        period_paragraphs.append(
            Paragraph(
                f"{'Període' if language == 'ca' else 'Periodo'}: "
                f"{format_date(str(period_start), date_format)} – "
                f"{format_date(str(period_end), date_format)}",
                styles["Normal"],
            )
        )
    story = [
        Paragraph("RegHor", styles["Title"]),
        Paragraph(title, styles["Heading2"]),
        Paragraph(
            f"{'Generat' if language == 'ca' else 'Generado'}: "
            f"{format_date(date.today().isoformat(), date_format)} "
            f"{format_time(current_time(), date_format)}",
            styles["Normal"],
        ),
        *period_paragraphs,
        Spacer(1, 8 * mm),
        Paragraph(
            "Llegenda i resum per tipus" if language == "ca"
            else "Leyenda y resumen por tipo",
            styles["Heading3"],
        ),
        chart,
        Table(
            summary_rows,
            repeatRows=1,
            colWidths=[9 * mm, 65 * mm, 30 * mm, 30 * mm, 15 * mm],
            style=TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#5949c8")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 8),
                    ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#d8dce5")),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f5f6fa")]),
                    ("PADDING", (0, 0), (-1, -1), 5),
                    ("LEFTPADDING", (0, 0), (0, -1), 2),
                    ("RIGHTPADDING", (0, 0), (0, -1), 2),
                    *[
                        ("BACKGROUND", (0, row_index), (0, row_index), colors.HexColor(task_type["color"]))
                        for row_index, (task_type, _minutes) in enumerate(chart_types, start=1)
                    ],
                ]
            ),
        ),
        Spacer(1, 7 * mm),
        Paragraph("Detall de tasques" if language == "ca" else "Detalle de tareas", styles["Heading3"]),
    ]
    table = Table(
        rows,
        repeatRows=1,
        colWidths=[width * mm for width in (25, 16, 16, 20, 38, 63)],
    )
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#5949c8")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 7),
                ("LEADING", (0, 0), (-1, -1), 9),
                ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#d8dce5")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f5f6fa")]),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 4),
                ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    story.append(table)
    SimpleDocTemplate(
        str(path),
        pagesize=A4,
        rightMargin=12 * mm,
        leftMargin=12 * mm,
        topMargin=14 * mm,
        bottomMargin=14 * mm,
        title=title,
    ).build(story)
    return path
