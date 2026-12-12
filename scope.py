"""Ukraine front: ISW control map + weekly FIRMS/ACLED intensity heatmaps -> index.html.

Run:   python scope.py            (fetch + build)
       python scope.py --test     (self-check, no network)
Needs FIRMS_MAP_KEY, ACLED_EMAIL, ACLED_PASSWORD (optional RASTER_URL) in .env or the environment.
"""
import csv, datetime as dt, io, json, os, pathlib, sys, urllib.parse, urllib.request
from collections import Counter

ROOT = pathlib.Path(__file__).parent
BBOX = (22, 44, 41, 53)  # ponytail: rectangle includes bits of RU/BY/MD; clip to Ukraine polygon if noise matters
WEEKS = 8
CELL = 0.05  # degrees (~5 km). Only binned counts go into the page, never raw ACLED rows (licence).
ISW_MAP = "https://www.arcgis.com/sharing/rest/content/items/9f04944a2fe84edab9da31750c2b15eb/data?f=json"
ISW_LAYERS = {  # web-map layer id -> our name
    "isw_fc_2": "control",
    "isw_fc_0": "advances",
    "isw_fc_4": "infiltration",
    "isw_fc_chg_gained_cot": "change24h",
}


def env():
    """Process env (Railway) overlaid by .env if present (local)."""
    f = ROOT / ".env"
    lines = f.read_text(encoding="utf-8").splitlines() if f.exists() else []
    return {**os.environ, **dict(l.split("=", 1) for l in (x.strip() for x in lines) if "=" in l and not l.startswith("#"))}


def get(url, data=None, headers=None):
    req = urllib.request.Request(url, data=data, headers={"User-Agent": "scope/0.1", **(headers or {})})
    with urllib.request.urlopen(req, timeout=120) as r:
        return r.read().decode("utf-8")


def week_of(day):
    """Monday of the ISO week, as YYYY-MM-DD."""
    d = dt.date.fromisoformat(day[:10])
    return (d - dt.timedelta(days=d.weekday())).isoformat()


def bin_points(points):
    """[(week, lat, lon)] -> {week: [[lat, lon, count], ...]} on a CELL grid."""
    c = Counter((w, round(round(la / CELL) * CELL, 4), round(round(lo / CELL) * CELL, 4)) for w, la, lo in points)
    out = {}
    for (w, la, lo), n in c.items():
        out.setdefault(w, []).append([la, lo, n])
    return out


def fetch_isw():
    layers = {l["id"]: l for l in json.loads(get(ISW_MAP))["operationalLayers"]}
    out = {}
    for lid, name in ISW_LAYERS.items():
        fs = layers[lid]["featureCollection"]["layers"][0]["featureSet"]["features"]
        out[name] = {
            "type": "FeatureCollection",
            # ISW geometry is already lon/lat rings; one MultiPolygon-ish Polygon per feature is fine for Leaflet
            "features": [{"type": "Feature", "properties": f["attributes"],
                          "geometry": {"type": "Polygon", "coordinates": f["geometry"]["rings"]}}
                         for f in fs if f.get("geometry")],
        }
    snap = ROOT / "data" / "isw" / f"{dt.date.today()}.json"  # daily history for later diffs
    snap.parent.mkdir(parents=True, exist_ok=True)
    snap.write_text(json.dumps(out), encoding="utf-8")
    return out


def fetch_firms(key, start):
    # Both current VIIRS satellites, for more passes (S-NPP stopped 2026-11-02). If one goes quiet, check
    # /api/data_availability. ponytail: a fire seen by both counts twice; fine for an intensity heatmap.
    pts = []
    for src in ("VIIRS_NOAA21_NRT", "VIIRS_NOAA20_NRT"):
        day = start
        while day <= dt.date.today():
            url = f"https://firms.modaps.eosdis.nasa.gov/api/area/csv/{key}/{src}/{','.join(map(str, BBOX))}/5/{day}"
            for r in csv.DictReader(io.StringIO(get(url))):
                if r.get("confidence") != "l":
                    pts.append((week_of(r["acq_date"]), float(r["latitude"]), float(r["longitude"])))
            day += dt.timedelta(days=5)
    return pts


def fetch_acled(email, password, start):
    tok = json.loads(get("https://acleddata.com/oauth/token", urllib.parse.urlencode({
        "username": email, "password": password, "grant_type": "password",
        "client_id": "acled", "scope": "authenticated"}).encode(),
        {"Content-Type": "application/x-www-form-urlencoded"}))["access_token"]
    pts, cursor = [], None
    while True:
        params = {
            "country": "Ukraine", "event_date": f"{start}|{dt.date.today()}", "event_date_where": "BETWEEN",
            "event_type": "Battles:OR:event_type=Explosions/Remote violence",
            "fields": "event_date|latitude|longitude|event_type", "limit": 5000}
        if cursor:
            params["cursor"] = cursor
        q = urllib.parse.urlencode(params, safe="|:=/")
        res = json.loads(get(f"https://acleddata.com/api/acled/read?{q}", headers={"Authorization": f"Bearer {tok}"}))
        pts += [(week_of(r["event_date"]), float(r["latitude"]), float(r["longitude"])) for r in res["data"]]
        cursor = res.get("next_cursor")
        if not cursor:
            if not pts:  # free tier only serves data >12 months old
                lag = (res.get("data_query_restrictions") or {}).get("date_recency") or {}
                print(f"  ACLED returned nothing for this window. Account restriction: {lag.get('description', 'unknown')}")
            return pts


def build():
    e = env()
    start = dt.date.today() - dt.timedelta(weeks=WEEKS)
    start -= dt.timedelta(days=start.weekday())
    print("ISW...");   isw = fetch_isw()
    print("FIRMS..."); firms = bin_points(fetch_firms(e["FIRMS_MAP_KEY"], start))
    print("ACLED..."); acled = bin_points(fetch_acled(e["ACLED_EMAIL"], e["ACLED_PASSWORD"], start))
    weeks = sorted(set(firms) | set(acled))
    payload = {"isw": isw, "firms": firms, "acled": acled, "weeks": weeks, "raster": e.get("RASTER_URL", "").strip(), "built": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M")}
    html = (ROOT / "template.html").read_text(encoding="utf-8").replace("/*DATA*/null", json.dumps(payload))
    (ROOT / "index.html").write_text(html, encoding="utf-8")
    print(f"index.html written: {len(weeks)} weeks, "
          f"{sum(len(v) for v in firms.values())} FIRMS cells, {sum(len(v) for v in acled.values())} ACLED cells")


def test():
    assert week_of("2026-12-11") == "2026-12-07"  # Friday -> Monday
    assert week_of("2026-12-07 10:00") == "2026-12-07"
    b = bin_points([("w", 48.01, 37.01), ("w", 48.02, 37.02), ("w", 49.0, 37.0), ("v", 48.0, 37.0)])
    assert sorted(b["w"]) == [[48.0, 37.0, 2], [49.0, 37.0, 1]], b
    assert b["v"] == [[48.0, 37.0, 1]]
    print("ok")


if __name__ == "__main__":
    test() if "--test" in sys.argv else build()
