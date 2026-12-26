def solve(rows):
    selected = [r for r in rows if r[2]]
    groups = {}
    for key, amount, valid in selected:
        groups.setdefault(key, []).append(amount)
    return {k: sum(v) for k, v in groups.items()}
