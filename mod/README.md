# Mod: NeoForge 1.21.1 Client Integration (Phase 2-3)

Reserved for a lightweight NeoForge `1.21.1` client mod introduced during Phase 2 and Phase 3.

## Planned scope

1. Non-invasive capability logging: emit structured `GL_VERSION`, `GL_RENDERER`, key GL 4.6 extensions (SSBO, compute, DSA, geometry), `Is OIT supported`, and active `Flywheel/Colorwheel` backend lines for `harness/scripts/mac_diag.py`.
2. Optional native bridge loader: load the Apple Silicon library from `native/` via Java 21 FFM or JNI behind an explicit config toggle.
3. Compatibility guardrails: keep `Colorwheel` in place instead of `iris-flywheel-compat`, and leave baseline shader isolation untouched.
