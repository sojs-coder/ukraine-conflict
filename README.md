# Ukraine Conflict Tracker

Week-by-week map of the war in Ukraine from public data only. Live at [sojs.dev/ukraine-conflict](https://sojs.dev/ukraine-conflict).

- **Control lines:** ISW / Critical Threats daily assessment (Russian-held, advances, infiltration, last-24h change)
- **Fires:** NASA FIRMS VIIRS (NOAA-20 + NOAA-21), binned weekly on a ~5 km grid
- **Combat events:** ACLED battles and remote violence, binned weekly (only aggregated counts are published)

`scope.py` fetches everything and writes `index.html`. `main.py` serves that page and rebuilds it daily at 06:00 UTC (it runs on Railway).

```
python scope.py          # build index.html
python scope.py --test   # offline self-check
python main.py           # serve + daily rebuild
```

Env: `FIRMS_MAP_KEY`, `ACLED_EMAIL`, `ACLED_PASSWORD`, optional `RASTER_URL` (basemap tile template).

See [CONTRIBUTING.md](CONTRIBUTING.md): all PRs welcome, fresher data first.
