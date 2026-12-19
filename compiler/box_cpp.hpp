// Box payloads are nominal forward declarations. A tuple containing a box
// therefore has a complete size before its payload is lowered.
std::set<Type> boxTypes;
static string boxNode(Type t) { return "ez_node" + to_string(-int(composite::value(t))); }
string boxDeclarations() {
    if (boxTypes.empty()) return {};
    headers.insert("memory");
    headers.insert("utility");
    string forwards, records;
    std::set<Type> emitted;
    // Resolving a payload can discover additional mutually recursive boxes.
    while (emitted.size()!=boxTypes.size()) {
        for (auto t:boxTypes) {
            if (!emitted.insert(t).second) continue;
            const auto node=boxNode(t);
            forwards+="struct "+node+";\n";
            const auto ty=type(layouts->at(t).parts.at(0));
            records+="struct "+node+" { "+ty+" value; "+node+"* next = nullptr; };\n";
        }
    }
    return forwards+R"cpp(
template<class T> struct ez_box {
    struct Drop {
        void operator()(T* node) const noexcept {
            // Nested destructors of this type enqueue their children. This
            // also bounds destruction depth for mutually recursive families.
            static thread_local T* work = nullptr;
            static thread_local bool draining = false;
            node->next = work;
            work = node;
            if (draining) return;
            draining = true;
            while (work) {
                T* current = work;
                work = current->next;
                delete current;
            }
            draining = false;
        }
    };
    std::unique_ptr<T,Drop> ptr;
    ez_box() = default;
    explicit ez_box(T* node) : ptr(node) {}
    ez_box(ez_box&&) noexcept = default;
    ez_box(const ez_box& other) : ptr(other.ptr ? new T{other.ptr->value} : nullptr) {}
    ez_box& operator=(ez_box other) noexcept {
        ptr.swap(other.ptr);
        return *this;
    }
    const auto& get() const { return ptr->value; }
    auto& get() { return ptr->value; }
};
)cpp"+records;
}
