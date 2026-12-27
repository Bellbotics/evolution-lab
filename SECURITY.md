# Operating boundary

Use this research prototype on a personal, single-user machine with synthetic tasks. Only trusted users should have access to the Mac, Docker daemon, installed images and local model service. The HTTP service binds to 127.0.0.1 and checks Host, Origin and a session token for writes. Local processes can read its data. Do not expose it via a proxy, tunnel or public network.

Generated candidates are passed by stdin to a new Docker worker. The worker runs as a numeric non-root user with no host mounts, no network, a read-only root, dropped capabilities, restricted process count, one CPU, 256 MiB memory, CPU and wall limits and a capped output reader. The host computes expected results, compares returned values and decides promotions. Docker or model unavailability does not enable arbitrary host execution. Bundled programs use a separate subprocess, with a check against reviewed source strings.

Docker is one boundary. The AST filter limits language features and is not a security sandbox. Timing instrumentation shares the candidate process. Treat measurements as experimental, especially if a model tries to game the benchmark. Do not run deliberately hostile inputs. For higher assurance dedicate a disposable VM and compare results using an independent implementation on new workloads. Keep Docker, macOS, Python and Ollama patched.

The app stores generated source and model feedback unencrypted in .lab, JSON exports and any branches created by the user. Memory can send prior examples to a selected model at the local Ollama endpoint. Only use models known to run locally. Do not supply secrets, regulated records, enterprise code or production credentials. Inspect patches before sharing, merging or changing a baseline. Never execute downloaded model source directly.

To remove local experiment history, stop the app, move .lab to private backup storage and restart. Existing Git branches and exports remain separate. Report suspected issues privately to the repository owner, excluding secrets and personal data.

## V3 custom challenges

Uploads including raw data, expected outputs, source and rules persist in the ignored .lab database. Use synthetic or otherwise authorized material only. Anyone with local access can read the stored data. Uploaded Python is not executed in offline mode. Each custom trial runs in the Docker worker, including the reference. A local model sees code, instructions and optionally history, which may include information from exception text. Exported journals contain code and notes. Avoid sensitive literals in all inputs.

A draft PR is a separate explicit publication action through the locally authenticated GitHub CLI. Review the repository, target file and all outgoing source before confirming. Publishing may trigger repository automations. Only use trusted target repositories. The app does not store GitHub credentials or automatically merge changes.

## V5 API workspace

Run trusted samples on a dedicated single-user machine or disposable VM. Use synthetic data only. No compliance or authorization is implied. Treat every imported project, image, model and generated edit as executable code. A repository adapter can run arbitrary commands in its container. Review the tests, startup command, dependencies and source before approval. Docker is not a boundary for hostile samples.

V5 copies files through tar into a disposable non-root container with a read-only base image, resource limits, no host filesystem mounts and no published ports. The service shares a network namespace with a separate offline probe and can communicate with the synthetic HTTP dependency. It has no Docker socket. The app never runs imported Compose manifests or builds imported Dockerfiles. Build only reviewed dependencies on a trusted system. External downloads occur during setup, optional model installation, and explicit GitHub operations. Keep Docker on a trusted local context. The V3 Python worker has different limits.

Snapshots and evidence in .lab/api are unencrypted. Reports may include candidate files, test routes, failure output and user-supplied data. File exclusions are best effort. Remove secrets, hidden files, credentials and sensitive content before import. Repository access uses the local gh session on the operator-selected host. Do not use live tokens in test requests. Draft PRs publish source, may run CI and require backend confirmation. Never target a repository you do not control.


V5 reads Maven artifact presence in the local repository. It never downloads missing enterprise packages during inspection. The optional Maven image builder copies reviewed JAR, POM and module files into local Docker layers. Use a separate project-specific directory, an authorized local Docker builder and a trusted base image. Do not push those images. Database trust authentication is confined to a disposable loopback namespace. Never reuse that configuration on a network. An imported JUnit report is an operator assertion and can be replaced. It is not independently attested. Imported API proposals can only target private GitHub repositories. Confirm the exact organization and review the destination's workflows before publication.

## Private run

Use only reviewed profiles and archives on a trusted, single-user machine. Keep the loopback server, Docker daemon and builder local. Disable remote builders and cloud synchronization of private storage. Docker isolation does not make arbitrary uploads safe. Public dependency and base image downloads require network access. Private source is excluded from image build contexts. The private comparison uses no model, disables report export in the UI and rejects GitHub publication on the server. Local profiles and history under ~/.evolution-lab/private are unencrypted and may contain source. Ordinary imports and previously saved snapshots have separate storage and sharing controls.
