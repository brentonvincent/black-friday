// Black Friday - the few cryptographic building blocks the connection code needs, written from the RFCs.
// Checked against their published test vectors and against another implementation in tests/test_net_crypto.cpp and tests/net/crosscheck.py.
#pragma once
#include "core/core.h"
namespace bf::net {
using Key = std::array<u8, 32>;

struct Sha256 { u32 h[8]; u64 total = 0; u8 buf[64]; Sha256(); void add(const void* data, size_t n); Key done(); };                 // FIPS 180-4
Key sha256(const void* data, size_t n);
Key hmac_sha256(const void* key, size_t key_n, const void* data, size_t n);                                                          // RFC 2104
Key hkdf_extract(const void* salt, size_t salt_n, const void* secret, size_t n);                                                     // RFC 5869
bool hkdf_expand(const Key& prk, std::string_view info, u8* out, size_t out_n);                                                      // out_n <= 8160
void pbkdf2_sha256(const void* pw, size_t pw_n, const void* salt, size_t salt_n, u32 rounds, u8* out, size_t out_n);                  // RFC 8018
bool scrypt(const void* pw, size_t pw_n, const void* salt, size_t salt_n, u32 n, u32 r, u32 p, u8* out, size_t out_n);                // RFC 7914; needs 128 * n * r bytes, false when that is not available

void chacha20_xor(const Key& key, u32 counter, const u8 nonce[12], const u8* in, u8* out, size_t n);                                 // RFC 8439; in and out may be the same
void poly1305(const u8 key[32], const u8* msg, size_t n, u8 tag[16]);
constexpr size_t TAG = 16;
void aead_seal(const Key& key, const u8 nonce[12], const u8* aad, size_t aad_n, const u8* plain, size_t n, u8* out);                  // writes n + TAG bytes; out may equal plain
bool aead_open(const Key& key, const u8 nonce[12], const u8* aad, size_t aad_n, const u8* sealed, size_t n, u8* out);                 // n includes the tag; checks first, writes n - TAG bytes only when genuine

void x25519(u8 out[32], const u8 scalar[32], const u8 point[32]);                                                                    // RFC 7748
void x25519_public(u8 out[32], const u8 scalar[32]);
using Sum512 = std::array<u8, 64>; Sum512 sha512(const void* data, size_t n);                                                         // FIPS 180-4
bool ed25519_ok(const u8 sig[64], const void* msg, size_t n, const u8 pub[32]);                                                      // RFC 8032: has the owner of this public key signed exactly these bytes?
void ed25519_public(u8 pub[32], const u8 seed[32]); void ed25519_sign(u8 sig[64], const void* msg, size_t n, const u8 seed[32]);     // for tests: how long they take depends on the secret, so real keys are only used by tools/package.sh (OpenSSL)
bool same_bytes(const void* a, const void* b, size_t n);    // takes the same time wherever the first difference is
void wipe(void* p, size_t n);                               // the compiler may not remove it
} // namespace bf::net
