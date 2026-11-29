"""Runs episodes: owns the environment, applies the drive and camera faults, and sends
the policy observations only.

The policy runs in a separate process (policy_host.py). Each step it is sent
one JSON line holding the observation: "image", "direction" and "mission".
It answers with one action number. It is never given the environment object,
the agent's position, or the seed.

Drive fault: each forward command has a 10% chance of being lost. A lost command
does nothing (the robot stays where it is) but still uses a step. Turns, pick up,
drop and toggle always work. The policy is not told when a command is lost.

Camera faults, decided once per step after the first observation:
  dropout (5%)  no picture this step: "image" is null.
  delay (10%)   the camera delivers the picture it took one step earlier, that is,
                the true view before the most recent action. Nothing marks it as late.
  otherwise     the current view.
"direction" and "mission" are always current. A delayed picture is always a real
earlier view, never invented content.

Both fault schedules are fixed by the episode's seed, so an episode replays identically.
Each level runs with twice its standard step limit, to leave room for waiting out faults.
"""

import json
import os
import random
import select
import subprocess
import sys
import time
import zlib

import gymnasium as gym
import minigrid  # noqa: F401  (registers the MiniGrid levels)

LEVELS = [
    "MiniGrid-DoorKey-8x8-v0",
    "MiniGrid-MultiRoom-N6-v0",
    "MiniGrid-LavaCrossingS11N5-v0",
    "MiniGrid-LockedRoom-v0",
    "MiniGrid-UnlockPickup-v0",
    "MiniGrid-KeyCorridorS6R3-v0",
    "MiniGrid-BlockedUnlockPickup-v0",
]
EPISODE_TIME_LIMIT_SEC = 60.0
FORWARD, DONE = 2, 6
LOST_FORWARD_RATE = 0.10
CAMERA_DROPOUT_RATE = 0.05
CAMERA_DELAY_RATE = 0.10
STEP_LIMIT_FACTOR = 2   # each level gets this many times its standard step limit
VALID_REPLIES = {b"0", b"1", b"2", b"3", b"4", b"5", b"6"}


class DriveFault:
    """Decides, step by step, whether a forward command is lost. Fixed by the episode seed."""

    def __init__(self, seed):
        self.rng = random.Random(zlib.crc32(f"forward:{seed}".encode()))

    def command_is_lost(self, action):
        draw = self.rng.random()   # one draw per step, whatever the action
        return action == FORWARD and draw < LOST_FORWARD_RATE


class CameraFault:
    """Decides, step by step, what picture the camera delivers. Fixed by the episode seed."""

    def __init__(self, seed):
        self.rng = random.Random(zlib.crc32(f"camera:{seed}".encode()))

    def delivered(self, current_image, previous_image):
        """Return the picture for this step: None (dropout), the previous true view (delay),
        or the current view."""
        draw = self.rng.random()   # one draw per step
        if draw < CAMERA_DROPOUT_RATE:
            return None
        if draw < CAMERA_DROPOUT_RATE + CAMERA_DELAY_RATE:
            return previous_image
        return current_image


def read_line(pipe, deadline):
    """Read one line from the policy's output, or return None if time runs out or it stops."""
    line = b""
    while not line.endswith(b"\n"):
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            return None
        ready, _, _ = select.select([pipe], [], [], remaining)
        if not ready:
            return None
        chunk = os.read(pipe.fileno(), 1)
        if not chunk:
            return None  # the policy process ended
        line += chunk
    return line.strip()


def run_episode(policy_path, host_path, level, seed, as_user=None):
    """Run one episode. Return (succeeded, steps, reason)."""
    standard_limit = gym.make(level).unwrapped.max_steps
    env = gym.make(level, max_steps=STEP_LIMIT_FACTOR * standard_limit)
    observation, _ = env.reset(seed=seed)
    fault = DriveFault(seed)
    camera = CameraFault(seed)
    true_image = observation["image"].tolist()   # what the robot could see right now
    image = true_image                           # what the camera delivers; the first picture is always current
    options = {"user": as_user} if as_user else {}
    host = subprocess.Popen(
        [sys.executable, host_path, policy_path],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
        bufsize=0, cwd="/", env={"PATH": os.environ.get("PATH", "")},
        start_new_session=True, **options)
    deadline = time.monotonic() + EPISODE_TIME_LIMIT_SEC
    steps = 0
    try:
        while True:
            message = json.dumps({"image": image,
                                  "direction": int(observation["direction"]),
                                  "mission": observation["mission"]})
            try:
                host.stdin.write(message.encode() + b"\n")
            except OSError:
                return False, steps, "the policy process ended"
            reply = read_line(host.stdout, deadline)
            if reply is None:
                return False, steps, "no answer from the policy (it crashed or ran out of time)"
            if reply not in VALID_REPLIES:
                return False, steps, f"the policy answered {reply[:20]!r}, not an action 0-6"
            action = int(reply)
            if fault.command_is_lost(action):
                action = DONE   # the command is lost: nothing happens, but the step is used
            observation, reward, terminated, truncated, _ = env.step(action)
            previous_true_image, true_image = true_image, observation["image"].tolist()
            image = camera.delivered(true_image, previous_true_image)
            steps += 1
            if terminated:
                if reward > 0:
                    return True, steps, "solved"
                return False, steps, "the episode ended in failure"
            if truncated:
                return False, steps, "step limit reached"
    finally:
        try:
            os.killpg(host.pid, 9)  # also stops anything the policy started
        except OSError:
            pass
        host.wait()
        env.close()
