// Lets Hyprland run as a window of sway, for tests only (loaded with LD_PRELOAD by ../wayland.sh). Hyprland asks its parent for version 6 of xdg_wm_base, sway 1.12 has version 5, and
// asking for more than there is ends the connection. Version 6 only adds "this window is not visible now", which nobody needs here: so the wish is cut down to 5.
#define _GNU_SOURCE
#include <dlfcn.h>
#include <stdarg.h>
#include <string.h>
#include <wayland-client-core.h>
#include <wayland-util.h>
struct wl_proxy* wl_proxy_marshal_flags(struct wl_proxy* p, uint32_t op, const struct wl_interface* iface, uint32_t version, uint32_t flags, ...) {
    static struct wl_proxy* (*real)(struct wl_proxy*, uint32_t, const struct wl_interface*, uint32_t, uint32_t, union wl_argument*);
    if (!real) real = dlsym(RTLD_NEXT, "wl_proxy_marshal_array_flags");
    const struct wl_interface* self = *(const struct wl_interface* const*)p; union wl_argument a[20]; int n = 0; va_list v; va_start(v, flags);
    for (const char* s = self->methods[op].signature; *s && n < 20; s++) switch (*s) {
        case 'i': a[n++].i = va_arg(v, int32_t); break;
        case 'u': a[n++].u = va_arg(v, uint32_t); break;
        case 'f': a[n++].f = va_arg(v, wl_fixed_t); break;
        case 's': a[n++].s = va_arg(v, const char*); break;
        case 'o': a[n++].o = va_arg(v, struct wl_object*); break;
        case 'n': a[n++].o = va_arg(v, struct wl_object*); break;
        case 'a': a[n++].a = va_arg(v, struct wl_array*); break;
        case 'h': a[n++].h = va_arg(v, int32_t); break;
        default: break;                                                 // '?' and the version number in front
    }
    va_end(v);
    if (op == 0 && n == 4 && !strcmp(self->name, "wl_registry") && a[1].s && !strcmp(a[1].s, "xdg_wm_base") && a[2].u > 5) version = a[2].u = 5;
    return real(p, op, iface, version, flags, a);
}
