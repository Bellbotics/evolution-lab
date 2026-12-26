# Operating boundary

Use this research prototype on a personal, single-user machine with synthetic tasks. Only trusted users should have access to the Mac, Docker daemon, installed images and local model service. The HTTP service binds to 127.0.0.1 and checks Host, Origin and a session token for writes. Local processes can read its data. Do not expose it via a proxy, tunnel or public network.

Generated candidates are passed by stdin to a new Docker worker. The worker runs as a numeric non-root user with no host mounts, no network, a read-only root, dropped capabilities, restricted process count, one CPU, 256 MiB memory, CPU and wall limits and a capped output reader. The host computes expected results, compares returned values and decides promotions. Docker or model unavailability does not enable arbitrary host execution. Bundled programs use a separate subprocess, with a check against reviewed source strings.

Docker is one boundary. The AST filter limits language features and is not a security sandbox. Timing instrumentation shares the candidate process. Treat measurements as experimental, especially if a model tries to game the benchmark. Do not run deliberately hostile inputs. For higher assurance dedicate a disposable VM and compare results using an independent implementation on new workloads. Keep Docker, macOS, Python and Ollama patched.

The app stores generated source and model feedback unencrypted in .lab, JSON exports and any branches created by the user. Memory can send prior examples to a selected model at the local Ollama endpoint. Only use models known to run locally. Do not supply secrets, regulated records, enterprise code or production credentials. Inspect patches before sharing, merging or changing a baseline. Never execute downloaded model source directly.

To remove local experiment history, stop the app, move .lab to private backup storage and restart. Existing Git branches and exports remain separate. Report suspected issues privately to the repository owner, excluding secrets and personal data.

## V3 custom challenges

Uploads including raw data, expected outputs, source and rules persist in the ignored .lab database. Use synthetic or otherwise authorized material only. Anyone with local access can read the stored data. Uploaded Python is not executed in offline mode. Each custom trial runs in the Docker worker, including the reference. A local model sees code, instructions and optionally history, which may include information from exception text. Exported journals contain code and notes. Avoid sensitive literals in all inputs.

A draft PR is a separate explicit publication action through the locally authenticated GitHub CLI. Review the repository, target file and all outgoing source before confirming. Publishing may trigger repository automations. Only use trusted target repositories. The app does not store GitHub credentials or automatically merge changes.
