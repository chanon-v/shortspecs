"""
ShortSpecs - Vehicle Size Chart Generator
Flask backend: receives vehicle selections, calls renderer, returns PNG
"""

import os
import json
import io
import base64
from flask import Flask, render_template, request, jsonify
from renderer import render_chart

app = Flask(__name__)

# ── Paths ──────────────────────────────────────────────────────────────────
BASE_DIR   = os.path.dirname(os.path.abspath(__file__))
DATA_FILE  = os.path.join(BASE_DIR, "data", "vehicles.json")
OUTPUT_DIR = os.path.join(BASE_DIR, "output")
os.makedirs(OUTPUT_DIR, exist_ok=True)


# ── Routes ─────────────────────────────────────────────────────────────────

@app.route("/")
def index():
    """Serve the main page."""
    with open(DATA_FILE, encoding="utf-8") as f:
        vehicles = json.load(f)
    return render_template("index.html", vehicles=vehicles)


@app.route("/api/vehicles")
def get_vehicles():
    """Return full vehicle database as JSON."""
    with open(DATA_FILE, encoding="utf-8") as f:
        vehicles = json.load(f)
    return jsonify(vehicles)


@app.route("/api/render", methods=["POST"])
def render():
    """
    Receive selected vehicles + config, generate chart, return base64 PNG.

    Expected JSON body:
    {
      "title": "C-SUV EV PREMIUM 2026",
      "selected": [
        {
          "id": "tesla_model_y",
          "trim": "Long Range AWD",
          "price": 1999000,
          "range_km": 607,
          "battery_kwh": 75,
          "acceleration": 5.0
        },
        ...
      ]
    }
    """
    data = request.get_json()

    if not data or not data.get("selected"):
        return jsonify({"error": "No vehicles selected"}), 400

    if len(data["selected"]) > 5:
        return jsonify({"error": "Maximum 5 vehicles allowed"}), 400

    # Call the Pillow renderer
    img = render_chart(data)

    # Convert to base64 so the browser can display it directly
    buffer = io.BytesIO()
    img.save(buffer, format="PNG", dpi=(150, 150))
    buffer.seek(0)
    img_base64 = base64.b64encode(buffer.read()).decode("utf-8")

    # Also save to output/ for download
    out_path = os.path.join(OUTPUT_DIR, "chart_latest.png")
    img.save(out_path, format="PNG", dpi=(150, 150))

    return jsonify({
        "image": f"data:image/png;base64,{img_base64}",
        "saved_to": out_path
    })


# ── Run ────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    print("ShortSpecs running at http://127.0.0.1:5000")
    app.run(debug=True, port=5000)
