# Third-party inventory

UrbanNav dataset/documentation audit added at commit `e53717a40c94803cd479a140433f6d803b1a0876`. Source: https://github.com/IPNL-POLYU/UrbanNavDataset. Its pinned README explicitly covers linked dataset files with MIT; original notice is retained in `reports/real_session_audit/LICENSE`. Three original raw files are stored locally, checksum-pinned and Git-ignored. Source documentation and a small upstream reference-conversion script are archived as audit evidence with that notice; our core uses its own validated DMS/time/coordinate parsing. See `reports/REAL_SESSION_VALIDATION.md`.

All four audited source repositories have MIT license files. Raw dataset terms are separate. No upstream source was changed. No remote fork or push was created. The local pinned checkout is the comparator.

## gnss-integrity
- Source: https://github.com/X3I-Inc/gnss-integrity.git
- Commit: `14dde2c687d869b69020cc4ba5f99ded2bdeefe6`
- License: MIT; original notice retained in reports/licenses/gnss-integrity.txt
- Modifications: none.

## nemesis-gnss-sim
- Source: https://github.com/kavishka-dot/nemesis-gnss-sim.git
- Commit: `b1f80eb64f41d9179a3e01c7a80a1d5d8901a08a`
- License: MIT; original notice retained in reports/licenses/nemesis-gnss-sim.txt
- Modifications: none.

## gnss-ins-sim
- Source: https://github.com/Aceinna/gnss-ins-sim.git
- Commit: `966ff271bf21d08fbd0e31d1eb47fa5f3acef8d3`
- License: MIT; original notice retained in reports/licenses/gnss-ins-sim.txt
- Modifications: none.

## gnss_lib_py
- Source: https://github.com/Stanford-NavLab/gnss_lib_py.git
- Commit: `3a5c43cdf9121b68414ec87cd3666b761f0faf8d`
- License: MIT; original notice retained in reports/licenses/gnss_lib_py.txt
- Modifications: none.

## Integration boundaries
X3I is an optional installed package and unchanged hybrid comparator. NEMESIS supplies digital I/Q and C/A reference codes. Aceinna returns native specific force, gyro, LLA/NED references; not yet converted into the core planar filter. Stanford WLS is an optional checked backend; default NumPy WLS preserves standalone offline operation. Stanford FDE is not integrated.

TEXBAT raw excerpts are research-only local acquisition, excluded from Git; UT requests no redistribution. X3I CSV lineage is attributed to TEXBAT by upstream and was not independently regenerated. No claim is made that the repository MIT license supersedes TEXBAT data restrictions. See official terms: https://radionavlab.ae.utexas.edu/texbat/.

## Mission control geography

The offline globe uses Natural Earth's public-domain 1:110m coastline, rounded to two decimal places and stored in `src/gnss_shield/mission/coast.json`. [Source geometry](https://github.com/nvkelso/natural-earth-vector/blob/master/geojson/ne_110m_coastline.geojson) and [Natural Earth terms](https://www.naturalearthdata.com/about/terms-of-use/).
