import csv
import json
import tempfile
import unittest
from datetime import date, datetime
from pathlib import Path

from reghor import (
    atomic_save,
    create_periodic_backups,
    cumulative_task_minutes,
    delete_user,
    delete_task_type,
    empty_data,
    export_csv,
    export_pdf,
    employee_summary,
    format_date,
    format_time,
    load_data,
    list_backups,
    merge_data,
    minutes_between,
    parse_date,
    parse_time,
    recent_task_groups,
    restore_backup,
    save_task_type,
    save_user_profile,
    set_user_active,
    seed_data,
    task_minutes,
    PomodoroTimer,
    user_display_name,
)


class RegHorDataTests(unittest.TestCase):
    def test_seed_contains_two_users_five_types_and_seven_days(self):
        fixed_today = date(2026, 12, 6)
        data = seed_data(fixed_today)

        self.assertEqual(len(data["usuaris"]), 2)
        self.assertEqual(len(data["tipusTasques"]), 5)
        self.assertEqual(
            {day["data"] for day in data["jornades"] if day["usuariId"] == "u-ana"},
            {(fixed_today.fromordinal(fixed_today.toordinal() - offset)).isoformat() for offset in range(7)},
        )
        self.assertEqual(len(data["tasques"]), 56)

    def test_atomic_save_and_load_round_trip(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "nested" / "reghor-dades.json"
            original = seed_data(date(2026, 12, 6))

            atomic_save(original, path)
            loaded = load_data(path)

            self.assertEqual(loaded["versio"], "1.0")
            self.assertEqual(len(loaded["tasques"]), 56)
            self.assertTrue(loaded["ultimaActualitzacio"])
            self.assertEqual(list(path.parent.glob("*.tmp")), [])

    def test_new_data_has_no_example_work_records(self):
        with tempfile.TemporaryDirectory() as folder:
            data = load_data(Path(folder) / "not-created-yet.json")

        self.assertEqual(len(data["usuaris"]), 1)
        self.assertEqual(data["usuaris"][0]["rol"], "admin")
        self.assertTrue(data["tipusTasques"])
        self.assertEqual(data["jornades"], [])
        self.assertEqual(data["tasques"], [])

    def test_backup_retention_keeps_latest_daily_copies(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "reghor-dades.json"
            data = empty_data()
            retention = {
                "daily": 2,
                "weekly": 0,
                "monthly": 0,
                "quarterly": 0,
                "yearly": 0,
            }
            for day in range(1, 5):
                data["usuaris"][0]["nom"] = f"Admin {day}"
                atomic_save(data, path)
                create_periodic_backups(
                    path, retention, datetime(2026, 12, day, 9, 0)
                )

            backups = list_backups(path)

        self.assertEqual([item["key"] for item in backups], ["2026-12-04", "2026-12-03"])
        self.assertTrue(all(item["period"] == "daily" for item in backups))

    def test_restoring_backup_preserves_pre_restore_copy(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "reghor-dades.json"
            original = empty_data()
            original["usuaris"][0]["nom"] = "Dades guardades"
            atomic_save(original, path)
            daily_only = {
                "daily": 1,
                "weekly": 0,
                "monthly": 0,
                "quarterly": 0,
                "yearly": 0,
            }
            backup = create_periodic_backups(
                path, daily_only, datetime(2026, 12, 7, 9, 0)
            )[0]
            changed = empty_data()
            changed["usuaris"][0]["nom"] = "Dades actuals"
            atomic_save(changed, path)

            before_restore = restore_backup(
                backup, path, datetime(2026, 12, 7, 10, 0)
            )
            restored = load_data(path)

            self.assertEqual(restored["usuaris"][0]["nom"], "Dades guardades")
            self.assertIsNotNone(before_restore)
            self.assertTrue(before_restore.is_file())
            self.assertEqual(
                {item["period"] for item in list_backups(path)},
                {"daily", "before_restore"},
            )

    def test_restore_rejects_files_outside_the_backups_folder(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "reghor-dades.json"
            external_file = Path(folder) / "external.json"
            atomic_save(empty_data(), path)
            atomic_save(empty_data(), external_file)

            with self.assertRaises(ValueError):
                restore_backup(external_file, path)

    def test_merge_uses_ids_without_duplicating_records(self):
        base = seed_data(date(2026, 12, 6))
        incoming = seed_data(date(2026, 12, 6))
        incoming["tasques"][0]["descripcio"] = "Importat"
        incoming["tasques"].append({**incoming["tasques"][0], "id": "new-task"})

        merged = merge_data(base, incoming)

        self.assertEqual(len(merged["tasques"]), len(base["tasques"]) + 1)
        self.assertEqual(merged["tasques"][0]["descripcio"], "Importat")
        self.assertEqual(len({task["id"] for task in merged["tasques"]}), len(merged["tasques"]))

    def test_csv_uses_utf8_bom_and_semicolon_delimiter(self):
        data = seed_data(date(2026, 12, 6))
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "report.csv"
            export_csv(data, path)

            raw = path.read_bytes()
            self.assertTrue(raw.startswith(b"\xef\xbb\xbf"))
            with path.open(encoding="utf-8-sig", newline="") as handle:
                rows = list(csv.reader(handle, delimiter=";"))
            self.assertEqual(len(rows), len(data["tasques"]) + 1)
            self.assertEqual(rows[1][0], "Ana Martí")
            self.assertEqual(rows[0][0], "Usuari")

    def test_duration_supports_midnight_crossing(self):
        self.assertEqual(minutes_between("23:40", "00:20"), 40)
        self.assertEqual(minutes_between("09:10", "10:00"), 50)
        self.assertEqual(minutes_between("09:10", None), 0)

    def test_task_pause_intervals_are_excluded_from_duration(self):
        task = {
            "horaInici": "09:00",
            "horaFi": "11:00",
            "duradaMinuts": 120,
            "pauses": [{"inici": "09:30", "fi": "10:00"}],
        }

        self.assertEqual(task_minutes(task), 90)

    def test_date_and_time_formats_round_trip(self):
        self.assertEqual(format_date("2026-12-07", "english"), "12/07/2026")
        self.assertEqual(format_date("2026-12-07", "european"), "07/12/2026")
        self.assertEqual(format_date("2026-12-07", "iso"), "2026-12-07")
        self.assertEqual(parse_date("12/07/2026", "english").isoformat(), "2026-12-07")
        self.assertEqual(format_time("13:05", "english"), "1:05 PM")
        self.assertEqual(parse_time("1:05 PM", "english"), "13:05")
        self.assertEqual(format_time("13:05", "european"), "13:05")

    def test_recent_groups_show_cumulative_time_for_same_task(self):
        data = seed_data(date(2026, 12, 6))
        target = next(
            task for task in data["tasques"]
            if task["usuariId"] == "u-ana" and task["tipusTascaId"] == "tt-desenvol"
        )
        matching = [
            task for task in data["tasques"]
            if task["usuariId"] == "u-ana"
            and task["tipusTascaId"] == target["tipusTascaId"]
            and task["descripcio"] == target["descripcio"]
        ]

        total = cumulative_task_minutes(
            data, "u-ana", target["tipusTascaId"], target["descripcio"]
        )
        recents = recent_task_groups(data, "u-ana")

        self.assertEqual(total, sum(task["duradaMinuts"] for task in matching))
        self.assertEqual(len(recents), 3)
        grouped = next(
            item for item in recent_task_groups(data, "u-ana", limit=20)
            if item["tipusTascaId"] == target["tipusTascaId"]
            and item["descripcio"] == target["descripcio"]
        )
        self.assertEqual(grouped["duradaAcumulada"], total)

    def test_category_create_edit_and_delete_preserve_task_history(self):
        data = seed_data(date(2026, 12, 6))
        category = save_task_type(
            data,
            None,
            {"nomCa": "Disseny", "nomEs": "Diseño", "color": "#123456", "actiu": True},
        )
        self.assertIn(category, data["tipusTasques"])

        category = save_task_type(
            data,
            category,
            {"nomCa": "Disseny UX", "nomEs": "Diseño UX", "color": "#654321", "actiu": True},
        )
        self.assertEqual(category["nomCa"], "Disseny UX")
        self.assertEqual(category["color"], "#654321")
        self.assertEqual(delete_task_type(data, category["id"]), "deleted")
        self.assertNotIn(category, data["tipusTasques"])

        used_category = data["tipusTasques"][0]
        self.assertEqual(delete_task_type(data, used_category["id"]), "archived")
        self.assertFalse(used_category["actiu"])
        self.assertTrue(
            any(task["tipusTascaId"] == used_category["id"] for task in data["tasques"])
        )

    def test_cannot_deactivate_last_active_category_or_delete_last_category(self):
        data = {
            "tipusTasques": [
                {"id": "only", "nomCa": "Única", "nomEs": "Única", "color": "#123456", "actiu": True}
            ],
            "tasques": [],
        }
        with self.assertRaises(ValueError):
            save_task_type(
                data,
                data["tipusTasques"][0],
                {"nomCa": "Única", "nomEs": "Única", "color": "#123456", "actiu": False},
            )
        with self.assertRaises(ValueError):
            delete_task_type(data, "only")

    def test_employee_profile_create_edit_archive_and_restore(self):
        data = seed_data(date(2026, 12, 6))
        employee = save_user_profile(
            data,
            None,
            {
                "nom": "Joana",
                "cognoms": "Roca",
                "adreca": "Carrer de prova 1",
                "aniversari": "1992-03-14",
                "mostrarAdreca": True,
                "mostrarAniversari": False,
            },
        )
        self.assertEqual(user_display_name(employee), "Joana Roca")
        self.assertTrue(employee["mostrarAdreca"])
        self.assertFalse(employee["mostrarAniversari"])

        save_user_profile(
            data,
            employee,
            {
                "nom": "Joana",
                "cognoms": "Roca Soler",
                "adreca": "",
                "aniversari": "",
            },
        )
        self.assertEqual(employee["cognoms"], "Roca Soler")
        set_user_active(data, "u-ana", False)
        self.assertFalse(data["usuaris"][0]["actiu"])
        self.assertTrue(any(task["usuariId"] == "u-ana" for task in data["tasques"]))
        set_user_active(data, "u-ana", True)
        self.assertTrue(data["usuaris"][0]["actiu"])

    def test_employee_profile_validates_required_name_and_birthday(self):
        data = seed_data(date(2026, 12, 6))
        for values in (
            {"nom": " ", "aniversari": ""},
            {"nom": "Noa", "aniversari": "not-a-date"},
            {"nom": "Noa", "aniversari": "2999-01-01"},
        ):
            with self.subTest(values=values), self.assertRaises(ValueError):
                save_user_profile(data, None, values)

    def test_employee_summary_totals_work_and_tasks(self):
        data = seed_data(date(2026, 12, 6))
        summary = employee_summary(data, "u-ana")

        self.assertEqual(summary["taskCount"], 28)
        self.assertGreater(summary["workedMinutes"], 0)
        self.assertEqual(
            sum(item["minutes"] for item in summary["byType"]),
            sum(task["duradaMinuts"] for task in data["tasques"] if task["usuariId"] == "u-ana"),
        )

    def test_only_one_active_employee_cannot_be_archived(self):
        data = {
            "usuaris": [{"id": "only", "nom": "Una", "actiu": True}],
        }
        with self.assertRaises(ValueError):
            set_user_active(data, "only", False)

    def test_deleting_employee_removes_their_profile_and_history_only(self):
        data = seed_data(date(2026, 12, 6))
        removed_journey_ids = {
            item["id"] for item in data["jornades"] if item["usuariId"] == "u-ana"
        }
        removed = delete_user(data, "u-ana")

        self.assertEqual(removed["id"], "u-ana")
        self.assertNotIn("u-ana", {user["id"] for user in data["usuaris"]})
        self.assertFalse(any(item["usuariId"] == "u-ana" for item in data["jornades"]))
        self.assertFalse(
            any(
                item["usuariId"] == "u-ana" or item["jornadaId"] in removed_journey_ids
                for item in data["tasques"]
            )
        )
        self.assertTrue(any(user["id"] == "u-pau" for user in data["usuaris"]))

    def test_deleting_last_active_employee_is_rejected(self):
        data = {
            "usuaris": [{"id": "only", "nom": "Una", "actiu": True}],
            "jornades": [],
            "tasques": [],
        }

        with self.assertRaises(ValueError):
            delete_user(data, "only")
        self.assertEqual([user["id"] for user in data["usuaris"]], ["only"])

    def test_pdf_export_creates_a4_report(self):
        data = seed_data(date(2026, 12, 6))
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "report.pdf"
            export_pdf(data, path, "Informe de prova")

            content = path.read_bytes()
            self.assertTrue(content.startswith(b"%PDF-"))
            self.assertGreater(len(content), 1000)

    def test_personal_employee_fields_are_not_exported(self):
        data = seed_data(date(2026, 12, 6))
        data["usuaris"][0].update(
            {
                "adreca": "Adreça confidencial",
                "aniversari": "1990-01-02",
                "fotoBase64": "YWJj",
            }
        )
        with tempfile.TemporaryDirectory() as folder:
            csv_path = Path(folder) / "report.csv"
            pdf_path = Path(folder) / "report.pdf"
            export_csv(data, csv_path)
            export_pdf(data, pdf_path, "Informe de prova")

            self.assertNotIn("Adreça confidencial".encode(), csv_path.read_bytes())
            self.assertNotIn("1990-01-02".encode(), csv_path.read_bytes())
            self.assertNotIn("Adreça confidencial".encode(), pdf_path.read_bytes())
            self.assertNotIn("1990-01-02".encode(), pdf_path.read_bytes())

    def test_load_rejects_invalid_json_shape(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "broken.json"
            path.write_text(json.dumps({"tasques": []}), encoding="utf-8")

            with self.assertRaises(ValueError):
                load_data(path)

    def test_pomodoro_pause_and_resume_preserve_remaining_time(self):
        timer = PomodoroTimer(1, 1, 2, 4)
        timer.start(now=100)
        self.assertIsNone(timer.tick(now=130))
        timer.toggle_pause(now=130)
        self.assertTrue(timer.paused)
        self.assertEqual(timer.remaining, 30)

        timer.toggle_pause(now=500)
        self.assertFalse(timer.paused)
        self.assertIsNone(timer.tick(now=529))
        self.assertEqual(timer.tick(now=530), "short_break")

    def test_pomodoro_selects_long_break_after_fourth_focus_block(self):
        timer = PomodoroTimer(1, 1, 2, 4)
        now = 0
        results = []
        for _ in range(4):
            timer.start(now=now)
            now += 60
            results.append(timer.tick(now=now))
            now += timer.remaining
            results.append(timer.tick(now=now))

        self.assertEqual(results, [
            "short_break", "cycle_complete",
            "short_break", "cycle_complete",
            "short_break", "cycle_complete",
            "long_break", "cycle_complete",
        ])
        self.assertEqual(timer.completed_cycles, 0)
        self.assertEqual(timer.phase, "idle")

    def test_pomodoro_reset_discards_active_cycle(self):
        timer = PomodoroTimer(25, 5, 15, 4)
        timer.start(now=10)
        timer.reset()

        self.assertEqual(timer.phase, "idle")
        self.assertFalse(timer.paused)
        self.assertEqual(timer.remaining, 0)
        self.assertIsNone(timer.tick(now=1000))


if __name__ == "__main__":
    unittest.main()
