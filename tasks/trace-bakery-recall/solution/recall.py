"""Reference solution: replay custody using counted shelf-entry cohorts."""
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from labels import assess, visible_scans
from inspection import choose_inspections
from quality import scenarios, visible_quality
from custody import placement_options, scans_by_van


def json_lines(path):
    with path.open() as stream:
        for line in stream:
            if line.strip():
                yield json.loads(line)


def take(runs, n, reverse=False):
    """Remove exactly n boxes from the front or back of an ordered loading list."""
    result = []
    while n:
        index = -1 if reverse else 0
        lot, available = runs[index]
        used = min(available, n)
        result.append((lot, used))
        n -= used
        if used == available:
            runs.pop(index)
        else:
            runs[index] = (lot, available - used)
    return result


class Book:
    def __init__(self, catalog, batch_origins):
        self.catalog = catalog
        self.origins = {}
        self.batch_origins = batch_origins
        self.shelves = defaultdict(lambda: defaultdict(int))
        self.shipments = {}
        self.sales = {}
        self.vans = {}

    def deposit(self, site, held, runs, event):
        shelf = self.shelves[site, held]
        for lot, n in runs:
            shelf[event['at'], event['id'], lot] += n

    def pick(self, site, held, spec):
        sku = spec['sku']
        remaining = spec['n'] * (self.catalog['skus'][sku] if spec['u'] == 'case' else 1)
        shelf = self.shelves[site, held]
        lots = self.catalog['lots']
        cohort_keys = [key for key in shelf
                       if lots[key[2]]['sku'] == sku and ('lot' not in spec or spec['lot'] == key[2])]
        cohort_keys.sort(key=lambda key: (lots[key[2]]['expiry'], *key))
        allocated = []
        for key in cohort_keys:
            n = min(remaining, shelf[key])
            allocated.append((key[2], n))
            shelf[key] -= n
            if not shelf[key]:
                del shelf[key]
            remaining -= n
            if not remaining:
                return allocated
        raise ValueError(f'insufficient {sku} in {site}')

    def apply(self, event):
        op, d = event['op'], event['data']
        if op in ('PACK', 'MAKE_KIT'):
            if op == 'PACK':
                roots = self.batch_origins[d['batch']]
            else:
                roots = set()
                for item in d['inputs']:
                    for source_lot, _ in self.pick(d['site'], False, item):
                        roots.update(self.origins[source_lot])
            self.origins[d['lot']] = roots
            self.deposit(d['site'], False, [(d['lot'],d['boxes'])], event)
        elif op == 'VAN_LOAD':
            van = {'cases': {}, 'tags': {}, 'received':{}, 'sales': defaultdict(list)}
            for case in d['cases']:
                stock = Counter()
                for line in case['lines']:
                    for lot, n in self.pick(d['site'], False, line):
                        stock[lot] += n
                van['cases'][case['id']] = stock
            self.vans[event['id']] = van
        elif op == 'VAN_RECEIPT':
            for item in d['tags']:
                self.vans[d['shipment']]['tags'][item['tag']] = (d['site'], item['boxes'])
                self.vans[d['shipment']]['received'][item['tag']] = event['at']
        elif op == 'COUNTER_SALE':
            self.vans[d['shipment']]['sales'][d['tag']].append((event['at'],d['pick']))
        elif op in ('SHIP', 'SALE'):
            lines = [self.pick(d['site'], False, item) for item in d['lines']]
            if op == 'SHIP':
                self.shipments[event['id']] = d['to'], lines
            else:
                self.sales[event['id']] = d['site'], lines
        elif op == 'RECEIVE':
            dest, lines = self.shipments[d['shipment']]
            self.deposit(dest, False, take(lines[d['line']], d['boxes']), event)
        elif op == 'REFUND':
            store, lines = self.sales[d['sale']]
            self.deposit(store, True, take(lines[d['line']], d['boxes'], reverse=True), event)
        elif op in ('HOLD', 'RELEASE'):
            source_held = (op == 'RELEASE')
            allocation = self.pick(d['site'], source_held, d['pick'])
            self.deposit(d['site'], not source_held, allocation, event)
        else:
            raise ValueError(op)


def recipe_origins(rows):
    inputs = defaultdict(list)
    for row in rows:
        if row['used']:
            inputs[row['batch']].append(row['input'])
    resolved = {}
    def resolve(batch):
        if batch not in resolved:
            origins = set()
            for source in inputs[batch]:
                if 'batch' in source:
                    origins.update(resolve(source['batch']))
                elif 'tote' in source:
                    origins.add(source['tote'])
                else:
                    origins.add((source['supplier'], source['lot']))
            resolved[batch] = origins
        return resolved[batch]
    for batch in list(inputs):
        resolve(batch)
    return resolved


def solve(incident, envelopes=None):
    catalog = json.loads((incident/'catalog.json').read_text())
    requests = json.loads((incident/'requests.json').read_text())
    totes = json.loads((incident/'totes.json').read_text())
    inspections = json.loads((incident/'inspections.json').read_text())
    scans = list(json_lines(incident/'scans.jsonl'))
    route_scans = list(json_lines(incident/'route_scans.jsonl'))
    quality = list(json_lines(incident/'quality.jsonl'))
    origins = recipe_origins(json_lines(incident/'recipes.jsonl'))
    documents = defaultdict(dict)
    for path in (incident/'ledgers').glob('*.jsonl'):
        for row in json_lines(path):
            documents[row['id']][row['rev']] = row
    output = {}
    groups = defaultdict(list)
    for request in requests:
        groups[request['stock_at'],request['known_at']].append(request)
    for (stock_at, known_at), group in groups.items():
        events = []
        for versions in documents.values():
            visible = [row for row in versions.values() if row['filed_at'] <= known_at]
            if not visible:
                continue
            row = max(visible,key=lambda r:r['rev'])
            if row['status'] == 'POSTED' and row['at'] <= stock_at:
                events.append(row)
        book = Book(catalog, origins)
        for row in sorted(events, key=lambda r: (r['at'],r['id'])):
            book.apply(row)
        filings = scans_by_van(route_scans, known_at)
        placements = placement_options(book,filings)
        notes = visible_quality(quality,known_at,stock_at)
        clues = visible_scans(scans, known_at)
        for request in group:
            rid = request['id']
            ingredient = request['supplier'], request['lot']
            owner,worlds = scenarios(book,totes,clues,notes,filings,ingredient,placements)
            output[rid] = assess(book,ingredient,owner,worlds)
            if rid in inspections:
                plan, envelope = choose_inspections(book,owner,ingredient,inspections[rid],worlds)
                output[rid]['inspection'] = plan
                if envelopes is not None:
                    envelopes[rid] = envelope
    return output


if __name__ == '__main__':
    root, output = map(Path, sys.argv[1:3])
    output.write_text(json.dumps(solve(root), separators=(',',':')) + '\n')
