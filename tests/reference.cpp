// This driver shares parsing and type checking with ezc, never its backend.
#include "reference.hpp"
#include <fstream>
#include <iostream>

int main(int argc, char **argv) {
    try {
        if (argc != 3 || (std::string(argv[2]) != "--debug" && std::string(argv[2]) != "--release"))
            throw std::runtime_error("usage: reference FILE --debug|--release");
        std::ifstream source(argv[1], std::ios::binary);
        if (!source) throw std::runtime_error("cannot read fixture");
        bool debug = std::string(argv[2]) == "--debug";
        auto program = compile_ir(source, debug, false, false, argv[1]);
        reference::Interpreter(std::cin, std::cout, debug).run(program);
        return 0;
    } catch (const reference::Failure &e) {
        std::cerr << "ez runtime error at line " << e.line << ": " << e.reason << '\n';
        return 2;
    } catch (const std::exception &e) {
        std::cerr << "reference failure: " << e.what() << '\n';
        return 1;
    }
}
