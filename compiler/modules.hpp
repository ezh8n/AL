#pragma once
#include "parser.hpp"
#include "stdlib.hpp"
#include <filesystem>
#include <fstream>
#include <map>
#include <sstream>

namespace modules {
namespace fs = std::filesystem;
using Names = std::map<std::string, std::string>;

// Each module is parsed exactly once, including diamonds. Its private symbols
// live in a namespace containing '$', which cannot occur in an ez identifier.
class Loader {
    fs::path root;
    std::vector<fs::path> *dependencies;
    std::map<std::string, Names> exports;
    std::set<std::string> loading;
    std::vector<ast::Function> functions;
    unsigned serial = 0;

    static void bind(Names &scope, const Token &at, const std::string &name, const std::string &target) {
        auto [it, ok] = scope.emplace(name, target);
        if (!ok && it->second != target)
            fail(at.span, "ambiguous module binding '" + name + "'");
    }
    static void resolve(Token &tok, const Names &names) {
        if (auto i = names.find(tok.text); i != names.end())
            tok.text = i->second;
    }
    static void qualify(ast::Block &body, const Names &names, std::set<std::string> local={}) {
        auto visit = [&](auto &self, ast::Expr &e) -> void {
            if (e.form == ast::Form::Apply && !local.contains(e.token.text))
                resolve(e.token, names);
            // Keep the ordinary variable name. Only a statically typed function
            // position may use this alternate name from the module namespace.
            if (e.form == ast::Form::Name && names.contains(e.token.text)) {
                auto candidate=e.token;
                resolve(candidate,names);
                e.special.push_back(candidate);
            }
            if (e.form == ast::Form::Apply)
                for (auto &arg : e.special) resolve(arg, names);
            for (auto &a : e.args) self(self, a);
        };
        for (auto &s : body) {
            if (s.merge && !local.contains(s.merge->text)) resolve(*s.merge, names);
            for (auto &a : s.args) visit(visit, a);
            if (s.kind==ast::Kind::Decl && type_syntax::callback(s.type))
                local.insert(s.names[0].text);
            if (!s.body.empty()) qualify(s.body, names,local);
            if (!s.other.empty()) qualify(s.other, names,local);
        }
    }
    static void qualify(ast::Function &f,const Names &names) {
        std::set<std::string> local;
        for (const auto &p:f.params)
            if (type_syntax::callback(p.type.text)) local.insert(p.name.text);
        qualify(f.body,names,local);
    }
    const Names &load(const Token &at, const std::string &key, const fs::path &rel) {
        if (auto it = exports.find(key); it != exports.end())
            return it->second;
        if (!loading.insert(key).second)
            fail(at.span, "cyclic module import '" + key + "'");
        if (loading.size() > 64 || ++serial > 512)
            fail(at.span, "module limit exceeded");
        auto id = serial;
        std::vector<Line> lines;
        if (key.starts_with("ez.")) {
            auto source = standardSource(key);
            if (source.empty()) fail(at.span, "unknown standard module '" + key + "'");
            std::istringstream in{std::string(source)};
            lines = lex(in);
        } else {
            std::error_code ec;
            auto path = fs::canonical(root / rel, ec);
            auto local = path.lexically_relative(root);
            if (ec || local.empty() || *local.begin() == ".." || path.extension() != ".ez" ||
                !fs::is_regular_file(path, ec))
                fail(at.span, "missing or non-local module '" + key + "'");
            std::ifstream in(path, std::ios::binary);
            if (!in) fail(at.span, "cannot read module '" + key + "'");
            if (dependencies) dependencies->push_back(path);
            lines = lex(in);
        }
        Names scope, published;
        auto unit = parse(lines, scope);
        if (unit.problem || !unit.records.empty() || !unit.main.empty() || !unit.traits.empty() || !unit.impls.empty())
            fail(at.span, "a module contains functions and imports only: " + key);
        for (auto &f : unit.functions) {
            if (f.external) fail(f.name.span, "external declaration in ez module " + key);
            auto original = f.name.text;
            auto internal = "_$" + std::to_string(id) + "$" + original;
            if (scope.contains(original)) fail(f.name.span, "duplicate module function " + original);
            scope[original] = internal;
            if (!original.starts_with('_')) published.emplace(original, internal);
            f.name.text = internal;
        }
        for (auto &f : unit.functions) {
            qualify(f, scope);
            functions.push_back(std::move(f));
        }
        loading.erase(key);
        return exports.emplace(key, std::move(published)).first->second;
    }

    ast::Program parse(std::vector<Line> &lines, Names &scope) {
        std::size_t n = 0;
        while (n < lines.size()) {
            Tokens t{lines[n]};
            if (t.l.indent || t.here(1).kind != TokenKind::Name) break;
            bool from = t.eat("from");
            if (!from && !t.eat("import")) break;
            auto first = ast::name(t);
            auto key = first.text;
            fs::path rel(key);
            while (t.eat(".")) {
                auto piece = ast::name(t);
                key += "." + piece.text;
                rel /= piece.text;
            }
            rel += ".ez";
            const Names &available = load(first, key, rel);
            if (from) {
                t.need("import");
                do {
                    auto token = ast::name(t);
                    if (!available.contains(token.text))
                        fail(token.span, "no public function '" + token.text + "' in " + key);
                    auto alias = t.eat("as") ? ast::name(t).text : token.text;
                    bind(scope, token, alias, available.at(token.text));
                } while (t.eat(","));
            } else {
                for (const auto &[name, target] : available)
                    bind(scope, first, name, target);
            }
            t.end();
            ++n;
        }
        lines.erase(lines.begin(), lines.begin()+n);
        return ast::Parser(lines).parse();
    }

  public:
    Loader(const fs::path &origin, std::vector<fs::path> *deps)
        : root(origin.empty() ? fs::current_path() : fs::canonical(origin.parent_path().empty() ?
              fs::current_path() : origin.parent_path())), dependencies(deps) {}
    ast::Program read(std::vector<Line> &lines) {
        Names scope;
        auto main = parse(lines, scope);
        if (!exports.empty()) {
            for (auto &f : main.functions) {
                if (scope.contains(f.name.text))
                    fail(f.name.span, "duplicate imported function '" + f.name.text + "'");
                // Module functions cannot accidentally capture main's helpers.
                if (!f.external)
                    scope.emplace(f.name.text, "_$main$" + f.name.text);
            }
            for (auto &f : main.functions) {
                resolve(f.name, scope);
                qualify(f, scope);
            }
            for (auto &implementation:main.impls)
                for (auto &[method,target]:implementation.methods) resolve(target,scope);
            qualify(main.main, scope);
            for (auto &f : functions) main.functions.push_back(std::move(f));
        }
        return main;
    }
};
} // namespace modules
