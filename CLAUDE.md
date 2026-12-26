# Tools for the SO-100

Printed tools that an SO-100 changes by itself. Read `docs/spec.md` first: state, decisions, rules. The name is a working title and lives in `[project]` of `hardware/params.toml`; `scripts/rename.py` writes it.

- Numbers only in `hardware/params.toml`, with their tag. Generated files say so in their first line (`tools.toml`, `CHECK_REPORT.md`, `CAD_REPORT.md`, `PRINT.md`, `sim/coupling.json`, `docs/design/*.json`): never edit them.
- The servo's free space comes from `hardware/cad/olivaw_parts/sts3215_fit.toml`, owned by the arms project. Files marked "Olivaw makerkit file" are changed only in `../olivaw-makerkit/kit`.
- After a change of the coupling: `hardware/cad/cad.sh`, then `sim/swap.py many 45 published`, then the pictures. The simulator uses the same outlines as the CAD.
- Angles of motor 6 count from the docking angle 0; closing is negative; every tool closes at a negative angle.
- The latch and the stubs print lying on their side. The check fails when the latch does not.
- True only: designed, calculated, simulated, printed and measured are five different words. Nothing is printed yet.
- Nothing from SwapBot (non-commercial licence) and no geometry from other tool changers.
- A real arm moves only with `--really` and a taught `arm.toml`.
- 16 GB Mac: heavy jobs one at a time through `hardware/print/olivaw_print/guard.py <GB> <seconds> <command>`; several in one guarded batch is fine, the scripts notice.
- English, plain words, no emojis. Commits as Youngermaster, no AI lines or trailers, only when asked.
