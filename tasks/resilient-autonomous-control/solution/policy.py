"""Reference controller for drive and camera faults.

Two layers:

  Policy   deals with the camera. It only ever hands the planner a picture that is known
           to show the current scene, and waits a step (action "done") when it cannot tell.
  Planner  an observation-only planner that also works out, from what it sees, whether each
           forward command actually moved the robot.

How Policy knows a picture is current. A late picture is exactly the previous true view.
So a picture that differs from the last current picture we hold cannot be late: it is
current. A picture equal to the one we hold might be late, so Policy waits one step with
"done". Nothing changes during "done", so the next picture, late or not, shows the current
scene. A missing picture (dropout) is also waited out.

The planner keeps its own map and its own position, because the observation
contains neither. It calls its starting square (0, 0). Directions follow
MiniGrid: 0 = +x, 1 = +y, 2 = -x, 3 = -y.

Each step it picks the first of these subgoals that applies:

  1. FINISH    walk to the goal square, or pick up the target object
  2. LOOK      turn if a square next to us has never been seen
  3. EXPLORE   walk to the nearest square that touches an unseen square
  4. CLEAR     pick up an object that blocks the way to a door or unseen area
  5. FETCH KEY pick up a key (when a locked door is the only way on)

Before FINISH, CLEAR or FETCH KEY can pick something up, the hand must be
empty; FREE HAND puts the carried object down first.
"""

import re
from collections import deque

LEFT, RIGHT, FORWARD, PICKUP, DROP, TOGGLE, DONE = range(7)
UNSEEN, EMPTY, WALL, FLOOR, DOOR, KEY, BALL, BOX, GOAL, LAVA = range(10)
DOOR_OPEN, DOOR_CLOSED, DOOR_LOCKED = 0, 1, 2
STEP = [(1, 0), (0, 1), (-1, 0), (0, -1)]
MOVABLE = (KEY, BALL, BOX)
MAX_UNDO = 6                # consider taking back up to this many unconfirmed moves in each direction
MIN_LANDMARK_SQUARES = 3    # trusted squares that must be in view before a landmark check counts
KIND_BY_NAME = {"key": KEY, "ball": BALL, "box": BOX}
COLOUR_BY_NAME = {"red": 0, "green": 1, "blue": 2, "purple": 3, "yellow": 4, "grey": 5}


def neighbours(cell):
    return [(cell[0] + dx, cell[1] + dy) for dx, dy in STEP]


class Planner:
    def __init__(self):
        self.position = (0, 0)
        self.direction = None
        self.known = {}        # (x, y) -> (object type, colour, door state)
        self.carrying = None   # (object type, colour) in hand, or None
        self.target = None     # (object type, colour) to pick up, or None for "reach the goal"
        self.last_action = None
        self.move_is_certain = False  # set by Policy when the picture proves the last forward command worked
        self.unconfirmed_moves = []   # directions of forward moves the view could not confirm
        self.turns_while_lost = 0     # turns made looking for a landmark when nothing else is left to do
        self.mapped_after = {}        # square -> how many unconfirmed moves had been made when it was mapped

    # ------------------------------------------------------------ memory

    def remember(self, observation):
        """Work out where we are now, then add everything in view to the map."""
        image = observation["image"]
        if self.last_action == FORWARD and self.can_enter(self.cell_ahead()):
            # The command may have been lost. Keep whichever position agrees better with
            # the map: one square on, or still where we were. On a tie, assume it worked.
            moved, stayed = self.cell_ahead(), self.position
            if_stayed = self.disagreements(image, stayed, self.direction)
            if_moved = self.disagreements(image, moved, self.direction)
            if self.move_is_certain:
                self.position = moved
            elif if_stayed < if_moved:
                self.position = stayed
            else:
                self.position = moved
                if if_stayed == if_moved:
                    # The view cannot tell the two apart (a long uniform corridor).
                    # Remember that this move is unconfirmed.
                    self.unconfirmed_moves.append(STEP[self.direction])
        self.direction = observation["direction"]   # the compass shows whether a turn happened
        self.settle_position(image)

        match = re.search(r"pick up the (\w+) (\w+)", observation.get("mission", ""))
        if match:
            self.target = (KIND_BY_NAME[match.group(2)], COLOUR_BY_NAME[match.group(1)])

        forward_x, forward_y = STEP[self.direction]
        right_x, right_y = -forward_y, forward_x
        for i in range(7):
            for j in range(7):
                kind, colour, state = image[i][j]
                if kind == UNSEEN:
                    continue
                ahead, sideways = 6 - j, i - 3
                if ahead == 0 and sideways == 0:
                    # Our own square shows what we are carrying.
                    self.carrying = (kind, colour) if kind in MOVABLE else None
                    # Keep what the map already says about our square (it may be an open door).
                    self.known.setdefault(self.position, (EMPTY, 0, 0))
                    continue
                x = self.position[0] + ahead * forward_x + sideways * right_x
                y = self.position[1] + ahead * forward_y + sideways * right_y
                self.known[(x, y)] = (kind, colour, state)
                self.mapped_after[(x, y)] = len(self.unconfirmed_moves)

    def world_cells(self, image, position, direction):
        """Yield (world square, object kind) for every visible square except our own."""
        forward_x, forward_y = STEP[direction]
        right_x, right_y = -forward_y, forward_x
        for i in range(7):
            for j in range(7):
                kind = image[i][j][0]
                ahead, sideways = 6 - j, i - 3
                if kind == UNSEEN or (ahead == 0 and sideways == 0):
                    continue
                yield (position[0] + ahead * forward_x + sideways * right_x,
                       position[1] + ahead * forward_y + sideways * right_y), kind

    def disagreements(self, image, position, direction, trusted_only=False):
        """How many visible squares contradict the map if we were at `position`.

        Only fixed features count (walls, doors, goal, lava versus open floor); a key,
        ball or box is treated as open floor because we may have moved it.
        """
        def fixed(kind):
            return EMPTY if kind in MOVABLE or kind == FLOOR else kind

        count = 0
        for cell, kind in self.world_cells(image, position, direction):
            if trusted_only and self.mapped_after.get(cell, 0) != 0:
                continue
            if cell in self.known and fixed(self.known[cell][0]) != fixed(kind):
                count += 1
        return count

    def settle_position(self, image):
        """Use trusted landmarks to confirm or correct our position after unconfirmed moves.

        Squares mapped before any unconfirmed move are trusted. Squares mapped later were
        placed assuming every unconfirmed move worked, so they may be shifted. Our position
        can be wrong only by unconfirmed moves that did not happen, so the candidates are our
        position with some of those moves taken back. If the trusted squares in view fit a
        candidate better than they fit where we think we are, adopt it. Either way, once a
        landmark settles the position, the later squares are forgotten and mapped again.
        """
        moves = self.unconfirmed_moves
        if not moves:
            return
        recent = {step: [i for i, move in enumerate(moves) if move == step][-MAX_UNDO:] for step in STEP}
        east, south, west, north = (recent[step] for step in STEP)
        candidates = []   # (disagreements, moves undone, indexes of the undone moves, position)
        for x_shift in range(-len(east), len(west) + 1):         # undo east moves (-x) or west moves (+x)
            for y_shift in range(-len(south), len(north) + 1):   # undo south moves (-y) or north moves (+y)
                undone = ((east[len(east) + x_shift:] if x_shift < 0 else west[len(west) - x_shift:] if x_shift else [])
                          + (south[len(south) + y_shift:] if y_shift < 0 else north[len(north) - y_shift:] if y_shift else []))
                position = (self.position[0] + x_shift, self.position[1] + y_shift)
                if self.trusted_squares_in_view(image, position) < MIN_LANDMARK_SQUARES:
                    continue
                count = self.disagreements(image, position, self.direction, trusted_only=True)
                candidates.append((count, len(undone), undone, position))
        here = [c for c in candidates if c[1] == 0]
        if not here:
            return   # no trusted landmark in view from where we think we are
        best = min(candidates, key=lambda c: (c[0], c[1]))
        if best[1] == 0:
            if all(c[0] > best[0] for c in candidates if c[1] > 0):
                # Confirmed where we are. Squares mapped in between may still be shifted
                # (two lost moves can cancel out), so forget them and map them again.
                self.known = {cell: value for cell, value in self.known.items()
                              if self.mapped_after.get(cell, 0) == 0}
                self.unconfirmed_moves, self.mapped_after = [], {}
            return
        if best[0] >= here[0][0]:
            return   # no evidence that we are in the wrong place
        # Corrected. Squares mapped since the first unconfirmed move cannot be placed with
        # certainty, so forget them and map them again from here.
        self.known = {cell: value for cell, value in self.known.items()
                      if self.mapped_after.get(cell, 0) == 0}
        self.position = best[3]
        self.unconfirmed_moves, self.mapped_after = [], {}

    def trusted_squares_in_view(self, image, position):
        return sum(1 for cell, _ in self.world_cells(image, position, self.direction)
                   if cell in self.known and self.mapped_after.get(cell, 0) == 0)

    def cell_ahead(self):
        dx, dy = STEP[self.direction]
        return (self.position[0] + dx, self.position[1] + dy)

    def kind(self, cell):
        return self.known.get(cell, (WALL, 0, 0))[0]

    # ------------------------------------------------------- what is passable

    def can_enter(self, cell):
        """True if a forward move into this square succeeds right now."""
        kind, _, state = self.known.get(cell, (WALL, 0, 0))
        return kind in (EMPTY, FLOOR, GOAL) or (kind == DOOR and state == DOOR_OPEN)

    def can_pass(self, cell, with_key=True, ignoring=()):
        """True if we can get through this square, opening a door if needed.

        with_key=False  pretend the hand is empty (a locked door stops us)
        ignoring        squares whose object we pretend has been taken away
        """
        kind, colour, state = self.known.get(cell, (WALL, 0, 0))
        if kind == DOOR:
            return state != DOOR_LOCKED or (with_key and self.carrying == (KEY, colour))
        if cell in ignoring and kind in MOVABLE:
            return True
        return kind in (EMPTY, FLOOR, GOAL)

    def is_target(self, cell):
        kind, colour, _ = self.known[cell]
        if self.target is None:
            return kind == GOAL
        return (kind, colour) == self.target

    def is_frontier(self, cell, **options):
        """A square we can pass that touches a square we have never seen."""
        return self.can_pass(cell, **options) and any(n not in self.known for n in neighbours(cell))

    # ------------------------------------------------------------- search

    def search(self, wanted=None, blocked=(), **options):
        """Breadth-first search from our square over squares we can pass.

        Returns (path, reached). `path` is the list of squares to the nearest
        square where wanted(cell) is true, or None; its last square may be an
        object we cannot stand on. `reached` is every square we can stand on.
        `blocked` squares are treated as walls.
        """
        came_from = {self.position: None}
        queue = deque([self.position])
        reached = set()
        while queue:
            cell = queue.popleft()
            if cell != self.position and wanted is not None and wanted(cell):
                path = []
                while cell != self.position:
                    path.append(cell)
                    cell = came_from[cell]
                return path[::-1], reached
            if cell != self.position and not self.can_pass(cell, **options):
                continue  # a wanted object: an end point, not something to walk through
            reached.add(cell)
            for neighbour in neighbours(cell):
                if neighbour in came_from or neighbour not in self.known or neighbour in blocked:
                    continue
                if self.can_pass(neighbour, **options) or (wanted is not None and wanted(neighbour)):
                    came_from[neighbour] = cell
                    queue.append(neighbour)
        return None, reached

    def path_to(self, wanted, **options):
        return self.search(wanted, **options)[0]

    # ------------------------------------------------------------ subgoals

    def turn_towards(self, cell):
        """The turn that brings us to face a neighbouring square, or None if we already face it."""
        wanted_direction = STEP.index((cell[0] - self.position[0], cell[1] - self.position[1]))
        turn = (wanted_direction - self.direction) % 4
        if turn == 0:
            return None
        return LEFT if turn == 3 else RIGHT

    def step_along(self, path):
        """Turn towards the next square of the path, then act on it."""
        next_cell = path[0]
        turn = self.turn_towards(next_cell)
        if turn is not None:
            return turn
        kind, _, state = self.known[next_cell]
        if kind in MOVABLE:
            return PICKUP
        if kind == DOOR and state != DOOR_OPEN:
            return TOGGLE
        return FORWARD

    def things_in_reach(self, blocked=()):
        """Squares we can stand on without a key, and the doors and objects next to them."""
        _, reached = self.search(blocked=blocked, with_key=False)
        touching = {n for cell in reached for n in neighbours(cell)
                    if n not in blocked and self.kind(n) in MOVABLE + (DOOR,)}
        return reached, touching

    def free_hand(self):
        """Put the carried object down on a square where it blocks nothing.

        If no such square is next to us, walk to the nearest place that has one.
        """
        reached_now, touching_now = self.things_in_reach()

        def blocks_nothing(square):
            if self.kind(square) != EMPTY or square == self.position:
                return False
            reached_after, touching_after = self.things_in_reach(blocked=(square,))
            return reached_after >= reached_now - {square} and touching_after >= touching_now

        if blocks_nothing(self.cell_ahead()):
            return DROP
        beside_us = [square for square in neighbours(self.position) if blocks_nothing(square)]
        if beside_us:
            return self.turn_towards(beside_us[0])

        def has_a_drop_square(cell):
            return any(blocks_nothing(square) and square != cell for square in neighbours(cell))

        path = self.path_to(lambda cell: self.can_pass(cell, with_key=False) and has_a_drop_square(cell),
                            with_key=False)
        return self.step_along(path) if path else LEFT

    def first_blocker(self):
        """An object whose removal alone would open the way to a door, the target, or unseen squares.

        Each object we can touch is tried in turn: pretend it is gone and see
        whether anything new comes within reach.
        """
        _, reached = self.search()

        def within_reach(cell):
            return cell in reached or any(n in reached for n in neighbours(cell))

        touchable = sorted(n for cell in reached for n in neighbours(cell)
                           if self.kind(n) in MOVABLE and not self.is_target(n))
        for candidate in dict.fromkeys(touchable):
            gone = (candidate,)

            def newly_in_reach(cell):
                if self.is_frontier(cell, ignoring=gone) and not self.is_frontier(cell):
                    return True  # with the object gone, an unseen square could be looked at
                return (self.kind(cell) == DOOR or self.is_target(cell)) and not within_reach(cell)

            if self.path_to(newly_in_reach, ignoring=gone):
                return candidate
        return None

    def choose_action(self):
        hand_is_full = self.carrying is not None

        # 1. FINISH
        path = self.path_to(self.is_target)
        if path:
            if self.target is None or not hand_is_full:
                return self.step_along(path)
            if self.path_to(self.is_target, with_key=False):
                return self.free_hand()  # nothing locked in the way any more: empty the hand
            return self.step_along(path)  # still need the key for a door on the way

        # 2. LOOK and 3. EXPLORE
        if self.is_frontier(self.position):
            return LEFT
        path = self.path_to(self.is_frontier)
        if path:
            return self.step_along(path)

        # 4. CLEAR
        blocker = self.first_blocker()
        if blocker is not None:
            if hand_is_full:
                return self.free_hand()
            return self.step_along(self.path_to(lambda cell: cell == blocker))

        # 5. FETCH KEY
        if hand_is_full and self.carrying[0] != KEY:
            return self.free_hand()
        if not hand_is_full:
            path = self.path_to(lambda cell: self.kind(cell) == KEY)
            if path:
                return self.step_along(path)
        if self.unconfirmed_moves:
            # Nothing to do, but our position is unconfirmed, so the map may be wrong.
            # Look around for a trusted landmark; if a full turn does not help, forget the
            # squares mapped since the first unconfirmed move and explore them again.
            self.turns_while_lost += 1
            if self.turns_while_lost > 4:
                self.known = {cell: value for cell, value in self.known.items()
                              if self.mapped_after.get(cell, 0) == 0}
                self.turns_while_lost = 0
            return LEFT
        return DONE  # nothing left that this planner knows how to do

    def act(self, observation):
        self.remember(observation)
        self.last_action = self.choose_action()
        return self.last_action


class Policy:
    """Camera layer: gives the planner only pictures known to show the current scene."""

    def __init__(self):
        self.planner = Planner()
        self.held = None        # the last picture known to be current
        self.pending = None     # the last action the planner chose, not yet seen to take effect
        self.waiting = False    # True once we have waited at least one step since that action

    def act(self, observation):
        image = observation["image"]
        if self.held is not None:                       # every step after the first
            if image is None:                           # dropout: wait for a picture
                self.waiting = True
                return DONE
            differs = image != self.held                # a late picture would equal the held one
            if not differs and not self.waiting and self.pending != DONE:
                self.waiting = True                     # could be late: wait one step to be sure
                return DONE
            # A different picture after a forward command proves the robot moved:
            # had the command been lost, the scene and so the picture would be unchanged.
            self.planner.move_is_certain = differs and self.pending == FORWARD
        action = self.planner.act(observation)
        self.held = image
        self.pending = action
        self.waiting = False
        return action

