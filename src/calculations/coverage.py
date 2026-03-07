from __future__ import annotations

from datetime import date
from typing import Dict, List

from src.calculations.calendar_utils import is_holiday_week, weekly_range
from src.models import CoverageAlert, LeaveAssignment


def detect_coverage_gaps(
    start_date: date,
    end_date: date,
    leave_assignments: List[LeaveAssignment],
    childcare_by_month: Dict[str, Dict],
    holiday_ranges: List[Dict[str, str]],
) -> List[CoverageAlert]:
    alerts: List[CoverageAlert] = []
    leave_map = {a.week_start: a for a in leave_assignments}

    for week in weekly_range(start_date, end_date):
        month = f"{week.year:04d}-{week.month:02d}"
        c = childcare_by_month.get(month, {"daycare_days": 0, "bso_days": 0})
        leave = leave_map.get(week)
        father_free = leave and leave.father_type != "None" and leave.father_pct >= 80
        mother_free = leave and leave.mother_type != "None" and leave.mother_pct >= 80

        if is_holiday_week(week, holiday_ranges) and c.get("bso_days", 0) > 0 and c.get("bso_mode", "schoolweken") == "schoolweken":
            alerts.append(CoverageAlert(month=month, level="warning", message="School holiday week with schoolweken BSO package may require extra coverage."))

        if c.get("daycare_days", 0) == 0 and c.get("bso_days", 0) == 0 and not father_free and not mother_free:
            alerts.append(CoverageAlert(month=month, level="error", message="No childcare and both parents expected to work."))

    return alerts
