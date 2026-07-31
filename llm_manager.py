
import google.generativeai as genai
from groq import Groq
from openai import OpenAI

from config import (
    GEMINI_API_KEY,
    GROQ_API_KEY,
    OPENROUTER_API_KEY
)


if GEMINI_API_KEY:
    genai.configure(api_key=GEMINI_API_KEY)


def get_groq_client():
    if not GROQ_API_KEY:
        raise ValueError("GROQ_API_KEY is not set.")
    return Groq(api_key=GROQ_API_KEY)


def get_openrouter_client():
    if not OPENROUTER_API_KEY:
        raise ValueError("OPENROUTER_API_KEY is not set.")
    return OpenAI(
        base_url="https://openrouter.ai/api/v1",
        api_key=OPENROUTER_API_KEY
    )


def gemini_response(prompt):
    if not GEMINI_API_KEY:
        raise ValueError("GEMINI_API_KEY is not set.")
    try:
        model = genai.GenerativeModel("gemini-2.5-flash")
        response = model.generate_content(prompt)
        return response.text
    except Exception as e:
        # Fallback to gemini-1.5-flash if 2.5 is not available
        model = genai.GenerativeModel("gemini-1.5-flash")
        response = model.generate_content(prompt)
        return response.text


def groq_response(prompt):
    client = get_groq_client()
    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[
            {
                "role": "user",
                "content": prompt
            }
        ]
    )
    return response.choices[0].message.content


def openrouter_response(prompt):
    client = get_openrouter_client()
    response = client.chat.completions.create(
        model="meta-llama/llama-3.1-8b-instruct",
        messages=[
            {
                "role": "user",
                "content": prompt
            }
        ]
    )
    return response.choices[0].message.content

        
def auto_response(prompt):

    providers = [
        ("Gemini", gemini_response),
        ("Groq", groq_response),
        ("OpenRouter", openrouter_response)
    ]

    for provider_name, provider_function in providers:
        try:
            answer = provider_function(prompt)
            return {
                "provider": provider_name,
                "answer": answer
            }

        except Exception as e:
            print(f"{provider_name} Failed:", e)

    return {
        "provider": "None",
        "answer": "❌ All AI models are currently unavailable. Please try again later."
    }

def provider_response(provider, prompt):

    providers = {
        "Gemini": [
            ("Gemini", gemini_response),
            ("Groq", groq_response),
            ("OpenRouter", openrouter_response)
        ],

        "Groq": [
            ("Groq", groq_response),
            ("OpenRouter", openrouter_response),
            ("Gemini", gemini_response)
        ],

        "OpenRouter": [
            ("OpenRouter", openrouter_response),
            ("Groq", groq_response),
            ("Gemini", gemini_response)
        ]
    }

    for provider_name, provider_function in providers[provider]:

        try:

            answer = provider_function(prompt)

            return {
                "provider": provider_name,
                "answer": answer
            }

        except Exception as e:

            print(f"{provider_name} Failed:", e)

    return {
        "provider": "None",
        "answer": "❌ All AI models are unavailable."
    }
def generate_response(provider, prompt):

    if provider == "Auto":
        return auto_response(prompt)

    return provider_response(provider, prompt)   
