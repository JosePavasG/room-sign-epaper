"""Tests of the scheduling logic. Run on a PC: python -m unittest discover tests"""

import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "app" / "lib"))

import clock  # noqa: E402
import schedule  # noqa: E402

DAY = clock.midnight(1797350000)  # a local midnight in December 2026
HOUR = 3600
WARN = 600


def event(start, end, title="Reunión", organizer="ana gomez", guests=()):
    return {"title": title, "start": start, "end": end, "organizer": organizer, "guests": list(guests)}


class DescribeTest(unittest.TestCase):
    def setUp(self):
        self.events = [event(DAY + 10 * HOUR, DAY + 11 * HOUR), event(DAY + 15 * HOUR, DAY + 16 * HOUR, "Tarde")]

    def describe(self, now, events=None):
        return schedule.describe(self.events if events is None else events, now, WARN, "Sala")

    def test_busy_until_the_end_of_the_meeting(self):
        model = self.describe(DAY + 10.5 * HOUR)
        self.assertEqual((model["state"], model["until"]), ("Ocupada", ("hasta", "11:00 am", "")))
        self.assertEqual(model["organizer"], "Ana Gomez")

    def test_overlapping_bookings_keep_the_room_busy_until_the_last_one_ends(self):
        events = [event(DAY + 10 * HOUR, DAY + 11 * HOUR, "Primera"), event(DAY + 10 * HOUR, DAY + 11.5 * HOUR, "Segunda")]
        model = self.describe(DAY + 10.5 * HOUR, events)
        self.assertEqual((model["title"], model["until"]), ("Primera", ("ocupada hasta", "11:30 am", "")))
        events = [event(DAY + 10 * HOUR, DAY + 11 * HOUR, "Primera"), event(DAY + 10.75 * HOUR, DAY + 12 * HOUR, "Segunda")]
        self.assertEqual(self.describe(DAY + 10.5 * HOUR, events)["until"], ("hasta", "12:00 pm", ""))
        self.assertEqual(self.describe(DAY + 10.8 * HOUR, events)["until"], ("ocupada hasta", "12:00 pm", ""))
        back_to_back = [event(DAY + 10 * HOUR, DAY + 11 * HOUR), event(DAY + 11 * HOUR, DAY + 12 * HOUR)]
        self.assertEqual(self.describe(DAY + 10.5 * HOUR, back_to_back)["until"], ("hasta", "11:00 am", ""))

    def test_clash_names_every_booking_at_the_same_time(self):
        first, second = event(DAY + 10 * HOUR, DAY + 11 * HOUR, "Primera"), event(DAY + 10.5 * HOUR, DAY + 12 * HOUR, "Segunda")
        later = event(DAY + 12 * HOUR, DAY + 13 * HOUR, "Tercera")
        for hour, state in ((9.9, "Pronto"), (10.2, "Ocupada"), (10.4, "Cruce"), (10.6, "Cruce"), (11.5, "Ocupada")):
            model = self.describe(DAY + hour * HOUR, [first, second, later])
            self.assertEqual(model["state"], state, hour)
            self.assertEqual([row[2] for row in model["clash"]], ["Primera", "Segunda"] if state == "Cruce" else [])
        both = [first, event(DAY + 10 * HOUR, DAY + 12 * HOUR, "Segunda")]
        self.assertEqual(self.describe(DAY + 9.9 * HOUR, both)["until"], ("inicia", "10:00 am", ""))
        back_to_back = [first, event(DAY + 11 * HOUR, DAY + 12 * HOUR)]
        self.assertEqual(self.describe(DAY + 10.9 * HOUR, back_to_back)["state"], "Ocupada")

    def test_when_is_always_day_start_and_end(self):
        today, tomorrow = clock.day_label(DAY, False), clock.day_label(DAY + 86400, False)
        for start, end, text in ((10, 11, "10:00 – 11:00 am"), (11, 12, "11:00 am – 12:00 pm"), (0, 24, "12:00 am – 11:59 pm"),
                                 (22, 24, "10:00 – 11:59 pm"), (9, 30, "9:00 am – " + tomorrow), (0, 48, "12:00 am – " + tomorrow)):
            self.assertEqual(schedule.period(event(DAY + start * HOUR, DAY + end * HOUR)), today + " · " + text)

    def test_soon_ten_minutes_before(self):
        self.assertEqual(self.describe(DAY + 10 * HOUR - WARN)["state"], "Pronto")
        self.assertEqual(self.describe(DAY + 10 * HOUR - WARN - 1)["state"], "Libre")

    def test_free_until_the_next_booking_today(self):
        self.assertEqual(self.describe(DAY + 12 * HOUR)["until"], ("hasta", "3:00 pm", ""))

    def test_free_shows_the_date_when_the_next_booking_is_another_day(self):
        model = self.describe(DAY + 17 * HOUR, [event(DAY + 5 * 86400 + 15.25 * HOUR, DAY + 5 * 86400 + 16 * HOUR)])
        self.assertEqual(model["until"], ("hasta", clock.day_label(DAY + 5 * 86400, False), "3:15 pm"))

    def test_whole_day_bookings(self):
        days = [event(DAY + 2 * 86400, DAY + 5 * 86400)]
        self.assertEqual(self.describe(DAY + 12 * HOUR, days)["until"][2], "12:00 am")
        inside = self.describe(DAY + 3 * 86400 + 12 * HOUR, days)
        self.assertEqual(inside["state"], "Ocupada")
        self.assertEqual(inside["until"], ("hasta", clock.day_label(DAY + 4 * 86400, False), "11:59 pm"))

    def test_no_bookings(self):
        model = self.describe(DAY + 12 * HOUR, [])
        self.assertEqual((model["state"], model["until"], model["title"]), ("Libre", ("", "sin reservas", ""), ""))

    def test_the_picture_only_changes_at_transitions(self):
        before = schedule.signature(self.describe(DAY + 12 * HOUR))
        self.assertEqual(before, schedule.signature(self.describe(DAY + 13 * HOUR)))
        self.assertNotEqual(before, schedule.signature(self.describe(DAY + 15 * HOUR)))

    def test_next_change(self):
        self.assertEqual(schedule.next_change(self.events, DAY + 9 * HOUR, WARN), DAY + 10 * HOUR - WARN)
        self.assertEqual(schedule.next_change(self.events, DAY + 10.5 * HOUR, WARN), DAY + 11 * HOUR)
        self.assertEqual(schedule.next_change(self.events, DAY + 17 * HOUR, WARN), DAY + 86400)


class TitleCaseTest(unittest.TestCase):
    def test_capitalises_every_word_including_accents(self):
        self.assertEqual(schedule.title_case("SALA TECH"), "Sala Tech")
        self.assertEqual(schedule.title_case("ángela MUÑOZ ópera"), "Ángela Muñoz Ópera")
        self.assertEqual(schedule.title_case(""), "")


class TwelveHourClockTest(unittest.TestCase):
    def test_times_use_am_and_pm(self):
        self.assertEqual(clock.hhmm(DAY), "12:00 am")
        self.assertEqual(clock.hhmm(DAY + 12 * HOUR + 5 * 60), "12:05 pm")
        self.assertEqual(clock.span(DAY + 10.25 * HOUR, DAY + 10.75 * HOUR), "10:15 – 10:45 am")
        self.assertEqual(clock.span(DAY + 11.5 * HOUR, DAY + 12.5 * HOUR), "11:30 am – 12:30 pm")


if __name__ == "__main__":
    unittest.main()
