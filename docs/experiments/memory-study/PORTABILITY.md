# Local replication amendment

A Mac Docker run stopped before timing because the unchanged exp4j baseline returned 7,706 bytes for /trig-0.bin instead of 7,702. Different Java Math implementations can change the last digits of formatted doubles. A simulated JVM change on x86 reproduced the failure class with 7,708 bytes. The exact cause on that Mac remains unconfirmed.

This branch is a separate replication with a runtime reference change. The original study, frozen files, proposals, timed workload and statistical rules are unchanged in Git. Do not pool this run with the original or count it as new independent sessions.

After checking the frozen manifest, the runner verifies all 18 exp4j inputs against their original hashes. Before baseline verification it computes trig and powers expectations using direct Java Math on the runner JVM with no application classes. Only the disposable container copies of the two calc reference files are updated. Linear and other application expectations remain fixed. The runner records both reference sets, changed paths, JVM, architecture and reference source digest in calc-reference.json. The baseline and submissions must each match the same exact output lengths and SHA-256 digests. Any remaining mismatch stops verification or disqualifies the submission under the existing rules.

On x86 Linux with Java 21 the reference reproduced all original hashes. In a separate diagnostic JVM with sine, cosine and log intrinsics disabled, all four exp4j submissions and stock passed both fixture sizes against the independent reference. A one-byte expected length change was rejected. No diagnostic flags are used by the runner.
