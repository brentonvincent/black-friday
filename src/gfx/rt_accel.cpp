// Acceleration structures: triangles of meshes (BLAS), things in the level (TLAS).
#include "gfx/rt.h"
namespace bf {
static VkAccelerationStructureKHR as_create(const Buffer& mem, u64 at, u64 size, VkAccelerationStructureTypeKHR type, VkDeviceAddress& addr) {
    VkAccelerationStructureCreateInfoKHR ci{VK_STRUCTURE_TYPE_ACCELERATION_STRUCTURE_CREATE_INFO_KHR}; ci.buffer = mem.h; ci.offset = at; ci.size = size; ci.type = type; VkAccelerationStructureKHR h = VK_NULL_HANDLE; VK_CHECK(vk.CreateAccelerationStructureKHR(gpu.dev, &ci, nullptr, &h));
    VkAccelerationStructureDeviceAddressInfoKHR ai{VK_STRUCTURE_TYPE_ACCELERATION_STRUCTURE_DEVICE_ADDRESS_INFO_KHR}; ai.accelerationStructure = h; addr = vk.GetAccelerationStructureDeviceAddressKHR(gpu.dev, &ai); return h;
}
constexpr VkPipelineStageFlags2 S_BUILD = VK_PIPELINE_STAGE_2_ACCELERATION_STRUCTURE_BUILD_BIT_KHR; constexpr VkAccessFlags2 A_READ = VK_ACCESS_2_ACCELERATION_STRUCTURE_READ_BIT_KHR, A_WRITE = VK_ACCESS_2_ACCELERATION_STRUCTURE_WRITE_BIT_KHR;
static u64 up(u64 v, u64 a) { return (v + a - 1) / a * a; }

bool blas_build(std::span<const BlasWant> want, BlasPool& out) {
    if (!gpu.rt) return false;
    const f64 t0 = time_now(); struct Job { std::vector<VkAccelerationStructureGeometryKHR> geo; std::vector<VkAccelerationStructureBuildRangeInfoKHR> range; VkAccelerationStructureBuildGeometryInfoKHR info; u64 size, scratch, at; u32 to; };
    out.blas.assign(want.size(), {}); std::vector<Job> jobs; constexpr VkBuildAccelerationStructureFlagsKHR FLAGS = VK_BUILD_ACCELERATION_STRUCTURE_PREFER_FAST_TRACE_BIT_KHR | VK_BUILD_ACCELERATION_STRUCTURE_ALLOW_COMPACTION_BIT_KHR;
    for (u32 k = 0; k < (u32)want.size(); k++) {
        const MeshRec& m = R.meshes[want[k].mesh]; if (m.lods.empty()) continue;
        const MeshLodRec& l = m.lods[std::min<size_t>(want[k].lod, m.lods.size() - 1)]; Job j{}; j.to = k; std::vector<u32> most; u32 tris = 0;
        for (u32 s = 0; s < l.sub_count; s++) {
            const GpuSub& sub = R.subs[l.first_sub + s]; const u32 f = R.mats[sub.material].gpu.flags, n = f & MF_SEE_THROUGH ? 0u : sub.index_count / 3; VkAccelerationStructureGeometryKHR g{VK_STRUCTURE_TYPE_ACCELERATION_STRUCTURE_GEOMETRY_KHR}; g.geometryType = VK_GEOMETRY_TYPE_TRIANGLES_KHR; g.flags = f & MF_MASK ? 0u : (VkGeometryFlagsKHR)VK_GEOMETRY_OPAQUE_BIT_KHR;
            VkAccelerationStructureGeometryTrianglesDataKHR& t = g.geometry.triangles; t = {VK_STRUCTURE_TYPE_ACCELERATION_STRUCTURE_GEOMETRY_TRIANGLES_DATA_KHR}; t.vertexFormat = VK_FORMAT_R32G32B32_SFLOAT; t.vertexData.deviceAddress = R.pos.addr; t.vertexStride = 12; t.maxVertex = l.first_vertex + l.vertex_count - 1; t.indexType = VK_INDEX_TYPE_UINT32; t.indexData.deviceAddress = R.index.addr;
            j.geo.push_back(g); j.range.push_back({n, sub.first_index * 4u, (u32)sub.vertex_offset, 0}); most.push_back(n); tris += n;
        }
        if (!tris) continue;
        out.blas[k].tris = tris; out.tris += tris; j.info = {VK_STRUCTURE_TYPE_ACCELERATION_STRUCTURE_BUILD_GEOMETRY_INFO_KHR}; j.info.type = VK_ACCELERATION_STRUCTURE_TYPE_BOTTOM_LEVEL_KHR; j.info.flags = FLAGS; j.info.mode = VK_BUILD_ACCELERATION_STRUCTURE_MODE_BUILD_KHR; j.info.geometryCount = (u32)j.geo.size(); j.info.pGeometries = j.geo.data();
        VkAccelerationStructureBuildSizesInfoKHR sz{VK_STRUCTURE_TYPE_ACCELERATION_STRUCTURE_BUILD_SIZES_INFO_KHR}; vk.GetAccelerationStructureBuildSizesKHR(gpu.dev, VK_ACCELERATION_STRUCTURE_BUILD_TYPE_DEVICE_KHR, &j.info, most.data(), &sz); j.size = sz.accelerationStructureSize; j.scratch = sz.buildScratchSize; jobs.push_back(std::move(j));
    }
    for (size_t a = 0; a < jobs.size();) {                  // in portions, so that the memory for the large first versions stays small
        size_t b = a; u64 size = 0, scratch = 0; const u64 al = std::max<u64>(gpu.rt_scratch_align, 256);
        while (b < jobs.size() && b - a < 1024 && (b == a || (size + jobs[b].size < (48u << 20) && scratch + jobs[b].scratch < (48u << 20)))) { jobs[b].at = size; size = up(size + jobs[b].size, 256); scratch = up(scratch + jobs[b].scratch, al); b++; }
        const u32 n = (u32)(b - a); Buffer big = buf_create(size, Mem::Gpu, "ray tracing build"), work = buf_create(scratch, Mem::Gpu, "ray tracing scratch"); std::vector<VkAccelerationStructureKHR> first(n); std::vector<VkAccelerationStructureBuildGeometryInfoKHR> info(n); std::vector<const VkAccelerationStructureBuildRangeInfoKHR*> range(n); u64 at = 0;
        for (u32 k = 0; k < n; k++) { Job& j = jobs[a + k]; VkDeviceAddress unused; first[k] = as_create(big, j.at, j.size, VK_ACCELERATION_STRUCTURE_TYPE_BOTTOM_LEVEL_KHR, unused); info[k] = j.info; info[k].pGeometries = j.geo.data(); info[k].dstAccelerationStructure = first[k]; info[k].scratchData.deviceAddress = work.addr + at; at = up(at + j.scratch, al); range[k] = j.range.data(); }
        VkQueryPoolCreateInfo qc{VK_STRUCTURE_TYPE_QUERY_POOL_CREATE_INFO}; qc.queryType = VK_QUERY_TYPE_ACCELERATION_STRUCTURE_COMPACTED_SIZE_KHR; qc.queryCount = n; VkQueryPool q = VK_NULL_HANDLE; VK_CHECK(vk.CreateQueryPool(gpu.dev, &qc, nullptr, &q)); vk.ResetQueryPool(gpu.dev, q, 0, n);
        gpu_once([&](VkCommandBuffer c) {
            Barriers(c).buffers(VK_PIPELINE_STAGE_2_ALL_COMMANDS_BIT, VK_ACCESS_2_MEMORY_WRITE_BIT, S_BUILD, A_READ | A_WRITE | VK_ACCESS_2_SHADER_READ_BIT); vk.CmdBuildAccelerationStructuresKHR(c, n, info.data(), range.data());
            Barriers(c).buffers(S_BUILD, A_WRITE, S_BUILD, A_READ); vk.CmdWriteAccelerationStructuresPropertiesKHR(c, n, first.data(), VK_QUERY_TYPE_ACCELERATION_STRUCTURE_COMPACTED_SIZE_KHR, q, 0);
        });
        std::vector<u64> small(n); VK_CHECK(vk.GetQueryPoolResults(gpu.dev, q, 0, n, n * 8, small.data(), 8, VK_QUERY_RESULT_64_BIT | VK_QUERY_RESULT_WAIT_BIT)); vk.DestroyQueryPool(gpu.dev, q, nullptr);
        u64 total = 0; std::vector<u64> to(n); for (u32 k = 0; k < n; k++) { to[k] = total; total = up(total + small[k], 256); }
        Buffer keep = buf_create(total, Mem::Gpu, "ray tracing meshes"); for (u32 k = 0; k < n; k++) { Blas& x = out.blas[jobs[a + k].to]; x.h = as_create(keep, to[k], small[k], VK_ACCELERATION_STRUCTURE_TYPE_BOTTOM_LEVEL_KHR, x.addr); }
        gpu_once([&](VkCommandBuffer c) { for (u32 k = 0; k < n; k++) { VkCopyAccelerationStructureInfoKHR ci{VK_STRUCTURE_TYPE_COPY_ACCELERATION_STRUCTURE_INFO_KHR}; ci.src = first[k]; ci.dst = out.blas[jobs[a + k].to].h; ci.mode = VK_COPY_ACCELERATION_STRUCTURE_MODE_COMPACT_KHR; vk.CmdCopyAccelerationStructureKHR(c, &ci); } Barriers(c).buffers(S_BUILD, A_WRITE, S_BUILD | VK_PIPELINE_STAGE_2_ALL_COMMANDS_BIT, A_READ); });
        for (VkAccelerationStructureKHR h : first) vk.DestroyAccelerationStructureKHR(gpu.dev, h, nullptr);
        buf_destroy(big); buf_destroy(work); out.mem.push_back(keep); out.bytes += total; a = b;
    }
    out.seconds = (f32)(time_now() - t0); return true;
}
VkAccelerationStructureKHR blas_place(const Buffer& mem, u64 at, u64 size, VkDeviceAddress& addr) { return as_create(mem, at, size, VK_ACCELERATION_STRUCTURE_TYPE_BOTTOM_LEVEL_KHR, addr); }
void blas_free(BlasPool& p) { for (Blas& b : p.blas) if (b.h) vk.DestroyAccelerationStructureKHR(gpu.dev, b.h, nullptr); for (Buffer& b : p.mem) buf_destroy(b); p = {}; }

static VkAccelerationStructureBuildGeometryInfoKHR tlas_info(const Tlas& t, VkAccelerationStructureGeometryKHR& g, VkDeviceAddress instances) {
    g = {VK_STRUCTURE_TYPE_ACCELERATION_STRUCTURE_GEOMETRY_KHR}; g.geometryType = VK_GEOMETRY_TYPE_INSTANCES_KHR; g.geometry.instances = {VK_STRUCTURE_TYPE_ACCELERATION_STRUCTURE_GEOMETRY_INSTANCES_DATA_KHR}; g.geometry.instances.data.deviceAddress = instances;
    VkAccelerationStructureBuildGeometryInfoKHR i{VK_STRUCTURE_TYPE_ACCELERATION_STRUCTURE_BUILD_GEOMETRY_INFO_KHR}; i.type = VK_ACCELERATION_STRUCTURE_TYPE_TOP_LEVEL_KHR; i.flags = t.fast_build ? VK_BUILD_ACCELERATION_STRUCTURE_PREFER_FAST_BUILD_BIT_KHR : VK_BUILD_ACCELERATION_STRUCTURE_PREFER_FAST_TRACE_BIT_KHR; i.mode = VK_BUILD_ACCELERATION_STRUCTURE_MODE_BUILD_KHR; i.geometryCount = 1; i.pGeometries = &g; return i;
}
bool tlas_create(Tlas& t, u32 cap, bool fast_build, const char* name) {
    if (!gpu.rt || !cap || cap > gpu.rt_max_instances) return false;
    t.cap = cap; t.fast_build = fast_build; VkAccelerationStructureGeometryKHR g; const auto i = tlas_info(t, g, 0); VkAccelerationStructureBuildSizesInfoKHR sz{VK_STRUCTURE_TYPE_ACCELERATION_STRUCTURE_BUILD_SIZES_INFO_KHR}; vk.GetAccelerationStructureBuildSizesKHR(gpu.dev, VK_ACCELERATION_STRUCTURE_BUILD_TYPE_DEVICE_KHR, &i, &cap, &sz);
    t.mem = buf_create(sz.accelerationStructureSize, Mem::Gpu, name); t.scratch = buf_create(sz.buildScratchSize, Mem::Gpu, "ray tracing scratch"); t.h = as_create(t.mem, 0, sz.accelerationStructureSize, VK_ACCELERATION_STRUCTURE_TYPE_TOP_LEVEL_KHR, t.addr); return true;
}
void tlas_free(Tlas& t) { if (t.h) vk.DestroyAccelerationStructureKHR(gpu.dev, t.h, nullptr); buf_destroy(t.mem); buf_destroy(t.scratch); t = {}; }
void tlas_build(VkCommandBuffer c, Tlas& t, VkDeviceAddress instances, u32 count) {
    VkAccelerationStructureGeometryKHR g; auto i = tlas_info(t, g, instances); i.dstAccelerationStructure = t.h; i.scratchData.deviceAddress = t.scratch.addr; VkAccelerationStructureBuildRangeInfoKHR r{std::min(count, t.cap), 0, 0, 0}; const VkAccelerationStructureBuildRangeInfoKHR* rp = &r;
    Barriers(c).buffers(S_BUILD | VK_PIPELINE_STAGE_2_COMPUTE_SHADER_BIT | VK_PIPELINE_STAGE_2_FRAGMENT_SHADER_BIT, A_WRITE, S_BUILD, A_READ | A_WRITE | VK_ACCESS_2_SHADER_READ_BIT);      // the last frame may still look at it, and the builder used the same scratch memory
    vk.CmdBuildAccelerationStructuresKHR(c, 1, &i, &rp); Barriers(c).buffers(S_BUILD, A_WRITE, VK_PIPELINE_STAGE_2_COMPUTE_SHADER_BIT | VK_PIPELINE_STAGE_2_FRAGMENT_SHADER_BIT, A_READ);
}
VkAccelerationStructureInstanceKHR rt_instance(const vec4& r0, const vec4& r1, const vec4& r2, u32 number, u32 mask, VkDeviceAddress blas) {
    VkAccelerationStructureInstanceKHR i{}; const vec4* r[3] = {&r0, &r1, &r2}; for (int k = 0; k < 3; k++) { i.transform.matrix[k][0] = r[k]->x; i.transform.matrix[k][1] = r[k]->y; i.transform.matrix[k][2] = r[k]->z; i.transform.matrix[k][3] = r[k]->w; }
    i.instanceCustomIndex = number & 0xffffff; i.mask = mask & 255; i.accelerationStructureReference = blas; return i;      // no flag for the winding: Vulkan judges it in left-handed coordinates, so our counter-clockwise triangles already are the front (tested), and before the thing is placed, so mirrored ones are right too
}
} // namespace bf
