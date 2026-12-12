"""Serve index.html and rebuild it at startup and every day at 06:00 UTC (after ISW's evening update)."""
import datetime as dt, http.server, os, threading, time, traceback
import scope

PAGE = scope.ROOT / "index.html"


def daily():
    while True:
        try:
            scope.build()
        except Exception:
            traceback.print_exc()  # keep serving yesterday's page
        now = dt.datetime.now(dt.timezone.utc)
        nxt = (now + dt.timedelta(days=1)).replace(hour=6, minute=0, second=0, microsecond=0)
        if now.hour < 6:
            nxt -= dt.timedelta(days=1)
        time.sleep((nxt - now).total_seconds())


class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path.split("?")[0] not in ("/", "/index.html"):  # only the page; never scripts or data/
            return self.send_error(404)
        if not PAGE.exists():
            return self.send_error(503, "Building the first map, try again in a minute")
        body = PAGE.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Cache-Control", "public, max-age=600")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    do_HEAD = do_GET


if __name__ == "__main__":
    threading.Thread(target=daily, daemon=True).start()
    http.server.ThreadingHTTPServer(("", int(os.environ.get("PORT", 8000))), Handler).serve_forever()
