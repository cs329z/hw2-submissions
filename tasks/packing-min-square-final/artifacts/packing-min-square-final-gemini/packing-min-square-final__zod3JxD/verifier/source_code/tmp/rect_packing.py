import sys; sys.path.insert(0, '/app')
import json

problem = json.load(open('/app/problem.json'))
# cable-clip: 68x54 or 54x68
# fork-bracket: 76x57 or 57x76
# stepped-link: 84x50 or 50x84

# Total dimensions of parts in baseline:
# cable-clip: 4 parts
# fork-bracket: 3 parts
# stepped-link: 5 parts
