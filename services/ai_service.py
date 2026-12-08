from openai import OpenAI
from flask import current_app

SYSTEM_PROMPT = "You are NOVA, a helpful personal assistant. Be clear, accurate, respectful, and concise. If unsure, say so."

def _client():
    key = current_app.config.get("OPENAI_API_KEY")
    if not key:
        raise RuntimeError("OpenAI API key is not configured. Add OPENAI_API_KEY to your .env file.")
    return OpenAI(api_key=key)

def chat_reply(messages):
    response = _client().chat.completions.create(
        model=current_app.config["OPENAI_MODEL"],
        messages=[{"role": "system", "content": SYSTEM_PROMPT}] + messages[-12:],
        temperature=0.5,
    )
    return response.choices[0].message.content or "I couldn't generate a response."

def summarize_text(text):
    response = _client().chat.completions.create(
        model=current_app.config["OPENAI_MODEL"],
        messages=[
            {"role": "system", "content": "Summarize the supplied document accurately with headings and bullet points. Do not invent facts."},
            {"role": "user", "content": text[:24000]},
        ],
        temperature=0.2,
    )
    return response.choices[0].message.content or "No summary was generated."
