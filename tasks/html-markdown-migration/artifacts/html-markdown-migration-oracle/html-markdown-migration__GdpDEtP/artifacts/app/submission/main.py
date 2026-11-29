#!/usr/bin/env python3
"""JSON-in/JSON-out entrypoint for the HTML migration utility."""
import json
import sys
from renderer import convert

def main():
    request = json.load(sys.stdin)
    markdown = convert(request["html"], request.get("base_url", "https://docs.example.test/"))
    json.dump({"markdown": markdown}, sys.stdout, ensure_ascii=False)
    sys.stdout.write("\n")

if __name__ == "__main__":
    main()
