"""Tests of the Wi-Fi scan, with a pretend radio."""

import pathlib
import sys
import threading
import time
import types
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "app" / "lib"))

import net  # noqa: E402


class SlowRadio:
    """A radio whose scan takes a while, as the real one does."""

    def __init__(self, error=None):
        self.error = error
        self.scanning = threading.Event()
        self.thread = None

    def scan(self):
        self.thread = threading.get_ident()
        self.scanning.set()
        time.sleep(0.3)
        self.scanning.clear()
        if self.error:
            raise self.error
        return [(b"Office", b"", 1, -50, 3, False)]


class ScanTest(unittest.TestCase):
    def test_the_program_keeps_running_during_the_scan(self):
        radio, turns = SlowRadio(), []
        real_sleep = time.sleep

        def sleep(seconds):
            if threading.get_ident() == main and radio.scanning.is_set():
                turns.append(seconds)  # here the board attends its keys and its USB port
            real_sleep(seconds)

        main = threading.get_ident()
        time.sleep = sleep
        self.addCleanup(setattr, time, "sleep", real_sleep)
        self.assertEqual(net.scan(radio)[0][0], b"Office")
        self.assertNotEqual(radio.thread, main)
        self.assertGreater(len(turns), 2)

    def test_a_radio_that_fails_is_reported(self):
        for error in (OSError("radio"), RuntimeError("other")):
            with self.assertRaises(OSError):
                net.scan(SlowRadio(error))

    def test_without_room_for_a_thread_it_scans_anyway(self):
        import _thread
        real = _thread.start_new_thread

        def full(*_args):
            raise OSError("can't create thread")

        _thread.start_new_thread = full
        self.addCleanup(setattr, _thread, "start_new_thread", real)
        self.assertEqual(len(net.scan(SlowRadio())), 1)


class NetworkOrderTest(unittest.TestCase):
    def test_the_first_network_listed_wins_over_a_stronger_spare(self):
        tried = []

        class Station:
            def active(self, _on):
                pass

            def scan(self):
                return [(b"Spare", b"", 1, -40, 3, False), (b"Main", b"", 1, -75, 3, False), (b"Other", b"", 1, -30, 3, False)]

            def disconnect(self):
                pass

            def connect(self, name, _password):
                tried.append(name)

            def isconnected(self):
                return True

        sys.modules["network"] = types.SimpleNamespace(STA_IF=0, WLAN=lambda _interface: Station())
        self.addCleanup(sys.modules.pop, "network")
        self.assertEqual(next(net.connections((("Main", "x"), ("Absent", "x"), ("Spare", "x")))), "Main")
        self.assertEqual(tried, ["Main"])
        self.assertEqual(list(net.connections((("Main", "x"), ("Absent", "x"), ("Spare", "x")))), ["Main", "Spare"])


if __name__ == "__main__":
    unittest.main()
