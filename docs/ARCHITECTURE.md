# Architecture and Roadmap

This document defines module ownership across the monorepo, summarizes current Apple Silicon graphics options (2025-2026), and sets exit gates between phases.

## 1. Monorepo layout

```text
<repo-root>/
|-- .github/            # CI workflows, PR auto-labeler, Dependabot, Issue/PR templates, CODEOWNERS
|-- harness/            # Non-invasive macOS telemetry, remote SSH runner, lab cloner, hygiene check
|-- runtime/            # Safe JVM wrapper template and Mesa Zink + KosmicKrisp build guide
|-- native/             # Phase 2-3 native Metal interop code (C++/Obj-C++ or Rust + FFM/JNI)
|-- mod/                # Phase 2-3 NeoForge 1.21.1 client diagnostic and bridge loader mod
`-- docs/               # Public architecture, baseline, checklist, and gotcha notes
```

Module boundaries stay strict so experiments remain easy to isolate and revert:

- `harness/` collects `ioreg IOAccelerator`, `memory_pressure`, `vm.swapusage`, `pmset -g therm`, `latest.log` markers, and JFR samples. It stores no credentials or private addresses.
- `runtime/` holds launch wrappers (`MallocNanoZone=0`, G1GC, C2 ARM64 guards) and `Mesa Zink + KosmicKrisp` build/override recipes (`-Dorg.lwjgl.opengl.libname`, `VK_ICD_FILENAMES`).
- `native/` is reserved for native Metal interop code once Phase 1 profiles pinpoint a hotspot worth bypassing OpenGL for.
- `mod/` is reserved for a thin NeoForge `1.21.1` client mod that logs graphics capabilities and optionally loads the native bridge on Apple Silicon.
- `tests/` contains zero-dependency standard-library unit tests covering `harness/` parsers, hygiene rules, and lab cloning safety checks.
- `docs/` holds public, sanitized reference docs, glossary entries, and benchmark protocols.

Keeping Minecraft-specific code strictly inside `mod/` ensures `harness/`, `runtime/`, and `native/` remain directly reusable for general OpenGL 4.6, Vulkan, Metal, and JVM applications on Apple Silicon (emulators, scientific visualization, CAD viewers, and indie games).

## 2. Ecosystem map (2025-2026)

Existing community and upstream projects cover major pieces of the stack, so this repository focuses on integration, measurement, and targeted acceleration rather than rebuilding drivers from scratch:

| Path | Mechanism | Fit for NeoForge 1.21.1 + Create + Iris |
| :--- | :--- | :--- |
| Official Mojang Vulkan | Java Edition moving to Vulkan (MoltenVK on macOS) | Targets newer releases forward; not backported to `1.21.1` |
| `Mesa Zink + KosmicKrisp` | OpenGL 4.6 -> Vulkan 1.4 (`KosmicKrisp`) -> Apple Metal | Conformant native Vulkan 1.4 driver over Metal with bindless textures and higher resource limits; primary full GL 4.6 candidate |
| Direct GL 4.6 -> Metal | `metalsharp/WineMetalGL`, `openglonmetal/MGL` | Useful comparative reference for translation layers |
| `GLA` (OpenGL Additions for macOS) | Drop-in Fabric/Forge/NeoForge `1.21.1` mod by `rdh` | Patches compute shaders, SSBOs, geometry shaders, and compiler quirks on top of macOS OpenGL |
| Native Metal terrain mods | `Infatoshi/metal-mc-terrain`, `Pure Metal`, `mcopt`, `anneal` | High throughput on M-series GPUs, currently focused on Fabric/vanilla+ rather than Create + Flywheel/Colorwheel |

Related community references for the Zink + KosmicKrisp path: `ssyz12138/kosmickrisp-mac-mc` and `muradjabir/ZinkKrisp`.

## 3. Experiment isolation rules

1. Run every driver, wrapper, and rendering-mod test inside an isolated APFS Copy-on-Write clone (`create-oss-lab`). Keep the daily instance untouched.
2. Change one variable per test run. Do not mix driver changes, shader edits, JVM flag changes, and mod upgrades in a single run.
3. Evaluate changes against measured data: GPU device/renderer/tiler utilization, JFR native sample distribution (`nglBufferSubData`, `nglTexSubImage2D`, `nglDrawElements`, `glfwSwapBuffers`), `colorwheel:indirect` activation, OIT/DSA status, frame pacing, and thermal/memory stability.

## 4. Three-phase roadmap and exit gates

### Phase 0: Setup and empirical baseline
- Deliverables: clean public monorepo, reproducible telemetry harness, isolated `create-oss-lab` clone, and reports for `0A` (Apple GL 4.1 control), `0B` (`GLA`), and `0C` (`Mesa Zink + KosmicKrisp`).
- Exit gate: completed JSON/Markdown reports for all three runs and a written decision selecting the primary Phase 1 path.

### Phase 1 (`v0.1`): Reproducible OpenGL 4.6 runner and benchmark kit
- Deliverables: documented build/launch wrapper for `Mesa Zink + KosmicKrisp` and/or a validated `GLA` profile reproducible on M1 through M4 Macs, paired with the published `harness/` toolkit.
- Exit gate: at least 5-10 minutes of stable play in a dense Create factory with clean shader output and no crash regressions.

### Phase 2 (`v0.2 - v0.3`): Native Metal interop bridge
- Deliverables: a `C++/Objective-C++` or `Rust` + Metal bridge accessed from Java 21 via `java.lang.foreign` (FFM) or JNI, targeting the top measured bottleneck from Phase 1 (such as `Flywheel/Colorwheel` instancing buffer uploads or `CAMetalLayer`/`IOSurface` surface bridging).
- Exit gate: repeatable drop in target native/GPU overhead compared with Phase 1 without breaking `Iris` or `Colorwheel`.

### Phase 3 (`v0.4+`): Native accelerator or upstream contributions
- Deliverables: either a native Metal instancing backend for Create/Flywheel or upstream compatibility patches sent to `KosmicKrisp`, `Mesa Zink`, or `GLA`.
