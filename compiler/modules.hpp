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
    struct Scope {
        Names functions;
        Names traits;
    };
    std::map<std::string, Scope> exports;
    std::vector<ast::Trait> traits;
    std::vector<ast::Implementation> implementations;
    // Implementing another module's trait extends a program-wide dictionary.
    // A transitive dependency must not opt the entry point into that extension.
    std::map<std::string, Token> providers;
    std::set<std::string> activated;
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
    static bool builtin(const std::string &rule) {
        return rule=="Integer" || rule=="Scalar" || rule=="Ordered" || type_syntax::storageBound(rule);
    }

    // Bind at the declaration, not at each specialization site. A dotted path
    // is useful in diagnostics and cannot be spelled as a source bound.
    template<class Decl>
    static void qualifyBounds(Decl &decl, const Names &scope, const std::string &key, bool exposed) {
        for (std::size_t i=0; i<decl.generic.size(); ++i) {
            auto &rules=decl.constraints[i];
            if (rules.empty() || rules=="const int") continue;
            const auto at=decl.generic[i].span;
            std::string qualified;
            std::set<std::string> seen;
            for (auto rule:type_syntax::bounds(rules)) {
                if (auto it=scope.find(rule); it!=scope.end()) {
                    rule=it->second;
                    if (exposed && rule.at(rule.rfind('.')+1)=='_')
                        fail(at,"public function exposes private trait '"+rule+"'");
                } else if (!builtin(rule))
                    fail(at,"unknown generic constraint '"+rule+"' in "+key);
                if (!seen.insert(rule).second) fail(at,"duplicate generic constraint '"+rule+"'");
                if (!qualified.empty()) qualified+="+";
                qualified+=rule;
            }
            rules=std::move(qualified);
        }
    }

    void moduleTraits(ast::Program &unit, const std::string &key, Scope &scope, Scope &published) {
        for (auto &tr:unit.traits) {
            auto name=tr.name.text;
            if (builtin(name) || scope.traits.contains(name) || scope.functions.contains(name))
                fail(tr.name.span,"duplicate or built-in trait '"+name+"' in "+key);
            scope.traits[name]=tr.name.text=key+"."+name;
            if (!name.starts_with('_')) published.traits.emplace(name,tr.name.text);
            traits.push_back(std::move(tr));
        }
        for (auto &impl:unit.impls) {
            auto name=impl.name.text;
            if (!scope.traits.contains(name))
                fail(impl.name.span,"unknown trait '"+name+"' in "+key);
            resolve(impl.name,scope.traits);
            if (impl.name.text!=key+"."+name) providers.try_emplace(key,impl.name);
            for (auto &[method,target]:impl.methods) {
                if (!scope.functions.contains(target.text))
                    fail(target.span,"unknown implementation function '"+target.text+"' for "+method+" in "+key);
                resolve(target,scope.functions);
            }
            implementations.push_back(std::move(impl));
        }
    }

    const Scope &load(const Token &at, const std::string &key, const fs::path &rel) {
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
        Scope scope, published;
        auto unit = parse(lines, scope);
        if (unit.problem || !unit.records.empty() || !unit.main.empty())
            fail(at.span, "a module contains functions, traits, implementations and imports only: " + key);
        for (auto &f : unit.functions) {
            if (f.external) fail(f.name.span, "external declaration in ez module " + key);
            auto original = f.name.text;
            auto internal = "_$" + std::to_string(id) + "$" + original;
            if (scope.functions.contains(original) || scope.traits.contains(original))
                fail(f.name.span, "duplicate module function " + original);
            scope.functions[original] = internal;
            if (!original.starts_with('_')) published.functions.emplace(original, internal);
        }
        moduleTraits(unit,key,scope,published);
        for (auto &f : unit.functions) {
            qualifyBounds(f,scope.traits,key,!f.name.text.starts_with('_'));
            resolve(f.name,scope.functions);
            qualify(f,scope.functions);
            functions.push_back(std::move(f));
        }
        loading.erase(key);
        return exports.emplace(key, std::move(published)).first->second;
    }

    static void importName(Scope &scope, const Scope &available, const Token &token,
                           const std::string &name, const std::string &alias) {
        if (available.traits.contains(name)) {
            if (builtin(alias)) fail(token.span,"trait alias conflicts with built-in constraint '"+alias+"'");
            if (scope.functions.contains(alias)) fail(token.span,"ambiguous module binding '"+alias+"'");
            bind(scope.traits,token,alias,available.traits.at(name));
        } else {
            if (scope.traits.contains(alias)) fail(token.span,"ambiguous module binding '"+alias+"'");
            bind(scope.functions,token,alias,available.functions.at(name));
        }
    }

    ast::Program parse(std::vector<Line> &lines, Scope &scope, bool entry=false) {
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
            const Scope &available = load(first, key, rel);
            if (from) {
                t.need("import");
                do {
                    auto token = ast::name(t);
                    if (!available.functions.contains(token.text) && !available.traits.contains(token.text))
                        fail(token.span, "no public function or trait '" + token.text + "' in " + key);
                    auto alias = t.eat("as") ? ast::name(t).text : token.text;
                    importName(scope,available,token,token.text,alias);
                } while (t.eat(","));
            } else {
                if (entry) activated.insert(key);
                for (const auto &table : {&available.functions,&available.traits})
                    for (const auto &[name, target] : *table)
                        importName(scope,available,first,name,name);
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
        Scope imported;
        auto main = parse(lines, imported, true);
        if (!exports.empty()) {
            for (const auto &[key,trait]:providers)
                if (!activated.contains(key))
                    fail(trait.span,"implementation of "+trait.text+" requires direct 'import "+key+"' in entry file");
            auto &scope=imported.functions;
            auto bounds=imported.traits;
            for (auto &tr:main.traits) {
                auto name=tr.name.text;
                if (bounds.contains(name)) fail(tr.name.span,"duplicate imported trait '"+name+"'");
                // A pre-existing local Copy/Owned/Storable trait may shadow
                // the structural bound here, but never in another module.
                if (type_syntax::storageBound(name)) tr.name.text="<entry>."+name;
                bounds.emplace(name,tr.name.text);
            }
            for (auto &r:main.records) qualifyBounds(r,bounds,"entry file",false);
            for (auto &f : main.functions) {
                qualifyBounds(f,bounds,"entry file",false);
                if (scope.contains(f.name.text) || imported.traits.contains(f.name.text))
                    fail(f.name.span, "duplicate imported function '" + f.name.text + "'");
                // Module functions cannot accidentally capture main's helpers.
                if (!f.external)
                    scope.emplace(f.name.text, "_$main$" + f.name.text);
            }
            for (auto &f : main.functions) {
                resolve(f.name, scope);
                qualify(f, scope);
            }
            for (auto &implementation:main.impls) {
                resolve(implementation.name,bounds);
                for (auto &[method,target]:implementation.methods) resolve(target,scope);
            }
            for (auto &tr:traits) main.traits.push_back(std::move(tr));
            for (auto &impl:implementations) main.impls.push_back(std::move(impl));
            qualify(main.main, scope);
            for (auto &f : functions) main.functions.push_back(std::move(f));
        }
        return main;
    }
};
} // namespace modules
