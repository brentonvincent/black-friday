// Memory, buffers, images, bindless slots, barriers.
#include "gfx/vk.h"
#include "gfx/shared.h"
#include <algorithm>
#include <map>
namespace bf {

// ---- allocator ----------------------------------------------------------------------------------------------------------
// One vkAllocateMemory per block, pieces handed out best-fit. Images and buffers live in different blocks, so bufferImageGranularity never matters.
struct Range { u64 off, size; };
struct Block { VkDeviceMemory mem = VK_NULL_HANDLE; u64 size = 0, used = 0; u8* map = nullptr; u32 type = 0; bool image = false, dedicated = false; std::vector<Range> free; };
static std::vector<Block> g_blocks;
static u64 g_spilled = 0;                                   // wanted on the card, but lives in system memory
struct Held { std::string name; u64 size; bool card; };
static std::map<std::pair<i32, u64>, Held> g_held;          // what lies where, for gfx_memory_list()

static i32 find_type(u32 bits, VkMemoryPropertyFlags need, VkMemoryPropertyFlags avoid) {
    for (int pass = 0; pass < 2; pass++) for (u32 i = 0; i < gpu.mem.memoryTypeCount; i++) {
        VkMemoryPropertyFlags f = gpu.mem.memoryTypes[i].propertyFlags; if ((bits >> i & 1) && (f & need) == need && (pass || !(f & avoid))) return (i32)i;
    }
    return -1;
}
static i32 pick_type(u32 bits, Mem m, u64 size) {
    constexpr VkMemoryPropertyFlags L = VK_MEMORY_PROPERTY_DEVICE_LOCAL_BIT, H = VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT | VK_MEMORY_PROPERTY_HOST_COHERENT_BIT, C = VK_MEMORY_PROPERTY_HOST_CACHED_BIT;
    i32 t = -1;
    if (m == Mem::Gpu) { t = find_type(bits, L, VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT); return t >= 0 ? t : find_type(bits, 0, 0); }
    if (m == Mem::Readback) { t = find_type(bits, H | C, 0); return t >= 0 ? t : find_type(bits, H, 0); }
    if (size <= (64u << 20) && gpu.rebar_bytes >= (200u << 20)) t = find_type(bits, L | H, 0);   // small per-frame data straight into video memory; the window is only 256 MB on some laptops
    return t >= 0 ? t : find_type(bits, H, L);
}
static bool on_card(u32 type) { return gpu.mem.memoryTypes[type].propertyFlags & VK_MEMORY_PROPERTY_DEVICE_LOCAL_BIT; }
static u64 own_use() { u64 n = 0; for (const Block& b : g_blocks) if (b.mem && on_card(b.type)) n += b.size; return n; }
static i32 new_block(u64 size, u32 type, bool image, const VkMemoryDedicatedAllocateInfo* ded) {
    if (gpu.vram_limit && on_card(type) && own_use() + size > gpu.vram_limit) return -1;
    VkMemoryAllocateFlagsInfo fl{VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_FLAGS_INFO}; fl.flags = VK_MEMORY_ALLOCATE_DEVICE_ADDRESS_BIT; VkMemoryDedicatedAllocateInfo dd{};
    VkMemoryAllocateInfo ai{VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO}; ai.allocationSize = size; ai.memoryTypeIndex = type; if (!image) ai.pNext = &fl; if (ded) { dd = *ded; dd.pNext = ai.pNext; ai.pNext = &dd; }
    Block b; VkResult r = vk.AllocateMemory(gpu.dev, &ai, nullptr, &b.mem); if (r != VK_SUCCESS) return -1;
    b.size = size; b.type = type; b.image = image; b.dedicated = ded != nullptr; b.free.push_back({0, size});
    if (gpu.mem.memoryTypes[type].propertyFlags & VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT) VK_CHECK(vk.MapMemory(gpu.dev, b.mem, 0, VK_WHOLE_SIZE, 0, (void**)&b.map));
    for (size_t i = 0; i < g_blocks.size(); i++) if (!g_blocks[i].mem) { g_blocks[i] = std::move(b); return (i32)i; }
    g_blocks.push_back(std::move(b)); return (i32)g_blocks.size() - 1;
}
static bool take(i32 bi, u64 size, u64 align, Alloc& out) {
    Block& b = g_blocks[(size_t)bi]; i32 best = -1; u64 best_waste = ~0ull;
    for (size_t i = 0; i < b.free.size(); i++) { u64 o = (b.free[i].off + align - 1) & ~(align - 1), end = b.free[i].off + b.free[i].size; if (o + size <= end && b.free[i].size - size < best_waste) { best = (i32)i; best_waste = b.free[i].size - size; } }
    if (best < 0) return false;
    Range r = b.free[(size_t)best]; u64 o = (r.off + align - 1) & ~(align - 1); b.free.erase(b.free.begin() + best);
    if (o + size < r.off + r.size) b.free.insert(b.free.begin() + best, {o + size, r.off + r.size - o - size});
    if (o > r.off) b.free.insert(b.free.begin() + best, {r.off, o - r.off});
    b.used += size; out = {b.mem, o, size, bi, b.map ? b.map + o : nullptr}; return true;
}
static bool alloc_from(u32 type, const VkMemoryRequirements& rq, bool image, const VkMemoryDedicatedAllocateInfo* ded, Alloc& a) {      // a piece of a shared block, or a block of its own
    // What is small shares blocks. What is large gets one of exactly its size: in shared blocks of 64 MB every kind of memory left its last ones half empty, together 177 MB.
    const u64 heap = gpu.mem.memoryHeaps[gpu.mem.memoryTypes[type].heapIndex].size, block = heap >= (3ull << 30) ? 32ull << 20 : 16ull << 20;
    if (!ded && rq.size <= 8ull << 20) {
        for (size_t i = 0; i < g_blocks.size(); i++) if (g_blocks[i].mem && g_blocks[i].type == type && g_blocks[i].image == image && !g_blocks[i].dedicated && take((i32)i, rq.size, rq.alignment, a)) return true;
        i32 b = new_block(block, type, image, nullptr); if (b >= 0 && take(b, rq.size, rq.alignment, a)) return true;
    }
    i32 b = new_block(rq.size, type, image, ded); if (b < 0) return false;
    g_blocks[(size_t)b].dedicated = true; return take(b, rq.size, rq.alignment, a);
}
static Alloc mem_alloc(const VkMemoryRequirements& rq, Mem m, bool image, const VkMemoryDedicatedAllocateInfo* ded) {
    Alloc a; i32 type = pick_type(rq.memoryTypeBits, m, rq.size); if (type < 0) fatal("no usable graphics memory type");
    if (alloc_from((u32)type, rq, image, ded, a)) return a;
    // No room. Things the CPU writes simply go to normal memory. Things for the card may live there, too, if it allows that: slow, but better than ending the game.
    i32 other = m == Mem::Readback ? -1 : find_type(rq.memoryTypeBits, m == Mem::Upload ? VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT | VK_MEMORY_PROPERTY_HOST_COHERENT_BIT : 0, VK_MEMORY_PROPERTY_DEVICE_LOCAL_BIT); u64 used, budget; gpu_memory_stats(used, budget);
    if (other >= 0 && !on_card((u32)other) && alloc_from((u32)other, rq, image, ded, a)) {
        a.spilled = m == Mem::Gpu; if (a.spilled) g_spilled += a.size;
        static bool told = false; if (a.spilled && !told) { told = true; LOGW("video memory is full (%llu of %llu MB in use): parts of the picture move to system memory, which is slow. Close other programs or lower the texture setting.", (unsigned long long)(used >> 20), (unsigned long long)(budget >> 20)); }
        return a;
    }
    fatal("Not enough video memory: %llu MB more needed, %llu of %llu MB in use. Close other programs or lower the texture setting.", (unsigned long long)(rq.size >> 20), (unsigned long long)(used >> 20), (unsigned long long)(budget >> 20));
}
static void hold(const Alloc& a, const char* name) { if (a.block >= 0) g_held[{a.block, a.off}] = {name && *name ? name : "without a name", a.size, on_card(g_blocks[(size_t)a.block].type)}; }
static void mem_free(Alloc& a) {
    if (a.block < 0) return;
    g_held.erase({a.block, a.off});
    if (a.spilled) g_spilled -= a.size;
    Block& b = g_blocks[(size_t)a.block]; b.used -= a.size; size_t i = 0; while (i < b.free.size() && b.free[i].off < a.off) i++;
    b.free.insert(b.free.begin() + (long)i, {a.off, a.size});
    if (i + 1 < b.free.size() && b.free[i].off + b.free[i].size == b.free[i + 1].off) { b.free[i].size += b.free[i + 1].size; b.free.erase(b.free.begin() + (long)i + 1); }
    if (i > 0 && b.free[i - 1].off + b.free[i - 1].size == b.free[i].off) { b.free[i - 1].size += b.free[i].size; b.free.erase(b.free.begin() + (long)i); }
    if (b.used == 0) { vk.FreeMemory(gpu.dev, b.mem, nullptr); b = {}; }
    a = {};
}
void gpu_memory_stats(u64& used, u64& budget) {
    used = budget = 0; VkPhysicalDeviceMemoryBudgetPropertiesEXT mb{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_MEMORY_BUDGET_PROPERTIES_EXT}; VkPhysicalDeviceMemoryProperties2 mp{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_MEMORY_PROPERTIES_2, gpu.mem_budget ? &mb : nullptr};
    vk.GetPhysicalDeviceMemoryProperties2(gpu.phys, &mp);
    for (u32 i = 0; i < mp.memoryProperties.memoryHeapCount; i++) if (mp.memoryProperties.memoryHeaps[i].flags & VK_MEMORY_HEAP_DEVICE_LOCAL_BIT) {
        if (gpu.mem_budget) { used += mb.heapUsage[i]; budget += mb.heapBudget[i]; } else budget += mp.memoryProperties.memoryHeaps[i].size;
    }
    if (!gpu.mem_budget) used = own_use();
    if (gpu.vram_limit) { used = own_use(); budget = gpu.vram_limit; }
}
u64 gpu_memory_gaps() { u64 n = 0; for (const Block& b : g_blocks) if (b.mem && on_card(b.type)) n += b.size - b.used; return n; }
u64 gpu_memory_spilled() { return g_spilled; }
std::string gfx_memory_list(size_t lines) {
    std::map<std::string, std::pair<u64, u32>> sum; u64 all = 0; for (const auto& [at, h] : g_held) if (h.card) { auto& s = sum[h.name]; s.first += h.size; s.second++; all += h.size; }
    std::vector<std::pair<std::string, std::pair<u64, u32>>> v(sum.begin(), sum.end()); std::sort(v.begin(), v.end(), [](const auto& a, const auto& b) { return a.second.first > b.second.first; });
    std::string o = strf("video memory: %.1f MB in %zu pieces, %.1f MB free in our own blocks, %.1f MB in system memory\n", (f64)all / 1048576.0, g_held.size(), (f64)gpu_memory_gaps() / 1048576.0, (f64)g_spilled / 1048576.0);
    for (size_t i = 0; i < v.size() && (!lines || i < lines); i++) o += strf("%9.3f MB %4u x %s\n", (f64)v[i].second.first / 1048576.0, v[i].second.second, v[i].first.c_str());
    return o;
}

// ---- buffers --------------------------------------------------------------------------------------------------------------
Buffer buf_create(u64 size, Mem mem, const char* name) {
    Buffer b; b.size = std::max<u64>(size, 16); VkBufferCreateInfo ci{VK_STRUCTURE_TYPE_BUFFER_CREATE_INFO}; ci.size = b.size;
    ci.usage = VK_BUFFER_USAGE_STORAGE_BUFFER_BIT | VK_BUFFER_USAGE_TRANSFER_SRC_BIT | VK_BUFFER_USAGE_TRANSFER_DST_BIT | VK_BUFFER_USAGE_SHADER_DEVICE_ADDRESS_BIT | VK_BUFFER_USAGE_INDEX_BUFFER_BIT | VK_BUFFER_USAGE_INDIRECT_BUFFER_BIT | (mem == Mem::Upload ? (VkBufferUsageFlags)VK_BUFFER_USAGE_UNIFORM_BUFFER_BIT : 0u);
    if (gpu.rt) ci.usage |= VK_BUFFER_USAGE_ACCELERATION_STRUCTURE_BUILD_INPUT_READ_ONLY_BIT_KHR | VK_BUFFER_USAGE_ACCELERATION_STRUCTURE_STORAGE_BIT_KHR;
    VK_CHECK(vk.CreateBuffer(gpu.dev, &ci, nullptr, &b.h)); VkMemoryRequirements rq; vk.GetBufferMemoryRequirements(gpu.dev, b.h, &rq);
    if (gpu.rt) rq.alignment = std::max<u64>(rq.alignment, std::max<u64>(256, gpu.rt_scratch_align));      // so any buffer can hold acceleration structures or scratch space
    b.a = mem_alloc(rq, mem, false, nullptr); hold(b.a, name); VK_CHECK(vk.BindBufferMemory(gpu.dev, b.h, b.a.mem, b.a.off)); b.map = b.a.map;
    VkBufferDeviceAddressInfo ai{VK_STRUCTURE_TYPE_BUFFER_DEVICE_ADDRESS_INFO}; ai.buffer = b.h; b.addr = vk.GetBufferDeviceAddress(gpu.dev, &ai); vk_name(VK_OBJECT_TYPE_BUFFER, b.h, name); return b;
}
void buf_destroy(Buffer& b) { if (b.h) vk.DestroyBuffer(gpu.dev, b.h, nullptr); mem_free(b.a); b = {}; }

// ---- images ---------------------------------------------------------------------------------------------------------------
static VkImageAspectFlags aspect_of(VkFormat f) { return f == VK_FORMAT_D32_SFLOAT || f == VK_FORMAT_D16_UNORM ? VK_IMAGE_ASPECT_DEPTH_BIT : VK_IMAGE_ASPECT_COLOR_BIT; }
VkImageView view_create(VkImage h, VkFormat f, VkImageViewType t, VkImageAspectFlags a, u32 mip, u32 mips, u32 layer, u32 layers) {
    VkImageViewCreateInfo ci{VK_STRUCTURE_TYPE_IMAGE_VIEW_CREATE_INFO}; ci.image = h; ci.viewType = t; ci.format = f; ci.subresourceRange = {a, mip, mips, layer, layers}; VkImageView v = VK_NULL_HANDLE; VK_CHECK(vk.CreateImageView(gpu.dev, &ci, nullptr, &v)); return v;
}
Image img_create(const ImageDesc& d) {
    Image i; i.fmt = d.fmt; i.w = std::max(1u, d.w); i.h_ = std::max(1u, d.h); i.d = d.d; i.mips = d.mips; i.layers = d.layers; i.aspect = aspect_of(d.fmt); i.name = d.name;
    VkImageCreateInfo ci{VK_STRUCTURE_TYPE_IMAGE_CREATE_INFO}; ci.imageType = d.d > 1 ? VK_IMAGE_TYPE_3D : VK_IMAGE_TYPE_2D; ci.format = d.fmt; ci.extent = {i.w, i.h_, d.d}; ci.mipLevels = d.mips; ci.arrayLayers = d.layers; ci.samples = VK_SAMPLE_COUNT_1_BIT;
    ci.usage = d.usage | VK_IMAGE_USAGE_SAMPLED_BIT; ci.flags = d.cube ? VK_IMAGE_CREATE_CUBE_COMPATIBLE_BIT : 0;
    VkFormat list[2] = {d.fmt, d.view_fmt}; VkImageFormatListCreateInfo fl{VK_STRUCTURE_TYPE_IMAGE_FORMAT_LIST_CREATE_INFO}; fl.viewFormatCount = 2; fl.pViewFormats = list; if (d.view_fmt) { ci.flags |= VK_IMAGE_CREATE_MUTABLE_FORMAT_BIT; ci.pNext = &fl; }
    VK_CHECK(vk.CreateImage(gpu.dev, &ci, nullptr, &i.h));
    VkMemoryDedicatedRequirements dr{VK_STRUCTURE_TYPE_MEMORY_DEDICATED_REQUIREMENTS}; VkMemoryRequirements2 rq{VK_STRUCTURE_TYPE_MEMORY_REQUIREMENTS_2, &dr}; VkImageMemoryRequirementsInfo2 ri{VK_STRUCTURE_TYPE_IMAGE_MEMORY_REQUIREMENTS_INFO_2}; ri.image = i.h; vk.GetImageMemoryRequirements2(gpu.dev, &ri, &rq);
    VkMemoryDedicatedAllocateInfo di{VK_STRUCTURE_TYPE_MEMORY_DEDICATED_ALLOCATE_INFO}; di.image = i.h; bool ded = dr.requiresDedicatedAllocation || (dr.prefersDedicatedAllocation && rq.memoryRequirements.size >= (4u << 20));
    i.a = mem_alloc(rq.memoryRequirements, Mem::Gpu, true, ded ? &di : nullptr); hold(i.a, d.name); VK_CHECK(vk.BindImageMemory(gpu.dev, i.h, i.a.mem, i.a.off));
    VkImageViewType t = d.cube ? VK_IMAGE_VIEW_TYPE_CUBE : d.d > 1 ? VK_IMAGE_VIEW_TYPE_3D : (d.array_view || d.layers > 1) ? VK_IMAGE_VIEW_TYPE_2D_ARRAY : VK_IMAGE_VIEW_TYPE_2D;
    i.view = view_create(i.h, d.fmt, t, i.aspect, 0, d.mips, 0, d.layers); vk_name(VK_OBJECT_TYPE_IMAGE, i.h, d.name); vk_name(VK_OBJECT_TYPE_IMAGE_VIEW, i.view, d.name);
    i.tex = bind_texture(i.view, i.aspect == VK_IMAGE_ASPECT_DEPTH_BIT ? VK_IMAGE_LAYOUT_DEPTH_READ_ONLY_OPTIMAL : VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL);
    bool storage = d.usage & VK_IMAGE_USAGE_STORAGE_BIT; VkImageViewType mt = d.d > 1 ? VK_IMAGE_VIEW_TYPE_3D : d.layers > 1 || d.array_view ? VK_IMAGE_VIEW_TYPE_2D_ARRAY : VK_IMAGE_VIEW_TYPE_2D;
    if (storage || d.per_mip) for (u32 m = 0; m < (d.per_mip ? d.mips : 1u); m++) {
        VkImageView v = view_create(i.h, d.fmt, mt, i.aspect, m, 1, 0, d.layers); i.mip_views.push_back(v);
        if (storage) i.mip_img.push_back(bind_storage(v));
        if (d.per_mip) i.mip_tex.push_back(bind_texture(v, VK_IMAGE_LAYOUT_GENERAL));   // chains are built in GENERAL layout: read one mip while writing the next
    }
    if (storage) i.img = i.mip_img[0];
    return i;
}
void img_destroy(Image& i) {
    if (!i.h) return;
    unbind_texture(i.tex); for (u32 x : i.mip_img) unbind_storage(x); for (u32 x : i.mip_tex) unbind_texture(x); for (VkImageView v : i.mip_views) vk.DestroyImageView(gpu.dev, v, nullptr);
    if (i.view) vk.DestroyImageView(gpu.dev, i.view, nullptr);
    if (i.a.block >= 0) { vk.DestroyImage(gpu.dev, i.h, nullptr); mem_free(i.a); }      // swapchain images own no memory
    i = {};
}

// ---- barriers --------------------------------------------------------------------------------------------------------------
Barriers& Barriers::add(Image& i, const Use& to, bool discard) {
    if (!i.h) { static int said = 0; if (said++ < 5) LOGE("a picture that was never made is used here (layout %d): a pass runs without its targets", (int)to.layout); return *this; }        // the driver crashes when it is handed one
    if (!discard && i.state.layout == to.layout && !i.state.write && !to.write) { i.state.stage |= to.stage; i.state.access |= to.access; return *this; }   // read after read: remember every reader for the next write
    if (n == 24) flush();
    VkImageMemoryBarrier2& b = img[n++]; b = {VK_STRUCTURE_TYPE_IMAGE_MEMORY_BARRIER_2}; b.srcStageMask = i.state.stage; b.srcAccessMask = i.state.write ? i.state.access : 0; b.dstStageMask = to.stage; b.dstAccessMask = to.access;
    b.oldLayout = discard ? VK_IMAGE_LAYOUT_UNDEFINED : i.state.layout; b.newLayout = to.layout; b.srcQueueFamilyIndex = b.dstQueueFamilyIndex = VK_QUEUE_FAMILY_IGNORED; b.image = i.h; b.subresourceRange = {i.aspect, 0, VK_REMAINING_MIP_LEVELS, 0, VK_REMAINING_ARRAY_LAYERS};
    i.state = to; return *this;
}
Barriers& Barriers::buffers(VkPipelineStageFlags2 src, VkAccessFlags2 sa, VkPipelineStageFlags2 dst, VkAccessFlags2 da) { mem.srcStageMask |= src; mem.srcAccessMask |= sa; mem.dstStageMask |= dst; mem.dstAccessMask |= da; has_mem = true; return *this; }
void Barriers::flush() {
    if (!n && !has_mem) return;
    VkDependencyInfo d{VK_STRUCTURE_TYPE_DEPENDENCY_INFO}; d.imageMemoryBarrierCount = n; d.pImageMemoryBarriers = img; d.memoryBarrierCount = has_mem ? 1 : 0; d.pMemoryBarriers = &mem; vk.CmdPipelineBarrier2(cmd, &d);
    n = 0; has_mem = false; mem = {VK_STRUCTURE_TYPE_MEMORY_BARRIER_2};
}

// ---- bindless --------------------------------------------------------------------------------------------------------------
VkPipelineLayout g_layout = VK_NULL_HANDLE; VkDescriptorSet g_bindless = VK_NULL_HANDLE;
static VkDescriptorSetLayout g_set_layout = VK_NULL_HANDLE, g_frame_layout = VK_NULL_HANDLE; static VkDescriptorPool g_pool = VK_NULL_HANDLE, g_frame_pool = VK_NULL_HANDLE; static VkSampler g_samplers[SMP_COUNT];
struct Slots { std::vector<u32> free; u32 next = 0; u32 take(u32 cap) { if (!free.empty()) { u32 i = free.back(); free.pop_back(); return i; } if (next >= cap) return ~0u; return next++; } };
static Slots g_tex_slots, g_img_slots;

static void write_desc(u32 binding, u32 i, VkDescriptorType t, VkImageView v, VkImageLayout l, VkSampler s) {
    VkDescriptorImageInfo ii{s, v, l}; VkWriteDescriptorSet w{VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET}; w.dstSet = g_bindless; w.dstBinding = binding; w.dstArrayElement = i; w.descriptorCount = 1; w.descriptorType = t; w.pImageInfo = &ii; vk.UpdateDescriptorSets(gpu.dev, 1, &w, 0, nullptr);
}
void rebind_texture(u32 i, VkImageView v, VkImageLayout l) { write_desc(BIND_TEXTURES, i, VK_DESCRIPTOR_TYPE_SAMPLED_IMAGE, v, l, VK_NULL_HANDLE); }
u32 bind_texture(VkImageView v, VkImageLayout l) { u32 i = g_tex_slots.take(MAX_TEXTURES); if (i == ~0u) { LOGE("out of texture slots"); return 0; } rebind_texture(i, v, l); return i; }
u32 bind_storage(VkImageView v) { u32 i = g_img_slots.take(MAX_STORAGE); if (i == ~0u) { LOGE("out of storage image slots"); return 0; } write_desc(BIND_STORAGE, i, VK_DESCRIPTOR_TYPE_STORAGE_IMAGE, v, VK_IMAGE_LAYOUT_GENERAL, VK_NULL_HANDLE); return i; }
void unbind_texture(u32 i) { if (i) g_tex_slots.free.push_back(i); }
void unbind_storage(u32 i) { g_img_slots.free.push_back(i); }

void samplers_create(f32 aniso) {                           // called again when the texture quality changes (device idle)
    for (auto& s : g_samplers) if (s) { vk.DestroySampler(gpu.dev, s, nullptr); s = VK_NULL_HANDLE; }
    for (u32 i = 0; i < SMP_COUNT; i++) {
        VkSamplerCreateInfo c{VK_STRUCTURE_TYPE_SAMPLER_CREATE_INFO}; c.magFilter = c.minFilter = VK_FILTER_LINEAR; c.mipmapMode = VK_SAMPLER_MIPMAP_MODE_LINEAR; c.addressModeU = c.addressModeV = c.addressModeW = VK_SAMPLER_ADDRESS_MODE_CLAMP_TO_EDGE; c.maxLod = VK_LOD_CLAMP_NONE;
        VkSamplerReductionModeCreateInfo rm{VK_STRUCTURE_TYPE_SAMPLER_REDUCTION_MODE_CREATE_INFO};
        if (i == SMP_REPEAT || i == SMP_REPEAT_LINEAR) c.addressModeU = c.addressModeV = c.addressModeW = VK_SAMPLER_ADDRESS_MODE_REPEAT;
        if (i == SMP_REPEAT || i == SMP_CLAMP_ANISO) { c.anisotropyEnable = VK_TRUE; c.maxAnisotropy = std::min(aniso, gpu.props.limits.maxSamplerAnisotropy); }
        if (i == SMP_POINT) { c.magFilter = c.minFilter = VK_FILTER_NEAREST; c.mipmapMode = VK_SAMPLER_MIPMAP_MODE_NEAREST; }
        if (i == SMP_SHADOW) { c.compareEnable = VK_TRUE; c.compareOp = VK_COMPARE_OP_GREATER_OR_EQUAL; c.mipmapMode = VK_SAMPLER_MIPMAP_MODE_NEAREST; c.addressModeU = c.addressModeV = c.addressModeW = VK_SAMPLER_ADDRESS_MODE_CLAMP_TO_BORDER; c.borderColor = VK_BORDER_COLOR_FLOAT_OPAQUE_BLACK; }   // reversed Z: outside the map counts as lit
        if (i == SMP_MIN || i == SMP_MAX) { rm.reductionMode = i == SMP_MIN ? VK_SAMPLER_REDUCTION_MODE_MIN : VK_SAMPLER_REDUCTION_MODE_MAX; c.pNext = &rm; c.mipmapMode = VK_SAMPLER_MIPMAP_MODE_NEAREST; }
        if (i == SMP_BORDER) { c.addressModeU = c.addressModeV = c.addressModeW = VK_SAMPLER_ADDRESS_MODE_CLAMP_TO_BORDER; c.borderColor = VK_BORDER_COLOR_FLOAT_TRANSPARENT_BLACK; }
        VK_CHECK(vk.CreateSampler(gpu.dev, &c, nullptr, &g_samplers[i])); write_desc(BIND_SAMPLERS, i, VK_DESCRIPTOR_TYPE_SAMPLER, VK_NULL_HANDLE, VK_IMAGE_LAYOUT_UNDEFINED, g_samplers[i]);
    }
}
bool bindless_init() {
    VkDescriptorSetLayoutBinding b[3] = {{BIND_TEXTURES, VK_DESCRIPTOR_TYPE_SAMPLED_IMAGE, MAX_TEXTURES, VK_SHADER_STAGE_ALL, nullptr}, {BIND_SAMPLERS, VK_DESCRIPTOR_TYPE_SAMPLER, SMP_COUNT, VK_SHADER_STAGE_ALL, nullptr}, {BIND_STORAGE, VK_DESCRIPTOR_TYPE_STORAGE_IMAGE, MAX_STORAGE, VK_SHADER_STAGE_ALL, nullptr}};
    constexpr VkDescriptorBindingFlags PB = VK_DESCRIPTOR_BINDING_PARTIALLY_BOUND_BIT, UAB = VK_DESCRIPTOR_BINDING_UPDATE_AFTER_BIND_BIT | VK_DESCRIPTOR_BINDING_UPDATE_UNUSED_WHILE_PENDING_BIT; VkDescriptorBindingFlags fl[3] = {PB | UAB, PB | UAB, PB | UAB};
    VkDescriptorSetLayoutBindingFlagsCreateInfo bf{VK_STRUCTURE_TYPE_DESCRIPTOR_SET_LAYOUT_BINDING_FLAGS_CREATE_INFO}; bf.bindingCount = 3; bf.pBindingFlags = fl;
    VkDescriptorSetLayoutCreateInfo lc{VK_STRUCTURE_TYPE_DESCRIPTOR_SET_LAYOUT_CREATE_INFO, &bf}; lc.flags = VK_DESCRIPTOR_SET_LAYOUT_CREATE_UPDATE_AFTER_BIND_POOL_BIT; lc.bindingCount = 3; lc.pBindings = b; VK_CHECK(vk.CreateDescriptorSetLayout(gpu.dev, &lc, nullptr, &g_set_layout));
    VkDescriptorPoolSize ps[3] = {{VK_DESCRIPTOR_TYPE_SAMPLED_IMAGE, MAX_TEXTURES}, {VK_DESCRIPTOR_TYPE_SAMPLER, SMP_COUNT}, {VK_DESCRIPTOR_TYPE_STORAGE_IMAGE, MAX_STORAGE}};
    VkDescriptorPoolCreateInfo pc{VK_STRUCTURE_TYPE_DESCRIPTOR_POOL_CREATE_INFO}; pc.flags = VK_DESCRIPTOR_POOL_CREATE_UPDATE_AFTER_BIND_BIT; pc.maxSets = 1; pc.poolSizeCount = 3; pc.pPoolSizes = ps; VK_CHECK(vk.CreateDescriptorPool(gpu.dev, &pc, nullptr, &g_pool));
    VkDescriptorSetAllocateInfo ai{VK_STRUCTURE_TYPE_DESCRIPTOR_SET_ALLOCATE_INFO}; ai.descriptorPool = g_pool; ai.descriptorSetCount = 1; ai.pSetLayouts = &g_set_layout; VK_CHECK(vk.AllocateDescriptorSets(gpu.dev, &ai, &g_bindless));
    // Set 1: the numbers of the frame (struct Globals) as a constant block. NVIDIA cards read constants without going through memory, a pointer costs a real fetch for every use.
    VkDescriptorSetLayoutBinding fb{0, VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER_DYNAMIC, 1, VK_SHADER_STAGE_ALL, nullptr}; VkDescriptorSetLayoutCreateInfo fl2{VK_STRUCTURE_TYPE_DESCRIPTOR_SET_LAYOUT_CREATE_INFO}; fl2.bindingCount = 1; fl2.pBindings = &fb; VK_CHECK(vk.CreateDescriptorSetLayout(gpu.dev, &fl2, nullptr, &g_frame_layout));
    VkDescriptorPoolSize fs{VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER_DYNAMIC, FRAMES}; VkDescriptorPoolCreateInfo fp{VK_STRUCTURE_TYPE_DESCRIPTOR_POOL_CREATE_INFO}; fp.maxSets = FRAMES; fp.poolSizeCount = 1; fp.pPoolSizes = &fs; VK_CHECK(vk.CreateDescriptorPool(gpu.dev, &fp, nullptr, &g_frame_pool));
    VkDescriptorSetLayout both[2] = {g_set_layout, g_frame_layout}; VkPushConstantRange pr{VK_SHADER_STAGE_ALL, 0, 128}; VkPipelineLayoutCreateInfo plc{VK_STRUCTURE_TYPE_PIPELINE_LAYOUT_CREATE_INFO}; plc.setLayoutCount = 2; plc.pSetLayouts = both; plc.pushConstantRangeCount = 1; plc.pPushConstantRanges = &pr; VK_CHECK(vk.CreatePipelineLayout(gpu.dev, &plc, nullptr, &g_layout));
    return g_layout && g_bindless;
}
void bind_frame(VkCommandBuffer c, Frame& f, const FrameMem& globals, u64 size) {
    if (!f.set) {
        VkDescriptorSetAllocateInfo ai{VK_STRUCTURE_TYPE_DESCRIPTOR_SET_ALLOCATE_INFO}; ai.descriptorPool = g_frame_pool; ai.descriptorSetCount = 1; ai.pSetLayouts = &g_frame_layout; VK_CHECK(vk.AllocateDescriptorSets(gpu.dev, &ai, &f.set));
        VkDescriptorBufferInfo bi{f.ring.h, 0, size}; VkWriteDescriptorSet w{VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET}; w.dstSet = f.set; w.descriptorCount = 1; w.descriptorType = VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER_DYNAMIC; w.pBufferInfo = &bi; vk.UpdateDescriptorSets(gpu.dev, 1, &w, 0, nullptr);
    }
    VkDescriptorSet s[2] = {g_bindless, f.set}; u32 off = (u32)globals.off; for (VkPipelineBindPoint p : {VK_PIPELINE_BIND_POINT_GRAPHICS, VK_PIPELINE_BIND_POINT_COMPUTE}) vk.CmdBindDescriptorSets(c, p, g_layout, 0, 2, s, 1, &off);
}
void bindless_shutdown() {
    for (auto& s : g_samplers) if (s) { vk.DestroySampler(gpu.dev, s, nullptr); s = VK_NULL_HANDLE; }
    if (g_layout) vk.DestroyPipelineLayout(gpu.dev, g_layout, nullptr);
    if (g_pool) vk.DestroyDescriptorPool(gpu.dev, g_pool, nullptr);
    if (g_frame_pool) vk.DestroyDescriptorPool(gpu.dev, g_frame_pool, nullptr);
    for (VkDescriptorSetLayout l : {g_set_layout, g_frame_layout}) if (l) vk.DestroyDescriptorSetLayout(gpu.dev, l, nullptr);
    g_layout = VK_NULL_HANDLE; g_pool = g_frame_pool = VK_NULL_HANDLE; g_set_layout = g_frame_layout = VK_NULL_HANDLE; g_bindless = VK_NULL_HANDLE; g_tex_slots = {}; g_img_slots = {};
    for (auto& b : g_blocks) if (b.mem) { LOGW("%llu bytes of video memory were not given back", (unsigned long long)b.used); vk.FreeMemory(gpu.dev, b.mem, nullptr); }
    g_blocks.clear();
}
} // namespace bf
