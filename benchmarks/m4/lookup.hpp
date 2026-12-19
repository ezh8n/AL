#include <algorithm>
#include <cstdint>

inline std::int64_t lookup(al::IntView a, std::int64_t key) {
    auto first = a.values.begin();
    return a.lo + (std::lower_bound(first, a.values.end(), key) - first);
}
