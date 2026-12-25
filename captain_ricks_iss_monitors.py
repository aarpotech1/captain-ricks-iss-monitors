"""CAPTAIN RICK'S INTERNATIONAL SPACE STATION MONITORS — an AARPOTECH
program, named and built at Captain Rick's word (2026-12-23).

A bank of monitors that watch the International Space Station with
real, live, free data — no keys, nothing paid, nothing stored up and
dressed as live:

* LIVE POSITION — the station's position read live from the free
  wheretheiss.at service, cross-checked against the program's own
  orbital math run on CelesTrak's free two-line elements. Altitude,
  velocity, footprint, daylight or eclipse, and the distance from
  home (Holt/Lansing, Michigan).
* LIVE FEED — NASA's own live video from the station, through NASA's
  official links only, carried in Captain Rick's own player frame.
  The panel holds that window; this core names the links.
* CREW ABOARD — who is on the station right now, from Launch
  Library's free HTTPS ISS expedition roster, named as the source
  reports. If that roster cannot be reached, a second HTTPS crew
  list is tried; if neither answers, the program says so and
  prints no names.
* PASSES OVER HOME — the station's coming passes over home, computed
  by this program from CelesTrak's TLE with real orbital math (an
  SGP4 propagator written for this program), times in America/Detroit.

Honesty, the house rule: what is live is labeled live, what is
computed is labeled computed, and what is a door out to NASA is
labeled a door. If a source cannot be reached, the program says so
plainly instead of printing guesses.

Run:  python3 captain_ricks_iss_monitors.py            (live report)
      python3 captain_ricks_iss_monitors.py passes     (passes over home)
      python3 captain_ricks_iss_monitors.py serve      (panel server)
      python3 captain_ricks_iss_monitors.py selftest   (bench self-test)

Licensed under the AARPOTECH Attribution License (LICENSE.txt).
Price: $0.99. Updates are free and automatic (updater.py).
"""

import json
import math
import os
import sys
import urllib.request
from datetime import datetime, timedelta, timezone

# ---------------------------------------------------------------- sources
POSITION_URL = "https://api.wheretheiss.at/v1/satellites/25544"
POSITION_CHECK_URL = "http://api.open-notify.org/iss-now.json"
# Crew: Launch Library's ISS station roster (HTTPS, CORS *), with a
# second HTTPS people-in-space list if the first cannot be reached.
# Open Notify is not used: its crew list is stale and HTTPS fails.
CREW_URL = "https://ll.thespacedevs.com/2.2.0/spacestation/4/?format=json"
CREW_URL_FALLBACK = "https://corquaid.github.io/international-space-station-APIs/JSON/people-in-space.json"
CREW_STALE_AFTER_S = 45 * 24 * 3600
TLE_URL = "https://celestrak.org/NORAD/elements/gp.php?CATNR=25544&FORMAT=TLE"

NASA_LIVE_PAGE = "https://www.nasa.gov/live/"
NASA_PLUS = "https://plus.nasa.gov/"
NASA_ISS_PAGE = "https://www.nasa.gov/iss"
NASA_SPOT_THE_STATION = "https://www.nasa.gov/spot-the-station/"
# NASA's two official live streams, on NASA's own YouTube channel.
NASA_STREAM_EARTH = "https://www.youtube.com/embed/1NnJYU17ulc"    # HD views (Harmony camera)
NASA_STREAM_STATION = "https://www.youtube.com/embed/-7rurBIgjgw"  # live video from the ISS
NASA_WATCH_EARTH = "https://www.youtube.com/watch?v=1NnJYU17ulc"
NASA_WATCH_STATION = "https://www.youtube.com/watch?v=-7rurBIgjgw"

# Home: the Captain's ground, Holt/Lansing, Michigan — the same ground
# the Seismic Detector watches from.
HOME_LAT, HOME_LON = 42.6915, -84.5484
HOME_NAME = "home (Holt/Lansing, MI)"
HOME_TZ_NAME = "America/Detroit"

USER_AGENT = "AARPOTECH-ISSMonitors/1.0"
HERE = os.path.dirname(os.path.abspath(__file__))
PANEL_FILE = os.path.join(HERE, "iss-monitors-panel.html")
PICTURE_FILE = os.path.join(HERE, "captain-rick-in-the-chair-small.jpg")
PORT = 8744


def fetch_text(url, timeout=30):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", "replace")


def fetch_json(url, timeout=30):
    return json.loads(fetch_text(url, timeout))


def fetch_https_json(url, timeout=20):
    """GET JSON over HTTPS only. Returns (data, headers)."""
    if not url.startswith("https://"):
        raise ValueError("crew reads use HTTPS only")
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        headers = {k.lower(): v for k, v in r.headers.items()}
        return json.loads(r.read().decode("utf-8", "replace")), headers


# ---------------------------------------------------------------- live reads
def live_position():
    """The station's position, read live from wheretheiss.at.
    Returns the service's own numbers, or None if it cannot be reached."""
    try:
        d = fetch_json(POSITION_URL)
    except Exception:
        return None
    return {
        "latitude": float(d["latitude"]),
        "longitude": float(d["longitude"]),
        "altitude_km": float(d["altitude"]),
        "velocity_kmh": float(d["velocity"]),
        "footprint_km": float(d["footprint"]),
        "visibility": d.get("visibility", ""),
        "timestamp": int(d["timestamp"]),
        "source": "wheretheiss.at (live read)",
    }


def live_position_check():
    """A second, independent live read (Open Notify), best effort —
    used only to cross-check the first. None if unreachable."""
    try:
        d = fetch_json(POSITION_CHECK_URL, timeout=20)
        p = d["iss_position"]
        return {"latitude": float(p["latitude"]), "longitude": float(p["longitude"]),
                "timestamp": int(d["timestamp"]), "source": "Open Notify (live read)"}
    except Exception:
        return None


def _parse_http_date(value):
    if not value:
        return None
    try:
        from email.utils import parsedate_to_datetime
        dt = parsedate_to_datetime(value)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)
    except Exception:
        return None


def _crew_from_launch_library(d):
    people = []
    expedition = None
    started = None
    for exp in d.get("active_expeditions") or []:
        expedition = exp.get("name") or expedition
        started = exp.get("start") or started
        for member in exp.get("crew") or []:
            ast = member.get("astronaut") or {}
            name = (ast.get("name") or "").strip()
            if name and name not in people:
                people.append(name)
    return people, expedition, started


def _crew_from_people_in_space(d):
    people = []
    for person in d.get("people") or []:
        if person.get("iss") is True:
            name = (person.get("name") or "").strip()
            if name and name not in people:
                people.append(name)
    expedition = d.get("iss_expedition")
    if expedition is not None:
        expedition = f"Expedition {expedition}"
    return people, expedition, None


def live_crew():
    """Who is aboard the ISS, from HTTPS crew sources. Names as the
    source reports them. None if every source is unreachable or the
    fallback list is too old to print as a live reading."""
    read_at = datetime.now(timezone.utc)
    attempts = (
        (CREW_URL, "Launch Library ISS expedition roster (live HTTPS read)",
         _crew_from_launch_library, False),
        (CREW_URL_FALLBACK, "International Space Station APIs people-in-space list (HTTPS read)",
         _crew_from_people_in_space, True),
    )
    for url, source, parser, check_stale in attempts:
        try:
            data, headers = fetch_https_json(url, timeout=20)
            people, expedition, _started = parser(data)
            if not people:
                continue
            updated = _parse_http_date(headers.get("last-modified"))
            if check_stale and updated is not None:
                age = (read_at - updated).total_seconds()
                if age > CREW_STALE_AFTER_S:
                    continue
            result = {
                "ok": True,
                "crew": people,
                "count": len(people),
                "source": source,
                "source_url": url,
                "read_at": read_at.isoformat(),
            }
            if expedition:
                result["expedition"] = expedition
            if updated is not None:
                result["source_updated"] = updated.isoformat()
            return result
        except Exception:
            continue
    return None


def haversine_km(lat1, lon1, lat2, lon2):
    p = math.pi / 180.0
    a = (math.sin((lat2 - lat1) * p / 2) ** 2
         + math.cos(lat1 * p) * math.cos(lat2 * p)
         * math.sin((lon2 - lon1) * p / 2) ** 2)
    return 2 * 6371.0 * math.asin(min(1.0, math.sqrt(a)))


# ---------------------------------------------------------------- TLE + SGP4
# The orbital math: a near-earth SGP4 propagator written for this
# program from the published SGP4 model (Spacetrack Report No. 3,
# Hoots & Roehrich; WGS-72 constants, the set the model was
# published with). Validated on the bench against the live position
# service — see BUILD-NOTES.txt for the measured gap.
XKE = 0.0743669161331734132          # sqrt(GM), earth radii^(3/2) / minute
J2 = 0.001082616
CK2 = 0.5 * J2
CK4 = -0.375 * -0.00000165597        # -3/8 * J4
QOMS2T = 1.88027916e-9
S_CONST = 1.01222928                 # earth radii
XKMPER = 6378.137                    # km per earth radius


class TLE:
    def __init__(self, line1, line2):
        self.line1, self.line2 = line1, line2
        year = int(line1[18:20])
        day = float(line1[20:32])
        self.epoch_year = 2000 + year if year < 57 else 1900 + year
        jan1 = datetime(self.epoch_year, 1, 1, tzinfo=timezone.utc)
        self.epoch = jan1 + timedelta(days=day - 1.0)
        self.incl = math.radians(float(line2[8:16]))
        self.raan = math.radians(float(line2[17:25]))
        self.ecc = float("0." + line2[26:33].strip())
        self.argp = math.radians(float(line2[34:42]))
        self.mna = math.radians(float(line2[43:51]))
        self.mean_motion_rev_day = float(line2[52:63])
        # BSTAR drag term, columns 54-61 of line 1: sign, 5 digits,
        # exponent — e.g. " 84233-4" means 0.84233e-4.
        try:
            s = line1[53:61]
            self.bstar = float(s[0] + "0." + s[1:6]) * (10.0 ** int(s[6:8]))
        except Exception:
            self.bstar = 0.0
        self._init_sgp4()

    def _init_sgp4(self):
        no = self.mean_motion_rev_day * 2 * math.pi / 1440.0   # rad / min
        ecc, incl = self.ecc, self.incl
        cosi = math.cos(incl)
        a1 = (XKE / no) ** (2.0 / 3.0)
        d1 = 1.5 * CK2 * (3 * cosi * cosi - 1.0) / ((1 - ecc * ecc) ** 1.5 * a1 * a1)
        a0 = a1 * (1.0 - d1 / 3.0 - d1 * d1 - 134.0 * d1 ** 3 / 81.0)
        d0 = 1.5 * CK2 * (3 * cosi * cosi - 1.0) / ((1 - ecc * ecc) ** 1.5 * a0 * a0)
        self.no_kozai = no / (1.0 + d0)
        self.a_kozai = a0 / (1.0 - d0)
        # the S and QOMS2T corrections depend on perigee height
        perigee_km = (self.a_kozai * (1 - ecc) - 1.0) * XKMPER
        s = S_CONST
        qoms2t = QOMS2T
        if perigee_km < 156.0:
            s_val = perigee_km - 78.0
            if perigee_km < 98.0:
                s_val = 20.0
            qoms2t = ((120.0 - s_val) / XKMPER) ** 4 * QOMS2T
            s = s_val / XKMPER + 1.0
        self.s4 = s
        tsi = 1.0 / (self.a_kozai - s)
        eta = self.a_kozai * ecc * tsi
        psisq = abs(1.0 - eta * eta)
        coef = qoms2t * tsi ** 4
        coef1 = coef / psisq ** 3.5
        cc2 = coef * self.no_kozai * (
            self.a_kozai * (1.0 + 1.5 * eta * eta + ecc * (4.0 + eta * eta))
            + 0.75 * CK2 * tsi / psisq * (8.0 + 3.0 * eta * eta * (8.0 + eta * eta)))
        self.cc1 = self.bstar * cc2
        self.cc2 = cc2
        self.cc5 = 2.0 * coef1 * self.a_kozai * (1.0 - ecc * ecc) * (
            eta * (2.0 + 0.5 * eta * eta) + ecc * (eta * eta + 2.0))
        self.t2cof = 1.5 * self.cc1
        self.xnodcf = 3.5 * (1.0 - ecc * ecc) * (1.0 - cosi * cosi) * self.cc1
        self.x1mth2 = 1.0 - cosi * cosi          # sin^2(inclination)
        self.x7thm1 = 7.0 * cosi * cosi - 1.0
        # Secular J2 rates (the p-form, p = a(1-e^2)):
        p = self.a_kozai * (1.0 - ecc * ecc)
        self.mdot = self.no_kozai * (1.0 + 1.5 * CK2 * math.sqrt(1.0 - ecc * ecc)
                                     * (3.0 * cosi * cosi - 1.0) / (p * p))
        self.argpdot = self.no_kozai * (1.5 * CK2 * (5.0 * cosi * cosi - 1.0) / (p * p))
        self.nodedot = self.no_kozai * (-3.0 * CK2 * cosi / (p * p))

    def propagate(self, when):
        """Position (ECI km) and velocity (ECI km/s) at datetime `when`."""
        tsince = (when - self.epoch).total_seconds() / 60.0   # minutes
        no = self.no_kozai
        # secular motion of the mean elements; the drag term rides
        # on the mean longitude (no * t2cof * t^2, per the published
        # model) and is added to the mean anomaly's advance
        xmp = (self.mna + self.mdot * tsince
               + no * self.t2cof * tsince * tsince)
        omega = self.argp + self.argpdot * tsince
        xnode = self.raan + self.nodedot * tsince + self.xnodcf * tsince * tsince
        # drag on the semi-major axis and the eccentricity
        a = self.a_kozai * (1.0 - self.cc1 * tsince) ** 2
        e = self.ecc - self.bstar * self.cc5 * tsince
        # Kepler's equation: E - e*sin(E) = mean anomaly
        E = xmp
        for _ in range(30):
            step = (xmp - (E - e * math.sin(E))) / (1.0 - e * math.cos(E))
            E += step
            if abs(step) < 1e-12:
                break
        ecosE = e * math.cos(E)
        esinE = e * math.sin(E)
        el2 = e * e
        betal = math.sqrt(max(0.0, 1.0 - el2))
        pl = a * (1.0 - el2)
        r = a * (1.0 - ecosE)
        rdot = XKE * math.sqrt(a) * esinE / r
        rfdot = XKE * math.sqrt(pl) / r
        # true anomaly from the eccentric anomaly; the argument of
        # latitude is u = omega + nu
        cosnu = (math.cos(E) - e) / (1.0 - ecosE)
        sinnu = betal * math.sin(E) / (1.0 - ecosE)
        nu = math.atan2(sinnu, cosnu)
        u_ang = omega + nu
        sin2u, cos2u = math.sin(2 * u_ang), math.cos(2 * u_ang)
        sini, cosi = math.sin(self.incl), math.cos(self.incl)
        # short-period J2 corrections (Spacetrack Report No. 3)
        rk = r * (1.0 - 1.5 * CK2 * betal / (pl * pl) * (3.0 * (1.0 - 1.5 * sini * sini)))
        uk = u_ang - 0.25 * (CK2 / (pl * pl)) * self.x7thm1 * sin2u
        xnodek = xnode + 1.5 * (CK2 / (pl * pl)) * cosi * sin2u
        xinck = self.incl + 1.5 * (CK2 / (pl * pl)) * cosi * sini * cos2u
        rdotk = rdot - no * (CK2 / pl) * self.x1mth2 * sin2u
        rfdotk = rfdot + no * (CK2 / pl) * (self.x1mth2 * cos2u
                                            + 1.5 * (1.0 - 1.5 * self.x1mth2))
        # orientation unit vectors
        sinuk, cosuk = math.sin(uk), math.cos(uk)
        sinik, cosik = math.sin(xinck), math.cos(xinck)
        sinnok, cosnok = math.sin(xnodek), math.cos(xnodek)
        xmx = -sinnok * cosik
        xmy = cosnok * cosik
        ux = xmx * sinuk + cosnok * cosuk
        uy = xmy * sinuk + sinnok * cosuk
        uz = sinik * sinuk
        vx = xmx * cosuk - cosnok * sinuk
        vy = xmy * cosuk - sinnok * sinuk
        vz = sinik * cosuk
        x = rk * ux * XKMPER
        y = rk * uy * XKMPER
        z = rk * uz * XKMPER
        xdot = (rdotk * ux + rfdotk * vx) * XKMPER / 60.0
        ydot = (rdotk * uy + rfdotk * vy) * XKMPER / 60.0
        zdot = (rdotk * uz + rfdotk * vz) * XKMPER / 60.0
        return (x, y, z), (xdot, ydot, zdot)


def fetch_tle():
    text = fetch_text(TLE_URL)
    lines = [ln.rstrip() for ln in text.strip().splitlines() if ln.strip()]
    for i, ln in enumerate(lines):
        if ln.startswith("1 25544") and i + 1 < len(lines):
            return TLE(ln, lines[i + 1])
    raise ValueError("TLE not found in CelesTrak answer")


def gmst(when):
    """Greenwich mean sidereal time, radians."""
    jd = when.timestamp() / 86400.0 + 2440587.5
    T = (jd - 2451545.0) / 36525.0
    g = (280.46061837 + 360.98564736629 * (jd - 2451545.0)
         + 0.000387933 * T * T - T ** 3 / 38710000.0)
    return math.radians(g % 360.0)


def eci_to_latlon(x, y, z, when):
    theta = gmst(when)
    lon = math.degrees(math.atan2(y, x) - theta)
    while lon > 180.0:
        lon -= 360.0
    while lon < -180.0:
        lon += 360.0
    r = math.sqrt(x * x + y * y + z * z)
    lat = math.degrees(math.asin(z / r))
    return lat, lon, r - XKMPER


def look_angles(tle, when):
    """Elevation, azimuth, range of the station from home."""
    (x, y, z), _ = tle.propagate(when)
    theta = gmst(when)
    sx = x * math.cos(theta) + y * math.sin(theta)
    sy = -x * math.sin(theta) + y * math.cos(theta)
    sz = z
    phi, lam = math.radians(HOME_LAT), math.radians(HOME_LON)
    hx = XKMPER * math.cos(phi) * math.cos(lam)
    hy = XKMPER * math.cos(phi) * math.sin(lam)
    hz = XKMPER * math.sin(phi)
    rx, ry, rz = sx - hx, sy - hy, sz - hz
    rng = math.sqrt(rx * rx + ry * ry + rz * rz)
    se = -math.sin(lam) * rx + math.cos(lam) * ry
    sn = (-math.sin(phi) * math.cos(lam) * rx
          - math.sin(phi) * math.sin(lam) * ry + math.cos(phi) * rz)
    su = (math.cos(phi) * math.cos(lam) * rx
          + math.cos(phi) * math.sin(lam) * ry + math.sin(phi) * rz)
    el = math.degrees(math.asin(max(-1.0, min(1.0, su / rng))))
    az = math.degrees(math.atan2(se, sn)) % 360.0
    return el, az, rng


def compute_passes(tle, hours=72, min_peak_el=10.0, step_s=20):
    """Passes over home in the next `hours`, computed from the TLE.
    A pass is a stretch where the station is above home's horizon;
    each is reported with rise, peak, and set times."""
    start = datetime.now(timezone.utc)
    end = start + timedelta(hours=hours)
    passes = []
    current = None
    t = start
    while t <= end:
        el, az, rng = look_angles(tle, t)
        if el > 0:
            if current is None:
                current = {"rise": t, "peak_time": t, "peak_el": el,
                           "peak_az": az, "min_range": rng}
            elif el > current["peak_el"]:
                current.update({"peak_time": t, "peak_el": el,
                                "peak_az": az, "min_range": rng})
        else:
            if current is not None:
                current["set"] = t
                if current["peak_el"] >= min_peak_el:
                    passes.append(current)
                current = None
        t += timedelta(seconds=step_s)
    if current is not None:
        current["set"] = end
        if current["peak_el"] >= min_peak_el:
            passes.append(current)
    return passes


def detroit_str(dt):
    try:
        from zoneinfo import ZoneInfo
        return dt.astimezone(ZoneInfo(HOME_TZ_NAME)).strftime("%a %b %d, %I:%M:%S %p %Z")
    except Exception:
        return dt.strftime("%a %b %d, %H:%M:%S UTC")


# ---------------------------------------------------------------- report
def report():
    out = []
    out.append("CAPTAIN RICK'S ISS MONITORS — LIVE REPORT")
    out.append("=" * 60)
    now = datetime.now(timezone.utc)
    pos = live_position()
    if pos:
        d_home = haversine_km(HOME_LAT, HOME_LON, pos["latitude"], pos["longitude"])
        out.append(f"POSITION (live, {pos['source']}):")
        out.append(f"  latitude  {pos['latitude']:.4f}")
        out.append(f"  longitude {pos['longitude']:.4f}")
        out.append(f"  altitude  {pos['altitude_km']:.1f} km   velocity {pos['velocity_kmh']:.0f} km/h")
        out.append(f"  footprint {pos['footprint_km']:.0f} km across   visibility: {pos['visibility']}")
        out.append(f"  read at   {datetime.fromtimestamp(pos['timestamp'], timezone.utc).isoformat()}")
        out.append(f"  distance from {HOME_NAME}: {d_home:.0f} km ({d_home * 0.621371:.0f} mi)")
    else:
        out.append("POSITION: the live position service could not be reached — no numbers printed.")
    tle = None
    try:
        tle = fetch_tle()
        (x, y, z), _ = tle.propagate(now)
        lat, lon, alt = eci_to_latlon(x, y, z, now)
        out.append(f"OWN MATH (computed from CelesTrak TLE, epoch {tle.epoch.isoformat()}):")
        out.append(f"  latitude {lat:.4f}  longitude {lon:.4f}  altitude {alt:.1f} km")
        if pos:
            gap = haversine_km(lat, lon, pos["latitude"], pos["longitude"])
            out.append(f"  gap between own math and the live read: {gap:.1f} km")
    except Exception as ex:
        out.append(f"OWN MATH: TLE could not be read ({ex}) — passes not computed.")
    crew = live_crew()
    if crew:
        extra = f", {crew['expedition']}" if crew.get("expedition") else ""
        out.append(f"CREW ABOARD ({crew['source']}{extra}): {crew['count']} aboard")
        out.append(f"  read at {crew['read_at']}")
        if crew.get("source_updated"):
            out.append(f"  source last updated {crew['source_updated']}")
        for name in crew["crew"]:
            out.append(f"  - {name}")
    else:
        out.append("CREW ABOARD: the HTTPS crew sources could not be reached — no names printed.")
    if tle is not None:
        ps = compute_passes(tle, hours=72, min_peak_el=10.0)
        out.append(f"PASSES OVER HOME (computed from the TLE; peak 10 deg or better; next 72 h): {len(ps)}")
        for p in ps[:8]:
            out.append(f"  rise {detroit_str(p['rise'])} -> peak {p['peak_el']:.0f} deg at "
                       f"{detroit_str(p['peak_time'])} -> set {detroit_str(p['set'])}")
    out.append(f"LIVE FEED: NASA's own streams — {NASA_STREAM_EARTH} (HD views) / "
               f"{NASA_STREAM_STATION} (station video); watch: {NASA_WATCH_EARTH} / "
               f"{NASA_WATCH_STATION}; doors: {NASA_LIVE_PAGE}")
    return "\n".join(out)


# ---------------------------------------------------------------- server
def serve():
    from http.server import BaseHTTPRequestHandler, HTTPServer

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass  # this program logs nothing

        def _send(self, code, body, ctype):
            data = body.encode("utf-8") if isinstance(body, str) else body
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            try:
                if self.path in ("/", "/index.html", "/iss-monitors-panel.html"):
                    with open(PANEL_FILE, "rb") as f:
                        self._send(200, f.read(), "text/html; charset=utf-8")
                elif self.path == "/captain-rick-in-the-chair-small.jpg":
                    with open(PICTURE_FILE, "rb") as f:
                        self._send(200, f.read(), "image/jpeg")
                elif self.path == "/api/position":
                    pos = live_position()
                    if pos is None:
                        self._send(200, json.dumps({"ok": False}), "application/json")
                        return
                    pos["distance_home_km"] = haversine_km(
                        HOME_LAT, HOME_LON, pos["latitude"], pos["longitude"])
                    pos["ok"] = True
                    self._send(200, json.dumps(pos), "application/json")
                elif self.path == "/api/crew":
                    crew = live_crew()
                    if crew is None:
                        crew = {"ok": False, "read_at": datetime.now(timezone.utc).isoformat(),
                                "error": "HTTPS crew sources could not be reached"}
                    self._send(200, json.dumps(crew), "application/json")
                elif self.path == "/api/passes":
                    tle = fetch_tle()
                    ps = compute_passes(tle, hours=72, min_peak_el=10.0)
                    rows = [{"rise": p["rise"].isoformat(), "peak_time": p["peak_time"].isoformat(),
                             "set": p["set"].isoformat(), "peak_el": p["peak_el"],
                             "peak_az": p["peak_az"], "min_range_km": p["min_range"],
                             "rise_detroit": detroit_str(p["rise"]),
                             "peak_detroit": detroit_str(p["peak_time"]),
                             "set_detroit": detroit_str(p["set"])} for p in ps]
                    self._send(200, json.dumps({"ok": True, "passes": rows,
                                                "tle_epoch": tle.epoch.isoformat()}), "application/json")
                elif self.path == "/api/updates":
                    shelf = os.path.join(HERE, "updates", "shelf.json")
                    try:
                        with open(shelf) as f:
                            self._send(200, f.read(), "application/json")
                    except Exception:
                        self._send(200, json.dumps(
                            {"program": "captain-ricks-iss-monitors", "applied": []}),
                            "application/json")
                else:
                    self._send(404, "not found", "text/plain")
            except Exception as ex:
                self._send(200, json.dumps({"ok": False, "error": str(ex)}), "application/json")

    print(f"Captain Rick's ISS Monitors — panel at http://127.0.0.1:{PORT}/ (this machine only)")
    HTTPServer(("127.0.0.1", PORT), Handler).serve_forever()


def selftest():
    checks = []
    l1 = "1 25544U 98067A   26357.63940718  .00004349  00000+0  84233-4 0  9994"
    l2 = "2 25544  51.6328  82.4039 0006743 159.3593 200.7669 15.49966089601125"
    tle = TLE(l1, l2)
    checks.append(("TLE parses (inclination 51.63)", abs(math.degrees(tle.incl) - 51.6328) < 0.01))
    checks.append(("BSTAR parses to 0.84233e-4", abs(tle.bstar - 0.84233e-4) < 1e-9))
    (x, y, z), (vx, vy, vz) = tle.propagate(tle.epoch + timedelta(hours=2))
    r = math.sqrt(x * x + y * y + z * z)
    checks.append(("propagated radius in the ISS band (6550-6950 km)", 6550 < r < 6950))
    v = math.sqrt(vx * vx + vy * vy + vz * vz)
    checks.append(("propagated speed in the ISS band (7.4-7.9 km/s)", 7.4 < v < 7.9))
    checks.append(("haversine: same point is 0", haversine_km(42.0, -84.0, 42.0, -84.0) == 0.0))
    checks.append(("haversine: 1 deg of latitude ~111 km",
                   110 < haversine_km(42.0, -84.0, 43.0, -84.0) < 112))
    failed = [name for name, ok in checks if not ok]
    for name, ok in checks:
        print(("PASS  " if ok else "FAIL  ") + name)
    print(f"selftest: {len(checks) - len(failed)}/{len(checks)} passed")
    return 1 if failed else 0


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "report"
    if cmd == "serve":
        serve()
    elif cmd == "selftest":
        sys.exit(selftest())
    elif cmd == "passes":
        tle = fetch_tle()
        for p in compute_passes(tle, hours=72, min_peak_el=10.0):
            print(f"rise {detroit_str(p['rise'])}  peak {p['peak_el']:.0f} deg  set {detroit_str(p['set'])}")
    else:
        print(report())
