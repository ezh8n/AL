#include <cstdint>
#include <iostream>
#include <vector>

using I = std::int64_t;
using Trail = std::vector<I>;

I checkpoint(const Trail& state) {
    return state.size();
}

void restore(Trail& state, I token) {
    while (I(state.size()) > token) state.pop_back();
}

template<class S, auto Checkpoint, auto Restore>
struct Rollback {
    S& state;
    decltype(Checkpoint(state)) token = Checkpoint(state);
    ~Rollback() { Restore(state, token); }
};

void visit(const Trail& w, I i, Trail& state, Trail& answer) {
    if (i == I(w.size())) {
        answer[0] += state.back();
        return;
    }
    visit(w, i+1, state, answer);
    if (state[state.size()-2] + 1 < i) {
        Rollback<Trail, checkpoint, restore> guard{state};
        I total = state.back() + w[i];
        state.push_back(i);
        state.push_back(total);
        visit(w, i+1, state, answer);
    }
}

int main() {
    std::ios::sync_with_stdio(false);
    std::cin.tie(nullptr);
    I cases;
    std::cin >> cases;
    while (cases--) {
        I n;
        std::cin >> n;
        Trail w(n), state;
        for (auto& x : w) std::cin >> x;
        state.reserve(n+3);
        state.push_back(-2);
        state.push_back(0);
        Trail answer(1,0);
        visit(w, 0, state, answer);
        std::cout << answer[0] << ' ' << state.size() << ' '
                  << state.front() << ' ' << state.back() << '\n';
    }
}
