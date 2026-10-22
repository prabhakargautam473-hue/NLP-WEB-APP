

from google import genai

# Teri di hui Google Gemini API key yahan set hai
client = genai.Client(api_key="AQ.Ab8RN6IhV9G7_4UjXEzx9PvAclG6mzdXavBjr_XJaMbJP3QLrA")

def ner(text):
    prompt = f"Extract named entities (NER) from this text and return the entities clearly: {text}"
    response = client.models.generate_content(
        model='gemini-flash-latest',
        contents=prompt,
    )
    return response.text

def sr(text):
    prompt = f"Analyze the sentiment of this text (Positive, Negative, or Neutral): {text}"
    response = client.models.generate_content(
        model="gemini-flash-latest",
        contents=prompt,
    )
    return response.text

def ad(text):
    prompt = f"Check if this text contains any toxic, abusive, or harmful content. Answer briefly: {text}"
    response = client.models.generate_content(
        model="gemini-flash-latest",
        contents=prompt,
    )
    return response.text