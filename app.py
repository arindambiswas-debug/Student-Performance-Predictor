"""Flask web app: form -> prediction + statistical charts + resource monitor."""
import json
import os
import time

import joblib
import numpy as np
import pandas as pd
import psutil
from flask import Flask, jsonify, render_template, request

app = Flask(__name__)
BASE = os.path.dirname(os.path.abspath(__file__))

FEATURES = ["attendance", "study_hours", "previous_marks",
            "assignment_score", "sleep_hours"]
LIMITS = {  # (min, max) for validation
    "attendance": (0, 100), "study_hours": (0, 16),
    "previous_marks": (0, 100), "assignment_score": (0, 100),
    "sleep_hours": (0, 16),
}

model = joblib.load(os.path.join(BASE, "model.pkl"))
with open(os.path.join(BASE, "model_stats.json")) as f:
    stats = json.load(f)
data = pd.read_csv(os.path.join(BASE, "students.csv"))

START = time.time()
request_count = 0


def grade(marks):
    if marks >= 85:
        return "A (Excellent)"
    if marks >= 70:
        return "B (Good)"
    if marks >= 55:
        return "C (Average)"
    if marks >= 40:
        return "D (Needs improvement)"
    return "F (At risk)"


@app.route("/")
def index():
    return render_template("index.html", stats=stats, limits=LIMITS)


@app.route("/predict", methods=["POST"])
def predict():
    global request_count
    request_count += 1
    try:
        values = [float(request.form[k]) for k in FEATURES]
    except (KeyError, ValueError):
        return render_template("index.html", stats=stats, limits=LIMITS,
                               error="Please fill all fields with numbers."), 400
    for k, v in zip(FEATURES, values):
        lo, hi = LIMITS[k]
        if not lo <= v <= hi:
            return render_template(
                "index.html", stats=stats, limits=LIMITS,
                error=f"{k.replace('_', ' ').title()} must be between {lo} and {hi}."), 400

    X = pd.DataFrame([values], columns=FEATURES)
    marks = float(np.clip(model.predict(X)[0], 0, 100))
    return render_template(
        "result.html", marks=round(marks, 1), grade=grade(marks),
        inputs=dict(zip(FEATURES, values)), averages=stats["feature_means"],
        stats=stats)


@app.route("/analytics")
def analytics():
    hist, edges = np.histogram(data["final_marks"].dropna(), bins=10, range=(0, 100))
    labels = [f"{int(edges[i])}-{int(edges[i + 1])}" for i in range(len(hist))]
    sample = data.dropna(subset=["study_hours", "final_marks"]).sample(
        150, random_state=1)
    scatter = [{"x": float(a), "y": float(b)}
               for a, b in zip(sample["study_hours"], sample["final_marks"])]
    corr = data.corr(numeric_only=True)["final_marks"].drop("final_marks").round(3)
    grades = pd.cut(data["final_marks"], [-1, 39.99, 54.99, 69.99, 84.99, 100],
                    labels=["F", "D", "C", "B", "A"]).value_counts().reindex(
        ["A", "B", "C", "D", "F"]).fillna(0).astype(int)
    summary = data.describe().round(2).T[["mean", "std", "min", "max"]]
    return render_template(
        "analytics.html", stats=stats,
        hist_labels=labels, hist_values=hist.tolist(), scatter=scatter,
        corr_labels=list(corr.index), corr_values=corr.tolist(),
        grade_labels=list(grades.index), grade_values=grades.tolist(),
        summary=summary.reset_index().to_dict("records"))


@app.route("/resources")
def resources():
    return render_template("resources.html")


@app.route("/api/resources")
def api_resources():
    """Live CPU / memory / disk of the server (EC2 instance)."""
    vm = psutil.virtual_memory()
    return jsonify({
        "cpu_percent": psutil.cpu_percent(interval=0.3),
        "cpu_cores": psutil.cpu_count(),
        "mem_percent": vm.percent,
        "mem_used_mb": round(vm.used / 1e6),
        "mem_total_mb": round(vm.total / 1e6),
        "disk_percent": psutil.disk_usage("/").percent,
        "uptime_min": round((time.time() - START) / 60, 1),
        "requests_served": request_count,
    })


@app.route("/api/predict", methods=["POST"])
def api_predict():
    """JSON prediction service."""
    global request_count
    request_count += 1
    body = request.get_json(silent=True) or {}
    try:
        values = [float(body[k]) for k in FEATURES]
    except (KeyError, ValueError, TypeError):
        return jsonify(error=f"Send JSON with numeric fields: {FEATURES}"), 400
    marks = float(np.clip(model.predict(pd.DataFrame([values], columns=FEATURES))[0], 0, 100))
    return jsonify(predicted_marks=round(marks, 1), grade=grade(marks))


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
