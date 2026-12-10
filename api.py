import os
import json
import time
from google import genai
from google.genai import types

API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
client = genai.Client(api_key=API_KEY) if API_KEY else None

MODELS = ["gemini-flash-latest", "gemini-3.8-flash", "gemini-3.5-flash-lite"]

_cache = {}


def ask_json(prompt):
    if client is None:
        print("GEMINI ERROR: GEMINI_API_KEY set nahi hai")
        return None

    if prompt in _cache:
        return _cache[prompt]

    for model in MODELS:
        for attempt in range(2):
            try:
                response = client.models.generate_content(
                    model=model,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        response_mime_type="application/json",
                        temperature=0,
                    ),
                )
                raw_text = response.text
                if not raw_text:
                    print(f"GEMINI WARNING [{model}, try {attempt + 1}]: empty response.text")
                    break

                data = json.loads(raw_text)
                if len(_cache) > 200:
                    _cache.clear()
                _cache[prompt] = data
                return data
            except Exception as e:
                err = str(e)
                print(f"GEMINI ERROR [{model}, try {attempt + 1}]:", err[:200])
                if "429" in err:
                    break
                if "503" in err:
                    time.sleep(2)
                    continue
                break
    return None


def _score(x):
    try:
        return round(min(max(float(x), 0.0), 1.0), 4)
    except Exception:
        return 0.0


def ner(text):
    if not text or not str(text).strip():
        return []

    data = ask_json(
        "Extract named entities from the text. Return a JSON array of objects "
        'with keys: "word" (string), "entity_group" (one of PER, ORG, LOC, MISC), '
        '"score" (confidence 0 to 1). Return [] if there are none.\n\n'
        f"Text: {text}"
    )
    if not isinstance(data, list):
        return None

    results = []
    for e in data:
        if isinstance(e, dict) and e.get("word"):
            results.append({
                "word": str(e.get("word", "")),
                "entity_group": str(e.get("entity_group", "MISC")).upper(),
                "score": _score(e.get("score", 0.9)),
            })
    return results


def sr(text):
    if not text or not str(text).strip():
        return [{"label": "neutral", "score": 0.0}]

    data = ask_json(
        "Classify the sentiment of the text. Return a JSON object with keys: "
        '"label" (one of positive, neutral, negative) and "score" (confidence 0 to 1).\n\n'
        f"Text: {text}"
    )
    if not isinstance(data, dict):
        return None

    label = str(data.get("label", "neutral")).lower()
    if label not in ("positive", "neutral", "negative"):
        label = "neutral"
    return [{"label": label, "score": _score(data.get("score", 0.9))}]


def ad(text):
    if not text or not str(text).strip():
        return [{"label": "safe", "score": 1.0}]

    data = ask_json(
        "Check if the text is toxic, abusive or harmful. Return a JSON object with keys: "
        '"label" (either toxic or safe) and "score" (confidence 0 to 1).\n\n'
        f"Text: {text}"
    )
    if not isinstance(data, dict):
        return None

    label = "toxic" if str(data.get("label", "")).lower() == "toxic" else "safe"
    return [{"label": label, "score": _score(data.get("score", 0.9))}]
        return None
    label = "toxic" if str(data.get("label", "")).lower() == "toxic" else "safe"
    return [{"label": label, "score": _score(data.get("score", 0.9))}]
