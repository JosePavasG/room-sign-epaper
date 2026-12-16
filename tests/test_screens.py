"""Tests that nothing is drawn outside its card, and that the simulator runs the board's program.

Run on a PC: python -m unittest discover tests (the simulator needs Pillow)
"""

import os
import pathlib
import shutil
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "tools" / "sim"), str(ROOT / "app" / "lib")]

import bitfont  # noqa: E402
import clock  # noqa: E402
import dashboard  # noqa: E402
import framebuf  # noqa: E402
import schedule  # noqa: E402

DAY = clock.midnight(1797350000)  # a local midnight in December 2026
HOUR = 3600
TITLES = ("Comité", "SEH-Customer Success", "Revisión trimestral de firmware de la báscula SmartWeight con el equipo de campo",
          "Electroencefalografistas-Interinstitucionales", "W" * 60)
PEOPLE = (["Ana Gómez"], ["Ana María Restrepo", "Carlos Mesa", "Laura Ríos", "Sergio Luna", "Camilo Vargas", "Marta Vélez"] * 3, ["w" * 60])
SPANS = ((11, 12), (10, 10.5), (6 * 24 + 11, 6 * 24 + 12), (6 * 24 + 10.5, 7 * 24 + 12.5), (24, 72))  # hours from DAY


class Screens(unittest.TestCase):
    def setUp(self):
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(ROOT / "app")
        dashboard._fonts.clear()
        self.texts = []
        draw = bitfont.Font.draw

        def spy(font, target, text, x, y, colour):
            end = draw(font, target, text, x, y, colour)
            self.texts.append((text, x, y, end, y + font.height))
            return end
        bitfont.Font.draw = spy
        self.addCleanup(setattr, bitfont.Font, "draw", draw)

    def paint(self, paint):
        self.texts.clear()
        paint(framebuf.FrameBuffer(bytearray(400 * 300 // 8), 400, 300))
        for text, x, _y, end, _bottom in self.texts:
            self.assertGreaterEqual(x, dashboard.LEFT, text)
            self.assertLessEqual(end, dashboard.RIGHT, text)
        card = [entry for entry in self.texts if entry[2] >= dashboard.CARD_TOP]
        for text, x, _y, end, bottom in card:
            self.assertGreaterEqual(x, dashboard.LEFT + dashboard.CARD_PAD, text)
            self.assertLessEqual(end, dashboard.RIGHT - dashboard.CARD_PAD, text)
            self.assertLessEqual(bottom, dashboard.CARD_TOP + dashboard.CARD_HEIGHT, text)
        top = [entry for entry in self.texts if 32 <= entry[2] < dashboard.CARD_TOP]
        for text, x, _y, _end, _bottom in top[1:]:  # the big word is drawn first
            self.assertGreater(x, top[0][3], text)

    def test_every_booking_stays_inside(self):
        for title in TITLES:
            for names in PEOPLE:
                for start, end in SPANS:
                    booking = {"title": title, "start": DAY + start * HOUR, "end": DAY + end * HOUR, "organizer": names[0], "guests": names[1:]}
                    for now in (DAY + 9 * HOUR, booking["start"] - 300, booking["start"] + 60):
                        with self.subTest(title=title, people=len(names), start=start, now=now):
                            model = schedule.describe([booking], now, 600, "Sala Tech")
                            model["battery"] = (100, False)
                            self.paint(lambda target: dashboard.draw(target, model))
                            if names is not PEOPLE[1]:
                                continue
                            rows, more = schedule.listing([booking], now, dashboard.LIST_ROWS)
                            self.paint(lambda target: dashboard.draw_agenda(target, "Sala Tech", "mié 22 dic", True, rows, more, (100, False)))

    def test_period_of_another_day_is_shown_whole(self):
        booking = {"title": "SEH-Customer Success", "start": DAY + 155 * HOUR, "end": DAY + 156 * HOUR, "organizer": "Ana", "guests": []}
        model = schedule.describe([booking], DAY + 10 * HOUR, 600, "Sala Tech")
        self.paint(lambda target: dashboard.draw(target, model))
        self.assertIn(model["period"], [entry[0] for entry in self.texts])

    def test_notices_fit(self):
        for date in ("mié 30 dic", ""):
            self.paint(lambda target: dashboard.draw_unknown(target, "Sala Tech", date, (100, False)))
        self.paint(lambda target: dashboard.draw(target, schedule.describe([], DAY, 600, "Sala Tech")))
        self.paint(lambda target: dashboard.draw_agenda(target, "Sala Tech", "mié 30 dic", True, [], 0))

    def test_the_alert_names_the_bookings(self):
        for count in range(2, 6):
            bookings = [{"title": "Reserva {} ".format(number) + TITLES[2], "start": DAY + 10 * HOUR, "end": DAY + (11 + number) * HOUR,
                         "organizer": "Ana Gómez", "guests": PEOPLE[1]} for number in range(count)]
            model = schedule.describe(bookings, DAY + 10.5 * HOUR, 600, "Sala Tech")
            self.paint(lambda target: dashboard.draw(target, model))
            shown = sum(entry[0].startswith("Reserva ") for entry in self.texts)
            self.assertEqual(shown, min(count, dashboard.CLASH_ROWS))

    def test_dates_of_every_day_use_one_type_and_fit(self):
        limit = dashboard.RIGHT - dashboard.CARD_PAD - (dashboard.LEFT + dashboard.CARD_PAD + dashboard.KICKER_WIDTH + 10)
        for day in range(31):
            for start, end in ((10, 12), (10.5, 12.5), (9.75, 22.75), (10, 60)):
                text = schedule.period({"start": DAY + (day * 24 + start) * HOUR, "end": DAY + (day * 24 + end) * HOUR})
                self.assertLessEqual(dashboard.font("title_small").width(text), limit, text)

    def test_agenda_columns_line_up_and_times_are_whole(self):
        def booking(start, end, title, who):
            return {"title": title, "start": DAY + start * HOUR, "end": DAY + end * HOUR, "organizer": who, "guests": []}
        events = [booking(9, 11, "Comité", "Ana Gómez"), booking(10, 60.5, "Feria", "Laura Ríos"), booking(15, 16, "Demo", "")]
        for week in range(1, 4):
            events += [booking(week * 168 + 11, week * 168 + 12, "SEH-Customer Success", "Alejandra Restrepo"),
                       booking(week * 168 + 15.25, week * 168 + 16, "Follow-up SmartWeight", "Ana Gómez")]
        for source in (events, events[3:], events[2:]):
            rows, more = schedule.listing(source, DAY + 10.2 * HOUR, dashboard.LIST_ROWS)
            self.paint(lambda target: dashboard.draw_agenda(target, "Sala Tech", "mié 16 dic", True, rows, more, (85, False)))
            lines = {}
            for text, x, y, end, _bottom in self.texts:
                if y >= dashboard.CARD_TOP and text:
                    lines.setdefault(y, []).append((x, end, text))
            for (day, hour), *_rest in rows:
                self.assertTrue(any(day in [cell[2] for cell in line] and (not hour or hour in [cell[2] for cell in line]) for line in lines.values()))
            for line in lines.values():
                for (_x, end, text), (following, _end, _text) in zip(line, line[1:]):
                    self.assertGreater(following, end, text)
            full = [line for line in lines.values() if len(line) == 4]
            self.assertEqual(len({tuple(cell[0] for cell in line) for line in full}), 1)


class Simulator(unittest.TestCase):
    def board_class(self):
        """The virtual board, with the working folder ready for it."""
        try:
            from virtual_board import VirtualBoard
        except ImportError:
            self.skipTest("Pillow is not installed")
        import sign_secrets_example
        before = dict(sys.modules)
        self.addCleanup(lambda: (sys.modules.clear(), sys.modules.update(before)))
        sys.modules["sign_secrets"] = sign_secrets_example
        self.addCleanup(os.chdir, os.getcwd())
        folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, folder)
        for name in ("fonts", "assets"):
            shutil.copytree(ROOT / "app" / name, pathlib.Path(folder) / name)
        os.chdir(folder)
        return VirtualBoard

    def test_wakes_paints_and_answers_the_keys(self):
        VirtualBoard = self.board_class()
        booking = {"title": "Comité", "start": DAY + 11 * HOUR, "end": DAY + 12 * HOUR, "organizer": "Ana", "guests": []}
        pictures = []
        board = VirtualBoard(ROOT / "app", pictures.append, lambda: {"room": "SALA", "events": [booking]}, DAY + 10 * HOUR, refresh_s=0)
        board.cycle()  # asks the calendar
        board.wait_for_wake()
        board.cycle()  # paints
        self.assertEqual(len(pictures), 1)
        self.assertTrue(board.panel.asleep)
        board.press(2)
        board.wait_for_wake()
        board.cycle()
        self.assertEqual(len(pictures), 2)
        self.assertNotEqual(pictures[0].tobytes(), pictures[1].tobytes())
        board.skip()
        board.wait_for_wake()
        board.cycle()
        self.assertEqual(len(pictures), 2)  # nothing changed: the panel is left alone

    def test_never_says_free_until_the_calendar_answers(self):
        VirtualBoard = self.board_class()
        pictures, down = [], [True]

        def feed():
            if down[0]:
                raise OSError("no connection")
            return {"room": "SALA", "events": []}

        board = VirtualBoard(ROOT / "app", pictures.append, feed, DAY + 10 * HOUR, refresh_s=0)

        def run_until(count):
            for _ in range(40):
                board.cycle()
                if len(pictures) == count:
                    return
                board.skip()
                board.wait_for_wake()
            self.fail("the sign did not paint picture {}".format(count))

        run_until(1)
        down[0] = False
        run_until(2)  # by itself, without any key
        self.assertNotEqual(pictures[0].tobytes(), pictures[1].tobytes())

    def test_a_network_without_internet_gives_way_to_the_next_and_is_named(self):
        VirtualBoard = self.board_class()
        board = VirtualBoard(ROOT / "app", lambda _picture: None, lambda: {}, DAY + 10 * HOUR, refresh_s=0)
        board.cycle()
        import net
        import sign
        good, on = {"room": "SALA", "events": []}, []

        def connections(names):
            for name in names:
                on.append(name)
                yield name

        def get_json(_url):
            if on[-1] in dead:
                raise OSError("no internet")
            return good

        real = net.connections, net.get_json
        self.addCleanup(lambda: (setattr(net, "connections", real[0]), setattr(net, "get_json", real[1])))
        net.get_json = get_json
        for dead, names, answered, shown in (
                ((), ("Main", "Spare"), True, "Main"),
                (("Main",), ("Main", "Spare"), True, "Spare"),
                (("Main", "Spare"), ("Main", "Spare"), False, "Spare, sin datos"),
                ((), (), False, "sin conexión")):
            net.connections = lambda _networks: connections(names)
            state = {"wifi": "Old", "rssi": 0, "fails": 0}
            self.assertEqual(sign.check_calendar(state)[1], answered)
            self.assertEqual(sign.wifi_fact(state), shown)


if __name__ == "__main__":
    unittest.main()
