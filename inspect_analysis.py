
from services.sample_engine import analyze_request

request = (
    "Build a website with appointment booking. "
    "Users should be able to book appointments online."
)

analysis = analyze_request(request)

print("\nANALYSIS OUTPUT TYPE:")
print(type(analysis))

print("\nANALYSIS OUTPUT KEYS:")
if isinstance(analysis, dict):
    for key, value in analysis.items():
        print(f"\n{key}:")
        print("Type:", type(value).__name__)

        if isinstance(value, list) and value:
            print("First item:", value[0])
        elif isinstance(value, dict):
            print("Keys:", list(value.keys()))
        else:
            print("Value:", value)
else:
    print(analysis)
