// Structural regressions are intentionally independent of generated C++ spelling.
#include "../compiler/pipeline.hpp"
#include <cassert>
#include <sstream>

int main() {
    std::istringstream source("# x\r\nread a: int[-1..=1]\r\n"
                              "for i in indices(a):\r\n"
                              "    a[i] += 1\r\n"
                              "assert sum(a) >= 0\r\n");
    const auto tokens = lex(source);
    assert(tokens[0].t[1].span.begin == 10 && tokens[0].t[1].span.end == 11);
    assert(tokens[0].t[1].span.column == 6 && tokens[0].t[1].span.line == 2);
    auto syntax = ast::Parser(tokens).parse();
    assert(syntax.main.at(0).shape == ast::Shape::Closed);
    assert(syntax.main.at(1).shape == ast::Shape::Indices);
    auto typed = hir::Analyzer().analyze(syntax);
    const auto &place = typed.main.at(1).body.at(0).args.at(0);
    assert(place.type == Type::Int && place.place);
    assert(place.args[0].id == typed.main[0].id && place.args[0].type == Type::Array);
    assert(place.args[1].id == typed.main[1].id && !place.args[1].place);
    auto code = lowering::lower(typed.main, false);
    assert(code.size() == 2 && lowering::lower(typed.main, true).size() == 3);
    assert(code[0].kind == ir::Kind::ReadArray && code[0].args.at(1).text == "closed_end");
    assert(code[1].kind == ir::Kind::For);
    assert(code[1].args[0].text == "lo" && code[1].args[1].text == "end");
    assert(code[1].body[0].kind == ir::Kind::Store && code[1].body[0].op == "+=");
    assert(code[1].body[0].args[0].span.line == 4);

    std::istringstream grid("problem:\n"
                            "    n: int in 1..=2\n"
                            "    a: int[n,2]\n"
                            "    each(a) in -1..=1\n"
                            "domain row = 1..=n\n"
                            "b: int[row,2] = 0\n"
                            "for i in row:\n"
                            "    b[i,0] = a[i-1,0]\n");
    const auto p = compile_ir(grid, false, false);
    assert(p.spec && p.spec->version == 1 && p.spec->fields.size() == 2);
    const auto &field = p.spec->fields.at(1);
    assert(field.axes.size() == 2 && field.axes[0].hi.field == 0);
    assert(field.axes[0].rule != field.axes[1].rule && field.values->span.line == 4);
    assert(p.main.at(1).field == field.id && p.main[1].valueRule == field.values->rule);
    assert(p.main[1].args.at(1).id == p.spec->fields[0].symbol);
    assert(p.main.at(2).kind == ir::Kind::FinishInput);
    int row = p.main.at(3).id;
    assert(p.main.at(4).axes == std::vector<int>({row, -1}));
    const auto &index = p.main.at(5).body.at(0).args.at(0);
    assert(index.args[1].coordinate == row && index.domainIndex == -1);

    // Even helpers reachable only from finite tests must disappear in Release.
    const std::string diagnostics =
        "fn combine(a: int, b: int) -> int:\n    return max(a, b)\n"
        "read n: int\nread a: int[n]\nmonoid laws, combine, 0, a\n"
        "contract literal, 1+2==3\ncontract unknown, n>1\n"
        "while n>0:\n    decreases width, n\n    n-=1\n"
        "    track values, n, a[n]\n    observe current, n, a[n]\n";
    std::istringstream raw(diagnostics), debug(diagnostics), release(diagnostics);
    const auto traced = compile_ir(raw, true, false, true);
    assert(traced.trace && traced.contracts.size() == 4 && traced.functions.size() == 1);
    assert(traced.contracts[1].proven && !traced.contracts[2].proven);
    assert(traced.main.back().body.size() == 4);
    assert(traced.main.back().body.back().kind == ir::Kind::Trace);
    assert(traced.main.back().body.back().label == "current");
    const auto checked = compile_ir(debug, true, true);
    assert(checked.main.back().body.size() == 2 && !checked.trace);
    const auto stripped = compile_ir(release, false, true);
    assert(stripped.contracts.empty() && stripped.functions.empty() && !stripped.trace);
    assert(stripped.main.size() == 3 && stripped.main.back().body.size() == 1);
}
