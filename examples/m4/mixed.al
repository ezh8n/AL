import cpp "team/search.hpp"
cpp {
    std::int64_t first_index(al::IntView a, std::int64_t key) {
        return contains(a, key) ? lower(a, key) : 0;
    }
}
extern cpp fn sort_values(a: mut int[]) -> void
extern cpp fn first_index(a: int[], key: int) -> int
read n, key: int
read a: int[1..=n]
sort_values(a)
print first_index(a, key)
