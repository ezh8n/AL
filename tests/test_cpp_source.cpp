#include "../compiler/cpp_source.hpp"
#include <cassert>
#include <chrono>
#include <iostream>
#include <sstream>

namespace fs = std::filesystem;
using std::string;

struct Fixture {
    fs::path dir =
        fs::temp_directory_path() /
        ("alc source " + std::to_string(std::chrono::steady_clock::now().time_since_epoch().count()));
    Fixture() {
        if (!fs::create_directory(dir))
            throw Error("cannot create test directory");
    }
    ~Fixture() {
        std::error_code ec;
        fs::remove_all(dir, ec);
    }
};
static void writeFile(const fs::path &file, const string &bytes) {
    std::ofstream f(file, std::ios::binary);
    f << bytes;
    f.close();
    assert(f);
}

int main() {
    Fixture temp;
    const auto root = temp.dir / "project";
    const auto al = root / "main.al", cpp = root / "main.cpp";
    fs::create_directories(root / "team note");
    auto bad = [&](const string &input, const string &message, bool direct = false) {
        try {
            if (direct)
                interop::bundle(input, cpp);
            else
                interop::extract(input, al);
        } catch (const Error &e) {
            if (string(e.what()).find(message) != string::npos)
                return;
            throw;
        }
        throw Error("missing error: " + message);
    };

    string plain = "# import cpp \"missing.hpp\"\r\ncpp = 42\r\nimport = 10\r\nprint cpp # cpp {\n";
    auto a = interop::extract(plain, al);
    assert(a.al == plain && a.cpp.empty() && a.dependencies.empty());
    string code = R"src(cpp {
    // } \
        }
    /* } {
       #include "ignore.h" */
    auto c = '}'; auto q = '\''; auto number = 1'000;
    const char *s = "\" } //";
    auto raw = u8R"delim( } # " )
        #include "ignore.h"
        /* } */ )delim";
    int f() { return [] { return 5; }(); }
} # AL comment
extern cpp fn f() -> int
cpp { int g() { return 42; } }
print f()
)src";
    a = interop::extract(code, al);
    assert(a.al.size() == code.size());
    for (size_t i = 0; i < code.size(); ++i)
        assert((a.al[i] == '\n') == (code[i] == '\n'));
    assert(a.cpp.find("ignore.h") != string::npos && a.cpp.find("int g()") != string::npos);
    assert(a.cpp.find("extern cpp") == string::npos && a.cpp.find("print") == string::npos);
    std::istringstream stream(a.al);
    auto lines = lex(stream);
    assert(lines.size() == 2 && lines[0].t[0].text == "extern" && lines[1].t[0].text == "print");
    assert(lines[1].t[0].span.begin == code.find("print"));
    assert(lines[1].no == std::count(code.begin(), code.end(), '\n'));

    auto first = root / "team note/first.hpp", second = root / "second.hpp";
    writeFile(first, "// license\r\n#pragma once // once\r\n#include <vector>\r\n"
                     " # include /* comment */ \"../second.hpp\"\r\nint first;");
    writeFile(second, "\xef\xbb\xbf#ifndef SECOND_H\n#define SECOND_H\n#include \"team note/first.hpp\"\n"
                      "#ifdef TEST\n#include <set>\n#endif\nint second;\n#endif");
    string includes = "cpp { int before; }\r\nimport cpp \"team note/first.hpp\" # two files\r\n"
                      "cpp {\r\n#include \"./second.hpp\"\r\nint after;\r\n}\r\nprint 7\r\n";
    a = interop::extract(includes, al);
    assert(a.dependencies == std::vector<fs::path>({fs::canonical(first), fs::canonical(second)}));
    assert(a.cpp.find("license") != string::npos && a.cpp.find("<vector>") != string::npos);
    assert(a.cpp.find("#pragma once") == string::npos && a.cpp.find(".hpp") == string::npos);
    assert(a.cpp.find("before") < a.cpp.find("int second") &&
           a.cpp.find("int second") < a.cpp.find("int first"));
    assert(a.cpp.find("int first") < a.cpp.find("after") && a.cpp.find("after") != string::npos);
    assert(a.cpp.find("int first") == a.cpp.rfind("int first") &&
           a.cpp.find("int second") == a.cpp.rfind("int second"));
    assert(a.al.find("print") == includes.find("print") && std::count(a.al.begin(), a.al.end(), '\r') == 7);

    auto b =
        interop::bundle("#include \"second.hpp\"\n#include \"team note/first.hpp\"\nint main() {}", cpp);
    assert(b.al.empty() && b.dependencies.size() == 2 && b.cpp.find(".hpp") == string::npos);
    assert(b.cpp.find("int first") < b.cpp.find("int second") && b.cpp.find("#ifdef TEST") != string::npos);
    string unmodified = "#if __has_include(<iostream>)\n#include <iostream>\n#endif\n"
                        "#define VAL \\\n  1\nint main(){ return VAL; }";
    assert(interop::bundle(unmodified, cpp).cpp == unmodified);
    writeFile(root / "twice.inc", "VALUE(1)");
    b = interop::bundle("#include \"twice.inc\"\n#include \"twice.inc\"\n", cpp);
    assert(b.cpp == "VALUE(1)\nVALUE(1)\n" && b.dependencies.size() == 1);
    writeFile(root / "guard.h",
              "#if ! defined ( GUARD_H )\n#define GUARD_H\n#include \"twice.inc\"\n#endif");
    b = interop::bundle("#include \"guard.h\"\n#include \"guard.h\"", cpp);
    assert(b.cpp.find("VALUE") != string::npos && b.cpp.find("VALUE") == b.cpp.rfind("VALUE"));
    const fs::path unicode = u8"노트.hpp";
    writeFile(root / unicode, "int value;");
    assert(interop::extract("import cpp \"\xeb\x85\xb8\xed\x8a\xb8.hpp\"", al).cpp == "int value;\n");

    bad("cpp { int x;", "unterminated cpp block");
    bad("cpp { /* }", "unterminated C++ block comment");
    bad("cpp { R\"abc(})def\" }", "unterminated C++ raw string");
    bad("cpp { \" }", "unterminated C++ literal");
    bad("cpp {\n} more", "AL:2:3:");
    bad("import cpp <x>", "quoted local header");
    bad("import cpp \"second.hpp\" x", "unexpected text");
    bad("if true:\n    cpp { }", "AL:2:1:");
    bad("print 3\nimport cpp \"missing.hpp\"", "AL:2:12:");
    bad("import cpp \"/abs.hpp\"", "relative local header");
    bad("import cpp \"C:/abs.hpp\"", "relative local header");
    bad("import cpp \"../outside.hpp\"", "escapes");
    bad("cpp {\n#if 0\n#include \"second.hpp\"\n#endif\n}", "conditional local include");
    bad("#define SOURCE \"second.hpp\"\n# include SOURCE", "macro includes", true);
    bad("#include </absolute.hpp>", "expected literal", true);
    bad("#include <../outside.hpp>", "expected literal", true);
    writeFile(root / "depth.hpp", "#if __INCLUDE_LEVEL__ == 0\nint nested;\n#endif\n");
    bad("#include \"depth.hpp\"", "__INCLUDE_LEVEL__", true);
    assert(interop::bundle("// __INCLUDE_LEVEL__\n", cpp).cpp == "// __INCLUDE_LEVEL__\n");
    bad("#if __has_include(HEADER)\n#endif", "unsupported", true);
    bad("// test\r#include \"missing.h\"\n", "LF or CRLF", true);
    bad("#include_next \"second.hpp\"", "unsupported", true);
    bad("#include \"second.hpp\"\n#undef SECOND_H", "cannot change", true);
    bad("#define SECOND_H\n#include \"second.hpp\"", "ambiguous", true);
    bad("#if 1\nint x;", "unterminated C++ preprocessor", true);
    bad("#if __has_include(\"second.hpp\")\n#endif", "unsupported", true);
    writeFile(root / "loop.hpp", "#include \"loop.hpp\"");
    bad("import cpp \"loop.hpp\"", "unguarded include cycle");
    writeFile(root / "loop.hpp", "/* test */\n #include \"missing.hpp\"");
    bad("import cpp \"loop.hpp\"", "loop.hpp:2:2:");
    writeFile(temp.dir / "outside.hpp", "#pragma once\n");
    std::error_code ec;
    fs::create_symlink(temp.dir / "outside.hpp", root / "link.hpp", ec);
    if (!ec)
        bad("import cpp \"link.hpp\"", "escapes");
    std::cout << "PASS: C++ blocks, local headers, guards and diagnostics\n";
}
