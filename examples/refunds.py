def solve(rows):
    stores = sorted(set(row['store'] for row in rows))
    return {store: sum(row['amount'] for row in rows
                       if row['store'] == store and row['valid'])
            for store in stores}
