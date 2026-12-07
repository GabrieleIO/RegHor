import unittest

from app import RegHorApp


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
