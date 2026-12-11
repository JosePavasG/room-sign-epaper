"""Tests of the battery level shown on the sign."""

import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "app" / "lib"))

import power  # noqa: E402


class PercentTest(unittest.TestCase):
    def test_ends_of_the_curve(self):
        self.assertEqual(power.percent(4350), 100)
        self.assertEqual(power.percent(4200), 100)
        self.assertEqual(power.percent(3300), 0)
        self.assertEqual(power.percent(3000), 0)

    def test_between_two_points(self):
        self.assertEqual(power.percent(3750), 40)
        self.assertEqual(power.percent(4050), 85)

    def test_never_rises_as_the_voltage_falls(self):
        levels = [power.percent(millivolts) for millivolts in range(4300, 2900, -10)]
        self.assertEqual(levels, sorted(levels, reverse=True))

    def test_no_battery(self):
        self.assertIsNone(power.percent(300))


class CellTest(unittest.TestCase):
    def test_steady_cell(self):
        self.assertEqual(power.cell_mv([3905, 3898, 3910, 3901, 3899]), 3901)

    def test_charger_without_a_cell_jumps(self):
        self.assertEqual(power.cell_mv([2946, 3326, 4537, 4561, 4574]), 0)

    def test_too_low_for_a_cell(self):
        self.assertEqual(power.cell_mv([300, 310, 305]), 0)

    def test_cell_on_the_charger_is_still_a_cell(self):
        self.assertEqual(power.cell_mv([4137, 4142, 4168]), 4142)


class ShownLevelTest(unittest.TestCase):
    def test_first_reading_is_rounded_to_a_step(self):
        self.assertEqual(power.shown_level(83, None), 85)
        self.assertEqual(power.shown_level(99, None), 100)

    def test_small_changes_keep_what_is_shown(self):
        self.assertEqual(power.shown_level(82, 85), 85)
        self.assertEqual(power.shown_level(88, 85), 85)

    def test_a_whole_step_moves_it(self):
        self.assertEqual(power.shown_level(79, 85), 80)

    def test_no_battery(self):
        self.assertIsNone(power.shown_level(None, 85))


class TrackTest(unittest.TestCase):
    def test_first_reading_is_believed(self):
        self.assertEqual(power.track(None, 0, 90), (90.0, False))

    def test_discharge_is_believed_at_once(self):
        self.assertEqual(power.track(90.0, 120, 70), (70.0, False))

    def test_plugging_the_charger_does_not_jump_to_full(self):
        estimate, charging = power.track(90.0, 120, 100)
        self.assertTrue(charging)
        self.assertAlmostEqual(estimate, 91.0)

    def test_it_reaches_full_in_the_end(self):
        estimate, _charging = power.track(90.0, 3600, 100)
        self.assertEqual(estimate, 100.0)

    def test_small_rise_is_not_called_charging(self):
        self.assertFalse(power.track(90.0, 600, 92)[1])

    def test_clock_going_backwards_does_not_lower_it(self):
        self.assertEqual(power.track(90.0, -500, 100)[0], 90.0)


if __name__ == "__main__":
    unittest.main()
