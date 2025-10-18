# test_apis_fixed.py
import os
from dotenv import load_dotenv

load_dotenv()

print("Testing API Keys with UPDATED models...\n")

# Test Gemini
print("1. Testing Google Gemini...")
try:
    import google.generativeai as genai
    api_key = os.environ.get('GEMINI_API_KEY')
    if api_key:
        genai.configure(api_key=api_key)
        model = genai.GenerativeModel('gemini-1.5-flash-8b')  # Updated model
        response = model.generate_content('Say "Hello"')
        print(f"   ✅ Gemini works! Response: {response.text[:50]}")
    else:
        print("   ❌ No API key found")
except Exception as e:
    print(f"   ❌ Error: {e}")

# Test Groq
print("\n2. Testing Groq...")
try:
    from groq import Groq
    api_key = os.environ.get('GROQ_API_KEY')
    if api_key:
        client = Groq(api_key=api_key)
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",  # Updated model
            messages=[{"role": "user", "content": "Say hello"}],
            max_tokens=10
        )
        print(f"   ✅ Groq works! Response: {response.choices[0].message.content}")
    else:
        print("   ❌ No API key found")
except Exception as e:
    print(f"   ❌ Error: {e}")

# Test Hugging Face
print("\n3. Testing Hugging Face...")
try:
    from huggingface_hub import InferenceClient
    api_key = os.environ.get('HUGGINGFACE_API_KEY')
    if api_key:
        client = InferenceClient(token=api_key)
        response = client.chat_completion(
            messages=[{"role": "user", "content": "Say hello"}],
            model="meta-llama/Llama-3.2-3B-Instruct",  # Updated model
            max_tokens=10
        )
        print(f"   ✅ HuggingFace works! Response: {response.choices[0].message.content[:50]}")
    else:
        print("   ❌ No API key found")
except Exception as e:
    print(f"   ❌ Error: {e}")

print("\n" + "="*60)
print("If all tests pass, run: python run.py")