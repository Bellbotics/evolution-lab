"""Verify the three recorded replies independently of the original edit adapter."""
import json
from pathlib import Path
def raw(i):
    return Path(f'reply{i}.txt').read_text()
try:
    json.loads(raw(0))
except json.JSONDecodeError:
    print('Initial generation incomplete')
else:
    raise ValueError('Expected incomplete output')
for i, count in [(1,17),(2,1)]:
    edits = json.loads(raw(i))['edits']
    assert len(edits) == count
    assert all(e['before'] == e['after'] for e in edits)
    print(f'Retry {i}: {count} identical substitutions, no changes')
