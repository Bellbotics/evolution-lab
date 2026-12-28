set -euo pipefail
sha256sum -c freeze.sha256
python3 dependencies.py
sha256sum -c deps.sha256
python3 fetch.py
sha256sum -c archives.sha256
python3 resources.py
python3 rebuild.py
