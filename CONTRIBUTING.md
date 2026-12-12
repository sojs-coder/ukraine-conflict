# Contributing

All PRs are welcome. The one thing this project cares about most: **the map should show the most recent data available.** A PR that makes the data fresher, more complete or more honest about its gaps beats any feature.

## Good first PRs

- **Fresher sources.** A feed that updates faster than ISW (daily) or ACLED (about a week behind), or a way to cut the lag on an existing one.
- **New public sources.** Keep it public and free to access, and add a line to the sub-bar credits. Examples: GeoConfirmed geolocations, Sentinel-1 damage estimates, alerts.in.ua air-raid alerts.
- **Broken feeds.** Satellites and layer IDs change: NASA's S-NPP fire feed went quiet on 2026-11-02 and we moved to NOAA-21. If a layer comes back empty, fix the source.
- **Week-over-week change.** `data/isw/` keeps one ISW snapshot per day; per-sector summaries built from those are wanted.

## Ground rules

- **Public data only.** Nothing from leaks, paywalls or private channels.
- **Respect licences.** ACLED rows are never published raw, only binned counts. Credit every source in the page.
- **Say who claims what.** Loss and control figures are partisan. Label the source and side of anything you add.
- **No live targeting.** Don't add anything that pinpoints current unit positions in near real time.
- **Keep it small.** Python stdlib only, one generated page, no build step. If you need a dependency, say why in the PR.

## Running it

```
cp .env.example .env     # then fill in your keys
python scope.py --test   # offline self-check, must pass
python scope.py          # fetch everything and build index.html
```

Free keys: [NASA FIRMS MAP_KEY](https://firms.modaps.eosdis.nasa.gov/api/map_key/) and a [myACLED](https://acleddata.com/user/login) account (new accounts only get data older than 12 months until ACLED reviews them). `RASTER_URL` is optional: a CARTO raster tile URL with your key, e.g. `https://basemaps.cartocdn.com/rastertiles/voyager/{z}/{x}/{y}.png?key=...`.

In the PR, say which data got fresher or what changed on the map, with a screenshot if it's visual.
