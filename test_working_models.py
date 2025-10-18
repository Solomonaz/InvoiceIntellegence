# test_working_models.py
import os
from dotenv import load_dotenv

load_dotenv()

print("Finding working models...\n")

# Test Gemini - List available models
print("1. Google Gemini - Available models:")
try:
    import google.generativeai as genai
    api_key = os.environ.get('GEMINI_API_KEY')
    if api_key:
        genai.configure(api_key=api_key)
        
        # Try different model names
        models_to_try = [
            'gemini-1.5-flash',
            'gemini-1.5-pro', 
            'gemini-pro',
            'gemini-1.0-pro'
        ]
        
        for model_name in models_to_try:
            try:
                model = genai.GenerativeModel(model_name)
                response = model.generate_content('Say "OK"')
                print(f"   ✅ {model_name} - WORKS!")
                break
            except Exception as e:
                print(f"   ❌ {model_name} - {str(e)[:60]}")
except Exception as e:
    print(f"   Error: {e}")

# Test Groq - List available models
print("\n2. Groq - Available models:")
try:
    from groq import Groq
    api_key = os.environ.get('GROQ_API_KEY')
    if api_key:
        client = Groq(api_key=api_key)
        
        # Try different model names
        models_to_try = [
            'llama-3.3-70b-versatile',
            'llama-3.1-70b-versatile',
            'mixtral-8x7b-32768',
            'gemma2-9b-it'
        ]
        
        for model_name in models_to_try:
            try:
                response = client.chat.completions.create(
                    model=model_name,
                    messages=[{"role": "user", "content": "Say OK"}],
                    max_tokens=5
                )
                print(f"   ✅ {model_name} - WORKS!")
                break
            except Exception as e:
                print(f"   ❌ {model_name} - {str(e)[:60]}")
except Exception as e:
    print(f"   Error: {e}")

print("\n" + "="*60)