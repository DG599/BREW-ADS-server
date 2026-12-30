import http.server, os, datetime

RESP_DIR = "responses"
LOG_FILE = "appfac_requests.log"

class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        # Log full request line + headers
        with open(LOG_FILE, "a") as f:
            f.write(f"{datetime.datetime.now()} {self.path}\n")
            for k, v in self.headers.items():
                f.write(f"  {k}: {v}\n")
            f.write("\n")

        # Parse ?action=... the simple way
        action = "unknown"
        if "action=" in self.path:
            action = self.path.split("action=", 1)[1].split("&", 1)[0]

        resp_path = os.path.join(RESP_DIR, action + ".txt")
        self.send_response(200)
        self.send_header("Content-Type", "application/vnd.qualcomm.qis.pkg")
        if os.path.exists(resp_path):
            data = open(resp_path, "rb").read()
        else:
            data = b""
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, format, *args):
        pass  # suppress console spam; we log to file instead

os.makedirs(RESP_DIR, exist_ok=True)
http.server.HTTPServer(("0.0.0.0", 80), Handler).serve_forever()