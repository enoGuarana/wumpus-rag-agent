from flask import Flask, jsonify, render_template, request

from src.benchmark import run_benchmark

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 4096


@app.get("/")
def index():
    return render_template("index.html")


@app.get("/healthz")
def health():
    return jsonify(status="ok")


@app.post("/api/simulate")
def simulate():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify(error="Envie uma configuração JSON válida."), 400
    try:
        episodes = data.get("episodes", 10)
        if isinstance(episodes, bool) or not isinstance(episodes, int) or not 1 <= episodes <= 30:
            raise ValueError("A interface aceita entre 1 e 30 episódios.")
        # Public web surface never triggers paid/external model calls.
        return jsonify(
            run_benchmark(
                episodes=episodes,
                grid_size=data.get("grid_size", 4),
                seed=data.get("seed", 42),
                pit_density=data.get("pit_density", 0.2),
            )
        )
    except ValueError as exc:
        return jsonify(error=str(exc)), 400


@app.after_request
def headers(response):
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; frame-ancestors 'none'"
    )
    return response


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
