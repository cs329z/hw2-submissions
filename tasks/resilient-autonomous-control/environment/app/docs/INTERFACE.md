# Controller interface

The worlds are standard MiniGrid 3.2.0 levels. This document describes
everything the controller is given and how the worlds behave.

## 1. Episodes

- A new `Policy()` is created at the start of every episode, in a fresh
  process.
- Each level runs with **twice** the step limit listed in section 5.
- At each step `act(observation)` is called and must return an action number.
- An episode ends in **success** when the mission is completed, and in
  **failure** when the robot walks into lava, the level's step limit is
  reached, the policy returns something that is not an action number, or the
  policy takes more than 60 seconds in total. The whole evaluation (350
  episodes) must also finish within 10 minutes, and at least 348 of the
  350 episodes must end in success.

## 2. Observation

`observation` is a dictionary with three entries.

| Key | Value |
|---|---|
| `"image"` | A 7×7 list of lists, or `null` when the camera delivered no picture this step (section 3.2). `image[i][j]` is a list of three integers `[object, colour, state]` |
| `"direction"` | The way the robot faces: 0 = east (+x), 1 = south (+y), 2 = west (−x), 3 = north (−y) |
| `"mission"` | The mission text (section 6) |

### 2.1 Where the squares of the image are

The image is drawn from the robot's point of view.

- The robot's own square is `image[3][6]`.
- `j` counts squares ahead: `image[3][5]` is the square directly in front,
  `image[3][4]` is two squares ahead, and so on up to `image[3][0]`, six
  squares ahead.
- `i` counts squares sideways: `image[4][6]` is the square immediately to the
  robot's right, `image[2][6]` the square immediately to its left.

So the robot sees six squares ahead and three to each side. It does not see
behind itself.

### 2.2 What a square holds

`object`:

| Number | Meaning |
|---|---|
| 0 | Not visible from here |
| 1 | Empty |
| 2 | Wall |
| 4 | Door |
| 5 | Key |
| 6 | Ball |
| 7 | Box |
| 8 | Goal square |
| 9 | Lava |

`colour`: 0 red, 1 green, 2 blue, 3 purple, 4 yellow, 5 grey.

`state` is used for doors only: 0 open, 1 closed, 2 locked.

- The robot cannot see through walls or through closed or locked doors. Squares
  hidden behind them are reported as object 0. Other objects do not block the
  view.
- `image[3][6]`, the robot's own square, shows the object the robot is
  carrying, or empty if it carries nothing.
- Nothing in the observation says where the robot is in the world.

## 3. Actions

| Number | Action | Effect |
|---|---|---|
| 0 | Turn left | Turns 90° without moving |
| 1 | Turn right | Turns 90° without moving |
| 2 | Forward | Moves one square ahead if that square is empty, an open door, a goal square, or lava. Otherwise nothing happens |
| 3 | Pick up | Picks up the key, ball, or box in the square ahead, if the robot carries nothing |
| 4 | Drop | Puts the carried object on the square ahead, if that square is empty |
| 5 | Toggle | Acts on the square ahead: opens a closed door; closes an open door; unlocks and opens a locked door if the robot is carrying a key of the same colour (the robot keeps the key). Toggling a box destroys the box |
| 6 | Done | Does nothing |

Every call to `act` uses one step, whether or not the action has an effect.

### 3.1 Drive fault

Each time the policy returns Forward (2), there is a 10% chance that the
command is lost.

- A lost command does nothing: the robot stays on its square, facing the same
  way. The step is still used.
- The policy is not told that a command was lost. The next observation is
  simply what the robot sees from where it actually is.
- Turn left, turn right, pick up, drop and toggle are never lost.
- Which commands are lost depends on the episode's seed and on how many steps
  have been taken, so replaying an episode with the same policy gives the same
  result.

### 3.2 Camera faults

The first observation of an episode is always a current picture. At every
later step, exactly one of three things happens to `"image"`:

| Chance | What is delivered |
|---|---|
| 5% | **Dropout.** No picture: `"image"` is `null` |
| 10% | **Delay.** The picture the camera took one step earlier: the true view from the robot's position and heading *before* its most recent action, showing the world as it was then |
| 85% | The current view |

- A late picture is not marked. It has the same format as a current one.
- A late picture is always a real earlier view. The camera never invents or
  mixes content.
- "One step earlier" means the true view at the previous step, whether or not
  that view was itself delivered to the policy.
- Faults are decided independently at each step, so two can follow each other.
  After any fault, the next step is again 85% likely to show the current view.
- `"direction"` and `"mission"` are never affected: the compass always shows
  the robot's current heading.
- Which steps are affected depends on the episode's seed and the step number,
  so replaying an episode with the same policy gives the same result.

## 4. World rules

- Walls, closed or locked doors, keys, balls, and boxes cannot be walked
  through.
- The robot can carry one object at a time.
- Moving onto lava ends the episode in failure.
- Moving onto the goal square completes a "goal" mission.
- Picking up the object named in the mission completes a "pick up" mission.
- Layouts, object positions, colours, and the robot's starting position and
  direction change from episode to episode.

## 5. Levels

| Level | Standard step limit (doubled in this task) | Mission | What it involves |
|---|---|---|---|
| `MiniGrid-DoorKey-8x8-v0` | 640 | Reach the goal | The goal is behind a locked door; the key is on the robot's side |
| `MiniGrid-MultiRoom-N6-v0` | 120 | Reach the goal | Six rooms in a chain, joined by closed doors |
| `MiniGrid-LavaCrossingS11N5-v0` | 484 | Reach the goal | Rivers of lava with gaps to pass through |
| `MiniGrid-LockedRoom-v0` | 190 | Reach the goal | Six rooms off a hallway; the goal is in a locked room and the key is in another room |
| `MiniGrid-UnlockPickup-v0` | 288 | Pick up a box | The box is behind a locked door; the key is on the robot's side |
| `MiniGrid-KeyCorridorS6R3-v0` | 1080 | Pick up a ball | The ball is in a locked room; the key is in one of several other rooms |
| `MiniGrid-BlockedUnlockPickup-v0` | 576 | Pick up a box | As UnlockPickup, and a ball sits in front of the locked door |

## 6. Mission text

| Level | Text |
|---|---|
| DoorKey | `use the key to open the door and then get to the goal` |
| MultiRoom | `traverse the rooms to get to the goal` |
| LavaCrossing | `avoid the lava and get to the green goal square` |
| LockedRoom | `get the <colour> key from the <colour> room, unlock the <colour> door and go to the goal` |
| UnlockPickup, BlockedUnlockPickup | `pick up the <colour> box` |
| KeyCorridor | `pick up the <colour> ball` |

Colour words are `red`, `green`, `blue`, `purple`, `yellow`, `grey`.

## 7. Trying your policy

From `/app`:

```bash
python run_episodes.py                                   # 5 episodes of every level
python run_episodes.py MiniGrid-DoorKey-8x8-v0 100 20    # seeds 100 to 119 of one level
```

Each seed gives a different, repeatable episode, including which forward
commands are lost and which pictures are late or missing.
