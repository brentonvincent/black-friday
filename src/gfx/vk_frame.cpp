// Pipelines and their disk cache, frames in flight, GPU timers, load-time uploads, swapchain.
#include "gfx/vk.h"
#include "gfx/shared.h"
#include <atomic>
#include <cstddef>
#include <cstdlib>
#include <ctime>
#include <deque>
#include <filesystem>
#include <thread>
#include <sys/stat.h>
#include <unistd.h>
namespace bf {

// ---- pipelines ------------------------------------------------------------------------------------------------------------
static VkPipelineCache g_cache = VK_NULL_HANDLE; static size_t g_cache_loaded = 0;
static std::string cache_path() { return user_dir() + "pipelines.bin"; }
void pipe_cache_open() {
    std::vector<u8> d; file_read(cache_path(), d); VkPipelineCacheCreateInfo ci{VK_STRUCTURE_TYPE_PIPELINE_CACHE_CREATE_INFO};
    VkPipelineCacheHeaderVersionOne h{}; if (d.size() > sizeof h) std::memcpy(&h, d.data(), sizeof h);
    if (h.headerSize == sizeof h && h.vendorID == gpu.props.vendorID && h.deviceID == gpu.props.deviceID && !std::memcmp(h.pipelineCacheUUID, gpu.props.pipelineCacheUUID, VK_UUID_SIZE)) { ci.initialDataSize = d.size(); ci.pInitialData = d.data(); g_cache_loaded = d.size(); }
    if (vk.CreatePipelineCache(gpu.dev, &ci, nullptr, &g_cache) != VK_SUCCESS) { ci.initialDataSize = 0; ci.pInitialData = nullptr; g_cache_loaded = 0; VK_CHECK(vk.CreatePipelineCache(gpu.dev, &ci, nullptr, &g_cache)); }
}
static void pipe_cache_save() {
    size_t n = 0; vk.GetPipelineCacheData(gpu.dev, g_cache, &n, nullptr);
    if (n > g_cache_loaded + 1024) {                        // only when something new was compiled; own temporary name because several programs may run at once
        std::vector<u8> d(n); if (vk.GetPipelineCacheData(gpu.dev, g_cache, &n, d.data()) == VK_SUCCESS) {
            std::string tmp = cache_path() + strf(".%d", (int)getpid()); std::error_code ec; if (file_write(tmp, d.data(), n)) std::filesystem::rename(tmp, cache_path(), ec);
            g_cache_loaded = n;
        }
    }
}
void pipe_cache_close() { if (!g_cache) return; pipe_cache_save(); vk.DestroyPipelineCache(gpu.dev, g_cache, nullptr); g_cache = VK_NULL_HANDLE; g_cache_loaded = 0; }
bool g_pipes_ok = true;                                     // false after a shader could not be loaded; gfx_init then gives up instead of drawing garbage
// Program and shaders read the same tables, described in shaders/shared.h. When the two come from different builds, the card takes garbage for counts and addresses and can hang. So they are compared before anything runs.
static bool same_layout(const std::vector<u8>& code) {      // the last field of the frame block (struct Globals, descriptor set 1) has to be where this program puts it
    std::vector<u32> w(code.size() / 4); std::memcpy(w.data(), code.data(), w.size() * 4); std::unordered_map<u32, u32> type_of, target, first, last; u32 frame = 0;
    for (size_t i = 5; i < w.size();) {
        const u32 op = w[i] & 0xffff, n = w[i] >> 16; if (!n || i + n > w.size()) return false;
        if (op == 54) break;                                                                       // OpFunction: all declarations have been read
        if (op == 71 && n == 4 && w[i + 2] == 34 && w[i + 3] == 1) frame = w[i + 1];               // OpDecorate variable DescriptorSet 1
        if (op == 59 && n >= 4) type_of[w[i + 2]] = w[i + 1];                                      // OpVariable
        if (op == 32 && n == 4) target[w[i + 1]] = w[i + 3];                                       // OpTypePointer
        if (op == 30 && n >= 3) first[w[i + 1]] = w[i + 2];                                        // OpTypeStruct: type of its first member
        if (op == 72 && n == 5 && w[i + 3] == 35) last[w[i + 1]] = std::max(last[w[i + 1]], w[i + 4]);      // OpMemberDecorate struct member Offset
        i += n;
    }
    return !frame || last[first[target[type_of[frame]]]] == offsetof(gpu_t::Globals, post);
}
static bool same_sources([[maybe_unused]] const char* dir, [[maybe_unused]] const char* name) {      // only where the sources are: a build that stopped half way leaves new shaders next to an old program
#if defined(BF_DEV_DATA_DIR) && !defined(BF_RELEASE)
    auto saved = [](const std::string& p) -> std::time_t { struct stat s{}; return stat(p.c_str(), &s) ? 0 : s.st_mtime; }; std::error_code ec; std::tm t{};
    if (!strptime(gpu_t::SHARED_H_SAVED, "%a %b %d %H:%M:%S %Y", &t)) return true;
    t.tm_isdst = -1; const std::time_t mine = std::mktime(&t), now = saved(BF_DEV_DATA_DIR "/../shaders/shared.h"), made = saved((dir && *dir ? std::string(dir) : std::filesystem::read_symlink("/proc/self/exe", ec).parent_path().string() + "/shaders") + "/" + name + ".spv");
    return !made || !now || (mine <= made && (now == mine || now > made));
#else
    return true;
#endif
}
static bool asks_for_kind(const std::vector<u8>& code) {   // has MAP_KIND of common.glsl survived in it?
    std::vector<u32> w(code.size() / 4); std::memcpy(w.data(), code.data(), w.size() * 4); for (size_t i = 5; i < w.size();) { const u32 op = w[i] & 0xffff, n = w[i] >> 16; if (!n || i + n > w.size() || op == 54) break; if (op == 71 && n == 4 && w[i + 2] == 1) return true; i += n; }      // OpDecorate SpecId
    return false;
}
static VkShaderModule load_shader(const char* name, size_t& size, bool* varies = nullptr) {
    static const char* dir = std::getenv("BF_SHADERS");     // tools keep their own matching copy of the compiled shaders here
    std::vector<u8> code; bool ok = dir && *dir ? file_read(std::string(dir) + "/" + name + ".spv", code) : vfs_read(std::string("shaders/") + name + ".spv", code);
    u32 magic = 0; if (code.size() >= 20) std::memcpy(&magic, code.data(), 4);
    if (!ok || magic != 0x07230203u || code.size() % 4) { LOGE("shader %s is missing or damaged; reinstall the game (developers: build the target \"shaders\")", name); g_pipes_ok = false; return VK_NULL_HANDLE; }
    if (!same_layout(code) || !same_sources(dir, name)) { if (g_pipes_ok) LOGE("shader %s belongs to another build than this program; reinstall the game (developers: build program and shaders again)", name); g_pipes_ok = false; return VK_NULL_HANDLE; }
    if (varies && asks_for_kind(code)) *varies = true;
    size += code.size(); VkShaderModuleCreateInfo ci{VK_STRUCTURE_TYPE_SHADER_MODULE_CREATE_INFO}; ci.codeSize = code.size(); ci.pCode = (const u32*)code.data(); VkShaderModule m = VK_NULL_HANDLE; VK_CHECK(vk.CreateShaderModule(gpu.dev, &ci, nullptr, &m)); return m;
}
// An ordered pipeline. state: 0 ordered, 1 somebody builds it, 2 finished; h stays empty when the card did not take it.
// varies: there is one version per kind of level, h is the one for g_kind, kept are the others.
struct PipeJob { std::atomic<int> state{0}; VkPipeline h = VK_NULL_HANDLE; bool varies = false; u32 kind = 0; std::vector<std::pair<u32, VkPipeline>> kept; int owner = 0; size_t size = 0; bool compute = false; VkShaderModule vs = VK_NULL_HANDLE, fs = VK_NULL_HANDLE; GfxPipeDesc d{}; std::string name; };
static u32 g_kind = 0; static const VkSpecializationMapEntry KIND_ENTRY{0, 0, 4};
static std::deque<PipeJob> g_jobs; static int g_owner = 0;      // in a deque every job keeps its place in memory while others are ordered
static VkResult build_compute(PipeJob& j) {
    VkComputePipelineCreateInfo ci{VK_STRUCTURE_TYPE_COMPUTE_PIPELINE_CREATE_INFO}; ci.layout = g_layout; ci.stage.sType = VK_STRUCTURE_TYPE_PIPELINE_SHADER_STAGE_CREATE_INFO; ci.stage.stage = VK_SHADER_STAGE_COMPUTE_BIT; ci.stage.module = j.fs; ci.stage.pName = "main"; const VkSpecializationInfo kind{1, &KIND_ENTRY, 4, &j.kind}; if (j.varies) ci.stage.pSpecializationInfo = &kind;
    return vk.CreateComputePipelines(gpu.dev, g_cache, 1, &ci, nullptr, &j.h);
}
static VkResult build_graphics(PipeJob& j) {
    const GfxPipeDesc& d = j.d; VkPipelineShaderStageCreateInfo st[2] = {{VK_STRUCTURE_TYPE_PIPELINE_SHADER_STAGE_CREATE_INFO}, {VK_STRUCTURE_TYPE_PIPELINE_SHADER_STAGE_CREATE_INFO}}; st[0].stage = VK_SHADER_STAGE_VERTEX_BIT; st[0].module = j.vs; st[1].stage = VK_SHADER_STAGE_FRAGMENT_BIT; st[1].module = j.fs; st[0].pName = st[1].pName = "main"; const VkSpecializationInfo kind{1, &KIND_ENTRY, 4, &j.kind}; if (j.varies) st[0].pSpecializationInfo = st[1].pSpecializationInfo = &kind;
    VkPipelineVertexInputStateCreateInfo vi{VK_STRUCTURE_TYPE_PIPELINE_VERTEX_INPUT_STATE_CREATE_INFO}; VkPipelineInputAssemblyStateCreateInfo ia{VK_STRUCTURE_TYPE_PIPELINE_INPUT_ASSEMBLY_STATE_CREATE_INFO}; ia.topology = VK_PRIMITIVE_TOPOLOGY_TRIANGLE_LIST;
    VkPipelineViewportStateCreateInfo vs{VK_STRUCTURE_TYPE_PIPELINE_VIEWPORT_STATE_CREATE_INFO}; vs.viewportCount = vs.scissorCount = 1;
    VkPipelineRasterizationStateCreateInfo rs{VK_STRUCTURE_TYPE_PIPELINE_RASTERIZATION_STATE_CREATE_INFO}; rs.polygonMode = VK_POLYGON_MODE_FILL; rs.frontFace = VK_FRONT_FACE_COUNTER_CLOCKWISE; rs.lineWidth = 1.f; rs.cullMode = VK_CULL_MODE_BACK_BIT;
    VkPipelineMultisampleStateCreateInfo ms{VK_STRUCTURE_TYPE_PIPELINE_MULTISAMPLE_STATE_CREATE_INFO}; ms.rasterizationSamples = VK_SAMPLE_COUNT_1_BIT;
    VkPipelineDepthStencilStateCreateInfo ds{VK_STRUCTURE_TYPE_PIPELINE_DEPTH_STENCIL_STATE_CREATE_INFO};
    VkPipelineColorBlendAttachmentState ba[8]{}; for (size_t i = 0; i < d.color.size(); i++) {
        ba[i].colorWriteMask = d.keep_alpha >> i & 1 ? 0x7 : 0xf; if (d.blend == Blend::Off || (i > 0 && !d.blend_all)) continue;
        ba[i].blendEnable = VK_TRUE; ba[i].colorBlendOp = ba[i].alphaBlendOp = d.blend == Blend::Max ? VK_BLEND_OP_MAX : VK_BLEND_OP_ADD; ba[i].srcColorBlendFactor = d.blend == Blend::Alpha ? VK_BLEND_FACTOR_SRC_ALPHA : VK_BLEND_FACTOR_ONE; ba[i].srcAlphaBlendFactor = VK_BLEND_FACTOR_ONE;
        ba[i].dstColorBlendFactor = ba[i].dstAlphaBlendFactor = d.blend == Blend::Add ? VK_BLEND_FACTOR_ONE : VK_BLEND_FACTOR_ONE_MINUS_SRC_ALPHA;
    }
    VkPipelineColorBlendStateCreateInfo cb{VK_STRUCTURE_TYPE_PIPELINE_COLOR_BLEND_STATE_CREATE_INFO}; cb.attachmentCount = (u32)d.color.size(); cb.pAttachments = ba;
    VkDynamicState dyn[] = {VK_DYNAMIC_STATE_VIEWPORT, VK_DYNAMIC_STATE_SCISSOR, VK_DYNAMIC_STATE_CULL_MODE, VK_DYNAMIC_STATE_DEPTH_TEST_ENABLE, VK_DYNAMIC_STATE_DEPTH_WRITE_ENABLE, VK_DYNAMIC_STATE_DEPTH_COMPARE_OP, VK_DYNAMIC_STATE_DEPTH_BIAS_ENABLE, VK_DYNAMIC_STATE_DEPTH_BIAS};
    VkPipelineDynamicStateCreateInfo dy{VK_STRUCTURE_TYPE_PIPELINE_DYNAMIC_STATE_CREATE_INFO}; dy.dynamicStateCount = (u32)std::size(dyn); dy.pDynamicStates = dyn;
    VkPipelineRenderingCreateInfo rn{VK_STRUCTURE_TYPE_PIPELINE_RENDERING_CREATE_INFO}; rn.colorAttachmentCount = (u32)d.color.size(); rn.pColorAttachmentFormats = d.color.data(); rn.depthAttachmentFormat = d.depth;
    VkGraphicsPipelineCreateInfo ci{VK_STRUCTURE_TYPE_GRAPHICS_PIPELINE_CREATE_INFO, &rn}; ci.stageCount = d.fs ? 2 : 1; ci.pStages = st; ci.pVertexInputState = &vi; ci.pInputAssemblyState = &ia; ci.pViewportState = &vs; ci.pRasterizationState = &rs; ci.pMultisampleState = &ms;
    ci.pDepthStencilState = &ds; ci.pColorBlendState = &cb; ci.pDynamicState = &dy; ci.layout = g_layout;
    return vk.CreateGraphicsPipelines(gpu.dev, g_cache, 1, &ci, nullptr, &j.h);
}
static void build(PipeJob& j) {
    int open = 0; if (!j.state.compare_exchange_strong(open, 1)) { for (int s; (s = j.state.load(std::memory_order_acquire)) != 2;) j.state.wait(s); return; }      // another thread is at it: wait for that one
    if (const VkResult r = j.compute ? build_compute(j) : build_graphics(j); r != VK_SUCCESS) { LOGE("could not build shader %s: %s", j.name.c_str(), vk_result_name(r)); j.h = VK_NULL_HANDLE; } else vk_name(VK_OBJECT_TYPE_PIPELINE, j.h, j.name.c_str());
    for (VkShaderModule* m : {&j.vs, &j.fs}) if (*m) { vk.DestroyShaderModule(gpu.dev, *m, nullptr); *m = VK_NULL_HANDLE; }
    j.state.store(2, std::memory_order_release); j.state.notify_all();
}
VkPipeline pipe_get(u32 slot) { PipeJob& j = g_jobs[slot - 1]; if (j.state.load(std::memory_order_acquire) != 2) build(j); return j.h; }
Pipe pipe_compute(const char* shader) {
    size_t size = 0; bool varies = false; const VkShaderModule m = load_shader(shader, size, &varies); if (!m) return {};
    PipeJob& j = g_jobs.emplace_back(); j.varies = varies; j.kind = g_kind; j.owner = g_owner; j.compute = true; j.fs = m; j.size = size; j.name = shader; return {{(u32)g_jobs.size()}, VK_PIPELINE_BIND_POINT_COMPUTE};
}
Pipe pipe_graphics(const GfxPipeDesc& d) {
    size_t size = 0; bool varies = false; VkShaderModule v = load_shader(d.vs, size, &varies), f = d.fs ? load_shader(d.fs, size, &varies) : VK_NULL_HANDLE; if (!v || (d.fs && !f)) { for (VkShaderModule m : {v, f}) if (m) vk.DestroyShaderModule(gpu.dev, m, nullptr); return {}; }
    PipeJob& j = g_jobs.emplace_back(); j.varies = varies; j.kind = g_kind; j.owner = g_owner; j.vs = v; j.fs = f; j.size = size; j.d = d; j.name = d.name ? d.name : d.fs ? d.fs : d.vs; return {{(u32)g_jobs.size()}, VK_PIPELINE_BIND_POINT_GRAPHICS};
}
void pipes_owner(int who) { g_owner = who; }
bool pipes_failed(int who) { for (PipeJob& j : g_jobs) if (j.owner == who && j.state.load() == 2 && !j.h) return true; return false; }
void pipes_ready(const std::function<void(f32)>& meanwhile) {
    std::vector<PipeJob*> todo; for (PipeJob& j : g_jobs) if (!j.state.load()) todo.push_back(&j); if (todo.empty()) return;
    std::stable_sort(todo.begin(), todo.end(), [](const PipeJob* a, const PipeJob* b) { return a->size > b->size; });      // the long ones first, or everybody waits for the last one
    std::atomic<size_t> next{0}, done{0}; auto work = [&] { for (size_t i; (i = next++) < todo.size(); done++) build(*todo[i]); };
    std::vector<std::thread> crew; for (u32 n = std::clamp(std::thread::hardware_concurrency(), 3u, 10u) - 2; n; n--) crew.emplace_back(work);
    while (done < todo.size()) { if (meanwhile) meanwhile((f32)done.load() / (f32)todo.size()); sleep_seconds(.003); }
    for (std::thread& c : crew) c.join();
    pipe_cache_save();                                      // at once: a first game that ends badly should not make the second start slow as well
}
void pipes_kind(u32 kind, const std::function<void(f32)>& meanwhile) {
    if (kind == g_kind) return;
    g_kind = kind; for (PipeJob& j : g_jobs) {
        if (!j.varies || j.kind == kind) continue;
        if (j.state.load() != 2) { j.kind = kind; continue; }      // ordered, but nobody has built it yet
        auto old = std::find_if(j.kept.begin(), j.kept.end(), [&](const auto& k) { return k.first == kind; }); if (old != j.kept.end()) { std::swap(j.h, old->second); old->first = j.kind; j.kind = kind; continue; }
        size_t size = 0; VkShaderModule v = VK_NULL_HANDLE, f = VK_NULL_HANDLE; if (j.compute) f = load_shader(j.name.c_str(), size); else { v = load_shader(j.d.vs, size); f = j.d.fs ? load_shader(j.d.fs, size) : VK_NULL_HANDLE; }
        if (j.compute ? !f : !v || (j.d.fs && !f)) { for (VkShaderModule m : {v, f}) if (m) vk.DestroyShaderModule(gpu.dev, m, nullptr); continue; }      // keeps drawing with what it has
        j.kept.push_back({j.kind, j.h}); j.h = VK_NULL_HANDLE; j.vs = v; j.fs = f; j.kind = kind; j.state.store(0);
    }
    pipes_ready(meanwhile);
}
void pipes_destroy_all() { g_kind = 0; for (PipeJob& j : g_jobs) { for (auto& [k, h] : j.kept) if (h) vk.DestroyPipeline(gpu.dev, h, nullptr); for (VkShaderModule m : {j.vs, j.fs}) if (m) vk.DestroyShaderModule(gpu.dev, m, nullptr); if (j.h) vk.DestroyPipeline(gpu.dev, j.h, nullptr); } g_jobs.clear(); g_owner = 0; }

// ---- frames ------------------------------------------------------------------------------------------------------------------
static Frame g_frames[FRAMES]; static u64 g_frame_no = 0, g_timeline_value = 0; static VkSemaphore g_timeline = VK_NULL_HANDLE; static Frame* g_cur = nullptr;
constexpr u32 MAX_QUERIES = 256; std::vector<std::pair<std::string, f32>> g_pass_ms; f32 g_gpu_ms = 0;
static VkCommandPool make_pool() { VkCommandPoolCreateInfo pc{VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO}; pc.flags = VK_COMMAND_POOL_CREATE_TRANSIENT_BIT; pc.queueFamilyIndex = gpu.family; VkCommandPool p = VK_NULL_HANDLE; VK_CHECK(vk.CreateCommandPool(gpu.dev, &pc, nullptr, &p)); return p; }
static VkCommandBuffer make_cmd(VkCommandPool p) { VkCommandBufferAllocateInfo ai{VK_STRUCTURE_TYPE_COMMAND_BUFFER_ALLOCATE_INFO}; ai.commandPool = p; ai.level = VK_COMMAND_BUFFER_LEVEL_PRIMARY; ai.commandBufferCount = 1; VkCommandBuffer c = VK_NULL_HANDLE; VK_CHECK(vk.AllocateCommandBuffers(gpu.dev, &ai, &c)); return c; }
static VkSemaphore make_semaphore(bool timeline) { VkSemaphoreTypeCreateInfo tc{VK_STRUCTURE_TYPE_SEMAPHORE_TYPE_CREATE_INFO}; tc.semaphoreType = VK_SEMAPHORE_TYPE_TIMELINE; VkSemaphoreCreateInfo ci{VK_STRUCTURE_TYPE_SEMAPHORE_CREATE_INFO, timeline ? &tc : nullptr}; VkSemaphore s = VK_NULL_HANDLE; VK_CHECK(vk.CreateSemaphore(gpu.dev, &ci, nullptr, &s)); return s; }
static void wait_value(u64 v) {                             // never without a limit: after a driver fault nothing would ever wake the program again
    if (!v || !g_timeline) return;
    VkSemaphoreWaitInfo wi{VK_STRUCTURE_TYPE_SEMAPHORE_WAIT_INFO}; wi.semaphoreCount = 1; wi.pSemaphores = &g_timeline; wi.pValues = &v; const int limit = gpu.props.deviceType == VK_PHYSICAL_DEVICE_TYPE_CPU ? 240 : 20;      // half seconds; the software renderer may need long for one frame
    for (int n = 1;; n++) {
        VkResult r = vk.WaitSemaphores(gpu.dev, &wi, 500000000ull); if (r == VK_SUCCESS) return;
        if (r != VK_TIMEOUT) { VK_CHECK(r); return; }
        if (n == 4 && limit == 20) LOGW("the graphics card has not answered for 2 s");
        if (n >= limit) gpu_lost("no answer");
    }
}
void frames_wait() { wait_value(g_timeline_value); }
void gpu_lost(const char* why) {                            // the timer queries of the unfinished frame tell how far the card got. No cleaning up afterwards: that would wait for the card again
    const Frame* f = nullptr; static u64 q[MAX_QUERIES][2]; auto read = [](const Frame& x) { std::memset(q, 0, sizeof q); vk.GetQueryPoolResults(gpu.dev, x.queries, 0, x.query_count, x.query_count * sizeof q[0], q, sizeof q[0], VK_QUERY_RESULT_64_BIT | VK_QUERY_RESULT_WITH_AVAILABILITY_BIT); };
    for (const Frame& x : g_frames) if (&x != g_cur && x.submit_value && x.query_count > 1) { read(x); if (!q[1][1] && (!f || x.submit_value < f->submit_value)) f = &x; }
    const char *in = nullptr, *after = "the start"; if (f) { read(*f); for (const PassTiming& t : f->timings) { if (!q[t.q1][1]) { in = t.name; break; } after = t.name; } }
    LOGE("The graphics card stopped responding (%s). Start the game again; if this happens more than once, update the graphics driver.", why);
    if (f) LOGE("it stopped in the pass \"%s\", after \"%s\"", in ? in : "end of the frame", after); else LOGE("no picture was being drawn: it stopped while loading");
    std::fflush(nullptr); std::_Exit(GPU_LOST_EXIT);
}
static void begin_cmd(VkCommandBuffer c) { VkCommandBufferBeginInfo bi{VK_STRUCTURE_TYPE_COMMAND_BUFFER_BEGIN_INFO}; bi.flags = VK_COMMAND_BUFFER_USAGE_ONE_TIME_SUBMIT_BIT; VK_CHECK(vk.BeginCommandBuffer(c, &bi)); }
static u64 submit(VkCommandBuffer c, VkSemaphore wait, VkSemaphore signal) {
    VK_CHECK(vk.EndCommandBuffer(c)); u64 v = ++g_timeline_value; VkCommandBufferSubmitInfo cs{VK_STRUCTURE_TYPE_COMMAND_BUFFER_SUBMIT_INFO}; cs.commandBuffer = c;
    VkSemaphoreSubmitInfo w{VK_STRUCTURE_TYPE_SEMAPHORE_SUBMIT_INFO}; w.semaphore = wait; w.stageMask = VK_PIPELINE_STAGE_2_ALL_TRANSFER_BIT | VK_PIPELINE_STAGE_2_COLOR_ATTACHMENT_OUTPUT_BIT;
    VkSemaphoreSubmitInfo s[2] = {{VK_STRUCTURE_TYPE_SEMAPHORE_SUBMIT_INFO}, {VK_STRUCTURE_TYPE_SEMAPHORE_SUBMIT_INFO}}; s[0].semaphore = g_timeline; s[0].value = v; s[0].stageMask = VK_PIPELINE_STAGE_2_ALL_COMMANDS_BIT; s[1].semaphore = signal; s[1].stageMask = VK_PIPELINE_STAGE_2_ALL_COMMANDS_BIT;
    VkSubmitInfo2 si{VK_STRUCTURE_TYPE_SUBMIT_INFO_2}; si.waitSemaphoreInfoCount = wait ? 1 : 0; si.pWaitSemaphoreInfos = &w; si.commandBufferInfoCount = 1; si.pCommandBufferInfos = &cs; si.signalSemaphoreInfoCount = signal ? 2 : 1; si.pSignalSemaphoreInfos = s;
    VK_CHECK(vk.QueueSubmit2(gpu.queue, 1, &si, VK_NULL_HANDLE)); return v;
}
bool frames_init(u64 ring_bytes) {
    g_timeline = make_semaphore(true); g_timeline_value = 0; g_frame_no = 0;
    for (Frame& f : g_frames) {
        f = {}; f.pool = make_pool(); f.cmd = make_cmd(f.pool); f.acquired = make_semaphore(false); f.ring = buf_create(ring_bytes, Mem::Upload, "frame data");
        VkQueryPoolCreateInfo qc{VK_STRUCTURE_TYPE_QUERY_POOL_CREATE_INFO}; qc.queryType = VK_QUERY_TYPE_TIMESTAMP; qc.queryCount = MAX_QUERIES; VK_CHECK(vk.CreateQueryPool(gpu.dev, &qc, nullptr, &f.queries)); vk.ResetQueryPool(gpu.dev, f.queries, 0, MAX_QUERIES);
    }
    return true;
}
void frames_shutdown() {
    for (Frame& f : g_frames) { buf_destroy(f.ring); if (f.queries) vk.DestroyQueryPool(gpu.dev, f.queries, nullptr); if (f.acquired) vk.DestroySemaphore(gpu.dev, f.acquired, nullptr); if (f.pool) vk.DestroyCommandPool(gpu.dev, f.pool, nullptr); f = {}; }
    if (g_timeline) vk.DestroySemaphore(gpu.dev, g_timeline, nullptr);
    g_timeline = VK_NULL_HANDLE; g_cur = nullptr; g_pass_ms.clear();
}
u64 frames_submitted() { return g_frame_no; }
static void read_timers(Frame& f) {
    if (!f.query_count) return;
    u64 t[MAX_QUERIES]; if (vk.GetQueryPoolResults(gpu.dev, f.queries, 0, f.query_count, f.query_count * 8, t, 8, VK_QUERY_RESULT_64_BIT) != VK_SUCCESS) return;
    g_pass_ms.clear(); for (auto& p : f.timings) { f32 ms = (f32)((f64)(t[p.q1] - t[p.q0]) * gpu.tick_ns * 1e-6); bool merged = false; for (auto& [n, v] : g_pass_ms) if (n == p.name) { v += ms; merged = true; } if (!merged) g_pass_ms.emplace_back(p.name, ms); }
    g_gpu_ms = (f32)((f64)(t[1] - t[0]) * gpu.tick_ns * 1e-6);
}
Frame& frame_begin() {
    Frame& f = g_frames[g_frame_no++ % FRAMES]; wait_value(f.submit_value); read_timers(f); vk.ResetQueryPool(gpu.dev, f.queries, 0, MAX_QUERIES); VK_CHECK(vk.ResetCommandPool(gpu.dev, f.pool, 0));
    f.ring_at = 0; f.query_count = 2; f.timings.clear(); begin_cmd(f.cmd); vk.CmdWriteTimestamp2(f.cmd, VK_PIPELINE_STAGE_2_ALL_COMMANDS_BIT, f.queries, 0); g_cur = &f; return f;      // queries 0 and 1 time the whole frame
}
void frame_submit(Frame& f, VkSemaphore wait, VkSemaphore signal) { vk.CmdWriteTimestamp2(f.cmd, VK_PIPELINE_STAGE_2_ALL_COMMANDS_BIT, f.queries, 1); f.submit_value = submit(f.cmd, wait, signal); g_cur = nullptr; }
FrameMem frame_alloc(u64 size, u64 align) {
    static bool warned = false; BF_ASSERT(g_cur); Frame& f = *g_cur; u64 o = (f.ring_at + align - 1) & ~(align - 1);
    if (o + size > f.ring.size) { if (!warned) LOGE("frame data ran out of room (%llu bytes asked)", (unsigned long long)size); warned = true; return {}; }
    f.ring_at = o + size; return {f.ring.map + o, f.ring.addr + o, f.ring.h, o};
}
PassScope::PassScope(VkCommandBuffer c, const char* name) : cmd(c), slot(~0u) {
    if (vk.CmdBeginDebugUtilsLabelEXT) { VkDebugUtilsLabelEXT l{VK_STRUCTURE_TYPE_DEBUG_UTILS_LABEL_EXT}; l.pLabelName = name; vk.CmdBeginDebugUtilsLabelEXT(c, &l); }
    if (g_cur && g_cur->query_count + 2 <= MAX_QUERIES) { slot = (u32)g_cur->timings.size(); u32 q = g_cur->query_count; g_cur->query_count += 2; g_cur->timings.push_back({name, q, q + 1}); vk.CmdWriteTimestamp2(c, VK_PIPELINE_STAGE_2_ALL_COMMANDS_BIT, g_cur->queries, q); }
}
PassScope::~PassScope() {
    if (slot != ~0u && g_cur) vk.CmdWriteTimestamp2(cmd, VK_PIPELINE_STAGE_2_ALL_COMMANDS_BIT, g_cur->queries, g_cur->timings[slot].q1);
    if (vk.CmdEndDebugUtilsLabelEXT) vk.CmdEndDebugUtilsLabelEXT(cmd);
}

// ---- uploads -------------------------------------------------------------------------------------------------------------------
constexpr u64 STAGING = 48ull << 20; static Buffer g_staging; static u64 g_staging_at = 0; static VkCommandPool g_up_pool = VK_NULL_HANDLE; static VkCommandBuffer g_up_cmd = VK_NULL_HANDLE; static bool g_up_open = false;
static VkCommandBuffer up_cmd() {
    if (!g_up_pool) { g_up_pool = make_pool(); g_up_cmd = make_cmd(g_up_pool); }
    if (!g_staging) g_staging = buf_create(STAGING, Mem::Readback, "staging");      // system memory, so big uploads do not fill the small CPU-visible part of video memory
    if (!g_up_open) { begin_cmd(g_up_cmd); g_up_open = true; g_staging_at = 0; }
    return g_up_cmd;
}
void upload_flush() { if (!g_up_open) return; wait_value(submit(g_up_cmd, VK_NULL_HANDLE, VK_NULL_HANDLE)); g_up_open = false; g_staging_at = 0; VK_CHECK(vk.ResetCommandPool(gpu.dev, g_up_pool, 0)); }
void uploads_shutdown() { upload_flush(); buf_destroy(g_staging); if (g_up_pool) vk.DestroyCommandPool(gpu.dev, g_up_pool, nullptr); g_up_pool = VK_NULL_HANDLE; g_up_cmd = VK_NULL_HANDLE; }
static u64 stage(const void* src, u64 size) { u64 o = (g_staging_at + 255) & ~255ull; std::memcpy(g_staging.map + o, src, size); g_staging_at = o + size; return o; }
void upload_buffer(const Buffer& dst, u64 off, const void* src, u64 size) {
    BF_ASSERT(off + size <= dst.size);
    for (u64 at = 0; at < size;) {
        up_cmd(); u64 room = STAGING - std::min<u64>(STAGING, (g_staging_at + 255) & ~255ull); if (room < std::min<u64>(size - at, 1u << 20)) { upload_flush(); continue; }
        u64 n = std::min(room, size - at), o = stage((const u8*)src + at, n); VkBufferCopy c{o, off + at, n}; vk.CmdCopyBuffer(up_cmd(), g_staging.h, dst.h, 1, &c); at += n;
    }
    Barriers(up_cmd()).buffers(VK_PIPELINE_STAGE_2_ALL_TRANSFER_BIT, VK_ACCESS_2_TRANSFER_WRITE_BIT, VK_PIPELINE_STAGE_2_ALL_COMMANDS_BIT, VK_ACCESS_2_MEMORY_READ_BIT | VK_ACCESS_2_MEMORY_WRITE_BIT);
}
void buf_clear(const Buffer& b) { if (!b) return; vk.CmdFillBuffer(up_cmd(), b.h, 0, VK_WHOLE_SIZE, 0); Barriers(up_cmd()).buffers(VK_PIPELINE_STAGE_2_ALL_TRANSFER_BIT, VK_ACCESS_2_TRANSFER_WRITE_BIT, VK_PIPELINE_STAGE_2_ALL_COMMANDS_BIT, VK_ACCESS_2_MEMORY_READ_BIT | VK_ACCESS_2_MEMORY_WRITE_BIT); }
u32 format_block_bytes(VkFormat f, bool& bc) {
    bc = false;
    switch (f) {
        case VK_FORMAT_BC7_SRGB_BLOCK: case VK_FORMAT_BC7_UNORM_BLOCK: case VK_FORMAT_BC5_UNORM_BLOCK: case VK_FORMAT_BC5_SNORM_BLOCK: case VK_FORMAT_BC6H_UFLOAT_BLOCK: bc = true; return 16;
        case VK_FORMAT_BC4_UNORM_BLOCK: case VK_FORMAT_BC1_RGB_SRGB_BLOCK: case VK_FORMAT_BC1_RGBA_SRGB_BLOCK: bc = true; return 8;
        case VK_FORMAT_R8_UNORM: return 1; case VK_FORMAT_R16_SFLOAT: case VK_FORMAT_R8G8_UNORM: return 2; case VK_FORMAT_R16G16B16A16_SFLOAT: return 8; case VK_FORMAT_R32G32B32A32_SFLOAT: return 16;
        default: return 4;
    }
}
void upload_image(Image& dst, std::span<const UploadRegion> regions, const Use& final_use) {
    bool bc; u32 bb = format_block_bytes(dst.fmt, bc); Barriers(up_cmd()).add(dst, use::copy_dst, true);
    for (const UploadRegion& r : regions) {
        u32 bw = bc ? (r.w + 3) / 4 : r.w, bh = bc ? (r.h + 3) / 4 : r.h; u64 row = (u64)bw * bb; BF_ASSERT(row * bh * r.d <= r.size);
        for (u32 z = 0; z < r.d; z++) for (u32 y = 0; y < bh;) {      // whole rows of blocks, as many as fit into the staging buffer
            up_cmd(); u64 room = STAGING - std::min<u64>(STAGING, (g_staging_at + 255) & ~255ull); u32 rows = (u32)std::min<u64>(room / row, bh - y); if (!rows || (rows < bh - y && g_staging_at > 0)) { upload_flush(); continue; }
            u64 o = stage((const u8*)r.data + ((u64)z * bh + y) * row, rows * row); VkBufferImageCopy c{}; c.bufferOffset = o; c.imageSubresource = {dst.aspect, r.mip, r.layer, 1};
            c.imageOffset = {0, (i32)(bc ? y * 4 : y), (i32)z}; c.imageExtent = {r.w, bc ? std::min(rows * 4, r.h - y * 4) : rows, 1}; vk.CmdCopyBufferToImage(up_cmd(), g_staging.h, dst.h, VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL, 1, &c); y += rows;
        }
    }
    Barriers(up_cmd()).add(dst, final_use);
}
void gpu_once(const std::function<void(VkCommandBuffer)>& fn) { fn(up_cmd()); upload_flush(); }
bool img_read(Image& src, u32 mip, std::vector<u8>& out) {
    bool bc; u32 bb = format_block_bytes(src.fmt, bc); u32 w = std::max(1u, src.w >> mip), h = std::max(1u, src.h_ >> mip); u64 size = (u64)w * h * bb; if (bc) return false;
    Buffer b = buf_create(size, Mem::Readback, "readback"); Use old = src.state;
    gpu_once([&](VkCommandBuffer c) {
        Barriers(c).buffers(VK_PIPELINE_STAGE_2_ALL_TRANSFER_BIT, VK_ACCESS_2_TRANSFER_WRITE_BIT, VK_PIPELINE_STAGE_2_ALL_TRANSFER_BIT, VK_ACCESS_2_TRANSFER_WRITE_BIT).add(src, use::copy_src);      // the readback memory may have served an earlier copy
        VkBufferImageCopy r{}; r.imageSubresource = {src.aspect, mip, 0, 1}; r.imageExtent = {w, h, 1}; vk.CmdCopyImageToBuffer(c, src.h, VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL, b.h, 1, &r);
        Barriers(c).buffers(VK_PIPELINE_STAGE_2_ALL_TRANSFER_BIT, VK_ACCESS_2_TRANSFER_WRITE_BIT, VK_PIPELINE_STAGE_2_HOST_BIT, VK_ACCESS_2_HOST_READ_BIT).add(src, old.layout == VK_IMAGE_LAYOUT_UNDEFINED ? use::sample : old);
    });
    out.assign(b.map, b.map + size); buf_destroy(b); return true;
}

// ---- swapchain -------------------------------------------------------------------------------------------------------------------
Swapchain swap; extern void* g_window;
static void swap_free_images() { for (Image& i : swap.images) i = {}; swap.images.clear(); for (VkSemaphore s : swap.done) vk.DestroySemaphore(gpu.dev, s, nullptr); swap.done.clear(); }
void swapchain_destroy() { swap_free_images(); if (swap.h) vk.DestroySwapchainKHR(gpu.dev, swap.h, nullptr); if (swap.surface) vk.DestroySurfaceKHR(gpu.inst, swap.surface, nullptr); swap = {}; }
static bool swapchain_build() {
    int pw = 0, ph = 0; sdl_window_pixels(g_window, pw, ph); if (pw <= 0 || ph <= 0) return false;
    if (pw != swap.asked_w || ph != swap.asked_h) swap.complained = false;
    swap.asked_w = pw; swap.asked_h = ph; gpu_wait_idle(); VkSurfaceCapabilitiesKHR cap{}; VkResult r = swap.surface ? vk.GetPhysicalDeviceSurfaceCapabilitiesKHR(gpu.phys, swap.surface, &cap) : VK_ERROR_SURFACE_LOST_KHR;
    if (r == VK_ERROR_SURFACE_LOST_KHR) {                   // the desktop took the window surface away (monitor unplugged, driver reset): make a new one
        swap_free_images(); if (swap.h) vk.DestroySwapchainKHR(gpu.dev, swap.h, nullptr); swap.h = VK_NULL_HANDLE; if (swap.surface) vk.DestroySurfaceKHR(gpu.inst, swap.surface, nullptr);
        swap.surface = sdl_vulkan_surface(g_window, gpu.inst); if (!swap.surface) return false; VkBool32 ok = VK_FALSE; vk.GetPhysicalDeviceSurfaceSupportKHR(gpu.phys, gpu.family, swap.surface, &ok); if (!ok) return false;
        r = vk.GetPhysicalDeviceSurfaceCapabilitiesKHR(gpu.phys, swap.surface, &cap);
    }
    if (r != VK_SUCCESS) return false;
    VkExtent2D e = cap.currentExtent; if (e.width == ~0u) e = {std::clamp((u32)pw, cap.minImageExtent.width, cap.maxImageExtent.width), std::clamp((u32)ph, cap.minImageExtent.height, cap.maxImageExtent.height)};
    if (!e.width || !e.height) return false;
    u32 n = 0; vk.GetPhysicalDeviceSurfaceFormatsKHR(gpu.phys, swap.surface, &n, nullptr); std::vector<VkSurfaceFormatKHR> fm(n); vk.GetPhysicalDeviceSurfaceFormatsKHR(gpu.phys, swap.surface, &n, fm.data()); if (fm.empty()) return false;
    VkSurfaceFormatKHR sf = fm[0]; for (auto& f : fm) if (f.colorSpace == VK_COLOR_SPACE_SRGB_NONLINEAR_KHR && (f.format == VK_FORMAT_B8G8R8A8_UNORM || f.format == VK_FORMAT_R8G8B8A8_UNORM)) { sf = f; break; }     // the picture is already sRGB encoded, so a plain UNORM image is right
    vk.GetPhysicalDeviceSurfacePresentModesKHR(gpu.phys, swap.surface, &n, nullptr); std::vector<VkPresentModeKHR> pm(n); vk.GetPhysicalDeviceSurfacePresentModesKHR(gpu.phys, swap.surface, &n, pm.data());
    auto has = [&](VkPresentModeKHR m) { return std::find(pm.begin(), pm.end(), m) != pm.end(); }; VkPresentModeKHR mode = VK_PRESENT_MODE_FIFO_KHR; if (!swap.vsync) mode = has(VK_PRESENT_MODE_MAILBOX_KHR) ? VK_PRESENT_MODE_MAILBOX_KHR : has(VK_PRESENT_MODE_IMMEDIATE_KHR) ? VK_PRESENT_MODE_IMMEDIATE_KHR : mode;
    VkSwapchainCreateInfoKHR ci{VK_STRUCTURE_TYPE_SWAPCHAIN_CREATE_INFO_KHR}; ci.surface = swap.surface; ci.minImageCount = std::max(3u, cap.minImageCount); if (cap.maxImageCount) ci.minImageCount = std::min(ci.minImageCount, cap.maxImageCount);
    ci.imageFormat = sf.format; ci.imageColorSpace = sf.colorSpace; ci.imageExtent = e; ci.imageArrayLayers = 1; ci.imageUsage = VK_IMAGE_USAGE_TRANSFER_DST_BIT; ci.imageSharingMode = VK_SHARING_MODE_EXCLUSIVE; ci.preTransform = cap.currentTransform;
    ci.compositeAlpha = (cap.supportedCompositeAlpha & VK_COMPOSITE_ALPHA_OPAQUE_BIT_KHR) ? VK_COMPOSITE_ALPHA_OPAQUE_BIT_KHR : (VkCompositeAlphaFlagBitsKHR)(cap.supportedCompositeAlpha & (~cap.supportedCompositeAlpha + 1)); ci.presentMode = mode; ci.clipped = VK_TRUE; ci.oldSwapchain = swap.h;
    VkSwapchainKHR old = swap.h, h = VK_NULL_HANDLE; r = vk.CreateSwapchainKHR(gpu.dev, &ci, nullptr, &h); swap_free_images(); if (old) vk.DestroySwapchainKHR(gpu.dev, old, nullptr); swap.h = h;
    if (r != VK_SUCCESS) { swap.h = VK_NULL_HANDLE; if (!swap.failed) LOGW("no pictures for the window: %s", vk_result_name(r)); swap.failed = true; return false; }      // tried again in every frame, said once
    swap.failed = false;
    swap.fmt = sf.format; swap.w = e.width; swap.h_ = e.height; vk.GetSwapchainImagesKHR(gpu.dev, swap.h, &n, nullptr); std::vector<VkImage> im(n); vk.GetSwapchainImagesKHR(gpu.dev, swap.h, &n, im.data());
    for (VkImage i : im) { Image x; x.h = i; x.fmt = sf.format; x.w = e.width; x.h_ = e.height; x.aspect = VK_IMAGE_ASPECT_COLOR_BIT; x.name = "swapchain"; swap.images.push_back(x); swap.done.push_back(make_semaphore(false)); }
    LOGI("window %ux%u, %u images, %s", e.width, e.height, n, mode == VK_PRESENT_MODE_FIFO_KHR ? "vsync" : mode == VK_PRESENT_MODE_MAILBOX_KHR ? "mailbox" : "immediate"); swap.stale = false; return true;
}
// "Suboptimal" pictures still arrive. One rebuild per window size is worth a try; a driver that keeps saying it must not make us start over in every frame.
static void suboptimal() { if (!swap.complained) swap.stale = swap.complained = true; }
bool swapchain_acquire(Frame& f, u32& index) {
    int pw = 0, ph = 0; sdl_window_pixels(g_window, pw, ph); if (pw != swap.asked_w || ph != swap.asked_h) swap.stale = true;      // Wayland never reports a new size by itself
    for (int attempt = 0; attempt < 3; attempt++) {
        if ((swap.stale || !swap.h) && !swapchain_build()) return false;
        VkResult r = vk.AcquireNextImageKHR(gpu.dev, swap.h, 200000000ull, f.acquired, VK_NULL_HANDLE, &index);      // 0.2 s: a window on a hidden workspace gives no images back, and the game behind it has to go on for the other player
        if (r == VK_SUCCESS) return true;
        if (r == VK_SUBOPTIMAL_KHR) { suboptimal(); return true; }
        if (r == VK_ERROR_OUT_OF_DATE_KHR || r == VK_ERROR_SURFACE_LOST_KHR) { swap.stale = true; continue; }
        if (r == VK_TIMEOUT || r == VK_NOT_READY) return false;
        VK_CHECK(r); return false;
    }
    return false;
}
void swapchain_present(u32 index) {
    VkPresentInfoKHR pi{VK_STRUCTURE_TYPE_PRESENT_INFO_KHR}; pi.waitSemaphoreCount = 1; pi.pWaitSemaphores = &swap.done[index]; pi.swapchainCount = 1; pi.pSwapchains = &swap.h; pi.pImageIndices = &index;
    VkResult r = vk.QueuePresentKHR(gpu.queue, &pi); if (r == VK_SUBOPTIMAL_KHR) suboptimal(); else if (r == VK_ERROR_OUT_OF_DATE_KHR || r == VK_ERROR_SURFACE_LOST_KHR) swap.stale = true; else VK_CHECK(r);
}
} // namespace bf
