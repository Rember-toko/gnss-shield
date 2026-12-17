# Current limitations

1. This is an offline research/demo system, not a certified navigation product. A CLEAN state is not proof of spoof-free reception.
2. Recorded fusion is measured on one nominal UrbanNav drive. It uses sensor AHRS attitude, assumed GNSS/process noise and a documented but not independently recovered mounting/frame interpretation. No real attack labels or independent-drive protection/generalization result is available.
3. Shield can be worse than ordinary fusion and can diverge severely during false rejection or long outages. Full errors remain reported even after the output is marked unusable. The 30s/50m validity limits are operating/display assumptions, not accuracy guarantees.
4. Real replay uses NMEA positions. RINEX epochs are audited, but no full raw-observation WLS/FDE pipeline without ephemerides or full software receiver is claimed. Recorded ML/residual features that do not exist are unavailable, not fabricated.
5. Synthetic navigation is a simplified planar corrected-range model. The I/Q fixture and recorded I/Q processing are separate from navigation; there is no sample-to-PVT decode or RF output.
6. Synthetic confidence intervals use a small number of paired trajectory groups. The temporal suffix in a recorded drive is not an independent session. Covariance coverage is measured and can be poor.
7. Only the implemented small acquisition paths are maintained. No generic dataset framework, resumable archive ingest, automatic data deletion, deep learning or mandatory external simulator integration is part of the simplified scope.
8. UI function is checked with Streamlit AppTest and server health. A browser connection was unavailable for screenshot QA. Original references, measured failures and historical logs are preserved.

See REAL_FUSION.md and FINAL_EVALUATION.md for current measured results; docs/BUILD_SCOPE.md explains the deliberate scope reduction.
