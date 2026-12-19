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
}
