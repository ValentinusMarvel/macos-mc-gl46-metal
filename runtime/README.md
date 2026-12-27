# Runtime: OpenGL 4.6 Runners and Safe JVM Wrappers

Launch wrappers hardened for Apple Silicon macOS and build notes for `Mesa Zink + KosmicKrisp` (Experiment `0C` and Phase 1).

## Contents

- [wrappers/java-macos-safe-wrapper.sh.example](wrappers/java-macos-safe-wrapper.sh.example): macOS Sequoia ARM64 JVM wrapper template with `MallocNanoZone=0`, G1GC settings, C2 `dontinline` guards, and commented `Mesa Zink + KosmicKrisp` overrides.
- [zink-kosmickrisp/README.md](zink-kosmickrisp/README.md): build prerequisites and LWJGL/GLFW integration steps for `KosmicKrisp` (Vulkan 1.4) + `Mesa Zink` (OpenGL 4.6).

## Rule

Keep daily launchers untouched until a candidate wrapper passes the 5-minute stability gate on `create-oss-lab`.
