// Black Friday - thin Vulkan 1.3 layer: function table, device, memory, buffers, images, bindless slots, pipelines, barriers, frames.
// Everything in src/gfx builds on this file. Nothing here knows about meshes, lights or the game.
#pragma once
#include <vulkan/vulkan.h>
#include "core/math.h"
namespace bf {

// ---- function table, filled from libvulkan.so.1 at run time -------------------------------------------------------------
#define BF_VK_GLOBAL(X) X(CreateInstance) X(EnumerateInstanceExtensionProperties) X(EnumerateInstanceLayerProperties) X(EnumerateInstanceVersion)
#define BF_VK_INSTANCE(X) X(DestroyInstance) X(EnumeratePhysicalDevices) X(GetPhysicalDeviceProperties2) X(GetPhysicalDeviceFeatures2) X(GetPhysicalDeviceQueueFamilyProperties) \
    X(GetPhysicalDeviceMemoryProperties2) X(GetPhysicalDeviceFormatProperties) X(EnumerateDeviceExtensionProperties) X(CreateDevice) X(GetDeviceProcAddr)
#define BF_VK_INSTANCE_OPT(X) X(DestroySurfaceKHR) X(GetPhysicalDeviceSurfaceSupportKHR) X(GetPhysicalDeviceSurfaceCapabilitiesKHR) X(GetPhysicalDeviceSurfaceFormatsKHR) \
    X(GetPhysicalDeviceSurfacePresentModesKHR) X(CreateDebugUtilsMessengerEXT) X(DestroyDebugUtilsMessengerEXT)
#define BF_VK_DEVICE(X) X(DestroyDevice) X(GetDeviceQueue) X(DeviceWaitIdle) X(QueueSubmit2) X(AllocateMemory) X(FreeMemory) X(MapMemory) X(CreateBuffer) X(DestroyBuffer) \
    X(GetBufferMemoryRequirements) X(BindBufferMemory) X(GetBufferDeviceAddress) X(CreateImage) X(DestroyImage) X(GetImageMemoryRequirements2) X(BindImageMemory) X(CreateImageView) \
    X(DestroyImageView) X(CreateSampler) X(DestroySampler) X(CreateShaderModule) X(DestroyShaderModule) X(CreateDescriptorSetLayout) X(DestroyDescriptorSetLayout) X(CreateDescriptorPool) \
    X(DestroyDescriptorPool) X(AllocateDescriptorSets) X(UpdateDescriptorSets) X(CreatePipelineLayout) X(DestroyPipelineLayout) X(CreatePipelineCache) X(DestroyPipelineCache) \
    X(GetPipelineCacheData) X(CreateGraphicsPipelines) X(CreateComputePipelines) X(DestroyPipeline) X(CreateCommandPool) X(DestroyCommandPool) X(ResetCommandPool) X(AllocateCommandBuffers) \
    X(BeginCommandBuffer) X(EndCommandBuffer) X(CreateSemaphore) X(DestroySemaphore) X(WaitSemaphores) X(CreateQueryPool) X(DestroyQueryPool) X(ResetQueryPool) X(GetQueryPoolResults) \
    X(CmdBindPipeline) X(CmdBindDescriptorSets) X(CmdPushConstants) X(CmdDispatch) X(CmdDispatchIndirect) X(CmdBindIndexBuffer) X(CmdDraw) X(CmdDrawIndirect) X(CmdDrawIndexed) X(CmdDrawIndexedIndirect) \
    X(CmdDrawIndexedIndirectCount) X(CmdBeginRendering) X(CmdEndRendering) X(CmdSetViewport) X(CmdSetScissor) X(CmdSetCullMode) X(CmdSetDepthTestEnable) X(CmdSetDepthWriteEnable) \
    X(CmdSetDepthCompareOp) X(CmdSetDepthBiasEnable) X(CmdSetDepthBias) X(CmdPipelineBarrier2) X(CmdCopyBuffer) X(CmdCopyImage) X(CmdCopyBufferToImage) X(CmdCopyImageToBuffer) \
    X(CmdBlitImage) X(CmdFillBuffer) X(CmdUpdateBuffer) X(CmdClearColorImage) X(CmdWriteTimestamp2)
#define BF_VK_DEVICE_OPT(X) X(CreateSwapchainKHR) X(DestroySwapchainKHR) X(GetSwapchainImagesKHR) X(AcquireNextImageKHR) X(QueuePresentKHR) X(SetDebugUtilsObjectNameEXT) \
    X(CmdBeginDebugUtilsLabelEXT) X(CmdEndDebugUtilsLabelEXT) X(CreateAccelerationStructureKHR) X(DestroyAccelerationStructureKHR) X(GetAccelerationStructureBuildSizesKHR) \
    X(GetAccelerationStructureDeviceAddressKHR) X(CmdBuildAccelerationStructuresKHR) X(CmdCopyAccelerationStructureKHR) X(CmdWriteAccelerationStructuresPropertiesKHR)
struct VkFns {
    PFN_vkGetInstanceProcAddr GetInstanceProcAddr = nullptr;
#define X(n) PFN_vk##n n = nullptr;
    BF_VK_GLOBAL(X) BF_VK_INSTANCE(X) BF_VK_INSTANCE_OPT(X) BF_VK_DEVICE(X) BF_VK_DEVICE_OPT(X)
#undef X
};
extern VkFns vk;
const char* vk_result_name(VkResult r);
#define VK_CHECK(x) do { VkResult r_ = (x); if (r_ < 0) ::bf::vk_failed(r_, #x, __FILE__, __LINE__); } while (0)
void vk_failed(VkResult r, const char* what, const char* file, int line);   // logs; a lost device or missing memory ends the program with a clear message
constexpr int GPU_LOST_EXIT = 70;
[[noreturn]] void gpu_lost(const char* why);                // the card hangs or was reset: says in which pass it stopped and ends the program at once with the code GPU_LOST_EXIT

// ---- device ------------------------------------------------------------------------------------------------------------
constexpr u32 FRAMES = 2;                                   // frames in flight
struct Gpu {
    VkInstance inst = VK_NULL_HANDLE; VkPhysicalDevice phys = VK_NULL_HANDLE; VkDevice dev = VK_NULL_HANDLE; VkQueue queue = VK_NULL_HANDLE; u32 family = 0;
    VkPhysicalDeviceProperties props{}; VkPhysicalDeviceMemoryProperties mem{}; VkDebugUtilsMessengerEXT messenger = VK_NULL_HANDLE;
    bool rt = false, rt_position_fetch = false, mem_budget = false, debug_utils = false, validation = false; u32 validation_errors = 0;
    u32 rt_scratch_align = 128, rt_max_instances = 0; f32 tick_ns = 1.f;       // tick_ns: nanoseconds per timestamp tick
    u64 rebar_bytes = 0;                                    // device-local memory the CPU can write directly (0 = none)
    u64 vram_limit = 0;                                     // BF_VRAM_MB=2000 pretends that the card has no more than this, to see how the game copes (0 = off)
};
extern Gpu gpu;
bool gpu_init(void* sdl_window, bool validation, VkSurfaceKHR* out_surface);
void gpu_shutdown();
void gpu_memory_stats(u64& used, u64& budget);              // of the whole program on the graphics card, from VK_EXT_memory_budget when present
u64 gpu_memory_gaps();                                      // part of "used" that is free inside our own blocks and gets filled first
u64 gpu_memory_spilled();                                   // bytes that found no room on the card and live in system memory: works, but is slow
void gpu_wait_idle();                                       // like every wait here it gives up after 10 s (gpu_lost), so no single submission may take longer than that
void vk_name(VkObjectType type, u64 handle, const char* name);
template <class H> inline void vk_name(VkObjectType t, H h, const char* n) { vk_name(t, (u64)h, n); }

// ---- memory: big blocks per memory type, cut into pieces (best fit, neighbours merge again on free) -----------------------
struct Alloc { VkDeviceMemory mem = VK_NULL_HANDLE; u64 off = 0, size = 0; i32 block = -1; u8* map = nullptr; bool spilled = false; };
enum class Mem : u8 { Gpu, Upload, Readback };              // Upload: CPU writes, GPU reads (device-local when the card allows it)

struct Buffer { VkBuffer h = VK_NULL_HANDLE; Alloc a; u64 size = 0; VkDeviceAddress addr = 0; u8* map = nullptr; explicit operator bool() const { return h != VK_NULL_HANDLE; } };
Buffer buf_create(u64 size, Mem mem, const char* name);     // every buffer may be used for storage, index, indirect, copies, addresses and ray tracing input
void buf_destroy(Buffer& b);

// ---- images ------------------------------------------------------------------------------------------------------------
struct Use { VkPipelineStageFlags2 stage; VkAccessFlags2 access; VkImageLayout layout; bool write; };
namespace use {                                             // how a pass touches an image; img_use() turns this into the right barrier
constexpr VkPipelineStageFlags2 S_FRAG = VK_PIPELINE_STAGE_2_FRAGMENT_SHADER_BIT, S_COMP = VK_PIPELINE_STAGE_2_COMPUTE_SHADER_BIT, S_DEPTH = VK_PIPELINE_STAGE_2_EARLY_FRAGMENT_TESTS_BIT | VK_PIPELINE_STAGE_2_LATE_FRAGMENT_TESTS_BIT;
constexpr Use none{VK_PIPELINE_STAGE_2_NONE, 0, VK_IMAGE_LAYOUT_UNDEFINED, false};
constexpr Use color{VK_PIPELINE_STAGE_2_COLOR_ATTACHMENT_OUTPUT_BIT, VK_ACCESS_2_COLOR_ATTACHMENT_WRITE_BIT | VK_ACCESS_2_COLOR_ATTACHMENT_READ_BIT, VK_IMAGE_LAYOUT_COLOR_ATTACHMENT_OPTIMAL, true};
constexpr Use depth{S_DEPTH, VK_ACCESS_2_DEPTH_STENCIL_ATTACHMENT_WRITE_BIT | VK_ACCESS_2_DEPTH_STENCIL_ATTACHMENT_READ_BIT, VK_IMAGE_LAYOUT_DEPTH_ATTACHMENT_OPTIMAL, true};
constexpr Use depth_read{S_DEPTH | S_FRAG | S_COMP, VK_ACCESS_2_DEPTH_STENCIL_ATTACHMENT_READ_BIT | VK_ACCESS_2_SHADER_SAMPLED_READ_BIT, VK_IMAGE_LAYOUT_DEPTH_READ_ONLY_OPTIMAL, false};   // depth test + sampling at the same time
constexpr Use frag{S_FRAG, VK_ACCESS_2_SHADER_SAMPLED_READ_BIT, VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL, false};
constexpr Use comp{S_COMP, VK_ACCESS_2_SHADER_SAMPLED_READ_BIT, VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL, false};
constexpr Use sample{S_FRAG | S_COMP, VK_ACCESS_2_SHADER_SAMPLED_READ_BIT, VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL, false};
constexpr Use storage{S_COMP, VK_ACCESS_2_SHADER_STORAGE_READ_BIT | VK_ACCESS_2_SHADER_STORAGE_WRITE_BIT | VK_ACCESS_2_SHADER_SAMPLED_READ_BIT, VK_IMAGE_LAYOUT_GENERAL, true};
constexpr Use copy_src{VK_PIPELINE_STAGE_2_ALL_TRANSFER_BIT, VK_ACCESS_2_TRANSFER_READ_BIT, VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL, false};
constexpr Use copy_dst{VK_PIPELINE_STAGE_2_ALL_TRANSFER_BIT, VK_ACCESS_2_TRANSFER_WRITE_BIT, VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL, true};
constexpr Use present{VK_PIPELINE_STAGE_2_BOTTOM_OF_PIPE_BIT, 0, VK_IMAGE_LAYOUT_PRESENT_SRC_KHR, false};
}
struct Image {
    VkImage h = VK_NULL_HANDLE; VkImageView view = VK_NULL_HANDLE; Alloc a; VkFormat fmt = VK_FORMAT_UNDEFINED; u32 w = 0, h_ = 0, d = 1, mips = 1, layers = 1; VkImageAspectFlags aspect = 0;
    u32 tex = 0;                                            // bindless index for sampling (all mips)
    std::vector<u32> mip_img, mip_tex; std::vector<VkImageView> mip_views;   // per mip: bindless storage index, bindless sampled index (only for images made with per_mip)
    u32 img = 0;                                            // bindless storage index of mip 0
    Use state = use::none; const char* name = "";
    explicit operator bool() const { return h != VK_NULL_HANDLE; }
};
struct ImageDesc { VkFormat fmt; u32 w, h; u32 d = 1, mips = 1, layers = 1; VkImageUsageFlags usage = 0; bool array_view = false, cube = false, per_mip = false; const char* name = "image"; VkFormat view_fmt = VK_FORMAT_UNDEFINED; };
Image img_create(const ImageDesc& d);                       // storage usage also creates storage slots
void img_destroy(Image& i);
VkImageView view_create(VkImage h, VkFormat f, VkImageViewType t, VkImageAspectFlags a, u32 mip, u32 mips, u32 layer, u32 layers);

struct Barriers {                                           // collects transitions, emits them together: Barriers(cmd).add(a, use::frag).add(b, use::storage);
    VkCommandBuffer cmd; VkImageMemoryBarrier2 img[24]; u32 n = 0; VkMemoryBarrier2 mem{VK_STRUCTURE_TYPE_MEMORY_BARRIER_2}; bool has_mem = false;
    explicit Barriers(VkCommandBuffer c) : cmd(c) {}
    ~Barriers() { flush(); }
    Barriers& add(Image& i, const Use& to, bool discard = false);   // discard: old contents are not needed
    Barriers& buffers(VkPipelineStageFlags2 src, VkAccessFlags2 sa, VkPipelineStageFlags2 dst, VkAccessFlags2 da);   // global memory barrier for buffer data
    void flush();
};

// ---- bindless set: one descriptor set for the whole program ---------------------------------------------------------------
constexpr u32 BIND_TEXTURES = 0, BIND_SAMPLERS = 1, BIND_STORAGE = 2, MAX_TEXTURES = 4096, MAX_STORAGE = 256;
u32 bind_texture(VkImageView v, VkImageLayout layout = VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL);
u32 bind_storage(VkImageView v);
void unbind_texture(u32 i); void unbind_storage(u32 i);
void rebind_texture(u32 i, VkImageView v, VkImageLayout layout);

// ---- pipelines (all share one layout: set 0 = bindless, set 1 = Globals of the frame, 128 bytes of push constants) ----------
// Pipelines are ordered first and built later, all of them side by side (pipes_ready): one after the other they take many seconds on the first start. Whoever uses one earlier waits for that one.
VkPipeline pipe_get(u32 slot);
struct PipeHandle {
    u32 slot = 0; operator VkPipeline() const { return slot ? pipe_get(slot) : VK_NULL_HANDLE; }
    explicit operator bool() const { return slot != 0; } friend bool operator==(PipeHandle a, std::nullptr_t) { return !a.slot; }      // only tells whether its shaders were found. Whether the card took them tells pipes_failed()
};
struct Pipe { PipeHandle h; VkPipelineBindPoint point = VK_PIPELINE_BIND_POINT_COMPUTE; };
enum class Blend : u8 { Off, Premul, Alpha, Add, Max };          // Premul: src + dst * (1 - a). Max: the larger of the two
struct GfxPipeDesc { const char* vs; const char* fs = nullptr; std::vector<VkFormat> color; VkFormat depth = VK_FORMAT_UNDEFINED; Blend blend = Blend::Off; const char* name = nullptr; bool blend_all = false; u32 keep_alpha = 0; };      // blend_all: every image is blended, not only the first; keep_alpha: bit n = image n keeps its alpha
Pipe pipe_compute(const char* shader);                      // file name without .spv, e.g. "cull.comp"
Pipe pipe_graphics(const GfxPipeDesc& d);                   // cull mode, depth test/write/compare, depth bias, viewport and scissor are dynamic
void pipes_owner(int who);                                  // who orders from now on; asked again with pipes_failed
void pipes_ready(const std::function<void(f32)>& meanwhile = {});      // builds everything that was ordered, on several threads; meanwhile(0..1) is called on this one
bool pipes_failed(int who);
void pipes_kind(u32 kind, const std::function<void(f32)>& meanwhile = {});      // MAP_KIND in shaders/common.glsl: from now on shaders that ask for it are the ones for this kind of level (0 = the store). Builds what is missing, keeps what is there; the card has to be idle
void pipes_destroy_all();
extern VkPipelineLayout g_layout; extern VkDescriptorSet g_bindless;

// ---- frames ------------------------------------------------------------------------------------------------------------
struct PassTiming { const char* name; u32 q0, q1; };
struct Frame {
    VkCommandPool pool = VK_NULL_HANDLE; VkCommandBuffer cmd = VK_NULL_HANDLE; VkSemaphore acquired = VK_NULL_HANDLE; u64 submit_value = 0;
    Buffer ring; u64 ring_at = 0; VkDescriptorSet set = VK_NULL_HANDLE;      // per-frame upload memory, and the descriptor set that shows it to shaders as constants
    VkQueryPool queries = VK_NULL_HANDLE; u32 query_count = 0; std::vector<PassTiming> timings;
};
struct FrameMem { void* p = nullptr; VkDeviceAddress addr = 0; VkBuffer buf = VK_NULL_HANDLE; u64 off = 0; };
bool frames_init(u64 ring_bytes); void frames_shutdown();
Frame& frame_begin();                                       // waits for the oldest frame, collects its timings, opens the command buffer
void frame_submit(Frame& f, VkSemaphore wait_acquire, VkSemaphore signal_present);
FrameMem frame_alloc(u64 size, u64 align = 16);             // valid until this frame has been drawn; returns p = nullptr when the frame ran out of room (logged once)
template <class T> T* frame_alloc_t(u64 count, VkDeviceAddress& addr) { FrameMem m = frame_alloc(sizeof(T) * (count ? count : 1), 16); addr = m.addr; return (T*)m.p; }
u64 frames_submitted(); void frames_wait();                 // frames_wait: until everything submitted so far is done
void bind_frame(VkCommandBuffer c, Frame& f, const FrameMem& globals, u64 size);      // textures (set 0) and the numbers of the frame (set 1, struct Globals) for everything recorded after this; globals.off must be a multiple of 256
extern std::vector<std::pair<std::string, f32>> g_pass_ms;  // last finished frame
extern f32 g_gpu_ms;
struct PassScope {                                          // GPU timer + debug label for one pass:  { PassScope p(cmd, "shadows"); ... }
    VkCommandBuffer cmd; u32 slot; PassScope(VkCommandBuffer c, const char* name); ~PassScope(); PassScope(const PassScope&) = delete;
};

// ---- load-time uploads and one-off GPU work (these wait, never call them while playing) -------------------------------------
void upload_buffer(const Buffer& dst, u64 off, const void* src, u64 size);
struct UploadRegion { u32 mip, layer, w, h, d; const void* data; u64 size; };
void upload_image(Image& dst, std::span<const UploadRegion> regions, const Use& final_use = use::sample);
void buf_clear(const Buffer& b);                            // zeros, for tables that only the card writes
void upload_flush();
void gpu_once(const std::function<void(VkCommandBuffer)>& fn);
bool img_read(Image& src, u32 mip, std::vector<u8>& out);   // copies an image back to the CPU (screenshots, tests)
u32 format_block_bytes(VkFormat f, bool& compressed);       // bytes per texel, or per 4x4 block

// ---- swapchain -----------------------------------------------------------------------------------------------------------
struct Swapchain { VkSurfaceKHR surface = VK_NULL_HANDLE; VkSwapchainKHR h = VK_NULL_HANDLE; VkFormat fmt = VK_FORMAT_UNDEFINED; u32 w = 0, h_ = 0; std::vector<Image> images; std::vector<VkSemaphore> done; bool vsync = false, stale = true, complained = false, failed = false; int asked_w = 0, asked_h = 0; };      // asked: the size of the window when this was built; complained: the driver called it suboptimal at this size
extern Swapchain swap;
bool swapchain_acquire(Frame& f, u32& index);               // false: nothing to draw to right now (minimized or being resized)
void swapchain_present(u32 index);
void swapchain_destroy();
// vk_sdl.cpp, the only file that talks to SDL
bool sdl_vulkan_extensions(std::vector<const char*>& out); VkSurfaceKHR sdl_vulkan_surface(void* window, VkInstance inst); void sdl_window_pixels(void* window, int& w, int& h);
} // namespace bf
