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
        self.assertEqual((model["state"], model["until"]), ("Ocupada", ("hasta", "11:00", "")))
        self.assertEqual(model["organizer"], "Ana Gomez")

    def test_soon_ten_minutes_before(self):
        self.assertEqual(self.describe(DAY + 10 * HOUR - WARN)["state"], "Pronto")
        self.assertEqual(self.describe(DAY + 10 * HOUR - WARN - 1)["state"], "Libre")

    def test_free_until_the_next_booking_today(self):
        self.assertEqual(self.describe(DAY + 12 * HOUR)["until"], ("hasta", "15:00", ""))

    def test_free_shows_the_date_when_the_next_booking_is_another_day(self):
        model = self.describe(DAY + 17 * HOUR, [event(DAY + 5 * 86400 + 15.25 * HOUR, DAY + 5 * 86400 + 16 * HOUR)])
        self.assertEqual(model["until"], ("hasta", clock.day_label(DAY + 5 * 86400), "15:15"))

    def test_whole_day_bookings(self):
        days = [event(DAY + 2 * 86400, DAY + 5 * 86400)]
        self.assertEqual(self.describe(DAY + 12 * HOUR, days)["until"][2], "")
        inside = self.describe(DAY + 3 * 86400 + 12 * HOUR, days)
        self.assertEqual(inside["state"], "Ocupada")
        self.assertEqual(inside["until"][1], clock.day_label(DAY + 4 * 86400))
        self.assertEqual([len(blocks) for _letter, _number, blocks in self.describe(DAY, days)["week"]], [0, 0, 1, 1, 1, 0, 0])

    def test_no_bookings(self):
        model = self.describe(DAY + 12 * HOUR, [])
        self.assertEqual((model["state"], model["until"], model["agenda"]), ("Libre", ("", "sin reservas", ""), []))

    def test_the_picture_only_changes_at_transitions(self):
        before = schedule.signature(self.describe(DAY + 12 * HOUR))
        self.assertEqual(before, schedule.signature(self.describe(DAY + 13 * HOUR)))
        self.assertNotEqual(before, schedule.signature(self.describe(DAY + 15 * HOUR)))

    def test_next_change(self):
        self.assertEqual(schedule.next_change(self.events, DAY + 9 * HOUR, WARN), DAY + 10 * HOUR - WARN)
        self.assertEqual(schedule.next_change(self.events, DAY + 10.5 * HOUR, WARN), DAY + 11 * HOUR)
        self.assertEqual(schedule.next_change(self.events, DAY + 17 * HOUR, WARN), DAY + 86400)


if __name__ == "__main__":
    unittest.main()
