# Experiment Report: `<EXP_ID>` (`<EXP_LABEL>`)

- **Date (UTC):** `YYYY-MM-DD`
- **Lab instance:** `create-oss-lab`
- **Single variable changed:** `<describe the single change compared to 0A>`
- **Driver / mod version and SHA-256:** `<version and checksum>`
- **Hardware:** Mac mini M4 (`10-core CPU / 10-core GPU / 16 GB`), macOS Sequoia `15.8.3`, `1920 x 1080 @ 60 Hz`

## 1. Comparison against Apple OpenGL 4.1 baseline (0A)

| Metric | Baseline 0A (Apple GL 4.1) | Result | Delta / Status |
| :--- | :--- | :--- | :--- |
| Boot and 5 min stability | Stable | `PASS / FAIL` | |
| `GL_VERSION` / `GL_RENDERER` | `4.1` / Apple Metal GL | | |
| Flywheel / Colorwheel backend | `colorwheel:instancing` | | |
| `Is OIT supported` | `false` | | |
| Iris DSA path | `DSAUnsupported` | | |
| Shader compile errors | `0` | | |
| GPU device utilization | `75% - 79%` | | |
| GPU renderer utilization | `72% - 76%` | | |
| GPU tiler utilization | `72% - 76%` | | |
| GPU system memory in use | `1,474 - 1,604 MB` | | |
| `nglBufferSubData` share | `~35%` (`13/35-37`) | | |
| `nglTexSubImage2D` share | `5-8/35-37` | | |
| `nglDrawElements` | `3 - 4` samples | | |
| Avg FPS / frame pacing | `<record from overlay>` | | |
| Memory free / swap | `71%` / `0.00M` | | |
| Thermal warnings | `0` | | |

## 2. Visual and log notes

- `ComplementaryReimagined_r5.10.1.zip` GLSL compile log:
- Visual checks (water, shadows, transparency, moving Create contraptions):
- Errors or crashes (if any):

## 3. Recommendation

- Status: `[GO / ITERATE / NO-GO]`
- Suggested next step:
