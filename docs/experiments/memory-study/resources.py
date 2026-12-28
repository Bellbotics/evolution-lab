from pathlib import Path
import zipfile
with zipfile.ZipFile('barcode/source.zip') as z:
 prefix=z.namelist()[0]+'core/src/test/resources/'
 for i in z.namelist():
  if i.startswith(prefix) and not i.endswith('/'):
   f=Path('barcode/resources')/i[len(prefix):]
   f.parent.mkdir(parents=True,exist_ok=True)
   f.write_bytes(z.read(i))
