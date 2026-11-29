import sys; sys.path.insert(0, '/app')
with open('/app/baseline.svg') as f:
    print(f.read()[:500])
