from ollama import chat

response = chat(
    model='llama2:7b',
    messages=[{'role': 'user', 'content': 'Hello!'}],
)
print(response.message.content)
