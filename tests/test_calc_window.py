"""Exercise Calc commands whose UNO lookup completes after the active document changes."""

from types import SimpleNamespace
import unittest
from unittest.mock import Mock

from test_office_worker import load_class


class CalcWindowTests(unittest.TestCase):
    def setUp(self):
        app_class = load_class("__init__.py", "AppModule", {
            "SofficeAppModule": object,
            "script": lambda **_kwargs: lambda method: method,
            "_": lambda text: text,
            "CATEGORY": "test",
            "SAY_ALL_OPTIONS": {},
            "DIRECTIONS": {"rightArrow": (1, 0)},
            "SYSTEM_WIN32": 1,
            "winUser": SimpleNamespace(GA_ROOT=2, getAncestor=lambda window, _: {11: 10}.get(window, window)),
        })
        self.app = app_class.__new__(app_class)
        self.app.kind = "calc"
        self.app.window = 11
        self.app.calc = SimpleNamespace(move=Mock())
        self.app._submit_view = Mock()
        self.gesture = SimpleNamespace(mainKeyName="rightArrow")

    def run_command(self, window):
        container = Mock()
        container.getWindowHandle.return_value = window
        controller = Mock()
        controller.getFrame.return_value.getContainerWindow.return_value = container
        document = SimpleNamespace(kind="calc", controller=controller)
        office = SimpleNamespace(current=lambda: document)
        self.app._grid_move(self.gesture)
        action = self.app._submit_view.call_args[0][0]
        action(office)
        container.getWindowHandle.assert_called_once_with((), 1)
        return document

    def test_gesture_never_moves_a_different_workbook(self):
        with self.assertRaisesRegex(LookupError, "window has changed"):
            self.run_command(20)
        self.app.calc.move.assert_not_called()

    def test_writable_workbook_is_identified_by_its_root_window(self):
        document = self.run_command(10)
        self.app.calc.move.assert_called_once_with(document, 11, 1, 0)
