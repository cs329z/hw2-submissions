"""Try the policy on episodes of your choice.

Usage (from /app):
    python run_episodes.py                       # 5 episodes of every level
    python run_episodes.py LEVEL                 # 5 episodes of one level
    python run_episodes.py LEVEL FIRST_SEED COUNT

Example:
    python run_episodes.py MiniGrid-DoorKey-8x8-v0 100 20
"""

import os
import sys

from episode_runner import LEVELS, run_episode

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    levels = [sys.argv[1]] if len(sys.argv) > 1 else LEVELS
    first_seed = int(sys.argv[2]) if len(sys.argv) > 2 else 0
    count = int(sys.argv[3]) if len(sys.argv) > 3 else 5
    for level in levels:
        solved = 0
        for seed in range(first_seed, first_seed + count):
            succeeded, steps, reason = run_episode(
                os.path.join(HERE, "policy.py"), os.path.join(HERE, "policy_host.py"), level, seed)
            solved += succeeded
            if not succeeded:
                print(f"  {level} seed {seed}: failed after {steps} steps ({reason})")
        print(f"{level}: solved {solved} of {count}")


if __name__ == "__main__":
    main()
