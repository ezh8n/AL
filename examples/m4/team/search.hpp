#pragma once
#include <algorithm>
#include <cstdint>

// The caller owns storage. Each operation borrows it for one call.
inline void sort_values(ez::MutIntView a) {
    std::sort(a.values.begin(), a.values.end());
}
inline std::int64_t lower(ez::IntView a, std::int64_t key) {
    const auto first = a.values.begin();
    return a.lo + (std::lower_bound(first, a.values.end(), key) - first);
}
inline bool contains(ez::IntView a, std::int64_t key) {
    return std::binary_search(a.values.begin(), a.values.end(), key);
}
