# Native: Metal Interop Bridge (Phase 2-3)

Reserved for Phase 2 (`v0.2 - v0.3`) and Phase 3 (`v0.4+`) experiments once Phase 1 profiles pinpoint bottlenecks that OpenGL 4.6 alone does not clear.

## Candidate stack (chosen from Phase 1 data)

- Native layer: `C++/Objective-C++` or `Rust` binding `Metal.framework`, `QuartzCore.framework`, and `IOSurface.framework`.
- JVM boundary: Java 21 Foreign Function & Memory API (`java.lang.foreign`) as primary low-overhead option, with JNI as fallback if needed.

## Initial optimization targets

1. `Flywheel/Colorwheel` instancing buffer uploads: cut `GL15C.nglBufferSubData` time (~`35%` of native GL samples on GL 4.1) using `MTLResourceStorageModeShared` unified memory buffers.
2. Surface bridging: test `CAMetalLayer` / `IOSurface` integration with LWJGL/GLFW without extra CPU-GPU copies.
3. Native instancing backend (Phase 3): evaluate a Metal instancing path for Create/Flywheel if GL 4.6 -> Vulkan -> Metal translation overhead stays high.
