import ollama

response = ollama.chat(
    model='llama2:7b-chat',
    messages=[
        {
            'role': 'user',
            'content': 'Write a story of snow white'

        }
    ]
)

print("\n=== Llama2 Response ===")
print(response['message']['content'])
print("\n=== Test Successful! ===")