"""Original Prism Courier dynamics and an ARCBaseGame rendering adapter."""
from copy import deepcopy
from arcengine import ARCBaseGame, ActionInput, Camera, GameAction, Level, Sprite

MOVES = {'U': (0, -1), 'D': (0, 1), 'L': (-1, 0), 'R': (1, 0)}
ACTION_IDS = {'U': 1, 'D': 2, 'L': 3, 'R': 4}

def find(grid, tile):
    return [(x,y) for y,row in enumerate(grid) for x,c in enumerate(row) if c == tile]

def initial(level):
    x,y = find(level['grid'], 'S')[0]
    return x,y,level['initial_signal'],0

def advance(level, state, action):
    x,y,s,k = state
    dx,dy = MOVES[action]
    nx,ny = x+dx,y+dy
    grid = level['grid']
    if not (0 <= ny < len(grid) and 0 <= nx < len(grid[0])):
        return state
    tile = grid[ny][nx]
    if tile == '#' or (tile in 'acd' and not s & {'a':1,'c':2,'d':4}[tile]):
        return state
    if tile in 'rgb':
        s ^= {'r':1,'g':2,'b':4}[tile]
    elif tile == '<':
        s = ((s << 1) & 7) | (s >> 2)
    elif tile == '>':
        s = (s >> 1) | ((s & 1) << 2)
    elif tile in 'PQ':
        nx,ny = next(p for p in find(grid,tile) if p != (nx,ny))
    checks = level['checkpoints']
    if k < len(checks) and checks[k]['position'] == [nx,ny] and checks[k]['signal'] == s:
        k += 1
    return nx,ny,s,k

def won(level, state):
    x,y,s,k = state
    return level['grid'][y][x] == 'G' and s == level['exit_signal'] and k == len(level['checkpoints'])

class Courier(ARCBaseGame):
    def __init__(self, spec):
        self.spec = deepcopy(spec)
        h,w = len(spec['grid']),len(spec['grid'][0])
        super().__init__(game_id='pc01', levels=[Level(grid_size=(w,h+2))],
                         camera=Camera(width=w,height=h+2), available_actions=[1,2,3,4])

    def on_set_level(self, level):
        self.logical = initial(self.spec)
        self.steps_taken = 0

    def step(self):
        if self.action.id != GameAction.RESET:
            action = next(k for k,v in ACTION_IDS.items() if v == self.action.id.value)
            self.logical = advance(self.spec,self.logical,action)
            self.steps_taken += 1
        self.paint()
        if won(self.spec,self.logical):
            self._score = 1
            self.win()
        elif self.steps_taken >= self.spec['max_actions']:
            self.lose()
        self.complete_action()

    def paint(self):
        colors = {'#':4,'.':1,'S':1,'G':11,'r':8,'g':14,'b':9,
                  '<':12,'>':15,'a':7,'c':10,'d':13,'P':6,'Q':6}
        pixels = [[colors[c] for c in row] for row in self.spec['grid']]
        x,y,s,k = self.logical
        for i,check in enumerate(self.spec['checkpoints']):
            cx,cy = check['position']
            pixels[cy][cx] = 14 if i < k else 12
        pixels[y][x] = 0
        pixels += [[5]*len(pixels[0]),[8 if s&1 else 4,14 if s&2 else 4,9 if s&4 else 4]+[5]*(len(pixels[0])-3)]
        for sprite in list(self.current_level.get_sprites()):
            self.current_level.remove_sprite(sprite)
        self.current_level.add_sprite(Sprite(pixels=pixels,name='board'))

    def start(self):
        return self.perform_action(ActionInput(id=GameAction.RESET))

    def move(self, action):
        return self.perform_action(ActionInput(id=GameAction.from_id(ACTION_IDS[action])))
