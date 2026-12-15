import unittest
from datetime import date, timedelta
from unittest.mock import patch

from app import RegHorApp, format_duration


class FakeTaskTree:
    def __init__(self, rows, selection):
        self.rows = {task_id: {"values": values} for task_id, values in rows.items()}
        self.selected = selection
        self.deleted = []
        self.inserted = []
        self.moved = []

    def heading(self, *_args, **_kwargs):
        pass

    def column(self, *_args, **_kwargs):
        pass

    def get_children(self):
        return tuple(self.rows)

    def exists(self, task_id):
        return task_id in self.rows

    def item(self, task_id, **kwargs):
        self.rows[task_id].update(kwargs)

    def insert(self, _parent, _index, iid, values):
        self.inserted.append(iid)
        self.rows[iid] = {"values": values}

    def delete(self, task_id):
        self.deleted.append(task_id)
        del self.rows[task_id]

    def move(self, task_id, _parent, _index):
        self.moved.append(task_id)


class TaskTreeRefreshTests(unittest.TestCase):
    def test_dynamic_refresh_updates_rows_without_replacing_selection(self):
        app = RegHorApp.__new__(RegHorApp)
        app.data = {
            "tipusTasques": [{"id": "type-1", "nomCa": "General", "nomEs": "General"}]
        }
        app.language = "ca"
        app.recent_filter = None
        app.date_time_format = "european"
        app.task_sort_column = None
        app.task_sort_descending = False
        app.today_tasks = lambda: [
            {
                "id": "task-1",
                "tipusTascaId": "type-1",
                "horaInici": "09:00",
                "horaFi": None,
                "duradaMinuts": 0,
                "descripcio": "Tasca seleccionada",
            },
            {
                "id": "task-2",
                "tipusTascaId": "type-1",
                "horaInici": "08:00",
                "horaFi": "08:30",
                "duradaMinuts": 30,
                "descripcio": "Tasca acabada",
            },
        ]
        app.tr = lambda key: key
        app.duration = lambda _start, _end: 5
        app.task_tree = FakeTaskTree(
            {"task-1": (), "task-2": ()},
            selection=("task-1",),
        )

        app._render_task_tree(dynamic_only=True)

        self.assertEqual(app.task_tree.selected, ("task-1",))
        self.assertEqual(app.task_tree.deleted, [])
        self.assertEqual(app.task_tree.inserted, [])
        self.assertEqual(app.task_tree.moved, [])
        self.assertEqual(
            app.task_tree.rows["task-1"]["values"][3],
            "Tasca seleccionada",
        )


class DateRangeTests(unittest.TestCase):
    class Variable:
        def __init__(self, value=""):
            self.value = value

        def get(self):
            return self.value

        def set(self, value):
            self.value = value

    class PeriodBox:
        def __init__(self, index):
            self.index = index

        def current(self, index=None):
            if index is not None:
                self.index = index
            return self.index

    def test_selecting_a_preset_updates_the_visible_date_range(self):
        app = RegHorApp.__new__(RegHorApp)
        app.period_key = "today"
        app.period_box = self.PeriodBox(1)
        app.date_time_format = "iso"
        app.custom_start_var = self.Variable()
        app.custom_end_var = self.Variable()
        app.refresh_analytics = lambda: None

        app.on_period_change()

        self.assertEqual(app.period_key, "week")
        self.assertEqual(
            app.custom_start_var.get(),
            (date.today() - timedelta(days=6)).isoformat(),
        )
        self.assertEqual(app.custom_end_var.get(), date.today().isoformat())

    def test_custom_range_reverses_dates_and_selects_custom_period(self):
        app = RegHorApp.__new__(RegHorApp)
        app.period_key = "today"
        app.period_box = self.PeriodBox(0)
        app.date_time_format = "iso"
        app.custom_start_var = self.Variable("2026-12-07")
        app.custom_end_var = self.Variable("2026-12-01")
        app.refresh_analytics = lambda: None

        app.on_custom_date_change()

        self.assertEqual(app.period_key, "custom")
        self.assertEqual(app.period_box.index, 7)
        self.assertEqual(app.custom_start_var.get(), "2026-12-01")
        self.assertEqual(app.custom_end_var.get(), "2026-12-07")


class SettingsNavigationTests(unittest.TestCase):
    class Notebook:
        def __init__(self, selected):
            self.selected = selected

        def index(self, _tab):
            return self.selected

        def select(self, tab):
            self.selected = int(tab)

    def test_invalid_settings_are_kept_selected_when_switching_internal_tabs(self):
        app = RegHorApp.__new__(RegHorApp)
        app.settings_notebook = self.Notebook(selected=1)
        app.settings_tab_keys = ("settings", "pomodoro_tab")
        app._last_settings_tab = 0
        app._restoring_settings_tab = False
        app._validate_settings_tab = lambda _index: False

        app._on_settings_tab_changed()

        self.assertEqual(app.settings_notebook.selected, 0)
        self.assertEqual(app._last_settings_tab, 0)

    def test_invalid_settings_prevent_main_navigation(self):
        app = RegHorApp.__new__(RegHorApp)
        app.view = "settings"
        app._last_settings_tab = 4
        app._validate_settings_tab = lambda _index: False

        app.show_view("analytics")

        self.assertEqual(app.view, "settings")


class CalendarTests(unittest.TestCase):
    def test_calendar_month_has_every_day_aligned_from_monday(self):
        app = RegHorApp.__new__(RegHorApp)
        app.calendar_month = date(2026, 2, 1)

        weeks = app._calendar_month_weeks()

        self.assertEqual(sum(day > 0 for week in weeks for day in week), 28)
        self.assertEqual(weeks[0][-1], 1)
        self.assertTrue(all(len(week) == 7 for week in weeks))

    def test_calendar_totals_use_selected_users_journey_and_pause_time(self):
        app = RegHorApp.__new__(RegHorApp)
        app.current_user_id = "user-1"
        app.selected_calendar_date = date(2026, 2, 1)
        app.data = {
            "jornades": [
                {
                    "id": "day-1",
                    "usuariId": "user-1",
                    "data": "2026-02-01",
                }
            ],
            "tasques": [
                {
                    "id": "task-1",
                    "usuariId": "user-1",
                    "jornadaId": "day-1",
                    "horaInici": "09:00",
                    "horaFi": "09:45",
                    "duradaMinuts": 45,
                    "pauses": [],
                },
                {
                    "id": "task-2",
                    "usuariId": "user-2",
                    "jornadaId": "day-1",
                    "horaInici": "09:00",
                    "horaFi": "10:00",
                    "duradaMinuts": 60,
                    "pauses": [],
                },
            ],
        }
        journey = {
            "horaIniciJornada": "09:00",
            "horaFiJornada": "17:00",
            "pauses": [{"inici": "12:00", "fi": "13:00"}],
        }

        self.assertEqual(RegHorApp._journey_worked_minutes(journey), 420)
        self.assertEqual(app._calendar_assigned_minutes(), 45)


class DashboardActionTests(unittest.TestCase):
    def test_durations_use_hours_and_minutes_even_when_empty(self):
        self.assertEqual(format_duration(0), "0 h 00 mn")
        self.assertEqual(format_duration(125), "2 h 05 mn")

    def test_empty_daily_chart_uses_zero_minutes_not_a_fixed_hour_value(self):
        class FakeCanvas:
            master = object()

            def delete(self, _tag):
                pass

        class FakeLegend:
            def pack(self, **_kwargs):
                pass

            def destroy(self):
                pass

        app = RegHorApp.__new__(RegHorApp)
        app.personal_chart = FakeCanvas()
        app.personal_legend = FakeLegend()
        app._today_distribution = lambda: []
        recorded = []
        app._draw_donut = lambda _canvas, values, minutes: recorded.append(
            (values, minutes)
        )

        with patch("app.tk.Frame", return_value=FakeLegend()):
            app._render_personal_chart()

        self.assertEqual(recorded, [([], 0)])

    def test_task_toggle_finishes_an_active_task(self):
        app = RegHorApp.__new__(RegHorApp)
        app.active_task = lambda: {"id": "active"}
        finished = []
        app.finish_active_task = lambda: finished.append(True)
        app.start_task_entry = lambda: self.fail("should not start another task")

        app.toggle_task()

        self.assertEqual(finished, [True])

    def test_journey_toggle_starts_or_finishes_based_on_current_state(self):
        app = RegHorApp.__new__(RegHorApp)
        current_day = {"value": None}
        actions = []
        app.today_journey = lambda: current_day["value"]
        app.start_journey = lambda: actions.append("start")
        app.finish_journey = lambda: actions.append("finish")

        app.toggle_journey()
        current_day["value"] = {"estat": "en_curs"}
        app.toggle_journey()

        self.assertEqual(actions, ["start", "finish"])

    def test_pomodoro_toggle_starts_or_resets(self):
        app = RegHorApp.__new__(RegHorApp)
        app.pomodoro = type("Timer", (), {"phase": "idle"})()
        actions = []
        app.start_pomodoro = lambda: actions.append("start")
        app.reset_pomodoro = lambda: actions.append("reset")

        app.toggle_pomodoro_timer()
        app.pomodoro.phase = "work"
        app.toggle_pomodoro_timer()

        self.assertEqual(actions, ["start", "reset"])

    def test_task_date_reuses_or_creates_a_finished_journey(self):
        app = RegHorApp.__new__(RegHorApp)
        app.data = {"jornades": []}

        first = app._journey_for_task_date(
            "user-1", "2026-12-01", "09:00", "10:00"
        )
        second = app._journey_for_task_date(
            "user-1", "2026-12-01", "11:00", "12:00"
        )

        self.assertIs(first, second)
        self.assertEqual(len(app.data["jornades"]), 1)
        self.assertEqual(first["estat"], "finalitzada")
        self.assertEqual(first["data"], "2026-12-01")
