// Black Friday - hosting, joining and the lobby: the screens Host a room, Join a room and Lobby, with every message that belongs to them.
// Nothing here touches the network, the window or the clipboard; the app reads MenuResult and fills UiEnv.
// Names of rooms and players come from strangers. They are cleaned once more before they are drawn, stand in a line or column of their own and never become part of
// a sentence, so nobody can choose a name that looks like a message of the game.
#include "ui/menu.h"
#include "ui/hud.h"
#include "net/room.h"
#include <ctime>
namespace bf {
constexpr size_t RECENT_ROOMS = 5; constexpr int KEY_BACKSPACE = 42, KEY_TAB = 43, KEY_DELETE = 76;
constexpr f32 TOP = 186, WIDEST = 2320;                     // where the panels of the other menu screens begin, and how wide these get at most: nobody can follow a line across a whole 32:9 screen
enum : int { ASK_JOIN = ASK_ROOMS, ASK_PASSWORD, ASK_TAKEN, ASK_KICK, ASK_LEAVE_ROOM, ASK_LEAVE_MATCH, ASK_UPDATE };      // values of MenuState::ask that rooms_question() draws

struct RoomsState {
    NetRoom host, join; bool host_set = false, host_dots = false, join_dots = false;      // what stands in the fields. dots: a saved password, it stays hidden until the player asks for it or types a new one
    std::string note; bool pasting = false, fresh = false, offer = false;                // note: what is wrong with the typed words. fresh: the screen has just opened. offer: with the controller, the first open room that turns up takes the highlight, unless the player has moved it
    MenuResult want; std::string password; bool dots = false;                            // the join that still needs a password: a locked room at home, an address, or the password did not fit
    MenuResult last; std::string name; bool inside = false; f32 since = 9;               // the join under way or the last one. inside: it had worked, so a message is about a lost connection. since: seconds since the click
    std::string me; int nameless = -1; bool unsaved = false, follow = false;             // nameless: 1 = this visit of the page asks for the player's name, -1 = not looked yet. me: what is typed there. unsaved: it is not on the disk yet. follow: Settings::room_follow of the name in the field
    const char* back = nullptr;                                                          // the entry of the main menu that led here: that is where the highlight stands when we come back
    int kick = 0; bool mine = false, others = false, told = false;                       // kick: who is to be removed. mine, others: we are the host and somebody else is here, for the question before leaving. told: the message card shows an error already
    RecentRoom gone; size_t gone_at = 0; f32 gone_t = 99;                                // the recent room that was forgotten a moment ago, for Undo
    Scroll list; std::vector<int> rows; std::vector<u64> order; f32 looked = 0, rest = 9;  // open rooms: the lines in sight, all rooms as they stand in the list, for how long we have been looking, seconds since the wheel was turned
    struct Seat { bool here = false; f32 since = 99; } seats[SIM_PLAYERS];               // lobby: who was there a moment ago
};
static RoomsState& state(MenuState& m) { if (!m.rooms) m.rooms = std::make_shared<RoomsState>(); return *m.rooms; }
static void ask(MenuState& m, int what, std::string_view first) { m.ask = what; m.g.text_id = m.dlg.text_id = m.dlg.down_on = 0; m.dlg.focus = ID(first); m.dlg.items.clear(); }

// ---- recent rooms and the last hosted room ----
void rooms_remember(Settings& s, const NetRoom& r) {
    if (r.name.empty()) return;
    std::erase_if(s.recent, [&](const RecentRoom& o) { return o.room.open_to_all == r.open_to_all && net::room_fold(o.room.name) == net::room_fold(r.name); });      // the same name with a new password replaces the old one: only the last one can still work
    RecentRoom n{r, (i64)std::time(nullptr)}; if (r.open_to_all) n.room.password.clear(); s.recent.insert(s.recent.begin(), std::move(n)); if (s.recent.size() > RECENT_ROOMS) s.recent.resize(RECENT_ROOMS);
}
bool rooms_visited(Settings& s, const NetRoom& r) { if (!s.room_follow || r.name != s.room.name) return false; s.room_follow = false; return true; }
constexpr const char* NOBODYS = "Player's store";           // what the room of a player without a name is called
// In settings.txt: "recent <seconds since 1970> <private or public> <name><tab><password>". A name never holds a tab. A file without the line room_follow is from an older version: then only a room called after nobody gets a new name.
bool rooms_load(Settings& s, std::string_view key, std::string_view v) {
    auto secret = [](std::string_view p) { return net::clean_text(p, net::PASSWORD_MAX, net::PASSWORD_MAX * 4); };
    if (key == "room") { s.room.name = net::room_name(v); s.room_follow = s.room.name == NOBODYS; } else if (key == "room_follow") s.room_follow = v == "1"; else if (key == "room_password") s.room.password = secret(v); else if (key == "room_public") s.room.open_to_all = v == "1"; else if (key != "recent") return false;
    if (key != "recent" || s.recent.size() >= RECENT_ROOMS) return true;
    RecentRoom r; size_t a = v.find(' '), b = a == v.npos ? a : v.find(' ', a + 1); if (b == v.npos) return true;
    for (char c : v.substr(0, a)) { if (c < '0' || c > '9' || r.when > 99999999999) return true; r.when = r.when * 10 + (c - '0'); }
    r.room.open_to_all = v.substr(a + 1, b - a - 1) == "public"; v.remove_prefix(b + 1); const size_t t = v.find('\t'); r.room.name = net::room_name(v.substr(0, t)); if (t != v.npos && !r.room.open_to_all) r.room.password = secret(v.substr(t + 1));
    for (auto& o : s.recent) if (o.room.open_to_all == r.room.open_to_all && net::room_fold(o.room.name) == net::room_fold(r.room.name)) return true;
    if (!r.room.name.empty()) s.recent.push_back(std::move(r));
    return true;
}
void rooms_save(const Settings& s, std::string& out) {
    if (!s.room.name.empty()) { out += "room " + s.room.name + "\n"; if (!s.room.password.empty()) out += "room_password " + s.room.password + "\n"; out += s.room.open_to_all ? "room_public 1\n" : "room_public 0\n"; out += s.room_follow ? "room_follow 1\n" : "room_follow 0\n"; }
    for (auto& r : s.recent) out += "recent " + std::to_string(r.when) + (r.room.open_to_all ? " public " : " private ") + r.room.name + (r.room.password.empty() ? "" : "\t" + r.room.password) + "\n";
}
static std::string when_text(i64 when, i64 now) {           // days as people count them: "yesterday" begins at midnight
    auto noon = [](i64 t) { const std::time_t q = (std::time_t)t; std::tm l = *std::localtime(&q); l.tm_hour = 12; l.tm_min = l.tm_sec = 0; l.tm_isdst = -1; return (i64)std::mktime(&l); };
    if (when <= 0 || when > now + 86400) return "Played before";
    const i64 n = (noon(now) - noon(when) + 43200) / 86400; return n <= 0 ? "Played today" : n == 1 ? "Played yesterday" : n < 7 ? strf("Played %d days ago", (int)n) : n < 14 ? "Played last week" : n < 60 ? strf("Played %d weeks ago", (int)n / 7) : n < 365 ? strf("Played %d months ago", (int)n / 30) : "Played over a year ago";
}

// ---- pieces ----
static bool hit(const UiInput& in, int code) { return std::find(in.keys_pressed.begin(), in.keys_pressed.end(), code) != in.keys_pressed.end(); }
static void label(UiDrawList& d, f32 x, f32 y, std::string_view s) { text_mid(d, mt(Font::Medium, 21, pal::amber), {x, y}, s); }
// Names of other people. The font has the letters of western Europe: other Latin letters lose their accent here, and what cannot be drawn at all is left out, because a row of empty boxes looks like a fault of the game.
// odd: how many letters that concerns. s has been cleaned already, so it is proper UTF-8.
static std::string readable(std::string_view s, int& odd) {
    static constexpr char PLAIN[] = "AaAaAaCcCcCcCcDdDdEeEeEeEeEeGgGgGgGgHhHhIiIiIiIiIiJjJjKkkLlLlLlLlLlNnNnNnnNnOoOoOoOoRrRrRrSsSsSsSsTtTtTtUuUuUuUuUuUuWwYyYZzZzZzs"; static constexpr std::u32string_view ALSO = U"\u2013\u2014\u2018\u2019\u201A\u201C\u201D\u201E\u2022\u2026\u20AC\u2122\u2039\u203A\u0152\u0153\u0160\u0161\u017D\u017E\u0178";
    std::string o; for (size_t i = 0, n; i < s.size(); i += n) {
        const u8 c = (u8)s[i]; n = c < 0x80 ? 1 : c < 0xE0 ? 2 : c < 0xF0 ? 3 : 4; u32 u = n == 1 ? c : c & (0x7Fu >> n); for (size_t k = 1; k < n && i + k < s.size(); k++) u = u << 6 | ((u8)s[i + k] & 0x3F);
        if (u < 0x100 || ALSO.find((char32_t)u) != ALSO.npos) o.append(s, i, n); else { odd++; if (u < 0x180) o += PLAIN[u - 0x100]; }
    }
    return o;
}
static std::string name_text(const std::string& s, const char* none, const char* foreign) {
    if (s.empty()) return none;
    int odd = 0; const std::string o = net::clean_text(readable(s, odd), 24, 96); return odd && std::none_of(o.begin(), o.end(), [](char c) { return (u8)c >= 0x80 || (c >= '0' && c <= '9') || ((c | 32) >= 'a' && (c | 32) <= 'z'); }) ? foreign : o;
}
static std::string room_text(std::string_view s) { return name_text(net::room_name(s), "Room without a name", "Name in another alphabet"); }
static std::string player_text(std::string_view s) { return name_text(net::clean_text(s, 23, 23), "Player", "Player"); }
static std::string own_room(const std::string& player) {    // "Sam's store", at most 24 letters: a long name gives its first word, a very long word its beginning
    int odd = 0; std::string n = net::clean_text(readable(net::clean_text(player, 23, 23), odd), 23, 23); if (net::count_letters(n) > 16) n = n.substr(0, n.find(' ')); n = net::clean_text(n, 16, 64); return n.empty() ? NOBODYS : n + "'s store";
}
// Words that are read aloud or that a question is about are never cut: the letters get smaller until they fit.
static void text_whole(UiDrawList& d, TextStyle t, vec2 pos, f32 max_w, std::string_view s) { if (const f32 w = text_w(t, s); w > max_w) t.size *= max_w / w * .985f; text_mid(d, t, pos, s); }
static void text_most(UiDrawList& d, TextStyle t, vec2 pos, f32 max_w, std::string_view s) { if (const f32 w = text_w(t, s); w > max_w) t.size *= std::max(.76f, max_w / w * .985f); text_fit(d, t, pos, max_w, s); }      // a little smaller first, then cut
static std::vector<std::string> two_lines(const TextStyle& t, f32 w, std::string_view s) { auto rows = text_wrap(t, w, s); for (size_t i = 2; i < rows.size(); i++) rows[1] += " " + rows[i]; if (rows.size() > 2) rows.resize(2); return rows; }
// What the network says about the room: turning while it is still busy ("..."), yellow when somebody should know about it, green when all is well. At most two lines.
static void status_line(MenuState& m, UiDrawList& d, f32 x, f32 y, f32 w, const std::string& s) {
    if (s.empty()) return;
    const bool busy = s.ends_with("..."), odd = s.starts_with("No internet") || s.starts_with("Nobody") || s.starts_with("This room is") || s.find("different version") != s.npos || s.find(" version of the game") != s.npos; const TextStyle t = mt(Font::Regular, 22, odd ? pal::white : pal::soft); if (busy) spinner(d, {x + 9, y}, 9, m.time, pal::amber); else { const Color c = odd ? pal::amber : pal::good; soft_dot(d, {x + 9, y}, 13, fade(c, .5f)); ui_round(d, around({x + 9, y}, 10, 10), 5, c); }
    const auto rows = two_lines(t, w - 32, s); for (size_t i = 0; i < rows.size(); i++) text_fit(d, t, {x + 32, y + i * 31.f}, w - 32, rows[i]);
}
// Tab walks through everything in reading order; the rows of a list count as one stop. The arrows leave a text field, because the caret always stands at its end.
static void walk(Gui& g, const UiInput& in, std::span<const int> rows = {}) {
    if (hit(in, KEY_TAB)) {
        auto row = [&](int id) { return std::find(rows.begin(), rows.end(), id) != rows.end(); }; const int from = g.text_id ? g.text_id : g.focus; const size_t n = g.items.size(); size_t at = n; for (size_t i = 0; i < n; i++) if (g.items[i].id == from) at = i;
        for (size_t k = 1; k <= n; k++) { const Gui::Item& q = g.items[(at == n ? k - 1 : at + k) % n]; if (!q.enabled || (row(from) && row(q.id))) continue; g.focus = q.id; break; }
        g.text_id = 0; g.key_mode = true;
    } else if (g.text_id && (in.up || in.down_key || in.left || in.right)) { g.focus = g.text_id; g.text_id = 0; }
}
// One line of text; true on Enter. It looks like text_field() in gui.cpp, but counts letters instead of bytes, shrinks long words instead of cutting them, starts typing as soon as the keyboard gets here and can hide a saved password.
// Typing over a hidden password replaces it: nobody can edit what he cannot see. keep: space on the right for a button inside the field.
// With the controller it only starts when somebody presses A on it: then our own keyboard comes up (steer.cpp). what: what stands above that keyboard.
static bool field(Gui& g, int id, Rect r, std::string& v, size_t letters, const TextStyle& style, std::string_view hint, std::string_view what, bool* dots = nullptr, f32 keep = 0) {
    const Rect own{r.x, r.y, r.w - keep, r.h}; auto h = g.item(id, own); UiDrawList& d = *g.d; bool done = false; if (g.text_id == id && g.in.pressed && !own.has(g.in.mouse)) g.text_id = 0;
    if (g.active && g.text_id != id && !g.text_id && (h.clicked || (h.focus && g.key_mode && !ui_env().pad))) { g.text_id = id; g.caret_t = 0; if (h.clicked) g.in.enter = false; }
    if (g.active && g.text_id == id) {
        writing_in(id, what, dots != nullptr, v.empty());
        std::string typed; for (size_t i = 0; i < g.in.text.size();) { const u8 c = (u8)g.in.text[i]; const size_t n = c < 0x80 ? 1 : c < 0xE0 ? 2 : c < 0xF0 ? 3 : 4; if (c >= 32 && c != 127) typed.append(g.in.text, i, n); i += n; }
        if (dots && *dots && (!typed.empty() || hit(g.in, KEY_BACKSPACE))) { v.clear(); *dots = false; }
        for (int k : g.in.keys_pressed) if (k == KEY_BACKSPACE && !v.empty()) { while (!v.empty() && ((u8)v.back() & 0xC0) == 0x80) v.pop_back(); if (!v.empty()) v.pop_back(); g.caret_t = 0; }
        if (!typed.empty()) { std::string all = v + typed; while ((size_t)net::count_letters(all) > letters) { while (!all.empty() && ((u8)all.back() & 0xC0) == 0x80) all.pop_back(); if (!all.empty()) all.pop_back(); } v = std::move(all); g.caret_t = 0; }
        if (g.in.enter) { done = true; g.text_id = 0; g.took = id; g.in.enter = false; }
    }
    const bool mine = g.text_id == id; ui_round(d, r, 3, rgba(0x000000, .45f)); frame(d, r, 3, mine ? 2.f : 1.f, mine ? pal::amber : mix(rgba(0xffffff, .22f), rgba(0xffffff, .8f), h.heat));
    const f32 room = own.w - 40, y = r.y + r.h * .5f; vec2 p{r.x + 20, y}; f32 w = 0;
    if (dots && *dots) { for (int i = 0; i < 10; i++) ui_round(d, around({p.x + 6 + i * 19.f, y}, 11, 11), 5.5f, style.color); w = 9 * 19 + 12; }      // always ten, so they do not tell how long it is
    else if (v.empty()) text_fit(d, style.c(pal::faint), p, room, hint);
    else { TextStyle t = style; if (const f32 full = text_w(t, v); full > room) t.size *= room / full * .985f; w = text_mid(d, t, p, v); }
    if (mine && std::fmod(g.caret_t, 1.1f) < .6f) ui_rect(d, {p.x + w + (w > 0 ? 4.f : -4.f), y - style.size * .42f, 2.5f, style.size * .84f}, pal::amber);
    return done;
}
static bool link(Gui& g, int id, Rect r, std::string_view s, Color c = pal::soft) { auto h = g.item(id, r); if (h.heat > .01f) ui_round(*g.d, r, 3, rgba(0xffffff, .14f * h.heat)); text_mid(*g.d, mt(Font::Medium, 21, mix(c, pal::white, h.heat), 0), mid(r), s); return h.clicked; }
static int room_id(u64 id) { return ID("room", (int)(u32)(id ^ id >> 32)); }
static bool can_join(const NetRoomInfo& q) { return !q.full && (!q.other_version || q.newer || q.older); }      // a room of another version: the click leads to what can be done about it
static bool same_room(const NetRoom& a, const NetRoomInfo& b) { return a.open_to_all == !b.locked && net::room_fold(a.name) == net::room_fold(b.name); }
static bool small_x(Gui& g, int id, Rect r, Color c) { auto h = g.item(id, r); UiDrawList& d = *g.d; if (h.heat > .01f) ui_round(d, r, 3, fade(pal::red, .85f * h.heat)); icon(d, "cross", around(mid(r), 17, 17), mix(c, pal::white, h.heat)); return h.clicked; }
// One of two big answers side by side.
static bool pick(Gui& g, int id, Rect r, std::string_view ico, std::string_view text, bool on) {
    auto h = g.item(id, r); UiDrawList& d = *g.d; const f32 k = g.soft(id ^ 0x5bd1, on ? 1.f : 0.f, 20), y = r.y + r.h * .5f; ui_round(d, r, 3, mix(rgba(0xffffff, .05f), rgba(0xF6CE46, .13f), k)); if (h.heat > .01f) ui_round(d, r, 3, rgba(0xffffff, .10f * h.heat));
    frame(d, r, 3, 1.f + k, mix(mix(rgba(0xffffff, .20f), pal::amber, k), pal::white, h.heat * .75f)); icon(d, ico, around({r.x + 42, y}, 32, 32), mix(pal::dim, pal::amber, k)); text_fit(d, mt(Font::Medium, 25, mix(pal::soft, pal::white, std::max(k, h.heat))), {r.x + 76, y}, r.w - 124, text); if (k > .01f) icon(d, "check", around({r.x + r.w - 30, y}, 23, 23), fade(pal::amber, k)); return h.clicked;
}

// ---- going from screen to screen ----
void rooms_back(MenuState& m, const char* entry) { state(m).back = entry; }
void rooms_moved(MenuState& m, Screen from, Screen to) {
    RoomsState& r = state(m); const bool aside = from == Screen::Settings || from == Screen::WeeklyAd;       // back from looking something up: what was typed is still there
    if (from == Screen::Join && (to == Screen::Lobby || to == Screen::None)) { r.inside = true; r.join = {}; r.join_dots = false; }
    r.fresh = true; r.note.clear(); r.pasting = false; r.gone_t = 99; r.nameless = -1;
    if (to == Screen::Main && r.back) { m.g.focus_on(ID(r.back)); r.back = nullptr; }
    if (to == Screen::Host) { r.back = "host"; if (!aside) r.host_set = false; m.g.focus_on(ID("open")); }
    if (to == Screen::Join) { r.back = "join"; r.list = {}; r.order.clear(); r.looked = 0; }
    if (to == Screen::Lobby) m.g.focus_on(ID("start"));
}
void rooms_input(MenuState& m, UiInput& in) {
    if (m.ask || (m.now != Screen::Host && m.now != Screen::Join && m.now != Screen::Lobby)) return;
    RoomsState& r = state(m); Gui& g = m.g; walk(g, in, r.rows); if (m.now != Screen::Join || g.text_id || in.up == in.down_key) return;
    // Up and Down go through the open rooms by their order, because Gui knows only the lines in sight. Above the first one is the last room played, or the field for the player's name, below the last one the room's name.
    const int step = in.down_key ? 1 : -1, n = (int)r.order.size(); int at = -1, to = 0; for (int i = 0; i < n; i++) if (room_id(r.order[(size_t)i]) == g.focus) at = i;
    if (at < 0) return;
    for (int i = at + step; i >= 0 && i < n && !to; i += step) for (auto& q : ui_env().rooms) if (q.id == r.order[(size_t)i] && can_join(q)) { to = room_id(q.id); break; }
    if (!to && step > 0) to = ID("jname");
    if (!to) for (auto& q : g.items) if (q.id == ID("you") || q.id == ID("recent", 0)) to = q.id;       // the cards come after the player's name
    if (to) g.focus = to;
    g.key_mode = true; in.up = in.down_key = false;
}
static void start_join(MenuState& m, MenuResult want, std::string_view name) {
    RoomsState& r = state(m); UiEnv& e = ui_env(); e.error.clear(); e.no_retry = false; r.last = want; r.name = room_text(name); r.inside = false; r.since = 0; want.save = m.out.save; m.out = std::move(want); ask(m, ASK_JOIN, "no");
}
static void ask_password(MenuState& m, const MenuResult& want, std::string_view name, bool dots, std::string_view note) {
    RoomsState& r = state(m); r.want = want; r.name = room_text(name); r.password = want.room.password; r.dots = dots && !r.password.empty(); r.note = note; ask(m, ASK_PASSWORD, "pass"); m.dlg.text_id = ID("pass"); m.dlg.caret_t = 0; if (ui_env().pad && !r.note.empty()) m.dlg.text_id = 0; /* our own keyboard would cover the reason why he is asked again: A on the field brings it */ else if (ui_env().pad && r.dots) { m.dlg.text_id = 0; m.dlg.focus = ID("main"); }      // we know it from last time: one press and he is in
}
static void pick_room(MenuState& m, const Settings& cfg, const NetRoomInfo& q) {      // a line of the list: a locked room asks for its password first, one that we know from last time is filled in
    MenuResult a; a.act = MenuAct::JoinListed; a.id = q.id; a.room = {q.name, {}, !q.locked}; if (!q.locked) return start_join(m, a, q.name);
    for (auto& o : cfg.recent) if (same_room(o.room, q)) { a.room.password = o.room.password; break; }
    ask_password(m, a, q.name, true, {});
}
static bool footer(MenuState& m, const Settings& cfg, const UiInput& in, UiDrawList& d) {
    f32 x = 112; const bool back = foot(m, d, x, "back", "Esc", "Back"); if (foot(m, d, x, "me", "", Str("Your name: %s", player_text(cfg.player_name).c_str()))) { m.tab = TAB_GAME; menu_go(m, Screen::Settings); return false; } return back || in.back;
}
// The first evening: as long as nobody has typed a name, both pages ask for it before anything else, because the others see it and the room is called after it. That is decided once per visit, so nothing jumps while somebody types.
static bool nameless(RoomsState& r, const Settings& cfg) { if (r.nameless < 0) { r.nameless = clean_name(cfg.player_name) == Settings{}.player_name; r.me.clear(); } return r.nameless > 0; }
// It counts from the first letter on, whatever is clicked next takes it along. An empty field changes nothing and stops nobody. True on Enter.
static bool name_field(MenuState& m, Settings& cfg, Rect r, f32 size) {
    RoomsState& s = state(m); const bool done = field(m.g, ID("you"), r, s.me, 23, mt(Font::Medium, size), "Type your name", "Your name"); while (s.me.size() > 23) { while (((u8)s.me.back() & 0xC0) == 0x80) s.me.pop_back(); s.me.pop_back(); }
    if (std::string n = clean_name(s.me); n != cfg.player_name) { cfg.player_name = std::move(n); s.unsaved = true; } return done;
}
static void keep_name(MenuState& m) { if (RoomsState& s = state(m); s.unsaved && m.g.text_id != ID("you")) { s.unsaved = false; m.out.save = true; } }      // one write when the typing is done, not one per letter

// ---- host a room ----
void host_page(MenuState& m, Settings& cfg, const UiInput& in, UiDrawList& d) {
    RoomsState& r = state(m); UiEnv& e = ui_env(); Gui& g = m.g; NetRoom& q = r.host; const bool you = nameless(r, cfg);
    if (r.fresh) { r.fresh = false; if (you && g.focus == ID("open")) write_in(g, ID("you")); }
    if (!r.host_set) { r.host_set = true; r.follow = cfg.room_follow; const std::string made = r.host_dots || !cfg.room.password.empty() ? std::string{} : q.password; q = cfg.room; r.host_dots = !q.password.empty(); if (q.password.empty()) q.password = made.empty() ? net_password_make() : made; }
    if ((r.follow || q.name.empty()) && g.text_id != ID("hname")) { r.follow = true; q.name = own_room(cfg.player_name); }       // called after the player, until somebody types another name or a friend has been in it
    if (NetRoom got; g.in.text.size() > 12 && net_room_parse(g.in.text, got)) { q = got; r.follow = r.host_dots = false; g.in.text.clear(); }
    const UiMap* map = maps_offer() ? map_by_id(cfg.map) : nullptr; if (maps_offer() && (!map || !map->here)) map = &ui_env().maps[0]; dim_screen(d, 1); head(m, d, "HOST CO-OP", map ? map->name : ""); const Rect p{d.width * .5f - 470, TOP, 940, 690}; glass(d, p, 5, .62f, .14f); const f32 x = p.x + 48, w = p.w - 96; const NetRoom before = q; bool go = false;
    const f32 nx = you ? 318 : 0; if (you) { label(d, x, p.y + 46, "YOUR NAME"); if (name_field(m, cfg, {x, p.y + 72, nx - 18, 74}, 34)) { g.focus_on(ID("open")); g.key_mode = true; } }
    const bool pad = e.pad;                                 // Enter in a field opens the room at once; "Done" on our own keyboard only closes the keyboard, there is a button to open the room
    label(d, x + nx, p.y + 46, "ROOM NAME"); go |= field(g, ID("hname"), {x + nx, p.y + 72, w - nx, 74}, q.name, net::ROOM_NAME_MAX, mt(Font::Medium, 34), own_room(cfg.player_name), "Room name") && !pad; if (q.name != before.name) r.follow = q.name == own_room(cfg.player_name);
    label(d, x, p.y + 194, "WHO CAN JOIN"); const f32 half = (w - 18) * .5f; if (pick(g, ID("private"), {x, p.y + 220, half, 84}, "lock", "Friends with the password", !q.open_to_all)) q.open_to_all = false; if (pick(g, ID("public"), {x + half + 18, p.y + 220, half, 84}, "people", "Public: anyone can join", q.open_to_all)) q.open_to_all = true;
    const f32 y = p.y + 352; std::string why; const bool fine = net_room_check(q, &why); if (!r.note.empty() && (fine || q.name != before.name || q.password != before.password || q.open_to_all != before.open_to_all)) r.note.clear();
    if (!q.open_to_all) {
        label(d, x, y, "PASSWORD"); const f32 bw = 214; go |= field(g, ID("hpass"), {x, y + 26, w - bw - 18, 74}, q.password, net::PASSWORD_MAX, mt(Font::Mono, 33), "Password", "Password", &r.host_dots, 92) && !pad; if (link(g, ID("hshow"), {x + w - bw - 18 - 90, y + 37, 80, 52}, r.host_dots ? "Show" : "Hide")) r.host_dots = !r.host_dots;
        if (button(g, ID("new"), {x + w - bw, y + 26, bw, 74}, "New one", Look::Plain, true, "reload", 25)) { q.password = net_password_make(); r.host_dots = false; g.text_id = 0; }
        if (r.host_dots) why.clear();
    } else { const TextStyle s = mt(Font::Medium, 24, pal::soft); const auto rows = text_wrap(s, w - 84, "Anyone who has the game can see this room and join. Players who join can find out your internet address."); icon(d, "people", around({x + 26, y + 62}, 44, 44), pal::soft); for (size_t i = 0; i < rows.size(); i++) text_mid(d, s, {x + 74, y + 62 + (i - (rows.size() - 1) * .5f) * 35}, rows[i]); }
    int odd = 0; readable(net::room_name(q.name), odd); if (!q.open_to_all && !r.host_dots) readable(net::clean_text(q.password, net::PASSWORD_MAX, net::PASSWORD_MAX * 4), odd);
    if (odd && why.empty()) why = "The game can't show all of these letters. Plain ones are easier for your friends.";
    const std::string& bad = !e.error.empty() ? e.error : r.note; const bool wrong = !bad.empty(); const std::string_view tell = wrong ? std::string_view(bad) : std::string_view(why);
    if (!tell.empty()) { if (wrong) icon(d, "warning", around({x + 13, y + 128}, 25, 25), pal::red); auto rows = text_wrap(mt(Font::Medium, 21), w - (wrong ? 40 : 0), tell); for (size_t i = 0; i < rows.size() && i < 2; i++) text_mid(d, mt(Font::Medium, 21, wrong ? rgba(0xFFB9B0) : pal::soft), {x + (wrong ? 38.f : 0.f), y + 128 + i * 28.f}, rows[i]); }
    if (button(g, ID("open"), {x, p.y + p.h - 142, w, 94}, "Open room", Look::Primary, true, {}, 38)) go = true;
    if (go) {
        q.name = net::room_name(q.name); if (q.name.empty()) { r.follow = true; q.name = own_room(cfg.player_name); } q.password = net::clean_text(q.password, net::PASSWORD_MAX, net::PASSWORD_MAX * 4); std::string no; e.error.clear();
        if (!net_room_check(q, &no)) { r.note = no; write_in(g, !q.open_to_all && net::count_letters(net::room_fold(q.password)) < 4 ? ID("hpass") : ID("hname")); }
        else { cfg.room = q; cfg.room_follow = r.follow; r.host_dots = true; m.out.act = MenuAct::HostRoom; m.out.room = q; m.out.map = map ? map->id : "store"; if (q.open_to_all) m.out.room.password.clear(); m.out.save = true; }      // the password stays remembered for the next private room
    }
    if (footer(m, cfg, in, d)) { e.error.clear(); if (map) maps_open(m, MAPS_HOST, cfg); else menu_go(m, Screen::Main); }
    keep_name(m);
}

// ---- join a room ----
static bool room_card(MenuState& m, Rect c, int i, const RecentRoom& q, i64 now, bool& forget) {
    const NetRoomInfo* live = nullptr; for (auto& o : ui_env().rooms) if (same_room(q.room, o)) { live = &o; break; }
    Gui& g = m.g; UiDrawList& d = *g.d; auto h = g.item(ID("recent", i), {c.x, c.y, c.w - 54, c.h}); const f32 k = h.heat, y = c.y + c.h * .5f; const bool red = i == 0;       // the last room is the obvious next step, so it is the red button of this screen
    ui_round(d, c, 4, red ? rgba(0xC41A1C, .92f) : rgba(0xffffff, .07f)); if (k > .01f) ui_round(d, c, 4, red ? rgba(0xFF4A3A, .55f * k) : rgba(0xF2F4F3, .92f * k)); frame(d, c, 4, 1, mix(red ? rgba(0xFF6A5A, .55f) : rgba(0xffffff, .20f), rgba(0xffffff, .85f), k)); const Color ink = red ? pal::white : mix(pal::white, pal::ink, k); const f32 sh = red ? .4f : .4f * (1 - k);
    text_most(d, mt(Font::Bold, 29, ink, -1, sh), {c.x + 24, y - 15}, c.w - 84, room_text(q.room.name)); std::string t = live ? live->newer ? "Newer version" : live->older ? "Older version" : live->other_version ? "Other version" : live->full ? "Full right now" : "Open now" : when_text(q.when, now); if (q.room.open_to_all) t += ", public";
    text_fit(d, mt(live ? Font::Medium : Font::Regular, 20, red ? rgba(0xffffff, live ? 1.f : .82f) : mix(live && can_join(*live) && !live->other_version ? pal::good : pal::soft, pal::ink, k), -1, sh), {c.x + 24, y + 20}, c.w - 84, t);
    if (g.key_mode && h.focus) { hint_cap(&d, {c.x + c.w - 31 - hint_cap(nullptr, {}, "Del", 26) * .5f, y}, "Del", 26); if (hit(g.in, KEY_DELETE) || (ui_env().pad && hit(g.in, PAD_THIRD))) forget = true; }      // with the keyboard the Delete key forgets a room, so that a step to the right does not end up on the x
    else { const Rect x{c.x + c.w - 50, y - 20, 40, 40}; const Color xc = red ? rgba(0xffffff, .75f) : mix(pal::dim, pal::ink, k); if (!g.key_mode && x.has(g.in.mouse)) forget |= small_x(g, ID("forget", i), x, xc); else icon(d, "cross", around(mid(x), 17, 17), xc); }      // known to Gui only under the mouse, the arrows shall not find it
    return h.clicked;
}
static bool room_row(MenuState& m, Rect r, int id, const NetRoomInfo& q, bool last) {
    Gui& g = m.g; UiDrawList& d = *g.d; const bool on = can_join(q); auto h = g.item(id, r, on); const f32 y = r.y + r.h * .5f, k = h.heat; if (!last) ui_rect(d, {r.x, r.y + r.h - px_size(), r.w, px_size()}, rgba(0xffffff, .09f));
    if (k > .01f) { grad_h(d, r, rgba(0xffffff, .13f * k), rgba(0xffffff, .05f * k)); ui_rect(d, {r.x, r.y, 3, r.h}, fade(pal::amber, k)); }
    auto at = [&](f32 f) { return r.x + r.w * f; }; const Color big = on ? pal::white : pal::faint, mid_c = on ? pal::soft : pal::faint, low = on ? pal::dim : pal::faint;
    icon(d, q.home ? "home" : "people", around({r.x + 36, y}, 29, 29), !on ? pal::faint : q.home ? pal::good : pal::dim); const f32 nx = r.x + 72, nw = at(.44f) - nx, tag = q.home ? text_w(mt(Font::Regular, 20), "in your home") + 18 : 0;
    const bool maps = maps_offer(); const UiMap* map = map_by_number(q.map); const f32 ny = maps ? y - 11 : y; const f32 w = text_fit(d, mt(Font::Medium, 27, big), {nx, ny}, nw - tag, room_text(q.name)); if (q.home) text_mid(d, mt(Font::Regular, 20, on ? pal::good : pal::faint), {nx + w + 16, ny + 1}, "in your home");
    if (maps) text_fit(d, mt(Font::Regular, 19, !on || q.other_version ? low : map && !map->here ? pal::amber : pal::dim), {nx, y + 17}, nw, q.other_version && !q.map ? std::string_view("") : map && !map->here ? (std::string_view)Str("%s, not on this PC yet", map->name.c_str()) : map_name(q.map));
    text_fit(d, mt(Font::Regular, 22, mid_c), {at(.46f), y}, r.w * .155f, player_text(q.host)); text_fit(d, mt(Font::Regular, 22, mid_c), {at(.63f), y}, r.w * .10f, q.wave > 0 ? (std::string_view)Str("Wave %d", q.wave) : "In the lobby");
    icon(d, "person", around({at(.755f), y - 1}, 20, 20), low); text_mid(d, num_style(mt(Font::Regular, 22, mid_c)), {at(.755f) + 18, y}, Str("%d/%d", std::clamp(q.players, 0, 99), std::clamp(q.places, 0, 99))); const f32 end = r.x + r.w - 22;
    if (!on) { text_mid(d, mt(Font::Medium, 21, pal::dim, 1), {end, y}, q.other_version ? "Other version" : "Full"); return false; }
    if (q.other_version) { text_mid(d, mt(Font::Medium, 21, mix(q.newer ? pal::amber : pal::dim, pal::white, k), 1), {end, y}, q.newer ? "Newer version" : "Older version"); return h.clicked; }
    if (q.ping_ms >= 0) text_mid(d, num_style(mt(Font::Regular, 20, q.ping_ms > 150 ? pal::amber : pal::dim, 1)), {at(.90f), y}, Str("%.0f ms", (f64)std::min(q.ping_ms, 9999.f)));
    if (q.locked) icon(d, "lock", around({end - 15, y - 1}, 27, 27), mix(pal::soft, pal::amber, k)); else text_mid(d, mt(Font::Medium, 23, mix(pal::dim, pal::white, k), 1), {end, y}, "Join");
    return h.clicked;
}
void join_page(MenuState& m, Settings& cfg, const UiInput& in, UiDrawList& d) {
    RoomsState& r = state(m); UiEnv& e = ui_env(); Gui& g = m.g; r.since += g.dt; r.looked += g.dt; r.gone_t += g.dt; const int NAME = ID("jname"), PASS = ID("jpass"), YOU = ID("you"); const bool you = nameless(r, cfg); bool pasted = false;
    // Only the password is missing or does not fit: then the card asks for it, instead of saying so and leaving the rest to the player. Both sentences come from net/node_room.cpp, with other words the usual message appears.
    if (const bool none = e.error.starts_with("This room has a password"); r.last.act != MenuAct::None && !e.no_retry && (none || e.error.starts_with("That password does not open"))) { e.error.clear(); r.since = 9; const MenuResult again = r.last; const std::string name = e.room.name.empty() ? r.name : e.room.name; ask_password(m, again, name, r.join_dots || r.inside, none ? "" : "That password does not open this room. Check it with the host."); }
    if (e.update.on) { r.since = 9; if (m.ask != ASK_UPDATE) ask(m, ASK_UPDATE, e.update.yes ? "main" : "no"); } else if (m.ask == ASK_UPDATE) m.ask = 0;      // the host has a newer version, and it can come from there
    if (e.update.on) {} else if (e.busy || r.since < .4f || !e.error.empty()) { if (m.ask != ASK_JOIN) ask(m, ASK_JOIN, e.error.empty() ? "no" : "main"); } else if (m.ask == ASK_JOIN) m.ask = 0;
    if (r.offer && (!e.pad || g.text_id || in.up || in.down_key || in.left || in.right || in.enter)) r.offer = false;
    if (r.fresh && !m.ask) { r.fresh = false; r.offer = e.pad && !g.focus && !you && cfg.recent.empty(); if (e.pad && g.focus) {} else if (you || cfg.recent.empty()) write_in(g, you ? YOU : NAME); else g.focus_on(ID("recent", 0)); }
    if (!g.in.text.empty()) {                               // a pasted room line fills both fields, whatever is chosen; anything else goes where the caret is, or into the name
        if (NetRoom got; g.in.text.size() > 12 && net_room_parse(g.in.text, got)) { r.join = got; r.join_dots = false; r.note.clear(); g.in.text.clear(); g.text_id = 0; g.focus_on(ID("join")); g.key_mode = true; }
        else { if (r.pasting) r.join.name.clear(); if (!g.text_id) { g.focus = g.text_id = NAME; g.caret_t = 0; pasted = e.pad; } } r.pasting = false; }
    dim_screen(d, 1); head(m, d, "JOIN CO-OP"); const f32 W = std::min(d.width - 200, WIDEST), LEFT = (d.width - W) * .5f; f32 top = TOP; const i64 now = (i64)std::time(nullptr);
    if (you) {                                              // the first evening
        const f32 w = 430; label(d, LEFT, top + 8, "YOUR NAME"); if (name_field(m, cfg, {LEFT, top + 32, w, 70}, 30)) { if (cfg.recent.empty()) write_in(g, NAME); else { g.focus_on(ID("recent", 0)); g.key_mode = true; } }
        text_fit(d, mt(Font::Regular, 21, pal::soft), {LEFT + w + 26, top + 67}, W - w - 26, "The other players see it above your head and in the list."); top += 128;
    }
    // the rooms of the last evenings
    if (const int n = (int)std::min(cfg.recent.size(), RECENT_ROOMS)) {
        label(d, LEFT, top + 8, "RECENT ROOMS"); const f32 gap = 16, w = std::min(430.f, (W - gap * (n - 1)) / n); int gone = -1, go = -1; for (int i = 0; i < n; i++) { bool forget = false; if (room_card(m, {LEFT + i * (w + gap), top + 32, w, 98}, i, cfg.recent[(size_t)i], now, forget)) go = i; if (forget) gone = i; }
        if (go >= 0) { const NetRoom q = cfg.recent[(size_t)go].room; r.join = q; r.join_dots = !q.password.empty(); MenuResult a; a.act = MenuAct::JoinRoom; a.room = q; start_join(m, a, q.name); }      // the fields show it, too, in case it does not work any more
        else if (gone >= 0) { r.gone = cfg.recent[(size_t)gone]; r.gone_at = (size_t)gone; r.gone_t = 0; cfg.recent.erase(cfg.recent.begin() + gone); m.out.save = true; g.focus_on(cfg.recent.empty() ? NAME : ID("recent", std::min(gone, n - 2))); }
    }
    if (r.gone_t < 8) { const f32 a = 1 - smooth01((r.gone_t - 7.5f) * 2); Group f(d); text_mid(d, mt(Font::Regular, 21, pal::dim, 1), {LEFT + W - 96, top + 8}, "Room forgotten."); if (link(g, ID("undo"), {LEFT + W - 84, top - 14, 84, 44}, "Undo", pal::amber)) { cfg.recent.insert(cfg.recent.begin() + (std::ptrdiff_t)std::min(r.gone_at, cfg.recent.size()), r.gone); if (cfg.recent.size() > RECENT_ROOMS) cfg.recent.resize(RECENT_ROOMS); r.gone_t = 99; m.out.save = true; } f.end({}, 1, {}, a); }
    if (!cfg.recent.empty() || r.gone_t < 8) top += 156;
    // what is open right now
    const Rect F{LEFT, 768, W, 180}, L{LEFT, top, W, F.y - 24 - top}; glass(d, L, 5, .62f, .14f); label(d, L.x + 36, L.y + 40, "OPEN ROOMS"); Rect v{L.x + 14, L.y + 64, L.w - 28, L.h - 76}; if (g.in.wheel != 0 && !e.pad) g.key_mode = false;
    // Nothing moves under the hand of somebody who is choosing: rooms keep their place and new ones come at the end, until the mouse and the highlight are somewhere else.
    std::vector<const NetRoomInfo*> all; const bool choosing = m.ask || (!g.key_mode && v.has(in.mouse)) || (g.key_mode && std::find(r.rows.begin(), r.rows.end(), g.focus) != r.rows.end()); if (choosing) for (u64 id : r.order) for (auto& q : e.rooms) if (q.id == id) { all.push_back(&q); break; }
    for (auto& q : e.rooms) if (all.size() < 64 && std::find(all.begin(), all.end(), &q) == all.end()) all.push_back(&q);
    r.order.clear(); for (auto* q : all) r.order.push_back(q->id);
    if (r.offer && !m.ask) for (auto* q : all) if (can_join(*q)) { g.focus_on(room_id(q->id)); r.offer = false; break; }
    const int n = (int)all.size(), fit = std::max(1, (int)std::lround(v.h / 66)); const f32 rh = v.h / (f32)fit;               // whole lines fill the panel
    const bool looking = r.looked < 1.5f || e.rooms_text.ends_with("..."), trouble = !looking && !e.rooms_text.empty();        // a moment to answer, before we say that there is nothing
    if (trouble && n) { const TextStyle t = mt(Font::Regular, 21, pal::soft, 1); const f32 tw = std::min(text_w(t, e.rooms_text), L.w - 420); text_fit(d, t, {L.x + L.w - 36, L.y + 40}, tw + 1, e.rooms_text); icon(d, "warning", around({L.x + L.w - 36 - tw - 24, L.y + 40}, 24, 24), pal::amber); }
    else if (looking) { const f32 tw = text_w(mt(Font::Regular, 21), "Looking for rooms"); text_mid(d, mt(Font::Regular, 21, pal::dim, 1), {L.x + L.w - 36, L.y + 40}, "Looking for rooms"); spinner(d, {L.x + L.w - 36 - tw - 24, L.y + 40}, 10, m.time, pal::amber); } else if (n > fit) text_mid(d, mt(Font::Regular, 21, pal::dim, 1), {L.x + L.w - 36, L.y + 40}, Str("%d rooms", n));
    r.rows.clear(); if (n > fit) v.w -= 14;
    if (n) {
        g.within = v; { ClipTo clip(d, v); for (int i = 0; i < n; i++) {
            const NetRoomInfo& q = *all[(size_t)i]; const int id = room_id(q.id); const bool chosen = g.focus == id && g.key_mode; const Rect b{v.x, v.y + i * rh - r.list.y, v.w, rh}; if (chosen) r.list.want = clampf(r.list.want, (i - fit + 1) * rh, i * rh);
            if (!chosen && (b.y < v.y - 1.5f * rh || b.y > v.y + v.h + .5f * rh)) continue;       // one line above and below what shows, so that the arrows find the way in and out
            r.rows.push_back(id); if (room_row(m, b, id, q, i == n - 1)) pick_room(m, cfg, q); } }
        g.within = {};
    } else if (!looking) { const f32 y = v.y + v.h * .5f - 26; text_mid(d, mt(Font::Medium, 30, pal::white, 0), {L.x + L.w * .5f, y - 18}, "No open rooms right now"); text_fit(d, mt(Font::Regular, 23, pal::soft, 0), {L.x + L.w * .5f, y + 24}, L.w - 80, trouble ? std::string_view(e.rooms_text) : "Ask your friend for the room name and password, or host one yourself."); }
    scroll_update(g, r.list, v, n * rh); scroll_bar(g, r.list); r.rest = g.in.wheel != 0 || g.down_on == ID("scrollbar") ? 0 : r.rest + g.dt; if (r.rest > .12f) r.list.want = std::round(r.list.want / rh) * rh;
    // a room that somebody has told us
    glass(d, F, 5, .62f, .14f); label(d, F.x + 36, F.y + 38, "ROOM NAME AND PASSWORD"); const f32 x = F.x + 36, y = F.y + 62, h = 68, pw = 160, jw = 230, fw = (F.w - 72 - pw - jw - 48) * .5f; const NetRoom before = r.join; bool go = false; const bool address = net_is_address(r.join.name);
    if (field(g, NAME, {x, y, fw, h}, r.join.name, 64, mt(Font::Medium, 28), "Room name", "Room name")) { if (r.join.password.empty() && !address) { g.focus = g.text_id = PASS; g.caret_t = 0; } else go = true; }      // room for an address, a name is cut when we join
    if (pasted) g.text_id = 0;                              // it stands there already, nobody has to type
    go |= field(g, PASS, {x + fw + 16, y, fw, h}, r.join.password, net::PASSWORD_MAX, mt(Font::Mono, 28), "Password", "Password", &r.join_dots, r.join.password.empty() ? 0 : 88); if (!r.join.password.empty() && link(g, ID("jshow"), {x + 2 * fw + 16 - 86, y + 9, 76, 50}, r.join_dots ? "Show" : "Hide")) r.join_dots = !r.join_dots;
    if (button(g, ID("paste"), {x + 2 * fw + 32, y, pw, h}, "Paste", Look::Plain, true, "paste", 25)) { r.pasting = true; r.note.clear(); if (!e.pad) write_in(g, NAME); m.out.act = MenuAct::PasteRoom; }
    if (button(g, ID("join"), {x + 2 * fw + 48 + pw, y, jw, h}, "Join", Look::Primary, !r.join.name.empty(), {}, 30)) go = true;
    if (before.name != r.join.name || before.password != r.join.password) r.note.clear();
    if (r.note.empty() || m.ask) {                          // the address in the even letters of the passwords: in the others the dots between the ones get lost
        const TextStyle h = mt(Font::Regular, 20, pal::dim); f32 hx = x; hx += text_mid(d, h, {hx, F.y + 154}, "Capitals, spaces and dashes don't matter. An address like") + 7; hx += text_mid(d, mt(Font::Mono, 19, pal::dim), {hx, F.y + 154}, "192.168.1.5") + 7; text_mid(d, h, {hx, F.y + 154}, "works as a room name, too.");
    } else { icon(d, "warning", around({x + 12, F.y + 154}, 23, 23), pal::red); text_fit(d, mt(Font::Medium, 21, rgba(0xFFB9B0)), {x + 34, F.y + 154}, F.w - 110, r.note); }
    if (go && m.out.act == MenuAct::None) {
        NetRoom q = r.join; MenuResult a; std::string why; if (!address) { q.name = net::room_name(q.name); q.open_to_all = net::room_fold(q.password).empty(); }      // a name without a password: the public room of that name
        const NetRoomInfo *open = nullptr, *shut = nullptr; if (q.open_to_all && !address) for (auto& o : e.rooms) if (net::room_fold(o.name) == net::room_fold(q.name)) (o.locked ? shut : open) = &o;
        if (net::room_fold(q.name).empty()) { r.note = "Type the name of the room first."; write_in(g, NAME); }
        else if (address) { a.act = MenuAct::JoinAddress; a.text = q.name; a.room.password = q.password; start_join(m, a, q.name); }
        else if (!net_room_check(q, &why)) { r.note = why; write_in(g, q.open_to_all ? NAME : PASS); }
        else if (q.open_to_all && !open && shut && can_join(*shut)) pick_room(m, cfg, *shut);       // the room at home that is called so has a password, and only that is missing
        else if (q.open_to_all && !open && !shut && !looking && !trouble) { r.note = "No public room with this name is open. If it has a password, type that, too."; write_in(g, PASS); }      // the list is complete, so nobody has to wait for that answer
        else { a.act = MenuAct::JoinRoom; a.room = q; start_join(m, a, q.name); }
    }
    if (footer(m, cfg, in, d)) { e.error.clear(); menu_go(m, Screen::Main); }
    keep_name(m);
}

// ---- walkie-talkie ----
// The mark of one player as a button: a click mutes him, another one lets him speak again. True while the mouse or the keyboard is on it. My own only shows my line.
static bool voice_button(MenuState& m, int i, int me, vec2 at, f32 h) {
    UiRadio& v = ui_env().radio; if (!v.here) return false; f32 heat = 0; if (i != me) { const Rect r = around(at, 46, 46); const auto q = m.g.item(ID("mute", i), r); heat = q.heat; if (heat > .01f) ui_round(*m.g.d, r, 3, rgba(0xffffff, .16f * heat)); if (q.clicked) v.muted ^= (u8)(1u << i); }
    if (h > 0) voice_mark(*m.g.d, at, i, me, heat, h); return heat > .4f;
}
// How to talk, in one line: the key, or what keeps it from working. Ends at x.
static void voice_line(const Settings& cfg, UiDrawList& d, f32 x, f32 y) {
    const UiRadio& v = ui_env().radio; const TextStyle t = mt(Font::Regular, 20, pal::dim, 1); if (!cfg.radio) return; if (v.trouble) { text_mid(d, t.c(pal::amber), {x, y}, v.trouble); return; } if (!v.here) return;
    const std::string key = key_label(key_for(cfg, "radio")); const f32 kw = key_cap_w(key, 25); const char* after = v.open ? "to close your line" : "to talk"; const char* before = v.open ? "Tap" : "Hold"; text_mid(d, t, {x, y}, after); const f32 a = x - text_w(t, after) - 10; key_cap(d, {a - kw * .5f, y}, key, 25); text_mid(d, t, {a - kw - 10, y}, before);
}

// ---- lobby ----
void lobby_page(MenuState& m, const Sim* s, int me, Settings& cfg, const UiInput& in, UiDrawList& d) {
    RoomsState& r = state(m); UiEnv& e = ui_env(); Gui& g = m.g; const f32 W = std::min(d.width - 200, WIDEST), LEFT = (d.width - W) * .5f, H = 560, lw = std::min(820.f, W * .478f); const bool host = me == 0; const MapCard* card = s && s->map ? &s->map->card : nullptr; const bool maps = maps_offer() || (card && card->number); int n = 0; if (s) for (auto& p : s->players) n += p.active;
    dim_screen(d, 1); head(m, d, "CO-OP LOBBY"); const Rect L{LEFT, TOP, lw, H}, R{LEFT + lw + 24, TOP, W - 24 - lw, H}, B{LEFT, TOP + H + 24, W, maps ? 178.f : 118.f}; glass(d, L, 5, .62f, .14f); glass(d, R, 5, .62f, .14f); glass(d, B, 5, .62f, .14f);
    // the two words the others need, big enough to read them out from the other side of the room
    const NetRoom& q = e.room; const bool known = !q.name.empty(); const f32 x = L.x + 36, w = L.w - 72;
    label(d, x, L.y + 42, q.open_to_all ? "PUBLIC ROOM" : "ROOM");
    if (!known) { spinner(d, {x + 20, L.y + 104}, 18, m.time, pal::amber); text_mid(d, mt(Font::Medium, 30, pal::soft), {x + 56, L.y + 104}, "One moment"); }
    else if (q.open_to_all) { TextStyle t = mt(Font::Bold, 84, pal::white, 0, .5f); t.glow = .20f; t.glow_color = pal::amber; text_whole(d, t, {L.x + L.w * .5f, L.y + 176}, w - 20, net::room_name(q.name)); }
    else { text_whole(d, mt(Font::Bold, 60), {x, L.y + 104}, w, net::room_name(q.name)); label(d, x, L.y + 184, "PASSWORD"); TextStyle t = mt(Font::Mono, 80, pal::white, -1, .5f); t.glow = .20f; t.glow_color = pal::amber; text_whole(d, t, {x, L.y + 250}, w, q.password.empty() ? std::string_view("none") : std::string_view(q.password)); }
    m.copied += g.dt; const bool done = m.copied < 2.2f; if (button(g, ID("copy"), {x, L.y + 330, w, 74}, done ? "Copied" : "Copy", done ? Look::Quiet : Look::Plain, known, done ? "check" : "copy")) { m.copied = 0; m.out.act = MenuAct::CopyRoom; m.out.text = net_room_text(q); }
    text_fit(d, mt(Font::Regular, 20, pal::dim), {x, L.y + H - 34}, w, q.open_to_all ? "Everybody finds it in the list under Join co-op." : "Capitals, spaces and dashes don't matter.");
    status_line(m, d, x, L.y + 446, w, e.giving.empty() ? e.status : e.giving);
    // who is here
    label(d, R.x + 36, R.y + 42, "PLAYERS"); text_mid(d, mt(Font::Medium, 21, pal::soft, 1), {R.x + R.w - 36, R.y + 42}, Str("%d / %d", n, SIM_PLAYERS)); voice_line(cfg, d, R.x + R.w - 110, R.y + 42);
    for (int i = 0; i < SIM_PLAYERS; i++) {
        const Rect b{R.x + 24, R.y + 76 + i * 117.f, R.w - 48, 105}; const Player* p = s && s->players[i].active ? &s->players[i] : nullptr; const f32 y = b.y + b.h * .5f, k = g.soft(ID("slot", i), p ? 1.f : 0.f, 10); auto& seat = r.seats[i]; seat.since += g.dt; if (seat.here != (p != nullptr)) { seat.here = p != nullptr; seat.since = r.fresh ? 99.f : 0.f; }
        ui_round(d, b, 3, rgba(0xffffff, .025f + .055f * k)); if (p && seat.since < 2) ui_round(d, b, 3, fade(pal::player[i], .30f * (1 - smooth01(seat.since / 2)))); ui_rect(d, {b.x, b.y, 4, b.h}, mix(rgba(0xffffff, .12f), pal::player[i], k)); if (!p && !e.coming[i].empty()) { spinner(d, {b.x + 52, y}, 15, m.time, pal::player[i]); text_fit(d, mt(Font::Medium, 30, pal::soft), {b.x + 96, y}, b.w - 96 - 272, player_text(e.coming[i])); text_mid(d, mt(Font::Medium, 21, pal::soft, 1), {b.x + b.w - 78, y}, "Loading the map");
            if (small_x(g, ID("kick", i), {b.x + b.w - 62, y - 23, 46, 46}, pal::dim)) { r.kick = i; r.name = player_text(e.coming[i]); ask(m, ASK_KICK, "no"); } continue; }
        if (!p) { text_mid(d, mt(Font::Regular, 24, pal::faint), {b.x + 28, y}, "Open spot"); continue; }
        const bool net = e.ping_ms[i] >= 0, can_kick = host && i > 0; const f32 edge = b.x + b.w - (can_kick ? 78 : 26), right = edge - (e.radio.here ? 68 : 0), nx = b.x + 96; const bool on_voice = voice_button(m, i, me, {edge - 22, y}, 36); icon(d, "person", around({b.x + 52, y}, 46, 46), pal::player[i]);
        const char* tag = !p->connected ? "Reconnecting" : i == 0 ? host ? "You are the host" : "Host" : i == me ? "You" : seat.since < 5 ? "Just joined" : ""; if (on_voice) tag = e.radio.muted >> i & 1 ? "Let them speak" : "Mute"; else if (p->connected && e.radio.here && e.radio.muted >> i & 1) tag = "Muted"; f32 tw = *tag ? text_w(mt(Font::Medium, 21), tag) : 0; if (i == 0) { icon(d, "star", around({right - 14, y}, 24, 24), pal::amber); tw += 38; }
        if (*tag) text_mid(d, mt(Font::Medium, 21, p->connected ? pal::soft : pal::amber, 1), {right - (i == 0 ? 38 : 0), y}, tag);
        text_fit(d, mt(Font::Medium, 30), {nx, net ? y - 11 : y}, right - tw - 24 - nx, player_text(p->name)); if (net) text_mid(d, mt(Font::Regular, 19, e.ping_ms[i] > 120 ? pal::red : pal::dim), {nx, y + 19}, e.path[i] ? Str("%.0f ms, %s", (f64)e.ping_ms[i], e.path[i]) : Str("%.0f ms", (f64)e.ping_ms[i]));
        if (can_kick && small_x(g, ID("kick", i), {b.x + b.w - 62, y - 23, 46, 46}, pal::dim)) { r.kick = i; r.name = player_text(p->name); ask(m, ASK_KICK, "no"); }
    }
    // The host chooses the first wave: a small button left of the big one
    const std::string here = card && !card->id.empty() ? card->id : "store"; const int first = start_chosen(cfg, here); const bool climbs = card && card->mode == MapMode::Climb; const Str soon(first > 1 ? "Everybody starts with %s." : "The first enemies come 25 seconds after you start.", money_text(start_money(first)).c_str());
    auto start_buttons = [&](Rect all) { const f32 fw = climbs ? 0.f : 142.f; if (fw > 0 && button(g, ID("first"), {all.x, all.y, fw, all.h}, Str("Wave %d", first), Look::Plain, s != nullptr, {}, 26)) start_page_open(m, START_LOBBY, here, cfg); const f32 off = fw > 0 ? fw + 10 : 0; if (button(g, ID("start"), {all.x + off, all.y, all.w - off, all.h}, "Start match", Look::Primary, s != nullptr, {}, 32)) m.out.act = MenuAct::StartMatch; };
    r.fresh = false; const f32 by = B.y + B.h * .5f; std::string late; for (auto& c : e.coming) if (!c.empty()) late += (late.empty() ? "" : ", ") + player_text(c);
    if (maps) {                                             // which map it will be, for everybody. Only the host changes it
        const UiMap* q = card ? map_by_number(card->number) : nullptr; const Rect pic{B.x + 12, B.y + 12, 154 * 16 / 9.f, 154}; map_scene(d, pic, q); frame(d, pic, 0, 1, rgba(0xffffff, .28f)); const f32 cw = std::min(416.f, B.w * .37f), tx = pic.x + pic.w + 26, tw = B.x + B.w - 24 - cw - 30 - tx, x1 = B.x + B.w - 24 - cw, bw = 222;
        const bool change = host && maps_offer(); label(d, tx, B.y + 28, "MAP"); text_most(d, mt(Font::Bold, 34), {tx, B.y + 62}, tw, card ? card->name : ""); const TextStyle t = mt(Font::Regular, 21, pal::soft); auto rows = text_wrap(t, tw, card ? card->line : ""); if (rows.size() > (change ? 1u : 3u)) rows.resize(change ? 1 : 3); for (size_t i = 0; i < rows.size(); i++) if (!change || text_w(t, card->line) <= tw) text_mid(d, t, {tx, B.y + 95 + i * 27.f}, rows[i]);
        if (change && button(g, ID("map"), {tx, B.y + B.h - 12 - 48, std::min(bw, tw), 48}, "Change map", Look::Plain, true, {}, 24)) maps_open(m, MAPS_LOBBY, cfg);
        if (host) { text_fit(d, mt(Font::Medium, 25), {x1, B.y + 31}, cw, !late.empty() ? (std::string_view)Str("Still loading the map: %s", late.c_str()) : n > 1 ? "Everyone here?" : "Waiting for others, or start alone."); text_fit(d, mt(Font::Regular, 20, pal::dim), {x1, B.y + 61}, cw, late.empty() ? (std::string_view)soon : "You can start. They come in a moment later."); start_buttons({x1, B.y + B.h - 12 - 78, cw, 78}); }
        else { const TextStyle w = mt(Font::Medium, 25); const auto l = text_wrap(w, cw - 60, "Waiting for the host to start"); spinner(d, {x1 + 20, by}, 18, m.time, pal::amber); for (size_t i = 0; i < l.size(); i++) text_mid(d, w, {x1 + 58, by + ((f32)i - (l.size() - 1) * .5f) * 33}, l[i]); }
    } else if (host) { text_mid(d, mt(Font::Medium, 27), {B.x + 36, by - 16}, n > 1 ? "Everyone here?" : "Waiting for others, or start alone."); text_fit(d, mt(Font::Regular, 21, pal::dim), {B.x + 36, by + 19}, B.w - 620, soon); start_buttons({B.x + B.w - 540, B.y + 20, 516, 78}); }
    else { spinner(d, {B.x + 56, by}, 18, m.time, pal::amber); text_mid(d, mt(Font::Medium, 27), {B.x + 96, by}, "Waiting for the host to start"); }
    if (host && e.taken && !m.ask) ask(m, ASK_TAKEN, "main");
    f32 fx = 112; if (foot(m, d, fx, "leave", "Esc", host ? "Close room" : "Leave") || in.back) { r.mine = host; r.others = n > 1; ask(m, ASK_LEAVE_ROOM, "no"); } if (foot(m, d, fx, "settings", "", "Settings")) menu_go(m, Screen::Settings); if (foot(m, d, fx, "ad", "", "Weekly Ad")) menu_go(m, Screen::WeeklyAd);
}

// ---- pause screen: room and password for somebody who wants to come later, and the x that removes a player ----
bool rooms_can_kick(const Sim* s, int me) { return s && me == 0 && player_count(*s) > 1 && !ui_env().room.name.empty(); }
void rooms_pause(MenuState& m, const Sim* s, int me, UiDrawList& d, Rect p) {
    const NetRoom& q = ui_env().room; if (!s || q.name.empty()) return;
    const f32 y = p.y + p.h - 48, x = p.x + 32, bw = 170, w = p.w - 64 - bw - 24; ui_rect(d, {x, y - 42, p.w - 64, 1}, rgba(0xffffff, .12f)); const TextStyle a = mt(Font::Regular, 20, pal::dim), b = mt(Font::Medium, 25), c = mt(Font::Mono, 25);
    if (q.open_to_all) { const f32 lw = text_w(a, "Public room") + 16; text_mid(d, a, {x, y}, "Public room"); text_fit(d, b, {x + lw, y}, w - lw, net::room_name(q.name)); } else { const f32 lw = text_w(a, "Password") + 16; text_mid(d, a, {x, y - 16}, "Room"); text_whole(d, b, {x + lw, y - 16}, w - lw, net::room_name(q.name)); text_mid(d, a, {x, y + 17}, "Password"); text_whole(d, c, {x + lw, y + 17}, w - lw, q.password); }
    m.copied += m.g.dt; const bool done = m.copied < 2.2f; if (button(m.g, ID("copy"), {p.x + p.w - 32 - bw, y - 27, bw, 54}, done ? "Copied" : "Copy", Look::Plain, true, done ? "check" : "copy")) { m.copied = 0; m.out.act = MenuAct::CopyRoom; m.out.text = net_room_text(q); }
    int over = -1; const std::string& gift = ui_env().giving;
    if (ui_env().radio.here) { const f32 w = p.w - (rooms_can_kick(s, me) ? 80 : 32); int k = 0; for (int i = 0; i < SIM_PLAYERS; i++) if (s->players[i].active) if (voice_button(m, i, me, {p.x + 16 + scoreboard_voice_x(w), p.y + 78 + 36 + 1 + k++ * 57.f + 28}, 0)) over = i;      // the table has drawn the marks
        if (over >= 0 || gift.empty()) text_mid(d, mt(Font::Regular, 19, over >= 0 ? pal::soft : pal::dim), {p.x + 32, p.y + p.h - 112}, over < 0 ? ui_env().pad ? "Choose a walkie-talkie to mute that player." : "Click a walkie-talkie to mute that player." : ui_env().radio.muted >> over & 1 ? ui_env().pad ? "Muted. Press again to hear this player." : "Muted. Click to hear this player again." : ui_env().pad ? "Press to mute this player." : "Click to mute this player."); }
    if (over < 0 && !gift.empty()) text_fit(d, mt(Font::Regular, 21, pal::soft), {p.x + 32, p.y + p.h - 112}, p.w - 64, gift);             // somebody with an older version is getting ours
    if (rooms_can_kick(s, me)) for (int i = 0, k = 0; i < SIM_PLAYERS; i++) if (s->players[i].active) { const f32 ry = p.y + 78 + 36 + 1 + k++ * 57.f + 28; if (i && small_x(m.g, ID("kick", i), {p.x + p.w - 56, ry - 20, 40, 40}, pal::dim)) { state(m).kick = i; state(m).name = player_text(s->players[i].name); ask(m, ASK_KICK, "no"); } }      // the rows of scoreboard_table()
}
void rooms_leave_match(MenuState& m, const Sim* s, int me) { RoomsState& r = state(m); r.mine = me == 0; r.others = s && player_count(*s) > 1; ask(m, ASK_LEAVE_MATCH, "no"); }

// ---- questions and messages ----
// Where the first sentence of a message ends. A dot between \u201c and \u201d belongs to a name ("Dr. Evil") and ends nothing; the network makes sure that no name holds these marks itself.
size_t first_sentence(std::string_view s) {
    bool name = false; for (size_t i = 0; i + 1 < s.size(); i++) { const std::string_view c = s.substr(i, 3); if (c == "\u201c") name = true; else if (c == "\u201d") name = false; else if (!name && s[i] == '.' && s[i + 1] == ' ') return i + 1; }
    return s.size();
}
// A small window in the middle. caption: what it is about, name: whose, big and alone on its line, text: one or two sentences. Returns the free place under them.
static std::vector<std::string> even_lines(const TextStyle& t, f32 w, std::string_view s) {              // as few lines as it takes, and all of them about equally long: no word stands alone in the middle of a card
    auto best = text_wrap(t, w, s); if (best.size() < 2) return best;
    f32 lo = w * .5f, hi = w; for (size_t i = 0; i < s.size();) { const size_t e = std::min(s.find(' ', i), s.size()); lo = std::max(lo, text_w(t, s.substr(i, e - i)) + 1); i = e + 1; }
    for (int i = 0; i < 7 && lo < hi; i++) { const f32 mid = (lo + hi) * .5f; auto l = text_wrap(t, mid, s); if (l.size() <= best.size()) { hi = mid; best = std::move(l); } else lo = mid; }
    return best;
}
Rect message_card(UiDrawList& d, f32 w, f32 below, std::string_view title, std::string_view name, std::string_view text, bool warn) {
    const TextStyle T = mt(Font::Bold, 33, pal::white, 0), S = mt(Font::Regular, 23, pal::soft, 0); const auto a = even_lines(T, w - 90, title), b = even_lines(S, w - 100, text); const f32 icon_h = warn ? 58 : 0, name_h = name.empty() ? 0 : 66, text_h = b.empty() ? 0 : 14 + b.size() * 32.f, h = 40 + icon_h + a.size() * 42 + name_h + text_h + 26 + below + 30;
    const Rect r = around({d.width * .5f, d.height * .5f}, w, h); glass(d, r, 6, .80f, .2f); ui_rect(d, {r.x, r.y, r.w, 3}, pal::blood); const f32 cx = r.x + w * .5f; f32 y = r.y + 40; if (warn) { icon(d, "warning", around({cx, y + 20}, 42, 42), pal::amber); y += icon_h; }
    for (auto& l : a) { text_mid(d, T, {cx, y + 21}, l); y += 42; }
    if (!name.empty()) { text_whole(d, mt(Font::Bold, 42, pal::amber, 0), {cx, y + 35}, w - 100, name); y += name_h; }
    if (!b.empty()) { y += 14; for (auto& l : b) { text_mid(d, S, {cx, y + 16}, l); y += 32; } }
    return {r.x + 30, y + 26, w - 60, below};
}
void rooms_question(MenuState& m, const UiInput& in, f32 dt, UiDrawList& d) {
    RoomsState& r = state(m); UiEnv& e = ui_env(); Gui& g = m.dlg; walk(g, in); ui_rect(d, {-2, -2, d.width + 4, d.height + 4}, rgba(0x000000, .55f)); gui_begin(g, d, in, dt); bool yes = false, no = in.back; const int asked = m.ask;
    auto two = [&](Rect b, std::string_view a, std::string_view c, bool can = true) { const f32 w = (b.w - 20) * .5f; b.y += b.h - 66; yes |= button(g, ID("main"), {b.x, b.y, w, 66}, a, Look::Primary, can, {}, 27); no |= button(g, ID("no"), {b.x + w + 20, b.y, w, 66}, c, Look::Plain, true, {}, 27); };
    auto one = [&](Rect b, std::string_view a) { no |= button(g, ID("no"), {b.x + b.w * .5f - 150, b.y + b.h - 66, 300, 66}, a, Look::Plain, true, {}, 27); }; auto close = [&] { m.ask = 0; g.text_id = 0; e.backs++; };
    if (asked == ASK_JOIN) {
        if (const bool bad = !e.error.empty(); bad != r.told) { r.told = bad; g.focus = ID(bad && !e.no_retry ? "main" : "no"); }
        if (e.error.empty()) {                              // on the way
            const Rect b = message_card(d, 760, 162, "Joining", r.name, {}); const TextStyle s = mt(Font::Medium, 24, pal::soft); const auto rows = two_lines(s, b.w - 60, e.status.empty() ? std::string_view("Looking for the room...") : std::string_view(e.status));
            f32 w = 0; for (auto& q : rows) w = std::max(w, std::min(text_w(s, q), b.w - 60)); const f32 x = b.x + (b.w - w - 44) * .5f, y = b.y + 32 - (f32)(rows.size() - 1) * 17; spinner(d, {x + 14, y}, 14, m.time, pal::amber); for (size_t i = 0; i < rows.size(); i++) text_fit(d, s, {x + 44, y + (f32)i * 34}, w + 1, rows[i]);
            one(b, "Cancel"); if (no) { r.since = 9; close(); m.out.act = MenuAct::Leave; }
        } else {                                            // it did not work, or the connection is gone. The first sentence says what, the rest what to do
            const size_t cut = first_sentence(e.error); const std::string title = e.error.substr(0, cut), rest = e.error.substr(std::min(cut + 1, e.error.size())); if (r.last.act == MenuAct::None && !e.room.name.empty()) { r.last.act = MenuAct::JoinRoom; r.last.room = e.room; r.name = room_text(e.room.name); }      // joined by command line
            const Rect b = message_card(d, 820, 66, title, {}, rest, true); if (e.no_retry || r.last.act == MenuAct::None) one(b, "OK"); else two(b, r.inside ? "Join again" : "Try again", "Close");
            if (yes) { MenuResult again = r.last; const std::string name = r.name; const bool inside = r.inside;
                if (again.act == MenuAct::JoinListed && (inside || std::none_of(e.rooms.begin(), e.rooms.end(), [&](auto& q) { return q.id == again.id; }))) again.act = MenuAct::JoinRoom;      // the number in the list belongs to one opening of a room: when the host has opened it anew, its name finds it
                start_join(m, again, name); r.inside = inside; } else if (no) { const bool pass = e.error.starts_with("No public room"); e.error.clear(); e.no_retry = false; r.since = 9; close(); if (m.now == Screen::Join && !r.join.name.empty()) write_in(m.g, ID(r.join.password.empty() && !pass ? "jname" : "jpass")); }
        }
    } else if (asked == ASK_PASSWORD) {
        Rect b = message_card(d, 760, 204, "Password for", r.name, {}); const std::string before = r.password; if (NetRoom got; g.in.text.size() > 12 && net_room_parse(g.in.text, got)) { r.password = got.password; r.dots = false; g.in.text.clear(); }
        yes |= field(g, ID("pass"), {b.x, b.y, b.w, 76}, r.password, net::PASSWORD_MAX, mt(Font::Mono, 33), "Password", "Password", &r.dots, r.password.empty() ? 0 : 92); if (!r.password.empty() && link(g, ID("pshow"), {b.x + b.w - 88, b.y + 12, 78, 52}, r.dots ? "Show" : "Hide")) r.dots = !r.dots; if (before != r.password) r.note.clear();
        if (!r.note.empty()) text_fit(d, mt(Font::Medium, 20, rgba(0xFFB9B0), 0), {b.x + b.w * .5f, b.y + 105}, b.w, r.note);
        two(b, "Join", "Cancel", !r.password.empty());
        if (yes && !net::room_fold(r.password).empty()) { MenuResult a = r.want; a.room.password = r.password; a.room.open_to_all = false; if (a.act == MenuAct::JoinListed) a.text = r.password; r.join = {a.act == MenuAct::JoinAddress ? a.text : a.room.name, r.password, false}; r.join_dots = r.dots; const std::string name = r.name; start_join(m, a, name); } else if (yes) { r.note = "Type the password first."; write_in(g, ID("pass")); } else if (no) { r.note.clear(); close(); }
    } else if (asked == ASK_TAKEN) {
        two(message_card(d, 800, 66, "This room is already open. Join it?", room_text(e.room.name), "Somebody has opened it with the same name and password."), "Yes, join it", "Change my room");
        if (yes) { MenuResult a; a.act = MenuAct::JoinRoom; a.room = e.room; const std::string name = e.room.name; menu_go(m, Screen::Join); start_join(m, a, name); } else if (no) { close(); menu_go(m, Screen::Host); m.g.focus = ID("hname"); m.out.act = MenuAct::Leave; }
    } else if (asked == ASK_KICK) {
        two(message_card(d, 760, 66, "Remove this player?", r.name, "They can't come back until you close the room."), "Remove", "Cancel"); if (yes) { m.ask = 0; m.out.act = MenuAct::KickPlayer; m.out.player = r.kick; } else if (no) close();
    } else if (asked == ASK_UPDATE) {
        if (const bool more = e.update.yes != nullptr; more != r.told) { r.told = more; g.focus = ID(more ? "main" : "no"); }
        update_question(m, in.back, d); if (!e.update.on) m.ask = 0;
    } else {
        if (asked == ASK_LEAVE_ROOM) two(message_card(d, 700, 66, r.mine ? "Close the room?" : "Leave the lobby?", {}, r.mine && r.others ? "The others go back to their menu." : ""), r.mine ? "Close room" : "Leave", "Cancel");
        else two(message_card(d, 760, 66, "Leave the match?", {}, !r.mine ? "You can come back while the match is running, with your money and your guns." : r.others ? "You are the host. The match ends for everybody." : "Your progress in this match is lost."), "Leave", "Cancel");
        if (yes) { m.ask = 0; m.out.act = MenuAct::Leave; } else if (no) close();
    }
    gui_ring(g); g.end();
}
} // namespace bf
