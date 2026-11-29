"""Reference breadth-first planner. Kept outside the agent's image."""
from collections import deque
from courier import advance, initial, won

def plan(level):
    start = initial(level)
    queue = deque([start])
    parent = {start: None}
    while queue:
        state = queue.popleft()
        if won(level,state):
            route = []
            while parent[state] is not None:
                state, action = parent[state]
                route.append(action)
            return route[::-1]
        for action in 'UDLR':
            nxt = advance(level,state,action)
            if nxt not in parent:
                parent[nxt] = state,action
                queue.append(nxt)
    raise ValueError('Unsolvable level')
