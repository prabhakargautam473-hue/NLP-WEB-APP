import os
import time
from google import genai

API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
client = genai.Client(api_key="AQ.Ab8RN6IhV9G7_4UjXEzx9PvAclG6mzdXavBjr_XJaMbJP3QLrA") if API_KEY else None

# Pehla model fail ho to agla try hoga
MODELS = ["gemini-flash-latest", "gemini-3.8-flash", "gemini-3.5-flash-lite"]


def ask(prompt):
    if client is None:
        print("GEMINI ERROR: GEMINI_API_KEY set nahi hai")
        return "Server configuration error: API key missing."

    last_error = None
    for model in MODELS:
        for attempt in range(2):  # har model ko 2 baar try karo
            try:
                response = client.models.generate_content(
                    model=model,
                    contents=prompt,
                )
                if response.text:
                    return response.text.strip()
                return "Model ne koi jawab nahi diya, dobara try karo."
            except Exception as e:
                last_error = str(e)
                print(f"GEMINI ERROR [{model}, try {attempt + 1}]:", last_error)
                # Server busy ya limit ho to thoda ruk ke dobara
                if "503" in last_error or "429" in last_error:
                    time.sleep(2)
                    continue
                break  # baaki error me seedha agla model

    if last_error and ("403" in last_error or "API_KEY" in last_error or "PERMISSION" in last_error):
        return "API key galat ya block hai. Nayi key banakar Render me update karo."
    if last_error and "429" in last_error:
        return "Free limit khatam ho gayi, 1 minute baad try karo."
    return "Abhi analysis nahi ho paya, thodi der baad try karo."


def ner(text):
    return ask(
        "Extract named entities from the text below. "
        "List each entity with its type (PERSON, ORGANIZATION, LOCATION, DATE, OTHER).\n\n"
        f"Text: {text}"
    )


def sr(text):
    return ask(
        "Classify the sentiment of the text below as Positive, Negative or Neutral. "
        "Reply with the label first, then one short reason.\n\n"
        f"Text: {text}"
    )


def ad(text):
    return ask(
        "Check whether the text below contains toxic, abusive or harmful content. "
        "Reply with 'Safe' or 'Abusive' first, then one short reason.\n\n"
        f"Text: {text}"
    )