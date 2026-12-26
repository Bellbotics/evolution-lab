def solve(rows):
    result = []
    for start, end in sorted(rows, key=lambda pair: pair[0]):
        if result and start <= result[-1][1]:
            result[-1] = [result[-1][0], max(end, result[-1][1])]
        else:
            result.append([start, end])
    return result
