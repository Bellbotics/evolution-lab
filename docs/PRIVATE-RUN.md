# V5 · Inspect and test an API privately

## Private run with a matching profile

Use this path only with a trusted Java 21 profile and an approved, local Docker engine. Keep both inputs outside the checkout. A profile defines executable commands and can contain sensitive project details.

1. Start Docker Desktop on your Mac. From the checkout run `python3 app.py` and open [the API dashboard](http://127.0.0.1:8787/enterprise).
2. Select **Private run**. Choose the original ZIP (up to 32 MiB) and its JSON profile (up to 1 MB). Leave the ZIP compressed. Repacking or changing even one file requires a new matching profile.
3. Click **Review private run**. Check the target, commands, fixture files and diff. If you trust the inputs, check the approval box and click **Run comparison**. Keep the server running. No separate build command, token or model is required.
4. V5 checks the local Docker context, downloads missing public dependencies from Maven Central, verifies checksums and builds two images from public inputs. Docker may need to pull base images. V5 transfers the prepared files into disposable containers after the builds. The containers share an isolated network for local replay.
5. Follow **Arena**, **Compatibility** and **Review**. The test command must succeed before replay. Compare the baseline and candidate on the initial workload and check the reserved workload before drawing conclusions. A failed gate or noisy measurement can keep the baseline. Only configured tests and requests are covered.
6. After approval the profile is saved against the exact ZIP digest, even if Docker setup fails. Retry with **Private run** and the same ZIP alone. **Import API → Analyze application** also recognizes saved matches. An unknown ZIP in ordinary import uses the standard snapshot workflow below.

The local directory `~/.evolution-lab/private/` holds profiles, verified libraries and run history. Reports may include source and diagnostics. To forget a profile or report, stop the app and remove its corresponding file in `profiles/` or `runs/`. Do not share this directory.

### Creating a profile

See the fully synthetic `fixture()` in [tests/test_private.py](../tests/test_private.py). Version 1 uses `sha256` of the original archive bytes, an `include` list after stripping the common outer directory, and an `overlay` map of additional paths to UTF-8 text. Supply lab.json, cases.json and openapi.json. The ordered `edits` array uses zero-based start and exclusive end character offsets in the original target plus replacement text. Use embedded data and the libraries under /opt/fixtures. Commands run in /tmp. Review both the configured tests and the expected responses independently.

## Start with a safe example

Follow the [Mac setup](../README.md#start-on-a-mac). Use a local Docker context. Start the dashboard with `python3 app.py` and keep Terminal open. Choose **Try V5 setup** at [127.0.0.1:8787/enterprise](http://127.0.0.1:8787/enterprise). This synthetic directory has test cases and no lab.json. V5 supplies its launch commands, local image and a candidate that stops a lookup at the first match.

1. Open **Preview local edit**. Review the change from select/first to find. This assumes a side-effect-free predicate.
2. Review the displayed build and source. Check the trust box, then select **Run offline build & tests**. The check runs the test command in a disposable container. Exit zero alone cannot establish coverage.
3. Inspect cases.json. One region is used for initial measurement and a different one for confirmation. Choose **Save as new snapshot**. Approve the reviewed commands and select **Start experiment**.
4. **Arena** shows measured results. **Compatibility** lists exact status, JSON and content-type checks and load correctness. **Review** offers a patch for a qualifying winner. A noisy result can retain the baseline.

## Bring your own snapshot

Keep ZIPs outside the public checkout. Never include credentials, production traffic or sensitive records. The browser sends the archive to the local host process. The server keeps unencrypted snapshots in the ignored .lab/api directory. Use an approved device without cloud sync, remote Docker, public tunnels or shared accounts. Exports, error text and downloaded plans can contain private information.

1. Choose **Import API → ZIP archive**. Select a sanitized Java or Ruby archive and click **Analyze application**. A folder or an authorized GitHub repository also works. A single outer directory is removed automatically. Use the optional subdirectory field for a nested service.
2. For a project without a valid adapter, **Repository setup** opens automatically. Otherwise choose **Review V5 plan**. Inspect modules, inferred GET paths and dependencies. Maven checks parent and direct dependency coordinates against ~/.m2/repository without reading settings or resolving packages online. Missing means absent from that cache. Managed versions, profiles, plugin dependencies, Gradle and gem dependencies require verification in the image.
3. Optional **Test reports** accepts JUnit XML with test cases from a single run. Include the full relevant set when replacing reports. Failed results block replay and publication for that snapshot. Skips are displayed separately. The dashboard does not verify that reports came from the selected revision. No XML logs or failure bodies are saved. To attach results again, reopen the same snapshot under **Import API → Reopen local snapshot**.
4. Review the target, test command, working directory, exact JAR and image. The generated Maven command builds the selected Spring module with its reactor dependencies. Verify that selection and replace the wildcard if multiple JARs exist. The default private image name is evolution-local:5. Only reviewed local images can run. Choose an image with the right runtime, cached dependencies and test tools. The bundled Java example image does not contain Maven. See [container limits](API-LAB.md).
5. Select **Application managed** for embedded databases or your approved in-container fixtures. For disposable PostgreSQL run `docker pull postgres:16` once and select **Disposable PostgreSQL 16**. Each trial creates an empty database named lab with user postgres on shared loopback port 5432. V5 supplies DATABASE_URL and for Java also SPRING_DATASOURCE_URL and SPRING_DATASOURCE_USERNAME. The application must supply the driver, migrations and synthetic seed records. PostgreSQL cannot substitute for a different database dialect without review.
6. Mock GET requests by editing lab.json. Use your application's own variable names. Example fields follow.

```json
{
  "env": {"DIRECTORY_URL":"http://127.0.0.1:9091"},
  "mocks": {"/availability":{"status":200,"value":{"available":true}}}
}
```

The mock matches exact paths including queries. Unmatched GETs return 404 when mocks are configured. Mock fixtures run inside the probe namespace. External network calls are unavailable. Configure local fake responses for every dependency your test requires.

7. Review and approve **Run offline build & tests**. Fix missing packages in an approved build environment. No build scripts run on your Mac during inspection. The offline check runs the configured test command only. Keep network-dependent tests away from production.
8. Replace both example responses with independently known expected JSON. Check the route and status against the real contract. Supply distinct search and holdout cases with at least one read-only GET marked load in each group. Use meaningful differences between groups. A generated OpenAPI skeleton covers one inferred route and needs review. You can paste a fuller contract. **Download plan** saves all three JSON objects together for reference. **Save as new snapshot** preserves the original.
9. Leave local edits enabled to try a matching Java collection copy, literal replacement or Ruby first-match rewrite. These are mechanical suggestions. Review side effects, ordering and mutability. With no matching edit, uploaded candidate or selected model, V5 measures only the baseline and checks the reserved cases. Choose a fully local model only if authorized to share source with that process.
10. For a qualifying proposal, inspect the patch and exported evidence locally. A draft PR requires a separate confirmation, a private destination for imported source and matching baseline contents on the default branch. Its body includes the objective, snapshot fingerprint and measured reserved replay comparison. No automatic merge or deployment occurs.

## Optional Maven image helper

Use only an approved local Docker builder and a reviewed, dependency-only cache for this project. The helper creates a local image and copies JAR, POM and module artifacts into Docker layers. Do not use a home directory, credentialed settings, a full personal cache or the source repository. The base image download requires connectivity unless already cached.

```bash
python3 enterprise/maven_image.py /absolute/path/to/reviewed-project-repository
```

The default base is Maven 3.9 with JDK 21. The command does not obtain missing packages, validate licenses or reconstruct enterprise build settings. Provide your own prebuilt image for other JDKs, native dependencies, custom Maven extensions, SQL Server fixtures, Gradle or Rails. A failing baseline, missing package or unresolved path is a reason to stop and correct the test environment.
