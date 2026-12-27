// The cryptography in src/net/crypto.cpp against the vectors printed in the RFCs, plus tamper checks.
#include "net/crypto.h"
using namespace bf; using namespace bf::net;
static std::vector<u8> hex(std::string_view s) { std::vector<u8> r; int hi = -1; for (char c : s) { int v = c >= '0' && c <= '9' ? c - '0' : c >= 'a' && c <= 'f' ? c - 'a' + 10 : -1; if (v < 0) continue; if (hi < 0) hi = v; else { r.push_back((u8)(hi * 16 + v)); hi = -1; } } return r; }
static bool eq(const void* p, std::string_view want) { auto w = hex(want); return !std::memcmp(p, w.data(), w.size()); }
template <size_t N> static bool eq(const std::array<u8, N>& a, std::string_view want) { return hex(want).size() == N && eq(a.data(), want); }
static Key key_of(std::string_view h) { auto v = hex(h); Key k{}; std::memcpy(k.data(), v.data(), std::min<size_t>(32, v.size())); return k; }

static void hashes() {
    BF_ASSERT(eq(sha256("", 0), "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"));
    BF_ASSERT(eq(sha256("abc", 3), "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"));
    const char* two = "abcdbcdecdefdefgefghfghighijhijkijkljklmklmnlmnomnopnopq"; BF_ASSERT(eq(sha256(two, 56), "248d6a61d20638b8e5c026930c3e6039a33ce45964ff2167f6ecedd419db06c1"));
    Sha256 m; std::string a(1000, 'a'); for (int i = 0; i < 1000; i++) m.add(a.data(), 1000); BF_ASSERT(eq(m.done(), "cdc76e5c9914fb9281a1c7e284d73e67f1809a48a497200e046d39ccc7112cd0"));
    Rng r(1); std::vector<u8> d(700); for (u8& b : d) b = (u8)r.next();                                // the same bytes in pieces of any size give the same hash
    for (int k = 0; k < 300; k++) { const size_t n = (size_t)r.irange(0, 700); Sha256 s; for (size_t at = 0; at < n;) { const size_t c = std::min<size_t>(n - at, (size_t)r.irange(1, 90)); s.add(&d[at], c); at += c; } BF_ASSERT(s.done() == sha256(d.data(), n)); }
    // RFC 4231, cases 1, 2, 3, 6 (key longer than a block), 7
    auto k1 = std::vector<u8>(20, 0x0b); BF_ASSERT(eq(hmac_sha256(k1.data(), 20, "Hi There", 8), "b0344c61d8db38535ca8afceaf0bf12b881dc200c9833da726e9376c2e32cff7"));
    BF_ASSERT(eq(hmac_sha256("Jefe", 4, "what do ya want for nothing?", 28), "5bdcc146bf60754e6a042426089575c75a003f089d2739839dec58b964ec3843"));
    auto k3 = std::vector<u8>(20, 0xaa), d3 = std::vector<u8>(50, 0xdd); BF_ASSERT(eq(hmac_sha256(k3.data(), 20, d3.data(), 50), "773ea91e36800e46854db8ebd09181a72959098b3ef8c122d9635514ced565fe"));
    auto k6 = std::vector<u8>(131, 0xaa); const char* t6 = "Test Using Larger Than Block-Size Key - Hash Key First"; BF_ASSERT(eq(hmac_sha256(k6.data(), 131, t6, std::strlen(t6)), "60e431591ee0b67f0d8a26aacbf5b77f8e0bc6213728c5140546040f0ee37f54"));
    const char* t7 = "This is a test using a larger than block-size key and a larger than block-size data. The key needs to be hashed before being used by the HMAC algorithm."; BF_ASSERT(eq(hmac_sha256(k6.data(), 131, t7, std::strlen(t7)), "9b09ffa71b942fcb27635fbcd5b0e944bfdc63644f0713938a7f51535c3a35e2"));
    // RFC 5869, cases 1 and 3
    auto ikm = std::vector<u8>(22, 0x0b), salt = hex("000102030405060708090a0b0c"), info = hex("f0f1f2f3f4f5f6f7f8f9"); u8 okm[42]; Key prk = hkdf_extract(salt.data(), salt.size(), ikm.data(), 22);
    BF_ASSERT(eq(prk, "077709362c2e32df0ddc3f0dc47bba6390b6c73bb50f9c3122ec844ad7c2b3e5")); BF_ASSERT(hkdf_expand(prk, {(const char*)info.data(), info.size()}, okm, 42)); BF_ASSERT(eq(okm, "3cb25f25faacd57a90434f64d0362f2a2d2d0a90cf1a5a4c5db02d56ecc4c5bf34007208d5b887185865"));
    prk = hkdf_extract("", 0, ikm.data(), 22); BF_ASSERT(hkdf_expand(prk, "", okm, 42)); BF_ASSERT(eq(okm, "8da4e775a563c18f715f802a063c5a31b8a11f5c5ee1879ec3454e5f3c738d2d9d201395faa4b61a96c8"));
    std::vector<u8> big(9000); BF_ASSERT(hkdf_expand(prk, "x", big.data(), 8160) && !hkdf_expand(prk, "x", big.data(), 8161));
    // RFC 7914, section 11 and 12
    u8 o[64]; pbkdf2_sha256("passwd", 6, "salt", 4, 1, o, 64); BF_ASSERT(eq(o, "55ac046e56e3089fec1691c22544b605f94185216dde0465e68b9d57c20dacbc49ca9cccf179b645991664b39d77ef317c71b845b1e30bd509112041d3a19783"));
    pbkdf2_sha256("Password", 8, "NaCl", 4, 80000, o, 64); BF_ASSERT(eq(o, "4ddcd8f60b98be21830cee5ef22701f9641a4418d04c0414aeff08876b34ab56a1d425a1225833549adb841b51c9b3176a272bdebba1d078478f62b397f33c8d"));
    BF_ASSERT(scrypt("", 0, "", 0, 16, 1, 1, o, 64)); BF_ASSERT(eq(o, "77d6576238657b203b19ca42c18a0497f16b4844e3074ae8dfdffa3fede21442fcd0069ded0948f8326a753a0fc81f17e8d3e0fb2e0d3628cf35e20c38d18906"));
    BF_ASSERT(scrypt("password", 8, "NaCl", 4, 1024, 8, 16, o, 64)); BF_ASSERT(eq(o, "fdbabe1c9d3472007856e7190d01e9fe7c6ad7cbc8237830e77376634b3731622eaf30d92e22a3886ff109279d9830dac727afb94a83ee6d8360cbdfa2cc0640"));
    BF_ASSERT(scrypt("pleaseletmein", 13, "SodiumChloride", 14, 16384, 8, 1, o, 64)); BF_ASSERT(eq(o, "7023bdcb3afd7348461c06cd81fd38ebfda8fbba904f8e3ea9b543f6545da1f2d5432955613f0fcf62d49705242a9af9e61e85dc0d651e40dfcf017b45575887"));
    BF_ASSERT(!scrypt("a", 1, "b", 1, 1000, 8, 1, o, 64) && !scrypt("a", 1, "b", 1, 0, 8, 1, o, 64));
}
static void ciphers() {
    // RFC 8439, 2.4.2
    const Key k = key_of("000102030405060708090a0b0c0d0e0f101112131415161718191a1b1c1d1e1f"); const std::string sun = "Ladies and Gentlemen of the class of '99: If I could offer you only one tip for the future, sunscreen would be it.";
    auto n1 = hex("000000000000004a00000000"); std::vector<u8> out(sun.size()); chacha20_xor(k, 1, n1.data(), (const u8*)sun.data(), out.data(), sun.size());
    BF_ASSERT(eq(out.data(), "6e2e359a2568f98041ba0728dd0d6981e97e7aec1d4360c20a27afccfd9fae0bf91b65c5524733ab8f593dabcd62b3571639d624e65152ab8f530c359f0861d807ca0dbf500d6a6156a38e088a22b65e52bc514d16ccf806818ce91ab77937365af90bbf74a35be6b40b8eedf2785e42874d"));
    // RFC 8439, 2.5.2 and the edge cases of A.3 (values around 2^130 - 5)
    u8 tag[16]; const char* msg = "Cryptographic Forum Research Group"; poly1305(hex("85d6be7857556d337f4452fe42d506a80103808afb0db2fd4abff6af4149f51b").data(), (const u8*)msg, 34, tag); BF_ASSERT(eq(tag, "a8061dc1305136c6c22b8baf0c0127a9"));
    auto p = [&](const char* key, const char* m, const char* want) { auto kk = hex(key), mm = hex(m); poly1305(kk.data(), mm.data(), mm.size(), tag); BF_ASSERT(eq(tag, want)); };
    p("0200000000000000000000000000000000000000000000000000000000000000", "ffffffffffffffffffffffffffffffff", "03000000000000000000000000000000");
    p("02000000000000000000000000000000ffffffffffffffffffffffffffffffff", "02000000000000000000000000000000", "03000000000000000000000000000000");
    p("0100000000000000000000000000000000000000000000000000000000000000", "fffffffffffffffffffffffffffffffff0ffffffffffffffffffffffffffffff11000000000000000000000000000000", "05000000000000000000000000000000");
    p("0100000000000000000000000000000000000000000000000000000000000000", "fffffffffffffffffffffffffffffffffbfefefefefefefefefefefefefefefe01010101010101010101010101010101", "00000000000000000000000000000000");
    p("0200000000000000000000000000000000000000000000000000000000000000", "fdffffffffffffffffffffffffffffff", "faffffffffffffffffffffffffffffff");
    p("0100000000000000040000000000000000000000000000000000000000000000", "e33594d7505e43b900000000000000003394d7505e4379cd01000000000000000000000000000000000000000000000001000000000000000000000000000000", "14000000000000005500000000000000");
    p("0100000000000000040000000000000000000000000000000000000000000000", "e33594d7505e43b900000000000000003394d7505e4379cd010000000000000000000000000000000000000000000000", "13000000000000000000000000000000");
    // RFC 8439, 2.8.2
    const Key ak = key_of("808182838485868788898a8b8c8d8e8f909192939495969798999a9b9c9d9e9f"); auto nonce = hex("070000004041424344454647"), aad = hex("50515253c0c1c2c3c4c5c6c7"); std::vector<u8> sealed(sun.size() + TAG);
    aead_seal(ak, nonce.data(), aad.data(), aad.size(), (const u8*)sun.data(), sun.size(), sealed.data());
    BF_ASSERT(eq(sealed.data(), "d31a8d34648e60db7b86afbc53ef7ec2a4aded51296e08fea9e2b5a736ee62d63dbea45e8ca9671282fafb69da92728b1a71de0a9e060b2905d6a5b67ecd3b3692ddbd7f2d778b8c9803aee328091b58fab324e4fad675945585808b4831d7bc3ff4def08e4b7a9de576d26586cec64b6116"));
    BF_ASSERT(eq(sealed.data() + sun.size(), "1ae10b594f09e26a7e902ecbd0600691")); std::vector<u8> back(sun.size()); BF_ASSERT(aead_open(ak, nonce.data(), aad.data(), aad.size(), sealed.data(), sealed.size(), back.data()) && !std::memcmp(back.data(), sun.data(), sun.size()));
    // RFC 8439, A.5
    const Key bk = key_of("1c9240a5eb55d38af333888604f6b5f0473917c1402b80099dca5cbc207075c0"); auto bn = hex("000000000102030405060708"), ba = hex("f33388860000000000004e91");
    auto ct = hex("64a0861575861af460f062c79be643bd5e805cfd345cf389f108670ac76c8cb24c6cfc18755d43eea09ee94e382d26b0bdb7b73c321b0100d4f03b7f355894cf332f830e710b97ce98c8a84abd0b948114ad176e008d33bd60f982b1ff37c8559797a06ef4f0ef61c186324e2b3506383606907b6a7c02b0f9f6157b53c867e4b9166c767b804d46a59b5216cde7a4e99040c5a40433225ee282a1b0a06c523eaf4534d7f83fa1155b0047718cbc546a0d072b04b3564eea1b422273f548271a0bb2316053fa76991955ebd63159434ecebb4e466dae5a1073a6727627097a1049e617d91d361094fa68f0ff77987130305beaba2eda04df997b714d6c6f2c29a6ad5cb4022b02709beead9d67890cbb22392336fea1851f38");
    std::vector<u8> pt(ct.size()); BF_ASSERT(aead_open(bk, bn.data(), ba.data(), ba.size(), ct.data(), ct.size(), pt.data())); BF_ASSERT(!std::memcmp(pt.data(), "Internet-Drafts are draft documents valid for a maximum of six months", 69));
    // every single flipped bit is noticed, in the data, the tag, the header and the nonce; nothing is written then
    Rng r(7);
    for (int t = 0; t < 4000; t++) {
        u8 body[96], hdr[9], non[12], enc[96 + TAG], dec[96]; Key rk; const size_t n = (size_t)r.irange(0, 96); for (u8& b : body) b = (u8)r.next(); for (u8& b : hdr) b = (u8)r.next(); for (u8& b : non) b = (u8)r.next(); for (u8& b : rk) b = (u8)r.next();
        aead_seal(rk, non, hdr, 9, body, n, enc); BF_ASSERT(aead_open(rk, non, hdr, 9, enc, n + TAG, dec) && !std::memcmp(dec, body, n)); std::memset(dec, 0xEE, 96);
        const int bit = 1 << r.irange(0, 7); switch (r.irange(0, 3)) { case 0: enc[r.irange(0, (int)(n + TAG) - 1)] ^= (u8)bit; break; case 1: hdr[r.irange(0, 8)] ^= (u8)bit; break; case 2: non[r.irange(0, 11)] ^= (u8)bit; break; default: rk[(size_t)r.irange(0, 31)] ^= (u8)bit; }
        BF_ASSERT(!aead_open(rk, non, hdr, 9, enc, n + TAG, dec)); for (u8 b : dec) BF_ASSERT(b == 0xEE);
    }
    u8 tiny[16] = {}; BF_ASSERT(!aead_open(ak, nonce.data(), nullptr, 0, tiny, 0, tiny) && !aead_open(ak, nonce.data(), nullptr, 0, tiny, 15, tiny));
}
static void curve() {
    u8 out[32];                                             // RFC 7748, 5.2 and 6.1
    x25519(out, hex("a546e36bf0527c9d3b16154b82465edd62144c0ac1fc5a18506a2244ba449ac4").data(), hex("e6db6867583030db3594c1a424b15f7c726624ec26b3353b10a903a6d0ab1c4c").data()); BF_ASSERT(eq(out, "c3da55379de9c6908e94ea4df28d084f32eccf03491c71f754b4075577a28552"));
    x25519(out, hex("4b66e9d4d1b4673c5ad22691957d6af5c11b6421e0ea01d42ca4169e7918ba0d").data(), hex("e5210f12786811d3f4b7959d0538ae2c31dbe7106fc03c3efc4cd549c715a493").data()); BF_ASSERT(eq(out, "95cbde9476e8907d7aade45cb4b873f88b595a68799fa152e6f8f7647aac7957"));
    auto alice = hex("77076d0a7318a57d3c16c17251b26645df4c2f87ebc0992ab177fba51db92c2a"), bob = hex("5dab087e624a8a4b79e17f8b83800ee66f3bb1292618b6fd1c2f8b27ff88e0eb"); u8 ap[32], bp[32], s1[32], s2[32];
    x25519_public(ap, alice.data()); x25519_public(bp, bob.data()); BF_ASSERT(eq(ap, "8520f0098930a754748b7ddcb43ef75a0dbf3a0d26381af4eba4a98eaa9b4e6a") && eq(bp, "de9edb7d7b7dc1b4d35b61c2ece435373f8343c85b78674dadfc7e146f882b4f"));
    x25519(s1, alice.data(), bp); x25519(s2, bob.data(), ap); BF_ASSERT(eq(s1, "4a5d9d5ba4ce2de1728e3bf480350f25e07e21c947d19e3376f09b3c1e161742") && !std::memcmp(s1, s2, 32));
    u8 k[32] = {9}, u[32] = {9}; for (int i = 1; i <= 1000; i++) { x25519(out, k, u); std::memcpy(u, k, 32); std::memcpy(k, out, 32); if (i == 1) BF_ASSERT(eq(k, "422c8e7a6227d7bca1350b3e2bb7279f7897b87bb6854b783c60e80311ae3079")); }
    BF_ASSERT(eq(k, "684cf59ba83309552800ef566f2f4d3c1c3887c49360e3875f2eb94d99532c51"));
    Rng r(3); for (int t = 0; t < 200; t++) { u8 x[32], y[32]; for (u8& b : x) b = (u8)r.next(); for (u8& b : y) b = (u8)r.next(); x25519_public(ap, x); x25519_public(bp, y); x25519(s1, x, bp); x25519(s2, y, ap); BF_ASSERT(!std::memcmp(s1, s2, 32)); }
}
static void signatures() {
    BF_ASSERT(eq(sha512("", 0), "cf83e1357eefb8bdf1542850d66d8007d620e4050b5715dc83f4a921d36ce9ce47d0d13c5d85f2b0ff8318d2877eec2f63b931bd47417a81a538327af927da3e"));
    BF_ASSERT(eq(sha512("abc", 3), "ddaf35a193617abacc417349ae20413112e6fa4e89a97ea20a9eeee64b55d39a2192992a274fc1a836ba3c23a3feebbd454d4423643ce80e2a9ac94fa54ca49f"));
    // RFC 8032, 7.1, tests 1 to 3
    const char* rfc[3][4] = {{"9d61b19deffd5a60ba844af492ec2cc44449c5697b326919703bac031cae7f60", "d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a", "", "e5564300c360ac729086e2cc806e828a84877f1eb8e5d974d873e065224901555fb8821590a33bacc61e39701cf9b46bd25bf5f0595bbe24655141438e7a100b"},
        {"4ccd089b28ff96da9db6c346ec114e0f5b8a319f35aba624da8cf6ed4fb8a6fb", "3d4017c3e843895a92b70aa74d1b7ebc9c982ccf2ec4968cc0cd55f12af4660c", "72", "92a009a9f0d4cab8720e820b5f642540a2b27b5416503f8fb3762223ebdb69da085ac1e43e15996e458f3613d0f11d8c387b2eaeb4302aeeb00d291612bb0c00"},
        {"c5aa8df43f9f837bedb7442f31dcb7b166d38535076f094b85ce3a2e0b4458f7", "fc51cd8e6218a1a38da47ed00230f0580816ed13ba3303ac5deb911548908025", "af82", "6291d657deec24024827e69c3abe01a30ce548a284743a445e3680d7db5ac3ac18ff9b538d16f290ae67f760984dc6594a7c15e9716ed28dc027beceea1ec40a"}};
    for (auto& v : rfc) {
        const auto seed = hex(v[0]), pub = hex(v[1]), m = hex(v[2]), sig = hex(v[3]); u8 a[32], b[64]; ed25519_public(a, seed.data()); ed25519_sign(b, m.data(), m.size(), seed.data());
        BF_ASSERT(eq(a, v[1]) && eq(b, v[3]) && ed25519_ok(sig.data(), m.data(), m.size(), pub.data()));
    }
    // whatever is changed, by a single bit: the signature, the text, the key. And the second way to write a signature (S + the order of the group) is refused too
    Rng r(11); std::vector<u8> m(180), seed(32), other(32); for (u8& b : m) b = (u8)r.next(); for (u8& b : seed) b = (u8)r.next(); for (u8& b : other) b = (u8)r.next();
    u8 pub[32], pub2[32], sig[64]; ed25519_public(pub, seed.data()); ed25519_public(pub2, other.data()); ed25519_sign(sig, m.data(), m.size(), seed.data()); auto ok = [&] { return ed25519_ok(sig, m.data(), m.size(), pub); }; BF_ASSERT(ok());
    for (int i = 0; i < 512; i++) { sig[i / 8] ^= (u8)(1 << i % 8); BF_ASSERT(!ok()); sig[i / 8] ^= (u8)(1 << i % 8); }
    for (int i = 0; i < 256; i++) { pub[i / 8] ^= (u8)(1 << i % 8); BF_ASSERT(!ok()); pub[i / 8] ^= (u8)(1 << i % 8); }
    for (size_t i = 0; i < m.size() * 8; i += 3) { m[i / 8] ^= (u8)(1 << i % 8); BF_ASSERT(!ok()); m[i / 8] ^= (u8)(1 << i % 8); }
    BF_ASSERT(ok() && !ed25519_ok(sig, m.data(), m.size() - 1, pub) && !ed25519_ok(sig, m.data(), m.size(), pub2));
    const auto order = hex("edd3f55c1a631258d69cf7a2def9de1400000000000000000000000000000010"); u8 twice[64]; std::memcpy(twice, sig, 64); int c = 0; for (size_t i = 0; i < 32; i++) { c += twice[32 + i] + order[i]; twice[32 + i] = (u8)c; c >>= 8; }
    BF_ASSERT(!ed25519_ok(twice, m.data(), m.size(), pub));
    u8 none[64] = {}, zero[32] = {}, one[32] = {1}, big[32]; std::memset(big, 0xff, 32); BF_ASSERT(!ed25519_ok(none, m.data(), m.size(), pub) && !ed25519_ok(sig, m.data(), m.size(), zero) && !ed25519_ok(sig, m.data(), m.size(), one) && !ed25519_ok(sig, m.data(), m.size(), big));
    for (int i = 0; i < 40; i++) { std::vector<u8> t((size_t)r.irange(0, 400)); for (u8& b : t) b = (u8)r.next(); for (u8& b : seed) b = (u8)r.next(); ed25519_public(pub, seed.data()); ed25519_sign(sig, t.data(), t.size(), seed.data()); BF_ASSERT(ed25519_ok(sig, t.data(), t.size(), pub)); }
}
static void print(const char* op, std::initializer_list<std::pair<const u8*, size_t>> parts) { std::string l = op; for (auto& [p, n] : parts) { l += ' '; if (!n) l += '-'; for (size_t i = 0; i < n; i++) l += strf("%02x", p[i]); } puts(l.c_str()); }
static void vectors(int count) {                            // random questions with our answers, for tests/net/crosscheck.py to compare with another implementation
    Rng r(os_random_u64()); auto rnd = [&](size_t n) { std::vector<u8> v(n); for (u8& b : v) b = (u8)r.next(); return v; };
    for (int i = 0; i < count; i++) {
        const auto m = rnd((size_t)r.irange(0, 300)), k = rnd((size_t)r.irange(0, 150)), key = rnd(32), non = rnd(12), aad = rnd((size_t)r.irange(0, 40)), pw = rnd((size_t)r.irange(1, 80)), salt = rnd((size_t)r.irange(0, 40)); Key kk; std::memcpy(kk.data(), key.data(), 32);
        const Key h = sha256(m.data(), m.size()), mac = hmac_sha256(k.data(), k.size(), m.data(), m.size()); print("sha256", {{m.data(), m.size()}, {h.data(), 32}}); print("hmac", {{k.data(), k.size()}, {m.data(), m.size()}, {mac.data(), 32}});
        std::vector<u8> sealed(m.size() + TAG); aead_seal(kk, non.data(), aad.data(), aad.size(), m.data(), m.size(), sealed.data()); print("aead", {{key.data(), 32}, {non.data(), 12}, {aad.data(), aad.size()}, {m.data(), m.size()}, {sealed.data(), sealed.size()}});
        const auto a = rnd(32), b = rnd(32); u8 bp[32], s[32]; x25519_public(bp, b.data()); x25519(s, a.data(), bp); print("x25519", {{a.data(), 32}, {bp, 32}, {s, 32}});
        if (i % 4 == 0) {                                                            // a signature, and one that somebody has touched, with our verdict about it
            const Sum512 h5 = sha512(m.data(), m.size()); print("sha512", {{m.data(), m.size()}, {h5.data(), 64}}); u8 pub[32], sig[64]; ed25519_public(pub, a.data()); ed25519_sign(sig, m.data(), m.size(), a.data()); print("ed25519", {{a.data(), 32}, {m.data(), m.size()}, {pub, 32}, {sig, 64}});
            if (r.irange(0, 3)) { const int at = r.irange(0, 95); (at < 64 ? sig[at] : pub[at - 64]) ^= (u8)(1 << r.irange(0, 7)); }
            const u8 fine = ed25519_ok(sig, m.data(), m.size(), pub); print("ed25519ok", {{pub, 32}, {m.data(), m.size()}, {sig, 64}, {&fine, 1}});
        }
        if (i % 20 == 0) { u8 o[64]; const u32 n = 1u << r.irange(1, 10), rr = (u32)r.irange(1, 8), pp = (u32)r.irange(1, 3); BF_ASSERT(scrypt(pw.data(), pw.size(), salt.data(), salt.size(), n, rr, pp, o, 64)); print(strf("scrypt %u %u %u", n, rr, pp).c_str(), {{pw.data(), pw.size()}, {salt.data(), salt.size()}, {o, 64}}); pbkdf2_sha256(pw.data(), pw.size(), salt.data(), salt.size(), 7, o, 50); print("pbkdf2", {{pw.data(), pw.size()}, {salt.data(), salt.size()}, {o, 50}}); u8 okm[100]; const Key prk = hkdf_extract(salt.data(), salt.size(), m.data(), m.size()); BF_ASSERT(hkdf_expand(prk, "context", okm, 100)); print("hkdf", {{salt.data(), salt.size()}, {m.data(), m.size()}, {okm, 100}}); }
    }
}
int main(int argc, char** argv) {
    if (argc > 2 && std::string_view(argv[1]) == "vectors") { vectors(atoi(argv[2])); return 0; }
    hashes(); ciphers(); curve(); signatures();
    BF_ASSERT(same_bytes("abc", "abc", 3) && !same_bytes("abc", "abd", 3) && same_bytes("", "", 0));
    f64 t = time_now(); u8 o[32]; BF_ASSERT(scrypt("K7QM2XWP", 8, "x", 1, 1 << 16, 8, 1, o, 32)); const f64 slow = time_now() - t; t = time_now(); u8 a[32] = {5}, b[32]; for (int i = 0; i < 100; i++) x25519_public(b, a); const f64 dh = (time_now() - t) / 100;
    std::vector<u8> buf(1200 + TAG); Key k{}; u8 n[12] = {}; t = time_now(); for (int i = 0; i < 20000; i++) aead_seal(k, n, n, 9, buf.data(), 1200, buf.data()); const f64 seal = (time_now() - t) / 20000;
    printf("crypto ok: scrypt 64 MB %.0f ms, x25519 %.0f us, sealing a 1200 byte packet %.1f us\n", slow * 1e3, dh * 1e6, seal * 1e6);
}
