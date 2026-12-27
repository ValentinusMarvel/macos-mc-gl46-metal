<div align="center">

<a href="https://github.com/ValentinusMarvel/macos-mc-gl46-metal">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/hero-dark.svg">
    <source media="(prefers-color-scheme: light)" srcset="docs/assets/hero-light.svg">
    <img alt="macos-mc-gl46-metal animated M4 optical bench" src="docs/assets/hero-light.svg" width="100%">
  </picture>
</a>

<br>

[![CI](https://github.com/ValentinusMarvel/macos-mc-gl46-metal/actions/workflows/ci.yml/badge.svg)](https://github.com/ValentinusMarvel/macos-mc-gl46-metal/actions/workflows/ci.yml)
[![CodeQL](https://github.com/ValentinusMarvel/macos-mc-gl46-metal/actions/workflows/codeql.yml/badge.svg)](https://github.com/ValentinusMarvel/macos-mc-gl46-metal/actions/workflows/codeql.yml)
[![OpenSSF Scorecard](https://api.scorecard.dev/projects/github.com/ValentinusMarvel/macos-mc-gl46-metal/badge)](https://scorecard.dev/viewer/?uri=github.com/ValentinusMarvel/macos-mc-gl46-metal)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Platform](https://img.shields.io/badge/platform-macOS%20Apple%20Silicon-black.svg)](docs/BASELINE_GL41.md)
[![Target](https://img.shields.io/badge/target-NeoForge%201.21.1-orange.svg)](docs/BASELINE_GL41.md)

<br>

<p align="center">
  <a href="docs/PHASE0_BENCHMARK_CHECKLIST.md">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="docs/assets/btn-checklist-dark.svg">
      <source media="(prefers-color-scheme: light)" srcset="docs/assets/btn-checklist-light.svg">
      <img alt="Phase 0 Checklist" src="docs/assets/btn-checklist-light.svg" width="24%">
    </picture>
  </a>&nbsp;
  <a href="docs/BASELINE_GL41.md">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="docs/assets/btn-baseline-dark.svg">
      <source media="(prefers-color-scheme: light)" srcset="docs/assets/btn-baseline-light.svg">
      <img alt="GL 4.1 Baseline" src="docs/assets/btn-baseline-light.svg" width="24%">
    </picture>
  </a>&nbsp;
  <a href="docs/APPLE_SILICON_GOTCHAS.md">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="docs/assets/btn-gotchas-dark.svg">
      <source media="(prefers-color-scheme: light)" srcset="docs/assets/btn-gotchas-light.svg">
      <img alt="Apple Silicon Gotchas" src="docs/assets/btn-gotchas-light.svg" width="24%">
    </picture>
  </a>&nbsp;
  <a href="https://github.com/ValentinusMarvel/macos-mc-gl46-metal/discussions/8">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="docs/assets/btn-discussions-dark.svg">
      <source media="(prefers-color-scheme: light)" srcset="docs/assets/btn-discussions-light.svg">
      <img alt="Discussions #8" src="docs/assets/btn-discussions-light.svg" width="24%">
    </picture>
  </a>
</p>

</div>

Apple froze macOS system OpenGL at `4.1 Core Profile`. On heavy Create factories with shaders (`NeoForge 1.21.1 + Sodium + Iris + Colorwheel`), that ceiling forces `Flywheel` and `Colorwheel` off indirect rendering, leaves `Iris` without direct state access (DSA) or OIT support, and saturates the M4 GPU while CPU cores sit idle.

This repository benchmarks OpenGL 4.6 (`Mesa Zink + KosmicKrisp` and `GLA`) against Apple OpenGL 4.1 on isolated lab clones, then targets any remaining hotspot with a minimal native Metal bridge.

---

## Ground truth on Apple OpenGL 4.1

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/dynamometer-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="docs/assets/dynamometer-light.svg">
  <img alt="Apple OpenGL 4.1 bottleneck dynamometer" src="docs/assets/dynamometer-light.svg" width="100%">
</picture>

<details>
<summary><strong>Inspect full Mac mini M4 baseline metrics and dense factory workload</strong></summary>

<br>

Measured on a Mac mini M4 (`10-core CPU / 10-core GPU / 16 GB Unified Memory`, macOS Sequoia `15.8.3`, `1920 x 1080 @ 60 Hz`) inside a dense Create+ factory (`44,056` `ItemVault`, `1,377` `BracketedKinetic`, `991` `Belt`, `1,025` `ItemEntity`):

| Metric | Apple OpenGL 4.1 Baseline | Note |
| :--- | :--- | :--- |
| GPU device utilization | `75% - 79%` | Primary frame-rate ceiling |
| GPU renderer / tiler | `72% - 76%` / `72% - 76%` | 1080p fragment and geometry/shadow load |
| Total system CPU | `> 72% idle` | Java uses about `1 - 1.5` of 10 cores |
| Flywheel / Colorwheel backend | `colorwheel:instancing` | Falls back from `colorwheel:indirect` on GL 4.1 |
| OIT and Iris DSA | `Is OIT supported: false` | Falls back to `IrisRenderSystem$DSAUnsupported` |
| Top native GL call | `GL15C.nglBufferSubData` | `13/35-37` samples (~`35%` of native driver time) |
| Draw calls (`nglDrawElements`) | `3 - 4` samples | Already low due to instancing and Sodium |
| G1GC (12 s window) | `0` Full GC | Young GC average `7.28 ms` |

Full workload specifications and config values live in [docs/BASELINE_GL41.md](docs/BASELINE_GL41.md).

</details>

---

## Rendering paths under evaluation

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/switchboard-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="docs/assets/switchboard-light.svg">
  <img alt="Four-channel graphics routing patchbay" src="docs/assets/switchboard-light.svg" width="100%">
</picture>

Every test changes a single variable inside an APFS Copy-on-Write clone (`create-oss-lab`) after a 60-second warm-up window. Daily instances stay untouched.

---

## Scope beyond Minecraft

Modded Minecraft is the stress-test workload because a dense factory with shaders hits buffer uploads, instancing, shader compilation, and JVM-to-Metal synchronization at the same time. The core layers stay decoupled from game-specific code so systems and graphics engineers can reuse them directly:

| Layer | Reusability outside Minecraft |
| :--- | :--- |
| `runtime/` (`Mesa Zink + KosmicKrisp`) | OpenGL 4.3-4.6 launch recipes and Vulkan 1.4 ICD configs for emulators, CAD/scientific viewers, shader tools, and indie GL games on Mac M1-M4. |
| `native/` (Metal + Java 21 FFM/JNI) | Unified-memory buffer upload and `CAMetalLayer`/`IOSurface` patterns applicable to JVM graphics frameworks (LibGDX, jMonkeyEngine, Processing). |
| `harness/` (Apple Silicon telemetry) | Standalone `IOAccelerator`, memory, swap, thermal, and JFR capture tooling for any macOS JVM or graphics workload. |
| Upstream patches (Phase 3) | Any GLSL, resource-limit, or surface fix filed against `Mesa Zink` or `KosmicKrisp` benefits every macOS OpenGL/Vulkan application. |

Game-specific integration stays isolated inside `mod/`.

---

## Roadmap

| Stage | Status | Focus | Tracking |
| :--- | :--- | :--- | :--- |
| Phase 0 | Active | Isolated single-variable benchmarks for `0A` (Apple GL 4.1), `0B` (`GLA`), and `0C` (`Mesa Zink + KosmicKrisp`). | [#4](https://github.com/ValentinusMarvel/macos-mc-gl46-metal/issues/4) / [#5](https://github.com/ValentinusMarvel/macos-mc-gl46-metal/issues/5) / [#6](https://github.com/ValentinusMarvel/macos-mc-gl46-metal/issues/6) / [#7](https://github.com/ValentinusMarvel/macos-mc-gl46-metal/issues/7) |
| Phase 1 (`v0.1`) | Planned | Package the strongest OpenGL 4.6 launch wrapper/build recipe and publish `harness/` as a repeatable M1-M4 kit. | [Milestones](https://github.com/ValentinusMarvel/macos-mc-gl46-metal/milestones) |
| Phase 2 (`v0.2 - v0.3`) | Planned | Build a targeted `C++/Obj-C++` or `Rust` + Metal + Java 21 FFM/JNI bridge for the top hotspot remaining after Phase 1. | [Milestones](https://github.com/ValentinusMarvel/macos-mc-gl46-metal/milestones) |
| Phase 3 (`v0.4+`) | Planned | Ship a native Metal instancing backend or submit compatibility fixes upstream to `KosmicKrisp`, `Mesa Zink`, or `GLA`. | [Milestones](https://github.com/ValentinusMarvel/macos-mc-gl46-metal/milestones) |

---

## Quickstart (Phase 0)

```bash
# 1. Configure local testbed values (.env is gitignored)
cp .env.example .env

# 2. Clone an isolated lab instance via APFS Copy-on-Write
bash harness/scripts/clone_isolated_instance.sh \
  --instances-dir "$MAC_INSTANCES_DIR" \
  --source create \
  --target create-oss-lab

# 3. Verify Mac host health over SSH (memory, swap, thermal state, GPU counters)
python3 harness/scripts/run_remote_bench.py --mode host-health --label phase0_preflight

# 4. Capture a 10-second JFR + IOAccelerator run inside the factory scene
python3 harness/scripts/run_remote_bench.py --mode bench --label exp0a_apple_gl41 --jfr-seconds 10

# 5. Run hygiene, lint, and unit tests before opening a pull request
make check
```

<details>
<summary><strong>Explore monorepo directory layout</strong></summary>

<br>

```text
.
|-- .github/     # SHA-pinned CI, CodeQL, OpenSSF Scorecard, Dependency Review, labeler, templates
|-- harness/     # macOS telemetry collector, remote SSH runner, APFS CoW lab cloner, hygiene check
|-- runtime/     # Safe Apple Silicon JVM wrapper template and Mesa Zink + KosmicKrisp notes
|-- native/      # Planned Phase 2-3 native Metal interop layer (C++/Obj-C++ or Rust + FFM/JNI)
|-- mod/         # Planned Phase 2-3 NeoForge 1.21.1 client diagnostic and bridge loader mod
|-- tests/       # Standard-library unit tests for harness/ scripts
`-- docs/        # Architecture, GL 4.1 baseline, Phase 0 checklist, gotchas, glossary, and SVG assets
```

</details>

Follow [docs/PHASE0_BENCHMARK_CHECKLIST.md](docs/PHASE0_BENCHMARK_CHECKLIST.md) for the exact control rules across `0A`, `0B`, and `0C`.

---

## Documentation

| Audience | Start here |
| :--- | :--- |
| Benchmarking M1 / M2 / M3 / M4 | [docs/PHASE0_BENCHMARK_CHECKLIST.md](docs/PHASE0_BENCHMARK_CHECKLIST.md) and [docs/BASELINE_GL41.md](docs/BASELINE_GL41.md) |
| Graphics / systems contributors | [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) and [docs/GLOSSARY.md](docs/GLOSSARY.md) |
| Debugging macOS crashes | [docs/APPLE_SILICON_GOTCHAS.md](docs/APPLE_SILICON_GOTCHAS.md) |
| Submitting PRs and reports | [CONTRIBUTING.md](CONTRIBUTING.md), [SUPPORT.md](SUPPORT.md), and [Discussions #8](https://github.com/ValentinusMarvel/macos-mc-gl46-metal/discussions/8) |
| Security, conduct, and citation | [SECURITY.md](SECURITY.md), [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md), [CHANGELOG.md](CHANGELOG.md), and [CITATION.cff](CITATION.cff) |

## License

Released under the [MIT License](LICENSE).
