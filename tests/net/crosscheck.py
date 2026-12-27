#!/usr/bin/env python3
"""Compares src/net/crypto.cpp with Python's hashlib and the system's OpenSSL on random inputs.   usage: crosscheck.py <test_net_crypto> [count]"""
import ctypes, hashlib, hmac, subprocess, sys
lib = ctypes.CDLL("libcrypto.so.3"); P = ctypes.c_void_p
for f in ("EVP_CIPHER_CTX_new", "EVP_chacha20_poly1305", "EVP_PKEY_new_raw_private_key", "EVP_PKEY_new_raw_public_key", "EVP_PKEY_CTX_new", "EVP_MD_CTX_new"): getattr(lib, f).restype = P
def seal(key, nonce, aad, msg):
    c = P(lib.EVP_CIPHER_CTX_new()); n = ctypes.c_int(); out = ctypes.create_string_buffer(len(msg) + 16); tag = ctypes.create_string_buffer(16)
    assert lib.EVP_EncryptInit_ex(c, P(lib.EVP_chacha20_poly1305()), None, key, nonce) == 1
    if aad: assert lib.EVP_EncryptUpdate(c, None, ctypes.byref(n), aad, len(aad)) == 1
    done = 0
    if msg: assert lib.EVP_EncryptUpdate(c, out, ctypes.byref(n), msg, len(msg)) == 1; done = n.value
    assert lib.EVP_EncryptFinal_ex(c, ctypes.byref(out, done), ctypes.byref(n)) == 1 and lib.EVP_CIPHER_CTX_ctrl(c, 0x10, 16, tag) == 1; lib.EVP_CIPHER_CTX_free(c); return out.raw[:len(msg)] + tag.raw
def x25519(a, b):
    k = P(lib.EVP_PKEY_new_raw_private_key(1034, None, a, ctypes.c_size_t(32))); p = P(lib.EVP_PKEY_new_raw_public_key(1034, None, b, ctypes.c_size_t(32))); c = P(lib.EVP_PKEY_CTX_new(k, None)); n = ctypes.c_size_t(32); out = ctypes.create_string_buffer(32)
    assert lib.EVP_PKEY_derive_init(c) == 1 and lib.EVP_PKEY_derive_set_peer(c, p) == 1 and lib.EVP_PKEY_derive(c, out, ctypes.byref(n)) == 1; lib.EVP_PKEY_CTX_free(c); lib.EVP_PKEY_free(k); lib.EVP_PKEY_free(p); return out.raw
def ed_sign(seed, msg):
    k = P(lib.EVP_PKEY_new_raw_private_key(1087, None, seed, ctypes.c_size_t(32))); n = ctypes.c_size_t(32); pub = ctypes.create_string_buffer(32); assert lib.EVP_PKEY_get_raw_public_key(k, pub, ctypes.byref(n)) == 1
    c = P(lib.EVP_MD_CTX_new()); sig = ctypes.create_string_buffer(64); n = ctypes.c_size_t(64); assert lib.EVP_DigestSignInit(c, None, None, None, k) == 1 and lib.EVP_DigestSign(c, sig, ctypes.byref(n), msg, ctypes.c_size_t(len(msg))) == 1
    lib.EVP_MD_CTX_free(c); lib.EVP_PKEY_free(k); return pub.raw, sig.raw
def ed_ok(pub, msg, sig):
    raw = lib.EVP_PKEY_new_raw_public_key(1087, None, pub, ctypes.c_size_t(32))
    if not raw: return b"\0"
    k = P(raw); c = P(lib.EVP_MD_CTX_new()); fine = lib.EVP_DigestVerifyInit(c, None, None, None, k) == 1 and lib.EVP_DigestVerify(c, sig, ctypes.c_size_t(64), msg, ctypes.c_size_t(len(msg))) == 1
    lib.EVP_MD_CTX_free(c); lib.EVP_PKEY_free(k); lib.ERR_clear_error(); return b"\1" if fine else b"\0"
def hkdf(salt, ikm, info, n):
    prk = hmac.new(salt or bytes(32), ikm, "sha256").digest(); t = out = b""; i = 1
    while len(out) < n: t = hmac.new(prk, t + info + bytes([i]), "sha256").digest(); out += t; i += 1
    return out[:n]
count = {}
for line in subprocess.run([sys.argv[1], "vectors", sys.argv[2] if len(sys.argv) > 2 else "2000"], capture_output=True, text=True, check=True).stdout.splitlines():
    w = line.split(); op = w[0]; nums = [int(x) for x in w[1:4]] if op == "scrypt" else []; v = [b"" if x == "-" else bytes.fromhex(x) for x in w[1 + len(nums):]]; want = v[-1]
    got = {"sha512": lambda: hashlib.sha512(v[0]).digest(), "ed25519": lambda: (lambda k: k[1] if k[0] == v[2] else b"")(ed_sign(v[0], v[1])), "ed25519ok": lambda: ed_ok(*v[:3]), "sha256": lambda: hashlib.sha256(v[0]).digest(), "hmac": lambda: hmac.new(v[0], v[1], "sha256").digest(), "aead": lambda: seal(*v[:4]), "x25519": lambda: x25519(v[0], v[1]), "scrypt": lambda: hashlib.scrypt(v[0], salt=v[1], n=nums[0], r=nums[1], p=nums[2], dklen=64), "pbkdf2": lambda: hashlib.pbkdf2_hmac("sha256", v[0], v[1], 7, 50), "hkdf": lambda: hkdf(v[0], v[1], b"context", 100)}[op]()
    if got != want: sys.exit("DIFFERENT: " + line)
    count[op] = count.get(op, 0) + 1
print("same results as OpenSSL and hashlib: " + ", ".join(f"{n} {k}" for k, n in count.items()))
