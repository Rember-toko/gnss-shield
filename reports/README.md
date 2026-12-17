# Report index

- FINAL_EVALUATION.md ? current build and evidence summary.
- REAL_FUSION.md / real_fusion.json ? recorded comparison, assumptions and failures.
- REAL_SESSION_VALIDATION.md / real_session_validation.json ? source/format/time audit.
- verification.json records required checks and exit status. Each local check run writes command output to logs/. GitHub Actions uploads those logs with the verification result.
- synthetic_results.json / synthetic_summary.csv / group_intervals.json ? full synthetic comparisons.
- SOURCE_LEDGER.md / EXPERIMENT_LOG.md ? research provenance and historical decisions.
- archive/ ? superseded plans, one-off probes and initial source inventory.
- licenses/ and real_session_audit/ ? original notices and selected primary-source evidence.

Historical log references to files directly under reports/ now resolve under reports/logs/. Current commands are in the root README; historical scripts in archive/source are not runtime entry points.
