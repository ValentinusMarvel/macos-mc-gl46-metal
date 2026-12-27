# Technical Glossary

Short definitions bridging systems/graphics contributors and modded Minecraft contributors.

| Term | Meaning in this repository |
| :--- | :--- |
| Apple OpenGL 4.1 Core Profile | Frozen OpenGL implementation shipped by macOS; lacks OpenGL 4.2 through 4.6 features such as SSBOs, compute shaders, and DSA. |
| APFS Copy-on-Write (`cp -c -R`) | macOS filesystem cloning that duplicates a directory tree instantaneously with zero extra block allocation until files diverge. |
| `Colorwheel` | Compatibility layer connecting `Iris` shaderpacks to `Flywheel` instanced rendering on modern OpenGL profiles without legacy compatibility headers. |
| Direct State Access (DSA) | OpenGL 4.5 API allowing buffer, texture, and framebuffer mutations without changing global bind state. |
| `Flywheel` | Instanced rendering engine used by the Create mod to draw large factories with low draw-call counts. |
| `GLA` | OpenGL Additions for macOS (`rdh`), a drop-in mod targeting NeoForge/Fabric/Forge `1.21.1` to supplement missing OpenGL 4.6 capabilities. |
| `IOAccelerator` | macOS `ioreg` kernel class exposing Apple Silicon GPU device/renderer/tiler utilization and unified memory usage counters. |
| Java 21 FFM (`java.lang.foreign`) | Foreign Function & Memory API in Java 21 for low-overhead native calls to `C`/`C++`/`Rust` and Apple Metal without JNI boilerplate. |
| Java Flight Recorder (JFR) | Low-overhead JVM profiler used here to sample hot Java frames (`jdk.ExecutionSample`) and native GL calls (`jdk.NativeMethodSample`). |
| `KosmicKrisp` | Conformant Vulkan 1.4 driver in upstream Mesa layered natively over Apple Metal for Apple Silicon. |
| `Mesa Zink` | Gallium OpenGL 4.6 driver in upstream Mesa that translates OpenGL calls onto a Vulkan backend. |
| Order-Independent Transparency (OIT) | Rendering technique for translucent geometry that requires modern shader/storage capabilities unavailable on Apple OpenGL 4.1. |
| SSBO | Shader Storage Buffer Object (OpenGL 4.3+), used by indirect rendering and GPU-driven culling pipelines. |
