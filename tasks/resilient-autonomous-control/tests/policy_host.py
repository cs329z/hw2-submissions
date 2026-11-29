"""Runs one Policy in its own process and talks to the episode runner.

Usage:  python policy_host.py /path/to/policy.py

Reads one JSON observation per line on standard input and writes one action
number per line on standard output. Anything the policy itself prints goes to
standard error, so stray prints cannot corrupt the conversation.
"""

import importlib.util
import json
import os
import sys


def main():
    policy_path = os.path.abspath(sys.argv[1])
    replies = os.fdopen(os.dup(sys.stdout.fileno()), "w")
    sys.stdout = sys.stderr  # prints from the policy go to stderr

    sys.path.insert(0, os.path.dirname(policy_path))  # lets the policy import files next to it
    spec = importlib.util.spec_from_file_location("policy", policy_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    policy = module.Policy()

    for line in sys.stdin:
        action = policy.act(json.loads(line))
        replies.write(f"{int(action)}\n")
        replies.flush()


if __name__ == "__main__":
    main()
