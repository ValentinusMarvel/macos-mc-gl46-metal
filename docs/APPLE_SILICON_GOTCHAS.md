# Apple Silicon Gotchas (Anti-Regression List)

Eight macOS Sequoia ARM64 and heavy-modpack failure modes already diagnosed and solved on the reference testbed. Keep these mitigations active across Phase 0 through Phase 3 runs.

## 1. Always export `MallocNanoZone=0`
- Symptom: sudden JVM crash (`BRK` trap `0xd4bbd5a1` / `abort()`) inside `find_zone_and_free` in `libsystem_malloc.dylib`.
- Root cause: macOS Sequoia ARM64 nano-zone allocation conflicts with JVM symbol-table node frees and C2 compiler arenas.
- Fix: export `MallocNanoZone=0` before launching Java on macOS.

## 2. Use G1GC, avoid Generational ZGC
- Symptom: `SEGV_ACCERR` crash inside `ZRelocateSmallAllocator` after roughly `95` seconds.
- Root cause: low-level pointer/memory handling in `FerriteCore` and `ModernFix` clashes with `-XX:+UseZGC -XX:+ZGenerational`.
- Fix:
  ```text
  -XX:+UseG1GC -XX:MaxGCPauseMillis=37 -XX:InitiatingHeapOccupancyPercent=30 -XX:G1ReservePercent=15 -XX:+ParallelRefProcEnabled
  ```

## 3. Guard C2 compilation on ARM64
- Symptom: C2 crashes or miscompiles hot methods in large NeoForge modpacks on Apple Silicon.
- Fix: run Azul Zulu 21 LTS ARM64 with:
  ```text
  -XX:ReservedCodeCacheSize=512M -XX:CICompilerCount=2 -XX:LoopMaxUnroll=4
  ```
  Add `dontinline` compile commands for known problematic methods:
  ```text
  -XX:CompileCommand=dontinline,net.minecraft.world.level.block.BlockOcclusionCache::shouldDrawSide
  -XX:CompileCommand=dontinline,net.minecraft.world.item.crafting.CraftingInput::ofPositioned
  -XX:CompileCommand=dontinline,*toomanyrecipeviewers*.*
  -XX:CompileCommand=dontinline,*BeltTunnelInteractionHandler::*
  -XX:CompileCommand=dontinline,*EmiShapedRecipe::setRemainders
  -XX:CompileCommand=dontinline,*RenderHelper::guiRender
  -XX:CompileCommand=dontinline,net.minecraft.client.multiplayer.ClientLevel::doAnimateTick
  ```

## 4. Use `Colorwheel`, not `iris-flywheel-compat`
- Symptom: thousands of `Veil` warnings, broken shader compiles, and `Hall of Mirrors` framebuffer corruption on hot-toggle.
- Root cause: `iris-flywheel-compat 2.4.0` emits `#version 400 compatibility`, which is invalid under macOS OpenGL Core Profile.
- Fix: use `Colorwheel` (`1.3.3`+) with shaderpacks shipping `clrwl_*` files and `shaders/colorwheel.properties` natively (without `colorwheel_patcher`).

## 5. Keep Metal-crash mods disabled
- Symptom: native crash in `IOGPUMetalCommandBufferStorageDealloc`.
- Root cause: off-thread OpenGL/texture races inside `AppleMetalOpenGLRenderer`.
- Fix: keep `AsyncParticles`, `GPUTape`, and `ModernFix mixin.perf.dynamic_resources=true` disabled or removed inside lab instances.

## 6. Bytecode notes on `EntityCulling` and `ImmediatelyFast`
- `EntityCulling 1.10.2` runs CPU async Java raytracing (`CullTask`), not OpenGL occlusion queries. It is safe on macOS `15.8.3` with `tickCulling: false` and `sleepDelay: 25` ms.
- `ImmediatelyFast 1.6.10` detects Apple GPUs and disables `fast_buffer_upload` automatically. Draw calls (`nglDrawElements`) are already low on instanced scenes, so FPS impact is minimal when GPU-bound.

## 7. `DistantHorizons 3.4.1` macOS bug
- Symptom: `NullPointerException` when `enableGenericRendering = true`.
- Root cause: `GlGenericObjectRenderer.init()` returns early on macOS without initializing `shaderProgram`.
- Fix: leave `DistantHorizons` `.disabled` during Phase 0 shader isolation tests.

## 8. Windows PowerShell 5.1 SSH quoting
- Symptom: inline Python or bash passed via `ssh host "python3 -c ..."` breaks during quoting.
- Root cause: PowerShell 5.1 rewrites double quotes before invoking `ssh.exe`.
- Fix: pipe script bytes through `stdin` (`subprocess.run(..., input=script_bytes)` as in `harness/scripts/run_remote_bench.py`, or a single-quoted here-string in PowerShell):
  ```powershell
  @'
  import os
  print(os.uname())
  '@ | ssh -o BatchMode=yes -o ConnectTimeout=5 $env:MAC_SSH_HOST python3 -
  ```
