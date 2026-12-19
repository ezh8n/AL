cpp {
    #include <algorithm>
    void sort_values(al::MutIntView a) {
        std::sort(a.values.begin(), a.values.end());
    }
}
extern cpp fn sort_values(a: mut int[]) -> void
read n: int
read a: int[n]
sort_values(a)
weighted = 0
for i in indices(a):
    weighted += (i + 1) * a[i]
print weighted
