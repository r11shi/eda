"""Project Hub: one web page for the whole project at http://localhost:8000

It serves hub/index.html and the project files (dashboard, slides, report, guides, diagrams), and answers three small APIs:
    GET  /api/status   which servers are running (PostgreSQL, Citus, Kafka, Spark, ClickHouse, Grafana, JupyterLab)
    POST /api/query    {"db": "warehouse" | "citus" | "clickhouse", "sql": "..."}  -> columns + rows (read-only, max 500 rows)
    POST /api/replay   empty ClickHouse and send the Oct-Dec 2025 inspections through Kafka again (live demo)
Grafana and JupyterLab are shown inside the page in frames.

    python scripts/hub_server.py          (started by Start_Project.cmd; uses psycopg2 from requirements.txt)
"""
import json
import socket
import subprocess
import sys
import time
import urllib.parse
import urllib.request
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import psycopg2

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "etl"))
from config import DSN as WAREHOUSE  # noqa: E402

DATABASES = {"warehouse": WAREHOUSE, "citus": "host=localhost port=5440 dbname=foodsafety_citus user=postgres"}
CLICKHOUSE = "http://127.0.0.1:8123/"
MAX_ROWS = 500


def port_open(port):
    with socket.socket() as s:
        s.settimeout(0.5)
        return s.connect_ex(("127.0.0.1", port)) == 0


def running(pattern):
    return subprocess.run(["pgrep", "-f", pattern], capture_output=True).returncode == 0


def status():
    return {
        "warehouse": port_open(5432), "citus": all(port_open(p) for p in (5440, 5441, 5442)),
        "kafka": port_open(9092), "spark": running("spark_stream.py"), "clickhouse": port_open(8123),
        "grafana": port_open(3000), "jupyter": port_open(8888), "replay": running("streaming/producer.py"),
    }


def plain(v):
    if v is None or isinstance(v, (int, float, str, bool)):
        return v
    return str(v)


def query_postgres(dsn, sql):
    con = psycopg2.connect(dsn, connect_timeout=5)
    try:
        con.set_session(readonly=True, autocommit=True)
        cur = con.cursor()
        cur.execute("SET statement_timeout = '20s'")
        t0 = time.perf_counter()
        cur.execute(sql)
        ms = (time.perf_counter() - t0) * 1000
        if cur.description is None:
            return {"columns": [], "rows": [], "ms": ms}
        rows = cur.fetchmany(MAX_ROWS + 1)
        return {"columns": [d[0] for d in cur.description], "rows": [[plain(v) for v in r] for r in rows[:MAX_ROWS]],
                "truncated": len(rows) > MAX_ROWS, "ms": ms}
    finally:
        con.close()


def query_clickhouse(sql):
    params = urllib.parse.urlencode({"readonly": 2, "default_format": "JSONCompact", "max_result_rows": MAX_ROWS,
                                     "result_overflow_mode": "break", "max_execution_time": 20})
    t0 = time.perf_counter()
    try:
        with urllib.request.urlopen(urllib.request.Request(CLICKHOUSE + "?" + params, data=sql.encode()), timeout=25) as r:
            body = r.read().decode()
    except urllib.error.HTTPError as e:
        raise RuntimeError(e.read().decode().strip()) from None
    ms = (time.perf_counter() - t0) * 1000
    if not body.strip().startswith("{"):           # SHOW / DESCRIBE etc. without a JSON body
        return {"columns": ["result"], "rows": [[line] for line in body.splitlines()], "ms": ms}
    data = json.loads(body)
    return {"columns": [m["name"] for m in data["meta"]], "rows": data["data"], "truncated": data.get("rows", 0) >= MAX_ROWS, "ms": ms}


def replay(rate=25):
    if running("streaming/producer.py"):
        return {"started": False, "message": "A replay is already running."}
    for t in ("inspection_events", "invalid_events", "window_agg", "daily_event_time_agg"):
        urllib.request.urlopen(urllib.request.Request(CLICKHOUSE, data=f"TRUNCATE TABLE IF EXISTS food.{t}".encode()), timeout=10).read()
    log = open(ROOT / "runtime" / "logs" / "hub_replay.log", "w") if (ROOT / "runtime" / "logs").is_dir() else subprocess.DEVNULL
    subprocess.Popen([sys.executable, "streaming/producer.py", "--from", "2025-10-01", "--to", "2025-12-31", "--rate", str(rate),
                      "--bad-every", "150"], cwd=ROOT, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
    return {"started": True, "message": f"Sending 3,647 inspections at {rate} per second (about {3647 // rate // 60 + 1} minutes)."}


class Hub(SimpleHTTPRequestHandler):
    def __init__(self, *a, **k):
        super().__init__(*a, directory=str(ROOT), **k)

    def log_message(self, *a):
        pass

    def send_json(self, obj, code=200):
        body = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def end_headers(self):
        if not self.path.startswith("/api/"):
            self.send_header("Cache-Control", "no-cache")
        super().end_headers()

    def do_GET(self):
        if self.path in ("/", "/index.html") or self.path.startswith("/?"):
            self.path = "/hub/index.html"
        if self.path.startswith("/api/status"):
            return self.send_json(status())
        return super().do_GET()

    def do_POST(self):
        length = int(self.headers.get("Content-Length") or 0)
        try:
            req = json.loads(self.rfile.read(length) or b"{}")
        except ValueError:
            return self.send_json({"error": "bad request"}, 400)
        try:
            if self.path == "/api/query":
                sql = (req.get("sql") or "").strip().rstrip(";")
                if not sql:
                    return self.send_json({"error": "Type a query first."}, 400)
                db = req.get("db")
                if db == "clickhouse":
                    return self.send_json(query_clickhouse(sql))
                if db in DATABASES:
                    return self.send_json(query_postgres(DATABASES[db], sql))
                return self.send_json({"error": "unknown database"}, 400)
            if self.path == "/api/replay":
                return self.send_json(replay(int(req.get("rate") or 25)))
        except Exception as e:  # shown to the user under the query box
            return self.send_json({"error": str(e).strip()}, 400)
        self.send_json({"error": "not found"}, 404)


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    print(f"Project Hub: http://localhost:{port}", flush=True)
    ThreadingHTTPServer(("127.0.0.1", port), Hub).serve_forever()
