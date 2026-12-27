# Changelog

Format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and versioning follows [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
- Initial monorepo layout (`harness/`, `runtime/`, `native/`, `mod/`, `docs/`).
- Apple OpenGL 4.1 ground-truth baseline specification on Mac mini M4 (`docs/BASELINE_GL41.md`).
- Phase 0 empirical benchmark checklist for `0A` (Apple GL 4.1 control), `0B` (`GLA`), and `0C` (`Mesa Zink + KosmicKrisp`).
- Eight documented Apple Silicon stability guardrails (`docs/APPLE_SILICON_GOTCHAS.md`).
- Zero-dependency macOS diagnostics and JFR harness (`harness/scripts/mac_diag.py`, `harness/scripts/run_remote_bench.py`).
- APFS Copy-on-Write isolated lab instance cloner (`harness/scripts/clone_isolated_instance.sh`).
- Repository privacy, leak, and formatting gate (`harness/scripts/check_repo_hygiene.py`).
- Safe macOS JVM wrapper template and `Mesa Zink + KosmicKrisp` build notes (`runtime/`).
- GitHub Actions CI (`hygiene-and-python`, `shell-lint`, `macos-smoke`), PR path auto-labeler, Dependabot, Issue forms, PR template, `CODEOWNERS`, `CODE_OF_CONDUCT.md`, `SECURITY.md`, `SUPPORT.md`, and `CITATION.cff`.
