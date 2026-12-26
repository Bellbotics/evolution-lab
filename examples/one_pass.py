def solve(rows):
    totals = {}
    for row in rows:
        store = row['store']
        totals[store] = totals.get(store, 0) + (row['amount'] if row['valid'] else 0)
    return totals
