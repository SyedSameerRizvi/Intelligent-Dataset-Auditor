import json
from collections import Counter
from pathlib import Path

"""
This expects you to manually run audits via API and save the findings JSON
into reports/examples/*.json, OR extend this script to call the API.
This is intentionally simple and offline for repeatability.
"""

EXAMPLES = Path("reports/examples")

def main():
    counters = Counter()
    files = list(EXAMPLES.glob("*findings*.json"))
    if not files:
        print("No findings files found in reports/examples. Save findings JSON first.")
        return

    for fp in files:
        data = json.loads(fp.read_text(encoding="utf-8"))
        for item in data.get("items", []):
            counters[item["issue_name"]] += 1

    print("Finding frequency across saved examples:")
    for k, v in counters.most_common():
        print(f"{v:>3}  {k}")

if __name__ == "__main__":
    main()
