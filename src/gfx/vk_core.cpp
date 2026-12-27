// Vulkan start-up: loader, instance, choosing the graphics card, device, queue, debug output.
#include "gfx/vk.h"
#include <cstdlib>
#include <dlfcn.h>
namespace bf {
VkFns vk; Gpu gpu;
static void* g_lib = nullptr;

const char* vk_result_name(VkResult r) {
    switch (r) {
        case VK_SUCCESS: return "ok"; case VK_NOT_READY: return "not ready"; case VK_TIMEOUT: return "timeout"; case VK_SUBOPTIMAL_KHR: return "suboptimal";
        case VK_ERROR_OUT_OF_HOST_MEMORY: return "out of system memory"; case VK_ERROR_OUT_OF_DEVICE_MEMORY: return "out of video memory"; case VK_ERROR_DEVICE_LOST: return "graphics card stopped responding";
        case VK_ERROR_INITIALIZATION_FAILED: return "initialization failed"; case VK_ERROR_LAYER_NOT_PRESENT: return "layer not present"; case VK_ERROR_EXTENSION_NOT_PRESENT: return "extension not present";
        case VK_ERROR_FEATURE_NOT_PRESENT: return "feature not present"; case VK_ERROR_INCOMPATIBLE_DRIVER: return "incompatible driver"; case VK_ERROR_OUT_OF_DATE_KHR: return "swapchain out of date"; case VK_ERROR_SURFACE_LOST_KHR: return "surface lost";
        default: return "error";
    }
}
void vk_failed(VkResult r, const char* what, const char* file, int line) {
    if (r == VK_ERROR_DEVICE_LOST) gpu_lost(what);
    if (r == VK_ERROR_OUT_OF_DEVICE_MEMORY || r == VK_ERROR_OUT_OF_HOST_MEMORY) fatal("Not enough %s memory (%s, %s:%d). Close other programs or lower the texture setting.", r == VK_ERROR_OUT_OF_DEVICE_MEMORY ? "video" : "system", what, file, line);
    LOGE("vulkan %s (%d): %s at %s:%d", vk_result_name(r), (int)r, what, file, line);
}

static VKAPI_ATTR VkBool32 VKAPI_CALL on_debug(VkDebugUtilsMessageSeverityFlagBitsEXT sev, VkDebugUtilsMessageTypeFlagsEXT, const VkDebugUtilsMessengerCallbackDataEXT* d, void*) {
    static u32 shown = 0;
    if (sev < VK_DEBUG_UTILS_MESSAGE_SEVERITY_WARNING_BIT_EXT) return VK_FALSE;
    bool err = sev >= VK_DEBUG_UTILS_MESSAGE_SEVERITY_ERROR_BIT_EXT; if (err) gpu.validation_errors++;
    if (shown++ < 40) log_write(err ? LogLevel::Error : LogLevel::Warn, "validation: %.1800s", d->pMessage);
    return VK_FALSE;
}

static bool load_library() {
    if (g_lib) return true;
    g_lib = dlopen("libvulkan.so.1", RTLD_NOW | RTLD_LOCAL); if (!g_lib) { LOGE("Vulkan is not installed (libvulkan.so.1 not found). Install the package vulkan-icd-loader."); return false; }
    vk.GetInstanceProcAddr = (PFN_vkGetInstanceProcAddr)dlsym(g_lib, "vkGetInstanceProcAddr"); if (!vk.GetInstanceProcAddr) { LOGE("libvulkan.so.1 is damaged"); return false; }
#define X(n) vk.n = (PFN_vk##n)vk.GetInstanceProcAddr(nullptr, "vk" #n);
    BF_VK_GLOBAL(X)
#undef X
    return vk.CreateInstance && vk.EnumerateInstanceVersion;
}
static bool has_ext(const std::vector<VkExtensionProperties>& v, const char* n) { for (auto& e : v) if (!std::strcmp(e.extensionName, n)) return true; return false; }

// Everything the renderer cannot work without. Returns the first missing piece, or nullptr when the card is fine.
static const char* missing_feature(VkPhysicalDevice p) {
    VkPhysicalDeviceVulkan13Features f13{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_VULKAN_1_3_FEATURES}; VkPhysicalDeviceVulkan12Features f12{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_VULKAN_1_2_FEATURES, &f13};
    VkPhysicalDeviceVulkan11Features f11{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_VULKAN_1_1_FEATURES, &f12}; VkPhysicalDeviceFeatures2 f{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_FEATURES_2, &f11}; vk.GetPhysicalDeviceFeatures2(p, &f);
#define NEED(s, m) if (!s.m) return #m;
    NEED(f.features, multiDrawIndirect) NEED(f.features, drawIndirectFirstInstance) NEED(f.features, samplerAnisotropy) NEED(f.features, shaderInt64) NEED(f.features, shaderInt16) NEED(f.features, textureCompressionBC)
    NEED(f.features, shaderStorageImageWriteWithoutFormat) NEED(f.features, shaderStorageImageReadWithoutFormat) NEED(f.features, independentBlend) NEED(f.features, depthClamp) NEED(f.features, fragmentStoresAndAtomics)
    NEED(f11, storageBuffer16BitAccess) NEED(f12, drawIndirectCount) NEED(f12, storageBuffer8BitAccess) NEED(f12, shaderSampledImageArrayNonUniformIndexing) NEED(f12, descriptorBindingSampledImageUpdateAfterBind)
    NEED(f12, descriptorBindingStorageImageUpdateAfterBind) NEED(f12, descriptorBindingPartiallyBound) NEED(f12, descriptorBindingUpdateUnusedWhilePending) NEED(f12, runtimeDescriptorArray) NEED(f12, samplerFilterMinmax)
    NEED(f12, scalarBlockLayout) NEED(f12, timelineSemaphore) NEED(f12, bufferDeviceAddress) NEED(f12, hostQueryReset) NEED(f13, synchronization2) NEED(f13, dynamicRendering) NEED(f13, maintenance4) NEED(f13, shaderDemoteToHelperInvocation)
#undef NEED
    return nullptr;
}

static bool pick_device(VkSurfaceKHR surface) {
    u32 n = 0; vk.EnumeratePhysicalDevices(gpu.inst, &n, nullptr); std::vector<VkPhysicalDevice> list(n); vk.EnumeratePhysicalDevices(gpu.inst, &n, list.data()); list.resize(n);
    if (const char* mb = std::getenv("BF_VRAM_MB")) gpu.vram_limit = (u64)std::max(0, std::atoi(mb)) << 20;
    const char* want = std::getenv("BF_GPU"); i64 best = -1;     // BF_GPU=<part of a name> forces a card (testing on laptops with two)
    for (VkPhysicalDevice p : list) {
        VkPhysicalDeviceProperties2 pr{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_PROPERTIES_2}; vk.GetPhysicalDeviceProperties2(p, &pr); const auto& q = pr.properties;
        if (q.apiVersion < VK_API_VERSION_1_3) { LOGI("skipping %s: driver only supports Vulkan %u.%u", q.deviceName, VK_API_VERSION_MAJOR(q.apiVersion), VK_API_VERSION_MINOR(q.apiVersion)); continue; }
        if (const char* m = missing_feature(p)) { LOGI("skipping %s: no %s", q.deviceName, m); continue; }
        u32 fc = 0; vk.GetPhysicalDeviceQueueFamilyProperties(p, &fc, nullptr); std::vector<VkQueueFamilyProperties> fam(fc); vk.GetPhysicalDeviceQueueFamilyProperties(p, &fc, fam.data()); i32 family = -1;
        for (u32 i = 0; i < fc && family < 0; i++) {
            VkBool32 ok = VK_TRUE; if (surface) vk.GetPhysicalDeviceSurfaceSupportKHR(p, i, surface, &ok);
            if (ok && (fam[i].queueFlags & VK_QUEUE_GRAPHICS_BIT) && (fam[i].queueFlags & VK_QUEUE_COMPUTE_BIT)) family = (i32)i;
        }
        if (family < 0) { LOGI("skipping %s: it cannot show pictures in this window", q.deviceName); continue; }
        u32 xc = 0; vk.EnumerateDeviceExtensionProperties(p, nullptr, &xc, nullptr); std::vector<VkExtensionProperties> ext(xc); vk.EnumerateDeviceExtensionProperties(p, nullptr, &xc, ext.data());
        VkPhysicalDeviceMemoryProperties2 mp{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_MEMORY_PROPERTIES_2}; vk.GetPhysicalDeviceMemoryProperties2(p, &mp); u64 vram = 0;
        for (u32 i = 0; i < mp.memoryProperties.memoryHeapCount; i++) if (mp.memoryProperties.memoryHeaps[i].flags & VK_MEMORY_HEAP_DEVICE_LOCAL_BIT) vram = std::max<u64>(vram, mp.memoryProperties.memoryHeaps[i].size);
        // A real card always beats a processor pretending to be one; discrete beats integrated; ray tracing hardware and memory break ties.
        i64 score = q.deviceType == VK_PHYSICAL_DEVICE_TYPE_DISCRETE_GPU ? 3000000 : q.deviceType == VK_PHYSICAL_DEVICE_TYPE_INTEGRATED_GPU ? 2000000 : q.deviceType == VK_PHYSICAL_DEVICE_TYPE_VIRTUAL_GPU ? 1000000 : 0;
        score += has_ext(ext, VK_KHR_RAY_QUERY_EXTENSION_NAME) ? 500000 : 0; score += (i64)std::min<u64>(vram >> 20, 400000); if (want && *want && std::strstr(q.deviceName, want)) score += 10000000;
        LOGI("graphics card: %s, %llu MB%s", q.deviceName, (unsigned long long)(vram >> 20), has_ext(ext, VK_KHR_RAY_QUERY_EXTENSION_NAME) ? ", ray tracing" : "");
        if (score > best) { best = score; gpu.phys = p; gpu.family = (u32)family; gpu.props = q; gpu.mem = mp.memoryProperties; }
    }
    if (best < 0) { LOGE("No graphics card with Vulkan 1.3 found. Update the graphics driver (nvidia-utils or vulkan-radeon)."); return false; }
    if (gpu.props.deviceType == VK_PHYSICAL_DEVICE_TYPE_CPU) LOGW("only a software renderer is available; this will be very slow");
    LOGI("using %s (driver %u.%u, Vulkan %u.%u.%u)", gpu.props.deviceName, gpu.props.driverVersion >> 22, (gpu.props.driverVersion >> 14) & 0xff, VK_API_VERSION_MAJOR(gpu.props.apiVersion), VK_API_VERSION_MINOR(gpu.props.apiVersion), VK_API_VERSION_PATCH(gpu.props.apiVersion));
    return true;
}

static bool create_device(bool present) {
    u32 xc = 0; vk.EnumerateDeviceExtensionProperties(gpu.phys, nullptr, &xc, nullptr); std::vector<VkExtensionProperties> ext(xc); vk.EnumerateDeviceExtensionProperties(gpu.phys, nullptr, &xc, ext.data());
    std::vector<const char*> on; if (present) on.push_back(VK_KHR_SWAPCHAIN_EXTENSION_NAME);
    if ((gpu.mem_budget = has_ext(ext, VK_EXT_MEMORY_BUDGET_EXTENSION_NAME))) on.push_back(VK_EXT_MEMORY_BUDGET_EXTENSION_NAME);

    VkPhysicalDeviceRayTracingPositionFetchFeaturesKHR s_pf{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_RAY_TRACING_POSITION_FETCH_FEATURES_KHR}; VkPhysicalDeviceRayQueryFeaturesKHR s_rq{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_RAY_QUERY_FEATURES_KHR, &s_pf};
    VkPhysicalDeviceAccelerationStructureFeaturesKHR s_as{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_ACCELERATION_STRUCTURE_FEATURES_KHR, &s_rq}; VkPhysicalDeviceVulkan12Features s12{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_VULKAN_1_2_FEATURES, &s_as};
    VkPhysicalDeviceVulkan11Features s11{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_VULKAN_1_1_FEATURES, &s12}; VkPhysicalDeviceFeatures2 have{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_FEATURES_2, &s11}; vk.GetPhysicalDeviceFeatures2(gpu.phys, &have);
    gpu.rt = has_ext(ext, VK_KHR_ACCELERATION_STRUCTURE_EXTENSION_NAME) && has_ext(ext, VK_KHR_RAY_QUERY_EXTENSION_NAME) && has_ext(ext, VK_KHR_DEFERRED_HOST_OPERATIONS_EXTENSION_NAME) && s_as.accelerationStructure && s_rq.rayQuery;
    gpu.rt_position_fetch = gpu.rt && has_ext(ext, VK_KHR_RAY_TRACING_POSITION_FETCH_EXTENSION_NAME) && s_pf.rayTracingPositionFetch;
    if (gpu.rt) { on.push_back(VK_KHR_ACCELERATION_STRUCTURE_EXTENSION_NAME); on.push_back(VK_KHR_RAY_QUERY_EXTENSION_NAME); on.push_back(VK_KHR_DEFERRED_HOST_OPERATIONS_EXTENSION_NAME); }
    if (gpu.rt_position_fetch) on.push_back(VK_KHR_RAY_TRACING_POSITION_FETCH_EXTENSION_NAME);

    void* chain = nullptr;                                  // only what is used gets switched on
    VkPhysicalDeviceRayTracingPositionFetchFeaturesKHR f_pf{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_RAY_TRACING_POSITION_FETCH_FEATURES_KHR}; f_pf.rayTracingPositionFetch = VK_TRUE;
    VkPhysicalDeviceRayQueryFeaturesKHR f_rq{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_RAY_QUERY_FEATURES_KHR}; f_rq.rayQuery = VK_TRUE;
    VkPhysicalDeviceAccelerationStructureFeaturesKHR f_as{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_ACCELERATION_STRUCTURE_FEATURES_KHR}; f_as.accelerationStructure = VK_TRUE;
    if (gpu.rt_position_fetch) { f_pf.pNext = chain; chain = &f_pf; }
    if (gpu.rt) { f_rq.pNext = chain; chain = &f_rq; f_as.pNext = chain; chain = &f_as; }
    VkPhysicalDeviceVulkan13Features f13{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_VULKAN_1_3_FEATURES, chain}; f13.synchronization2 = f13.dynamicRendering = f13.maintenance4 = f13.shaderDemoteToHelperInvocation = VK_TRUE;
    VkPhysicalDeviceVulkan12Features f12{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_VULKAN_1_2_FEATURES, &f13};
    f12.drawIndirectCount = f12.storageBuffer8BitAccess = f12.descriptorIndexing = f12.shaderSampledImageArrayNonUniformIndexing = f12.descriptorBindingSampledImageUpdateAfterBind = f12.descriptorBindingStorageImageUpdateAfterBind = VK_TRUE;
    f12.descriptorBindingPartiallyBound = f12.descriptorBindingUpdateUnusedWhilePending = f12.runtimeDescriptorArray = f12.samplerFilterMinmax = f12.scalarBlockLayout = f12.timelineSemaphore = f12.bufferDeviceAddress = f12.hostQueryReset = VK_TRUE;
    f12.shaderFloat16 = s12.shaderFloat16; f12.shaderInt8 = s12.shaderInt8; f12.shaderStorageImageArrayNonUniformIndexing = s12.shaderStorageImageArrayNonUniformIndexing;
    VkPhysicalDeviceVulkan11Features f11{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_VULKAN_1_1_FEATURES, &f12}; f11.storageBuffer16BitAccess = VK_TRUE; f11.shaderDrawParameters = s11.shaderDrawParameters;
    VkPhysicalDeviceFeatures2 f{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_FEATURES_2, &f11}; auto& c = f.features;
    c.multiDrawIndirect = c.drawIndirectFirstInstance = c.samplerAnisotropy = c.shaderInt64 = c.shaderInt16 = c.textureCompressionBC = c.shaderStorageImageWriteWithoutFormat = c.shaderStorageImageReadWithoutFormat = c.independentBlend = c.depthClamp = c.fragmentStoresAndAtomics = VK_TRUE;
    c.shaderStorageImageExtendedFormats = have.features.shaderStorageImageExtendedFormats; c.imageCubeArray = have.features.imageCubeArray;

    f32 prio = 1.f; VkDeviceQueueCreateInfo q{VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO}; q.queueFamilyIndex = gpu.family; q.queueCount = 1; q.pQueuePriorities = &prio;
    VkDeviceCreateInfo ci{VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO, &f}; ci.queueCreateInfoCount = 1; ci.pQueueCreateInfos = &q; ci.enabledExtensionCount = (u32)on.size(); ci.ppEnabledExtensionNames = on.data();
    VkResult r = vk.CreateDevice(gpu.phys, &ci, nullptr, &gpu.dev); if (r != VK_SUCCESS) { LOGE("could not open the graphics card: %s", vk_result_name(r)); return false; }
#define X(n) vk.n = (PFN_vk##n)vk.GetDeviceProcAddr(gpu.dev, "vk" #n); if (!vk.n) { LOGE("driver has no vk" #n); return false; }
    BF_VK_DEVICE(X)
#undef X
#define X(n) vk.n = (PFN_vk##n)vk.GetDeviceProcAddr(gpu.dev, "vk" #n);
    BF_VK_DEVICE_OPT(X)
#undef X
    if (!gpu.debug_utils) { vk.SetDebugUtilsObjectNameEXT = nullptr; vk.CmdBeginDebugUtilsLabelEXT = nullptr; vk.CmdEndDebugUtilsLabelEXT = nullptr; }
    vk.GetDeviceQueue(gpu.dev, gpu.family, 0, &gpu.queue); gpu.tick_ns = gpu.props.limits.timestampPeriod;
    if (gpu.rt) {
        VkPhysicalDeviceAccelerationStructurePropertiesKHR ap{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_ACCELERATION_STRUCTURE_PROPERTIES_KHR}; VkPhysicalDeviceProperties2 pr{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_PROPERTIES_2, &ap}; vk.GetPhysicalDeviceProperties2(gpu.phys, &pr);
        gpu.rt_scratch_align = ap.minAccelerationStructureScratchOffsetAlignment; gpu.rt_max_instances = (u32)std::min<u64>(ap.maxInstanceCount, 0xffffffffu);
    }
    return true;
}

bool gpu_init(void* window, bool validation, VkSurfaceKHR* out_surface) {
    if (!load_library()) return false;
    u32 ver = 0; vk.EnumerateInstanceVersion(&ver); if (ver < VK_API_VERSION_1_3) { LOGE("the Vulkan loader is too old (%u.%u), 1.3 is needed", VK_API_VERSION_MAJOR(ver), VK_API_VERSION_MINOR(ver)); return false; }
#if defined(BF_DEV_DATA_DIR) && !defined(BF_RELEASE)
    if (validation) setenv("VK_ADD_LAYER_PATH", BF_DEV_DATA_DIR "/../tools/vklayer", 0);   // development builds find the validation layer by themselves
#endif
    u32 lc = 0; vk.EnumerateInstanceLayerProperties(&lc, nullptr); std::vector<VkLayerProperties> layers(lc); vk.EnumerateInstanceLayerProperties(&lc, layers.data());
    const char* vl = "VK_LAYER_KHRONOS_validation"; bool have_vl = false; for (auto& l : layers) have_vl |= !std::strcmp(l.layerName, vl);
    if (validation && !have_vl) { LOGW("validation was asked for but the layer is not available"); validation = false; }
    gpu.validation = validation;
    u32 xc = 0; vk.EnumerateInstanceExtensionProperties(nullptr, &xc, nullptr); std::vector<VkExtensionProperties> ext(xc); vk.EnumerateInstanceExtensionProperties(nullptr, &xc, ext.data());
    std::vector<const char*> on; if (window && !sdl_vulkan_extensions(on)) return false;
    gpu.debug_utils = validation || (has_ext(ext, VK_EXT_DEBUG_UTILS_EXTENSION_NAME) && std::getenv("BF_LABELS"));   // names cost a little, so normal players run without them
    if (gpu.debug_utils) on.push_back(VK_EXT_DEBUG_UTILS_EXTENSION_NAME);

    VkApplicationInfo app{VK_STRUCTURE_TYPE_APPLICATION_INFO}; app.pApplicationName = "Black Friday"; app.pEngineName = "Black Friday"; app.apiVersion = VK_API_VERSION_1_3;
    VkDebugUtilsMessengerCreateInfoEXT dbg{VK_STRUCTURE_TYPE_DEBUG_UTILS_MESSENGER_CREATE_INFO_EXT}; dbg.messageSeverity = VK_DEBUG_UTILS_MESSAGE_SEVERITY_WARNING_BIT_EXT | VK_DEBUG_UTILS_MESSAGE_SEVERITY_ERROR_BIT_EXT;
    dbg.messageType = VK_DEBUG_UTILS_MESSAGE_TYPE_GENERAL_BIT_EXT | VK_DEBUG_UTILS_MESSAGE_TYPE_VALIDATION_BIT_EXT | VK_DEBUG_UTILS_MESSAGE_TYPE_PERFORMANCE_BIT_EXT; dbg.pfnUserCallback = on_debug;
    VkValidationFeatureEnableEXT fe[2] = {VK_VALIDATION_FEATURE_ENABLE_SYNCHRONIZATION_VALIDATION_EXT, VK_VALIDATION_FEATURE_ENABLE_GPU_ASSISTED_EXT};
    VkValidationFeaturesEXT vf{VK_STRUCTURE_TYPE_VALIDATION_FEATURES_EXT, &dbg}; vf.enabledValidationFeatureCount = std::getenv("BF_GPU_ASSISTED") ? 2 : 1; vf.pEnabledValidationFeatures = fe;
    VkInstanceCreateInfo ci{VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO, validation ? &vf : nullptr}; ci.pApplicationInfo = &app; ci.enabledExtensionCount = (u32)on.size(); ci.ppEnabledExtensionNames = on.data();
    if (validation) { ci.enabledLayerCount = 1; ci.ppEnabledLayerNames = &vl; }
    VkResult r = vk.CreateInstance(&ci, nullptr, &gpu.inst); if (r != VK_SUCCESS) { LOGE("could not start Vulkan: %s", vk_result_name(r)); return false; }
#define X(n) vk.n = (PFN_vk##n)vk.GetInstanceProcAddr(gpu.inst, "vk" #n); if (!vk.n) { LOGE("Vulkan has no vk" #n); return false; }
    BF_VK_INSTANCE(X)
#undef X
#define X(n) vk.n = (PFN_vk##n)vk.GetInstanceProcAddr(gpu.inst, "vk" #n);
    BF_VK_INSTANCE_OPT(X)
#undef X
    if (validation && vk.CreateDebugUtilsMessengerEXT) vk.CreateDebugUtilsMessengerEXT(gpu.inst, &dbg, nullptr, &gpu.messenger);
    VkSurfaceKHR surf = VK_NULL_HANDLE; if (window) { surf = sdl_vulkan_surface(window, gpu.inst); if (!surf) return false; }
    if (!pick_device(surf) || !create_device(surf != VK_NULL_HANDLE)) return false;
    for (u32 i = 0; i < gpu.mem.memoryTypeCount; i++) {
        auto fl = gpu.mem.memoryTypes[i].propertyFlags; constexpr auto want = VK_MEMORY_PROPERTY_DEVICE_LOCAL_BIT | VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT | VK_MEMORY_PROPERTY_HOST_COHERENT_BIT;
        if ((fl & want) == want) gpu.rebar_bytes = std::max<u64>(gpu.rebar_bytes, gpu.mem.memoryHeaps[gpu.mem.memoryTypes[i].heapIndex].size);
    }
    if (out_surface) *out_surface = surf;
    return true;
}
void gpu_wait_idle() { if (!gpu.dev) return; frames_wait(); vk.DeviceWaitIdle(gpu.dev); }      // the second call only waits for the window system
void gpu_shutdown() {
    if (gpu.dev) vk.DestroyDevice(gpu.dev, nullptr);
    if (gpu.messenger && vk.DestroyDebugUtilsMessengerEXT) vk.DestroyDebugUtilsMessengerEXT(gpu.inst, gpu.messenger, nullptr);
    if (gpu.inst) vk.DestroyInstance(gpu.inst, nullptr);
    gpu = {};                                               // the library stays loaded: some drivers do not survive being unloaded
}
void vk_name(VkObjectType type, u64 handle, const char* name) {
    if (!gpu.debug_utils || !vk.SetDebugUtilsObjectNameEXT || !name || !handle) return;
    VkDebugUtilsObjectNameInfoEXT i{VK_STRUCTURE_TYPE_DEBUG_UTILS_OBJECT_NAME_INFO_EXT}; i.objectType = type; i.objectHandle = handle; i.pObjectName = name; vk.SetDebugUtilsObjectNameEXT(gpu.dev, &i);
}
} // namespace bf
