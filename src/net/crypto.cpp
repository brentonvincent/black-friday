#include "net/crypto.h"
#include <bit>
#include <cpuid.h>
#include <cstdlib>
#include <immintrin.h>
namespace bf::net {
static_assert(std::endian::native == std::endian::little, "the network code stores numbers low byte first");
static u32 rd32(const u8* p) { u32 v; std::memcpy(&v, p, 4); return v; }
static void wr32(u8* p, u32 v) { std::memcpy(p, &v, 4); }
static void wr64(u8* p, u64 v) { std::memcpy(p, &v, 8); }
static u32 rotl(u32 v, int n) { return (v << n) | (v >> (32 - n)); }
static u32 rotr(u32 v, int n) { return (v >> n) | (v << (32 - n)); }

bool same_bytes(const void* a, const void* b, size_t n) {
    const volatile u8 *x = (const volatile u8*)a, *y = (const volatile u8*)b; u8 d = 0;
    for (size_t i = 0; i < n; i++) d = (u8)(d | (x[i] ^ y[i]));
    return d == 0;
}
void wipe(void* p, size_t n) { volatile u8* b = (volatile u8*)p; while (n--) *b++ = 0; }

// ---- SHA-256 ----
static constexpr u32 K256[64] = {
    0x428a2f98, 0x71374491, 0xb5c0fbcf, 0xe9b5dba5, 0x3956c25b, 0x59f111f1, 0x923f82a4, 0xab1c5ed5, 0xd807aa98, 0x12835b01, 0x243185be, 0x550c7dc3, 0x72be5d74, 0x80deb1fe, 0x9bdc06a7, 0xc19bf174,
    0xe49b69c1, 0xefbe4786, 0x0fc19dc6, 0x240ca1cc, 0x2de92c6f, 0x4a7484aa, 0x5cb0a9dc, 0x76f988da, 0x983e5152, 0xa831c66d, 0xb00327c8, 0xbf597fc7, 0xc6e00bf3, 0xd5a79147, 0x06ca6351, 0x14292967,
    0x27b70a85, 0x2e1b2138, 0x4d2c6dfc, 0x53380d13, 0x650a7354, 0x766a0abb, 0x81c2c92e, 0x92722c85, 0xa2bfe8a1, 0xa81a664b, 0xc24b8b70, 0xc76c51a3, 0xd192e819, 0xd6990624, 0xf40e3585, 0x106aa070,
    0x19a4c116, 0x1e376c08, 0x2748774c, 0x34b0bcb5, 0x391c0cb3, 0x4ed8aa4a, 0x5b9cca4f, 0x682e6ff3, 0x748f82ee, 0x78a5636f, 0x84c87814, 0x8cc70208, 0x90befffa, 0xa4506ceb, 0xbef9a3f7, 0xc67178f2};
static void sha_block(u32 h[8], const u8* p) {
    u32 w[64]; for (int i = 0; i < 16; i++) w[i] = (u32)p[i * 4] << 24 | (u32)p[i * 4 + 1] << 16 | (u32)p[i * 4 + 2] << 8 | p[i * 4 + 3];
    for (int i = 16; i < 64; i++) { const u32 a = w[i - 15], b = w[i - 2]; w[i] = w[i - 16] + (rotr(a, 7) ^ rotr(a, 18) ^ (a >> 3)) + w[i - 7] + (rotr(b, 17) ^ rotr(b, 19) ^ (b >> 10)); }
    u32 a = h[0], b = h[1], c = h[2], d = h[3], e = h[4], f = h[5], g = h[6], k = h[7];
    for (int i = 0; i < 64; i++) {
        const u32 t1 = k + (rotr(e, 6) ^ rotr(e, 11) ^ rotr(e, 25)) + ((e & f) ^ (~e & g)) + K256[i] + w[i], t2 = (rotr(a, 2) ^ rotr(a, 13) ^ rotr(a, 22)) + ((a & b) ^ (a & c) ^ (b & c));
        k = g; g = f; f = e; e = d + t1; d = c; c = b; b = a; a = t1 + t2;
    }
    h[0] += a; h[1] += b; h[2] += c; h[3] += d; h[4] += e; h[5] += f; h[6] += g; h[7] += k;
}
// The same with the instructions that processors since about 2017 have for this: five to eight times as fast, which matters for a pack of 1.5 GB.
__attribute__((target("sha,sse4.1,ssse3"))) static void sha_quick(u32 h[8], const u8* p, size_t blocks) {
    const __m128i flip = _mm_set_epi64x(0x0c0d0e0f08090a0bLL, 0x0405060700010203LL); __m128i t = _mm_shuffle_epi32(_mm_loadu_si128((const __m128i*)&h[0]), 0xB1), y = _mm_shuffle_epi32(_mm_loadu_si128((const __m128i*)&h[4]), 0x1B), x = _mm_alignr_epi8(t, y, 8); y = _mm_blend_epi16(y, t, 0xF0);
    for (; blocks; blocks--, p += 64) {
        const __m128i x0 = x, y0 = y; __m128i w[4]; for (int i = 0; i < 4; i++) w[i] = _mm_shuffle_epi8(_mm_loadu_si128((const __m128i*)(p + 16 * i)), flip);
        for (int i = 0; i < 16; i++) {
            __m128i& m = w[i & 3]; if (i >= 4) m = _mm_sha256msg2_epu32(_mm_add_epi32(_mm_sha256msg1_epu32(m, w[(i + 1) & 3]), _mm_alignr_epi8(w[(i + 3) & 3], w[(i + 2) & 3], 4)), w[(i + 3) & 3]);
            const __m128i k = _mm_add_epi32(m, _mm_loadu_si128((const __m128i*)&K256[i * 4])); y = _mm_sha256rnds2_epu32(y, x, k); x = _mm_sha256rnds2_epu32(x, y, _mm_shuffle_epi32(k, 0x0E));
        }
        x = _mm_add_epi32(x, x0); y = _mm_add_epi32(y, y0);
    }
    t = _mm_shuffle_epi32(x, 0x1B); y = _mm_shuffle_epi32(y, 0xB1); _mm_storeu_si128((__m128i*)&h[0], _mm_blend_epi16(t, y, 0xF0)); _mm_storeu_si128((__m128i*)&h[4], _mm_alignr_epi8(y, t, 8));
}
static bool sha_can() { u32 a = 0, b = 0, c = 0, d = 0; if (!__get_cpuid(1, &a, &b, &c, &d) || !(c >> 19 & 1) || !(c >> 9 & 1)) return false; return __get_cpuid_count(7, 0, &a, &b, &c, &d) && (b >> 29 & 1); }
static void sha_blocks(u32 h[8], const u8* p, size_t blocks) { static const bool can = sha_can(); if (can) return sha_quick(h, p, blocks); for (; blocks; blocks--, p += 64) sha_block(h, p); }
Sha256::Sha256() : h{0x6a09e667, 0xbb67ae85, 0x3c6ef372, 0xa54ff53a, 0x510e527f, 0x9b05688c, 0x1f83d9ab, 0x5be0cd19} {}
void Sha256::add(const void* data, size_t n) {
    const u8* p = (const u8*)data; size_t have = total % 64; total += n;
    if (have) { const size_t take = std::min(n, 64 - have); if (take) std::memcpy(buf + have, p, take); p += take; n -= take; if (have + take < 64) return; sha_blocks(h, buf, 1); }
    if (const size_t whole = n / 64) { sha_blocks(h, p, whole); p += whole * 64; n -= whole * 64; }
    if (n) std::memcpy(buf, p, n);
}
Key Sha256::done() {
    const u64 bits = total * 8; u8 pad[72] = {0x80}; const size_t n = 1 + (119 - total % 64) % 64;       // 0x80 and zeros up to 56 bytes into a block, then the length
    for (int i = 0; i < 8; i++) pad[n + (size_t)i] = (u8)(bits >> (56 - 8 * i));
    add(pad, n + 8); Key out; for (int i = 0; i < 8; i++) for (int k = 0; k < 4; k++) out[(size_t)(i * 4 + k)] = (u8)(h[i] >> (24 - 8 * k));
    return out;
}
Key sha256(const void* data, size_t n) { Sha256 s; s.add(data, n); return s.done(); }

// Keyed state that can be copied, so PBKDF2 does not hash the password again every round.
struct Hmac {
    Sha256 in, out;
    Hmac(const void* key, size_t n) {
        u8 k[64] = {}, x[64]; if (n > 64) { const Key h = sha256(key, n); std::memcpy(k, h.data(), 32); } else if (n) std::memcpy(k, key, n);
        for (int i = 0; i < 64; i++) x[i] = k[i] ^ 0x36;
        in.add(x, 64);
        for (int i = 0; i < 64; i++) x[i] = k[i] ^ 0x5c;
        out.add(x, 64); wipe(k, 64); wipe(x, 64);
    }
    Key done() { const Key inner = in.done(); out.add(inner.data(), 32); return out.done(); }
};
Key hmac_sha256(const void* key, size_t key_n, const void* data, size_t n) { Hmac m(key, key_n); m.in.add(data, n); return m.done(); }
Key hkdf_extract(const void* salt, size_t salt_n, const void* secret, size_t n) { return hmac_sha256(salt, salt_n, secret, n); }
bool hkdf_expand(const Key& prk, std::string_view info, u8* out, size_t out_n) {
    if (out_n > 255 * 32) return false;
    Key t{}; size_t have = 0;
    for (u8 i = 1; have < out_n; i++) { Hmac m(prk.data(), 32); if (i > 1) m.in.add(t.data(), 32); m.in.add(info.data(), info.size()); m.in.add(&i, 1); t = m.done(); const size_t c = std::min<size_t>(32, out_n - have); std::memcpy(out + have, t.data(), c); have += c; }
    return true;
}
void pbkdf2_sha256(const void* pw, size_t pw_n, const void* salt, size_t salt_n, u32 rounds, u8* out, size_t out_n) {
    const Hmac base(pw, pw_n);
    for (u32 block = 1; out_n; block++) {
        const u8 be[4] = {(u8)(block >> 24), (u8)(block >> 16), (u8)(block >> 8), (u8)block}; Hmac m = base; m.in.add(salt, salt_n); m.in.add(be, 4); Key u = m.done(), t = u;
        for (u32 i = 1; i < rounds; i++) { m = base; m.in.add(u.data(), 32); u = m.done(); for (size_t k = 0; k < 32; k++) t[k] ^= u[k]; }
        const size_t c = std::min<size_t>(32, out_n); std::memcpy(out, t.data(), c); out += c; out_n -= c;
    }
}

// ---- scrypt: slow on purpose and hungry for memory, so that guessing codes on graphics cards does not pay ----
static void salsa8(u32 b[16]) {
    u32 x[16]; std::memcpy(x, b, 64);
    for (int i = 0; i < 4; i++) {
        x[4] ^= rotl(x[0] + x[12], 7);  x[8] ^= rotl(x[4] + x[0], 9);   x[12] ^= rotl(x[8] + x[4], 13);  x[0] ^= rotl(x[12] + x[8], 18);
        x[9] ^= rotl(x[5] + x[1], 7);   x[13] ^= rotl(x[9] + x[5], 9);  x[1] ^= rotl(x[13] + x[9], 13);  x[5] ^= rotl(x[1] + x[13], 18);
        x[14] ^= rotl(x[10] + x[6], 7); x[2] ^= rotl(x[14] + x[10], 9); x[6] ^= rotl(x[2] + x[14], 13);  x[10] ^= rotl(x[6] + x[2], 18);
        x[3] ^= rotl(x[15] + x[11], 7); x[7] ^= rotl(x[3] + x[15], 9);  x[11] ^= rotl(x[7] + x[3], 13);  x[15] ^= rotl(x[11] + x[7], 18);
        x[1] ^= rotl(x[0] + x[3], 7);   x[2] ^= rotl(x[1] + x[0], 9);   x[3] ^= rotl(x[2] + x[1], 13);   x[0] ^= rotl(x[3] + x[2], 18);
        x[6] ^= rotl(x[5] + x[4], 7);   x[7] ^= rotl(x[6] + x[5], 9);   x[4] ^= rotl(x[7] + x[6], 13);   x[5] ^= rotl(x[4] + x[7], 18);
        x[11] ^= rotl(x[10] + x[9], 7); x[8] ^= rotl(x[11] + x[10], 9); x[9] ^= rotl(x[8] + x[11], 13);  x[10] ^= rotl(x[9] + x[8], 18);
        x[12] ^= rotl(x[15] + x[14], 7); x[13] ^= rotl(x[12] + x[15], 9); x[14] ^= rotl(x[13] + x[12], 13); x[15] ^= rotl(x[14] + x[13], 18);
    }
    for (int i = 0; i < 16; i++) b[i] += x[i];
}
static void block_mix(const u32* in, u32* out, u32 r) {     // in and out are 32 * r words and do not overlap
    u32 x[16]; std::memcpy(x, in + (2 * r - 1) * 16, 64);
    for (u32 i = 0; i < 2 * r; i++) { for (int k = 0; k < 16; k++) x[k] ^= in[i * 16 + (u32)k]; salsa8(x); std::memcpy(out + (i / 2 + (i & 1 ? r : 0)) * 16, x, 64); }
}
bool scrypt(const void* pw, size_t pw_n, const void* salt, size_t salt_n, u32 n, u32 r, u32 p, u8* out, size_t out_n) {
    if (n < 2 || (n & (n - 1)) || !r || !p || r > 64 || p > 64 || n > (1u << 20)) return false;
    const size_t words = 32u * r, bytes = words * 4; u32* v = (u32*)std::malloc(bytes * n); if (!v) return false;
    std::vector<u32> b(words * p), x(words), y(words); pbkdf2_sha256(pw, pw_n, salt, salt_n, 1, (u8*)b.data(), bytes * p);
    for (u32 lane = 0; lane < p; lane++) {
        std::memcpy(x.data(), &b[words * lane], bytes);
        for (u32 i = 0; i < n; i++) { std::memcpy(v + words * i, x.data(), bytes); block_mix(x.data(), y.data(), r); x.swap(y); }
        for (u32 i = 0; i < n; i++) { const u32 j = x[(2 * r - 1) * 16] & (n - 1); const u32* vj = v + words * j; for (size_t k = 0; k < words; k++) x[k] ^= vj[k]; block_mix(x.data(), y.data(), r); x.swap(y); }
        std::memcpy(&b[words * lane], x.data(), bytes);
    }
    pbkdf2_sha256(pw, pw_n, b.data(), bytes * p, 1, out, out_n); wipe(b.data(), bytes * p); std::free(v); return true;
}

// ---- ChaCha20 ----
static void quarter(u32& a, u32& b, u32& c, u32& d) { a += b; d = rotl(d ^ a, 16); c += d; b = rotl(b ^ c, 12); a += b; d = rotl(d ^ a, 8); c += d; b = rotl(b ^ c, 7); }
static void chacha_block(const Key& key, u32 counter, const u8 nonce[12], u8 out[64]) {
    u32 s[16] = {0x61707865, 0x3320646e, 0x79622d32, 0x6b206574}, x[16]; for (int i = 0; i < 8; i++) s[4 + i] = rd32(&key[(size_t)i * 4]);
    s[12] = counter; for (int i = 0; i < 3; i++) s[13 + i] = rd32(nonce + i * 4);
    std::memcpy(x, s, 64);
    for (int i = 0; i < 10; i++) {
        quarter(x[0], x[4], x[8], x[12]); quarter(x[1], x[5], x[9], x[13]); quarter(x[2], x[6], x[10], x[14]); quarter(x[3], x[7], x[11], x[15]);
        quarter(x[0], x[5], x[10], x[15]); quarter(x[1], x[6], x[11], x[12]); quarter(x[2], x[7], x[8], x[13]); quarter(x[3], x[4], x[9], x[14]);
    }
    for (int i = 0; i < 16; i++) wr32(out + i * 4, x[i] + s[i]);
}
void chacha20_xor(const Key& key, u32 counter, const u8 nonce[12], const u8* in, u8* out, size_t n) {
    u8 ks[64];
    while (n) { chacha_block(key, counter++, nonce, ks); const size_t c = std::min<size_t>(64, n); for (size_t i = 0; i < c; i++) out[i] = in[i] ^ ks[i]; in += c; out += c; n -= c; }
    wipe(ks, 64);
}

// ---- Poly1305, five limbs of 26 bits so every product fits in 64 bits on any compiler ----
struct Poly {
    u32 r[5], h[5] = {}, pad[4]; u8 buf[16]; size_t have = 0;
    explicit Poly(const u8 k[32]) {
        r[0] = rd32(k) & 0x3ffffff; r[1] = (rd32(k + 3) >> 2) & 0x3ffff03; r[2] = (rd32(k + 6) >> 4) & 0x3ffc0ff; r[3] = (rd32(k + 9) >> 6) & 0x3f03fff; r[4] = (rd32(k + 12) >> 8) & 0x00fffff;
        for (int i = 0; i < 4; i++) pad[i] = rd32(k + 16 + i * 4);
    }
    void block(const u8* m, u32 top) {
        h[0] += rd32(m) & 0x3ffffff; h[1] += (rd32(m + 3) >> 2) & 0x3ffffff; h[2] += (rd32(m + 6) >> 4) & 0x3ffffff; h[3] += (rd32(m + 9) >> 6) & 0x3ffffff; h[4] += (rd32(m + 12) >> 8) | top;
        const u64 s1 = r[1] * 5u, s2 = r[2] * 5u, s3 = r[3] * 5u, s4 = r[4] * 5u, h0 = h[0], h1 = h[1], h2 = h[2], h3 = h[3], h4 = h[4], r0 = r[0], r1 = r[1], r2 = r[2], r3 = r[3], r4 = r[4];
        u64 d0 = h0 * r0 + h1 * s4 + h2 * s3 + h3 * s2 + h4 * s1, d1 = h0 * r1 + h1 * r0 + h2 * s4 + h3 * s3 + h4 * s2, d2 = h0 * r2 + h1 * r1 + h2 * r0 + h3 * s4 + h4 * s3, d3 = h0 * r3 + h1 * r2 + h2 * r1 + h3 * r0 + h4 * s4, d4 = h0 * r4 + h1 * r3 + h2 * r2 + h3 * r1 + h4 * r0;
        d1 += d0 >> 26; d2 += d1 >> 26; d3 += d2 >> 26; d4 += d3 >> 26;
        h[0] = (u32)d0 & 0x3ffffff; h[1] = (u32)d1 & 0x3ffffff; h[2] = (u32)d2 & 0x3ffffff; h[3] = (u32)d3 & 0x3ffffff; h[4] = (u32)d4 & 0x3ffffff;
        const u64 c = (d4 >> 26) * 5 + h[0]; h[0] = (u32)c & 0x3ffffff; h[1] += (u32)(c >> 26);
    }
    void add(const u8* m, size_t n) {
        if (have) { const size_t take = std::min(n, 16 - have); if (take) std::memcpy(buf + have, m, take); have += take; m += take; n -= take; if (have < 16) return; block(buf, 1u << 24); have = 0; }
        for (; n >= 16; m += 16, n -= 16) block(m, 1u << 24);
        if (n) { std::memcpy(buf, m, n); have = n; }
    }
    void pad16() { if (have) { std::memset(buf + have, 0, 16 - have); block(buf, 1u << 24); have = 0; } }          // zero padding as the AEAD construction wants it
    void done(u8 tag[16]) {
        if (have) { buf[have] = 1; std::memset(buf + have + 1, 0, 15 - have); block(buf, 0); have = 0; }
        u32 c = h[1] >> 26; h[1] &= 0x3ffffff; for (int i = 2; i < 5; i++) { h[i] += c; c = h[i] >> 26; h[i] &= 0x3ffffff; } h[0] += c * 5; c = h[0] >> 26; h[0] &= 0x3ffffff; h[1] += c;
        u32 g[5]; c = 5; for (int i = 0; i < 4; i++) { g[i] = h[i] + c; c = g[i] >> 26; g[i] &= 0x3ffffff; } g[4] = h[4] + c - (1u << 26);       // h - (2^130 - 5); keep it when it did not go negative
        const u32 use_g = (g[4] >> 31) - 1; for (int i = 0; i < 5; i++) h[i] = (h[i] & ~use_g) | (g[i] & use_g);
        const u32 w[4] = {h[0] | h[1] << 26, h[1] >> 6 | h[2] << 20, h[2] >> 12 | h[3] << 14, h[3] >> 18 | h[4] << 8};
        u64 f = 0; for (int i = 0; i < 4; i++) { f = (u64)w[i] + pad[i] + (f >> 32); wr32(tag + i * 4, (u32)f); }
    }
};
void poly1305(const u8 key[32], const u8* msg, size_t n, u8 tag[16]) { Poly p(key); p.add(msg, n); p.done(tag); }
static void aead_tag(const Key& key, const u8 nonce[12], const u8* aad, size_t aad_n, const u8* ct, size_t n, u8 tag[16]) {
    u8 first[64], lens[16]; chacha_block(key, 0, nonce, first); Poly p(first); p.add(aad, aad_n); p.pad16(); p.add(ct, n); p.pad16();
    wr64(lens, aad_n); wr64(lens + 8, n); p.add(lens, 16); p.done(tag); wipe(first, 64); wipe(&p, sizeof p);
}
void aead_seal(const Key& key, const u8 nonce[12], const u8* aad, size_t aad_n, const u8* plain, size_t n, u8* out) { chacha20_xor(key, 1, nonce, plain, out, n); aead_tag(key, nonce, aad, aad_n, out, n, out + n); }
bool aead_open(const Key& key, const u8 nonce[12], const u8* aad, size_t aad_n, const u8* sealed, size_t n, u8* out) {
    if (n < TAG) return false;
    u8 tag[16]; aead_tag(key, nonce, aad, aad_n, sealed, n - TAG, tag); if (!same_bytes(tag, sealed + n - TAG, TAG)) return false;
    chacha20_xor(key, 1, nonce, sealed, out, n - TAG); return true;
}

// ---- X25519: numbers modulo 2^255 - 19 in five limbs of 51 bits; no branch or index depends on a secret ----
__extension__ typedef unsigned __int128 u128;
struct Fe { u64 v[5]; };
static constexpr u64 M51 = (1ull << 51) - 1;
static u64 rd64(const u8* p) { u64 v; std::memcpy(&v, p, 8); return v; }
static Fe fe_load(const u8* p) { return {{rd64(p) & M51, (rd64(p + 6) >> 3) & M51, (rd64(p + 12) >> 6) & M51, (rd64(p + 19) >> 1) & M51, (rd64(p + 24) >> 12) & M51}}; }
static Fe fe_add(const Fe& a, const Fe& b) { Fe r; for (int i = 0; i < 5; i++) r.v[i] = a.v[i] + b.v[i]; return r; }
static Fe fe_sub(const Fe& a, const Fe& b) { Fe r; r.v[0] = a.v[0] + 4 * (M51 - 18) - b.v[0]; for (int i = 1; i < 5; i++) r.v[i] = a.v[i] + 4 * M51 - b.v[i]; return r; }      // + 4p keeps every limb positive
static Fe fe_carry(u128 t0, u128 t1, u128 t2, u128 t3, u128 t4) {
    Fe r; t1 += (u64)(t0 >> 51); t2 += (u64)(t1 >> 51); t3 += (u64)(t2 >> 51); t4 += (u64)(t3 >> 51);
    r.v[0] = (u64)t0 & M51; r.v[1] = (u64)t1 & M51; r.v[2] = (u64)t2 & M51; r.v[3] = (u64)t3 & M51; r.v[4] = (u64)t4 & M51;
    r.v[0] += (u64)(t4 >> 51) * 19; r.v[1] += r.v[0] >> 51; r.v[0] &= M51; return r;
}
static Fe fe_mul(const Fe& a, const Fe& b) {
    const u64 *x = a.v, *y = b.v, y1 = y[1] * 19, y2 = y[2] * 19, y3 = y[3] * 19, y4 = y[4] * 19;
    return fe_carry((u128)x[0] * y[0] + (u128)x[1] * y4 + (u128)x[2] * y3 + (u128)x[3] * y2 + (u128)x[4] * y1, (u128)x[0] * y[1] + (u128)x[1] * y[0] + (u128)x[2] * y4 + (u128)x[3] * y3 + (u128)x[4] * y2,
                    (u128)x[0] * y[2] + (u128)x[1] * y[1] + (u128)x[2] * y[0] + (u128)x[3] * y4 + (u128)x[4] * y3, (u128)x[0] * y[3] + (u128)x[1] * y[2] + (u128)x[2] * y[1] + (u128)x[3] * y[0] + (u128)x[4] * y4,
                    (u128)x[0] * y[4] + (u128)x[1] * y[3] + (u128)x[2] * y[2] + (u128)x[3] * y[1] + (u128)x[4] * y[0]);
}
static Fe fe_small(const Fe& a, u32 k) { return fe_carry((u128)a.v[0] * k, (u128)a.v[1] * k, (u128)a.v[2] * k, (u128)a.v[3] * k, (u128)a.v[4] * k); }
static void fe_swap(Fe& a, Fe& b, u64 yes) { const u64 m = 0 - yes; for (int i = 0; i < 5; i++) { const u64 t = m & (a.v[i] ^ b.v[i]); a.v[i] ^= t; b.v[i] ^= t; } }
static Fe fe_invert(const Fe& a) { Fe r = a; for (int i = 253; i >= 0; i--) { r = fe_mul(r, r); if (i != 2 && i != 4) r = fe_mul(r, a); } return r; }       // a^(p-2); the exponent is public
static void fe_bytes(u8 out[32], Fe a) {
    for (int k = 0; k < 2; k++) { u64 c = 0; for (int i = 0; i < 5; i++) { a.v[i] += c; c = a.v[i] >> 51; a.v[i] &= M51; } a.v[0] += c * 19; }
    u64 q = (a.v[0] + 19) >> 51; for (int i = 1; i < 5; i++) q = (a.v[i] + q) >> 51;                       // 1 when the value is p or more
    a.v[0] += 19 * q; u64 c = 0; for (int i = 0; i < 5; i++) { a.v[i] += c; c = a.v[i] >> 51; a.v[i] &= M51; }
    wr64(out, a.v[0] | a.v[1] << 51); wr64(out + 8, a.v[1] >> 13 | a.v[2] << 38); wr64(out + 16, a.v[2] >> 26 | a.v[3] << 25); wr64(out + 24, a.v[3] >> 39 | a.v[4] << 12);
}
void x25519(u8 out[32], const u8 scalar[32], const u8 point[32]) {
    u8 e[32]; std::memcpy(e, scalar, 32); e[0] &= 248; e[31] = (u8)((e[31] & 127) | 64);
    const Fe x1 = fe_load(point);
    Fe x2{{1}}, z2{{0}}, x3 = x1, z3{{1}}; u64 swap = 0;
    for (int t = 254; t >= 0; t--) {
        const u64 k = (e[t >> 3] >> (t & 7)) & 1; swap ^= k; fe_swap(x2, x3, swap); fe_swap(z2, z3, swap); swap = k;
        const Fe a = fe_add(x2, z2), aa = fe_mul(a, a), b = fe_sub(x2, z2), bb = fe_mul(b, b), d = fe_sub(aa, bb), da = fe_mul(fe_sub(x3, z3), a), cb = fe_mul(fe_add(x3, z3), b), s = fe_add(da, cb), m = fe_sub(da, cb);
        x3 = fe_mul(s, s); z3 = fe_mul(x1, fe_mul(m, m)); x2 = fe_mul(aa, bb); z2 = fe_mul(d, fe_add(aa, fe_small(d, 121665)));
    }
    fe_swap(x2, x3, swap); fe_swap(z2, z3, swap); fe_bytes(out, fe_mul(x2, fe_invert(z2))); wipe(e, 32);
}
void x25519_public(u8 out[32], const u8 scalar[32]) { static constexpr u8 base[32] = {9}; x25519(out, scalar, base); }

// ---- SHA-512 ----
static constexpr u64 K512[80] = {
    0x428a2f98d728ae22, 0x7137449123ef65cd, 0xb5c0fbcfec4d3b2f, 0xe9b5dba58189dbbc, 0x3956c25bf348b538, 0x59f111f1b605d019, 0x923f82a4af194f9b, 0xab1c5ed5da6d8118,
    0xd807aa98a3030242, 0x12835b0145706fbe, 0x243185be4ee4b28c, 0x550c7dc3d5ffb4e2, 0x72be5d74f27b896f, 0x80deb1fe3b1696b1, 0x9bdc06a725c71235, 0xc19bf174cf692694,
    0xe49b69c19ef14ad2, 0xefbe4786384f25e3, 0x0fc19dc68b8cd5b5, 0x240ca1cc77ac9c65, 0x2de92c6f592b0275, 0x4a7484aa6ea6e483, 0x5cb0a9dcbd41fbd4, 0x76f988da831153b5,
    0x983e5152ee66dfab, 0xa831c66d2db43210, 0xb00327c898fb213f, 0xbf597fc7beef0ee4, 0xc6e00bf33da88fc2, 0xd5a79147930aa725, 0x06ca6351e003826f, 0x142929670a0e6e70,
    0x27b70a8546d22ffc, 0x2e1b21385c26c926, 0x4d2c6dfc5ac42aed, 0x53380d139d95b3df, 0x650a73548baf63de, 0x766a0abb3c77b2a8, 0x81c2c92e47edaee6, 0x92722c851482353b,
    0xa2bfe8a14cf10364, 0xa81a664bbc423001, 0xc24b8b70d0f89791, 0xc76c51a30654be30, 0xd192e819d6ef5218, 0xd69906245565a910, 0xf40e35855771202a, 0x106aa07032bbd1b8,
    0x19a4c116b8d2d0c8, 0x1e376c085141ab53, 0x2748774cdf8eeb99, 0x34b0bcb5e19b48a8, 0x391c0cb3c5c95a63, 0x4ed8aa4ae3418acb, 0x5b9cca4f7763e373, 0x682e6ff3d6b2b8a3,
    0x748f82ee5defb2fc, 0x78a5636f43172f60, 0x84c87814a1f0ab72, 0x8cc702081a6439ec, 0x90befffa23631e28, 0xa4506cebde82bde9, 0xbef9a3f7b2c67915, 0xc67178f2e372532b,
    0xca273eceea26619c, 0xd186b8c721c0c207, 0xeada7dd6cde0eb1e, 0xf57d4f7fee6ed178, 0x06f067aa72176fba, 0x0a637dc5a2c898a6, 0x113f9804bef90dae, 0x1b710b35131c471b,
    0x28db77f523047d84, 0x32caab7b40c72493, 0x3c9ebe0a15c9bebc, 0x431d67c49c100d4c, 0x4cc5d4becb3e42b6, 0x597f299cfc657e2a, 0x5fcb6fab3ad6faec, 0x6c44198c4a475817};
static u64 rotr64(u64 v, int n) { return (v >> n) | (v << (64 - n)); }
Sum512 sha512(const void* data, size_t n) {
    u64 h[8] = {0x6a09e667f3bcc908, 0xbb67ae8584caa73b, 0x3c6ef372fe94f82b, 0xa54ff53a5f1d36f1, 0x510e527fade682d1, 0x9b05688c2b3e6c1f, 0x1f83d9abfb41bd6b, 0x5be0cd19137e2179};
    std::vector<u8> m(n + 1 + (239 - n % 128) % 128 + 16); if (n) std::memcpy(m.data(), data, n); m[n] = 0x80; for (size_t i = 0; i < 8; i++) m[m.size() - 1 - i] = (u8)((u64)n * 8 >> (8 * i));       // 0x80 and zeros up to 112 bytes into a block, then the length
    for (size_t at = 0; at < m.size(); at += 128) {
        u64 w[80]; for (size_t i = 0; i < 16; i++) { w[i] = 0; for (size_t k = 0; k < 8; k++) w[i] = w[i] << 8 | m[at + i * 8 + k]; }
        for (int i = 16; i < 80; i++) { const u64 a = w[i - 15], b = w[i - 2]; w[i] = w[i - 16] + (rotr64(a, 1) ^ rotr64(a, 8) ^ (a >> 7)) + w[i - 7] + (rotr64(b, 19) ^ rotr64(b, 61) ^ (b >> 6)); }
        u64 a = h[0], b = h[1], c = h[2], d = h[3], e = h[4], f = h[5], g = h[6], k = h[7];
        for (int i = 0; i < 80; i++) {
            const u64 t1 = k + (rotr64(e, 14) ^ rotr64(e, 18) ^ rotr64(e, 41)) + ((e & f) ^ (~e & g)) + K512[i] + w[i], t2 = (rotr64(a, 28) ^ rotr64(a, 34) ^ rotr64(a, 39)) + ((a & b) ^ (a & c) ^ (b & c));
            k = g; g = f; f = e; e = d + t1; d = c; c = b; b = a; a = t1 + t2;
        }
        h[0] += a; h[1] += b; h[2] += c; h[3] += d; h[4] += e; h[5] += f; h[6] += g; h[7] += k;
    }
    Sum512 out; for (size_t i = 0; i < 8; i++) for (size_t k = 0; k < 8; k++) out[i * 8 + k] = (u8)(h[i] >> (56 - 8 * k));
    return out;
}

// ---- Ed25519 (RFC 8032): points of the curve -x^2 + y^2 = 1 + d x^2 y^2 over the same field, as X/Z, Y/Z and T = XY/Z ----
// The game only ever checks signatures, and everything it needs for that is public: nothing here hides how long it takes.
static Fe fe_neg(const Fe& a) { return fe_mul(fe_sub(Fe{{0}}, a), Fe{{1}}); }
static bool fe_same(const Fe& a, const Fe& b) { u8 x[32], y[32]; fe_bytes(x, a); fe_bytes(y, b); return !std::memcmp(x, y, 32); }
static Fe fe_ones(const Fe& a, int bits, int hole) { Fe r = a; for (int i = bits - 2; i >= 0; i--) { r = fe_mul(r, r); if (i != hole) r = fe_mul(r, a); } return r; }       // a^(2^bits - 1 - 2^hole)
struct Ge { Fe x, y, z, t; };
struct Curve {
    Fe d, d2, root; Ge base; bool ok;                       // d = -121665/121666, root = the square root of -1 = 2^((p-1)/4), base = the point with y = 4/5 and an even x
    Curve() { u8 b[32]; std::memset(b, 0x66, 32); b[0] = 0x58; d = fe_mul(fe_neg(Fe{{121665}}), fe_invert(Fe{{121666}})); d2 = fe_mul(fe_add(d, d), Fe{{1}}); root = fe_ones(Fe{{2}}, 253, 2); ok = read(base, b); }
    Ge add(const Ge& p, const Ge& q) const {                // complete: right for any two points of the curve, also twice the same one
        const Fe a = fe_mul(fe_sub(p.y, p.x), fe_sub(q.y, q.x)), b = fe_mul(fe_add(p.y, p.x), fe_add(q.y, q.x)), c = fe_mul(fe_mul(p.t, q.t), d2), zz = fe_mul(p.z, q.z), dd = fe_add(zz, zz);
        const Fe e = fe_sub(b, a), f = fe_sub(dd, c), g = fe_add(dd, c), h = fe_add(b, a); return {fe_mul(e, f), fe_mul(g, h), fe_mul(f, g), fe_mul(e, h)};
    }
    bool read(Ge& r, const u8 in[32]) const {
        const Fe one{{1}}; r.y = fe_load(in); u8 back[32]; fe_bytes(back, r.y); back[31] |= in[31] & 128; if (std::memcmp(back, in, 32)) return false;       // every point has one way to be written
        const Fe yy = fe_mul(r.y, r.y), u = fe_mul(fe_sub(yy, one), one), v = fe_mul(fe_add(fe_mul(yy, d), one), one), v3 = fe_mul(fe_mul(v, v), v), v7 = fe_mul(fe_mul(v3, v3), v);
        Fe x = fe_mul(fe_mul(u, v3), fe_ones(fe_mul(u, v7), 252, 1)); const Fe vxx = fe_mul(v, fe_mul(x, x));                                                    // x = (u/v)^((p+3)/8), perhaps times the root of -1
        if (!fe_same(vxx, u)) { if (!fe_same(vxx, fe_neg(u))) return false; x = fe_mul(x, root); }
        const bool minus = in[31] >> 7; u8 b[32]; fe_bytes(b, x); if (minus && fe_same(x, Fe{{0}})) return false;
        if ((b[0] & 1) != (minus ? 1 : 0)) x = fe_neg(x);
        r.x = x; r.z = one; r.t = fe_mul(x, r.y); return true;
    }
    static void write(u8 out[32], const Ge& p) { const Fe zi = fe_invert(p.z); u8 x[32]; fe_bytes(x, fe_mul(p.x, zi)); fe_bytes(out, fe_mul(p.y, zi)); out[31] = (u8)(out[31] | (x[0] & 1) << 7); }
    Ge mix(const u8 a[32], const Ge& p, const u8 b[32], const Ge& q) const {                                                                                     // a p + b q
        const Ge both = add(p, q); Ge r{{{0}}, {{1}}, {{1}}, {{0}}};
        for (int i = 255; i >= 0; i--) { r = add(r, r); const int x = (a[i >> 3] >> (i & 7)) & 1, y = (b[i >> 3] >> (i & 7)) & 1; if (x || y) r = add(r, x && y ? both : x ? p : q); }
        return r;
    }
};
static const Curve& curve25519() { static const Curve c; return c; }
struct Num { u64 v[4]; };                                   // numbers modulo the order of the base point, 2^252 + 27742317777372353535851937790883648493
static constexpr Num ORDER{{0x5812631a5cf5d3ed, 0x14def9dea2f79cd6, 0, 0x1000000000000000}};
static bool num_less(const Num& a, const Num& b) { for (int i = 3; i >= 0; i--) if (a.v[i] != b.v[i]) return a.v[i] < b.v[i]; return false; }
static Num num_sum(const Num& a, const Num& b) {            // of two numbers below the order
    Num r; u128 c = 0; for (int i = 0; i < 4; i++) { c += (u128)a.v[i] + b.v[i]; r.v[i] = (u64)c; c >>= 64; }
    if (!num_less(r, ORDER)) { u64 borrow = 0; for (int i = 0; i < 4; i++) { const u128 t = (u128)r.v[i] - ORDER.v[i] - borrow; r.v[i] = (u64)t; borrow = (u64)(t >> 64) & 1; } }
    return r;
}
static Num num_of(const u8* p, int bytes) { Num r{}; for (int i = bytes * 8 - 1; i >= 0; i--) { r = num_sum(r, r); if ((p[i >> 3] >> (i & 7)) & 1) r = num_sum(r, Num{{1, 0, 0, 0}}); } return r; }
static Num num_times(const Num& a, const Num& b) { Num r{}; for (int i = 255; i >= 0; i--) { r = num_sum(r, r); if ((a.v[i >> 6] >> (i & 63)) & 1) r = num_sum(r, b); } return r; }
static Num num_hash(const u8* a, const u8* b, const void* msg, size_t n) {            // SHA-512 of up to two pieces of 32 bytes and the message, as a number
    std::vector<u8> m; m.reserve(64 + n); if (a) m.insert(m.end(), a, a + 32); if (b) m.insert(m.end(), b, b + 32); if (n) m.insert(m.end(), (const u8*)msg, (const u8*)msg + n);
    const Sum512 h = sha512(m.data(), m.size()); wipe(m.data(), std::min<size_t>(64, m.size())); return num_of(h.data(), 64);
}
bool ed25519_ok(const u8 sig[64], const void* msg, size_t n, const u8 pub[32]) {
    const Curve& c = curve25519(); Num s; std::memcpy(s.v, sig + 32, 32); if (!c.ok || !num_less(s, ORDER)) return false;                                         // a second way to write the same signature is none
    Ge a; if (!c.read(a, pub)) return false;
    a.x = fe_neg(a.x); a.t = fe_neg(a.t); const Num k = num_hash(sig, pub, msg, n); u8 kb[32], r[32]; std::memcpy(kb, k.v, 32); Curve::write(r, c.mix(sig + 32, c.base, kb, a)); return same_bytes(r, sig, 32);
}
static Sum512 ed25519_secret(const u8 seed[32]) { Sum512 h = sha512(seed, 32); h[0] &= 248; h[31] = (u8)((h[31] & 127) | 64); return h; }
void ed25519_public(u8 pub[32], const u8 seed[32]) { const Curve& c = curve25519(); const Sum512 h = ed25519_secret(seed); const u8 none[32] = {}; Curve::write(pub, c.mix(h.data(), c.base, none, c.base)); }
void ed25519_sign(u8 sig[64], const void* msg, size_t n, const u8 seed[32]) {
    const Curve& c = curve25519(); const Sum512 h = ed25519_secret(seed); const u8 none[32] = {}; u8 pub[32], rb[32]; ed25519_public(pub, seed);
    const Num r = num_hash(h.data() + 32, nullptr, msg, n); std::memcpy(rb, r.v, 32); Curve::write(sig, c.mix(rb, c.base, none, c.base));
    const Num s = num_sum(num_times(num_hash(sig, pub, msg, n), num_of(h.data(), 32)), r); std::memcpy(sig + 32, s.v, 32);
}
} // namespace bf::net
