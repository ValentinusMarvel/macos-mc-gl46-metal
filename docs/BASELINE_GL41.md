# Baseline: Apple OpenGL 4.1 (Mac mini M4)

Reference testbed specifications, mod stack, shader configuration, and measured Apple OpenGL 4.1 ground-truth numbers. Every Phase 0 experiment (`GLA` and `Mesa Zink + KosmicKrisp`) is evaluated against this baseline.

## 1. Reference testbed

| Component | Specification |
| :--- | :--- |
| Hardware | Mac mini M4 (Apple M4 10-core CPU, 10-core GPU, 16 GB Unified Memory) |
| Operating system | macOS Sequoia `15.8.3` (ARM64) |
| Display | `1920 x 1080 @ 60 Hz` (non-Retina scaling) |
| Java runtime | Azul Zulu `21.0.13.0.3` LTS ARM64 (`zulu-21.jdk`) |
| Required env var | `MallocNanoZone=0` |

## 2. Reference mod stack (dense Create+ factory)

- Game and loader: Minecraft `1.21.1` with NeoForge `21.1.233`.
- Create and rendering:
  - `Create 6.0.10` (`Flywheel 1.0.6` with local client-side bytecode patches for `VirtualRenderWorld` leak, no-op `ItemVaultBlockEntity` tick, and `ContraptionCollider` filtering).
  - `Sodium 0.8.12-beta.1`, `Iris 1.8.14-beta.1`, `Colorwheel 1.3.3`.
  - Shaderpack: `ComplementaryReimagined_r5.10.1.zip` (ships 25 `clrwl_*` files and `shaders/colorwheel.properties` natively without `colorwheel_patcher`).
- Culling and LOD:
  - `EntityCulling 1.10.2` (`tickCulling: false`, `sleepDelay: 25` ms).
  - `DistantHorizons 3.4.1` kept `.disabled` during shader baseline tests to prevent OpenGL 4.1 DSA conflicts.
- Other active performance mods: `Lithium`, `FerriteCore`, `ModernFix` (`dynamic_resources=false`), `MoreCulling`, `Flerovium`, `BadOptimizations`, `Sodium Extra`.

## 3. Baseline shader and client settings

- `ComplementaryReimagined_r5.10.1.zip.txt`:
  - `SHADOW_QUALITY=0`, `shadowDistance=64.0`, `ENTITY_SHADOW=-1`
  - `DETAIL_QUALITY=2`, `CLOUD_QUALITY=1`, `WATER_REFLECT_QUALITY=1`
  - Disabled heavy extras: `SSAO_QUALI_DEFINE=0`, `BLOCK_REFLECT_QUALITY=0`, `LIGHTSHAFT_QUALI_DEFINE=0`, `RAIN_PUDDLES=0`, `COLORED_LIGHTING=0`, `WORLD_SPACE_REFLECTIONS=-1`, `FXAA_DEFINE=-1`, `ANISOTROPIC_FILTER=0`
- `config/iris.properties`: `enableShaders=true`, `maxShadowRenderDistance=4`
- `options.txt`: `enableVsync:false`, `maxFps:50`, `renderDistance:10`, `simulationDistance:6`
- `config/sodium-extra-options.json`: `animation_settings.water=false`, `portal=false`, `sculk_sensor=false` (`lava`, `fire`, and `block_animations` remain `true`)

## 4. Test scene density

Captured inside a dense factory area with the following loaded block entities and entities:

| Type | Count |
| :--- | :--- |
| `ItemVault` | `44,056` |
| `BracketedKinetic` | `1,377` |
| `Belt` | `991` |
| `FluidPipe` | `976` |
| `FluidTank` | `873` |
| `Gearbox` | `695` |
| `Funnel` | `603` |
| `ItemEntity` | `1,025` |

## 5. Measured metrics (10-12 s JFR and `ioreg IOAccelerator`)

| Metric | Baseline Value | Technical Note |
| :--- | :--- | :--- |
| GPU device utilization | `75% - 79%` | Primary FPS ceiling on M4 |
| GPU renderer utilization | `72% - 76%` | 1080p fragment/pixel shader load |
| GPU tiler utilization | `72% - 76%` | Vertex/geometry and shadow pass load |
| GPU system memory in use | `1,474 - 1,604 MB` | Total allocated ~`2,682 - 2,708 MB` |
| Total system CPU | `> 72% idle` | Java uses `92.6% - 158.4%` (~`1 - 1.5` of 10 cores) |
| Host memory and swap | `71%` free, `0.00M` swap | Java RSS `4.9 - 5.8 GB` |
| Thermal (`pmset -g therm`) | `0` warnings | No CPU or GPU throttling |
| G1GC (12 s window) | `0` Full GC | Young GC min `3.21 ms`, avg `7.28 ms`, max `13.10 ms` |
| Flywheel / Colorwheel backend | `colorwheel:instancing` | Fallback from `colorwheel:indirect` due to GL 4.1 |
| OIT and Iris DSA | `Is OIT supported: false` | Iris falls back to `IrisRenderSystem$DSAUnsupported` |
| Top native OpenGL call | `Flywheel -> GL15C.nglBufferSubData` | `13/35-37` samples (~`35%` of native driver time) |
| Second native OpenGL call | `GL11C.nglTexSubImage2D` | `5-8/35-37` samples (remaining block/lava/fire animations) |
| Draw calls (`nglDrawElements`) | `3 - 4` samples | Very low thanks to instancing and Sodium |
| `glfwSwapBuffers` wait | `1 - 2` samples | Minimal VSync or GPU sync stall |
| `EntityCulling` (`sleepDelay: 10`) | `BlockEntity Render` `34 -> 8`, `Entity Render` `28 -> 11` | `Render thread` CPU drops `16%`, FPS stays GPU-limited |
| `ShadowRenderer` (tuned) | `2/172` Java samples (~`1.1%`) | Very light CPU shadow cost |
| `Sable` (`getPlot` / `sable$getChunk`) | `14-23` samples (~`8-11%` Render thread) | Create Aeronautics hook; do not bypass blindly |

## 6. Baseline takeaway

Under Apple OpenGL 4.1 with shaders active, CPU execution is no longer the limiting factor. Experiments must target GPU tiler/renderer utilization, `nglBufferSubData` share, `colorwheel:indirect` and DSA/OIT activation, and real frame pacing.
