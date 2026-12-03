"""Tableau de bord web pour les résultats du pipeline Spark (logs NASA 1995)."""
import csv
import os
from datetime import datetime
from pathlib import Path

from flask import Flask, jsonify, render_template, request, send_file

BASE = Path(__file__).resolve().parent
RES = Path(os.environ.get("RESULTS_DIR", BASE.parent / "resultats"))
PERIODS = {"jul95": "juillet 1995", "aug95": "août 1995", "jul_aug95": "juillet + août 1995"}
DATASETS = {"top_pages", "status", "top_hosts", "by_hour", "errors_404"}
TEXT = {"endpoint", "host", "dataset"}

app = Flask(__name__)


def folder(period):
    """resultats/<periode>/ si présent ; les résultats actuels (à la racine) = juillet."""
    sub = RES / period
    if sub.is_dir():
        return sub
    return RES if period == "jul95" else None


def num(v):
    try:
        f = float(v)
        return int(f) if f.is_integer() and "." not in v else f
    except ValueError:
        return v


def read_csv(path):
    if not path or not path.exists():
        return None
    with open(path, encoding="utf-8", newline="") as fh:
        return [{k: (v if k in TEXT else num(v)) for k, v in row.items()} for row in csv.DictReader(fh)]


def load(name, period):
    d = folder(period)
    return read_csv(d / f"{name}.csv") if d else None


@app.get("/")
def index():
    return render_template("index.html")


@app.get("/api/periods")
def periods():
    return jsonify([{"id": p, "label": l, "available": load("status", p) is not None}
                    for p, l in PERIODS.items()])


def stats(p):
    """Indicateurs clés d'une période, ou None si ses résultats n'existent pas."""
    status, hours = load("status", p), load("by_hour", p)
    if not status or not hours:
        return None
    total = sum(r["nb_requetes"] for r in status)
    count = lambda pred: sum(r["nb_requetes"] for r in status if pred(r["status"]))
    peak = max(hours, key=lambda r: r["nb_requetes"])
    return dict(label=PERIODS.get(p, p), total=total,
                success_rate=100 * count(lambda s: s < 400) / total,
                error_rate=100 * count(lambda s: s >= 400) / total,
                n404=count(lambda s: s == 404),
                peak_hour=peak["heure"], peak_requests=peak["nb_requetes"],
                hours=[round(100 * r["nb_requetes"] / total, 3) for r in sorted(hours, key=lambda r: r["heure"])])


@app.get("/api/summary")
def summary():
    p = request.args.get("period", "jul95")
    st = stats(p)
    if not st:
        return jsonify(error="Résultats introuvables pour cette période"), 404
    st.pop("hours")
    mtime = (folder(p) / "status.csv").stat().st_mtime
    return jsonify(**st, updated=datetime.fromtimestamp(mtime).isoformat(timespec="minutes"))


@app.get("/api/compare")
def compare():
    """Indicateurs de toutes les périodes disponibles (part du trafic par heure incluse)."""
    return jsonify([{"id": p, **st} for p in PERIODS if (st := stats(p))])


@app.get("/api/benchmark")
def benchmark():
    rows = read_csv(RES / "benchmark.csv")
    return jsonify(rows) if rows is not None else (jsonify(error="benchmark.csv introuvable"), 404)


@app.get("/api/export/<name>.csv")
def export(name):
    if name not in DATASETS | {"benchmark"}:
        return jsonify(error="Jeu de données inconnu"), 404
    d = RES if name == "benchmark" else folder(request.args.get("period", "jul95"))
    f = d / f"{name}.csv" if d else None
    if not f or not f.exists():
        return jsonify(error="Résultats introuvables"), 404
    return send_file(f, mimetype="text/csv", as_attachment=True, download_name=f"{name}.csv")


@app.get("/api/<name>")
def dataset(name):
    if name not in DATASETS:
        return jsonify(error="Jeu de données inconnu"), 404
    rows = load(name, request.args.get("period", "jul95"))
    return jsonify(rows) if rows is not None else (jsonify(error="Résultats introuvables"), 404)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
