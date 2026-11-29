import argparse
import json
from pathlib import Path
from courier import Courier
from solver import plan

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--sample', type=int, default=0)
    parser.add_argument('--trace', action='store_true')
    args = parser.parse_args()
    level = json.loads(Path(__file__).with_name('samples.json').read_text())[args.sample]
    game = Courier(level)
    frame = game.start()
    actions = plan(level)
    if not isinstance(actions,list) or len(actions) > level['max_actions']:
        raise ValueError('Expected a list of actions within the budget')
    for action in actions:
        frame = game.move(action)
        if args.trace:
            print(action, game.logical, frame.state.name)
        if frame.state.name in ('WIN','GAME_OVER'):
            break
    print(json.dumps({'state':frame.state.name,'actions':game.steps_taken,'final_state':game.logical}))
