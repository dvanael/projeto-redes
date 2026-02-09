from flask import Flask, request, jsonify, render_template
import os, json, time

app = Flask(__name__)

DATA = {"last_update": None, "payload": None}
DATA_FILE = "data.json"


def load_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r") as f:
            return json.load(f)
    return DATA


def save_data():
    with open(DATA_FILE, "w") as f:
        json.dump(DATA, f, indent=4)


@app.route("/api/update", methods=["POST"])
def update_data():
    DATA["payload"] = request.json
    DATA["last_update"] = time.time()
    save_data()
    print("CHEGOU")
    return jsonify({"status": "ok"}), 200


@app.route("/api/status", methods=["GET"])
def get_status():
    return jsonify(DATA)


@app.route("/")
def dashboard():
    payload = DATA["payload"]

    if not payload:
        return "<h2>Aguardando dados do servidor...</h2>"

    return render_template(
        "index.html",
        summary=payload["summary"],
        clients=payload["clients"],
        generated_at=payload["generated_at"],
        last_update=DATA["last_update"],
    )


if __name__ == "__main__":
    DATA.update(load_data())
    app.run(host="0.0.0.0", port=8000, debug=True)
