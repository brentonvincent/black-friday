// The only file that touches SDL: window surface creation. Every function used here exists since SDL 3.2.0.
#include "gfx/vk.h"
#include <SDL3/SDL_error.h>
#include <SDL3/SDL_video.h>
#include <SDL3/SDL_vulkan.h>
namespace bf {
bool sdl_vulkan_extensions(std::vector<const char*>& out) {
    Uint32 n = 0; char const* const* e = SDL_Vulkan_GetInstanceExtensions(&n); if (!e) { LOGE("the window system has no Vulkan support: %s", SDL_GetError()); return false; }
    out.insert(out.end(), e, e + n); return true;
}
VkSurfaceKHR sdl_vulkan_surface(void* window, VkInstance inst) {
    VkSurfaceKHR s = VK_NULL_HANDLE; if (!SDL_Vulkan_CreateSurface((SDL_Window*)window, inst, nullptr, &s)) { LOGE("could not connect Vulkan to the window: %s", SDL_GetError()); return VK_NULL_HANDLE; }
    return s;
}
void sdl_window_pixels(void* window, int& w, int& h) { w = h = 0; SDL_GetWindowSizeInPixels((SDL_Window*)window, &w, &h); }
} // namespace bf
