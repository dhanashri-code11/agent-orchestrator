import anthropic

client = anthropic.Anthropic()

response = client.messages.create(
    model="claude-sonnet-5-5",
    max_tokens=500,
    messages=[
        {"role": "user", "content": "Explain what an AI agent is in 3 simple sentences."}
    ],
)

print(response.content[0].text)