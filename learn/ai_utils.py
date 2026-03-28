from openai import OpenAI
from django.conf import settings
import json

client = OpenAI(api_key=settings.OPENAI_API_KEY)


def generate_quiz_from_text(content):
    prompt = f"""
    Génère 5 questions de quiz en JSON.

    Format:
    [
      {{
        "question": "...",
        "options": ["A", "B", "C", "D"],
        "answer": "..."
      }}
    ]

    Texte:
    {content}
    """

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "user", "content": prompt}
        ],
        temperature=0.7
    )

    return response.choices[0].message.content