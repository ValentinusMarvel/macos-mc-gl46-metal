# Phase 0 Empirical Benchmark Checklist

Controlled single-variable test protocol on an isolated Mac mini M4 lab instance (`create-oss-lab`) comparing:
- **0A (Control):** Native Apple OpenGL 4.1
- **0B:** `GLA` (OpenGL Additions for macOS) on NeoForge `1.21.1`
- **0C:** `Mesa Zink + KosmicKrisp` (OpenGL 4.6 -> Vulkan 1.4 -> Metal)

## 1. Pre-flight gate (required before every run)

- [ ] Isolated clone `create-oss-lab` exists and contains `.oss-lab-marker.json`. Daily instance stays untouched.
- [ ] If registering `create-oss-lab` inside a launcher GUI, close the launcher first so `instances.json` is never overwritten while live.
- [ ] Java runtime is Azul Zulu `21.0.13.0.3` LTS ARM64 with `MallocNanoZone=0` exported.
- [ ] G1GC and C2 ARM64 `dontinline` flags match [docs/APPLE_SILICON_GOTCHAS.md](APPLE_SILICON_GOTCHAS.md).
- [ ] `DistantHorizons` is `.disabled`.
- [ ] Metal-crash mods (`AsyncParticles`, `GPUTape`, `ModernFix dynamic_resources=true`) are absent or disabled.
- [ ] Display resolution (`1920 x 1080 @ 60 Hz`), `renderDistance:10`, `simulationDistance:6`, `enableVsync:false`, and `ComplementaryReimagined_r5.10.1.zip.txt` match across runs.
- [ ] Camera coordinates, yaw/pitch, and in-game time match inside the dense Create+ factory.
- [ ] Host health preflight passes (`pmset -g therm` reports `0` warnings, swap `0.00M`):
  ```bash
  python3 harness/scripts/run_remote_bench.py --mode host-health --label phase0_preflight
  ```
- [ ] After factory chunks finish loading, warm up for `60` seconds before recording the `10 - 12` second capture window.

## 2. Experiment 0A: Apple OpenGL 4.1 control

- Variable changed: none. Confirms `create-oss-lab` reproduces the documented baseline.
- Steps:
  1. Launch `create-oss-lab` with no `GLA` JAR and no `Zink + KosmicKrisp` overrides.
  2. Warm up `60` seconds at the factory camera.
  3. Capture telemetry:
     ```bash
     python3 harness/scripts/run_remote_bench.py --mode bench --label exp0a_apple_gl41 --jfr-seconds 10
     ```
- Verification:
  - [ ] GPU device utilization falls in the `75% - 79%` range.
  - [ ] Flywheel/Colorwheel backend logs `colorwheel:instancing`.
  - [ ] Log reports `Is OIT supported: false` and `IrisRenderSystem$DSAUnsupported`.
  - [ ] Top native GL sample is `GL15C.nglBufferSubData` (~`35%` of native samples).
  - [ ] Zero crashes, `0.00M` swap, `0` thermal warnings.

## 3. Experiment 0B: `GLA` (OpenGL Additions for macOS)

- Single variable changed: add the NeoForge `1.21.1` `GLA` JAR to `create-oss-lab/mods/`. Keep shaders, options, and JVM flags unchanged.
- Steps:
  1. Copy the `GLA` JAR into `create-oss-lab/mods/` and record its exact version and SHA-256 checksum.
  2. Boot `create-oss-lab` and observe startup logs and shader compilation.
  3. Warm up `60` seconds at the factory camera.
  4. Capture telemetry:
     ```bash
     python3 harness/scripts/run_remote_bench.py --mode bench --label exp0b_gla --jfr-seconds 10
     ```
  5. Keep running for at least `5` minutes with light movement around the factory.
- Verification:
  - [ ] Game loads into the world without JVM or Metal crashes.
  - [ ] Record reported GL version and extensions (SSBO, compute shader, DSA, geometry shader).
  - [ ] Check whether backend changes from `colorwheel:instancing` to `colorwheel:indirect`.
  - [ ] Check whether `Iris` exits `DSAUnsupported` and check `Is OIT supported`.
  - [ ] Inspect `ComplementaryReimagined_r5.10.1.zip` GLSL logs and visual output (shadows, water, moving Create contraptions, transparency).
  - [ ] Record deltas for GPU device/renderer/tiler, FPS and frame pacing, `nglBufferSubData` share, Java RSS, and thermals over `5` minutes.

## 4. Experiment 0C: `Mesa Zink + KosmicKrisp`

- Build prerequisites: ensure `cmake`, `ninja`, `meson`, `pkg-config`, and `vulkan-loader` are installed on macOS (see [runtime/zink-kosmickrisp/README.md](../runtime/zink-kosmickrisp/README.md)).
- Single variable changed: remove `GLA` from `create-oss-lab/mods/`, then launch `create-oss-lab` using `Mesa Zink + KosmicKrisp` (Vulkan 1.4 ICD and LWJGL OpenGL library override).
- Steps:
  1. Configure environment overrides and `-Dorg.lwjgl.opengl.libname` in a local wrapper based on [runtime/wrappers/java-macos-safe-wrapper.sh.example](../runtime/wrappers/java-macos-safe-wrapper.sh.example).
  2. Boot `create-oss-lab` and verify GLFW window creation (`CAMetalLayer` / `VK_EXT_metal_surface`).
  3. Warm up `60` seconds at the factory camera.
  4. Capture telemetry:
     ```bash
     python3 harness/scripts/run_remote_bench.py --mode bench --label exp0c_zink_kosmickrisp --jfr-seconds 10
     ```
  5. Verify stability for at least `5` minutes in the factory.
- Verification:
  - [ ] GLFW window and Vulkan/Metal surface open without `VK_ERROR_*` failures.
  - [ ] `GL_RENDERER` reports `zink` + `KosmicKrisp` and `GL_VERSION` reaches `4.6`.
  - [ ] Check `colorwheel:indirect` activation.
  - [ ] Check `Is OIT supported` and Iris DSA status.
  - [ ] Inspect `ComplementaryReimagined_r5.10.1.zip` + `Iris` GLSL compile log and visual accuracy.
  - [ ] Check JFR native samples for `nglBufferSubData`, `vkCmd*`, and Zink CPU translation overhead.
  - [ ] Record deltas for GPU device/renderer/tiler, GPU memory allocation, Java RSS, FPS/frame pacing, and thermals over `5+` minutes.

## 5. Go / No-Go decision matrix (Phase 0 -> Phase 1/2)

Use [harness/templates/experiment_report_template.md](../harness/templates/experiment_report_template.md) for each run and summarize side-by-side:

| Criterion | 0A: Apple GL 4.1 | 0B: GLA | 0C: Zink + KosmicKrisp |
| :--- | :--- | :--- | :--- |
| Boot and 5 min stability | Baseline | Pending | Pending |
| `GL_VERSION` | `4.1` | Pending | Pending |
| Flywheel / Colorwheel backend | `colorwheel:instancing` | Pending | Pending |
| `Is OIT supported` / Iris DSA | `false` / `DSAUnsupported` | Pending | Pending |
| `Complementary` compilation | Clean | Pending | Pending |
| GPU Device / Renderer / Tiler | `75-79%` / `72-76%` / `72-76%` | Pending | Pending |
| `nglBufferSubData` share | `~35%` (`13/35-37`) | Pending | Pending |
| FPS and frame pacing | Baseline | Pending | Pending |

Decision rules:
- If `0C` (`Zink + KosmicKrisp`) stays stable, enables `colorwheel:indirect` and full DSA, and improves frame efficiency over `0A` and `0B`, package `Zink + KosmicKrisp` in Phase 1 and profile remaining Vulkan/Metal hotspots for Phase 2.
- If `0C` hits shader or driver bugs while `0B` (`GLA`) runs stably with measurable gains, adopt `GLA` as the Phase 1 baseline and file minimal upstream repros for `KosmicKrisp` or `Mesa Zink`.
- If `nglBufferSubData` or instancing buffer uploads remain dominant across both GL 4.6 paths, prioritize a targeted Java 21 FFM/JNI native Metal buffer bridge in Phase 2.
