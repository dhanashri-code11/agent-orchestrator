from google import genai

client = genai.Client()

response = client.models.generate_content(
    model="gemini-3.5-flash",
    contents="Explain what an AI agent is in 3 simple sentences.",
)

print(response.text)
