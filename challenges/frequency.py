def solve(rows):
    keys = sorted(set(rows))
    counts = {key: 0 for key in keys}
    for key in sorted(rows):
        counts[key] += 1
    return sorted(keys, key=lambda key: (-counts[key], key))[:10]
