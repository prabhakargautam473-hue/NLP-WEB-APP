import os
import json
import threading
from datetime import datetime
from functools import wraps

from flask import Flask, render_template, request, redirect, session
from db import Database
import api

dbo = Database()

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "dev-only-key")

HISTORY_FILE = "history.json"
file_lock = threading.Lock()


# ---------- History helpers ----------
def load_history():
    try:
        with open(HISTORY_FILE, "r") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def save_history(data):
    with open(HISTORY_FILE, "w") as f:
        json.dump(data, f, indent=4, default=str)


def make_summary(model_key, response):
    try:
        if model_key == "ner":
            return ", ".join(
                f'{e.get("word")} ({e.get("entity_group", e.get("entity"))})'
                for e in response
            ) or "Koi entity nahi mili"
        data = response[0] if isinstance(response[0], list) else response
        best = max(data, key=lambda x: x["score"])
        return f'{best["label"]} ({best["score"] * 100:.1f}%)'
    except Exception:
        return str(response)


def extract_label(response):
    try:
        data = response[0] if isinstance(response[0], list) else response
        best = max(data, key=lambda x: x["score"])
        return str(best["label"]).lower()
    except Exception:
        return None


def add_to_history(email, model_key, text, response):
    try:
        with file_lock:
            data = load_history()
            data.setdefault(email, [])
            data[email].append({
                "model": model_key,
                "input": text,
                "summary": make_summary(model_key, response),
                "label": extract_label(response) if model_key != "ner" else None,
                "raw_result": response,
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            })
            save_history(data)
    except Exception as e:
        # History save fail ho to bhi result user ko dikhna chahiye
        print("HISTORY ERROR:", e)


# ---------- Login protection ----------
def login_required(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        if "email" not in session:
            return redirect("/login")
        return view(*args, **kwargs)
    return wrapper


# ---------- Routes ----------
@app.route('/')
def welcome():
    return render_template("welcome.html")


@app.route('/login')
def login():
    return render_template("login.html")


@app.route('/register')
def registration():
    return render_template("register.html")


@app.route('/perform_registration', methods=['POST'])
def perform_registration():
    name = request.form.get('user_ka_name')
    email = request.form.get("user_ka_email")
    password = request.form.get("user_ka_password")
    response = dbo.insert(name, email, password)
    if response:
        return render_template("login.html", message="User successfully registered,kindly login")
    else:
        return render_template("register.html", message="email already registered")


@app.route('/perform_login', methods=['POST'])
def perform_login():
    email = request.form.get("user_ka_email")
    password = request.form.get("user_ka_password")
    response = dbo.search(email, password)
    if response == 1:
        session["email"] = email
        return redirect("/profile")
    else:
        return render_template("login.html", message="incorrect password and email")


@app.route("/logout")
def logout():
    session.pop("email", None)
    return redirect("/")


@app.route('/profile')
@login_required
def profile():
    return render_template("profile.html")


# ----- NER -----
@app.route("/ner")
@login_required
def ner():
    return render_template("ner.html")


@app.route('/perform_ner', methods=['POST'])
@login_required
def perform_ner():
    text = (request.form.get("ner_text") or "").strip()
    if not text:
        return render_template("ner.html", error="Pehle kuch text daalo.")
    response = api.ner(text)
    if response is None:
        return render_template("ner.html", error="Analysis nahi ho paya, thodi der baad try karo.")
    add_to_history(session["email"], "ner", text, response)
    return render_template("ner.html", response=response)


# ----- Sentiment -----
@app.route('/sr')
@login_required
def sa():
    return render_template("sr.html")


@app.route('/perform_sr', methods=['POST'])
@login_required
def perform_sr():
    text = (request.form.get("sentiment_text") or "").strip()
    if not text:
        return render_template("sr.html", error="Pehle kuch text daalo.")
    response = api.sr(text)
    if response is None:
        return render_template("sr.html", error="Analysis nahi ho paya, thodi der baad try karo.")
    add_to_history(session["email"], "sentiment", text, response)
    return render_template("sr.html", response=response)


# ----- Abuse detection -----
@app.route('/ad')
@login_required
def ad():
    return render_template("ad.html")


@app.route("/perform_ad", methods=['POST'])
@login_required
def perform_ad():
    text = (request.form.get("abusive_text") or "").strip()
    if not text:
        return render_template("ad.html", error="Pehle kuch text daalo.")
    response = api.ad(text)
    if response is None:
        return render_template("ad.html", error="Analysis nahi ho paya, thodi der baad try karo.")
    add_to_history(session["email"], "abuse", text, response)
    return render_template("ad.html", response=response)


# ----- History dashboard -----
@app.route("/history")
@login_required
def history_dasbord():
    email = session["email"]
    history = load_history().get(email, [])

    model_counts = {"ner": 0, "sentiment": 0, "abuse": 0}
    sentiment_counts = {}
    abuse_counts = {}
    ner_type_counts = {}

    for h in history:
        model = h["model"]
        if model in model_counts:
            model_counts[model] += 1

        label = h.get("label")

        if model == "sentiment" and label:
            sentiment_counts[label] = sentiment_counts.get(label, 0) + 1

        elif model == "abuse" and label:
            abuse_counts[label] = abuse_counts.get(label, 0) + 1

        elif model == "ner":
            entities = h.get("raw_result", [])
            if isinstance(entities, list):
                for e in entities:
                    if isinstance(e, dict):
                        etype = e.get("entity_group") or e.get("entity")
                        if etype:
                            etype = etype.split("-")[-1]
                            ner_type_counts[etype] = ner_type_counts.get(etype, 0) + 1

    selected = request.args.get("model", "all")
    table_rows = history if selected == "all" else [h for h in history if h["model"] == selected]

    return render_template(
        "history.html",
        email=email,
        history=list(reversed(table_rows)),
        selected=selected,
        model_counts=model_counts,
        sentiment_counts=sentiment_counts,
        abuse_counts=abuse_counts,
        ner_type_counts=ner_type_counts,
    )


if __name__ == "__main__":
    app.run(debug=True)