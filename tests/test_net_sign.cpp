// The signed list of files that proves a version of the game is ours (src/net/sign.h): what is right is read, and whatever is not exactly right is refused.
#include "net/sign.h"
#include <filesystem>
#include <fstream>
using namespace bf; using namespace bf::net; namespace fs = std::filesystem;
static const u8 TEST_MAKER_SEED[32] = {'o', 'n', 'l', 'y', ' ', 'f', 'o', 'r', ' ', 't', 'e', 's', 't', 's', ',', ' ', 'n', 'e', 'v', 'e', 'r', ' ', 'f', 'o', 'r', ' ', 'u', 's', 'e', 'r', 's', '!'};
static Key test_maker() { Key k; ed25519_public(k.data(), TEST_MAKER_SEED); return k; }
static int checks = 0; static void ok(bool b, const std::string& what) { checks++; if (!b) { printf("FAILED: %s\n", what.c_str()); std::exit(1); } }
static void put(const fs::path& p, std::string_view text) { std::ofstream(p, std::ios::binary) << text; }
static std::string get(const fs::path& p) { std::ifstream f(p, std::ios::binary); return {std::istreambuf_iterator<char>(f), {}}; }
static std::string sign_text(std::string body, const u8* seed = TEST_MAKER_SEED) { u8 s[64]; ed25519_sign(s, body.data(), body.size(), seed); body += "signed "; for (u8 b : s) body += strf("%02x", b); return body + "\n"; }

int main() {
    const Key maker = test_maker(); GameList want, got; want.version = "1.2"; Rng r(5);
    for (auto [n, size] : {std::pair<const char*, u64>{"blackfriday", 4494104}, {"blackfriday.pak", 1566536352}, {"blackfriday_update.pak", 15067048}, {"play.sh", 3662}, {"blackfriday.png", 43087}, {"blackfriday.desktop", 267}, {"README.txt", 4598}, {"LICENSES.txt", 5391}}) { GameFile f{n, size, {}}; for (u8& b : f.sum) b = (u8)r.next(); want.files.push_back(f); }
    const std::string text = game_list_write(want, TEST_MAKER_SEED);
    ok(text.size() < LIST_MAX && game_list_read(text, got, maker) && got.version == "1.2" && got.files.size() == 8, "a right list is read");
    for (size_t i = 0; i < 8; i++) ok(got.files[i].name == want.files[i].name && got.files[i].size == want.files[i].size && got.files[i].sum == want.files[i].sum, "every file of it");
    ok(got.find("play.sh") && !got.find("play") && got.bytes() == 4494104ull + 1566536352 + 15067048 + 3662 + 43087 + 267 + 4598 + 5391, "find and bytes");
    // the key in the program is another one: nothing signed for tests can ever reach a player, and nothing signed by a stranger
    auto refused = [&](const std::string& t, const Key& k, const std::string& what) { GameList o = want; ok(!game_list_read(t, o, k) && o.files.empty() && o.version.empty(), what); };
    refused(text, MAKER_KEY, "signed with the key for tests, read by the real program"); { GameList o; ok(!game_list_read(text, o), "the same without naming a key"); }
    u8 stranger[32]; for (u8& b : stranger) b = (u8)r.next(); refused(game_list_write(want, stranger), maker, "signed by a stranger");
    // any change of any byte, anything cut off, anything added
    for (size_t i = 0; i < text.size(); i++) for (int bit : {0, 5}) { std::string t = text; t[i] = (char)(t[i] ^ (1 << bit)); refused(t, maker, strf("byte %zu changed", i)); }
    for (size_t n = 0; n < text.size(); n += 7) refused(text.substr(0, n), maker, strf("only the first %zu bytes", n));
    refused(text + "\n", maker, "an empty line more"); refused(text + text, maker, "twice"); refused(" " + text, maker, "a space before it"); refused("", maker, "nothing"); refused(std::string(5000, 'x'), maker, "far too long");
    { std::string t = text; const size_t at = t.rfind("signed "); for (size_t i = at + 7; i < t.size(); i++) t[i] = (char)std::toupper(t[i]); refused(t, maker, "the signature in capitals"); }
    { std::string t = text; t.insert(t.rfind("signed "), "file evil.sh 5 " + std::string(64, 'a') + "\n"); refused(t, maker, "a file slipped in behind the signature"); }
    // signed by us, but it makes no sense: refused as well, so that a mistake of ours cannot do harm either
    const std::string h(64, 'a'), top = "Black Friday files 1\nversion 1.2\n", three = "file blackfriday 10 " + h + "\nfile blackfriday.pak 20 " + h + "\nfile play.sh 30 " + h + "\n"; { GameList o; ok(game_list_read(sign_text(top + three), o, maker) && o.files.size() == 3, "the smallest right list"); }
    for (const char* v : {"1", "1.", ".1", "1..2", "1.2.3.4.5", "1.12345", "v1.2", "1.2 ", "1.2/..", "", "-1.2", "1.2b"}) refused(sign_text("Black Friday files 1\nversion " + std::string(v) + "\n" + three), maker, strf("version '%s'", v));
    for (const char* n : {"../play.sh", "/etc/passwd", "blackfriday/x", ".bashrc", "evil.sh", "Blackfriday", "blackfriday.list", "play.sh~", "", "."}) refused(sign_text(top + three + "file " + n + " 5 " + h + "\n"), maker, strf("a file named '%s'", n));
    refused(sign_text(top + three + "file play.sh 30 " + h + "\n"), maker, "a file twice");
    for (const char* s : {"0", "", "-5", "05", "5 5", "99999999999", "4294967297", "1e3", "0x10"}) refused(sign_text(top + three + "file README.txt " + s + " " + h + "\n"), maker, strf("size '%s'", s));
    refused(sign_text(top + "file blackfriday 4000000000 " + h + "\nfile blackfriday.pak 4000000000 " + h + "\nfile play.sh 30 " + h + "\n"), maker, "too much together");
    for (const std::string& s : {std::string(63, 'a'), std::string(65, 'a'), std::string(64, 'A'), std::string(64, 'g'), std::string()}) refused(sign_text(top + three + "file README.txt 5 " + s + "\n"), maker, "a bad check sum");
    refused(sign_text(top), maker, "no files"); refused(sign_text(top + "file blackfriday 10 " + h + "\nfile blackfriday.pak 20 " + h + "\n"), maker, "no start script"); refused(sign_text("Black Friday files 2\nversion 1.2\n" + three), maker, "another kind of list");
    refused(sign_text(top + three + "\n"), maker, "an empty line"); refused(sign_text(top + three + "hello\n"), maker, "a strange line"); refused(sign_text(top + three + "file README.txt 5 " + h), maker, "a line without an end"); refused(sign_text(top + three + "file README.txt 5 " + h + "\r\n"), maker, "a line end of another system"); refused(sign_text(top + three + "version 1.3\n"), maker, "two versions");
    // older and newer
    const char* order[] = {"0.9", "1.0", "1.1", "1.1.1", "1.1.2", "1.1.10", "1.2", "1.9", "1.10", "2.0", "10.0"}; for (int a = 0; a < 11; a++) for (int b = 0; b < 11; b++) ok(version_order(order[a], order[b]) == (a < b ? -1 : a > b), strf("%s against %s", order[a], order[b]));
    ok(!version_order("1.2", "1.2.0") && !version_order("1.2.0.0", "1.2") && version_order("1.2", "1.2.1") < 0, "missing parts count as 0");

    // a real folder, and the script that signs packages (OpenSSL, another implementation): the very same text comes out
    const fs::path dir = fs::temp_directory_path() / strf("bf_sign_%llx", (unsigned long long)os_random_u64()); fs::create_directories(dir); GameList small; small.version = "1.2.3";
    for (const char* n : {"blackfriday", "blackfriday.pak", "blackfriday_update.pak", "play.sh", "README.txt"}) { std::string d((size_t)r.irange(1, 700000), 0); for (char& c : d) c = (char)r.next(); put(dir / n, d); small.files.push_back({n, d.size(), sha256(d.data(), d.size())}); }
    const std::string mine = game_list_write(small, TEST_MAKER_SEED); put(dir / LIST_NAME, mine); GameList o; std::string why = game_folder_check(dir.string(), o, maker); ok(why.empty() && o.version == "1.2.3" && o.files.size() == 5, "a whole folder: " + why);
    ok(!game_folder_check(dir.string(), o).empty() && o.files.empty(), "the real program does not take the key for tests");
    const char* root = std::getenv("BF_ROOT"); const fs::path script = fs::path(root ? root : BF_DEV_DATA_DIR "/..") / "tools/sign_list.sh"; std::string note = "tools/sign_list.sh was not there";
    if (fs::exists(script) && !std::system("command -v openssl > /dev/null")) {
        u8 der[48] = {0x30, 0x2e, 2, 1, 0, 0x30, 5, 6, 3, 0x2b, 0x65, 0x70, 4, 0x22, 4, 0x20}; std::memcpy(der + 16, TEST_MAKER_SEED, 32); const char* abc = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/"; std::string pem = "-----BEGIN PRIVATE KEY-----\n";
        for (int i = 0; i < 48; i += 3) { const u32 v = (u32)der[i] << 16 | (u32)der[i + 1] << 8 | der[i + 2]; for (int k = 18; k >= 0; k -= 6) pem += abc[v >> k & 63]; }
        fs::create_directories(dir / "key"); put(dir / "key/k.pem", pem + "\n-----END PRIVATE KEY-----\n"); fs::remove(dir / LIST_NAME);
        ok(!std::system(("'" + script.string() + "' '" + dir.string() + "' 1.2.3 '" + (dir / "key/k.pem").string() + "'").c_str()) && get(dir / LIST_NAME) == mine, "tools/sign_list.sh writes the same list"); note = "the same as tools/sign_list.sh with OpenSSL";
    }
    for (const char* n : {"blackfriday", "blackfriday.pak", "play.sh"}) { const std::string was = get(dir / n); std::string d = was; d[d.size() / 2] ^= 1; put(dir / n, d); ok(game_folder_check(dir.string(), o, maker) == std::string(n) + " is not the file of version 1.2.3", "a changed file"); put(dir / n, was.substr(1)); ok(!game_folder_check(dir.string(), o, maker).empty(), "a shorter file"); fs::remove(dir / n); ok(game_folder_check(dir.string(), o, maker) == std::string(n) + " cannot be read", "a missing file"); put(dir / n, was); }
    ok(game_folder_check(dir.string(), o, maker).empty(), "all well again"); fs::remove(dir / LIST_NAME); ok(!game_folder_check(dir.string(), o, maker).empty(), "no list"); fs::remove_all(dir);
    f64 t = time_now(); for (int i = 0; i < 20; i++) ok(game_list_read(text, got, maker), "again"); const f64 one = (time_now() - t) / 20; std::vector<u8> big(32 << 20); t = time_now(); sha256(big.data(), big.size()); const f64 rate = 32 / (time_now() - t);
    printf("sign ok: %d checks, %s; a list takes %.2f ms, check sums %.0f MB a second\n", checks, note.c_str(), one * 1e3, rate);
}
