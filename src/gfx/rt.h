// Black Friday - ray tracing structures, shared by the light baker (bake.cpp) and the ray-traced passes (rt.cpp). Only use these when gpu.rt is true.
#pragma once
#include "gfx/internal.h"
namespace bf {
struct Blas { VkAccelerationStructureKHR h = VK_NULL_HANDLE; VkDeviceAddress addr = 0; u32 tris = 0; };      // the triangles of one level of detail of one mesh; addr 0 = nothing solid in it
struct BlasWant { u32 mesh = 0, lod = 0; };
struct BlasPool { std::vector<Blas> blas; std::vector<Buffer> mem; u64 bytes = 0, tris = 0; f32 seconds = 0; };
// Every submesh is one geometry, so the geometry number of a hit is the number of the submesh inside its LOD. Glass and blended submeshes take part without triangles. Cut-outs (leaves, wire) are not opaque: the shader has to look at their holes.
// Builds, waits and shrinks: load time only. false: no ray tracing on this card, or no memory.
bool blas_build(std::span<const BlasWant> want, BlasPool& out);
void blas_free(BlasPool& p);
VkAccelerationStructureKHR blas_place(const Buffer& mem, u64 at, u64 size, VkDeviceAddress& addr);      // an empty structure in memory of yours, for triangles that are built again and again
struct Tlas { VkAccelerationStructureKHR h = VK_NULL_HANDLE; VkDeviceAddress addr = 0; Buffer mem, scratch; u32 cap = 0; bool fast_build = false; };      // everything that stands in the level at one moment
bool tlas_create(Tlas& t, u32 cap, bool fast_build, const char* name);
void tlas_free(Tlas& t);
void tlas_build(VkCommandBuffer c, Tlas& t, VkDeviceAddress instances, u32 count);       // records the build and lets later shaders wait for it. instances: VkAccelerationStructureInstanceKHR[count]
VkAccelerationStructureInstanceKHR rt_instance(const vec4& r0, const vec4& r1, const vec4& r2, u32 number, u32 mask, VkDeviceAddress blas);
} // namespace bf
