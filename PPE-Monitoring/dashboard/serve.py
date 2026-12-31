"""Serve the dashboard and forward stats requests to the configured AWS API."""
import argparse
import json
import re
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, urlencode, urlsplit
from urllib.request import urlopen


class DashboardHandler(SimpleHTTPRequestHandler):
    def do_GET(self):
        request = urlsplit(self.path)
        if request.path != "/stats":
            return super().do_GET()

        area = parse_qs(request.query).get("area", ["zone-a"])[0]
        url = self.server.stats_url + "?" + urlencode({"area": area})
        try:
            with urlopen(url, timeout=20) as response:
                status, body = response.status, response.read()
        except HTTPError as error:
            with error:
                status, body = error.code, error.read()
        except (URLError, TimeoutError):
            status = 502
            body = json.dumps({"error": "AWS API unavailable"}).encode()

        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stats_url", help="API Gateway HTTPS URL ending in /prod/stats")
    parser.add_argument("--port", default=8000, type=int)
    args = parser.parse_args()
    if not re.fullmatch(
        r"https://[a-z0-9]+\.execute-api\.(us-east-1|us-west-2)\.amazonaws\.com/prod/stats",
        args.stats_url,
    ):
        parser.error("Expected an API Gateway /prod/stats URL in an allowed region")
    handler = partial(DashboardHandler, directory=str(Path(__file__).resolve().parent))
    with ThreadingHTTPServer(("127.0.0.1", args.port), handler) as server:
        server.stats_url = args.stats_url
        print(f"Dashboard at http://127.0.0.1:{args.port}", flush=True)
        server.serve_forever()
