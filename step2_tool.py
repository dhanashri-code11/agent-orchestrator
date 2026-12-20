from datetime import datetime

from google import genai
from google.genai import types

client = genai.Client()


def get_current_time() -> str:
    """Returns the current date and time on the user's computer."""
    print("[tool called: get_current_time]")
    return datetime.now().strftime("%A, %d %B %Y, %I:%M %p")


response = client.models.generate_content(
    model="gemini-3.5-flash",
    contents="What is the current date and time? Answer in one sentence.",
    config=types.GenerateContentConfig(tools=[get_current_time]),
)

print(response.text)