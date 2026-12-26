def solve(rows):
    totals = {}
    for row in rows:
        store = row['store']
        if row['valid']:
            totals[store] = totals.get(store, 0) + row['amount']
        elif store not in totals:
            totals[store] = 0
    return totals
