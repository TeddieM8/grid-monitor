"""
dashboard.py - the web back end.

A small Flask app that reads from the SQLite database and exposes:
  /                -> the dashboard web page
  /api/latest     -> the most recent reading (for the big readouts)
  /api/readings   -> the last ~2 minutes of readings (for the chart)
  /api/alerts     -> the most recent alerts (for the alert panel)

The browser polls these endpoints once a second and redraws. The dashboard is
read-only: it never talks to the broker directly, it just reads what the
collector has already stored. That separation - collector writes, dashboard
reads - is deliberate and mirrors how real monitoring systems are layered.

Run with:  python dashboard.py   then open http://localhost:5000
"""

import sqlite3

from flask import Flask, jsonify, render_template

import config

app = Flask(__name__)


def query(sql, args=()):
    conn = sqlite3.connect(config.DB_PATH)
    conn.row_factory = sqlite3.Row
    rows = conn.execute(sql, args).fetchall()
    conn.close()
    return [dict(row) for row in rows]


@app.route("/")
def index():
    return render_template("dashboard.html")


@app.route("/api/latest")
def latest():
    rows = query("SELECT ts, voltage, current, temperature "
                 "FROM readings ORDER BY id DESC LIMIT 1")
    return jsonify(rows[0] if rows else {})


@app.route("/api/readings")
def readings():
    rows = query("SELECT ts, voltage, current, temperature "
                 "FROM readings ORDER BY id DESC LIMIT 120")
    return jsonify(list(reversed(rows)))   # oldest first, for the chart


@app.route("/api/alerts")
def alerts():
    rows = query("SELECT ts, kind, value, message "
                 "FROM alerts ORDER BY id DESC LIMIT 20")
    return jsonify(rows)


if __name__ == "__main__":
    # threaded=True lets the page poll while the DB is also being written to.
    app.run(host="0.0.0.0", port=5000, debug=True, threaded=True)
