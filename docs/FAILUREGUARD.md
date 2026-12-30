# FailureGuard for synthetic claims

This optional integration adds FG-001 (ordering) and FG-002 (pagination) to the existing compatibility checks. It runs on the host, using one read-only traversal per synthetic account. Each traversal requests all four-record pages plus an empty end page. The expected sequence comes from that account's sorted fixture IDs.

## Run

With Git access to the Bellbotics FailureGuard repository and the usual lab prerequisites, run these commands from the Evolution Lab checkout in a virtual environment.

```sh
python -m pip install 'git+https://github.com/Bellbotics/failureguard.git@641e28d8543f74464db232f6730e239b73ddef86'
python -m unittest discover -s tests -p test_failureguard.py -v
EVOLUTION_FAILUREGUARD=1 python app.py
```

A local checkout works too. Use `python -m pip install ../failureguard` if both repositories are siblings. The dependency is optional. If explicitly enabled and missing, scenario construction stops with an installation message.

Choose a built-in claims application and run a comparison. Inspect compatibility checks for both accounts on search and holdout. A failed rule prevents the scenario from passing. Invalid page shapes also fail. Ordinary response, authorization and write checks still run. This adds diagnostics and full traversal coverage. Existing exact comparisons can also detect many of the same changes.

Unset EVOLUTION_FAILUREGUARD to retain the default scenario. The load request list stays unchanged, but added probes can affect cache state. Compare timings only with the same setting on both sides. This integration does not modify historical experiments or the frozen research harness.

The integration test feeds synthetic responses through the actual host validator with and without injected defects. It requires no containers. Running the full API arena still requires Docker.
