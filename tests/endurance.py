"""Keep one isolated local server alive under intermittent offline experiments."""
import argparse
import json
from pathlib import Path
import resource
import sys
from tempfile import TemporaryDirectory
import threading
import time
from urllib.request import Request, urlopen

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import app
import engine


def exercise(server, seconds, interval):
    origin = 'http://' + server.host
    started = time.monotonic()
    polls = runs = 0

    def request(path, data=None):
        body = json.dumps(data).encode() if data is not None else None
        req = Request(origin + path, body, {'Origin': origin, 'X-Lab': app.TOKEN})
        with urlopen(req, timeout=25) as response:
            return json.load(response)

    def report(event, **extra):
        print(json.dumps(dict(event=event, seconds=round(time.monotonic()-started, 2),
                              runs=runs, trials=runs*17, polls=polls,
                              maxrss=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                              **extra)), flush=True)

    report('started')
    while True:
        task = ('totals', 'windows', 'frequency')[runs % 3]
        uid = request('/start', dict(task=task, seed=42+runs, trials=17,
                                     rows=3500, repeats=3))['id']
        count = 0
        deadline = time.monotonic() + 300
        while True:
            state = request(f'/state?id={uid}&offset={count}')
            polls += 1
            assert state['offset'] == count, uid
            for trial in state['trials']:
                assert trial['n'] == count, uid
                count += 1
            if not state['active']:
                break
            if time.monotonic() > deadline:
                raise TimeoutError(f'Run {uid} exceeded five minutes')
            time.sleep(0.6)
        assert state['run']['status'] == 'complete' and state['run']['hold'], uid
        assert len(request('/export?id='+uid)['trials']) == count == 17, uid
        runs += 1
        report('verified', task=task, run=uid)
        if time.monotonic() >= started + seconds:
            break
        target = started + min(runs * interval, seconds)
        while time.monotonic() < target:
            time.sleep(max(0, min(15, target-time.monotonic())))
            assert request(f'/state?id={uid}&offset=17')['trials'] == [], uid
            polls += 1
    with engine.db() as db:
        assert db.execute('pragma integrity_check').fetchone()[0] == 'ok'
        assert db.execute('select count(*) from trials').fetchone()[0] == runs*17
    report('passed')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--seconds', type=int, default=28800)
    parser.add_argument('--interval', type=int, default=180)
    args = parser.parse_args()
    if min(args.seconds, args.interval) < 1 or not __debug__:
        parser.error('Use positive durations and run Python without -O')
    with TemporaryDirectory() as tmp, app.ThreadingHTTPServer(('127.0.0.1', 0), app.Handler) as server:
        engine.HOME = Path(tmp)
        engine.setup()
        server.host = f'127.0.0.1:{server.server_port}'
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            exercise(server, args.seconds, args.interval)
        finally:
            server.shutdown()
