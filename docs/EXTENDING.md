# Adding a benchmark

Start from a separate development branch. A good next experiment is allocating synthetic jobs to a fixed pool of identical workers.

1. Specify a pure function with a unique canonical output. For a first extension, use round-robin allocation with exact per-worker totals. For a later open-ended scheduler, implement a feasibility checker and separate objective function instead of exact matching.
2. Create challenges/allocation.py with a reviewed solve(rows) reference. Add a matching entry in tasks.SHIPPED only for trusted source. Never use this mechanism to promote unreviewed model output.
3. Add a description in tasks.SPECS, seeded data in datasets, independent oracle logic in expected, and offline variants in variants. The current UI expects 16 variants per task. Use arrays of integers as inputs and a compact array of integers as the result. Reject any noncanonical output in the worker. Leave adequate headroom under the 2 MB result limit.
4. Include empty inputs, zero costs, ties and skew. Use a different generation distribution for holdout if a second seed is insufficient.
5. Add a challenge option to web/index.html, test incorrect proposals as well as correct ones, and run the Python and Docker checks. If you change the output shape, update worker/run.py and rebuild the container.
6. Run independent trials across seeds with memory disabled. Check feasibility, runtime and peak memory separately. The current combined score is specific to throughput and memory. Choosing a different objective requires changes in the scorer and dashboard.

For a controlled model comparison, fix the model tag, dataset seed, row count, trial budget and hardware. Archive raw JSON. Compare the median of several independent runs. Record failed calls separately and avoid equating token counts across tokenizers.
