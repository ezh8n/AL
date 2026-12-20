//! Small lexical index for the active buffer. Partial declarations are allowed.
//! Keep insertion tokens separate from qualified search labels and full signatures.
use super::{identifier, symbol, Item};
use std::collections::{BTreeMap, BTreeSet};

const MAX_ITEMS: usize = 1024;
const MAX_LINE: usize = 1024;

#[path = "callbacks.rs"]
pub(in crate::library) mod callbacks;

fn declaration(raw: &str) -> &str {
    if raw.len() > MAX_LINE {
        return "";
    }
    let mut quoted = false;
    let mut escaped = false;
    for (i, c) in raw.char_indices() {
        match c {
            '#' if !quoted => return raw[..i].trim(),
            '"' if !escaped => quoted = !quoted,
            _ => {}
        }
        escaped = quoted && c == '\\' && !escaped;
    }
    raw.trim()
}

// Split commas only at the requested delimiter depth. A callback result arrow
// does not close Map<K,fn(T)->U>, nor do inner parameters end an outer list.
fn arguments(text: &str, open: char) -> Vec<&str> {
    let Some((_, tail)) = text.split_once(open) else {
        return Vec::new();
    };
    let mut pieces = Vec::new();
    let mut start = 0;
    let mut depth = 1;
    let mut prev = ' ';
    let mut quoted = false;
    let mut escaped = false;
    for (i, c) in tail.char_indices() {
        if c == '"' && !escaped {
            quoted = !quoted;
        }
        escaped = quoted && c == '\\' && !escaped;
        if !quoted {
            match c {
                '(' | '[' | '<' => depth += 1,
                '>' if matches!(prev, '-' | '=') => {}
                ')' | ']' | '>' => {
                    depth -= 1;
                    if depth == 0 {
                        pieces.push(tail[start..i].trim());
                        return pieces;
                    }
                }
                ',' if depth == 1 => {
                    pieces.push(tail[start..i].trim());
                    start = i + 1;
                }
                _ => {}
            }
        }
        prev = c;
    }
    pieces.push(tail[start..].trim());
    pieces
}

#[derive(Default)]
struct Index {
    items: Vec<Item>,
    locals: BTreeSet<String>,
}

impl Index {
    fn entry(&mut self, token: &str, line: usize, heading: &str, source: &str, notes: &str) {
        if self.items.len() >= MAX_ITEMS {
            return;
        }
        let mut item = symbol(
            format!("Local    {heading}  ·  L{line}"),
            token,
            source,
            notes,
        );
        item.definition = Some(line);
        self.items.push(item);
    }

    fn binding(&mut self, raw: &str, line: usize, source: &str, role: &str) {
        let Some(token) = identifier(raw) else {
            return;
        };
        if token != "_" && self.locals.insert(token.to_owned()) {
            let heading = format!("{token}  ·  {role}");
            self.entry(
                token,
                line,
                &heading,
                source,
                "Active file · first binding with this name",
            );
        }
    }

    fn signature(&mut self, name: &str, line: usize, source: &str, owner: Option<&str>) {
        let Some(token) = identifier(name) else {
            return;
        };
        let heading = match owner {
            Some(parent) => format!("{parent}::{token}    {source}"),
            None => source.to_string(),
        };
        self.entry(
            token,
            line,
            &heading,
            source,
            "Active file · declared signature",
        );
        self.locals.insert(token.to_owned());
        if name.trim_start()[token.len()..]
            .trim_start()
            .starts_with('<')
        {
            for param in arguments(name, '<') {
                self.binding(
                    param.strip_prefix("const ").unwrap_or(param),
                    line,
                    source,
                    "generic",
                );
            }
        }
        if source.starts_with("fn ") || source.starts_with("extern cpp fn ") {
            for param in arguments(name, '(') {
                if let Some((key, _)) = param.split_once(':') {
                    self.binding(key, line, source, "parameter");
                }
            }
        }
    }
}

fn function(line: &str) -> Option<&str> {
    line.strip_prefix("extern cpp ")
        .unwrap_or(line)
        .strip_prefix("fn ")
}

fn typed_callback(tail: &str) -> bool {
    tail.trim_start().strip_prefix(':').is_some_and(|ty| {
        ty.trim_start()
            .strip_prefix("fn")
            .is_some_and(|s| s.trim_start().starts_with('('))
    })
}

fn related(rhs: &str, targets: &BTreeMap<&str, (usize, &str)>) -> String {
    let mut seen = BTreeSet::new();
    let mut result = vec![];
    for word in rhs.split(|c: char| !c.is_ascii_alphanumeric() && c != '_') {
        if let Some((n, signature)) = targets.get(word) {
            if seen.insert(word) {
                result.push(format!("L{n}  {signature}"));
                if result.len() == 4 {
                    break;
                }
            }
        }
    }
    result.join("\n")
}

// Pair an explicitly written call with named callback parameters. This is a
// positional source map, not a type solver. Unknown and ambiguous names are skipped.
type Targets<'a> = BTreeMap<&'a str, (usize, &'a str)>;

fn stages(
    line: &str,
    at: usize,
    declarations: &Targets<'_>,
    targets: &Targets<'_>,
    index: &mut Index,
) {
    let call = line
        .strip_prefix("print ")
        .or_else(|| line.strip_prefix("return "))
        .unwrap_or_else(|| line.split_once('=').map_or(line, |(_, rhs)| rhs.trim()));
    let Some(name) = identifier(call) else { return };
    let Some((_, sig)) = declarations.get(name) else {
        return;
    };
    if sig.is_empty() || !sig.contains("fn(") {
        return;
    }
    let args = &call[name.len()..];
    if !args.trim_start().starts_with(['(', '[']) || !args.contains('(') {
        return;
    }
    let parameters = arguments(sig, '(');
    let values = arguments(args, '(');
    if parameters.len() != values.len() {
        return;
    }
    let mut bindings = Vec::new();
    let mut links = Vec::new();
    for (param, value) in parameters.into_iter().zip(values) {
        let Some((role, ty)) = param.split_once(':') else {
            continue;
        };
        if !ty.trim().starts_with("fn(") {
            continue;
        }
        let mut origin = String::new();
        if let Some(target) = identifier(value) {
            let suffix = value[target.len()..].trim();
            if suffix.is_empty() || suffix.starts_with('[') && suffix.ends_with(']') {
                if let Some(&(pos, declaration)) = targets.get(target) {
                    origin = format!("  ·  L{pos}");
                    links.push((role, target, pos, declaration));
                }
            }
        }
        bindings.push(format!("  {role}  →  {value}{origin}    {}", ty.trim()));
    }
    if links.is_empty() {
        return;
    }
    let notes = format!(
        "{name}   ·   call at L{at}   ·   declared callback types\n{}",
        bindings.join("\n")
    );
    for (role, target, pos, source) in links {
        let heading = format!("Stage    {name}.{role} = {target}    {source}    ·  call L{at}");
        index.entry(target, pos, &heading, source, &notes);
    }
}

fn add_imports<'a>(module: &str, declarations: &mut Targets<'a>) {
    if let Some(&(_, source)) = super::super::SOURCES.iter().find(|(key, _)| *key == module) {
        for signature in source.lines().filter(|s| s.starts_with("fn ")) {
            if let Some(name) = function(signature).and_then(identifier) {
                if !name.starts_with('_') {
                    declarations
                        .entry(name)
                        .and_modify(|existing| *existing = (0, ""))
                        .or_insert((0, signature));
                }
            }
        }
    }
}

pub(super) fn local(text: &str) -> Vec<Item> {
    let mut targets = BTreeMap::new();
    let mut declarations = BTreeMap::new();
    let mut imported = BTreeSet::new();
    for (i, raw) in text.lines().enumerate() {
        if targets.len() >= MAX_ITEMS {
            break;
        }
        if raw.starts_with(char::is_whitespace) {
            continue;
        }
        let line = declaration(raw);
        if let Some(module) = line.strip_prefix("import ez.") {
            if imported.len() < 128 && imported.insert(module) {
                add_imports(&format!("ez.{module}"), &mut declarations);
            }
        } else if let Some(name) = function(line).and_then(identifier) {
            declarations.insert(name, (i + 1, line));
            targets.entry(name).or_insert((i + 1, line));
        } else if let Some(name) = identifier(line) {
            if typed_callback(&line[name.len()..]) {
                targets.entry(name).or_insert((i + 1, line));
            }
        }
    }

    let mut index = Index::default();
    let mut scope = ("", "", 0);
    for (i, raw) in text.lines().enumerate() {
        if index.items.len() >= MAX_ITEMS {
            break;
        }
        let number = i + 1;
        let line = declaration(raw);
        if line.is_empty() {
            continue;
        }
        let indent = raw.len() - raw.trim_start().len();
        if indent <= scope.2 {
            scope = ("", "", 0);
        }
        if let Some((kind, tail)) = line.split_once(' ') {
            if matches!(kind, "trait" | "impl" | "struct" | "enum" | "match") {
                if let Some(name) = identifier(tail) {
                    if kind == "impl" {
                        index.entry(name, number, line, line, "Active file · implementation");
                    } else if kind != "match" {
                        index.signature(tail, number, line, None);
                    }
                    let owner = if kind == "impl" {
                        tail.trim().trim_end_matches(':')
                    } else {
                        name
                    };
                    scope = (kind, owner, indent);
                }
                continue;
            }
        }
        if let Some(name) = function(line) {
            index.signature(name, number, line, (scope.0 == "trait").then_some(scope.1));
            continue;
        }
        let Some(token) = identifier(line) else {
            continue;
        };
        let rest = line[token.len()..].trim_start();
        stages(line, number, &declarations, &targets, &mut index);
        if scope.0 == "enum" && (rest.starts_with('(') || rest.is_empty()) {
            let heading = format!("{}::{token}    {line}", scope.1);
            index.entry(
                token,
                number,
                &heading,
                line,
                "Active file · enum constructor",
            );
        } else if scope.0 == "impl" && rest.starts_with('=') {
            let base = identifier(scope.1).unwrap_or(scope.1);
            let heading = format!("impl {}    {base}::{token}    {line}", scope.1);
            let notes = related(&rest[1..], &targets);
            index.entry(token, number, &heading, line, &notes);
        } else if scope.0 == "match"
            && line.ends_with(':')
            && (rest.starts_with('(') || rest == ":")
        {
            for param in arguments(rest, '(') {
                index.binding(param, number, line, "match binding");
            }
        } else if let Some(name) = line.strip_prefix("operation ") {
            index.signature(name, number, line, None);
            for param in arguments(name, '(') {
                index.binding(param, number, line, "parameter");
            }
        } else if let Some(name) = line.strip_prefix("dp ") {
            index.signature(name, number, line, None);
            if let Some((_, axes)) = name.split_once('[') {
                for axis in axes.split(':').next().unwrap_or_default().split(',') {
                    index.binding(axis, number, line, "axis");
                }
            }
        } else if let Some(values) = line.strip_prefix("read ") {
            for key in values.split(':').next().unwrap_or_default().split(',') {
                index.binding(key, number, line, "read");
            }
        } else if matches!(token, "algorithm" | "state" | "collection")
            || token == "strategy" && line.contains(" for ")
        {
            index.signature(rest, number, line, None);
        } else if matches!(token, "for" | "forall" | "domain") {
            index.binding(rest, number, line, token);
        } else if (rest.starts_with(':') && !rest.starts_with("::"))
            || (rest.starts_with('=') && !rest.starts_with("=="))
        {
            let rhs = rest.split_once('=').map_or("", |(_, body)| body.trim());
            if typed_callback(rest) || rhs.contains("|>") {
                let kind = if rhs.contains(">>") {
                    "composition"
                } else if rhs.starts_with("partial(") {
                    "partial"
                } else if rhs.contains("|>") {
                    "pipeline"
                } else if rhs.starts_with("lambda") || rhs.contains("=>") {
                    "lambda"
                } else {
                    "callback"
                };
                let heading = format!("{kind}    {line}");
                let notes = related(rhs, &targets);
                index.entry(token, number, &heading, line, &notes);
                index.locals.insert(token.to_owned());
                if rhs.starts_with("lambda[") {
                    for slot in arguments(rhs, '[') {
                        index.binding(slot, number, line, "capture");
                    }
                }
            } else if scope.0 == "struct" {
                let heading = format!("{}.{line}", scope.1);
                index.entry(token, number, &heading, line, "Active file · field");
            } else {
                index.binding(token, number, line, "local");
            }
        }
    }
    index.items
}
