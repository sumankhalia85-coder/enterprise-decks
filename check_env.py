"""Run this to check which features are active."""
import os
from pathlib import Path

env_path = Path(__file__).parent / ".env"
if env_path.exists():
    for line in env_path.read_text().splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip())

print("\n=== DeckEngine Feature Status ===")
print(f"OpenAI (deck generation):  {'✅ SET' if os.environ.get('OPENAI_API_KEY','').startswith('sk-') else '❌ MISSING — add to .env'}")
print(f"Unsplash (stock images):   {'✅ SET' if os.environ.get('UNSPLASH_ACCESS_KEY') else '❌ not set'}")
print(f"Pexels (stock images):     {'✅ SET' if os.environ.get('PEXELS_API_KEY') else '❌ not set'}")
print()
print("To fix: create/edit C:\\Users\\Khalia\\enterprise-decks\\.env with your keys")
print("Format:")
print("  OPENAI_API_KEY=sk-...")
print("  UNSPLASH_ACCESS_KEY=...")
print("  PEXELS_API_KEY=...")
