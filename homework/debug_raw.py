"""
Debug: Show RAW responses from Mistral for each version.
Helps identify what's actually being returned.
"""

from extraction_agent import call_ollama
from prompts import get_prompt, list_versions

# Load test file
with open("samples/simple_meeting_ua.txt", 'r', encoding='utf-8') as f:
    test_text = f.read()

versions = ["v1.0", "v1.1", "v1.2", "v2.0", "v3.0", "v4.0", "v5.0", "v6.0", "v7.0"]

print("\n" + "=" * 100)
print("DEBUG: RAW RESPONSES FROM MISTRAL")
print("=" * 100)

for version in versions:
    system_prompt = get_prompt(version, "ua")

    # Build prompt like extraction_agent does (system + user combined)
    full_prompt = f"""{system_prompt}

ТЕКСТ СТЕНОГРАМИ:
{test_text}"""

    print(f"\n{'='*100}")
    print(f"VERSION: {version}")
    print(f"{'='*100}")
    print(f"Prompt length: {len(full_prompt)} chars")
    print(f"Prompt description: {list_versions()[version]}")
    print()

    # Call Mistral directly
    response, latency = call_ollama(full_prompt, model="mistral")

    if response:
        print(f"[RESPONSE - {latency:.2f}s]")
        print("-" * 100)
        # Show first 800 chars to see structure
        print(response[:800])
        print()
        if len(response) > 800:
            print(f"... [total {len(response)} chars]")
        print()
        # Try to identify what went wrong
        if "{" not in response:
            print("[!] WARNING: No JSON detected in response!")
        elif "}" not in response:
            print("[!] WARNING: Incomplete JSON (no closing brace)")
        print()
    else:
        print("[ERROR] No response from Ollama")
        print()
