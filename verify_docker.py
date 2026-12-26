"""Exercise the real worker with a fixed, new candidate and an invalid program."""
import engine as e
candidate="""def solve(rows):
    output = {}
    for k, v, valid in rows:
        if valid:
            output[k] = v + output.get(k, 0)
    return output
"""
if __name__=='__main__':
    print(e.evaluate('totals',candidate,1500,42,3,True))
    try: e.evaluate('totals','def solve(rows): return {}',400,4,2,True)
    except ValueError as exc:
        if 'Incorrect result' not in str(exc): raise
    else: raise RuntimeError('Worker verification failed')
    print('Docker worker and independent checks passed.')
