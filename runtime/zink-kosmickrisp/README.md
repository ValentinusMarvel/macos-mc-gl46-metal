# Mesa Zink + KosmicKrisp (macOS Apple Silicon)

Integration notes for running OpenGL 4.6 -> Vulkan 1.4 (`KosmicKrisp`) -> Apple Metal during Experiment `0C` and Phase 1 (`v0.1`).

## Build prerequisites on macOS Sequoia ARM64

Checked against the reference Mac mini M4 (`macOS 15.8.3` ARM64):
- Present by default/prior setup: `clang` (Xcode CLT), `llvm` (Homebrew), `rustc`, `cargo`, `git`, `python3`, `zulu-21.jdk`.
- Install before building Mesa + KosmicKrisp from source:

```bash
brew install cmake ninja meson pkg-config vulkan-loader
```

Add `vulkan-headers` or `spirv-tools` if building upstream Mesa branches that require them.

## Upstream and community references

- **KosmicKrisp (upstream Mesa & LunarG):** conformant Vulkan 1.4 driver layered directly on Apple Metal.
- **Zink (upstream Mesa):** OpenGL 4.6 gallium driver over Vulkan.
- **Related community projects:** `ssyz12138/kosmickrisp-mac-mc` and `muradjabir/ZinkKrisp`.

## Build and LWJGL integration sequence

1. Build `KosmicKrisp` ICD artifacts (`.json` + `.dylib`) and `Mesa Zink` (`libGL.dylib` / `libEGL.dylib`) in a directory outside this repository.
2. Confirm `vulkaninfo` lists the Apple Silicon GPU via `KosmicKrisp` at Vulkan API `1.4`.
3. Point a local test copy of `java-macos-safe-wrapper.sh.example` to:
   - `VK_ICD_FILENAMES` -> `KosmicKrisp` ICD JSON.
   - `MESA_LOADER_DRIVER_OVERRIDE=zink`.
   - `LIBGL_KOPPER_DRI2=1` (when using Kopper).
   - `-Dorg.lwjgl.opengl.libname=<path-to-libGL.dylib>`.
4. Run Experiment `0C` from [docs/PHASE0_BENCHMARK_CHECKLIST.md](../../docs/PHASE0_BENCHMARK_CHECKLIST.md) and capture telemetry via `harness/scripts/run_remote_bench.py`.
