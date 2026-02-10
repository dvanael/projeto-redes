from flask import Flask, request, jsonify, render_template
import os, json, time

app = Flask(__name__)

data = {"last_update": None, "payload": None}


@app.route("/api/update", methods=["POST"])
def update_data():
    data["payload"] = request.json
    data["last_update"] = time.time()
    return jsonify({"status": "ok"}), 200


@app.route("/api/data", methods=["GET"])
def get_status():
    return jsonify(data)


@app.route("/")
def dashboard():
    payload = data["payload"]

    if not payload:
        return "<h2>Aguardando dados do servidor...</h2>"

    return render_template(
        "index.html",
        summary=payload["summary"],
        clients=payload["clients"],
        generated_at=payload["generated_at"],
        last_update=data["last_update"],
    )


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8888, debug=True)
