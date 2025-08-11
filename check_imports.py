import importlib.util
import sys

pkgs = [
    "streamlit",
    "requests",
    "bs4",
    "plotly",
    "openai",
    "dotenv",
    "tenacity",
    "fastapi",
    "tldextract",
]
missing = [p for p in pkgs if importlib.util.find_spec(p) is None]
print("MISSING:", missing)
sys.exit(1 if missing else 0) 