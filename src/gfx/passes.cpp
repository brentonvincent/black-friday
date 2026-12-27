// The 3D passes in the order they run. Every pass takes its inputs through Globals or push constants and states its barriers itself.
#include "gfx/internal.h"
namespace bf {
constexpr VkPipelineStageFlags2 S_COMP = VK_PIPELINE_STAGE_2_COMPUTE_SHADER_BIT, S_VERT = VK_PIPELINE_STAGE_2_VERTEX_SHADER_BIT, S_FRAG = VK_PIPELINE_STAGE_2_FRAGMENT_SHADER_BIT, S_IND = VK_PIPELINE_STAGE_2_DRAW_INDIRECT_BIT, S_COPY = VK_PIPELINE_STAGE_2_ALL_TRANSFER_BIT;
constexpr VkAccessFlags2 A_R = VK_ACCESS_2_SHADER_READ_BIT, A_W = VK_ACCESS_2_SHADER_WRITE_BIT, A_IND = VK_ACCESS_2_INDIRECT_COMMAND_READ_BIT, A_CW = VK_ACCESS_2_TRANSFER_WRITE_BIT;
constexpr u32 COUNT_WORDS = VIEW_COUNT * BUCKET_COUNT + VIEW_COUNT * 2;       // draws per view and bucket, then triangles and instances per view

void pass_upload(FrameCtx& f) {                             // this frame's moving instances go behind the map's instances
    VkCommandBuffer c = f.cmd; Barriers(c).buffers(VK_PIPELINE_STAGE_2_ALL_COMMANDS_BIT, VK_ACCESS_2_MEMORY_WRITE_BIT, VK_PIPELINE_STAGE_2_ALL_COMMANDS_BIT, VK_ACCESS_2_MEMORY_READ_BIT | VK_ACCESS_2_MEMORY_WRITE_BIT);      // the tables are shared by both frames in flight
    if (!f.dyn.empty()) { VkBufferCopy r{f.dyn_mem.off, (u64)R.map_count * sizeof(GpuInst), f.dyn.size() * sizeof(GpuInst)}; vk.CmdCopyBuffer(c, f.dyn_mem.buf, R.inst.h, 1, &r); }
    vk.CmdFillBuffer(c, R.counts.h, 0, COUNT_WORDS * 4, 0); Barriers(c).buffers(S_COPY, A_CW, S_COMP | S_VERT | S_FRAG | S_IND, A_R | A_W | A_IND);
}
void pass_skin(FrameCtx& f) {
    if (f.skins.empty()) return;
    PassScope ps(f.cmd, "skinning"); FrameMem b = frame_alloc(f.in->bones.size() * sizeof(mat4)), o = frame_alloc(std::max<size_t>(1, f.in->prev_bones.size()) * sizeof(mat4)); if (!b.p || !o.p) return;
    std::memcpy(b.p, f.in->bones.data(), f.in->bones.size() * sizeof(mat4)); if (!f.in->prev_bones.empty()) std::memcpy(o.p, f.in->prev_bones.data(), f.in->prev_bones.size() * sizeof(mat4));
    bind(f.cmd, R.pipe.skin); for (const SkinJob& s : f.skins) {
        const MeshRec& m = R.meshes[s.mesh]; const MeshLodRec& l = m.lods[s.lod]; u32 local = l.first_vertex - m.vertex_base; PushSkin p{}; p.src_pos = R.pos.addr; p.src_nt = R.nt.addr; p.skin = R.skin.addr + (u64)(m.skin_base + local) * sizeof(VertexSkin); p.bones = b.addr + (u64)s.bones * sizeof(mat4);
        p.prev_bones = s.prev_bones == NONE ? p.bones : o.addr + (u64)s.prev_bones * sizeof(mat4); p.dst_pos = R.pos.addr; p.dst_nt = R.nt.addr; p.dst_prev = R.prev_pos.addr; p.first = l.first_vertex; p.count = l.vertex_count; p.dst = R.static_verts + s.dst; p.dst_prev_first = s.dst; push(f.cmd, p); vk.CmdDispatch(f.cmd, (l.vertex_count + 63) / 64, 1, 1);
    }
    Barriers(f.cmd).buffers(S_COMP, A_W, S_VERT | S_COMP | VK_PIPELINE_STAGE_2_ACCELERATION_STRUCTURE_BUILD_BIT_KHR * (gpu.rt ? 1 : 0), A_R);
}
void pass_relight(FrameCtx& f) {                            // 16 baked gray volumes x this frame's group colors -> one colored volume
    bool same = !R.relight_needed; for (int i = 0; i < LIGHT_GROUPS && same; i++) same = length2(R.relit[(size_t)i] - f.in->group_light[(size_t)i]) < 1e-10f; if (same || !R.map.probes) return;
    PassScope ps(f.cmd, "probe light"); { Barriers b(f.cmd); for (Image& i : R.probe) b.add(i, use::storage, true); }
    PushProbe p{}; p.sh = R.map.probes.addr; p.dst_r = R.probe[0].img; p.dst_g = R.probe[1].img; p.dst_b = R.probe[2].img; p.nx = R.map.probe_n[0]; p.ny = R.map.probe_n[1]; p.nz = R.map.probe_n[2]; bind(f.cmd, R.pipe.relight); push(f.cmd, p); vk.CmdDispatch(f.cmd, (p.nx + 3) / 4, (p.ny + 3) / 4, (p.nz + 3) / 4);
    { Barriers b(f.cmd); for (Image& i : R.probe) b.add(i, use::sample); }
    R.relit = f.in->group_light; R.relight_needed = false;
}

// ---- drawing with GPU-made lists -----------------------------------------------------------------------------------------------------
void cull(FrameCtx& f, u32 view, u32 phase, u32 count, u32 first) {
    if (!count) return;
    PushCull p{}; p.cmds = R.cmds.addr; p.draws = R.draws.addr; p.counts = R.counts.addr; p.visible = R.visible.addr; p.view = view; p.first = first; p.count = count; p.phase = phase; p.hzb_size = {(f32)R.hzb.w, (f32)R.hzb.h_}; p.hzb_mips = (f32)R.hzb.mips; bind(f.cmd, R.pipe.cull); push(f.cmd, p); vk.CmdDispatch(f.cmd, (count + 63) / 64, 1, 1);
}
void draw_view(FrameCtx& f, u32 view, const Pipe& solid, const Pipe& mask) {
    PushDraw p{}; p.view = view >= VIEW_SUN_STILL ? (u32)MAX_SHADOWS : view >= VIEW_SHADOW ? view - VIEW_SHADOW : view; p.inst = NONE;
    for (u32 b = 0; b < BUCKET_COUNT; b++) {
        bind(f.cmd, b >= BUCKET_MASK ? mask : solid); push(f.cmd, p); vk.CmdSetCullMode(f.cmd, b & 1 ? VK_CULL_MODE_NONE : VK_CULL_MODE_BACK_BIT);
        vk.CmdDrawIndexedIndirectCount(f.cmd, R.cmds.h, (u64)(view * R.view_cap + R.bucket_first[b]) * sizeof(GpuDrawCmd), R.counts.h, (u64)(view * BUCKET_COUNT + b) * 4, R.bucket_cap[b], sizeof(GpuDrawCmd));
    }
}
void draw_one(FrameCtx& f, const CpuDraw& d) { const GpuSub& s = R.subs[d.sub]; PushDraw p{}; p.inst = d.inst; p.material = s.material; push(f.cmd, p); i32 delta = d.inst >= R.map_count ? f.dyn[d.inst - R.map_count].skin_delta : 0; vk.CmdDrawIndexed(f.cmd, s.index_count, 1, s.first_index, s.vertex_offset + delta, 0); }
static void vm_viewport(VkCommandBuffer c, bool vm) { VkViewport v{0, 0, (f32)R.w, (f32)R.h, vm ? .9f : 0.f, 1.f}; vk.CmdSetViewport(c, 0, 1, &v); }      // the gun gets the nearest tenth of the depth range
static void draw_viewmodel(FrameCtx& f, const Pipe& solid, const Pipe& mask) {
    if (f.vm.empty()) return;
    vm_viewport(f.cmd, true); for (const CpuDraw& d : f.vm) { bind(f.cmd, d.bucket >= 2 ? mask : solid); vk.CmdSetCullMode(f.cmd, d.bucket & 1 || f.dyn[d.inst - R.map_count].flags & IF_MIRRORED ? VK_CULL_MODE_NONE : VK_CULL_MODE_BACK_BIT); draw_one(f, d); }
    vm_viewport(f.cmd, false);
}
void lists_ready(VkCommandBuffer c) { Barriers(c).buffers(S_COMP, A_W, S_IND | S_VERT | S_COMP, A_IND | A_R | A_W); }

static void depth_pyramid(FrameCtx& f) {
    VkCommandBuffer c = f.cmd; Barriers(c).add(R.depth, use::depth_read).add(R.hzb, use::storage, true); bind(c, R.pipe.hzb);
    for (u32 m = 0; m < R.hzb.mips; m++) {
        u32 w = std::max(1u, R.hzb.w >> m), h = std::max(1u, R.hzb.h_ >> m); PushImage p{}; p.src = m ? R.hzb.mip_tex[m - 1] : R.depth.tex; p.dst = R.hzb.mip_img[m]; p.size = {(f32)w, (f32)h}; p.inv_size = {1.f / (f32)w, 1.f / (f32)h}; p.u0 = m == 0; push(c, p); dispatch_px(c, w, h);
        Barriers(c).buffers(S_COMP, A_W, S_COMP, A_R);
    }
    Barriers(c).add(R.hzb, use::comp);
}
// Depth, normals, roughness and motion of everything solid, so the expensive shading later runs once per pixel. What was visible last frame is drawn first; its depth hides most of the rest.
void pass_prepass(FrameCtx& f) {
    VkCommandBuffer c = f.cmd; const u32 all = R.map_count + (u32)f.dyn.size(), w = (u32)R.w, h = (u32)R.h;
    { PassScope ps(c, "culling"); cull(f, VIEW_MAIN_A, 0, R.map_count); for (int s = 0; s < f.shadow_count; s++) cull(f, VIEW_SHADOW + (u32)s, 2, all); lists_ready(c); }
    const VkClearColorValue sky{{.5f, .5f, 1.f, 0.f}}, still{{0, 0, 0, 0}}; Attach col[2] = {{R.nr.view, VK_ATTACHMENT_LOAD_OP_CLEAR, sky}, {R.motion.view, VK_ATTACHMENT_LOAD_OP_CLEAR, still}};
    { PassScope ps(c, "prepass"); Barriers(c).add(R.nr, use::color, true).add(R.motion, use::color, true).add(R.depth, use::depth, true); begin_draw(c, w, h, col, R.depth.view, VK_ATTACHMENT_LOAD_OP_CLEAR, true); set_depth(c, true, true, VK_COMPARE_OP_GREATER_OR_EQUAL); draw_viewmodel(f, R.pipe.pre, R.pipe.pre_mask); draw_view(f, VIEW_MAIN_A, R.pipe.pre, R.pipe.pre_mask); end_draw(c); }
    { PassScope ps(c, "culling"); depth_pyramid(f); cull(f, VIEW_MAIN_B, 1, all); lists_ready(c); }
    col[0].load = col[1].load = VK_ATTACHMENT_LOAD_OP_LOAD; { PassScope ps(c, "prepass"); Barriers(c).add(R.nr, use::color).add(R.motion, use::color).add(R.depth, use::depth); begin_draw(c, w, h, col, R.depth.view, VK_ATTACHMENT_LOAD_OP_LOAD, true); set_depth(c, true, true, VK_COMPARE_OP_GREATER_OR_EQUAL); draw_view(f, VIEW_MAIN_B, R.pipe.pre, R.pipe.pre_mask); end_draw(c); }
    Barriers(c).add(R.nr, use::sample).add(R.motion, use::sample).add(R.depth, use::depth_read);
}
void pass_shadows(FrameCtx& f) {
    if (!f.shadow_count) return;
    PassScope ps(f.cmd, "shadows"); Barriers(f.cmd).add(R.shadow, use::depth, true);
    for (int s = 0; s < f.shadow_count; s++) { begin_draw(f.cmd, R.shadow_size, R.shadow_size, {}, R.shadow_layer[s], VK_ATTACHMENT_LOAD_OP_CLEAR, true); set_depth(f.cmd, true, true, VK_COMPARE_OP_GREATER_OR_EQUAL); vk.CmdSetDepthBiasEnable(f.cmd, VK_TRUE); vk.CmdSetDepthBias(f.cmd, -2.f, 0.f, -1.75f); draw_view(f, VIEW_SHADOW + (u32)s, R.pipe.shadow, R.pipe.shadow_mask); end_draw(f.cmd); }
    Barriers(f.cmd).add(R.shadow, use::depth_read);
}
void pass_clusters(FrameCtx& f) {
    PassScope ps(f.cmd, "light grid"); PushCull p{}; bind(f.cmd, R.pipe.cluster); push(f.cmd, p); vk.CmdDispatch(f.cmd, CLUSTER_X / 4, CLUSTER_Y / 3, CLUSTER_Z / 4); Barriers(f.cmd).buffers(S_COMP, A_W, S_FRAG | S_COMP, A_R);
}
static PushImage image_push(const Image& dst) { PushImage p{}; p.dst = dst.img; p.size = {(f32)dst.w, (f32)dst.h_}; p.inv_size = {1.f / (f32)dst.w, 1.f / (f32)dst.h_}; return p; }
// Half-size helpers for the shading pass: ambient occlusion and reflections of what is on screen. The ray-traced versions put their results into the same images.
void pass_screen_light(FrameCtx& f) {
    VkCommandBuffer c = f.cmd;
    if (!f.own_occlusion) {
        PassScope ps(c, "ambient occlusion"); Barriers(c).add(R.ao[0], use::storage, true).add(R.half_z, use::storage, true); PushImage p = image_push(R.ao[0]); p.dst2 = R.half_z.img; p.u0 = R.set.effects >= 3 ? 2 : 1; bind(c, R.pipe.ao); push(c, p); dispatch_px(c, R.ao[0].w, R.ao[0].h_);
        Barriers(c).add(R.ao[0], use::comp).add(R.half_z, use::sample).add(R.ao[1], use::storage, true); p = image_push(R.ao[1]); p.src = R.ao[0].tex; p.p0 = R.map.baked ? AO_POWER_BAKED : AO_POWER; bind(c, R.pipe.ao_filter); push(c, p); dispatch_px(c, R.ao[1].w, R.ao[1].h_);
    }
    if (f.g->flags & FF_REFLECTIONS && !f.own_reflections) {
        PassScope ps(c, "reflections"); Barriers(c).add(R.refl[0], use::storage, true).add(R.refl_info[0], use::storage, true); PushImage p = image_push(R.refl[0]); p.dst2 = R.refl_info[0].img; p.src = R.bloom.tex; p.p0 = (f32)R.bloom.mips; bool fine = R.set.effects >= 3; p.u0 = fine ? 40 : 24; p.p1 = fine ? .2f : .12f; bind(c, R.pipe.ssr); push(c, p); dispatch_px(c, R.refl[0].w, R.refl[0].h_);
        Barriers(c).add(R.refl[0], use::comp).add(R.refl_info[0], use::comp).add(R.refl[1], use::storage, true).add(R.refl_info[1], use::storage, true); p = image_push(R.refl[1]); p.dst2 = R.refl_info[1].img; p.src = R.refl[0].tex; p.src2 = R.refl_info[0].tex; if (R.refl_ok) { Barriers(c).add(R.refl[2], use::comp).add(R.refl_info[2], use::comp); p.u0 = R.refl[2].tex; p.u1 = R.refl_info[2].tex; } bind(c, R.pipe.ssr_filter); push(c, p); dispatch_px(c, R.refl[1].w, R.refl[1].h_);
    }
    parts_run(f, Stage::ScreenLight); Barriers(c).add(R.ao[1], use::sample).add(R.half_z, use::sample);
    for (Image* i : {&R.refl[1], &R.refl_info[1]}) if (f.g->flags & FF_REFLECTIONS || i->state.layout == VK_IMAGE_LAYOUT_UNDEFINED) Barriers(c).add(*i, use::sample, !(f.g->flags & FF_REFLECTIONS));
    R.refl_ok = f.g->flags & FF_REFLECTIONS;
    {   PassScope ps(c, "lamp tiles"); PushImage p{}; p.size = {(f32)((R.w + TILE - 1) / TILE), (f32)((R.h + TILE - 1) / TILE)}; bind(c, R.pipe.lamp_tiles); push(c, p); vk.CmdDispatch(c, ((u32)p.size.x + 7) / 8, ((u32)p.size.y + 3) / 4, 1); Barriers(c).buffers(S_COMP, A_W, S_FRAG, A_R); }      // after the reflections, because they know what hides a lamp
}
void pass_forward(FrameCtx& f) {
    VkCommandBuffer c = f.cmd; PassScope ps(c, "shading"); Barriers(c).add(R.hdr, use::color, true); Attach col[1] = {{R.hdr.view, VK_ATTACHMENT_LOAD_OP_CLEAR, {}}}; begin_draw(c, (u32)R.w, (u32)R.h, col, R.depth.view, VK_ATTACHMENT_LOAD_OP_LOAD, false);
    set_depth(c, true, false, VK_COMPARE_OP_EQUAL); draw_viewmodel(f, R.pipe.fwd, R.pipe.fwd); draw_view(f, VIEW_MAIN_A, R.pipe.fwd, R.pipe.fwd); draw_view(f, VIEW_MAIN_B, R.pipe.fwd, R.pipe.fwd);
    PushDraw p{}; bind(c, R.pipe.sky); push(c, p); set_depth(c, true, false, VK_COMPARE_OP_GREATER_OR_EQUAL, VK_CULL_MODE_NONE); vk.CmdDraw(c, 3, 1, 0, 0); end_draw(c);      // the sky fills what nothing else covered
}
void pass_blend(FrameCtx& f) {
    if (f.blend.empty()) return;
    VkCommandBuffer c = f.cmd; PassScope ps(c, "see-through"); Barriers(c).add(R.hdr, use::color); Attach col[1] = {{R.hdr.view, VK_ATTACHMENT_LOAD_OP_LOAD, {}}}; begin_draw(c, (u32)R.w, (u32)R.h, col, R.depth.view, VK_ATTACHMENT_LOAD_OP_LOAD, false); bind(c, R.pipe.blend); set_depth(c, true, false, VK_COMPARE_OP_GREATER_OR_EQUAL);
    bool vm = false; for (const CpuDraw& d : f.blend) { if (d.viewmodel != vm) { vm = d.viewmodel; vm_viewport(c, vm); } const GpuMaterial& m = R.mats[R.subs[d.sub].material].gpu; vk.CmdSetCullMode(c, (m.flags & MF_TWO_SIDED) ? VK_CULL_MODE_NONE : VK_CULL_MODE_BACK_BIT); draw_one(f, d); }
    end_draw(c);
}

// ---- picture passes ---------------------------------------------------------------------------------------------------------------------
void pass_ui(FrameCtx& f) {
    const UiDrawList* u = f.in->ui; if (!u || u->cmds.empty() || u->indices.empty() || u->verts.empty()) return;
    VkCommandBuffer c = f.cmd; PassScope ps(c, "interface"); bool blur = false; for (const UiCmd& k : u->cmds) blur |= k.mode == UiMode::BlurBehind;
    if (blur) {
        Barriers(c).add(R.final, use::sample).add(R.ui_blur, use::storage, true); bind(c, R.pipe.blur); Image& b = R.ui_blur; auto level = [&](u32 m) { PushImage p{}; u32 w = std::max(1u, b.w >> m), h = std::max(1u, b.h_ >> m); p.dst = b.mip_img[m]; p.size = {(f32)w, (f32)h}; p.inv_size = {1.f / (f32)w, 1.f / (f32)h}; return p; };
        for (u32 m = 0; m < b.mips; m++) { PushImage p = level(m); p.src = m ? b.mip_tex[m - 1] : R.final.tex; push(c, p); dispatch_px(c, (u32)p.size.x, (u32)p.size.y); Barriers(c).buffers(S_COMP, A_W, S_COMP, A_R); }
        for (u32 m = b.mips - 1; m-- > 0;) { PushImage p = level(m); p.src = b.mip_tex[m + 1]; p.u0 = 1; push(c, p); dispatch_px(c, (u32)p.size.x, (u32)p.size.y); Barriers(c).buffers(S_COMP, A_W, S_COMP, A_R); }
        Barriers(c).add(b, use::frag);
    }
    FrameMem v = frame_alloc(u->verts.size() * sizeof(UiVertex)), i = frame_alloc(u->indices.size() * 4); if (!v.p || !i.p) return;
    std::memcpy(v.p, u->verts.data(), u->verts.size() * sizeof(UiVertex)); std::memcpy(i.p, u->indices.data(), u->indices.size() * 4); static_assert(sizeof(UiVertex) == 36);
    Barriers(c).add(R.final, use::color); Attach col[1] = {{R.final.view, VK_ATTACHMENT_LOAD_OP_LOAD, {}}}; begin_draw(c, R.final.w, R.final.h_, col); bind(c, R.pipe.ui); set_depth(c, false, false, VK_COMPARE_OP_ALWAYS, VK_CULL_MODE_NONE); vk.CmdBindIndexBuffer(c, i.buf, i.off, VK_INDEX_TYPE_UINT32); f32 sx = (f32)R.final.w / std::max(u->width, 1.f), sy = (f32)R.final.h_ / std::max(u->height, 1.f);
    for (const UiCmd& k : u->cmds) {
        if (!k.index_count || (u64)k.first_index + k.index_count > u->indices.size()) continue;
        VkRect2D s{{0, 0}, {R.final.w, R.final.h_}}; if (k.clip.w > 0) { f32 x0 = clampf(std::floor(k.clip.x * sx + .5f), 0, (f32)R.final.w), y0 = clampf(std::floor(k.clip.y * sy + .5f), 0, (f32)R.final.h_), x1 = clampf(std::floor((k.clip.x + k.clip.w) * sx + .5f), x0, (f32)R.final.w), y1 = clampf(std::floor((k.clip.y + k.clip.h) * sy + .5f), y0, (f32)R.final.h_); s = {{(i32)x0, (i32)y0}, {(u32)(x1 - x0), (u32)(y1 - y0)}}; if (!s.extent.width || !s.extent.height) continue; }
        vk.CmdSetScissor(c, 0, 1, &s); PushUi p{}; p.verts = v.addr; p.scale = {2.f / std::max(u->width, 1.f), 2.f / std::max(u->height, 1.f)}; p.tex = k.tex < MAX_TEXTURES ? k.tex : 0; p.mode = (u32)k.mode; p.blur_tex = R.ui_blur.mip_tex.empty() ? 0 : R.ui_blur.tex; p.tex_size = gfx_texture_size(k.tex); auto ti = R.tex_info.find(k.tex); p.decoded = ti != R.tex_info.end() && ti->second.z > 0; push(c, p); vk.CmdDrawIndexed(c, k.index_count, 1, k.first_index, 0, 0);
    }
    end_draw(c); vk.CmdBindIndexBuffer(c, R.index.h, 0, VK_INDEX_TYPE_UINT32);
}
} // namespace bf
