"""Battery level of the sign, worked out from the voltage of its single lithium cell."""

# Resting voltage (mV) of a lithium polymer cell against charge left (%). The curve is flat in
# the middle, so the figure is a guide and not a measurement.
CURVE = ((4200, 100), (4100, 90), (4000, 80), (3900, 65), (3800, 50), (3700, 30), (3600, 15), (3500, 5), (3300, 0))
NO_BATTERY_MV = 2500  # a reading under this means no cell is connected
STEADY_MV = 400       # readings of a real cell stay well inside this spread; without one they jump over 1.5 V
SAMPLES = 32          # readings taken 2 ms apart: long enough to see the charger switch on and off
STEP = 5              # the sign shows the level in steps, so it is not repainted for every small change


def cell_mv(readings):
    """The voltage at the battery input (median of the readings, mV), or 0 when they show there is no cell."""
    ordered = sorted(readings)
    middle = ordered[len(ordered) // 2]
    if ordered[-1] - ordered[0] > STEADY_MV or middle < NO_BATTERY_MV:
        return 0
    return int(middle)


def percent(millivolts):
    """Charge left, 0 to 100, or None when there is no battery to read."""
    if millivolts < NO_BATTERY_MV:
        return None
    if millivolts >= CURVE[0][0]:
        return 100
    for (high_mv, high), (low_mv, low) in zip(CURVE, CURVE[1:]):
        if millivolts >= low_mv:
            return int(round(low + (high - low) * (millivolts - low_mv) / (high_mv - low_mv)))
    return 0


def shown_level(level, shown):
    """The level to print, given the one printed now (None if none). It moves only when the cell has
    drifted a whole step away, so a reading that wobbles around a boundary does not repaint the panel."""
    if level is None:
        return None
    if shown is not None and abs(level - shown) < STEP:
        return shown
    return min(100, int(level / STEP + 0.5) * STEP)


# While a cell charges, the charger holds its voltage up, so the voltage reads as full long before
# the cell is. A cell left alone never gains charge, so a reading above the last estimate means it
# is charging, and the estimate is then let up only as fast as a charger could really fill it.
CHARGE_PERCENT_PER_HOUR = 30  # assumed: about 600 mA into the 2000 mAh cell. Not measured.
CHARGING_MARGIN = 5           # the reading must be this far above the estimate to call it charging


def track(estimate, elapsed_s, measured):
    """New estimate of the charge left (percent, a float) and whether the cell is being charged.

    `estimate` is the one made `elapsed_s` seconds ago (None when there is none) and `measured` is
    what the voltage says now. Going down the voltage is believed at once; going up it is not."""
    if estimate is None or measured <= estimate:
        return float(measured), False
    risen = estimate + max(0, elapsed_s) * CHARGE_PERCENT_PER_HOUR / 3600
    return min(float(measured), risen), measured - estimate >= CHARGING_MARGIN
