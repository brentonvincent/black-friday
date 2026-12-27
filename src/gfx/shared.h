// C++ view of shaders/shared.h: maps the GLSL type names onto core/math.h types. All of it lives in bf::gpu_t.
#pragma once
#include "core/math.h"
namespace bf { namespace gpu_t {
using uint = u32; using vec2 = bf::vec2; using vec3 = bf::vec3; using vec4 = bf::vec4; using mat4 = bf::mat4;
#include "../../shaders/shared.h"
static_assert(sizeof(GpuInst) == 144 && sizeof(GpuLight) == 96 && sizeof(GpuMaterial) == 112 && sizeof(PushSkin) <= 128 && sizeof(PushCull) <= 128 && sizeof(PushImage) <= 128);
} }
