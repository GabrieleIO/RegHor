import csv
import json
import tempfile
import unittest
from datetime import date
from pathlib import Path

from reghor import (
    atomic_save,
    export_csv,
    export_pdf,
    load_data,
    merge_data,
    minutes_between,
    seed_data,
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

    def test_pdf_export_creates_a4_report(self):
        data = seed_data(date(2026, 12, 6))
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "report.pdf"
            export_pdf(data, path, "Informe de prova")

            content = path.read_bytes()
            self.assertTrue(content.startswith(b"%PDF-"))
            self.assertGreater(len(content), 1000)

    def test_load_rejects_invalid_json_shape(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "broken.json"
            path.write_text(json.dumps({"tasques": []}), encoding="utf-8")

            with self.assertRaises(ValueError):
                load_data(path)


if __name__ == "__main__":
    unittest.main()
