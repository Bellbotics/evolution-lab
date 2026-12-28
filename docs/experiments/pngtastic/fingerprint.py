from pathlib import Path
from hashlib import sha256
h=sha256()
for p in sorted(p for folder in ['src','images','lib'] for p in Path(folder).rglob('*') if p.is_file()):
    h.update(p.as_posix().encode()+b'\x00'+sha256(p.read_bytes()).digest())
print(h.hexdigest())
