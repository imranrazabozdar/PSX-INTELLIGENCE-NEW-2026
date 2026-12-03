"""Trade simulation: stop-first on ambiguous bars, circuit locks, EOD or N-day hold."""
import numpy as np


def simulate(o, h, l, c, day_id, lock_dn, j0, entry, stop, target, same_bar, hold_days, half=None):
    """Walk bars after entry (or from the entry bar itself when same_bar, e.g. intrabar fills).
    target None = no target (exit at stop / end). half = price where 50% is taken (stop then moves to breakeven).
    Returns (exit_px_avg, exit_idx, reason, locked_stop_events)."""
    n = len(c); last_day = day_id[j0] + hold_days - 1
    st, taken, part, locks = stop, False, 0.0, 0
    j = j0 if same_bar else j0 + 1
    while j < n and day_id[j] <= last_day:
        if l[j] <= st:
            if lock_dn[j]: locks += 1; j += 1; continue     # locked at lower circuit: cannot sell this bar
            px = min(o[j], st) if o[j] < st else st
            return (0.5 * part + 0.5 * px if taken else px), j, ("BE" if taken and st == entry else "STOP"), locks
        if half is not None and not taken and h[j] >= half:
            taken, part, st = True, half, max(st, entry)
        if target is not None and h[j] >= target and not (j == j0 and same_bar):
            px = target
            return (0.5 * part + 0.5 * px if taken else px), j, "TARGET", locks
        if j + 1 >= n or day_id[j + 1] > last_day:
            return (0.5 * part + 0.5 * c[j] if taken else c[j]), j, ("EOD" if hold_days == 1 else "TIME"), locks
        j += 1
    j = min(j, n - 1)
    return (0.5 * part + 0.5 * c[j] if taken else c[j]), j, "END", locks
