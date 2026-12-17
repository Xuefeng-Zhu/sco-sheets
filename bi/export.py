"""Export SCO Sheets scenarios for Tableau Public, using the contest snapshot."""
import csv
import json
from itertools import accumulate
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def scenarios():
    plan = json.loads((ROOT / 'tests/fixtures/base.json').read_text())
    assert plan['strategy'] == 'most_orders' and plan['ready'] == 117
    costs = list(accumulate(order['packs'] for order in plan['blocked_orders']))
    target = 135
    threshold = costs[target - plan['ready'] - 1]
    calls = {c['supplier']: c for c in plan['calls']}
    with (ROOT / 'data/capacity.csv').open() as f:
        capacities = list(csv.DictReader(f))
    assert {r['supplier_id'] for r in capacities} == set(calls)
    for limit in (18, 12):
        for packs in range(51):
            gap = max(threshold - packs, 0)
            ready = plan['ready'] + sum(n <= packs for n in costs)
            feasible = []
            for row in capacities:
                call = calls[row['supplier_id']]
                assert call['name'] == row['supplier'] and row['by_date'] == plan['ship_by']
                cap = limit if row['supplier_id'] == 'SUP-0002' else int(row['extra_packs'])
                if cap >= gap:
                    feasible.append(call)
            best = max(feasible, key=lambda c: c['on_time_pct'], default=None)
            action = 'Target covered' if not gap else best['name'] if best else 'Split needed'
            yield [f'Golden Oven · {limit} packs', packs, ready, gap, action, 140 - ready]


if __name__ == '__main__':
    with (ROOT / 'bi/Decisions.csv').open('w', newline='') as out:
        writer = csv.writer(out, lineterminator='\n')
        writer.writerow(['Capacity scenario','Usable packs','Orders ready','Gap to 135','Next call','Waiting'])
        writer.writerows(scenarios())
