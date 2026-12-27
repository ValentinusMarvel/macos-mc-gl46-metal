# macos-mc-gl46-metal

[![CI](https://github.com/ValentinusMarvel/macos-mc-gl46-metal/actions/workflows/ci.yml/badge.svg)](https://github.com/ValentinusMarvel/macos-mc-gl46-metal/actions/workflows/ci.yml)
[![CodeQL](https://github.com/ValentinusMarvel/macos-mc-gl46-metal/actions/workflows/codeql.yml/badge.svg)](https://github.com/ValentinusMarvel/macos-mc-gl46-metal/actions/workflows/codeql.yml)
[![OpenSSF Scorecard](https://api.scorecard.dev/projects/github.com/ValentinusMarvel/macos-mc-gl46-metal/badge)](https://scorecard.dev/viewer/?uri=github.com/ValentinusMarvel/macos-mc-gl46-metal)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Platform](https://img.shields.io/badge/platform-macOS%20Apple%20Silicon-black.svg)](docs/BASELINE_GL41.md)
[![Target](https://img.shields.io/badge/target-Minecraft%201.21.1%20%7C%20NeoForge-orange.svg)](docs/BASELINE_GL41.md)
[![Status](https://img.shields.io/badge/phase-0%20empirical%20baseline-yellow.svg)](docs/PHASE0_BENCHMARK_CHECKLIST.md)

Open-source effort to bring OpenGL 4.6 (`Mesa Zink + KosmicKrisp` and `GLA` evaluation) and a native Metal bridge to heavy modded Minecraft (`NeoForge 1.21.1 + Create + Sodium + Iris + Colorwheel`) on Apple Silicon macOS.

Apple froze macOS system OpenGL at `4.1 Core Profile`. On shader-heavy Create factories, that limit forces `Flywheel` and `Colorwheel` off indirect rendering, leaves `Iris` without direct state access (DSA) or OIT support, and leaves CPU cores mostly idle while the Apple M4 GPU saturates.

## Ground truth on Apple OpenGL 4.1

Measurements were captured on a Mac mini M4 (`10-core CPU / 10-core GPU / 16 GB Unified Memory`, macOS Sequoia `15.8.3`, `1920 x 1080 @ 60 Hz`) inside a dense Create+ factory (`44,056` `ItemVault`, `1,377` `BracketedKinetic`, `991` `Belt`, `1,025` `ItemEntity`):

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

## Rendering paths under evaluation

```text
Control (0A):
  NeoForge 1.21.1 + Sodium/Iris/Colorwheel -> LWJGL -> Apple OpenGL 4.1 -> Metal

Experiment 0B:
  NeoForge 1.21.1 + GLA mod -> patched GL 4.6 features -> Apple OpenGL 4.1 -> Metal

Experiment 0C:
  NeoForge 1.21.1 + Sodium/Iris/Colorwheel -> LWJGL -> Mesa Zink (GL 4.6) -> KosmicKrisp (Vulkan 1.4) -> Metal

Phase 2-3 (driven by Phase 0-1 profiles):
  Measured hotspot (buffer uploads / instancing) -> Java 21 FFM/JNI -> Native Metal (C++/Obj-C++ or Rust)
```

## Scope beyond Minecraft

Modded Minecraft (`NeoForge 1.21.1 + Create + Sodium + Iris + Colorwheel`) is the stress-test workload because a dense factory with shaders hits buffer uploads, instancing, shader compilation, and JVM-to-Metal synchronization at the same time. The core layers stay decoupled from game-specific code so systems and graphics engineers can reuse them directly:

| Layer | Reusability outside Minecraft |
| :--- | :--- |
| `runtime/` (`Mesa Zink + KosmicKrisp`) | OpenGL 4.3-4.6 launch recipes and Vulkan 1.4 ICD configs for emulators, CAD/scientific viewers, shader tools, and indie GL games on Mac M1-M4. |
| `native/` (Metal + Java 21 FFM/JNI) | Unified-memory buffer upload and `CAMetalLayer`/`IOSurface` patterns applicable to JVM graphics frameworks (LibGDX, jMonkeyEngine, Processing). |
| `harness/` (Apple Silicon telemetry) | Standalone `IOAccelerator`, memory, swap, thermal, and JFR capture tooling for any macOS JVM or graphics workload. |
| Upstream patches (Phase 3) | Any GLSL, resource-limit, or surface fix filed against `Mesa Zink` or `KosmicKrisp` benefits every macOS OpenGL/Vulkan application. |

Game-specific integration stays isolated inside `mod/`.

## Monorepo layout

```text
.
|-- .github/     # CI, CodeQL, OpenSSF Scorecard, Dependency Review, labeler, templates, release config
|-- harness/     # macOS telemetry collector, remote SSH runner, APFS CoW lab cloner, hygiene check
|-- runtime/     # Safe Apple Silicon JVM wrapper template and Mesa Zink + KosmicKrisp notes
|-- native/      # Planned Phase 2-3 native Metal interop layer (C++/Obj-C++ or Rust + FFM/JNI)
|-- mod/         # Planned Phase 2-3 NeoForge 1.21.1 client diagnostic and bridge loader mod
|-- tests/       # Standard-library unit tests for harness/ scripts
`-- docs/        # Architecture, GL 4.1 baseline, Phase 0 checklist, gotchas, and glossary
```

## Roadmap

1. Phase 0 (Empirical baseline): run isolated single-variable tests on a cloned lab instance (`create-oss-lab`) for Apple GL 4.1 control (`0A`), `GLA` (`0B`), and `Mesa Zink + KosmicKrisp` (`0C`).
2. Phase 1 (`v0.1` - Reproducible GL 4.6 runner): package the strongest GL 4.6 launch wrapper/build recipe and publish `harness/` as a repeatable Apple Silicon benchmark kit.
3. Phase 2 (`v0.2 - v0.3` - Native Metal bridge): build a targeted `C++/Obj-C++` or `Rust` + Metal + Java 21 (`java.lang.foreign` FFM or JNI) bridge for whichever bottleneck survives Phase 1 (for example `Flywheel/Colorwheel` buffer uploads or `CAMetalLayer`/`IOSurface` bridging).
4. Phase 3 (`v0.4+` - Native accelerator or upstream patches): implement a native Metal instancing backend for Create/Flywheel or submit compatibility fixes upstream to `KosmicKrisp`, `Mesa Zink`, or `GLA`.

## Quickstart (Phase 0)

1. Copy the environment template and fill in local values (`.env` is gitignored):
   ```bash
   cp .env.example .env
   ```
2. Create an isolated lab clone on macOS using APFS Copy-on-Write without modifying any daily instance:
   ```bash
   bash harness/scripts/clone_isolated_instance.sh \
     --instances-dir "$MAC_INSTANCES_DIR" \
     --source create \
     --target create-oss-lab
   ```
3. Verify Mac host health over SSH (memory, swap, thermal state, GPU counters):
   ```bash
   python3 harness/scripts/run_remote_bench.py --mode host-health --label phase0_preflight
   ```
4. Capture a 10-second JFR + `IOAccelerator` run while parked at the factory camera:
   ```bash
   python3 harness/scripts/run_remote_bench.py --mode bench --label exp0a_apple_gl41 --jfr-seconds 10
   ```
5. Run hygiene checks and the unit test suite before opening a pull request:
   ```bash
   make check
   ```
   (Equivalent without `make`: `python3 harness/scripts/check_repo_hygiene.py` and `python3 -m unittest discover -s tests -v`.)

Follow [docs/PHASE0_BENCHMARK_CHECKLIST.md](docs/PHASE0_BENCHMARK_CHECKLIST.md) for the exact control rules across `0A`, `0B`, and `0C`.

## Documentation

- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md): module boundaries, ecosystem map, and phase exit gates.
- [docs/BASELINE_GL41.md](docs/BASELINE_GL41.md): reference hardware, mod versions, shader config, and GL 4.1 metrics.
- [docs/PHASE0_BENCHMARK_CHECKLIST.md](docs/PHASE0_BENCHMARK_CHECKLIST.md): single-variable test procedure and Go/No-Go matrix.
- [docs/APPLE_SILICON_GOTCHAS.md](docs/APPLE_SILICON_GOTCHAS.md): eight verified macOS Sequoia ARM64 stability rules.
- [docs/GLOSSARY.md](docs/GLOSSARY.md): technical glossary for graphics, macOS, and modding contributors.
- [CONTRIBUTING.md](CONTRIBUTING.md): privacy rules, benchmark discipline, and pull request workflow.
- [SECURITY.md](SECURITY.md), [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md), [SUPPORT.md](SUPPORT.md), and [CHANGELOG.md](CHANGELOG.md).

## License

Released under the [MIT License](LICENSE).
