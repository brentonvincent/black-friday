#include "audio/bank.h"
#include <cmath>
namespace bf {
bool sound_parse(const std::vector<u8>& f, SoundData& d) {
    BfwHeader h; if (f.size() < sizeof h) return false;
    std::memcpy(&h, f.data(), sizeof h);
    if (h.magic != BFW_MAGIC || h.codec > 1 || h.channels < 1 || h.channels > 2 || (h.rate != 48000 && h.rate != 24000) || h.frames == 0 || h.frames > 48000u * 1200u) return false;
    const u8* body = f.data() + sizeof h; const size_t have = f.size() - sizeof h; const size_t pages = (h.frames + ADPCM_FRAMES - 1) / ADPCM_FRAMES;
    const size_t need = h.codec == 0 ? (size_t)h.frames * h.channels * 2 : pages * ADPCM_BLOCK * h.channels;
    if (have < need || h.data_bytes != need || fnv1a({(const char*)body, need}) != h.data_hash) return false;
    auto ok = [](f32 v, f32 lo, f32 hi, f32 def) { return std::isfinite(v) && v >= lo && v <= hi ? v : def; };
    d.channels = h.channels; d.frames = h.frames; d.rate = h.rate; d.loop = h.flags & BFW_LOOP; d.loop_start = std::min(h.loop_start, h.frames - 1); d.loop_end = h.loop_end > d.loop_start && h.loop_end <= h.frames ? h.loop_end : h.frames;
    d.priority = h.priority ? h.priority : 100; d.gain = ok(h.gain, 0, 16, 1); d.pitch_var = ok(h.pitch_var, 0, .5f, 0); d.gain_var_db = ok(h.gain_var_db, 0, 12, 0);
    d.stream = (h.flags & BFW_STREAM) && h.codec == 1;
    if (d.stream) { d.packed.assign(body, body + need); return true; }
    const int ch = d.channels; const i64 G = SoundData::GUARD; d.pcm.assign((size_t)(d.frames + 2 * G) * ch, 0); i16* out = d.pcm.data() + G * ch;
    if (h.codec == 0) std::memcpy(out, body, need);
    else for (size_t p = 0; p < pages; p++) for (int c = 0; c < ch; c++) {
        i16 tmp[ADPCM_FRAMES]; adpcm_decode(body + (p * ch + c) * ADPCM_BLOCK, tmp, 1); const i64 n = std::min<i64>(ADPCM_FRAMES, d.frames - (i64)p * ADPCM_FRAMES);
        for (i64 i = 0; i < n; i++) out[((i64)p * ADPCM_FRAMES + i) * ch + c] = tmp[i];
    }
    if (d.loop) for (i64 i = 0; i < G; i++) for (int c = 0; c < ch; c++) {             // past the ends a loop sees its own other end
        const i64 len = d.loop_end - d.loop_start; out[(d.frames + i) * ch + c] = out[(d.loop_start + i % len) * ch + c];
        if (d.loop_start == 0) out[-(i + 1) * ch + c] = out[(d.loop_end - 1 - i % len) * ch + c];
    }
    return true;
}
void bank_load(SoundBank& b) {
    b = {}; const std::vector<std::string> files = vfs_list("snd", ".bfw"); std::vector<SoundData> all(files.size()); std::vector<u8> good(files.size(), 0); std::vector<u64> size(files.size(), 0);
    parallel_for((int)files.size(), 4, [&](int a, int e) { std::vector<u8> raw; for (int i = a; i < e; i++) if (vfs_read(files[i], raw)) { size[i] = raw.size(); good[i] = sound_parse(raw, all[i]); } });
    for (size_t i = 0; i < files.size(); i++) {
        if (!good[i]) { LOGW("sound %s is damaged, skipped", files[i].c_str()); continue; }
        std::string n = files[i].substr(4, files[i].size() - 8); all[i].name = n; b.bytes += size[i];
        const size_t u = n.rfind('_'); if (u != n.npos && u + 1 < n.size() && std::all_of(n.begin() + (i64)u + 1, n.end(), [](char c) { return c >= '0' && c <= '9'; })) n.resize(u);   // name_3 is a variant of name
        auto [it, fresh] = b.index.try_emplace(n, (u16)(b.groups.size() + 1)); if (fresh) { if (b.groups.size() >= 65000) break; b.groups.push_back({n, {}, 0, 0}); }
        SoundGroup& g = b.groups[it->second - 1]; g.files.push_back((int)b.data.size()); g.seconds = std::max(g.seconds, all[i].seconds()); b.data.push_back(std::move(all[i]));
    }
}
} // namespace bf
