// The words of a generated password: the right number, easy letters, nothing rude, and no two that sound alike on the phone.
// `test_net_words pairs` prints the pairs that come closest to each other, `test_net_words examples` twenty passwords.
#include "net/net.h"
#include "net/room.h"
#include "net/sound.h"
#include <map>
#include <set>
using namespace bf; using namespace bf::net;
int main(int argc, char** argv) {
    std::set<std::string> all; std::vector<std::string> sounds;
    for (int i = 0; i < 1024; i++) {
        const char* w = WORDS[i]; const size_t n = strnlen(w, 8); BF_ASSERT(n >= 3 && n <= 7); for (size_t k = 0; k < n; k++) BF_ASSERT(w[k] >= 'a' && w[k] <= 'z');
        BF_ASSERT(all.insert(w).second); if (i) BF_ASSERT(std::strcmp(WORDS[i - 1], w) < 0); sounds.push_back(sound::of(w));
    }
    // Never: words that are written in more than one way or sound like another word, names of products, and everything that could embarrass somebody who has to read it out.
    for (const char* w : {"flower", "flour", "wood", "wave", "story", "muscle", "stairs", "knight", "night", "pear", "pair", "sail", "sale", "tail", "tale", "color", "colour", "harbor", "theater", "center", "gray", "grey", "tire", "pajama", "donut", "yogurt", "omelet", "aluminum",
                          "apple", "amazon", "target", "oracle", "puma", "jaguar", "mustang", "subway", "galaxy", "pixel", "android", "tesla", "nintendo", "xbox", "lego", "shell", "visa", "corona", "safari", "opera", "frisbee", "velcro", "popsicle", "monster", "walmart", "costco",
                          "beaver", "cock", "peacock", "cracker", "finger", "sausage", "melon", "cherry", "peach", "cream", "pipe", "plug", "pole", "screw", "strip", "nut", "nuts", "ball", "balls", "bone", "hooker", "wiener", "tit", "ass", "bitch", "dyke", "gypsy", "negro", "nazi", "slave", "rape", "grape", "jew", "jewel", "suicide", "bomb", "terror"}) { if (all.count(w)) printf("  %s is not wanted\n", w); BF_ASSERT(!all.count(w)); }
    for (const std::string& w : all) for (const char* bad : {"fuck", "shit", "cunt", "cock", "dick", "slut", "whor", "porn", "sex", "tits", "piss", "fart", "damn", "poop", "turd", "crap", "nigg", "fag", "kike", "spic", "chink", "rape", "anal", "anus", "peni", "vagi", "boob", "wank", "twat", "prick", "homo"}) if (w.find(bad) != std::string::npos) { printf("  %s contains %s\n", w.c_str(), bad); BF_ASSERT(!"rude"); }
    // Nobody may take one word for another when it is read out: all of them differ by more than one sound. The measure itself first, with pairs everybody knows.
    BF_ASSERT(sound::apart(sound::of("knight"), sound::of("night")) == 0 && sound::apart(sound::of("mail"), sound::of("male")) == 0 && sound::apart(sound::of("sea"), sound::of("see")) == 0);
    BF_ASSERT(sound::apart(sound::of("pin"), sound::of("bin")) < .5f && sound::apart(sound::of("map"), sound::of("nap")) < .5f && sound::apart(sound::of("cake"), sound::of("lake")) <= 1 && sound::apart(sound::of("mop"), sound::of("bucket")) > 2);
    float least = 99; std::multimap<float, std::string> close; for (size_t i = 0; i < 1024; i++) for (size_t k = i + 1; k < 1024; k++) { const float d = sound::apart(sounds[i], sounds[k]); least = std::min(least, d); if (d < 1.25f) close.insert({d, std::string(WORDS[i]) + "/" + WORDS[k]}); }
    BF_ASSERT(least > 1.04f);
    if (argc > 1 && std::string_view(argv[1]) == "pairs") for (auto& [d, t] : close) printf("%.2f %s\n", (double)d, t.c_str());
    // And the passwords made of them.
    std::set<std::string> made, used; int n = 0;
    for (int i = 0; i < 40000; i++) {
        const std::string p = net_password_make(); const size_t a = p.find('-'), b = p.rfind('-'); BF_ASSERT(a != std::string::npos && b > a && p.size() == b + 3 && count_letters(p) <= (int)PASSWORD_MAX);
        const std::string x = p.substr(0, a), y = p.substr(a + 1, b - a - 1), z = p.substr(b + 1); BF_ASSERT(all.count(x) && all.count(y) && x != y && z[0] >= '1' && z[0] <= '9' && z[1] >= '0' && z[1] <= '9' && z != "69" && z != "88"); used.insert(x); used.insert(y); used.insert(z); n += !made.insert(p).second;
        std::string why; if (i < 2000) BF_ASSERT(net_room_check({"Store", p, false}, &why) && why.empty() && room_fold(p) == x + y + z);
    }
    BF_ASSERT(used.size() == 1024 + 88 && n < 40);                                             // every word and every number comes up; 40000 out of 92 million: about 9 twice
    if (argc > 1 && std::string_view(argv[1]) == "examples") for (int i = 0; i < 20; i++) printf("%s\n", net_password_make().c_str());
    printf("words ok: 1024 of them, the closest two are %.2f sounds apart, %zu pairs below 1.25. Passwords ok\n", (double)least, close.size());
}
