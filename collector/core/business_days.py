"""Japanese government business days, used to judge how fresh procurement notices must be."""
from datetime import timedelta

# National holidays from the Cabinet Office list
# (https://www8.cao.go.jp/chosei/shukujitsu/syukujitsu.csv). Add a year when it
# is published; a missing year only makes the freshness audit stricter.
NATIONAL_HOLIDAYS = frozenset({
    '2026-01-01', '2026-01-12', '2026-02-11', '2026-02-23', '2026-03-20', '2026-04-29', '2026-05-03', '2026-05-04', '2026-05-05', '2026-05-06', '2026-07-20', '2026-08-11', '2026-09-21', '2026-09-22', '2026-09-23', '2026-10-12', '2026-11-03', '2026-11-23',
    '2027-01-01', '2027-01-11', '2027-02-11', '2027-02-23', '2027-03-21', '2027-03-22', '2027-04-29', '2027-05-03', '2027-05-04', '2027-05-05', '2027-07-19', '2027-08-11', '2027-09-20', '2027-09-23', '2027-10-11', '2027-11-03', '2027-11-23',
})


def is_government_holiday(day):
    """Weekends, national holidays and the 12/29-1/3 closure (行政機関の休日)."""
    month_day = (day.month, day.day)
    return (day.weekday() >= 5 or month_day >= (12, 29) or month_day <= (1, 3)
            or day.isoformat() in NATIONAL_HOLIDAYS)


def expected_notice_date(now_jst):
    """Oldest acceptable date of the newest notice at this Japan time.

    Before noon the daytime refresh may not have finished, so one more day is allowed.
    """
    expected = now_jst.date() - timedelta(days=2 if now_jst.hour < 12 else 1)
    while is_government_holiday(expected):
        expected -= timedelta(days=1)
    return expected
