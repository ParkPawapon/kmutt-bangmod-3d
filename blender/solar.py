"""Approximate solar direction at the Bangmod model origin, angles in radians.

NOAA fractional-year series, geometric elevation without refraction.
https://gml.noaa.gov/grad/solcalc/solareqns.PDF
"""

from calendar import isleap
from datetime import datetime, timedelta, timezone
from math import asin, atan2, cos, pi, radians, sin

THAILAND = timezone(timedelta(hours=7))
DAYLIGHT = datetime(2026, 11, 19, 9, 30, tzinfo=THAILAND)


def direction(moment, longitude, latitude):
    if moment.utcoffset() is None:
        raise ValueError("Include the UTC offset in the lighting time")
    local = moment.astimezone(THAILAND)
    hour = local.hour + local.minute / 60 + local.second / 3600
    day = local.timetuple().tm_yday
    g = 2 * pi * (day - 1 + (hour - 12) / 24) / (365 + isleap(local.year))
    eq = 229.18 * (
        0.000075
        + 0.001868 * cos(g)
        - 0.032077 * sin(g)
        - 0.014615 * cos(2 * g)
        - 0.040849 * sin(2 * g)
    )
    dec = (
        0.006918
        - 0.399912 * cos(g)
        + 0.070257 * sin(g)
        - 0.006758 * cos(2 * g)
        + 0.000907 * sin(2 * g)
        - 0.002697 * cos(3 * g)
        + 0.00148 * sin(3 * g)
    )
    ha = radians(15 * (hour - 7 - 12) + longitude + eq / 4)
    lat = radians(latitude)
    east = -cos(dec) * sin(ha)
    north = cos(lat) * sin(dec) - sin(lat) * cos(dec) * cos(ha)
    elevation = asin(sin(lat) * sin(dec) + cos(lat) * cos(dec) * cos(ha))
    # Grid convergence near the central meridian of UTM 47N (99 degrees E).
    convergence = atan2(
        sin(radians(longitude - 99)) * sin(lat), cos(radians(longitude - 99))
    )
    # Cycles Nishita rotation is counterclockwise from +Y (grid north).
    return elevation, (convergence - atan2(east, north)) % (2 * pi)
