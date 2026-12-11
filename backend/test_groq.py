
import os
from dotenv import load_dotenv
from groq import Groq

load_dotenv()

api_key = os.getenv("GROQ_API_KEY")

if not api_key:
    print("GROQ_API_KEY not found in .env file")
else:
    try:
        client = Groq(api_key=api_key)

        response = client.chat.completions.create(
            model="openai/gpt-oss-20b",
            messages=[
                {
                    "role": "user",
                    "content": "Say Hello to DocuMind AI"
                }
            ],
            temperature=0.5,
            max_completion_tokens=200
        )

        print("Groq API Connected Successfully!")
        print(response.choices[0].message.content)

    except Exception as e:
        print("Groq API Error:", e)
