"""Synthetic downstream. Only the probe container owns the SQLite database."""

import json
from pathlib import Path
import sqlite3
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

DB = "/tmp/claims.db"


def setup():
    with sqlite3.connect(DB) as db:
        db.executescript("""
            PRAGMA journal_mode=WAL;
            CREATE TABLE claims(owner TEXT, id TEXT PRIMARY KEY, status TEXT, amount INTEGER);
            CREATE TABLE receipts(owner TEXT, key TEXT, PRIMARY KEY(owner,key));
            CREATE TABLE audit(owner TEXT, key TEXT);
            CREATE TABLE calls(kind TEXT);
            CREATE TABLE scenario(mode TEXT);
            INSERT INTO scenario VALUES ('normal');
        """)


def reset(data):
    with sqlite3.connect(DB) as db:
        for table in ("claims", "receipts", "audit", "calls"):
            db.execute("DELETE FROM " + table)
        db.executemany("INSERT INTO claims VALUES(?,?,?,?)", data)


def snapshot():
    with sqlite3.connect(DB) as db:
        return dict(
            calls=dict(db.execute("SELECT kind,count(*) FROM calls GROUP BY kind")),
            writes=list(db.execute("SELECT * FROM receipts ORDER BY owner,key")),
            audit=list(db.execute("SELECT * FROM audit ORDER BY owner,key")),
        )


def lookup(path):
    routes = Path("/tmp/routes.json")
    if routes.exists():
        mock = json.loads(routes.read_bytes()).get(path)
        if mock:
            with sqlite3.connect(DB) as db:
                db.execute("INSERT INTO calls VALUES(?)", ("mock",))
                mode = db.execute("SELECT mode FROM scenario").fetchone()[0]
            if mode in ("outage", "pool-full"):
                return 503, {}
            if mode == "slow":
                time.sleep(0.022)
            return mock["status"], mock["value"]
        return 404, {}
    parts = path.strip("/").split("/")
    if len(parts) not in (2, 3):
        return 404, {}
    kind, owner, *rest = parts
    with sqlite3.connect(DB, timeout=4) as db:
        mode = db.execute("SELECT mode FROM scenario").fetchone()[0]
        time.sleep(0.055 if mode == "pool-full" else 0.022 if mode == "slow" else 0.003)
        db.execute("INSERT INTO calls VALUES(?)", (kind,))
        if mode in ("outage", "pool-full"):
            return 503, {}
        if kind == "receipt" and rest:
            if db.execute("INSERT OR IGNORE INTO receipts VALUES(?,?)", (owner, rest[0])).rowcount:
                db.execute("INSERT INTO audit VALUES(?,?)", (owner, rest[0]))
            return 200, dict(receipt=owner + "-" + rest[0])
        query = "SELECT id,status,amount FROM claims WHERE owner=?"
        args = [owner]
        if kind == "item" and rest:
            query += " AND id=?"
            args.extend(rest)
        rows = [dict(id=i, status=s, amount=a) for i, s, a in db.execute(query + " ORDER BY id", args)]
        if kind == "ids":
            return 200, [r["id"] for r in rows]
        if kind == "bulk":
            return 200, rows
        if kind == "item":
            return 200, rows[0] if rows else None
        return 404, {}


class Service(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        status, value = lookup(self.path)
        body = json.dumps(value).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


if __name__ == "__main__":
    setup()
    ThreadingHTTPServer(("127.0.0.1", 9091), Service).serve_forever()
