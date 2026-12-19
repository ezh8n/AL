// Local witness checker for small grids, up to 100 rows and 100 columns.
// Usage: matching INPUT ACTUAL. 0 = valid optimum, 1 = WA, 2 = checker error.
#include <charconv>
#include <fstream>
#include <iostream>
#include <string>
#include <vector>

using Grid = std::vector<std::string>;
constexpr int dr[] = {0, 0, 1, -1};
constexpr int dc[] = {1, -1, 0, 0};
const std::string arrows = "><v^";

// Augment from each black cell into the white side of a checkerboard.
// Only the original obstacles matter here. The proposed matching is unused.
static int optimum(const Grid &board, int h, int w) {
    std::vector<int> owner(h*w, -1), seen(h*w, -1);
    auto augment = [&](auto &self, int id, int round) -> bool {
        for (int d = 0; d < 4; ++d) {
            int r = id / w + dr[d], c = id % w + dc[d];
            if (r < 0 || r >= h || c < 0 || c >= w || board[r][c] == '#') continue;
            int v = r*w+c;
            if (seen[v] == round) continue;
            seen[v] = round;
            if (owner[v] < 0 || self(self, owner[v], round)) {
                owner[v] = id;
                return true;
            }
        }
        return false;
    };
    int count = 0;
    for (int r = 0; r < h; ++r)
        for (int c = 0; c < w; ++c)
            if ((r+c)%2 == 0 && board[r][c] == '.' && augment(augment, r*w+c, r*w+c))
                ++count;
    return count;
}

static int reject(const char *reason) {
    std::cout << reason << '\n';
    return 1;
}

int main(int argc, char **argv) {
    if (argc != 3) return 2;
    std::ifstream input(argv[1]), actual(argv[2]);
    int h, w;
    if (!actual || !(input >> h >> w) || h < 1 || h > 100 || w < 1 || w > 100) return 2;
    Grid board(h), answer(h);
    for (auto &row : board)
        if (!(input >> row) || int(row.size()) != w || row.find_first_not_of(".#") != std::string::npos)
            return 2;
    std::string token;
    if (input >> token || input.bad()) return 2;
    if (!(actual >> token)) return reject("invalid-count");
    int claimed;
    auto last = token.data() + token.size();
    auto parsed = std::from_chars(token.data(), last, claimed);
    if (parsed.ec != std::errc{} || parsed.ptr != last || claimed < 0 || claimed > h*w/2)
        return reject("invalid-count");
    for (auto &row : answer)
        if (!(actual >> row) || int(row.size()) != w) return reject("invalid-shape");
    if (actual >> token) return reject("extra-output");
    if (actual.bad()) return 2;

    int pairs = 0;
    for (int r = 0; r < h; ++r) {
        for (int c = 0; c < w; ++c) {
            char ch = answer[r][c];
            if ((ch == '#') != (board[r][c] == '#')) return reject("obstacle-changed");
            if (ch == '#' || ch == '.') continue;
            auto d = arrows.find(ch);
            if (d == std::string::npos) return reject("invalid-symbol");
            int x = r + dr[d], y = c + dc[d];
            if (x < 0 || x >= h || y < 0 || y >= w) return reject("outside-grid");
            // Every arrow has exactly one reciprocal partner. Two arrows
            // cannot occupy the same target because it points back to one.
            if (answer[x][y] != arrows[d ^ 1]) return reject("unpaired-arrow");
            if (ch == '>' || ch == 'v') ++pairs;
        }
    }
    if (pairs != claimed) return reject("wrong-count");
    if (pairs != optimum(board, h, w)) return reject("suboptimal");
    return 0;
}
