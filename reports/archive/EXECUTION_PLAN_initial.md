# Execution plan

Source of truth: GNSS_Shield_Project_Plan.md. Budget: free, CPU, offline core, no RF output.

| Gate | Work | Verification |
|---|---|---|
| M0 | Pin and inspect four upstream projects; preserve unchanged X3I comparator | upstream tests + sustained/bounded machine reports |
| M1 | Validated ENU/ECEF contracts, moving satellites, corrected pseudoranges, noisy body IMU, WLS | geometry, reproducibility, missingness tests |
| M2 | NEMESIS bounded I/Q, memmap formats, PSD/acquisition; capability registry | sample count, endian, code-phase fixture |
| M3 | Clean-only IsolationForest, independent calibration groups, causal features | leakage and held-out detection reports |
| M4 | Shared-sensor comparators, innovation gate, covariance, guarded recovery | pre-update rejection, outage covariance, negative results |
| M5 | Streamlit/Plotly offline dashboard, cached replay, exports | AppTest and browser/UI smoke |
| M6 | Recorded derived-feature evaluation, selected public I/Q if rights/size permit; broad synthetic/ablations | separate provenance tracks, group confidence intervals |
| M7 | Fresh-install smoke, lock, exact commands, final evidence/limitations | tests, doctor, full suite |

Research matrix and decisions will be maintained in reports/SOURCE_LEDGER.md and reports/EXPERIMENT_LOG.md. Large acquisitions remain opt-in. Unavailable real paired navigation truth will be reported explicitly. Original upstream checkouts are local read-only comparators; a pinned bootstrap recreates them rather than vendoring entire repositories.
