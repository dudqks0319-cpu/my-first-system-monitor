"""Run without opening a native menu using python3 -m unittest."""
import importlib.util
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import psutil


class App:
    def __init__(self, name, title, quit_button):
        self.title = title


class MenuItem:
    def __init__(self, title, callback=None):
        self.title = title
        self.callback = callback


class Timer:
    def __init__(self, callback, interval):
        self.interval = interval
        self.running = False

    def start(self):
        self.running = True

    def stop(self):
        self.running = False


def make_app():
    ui = SimpleNamespace(App=App, MenuItem=MenuItem, Timer=Timer)
    spec = importlib.util.spec_from_file_location(
        "monitor_fixture", Path(__file__).with_name("system_monitor.py")
    )
    module = importlib.util.module_from_spec(spec)
    with patch.dict("sys.modules", rumps=ui):
        spec.loader.exec_module(module)
    return module.SystemMonitorApp()


class TestMonitor(unittest.TestCase):
    def test_first_reading_and_compact_mode(self):
        with patch.object(psutil, "cpu_percent", side_effect=[0.0, 41.2, 60.1]):
            app = make_app()
            self.assertIn("준비 중", app.title)
            app.update_stats(None)
            self.assertEqual(app.title, "CPU 41%")
            app.update_stats(None)
            self.assertIn("최고 60%", app.trend_row.title)
            app.mode.callback(app.mode)
            self.assertIn("RAM", app.title)
            self.assertIn("디스크", app.title)

    def test_disk_failure_keeps_cpu(self):
        with patch.object(psutil, "disk_usage", side_effect=OSError), \
                patch.object(psutil, "cpu_percent", return_value=14.0):
            app = make_app()
            app.update_stats(None)
            self.assertIn("측정 불가", app.disk_row.title)
            self.assertIn("14%", app.cpu_row.title)
            self.assertIn("GB", app.memory_row.title)

    def test_pause_change_rate_resume(self):
        app = make_app()
        app.pause.callback(app.pause)
        app.slow.callback(app.slow)
        self.assertFalse(app.timer.running)
        self.assertEqual(app.timer.interval, 10)
        app.pause.callback(app.pause)
        self.assertTrue(app.timer.running)
        self.assertIn("준비 중", app.title)
        app.fast.callback(app.fast)
        self.assertEqual(app.timer.interval, 2)


if __name__ == "__main__":
    unittest.main()
