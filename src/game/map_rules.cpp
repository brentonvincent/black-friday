// Black Friday - which map has rules of its own.
#include "game/map_rules.h"
namespace bf {
const MapRules* map_rules(std::string_view id) {
    struct Row { std::string_view id; const MapRules* rules; }; static const Row ROWS[] = {{"store", nullptr}};
    for (const Row& r : ROWS) if (r.id == id) return r.rules;
    return nullptr;
}
} // namespace bf
