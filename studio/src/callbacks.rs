//! Candidate discovery is local and deliberately conservative. A successful
//! structural match is not a compiler verdict. See Browser's separate check.
use super::{arguments, declaration, function, identifier, MAX_ITEMS, MAX_LINE};
use crate::library::{completion::symbol, Item, SOURCES};
use std::collections::{BTreeMap, BTreeSet};
use std::ops::Range;

pub(in crate::library) struct Slot {
    pub hint: String,
    pub span: Range<usize>,
    pub candidates: Vec<Item>,
}

#[derive(Clone, Debug, PartialEq, Eq)]
struct Type {
    name: String,
    parts: Vec<Type>,
}

type Env = BTreeMap<String, Type>;

fn name(s: &str) -> Option<&str> {
    identifier(s).filter(|&token| token == s)
}

fn close(s: &str, open: char, end: char) -> Option<usize> {
    let mut level = 0usize;
    let mut prev = ' ';
    for (i, ch) in s.char_indices() {
        if ch == open {
            level += 1;
        } else if ch == end && !(ch == '>' && prev == '-') {
            level = level.checked_sub(1)?;
            if level == 0 {
                return Some(i);
            }
        }
        prev = ch;
    }
    None
}

fn list(s: &str, open: char) -> Vec<&str> {
    let parts = arguments(s, open);
    if parts == [""] {
        vec![]
    } else {
        parts
    }
}

impl Type {
    fn parse(raw: &str, depth: usize) -> Option<Self> {
        if depth > 18 {
            return None;
        }
        let s = raw.trim();
        let ty = |s: &str| Self::parse(s, depth + 1);
        if let Some(t) = s.strip_prefix("mut ") {
            return Some(Self {
                name: "mut".into(),
                parts: vec![ty(t)?],
            });
        }
        if let Some(t) = s
            .strip_prefix("fn")
            .map(str::trim_start)
            .filter(|s| s.starts_with('('))
        {
            let end = close(t, '(', ')')?;
            let mut parts = list(t, '(')
                .into_iter()
                .map(ty)
                .collect::<Option<Vec<_>>>()?;
            parts.push(ty(t[end + 1..].trim_start().strip_prefix("->")?)?);
            return Some(Self {
                name: "fn".into(),
                parts,
            });
        }
        if let Some((head, _)) = s.split_once('<') {
            if close(s, '<', '>')? != s.len() - 1 {
                return None;
            }
            return Some(Self {
                name: name(head.trim())?.into(),
                parts: list(s, '<').into_iter().map(ty).collect::<Option<_>>()?,
            });
        }
        if !matches!(s, "int[]" | "string[]")
            && !(s.bytes().all(|c| c.is_ascii_digit()) && !s.is_empty())
        {
            name(s)?;
        }
        Some(Self {
            name: s.into(),
            parts: vec![],
        })
    }

    fn render(&self) -> String {
        let mut words = self.parts.iter().map(Self::render).collect::<Vec<_>>();
        match self.name.as_str() {
            "fn" if !words.is_empty() => {
                let ret = words.pop().unwrap();
                format!("fn({}) -> {ret}", words.join(", "))
            }
            "mut" if !words.is_empty() => format!("mut {}", words[0]),
            _ if words.is_empty() => self.name.clone(),
            _ => format!("{}<{}>", self.name, words.join(", ")),
        }
    }

    fn bind(&self, concrete: &Type, vars: &[String], env: &mut Env) -> bool {
        if self.parts.is_empty() && vars.contains(&self.name) {
            return env
                .entry(self.name.clone())
                .or_insert_with(|| concrete.clone())
                == concrete;
        }
        self.name == concrete.name
            && self.parts.len() == concrete.parts.len()
            && self
                .parts
                .iter()
                .zip(&concrete.parts)
                .all(|(a, b)| a.bind(b, vars, env))
    }

    fn resolve(&self, vars: &[String], env: &Env) -> Option<Self> {
        if self.parts.is_empty() && vars.contains(&self.name) {
            return env.get(&self.name).cloned();
        }
        Some(Self {
            name: self.name.clone(),
            parts: self
                .parts
                .iter()
                .map(|x| x.resolve(vars, env))
                .collect::<Option<_>>()?,
        })
    }
}

#[derive(Clone, Debug)]
struct Sig {
    generic: Vec<String>,
    roles: Vec<String>,
    ty: Type,
}

fn signature(tail: &str) -> Option<Sig> {
    let (head, _) = tail.split_once('(')?;
    let generic = list(head, '<')
        .into_iter()
        .map(|s| Some(identifier(s.strip_prefix("const ").unwrap_or(s))?.to_string()))
        .collect::<Option<Vec<_>>>()?;
    let end = close(tail, '(', ')')?;
    let mut roles = vec![];
    let mut parts = vec![];
    for pair in list(tail, '(') {
        let (key, t) = pair.split_once(':')?;
        roles.push(name(key.trim())?.to_owned());
        parts.push(Type::parse(t, 0)?);
    }
    let out = tail[end + 1..]
        .trim()
        .strip_suffix(':')?
        .trim_start()
        .strip_prefix("->")?;
    parts.push(Type::parse(out, 0)?);
    Some(Sig {
        generic,
        roles,
        ty: Type {
            name: "fn".into(),
            parts,
        },
    })
}

fn slot_hint(text: &str, at: usize) -> Option<(&str, &str, Vec<&str>, usize, Range<usize>)> {
    let before = text.get(..at)?;
    let line_start = before.rfind('\n').map_or(0, |i| i + 1);
    let full_line = text[line_start..].split('\n').next()?;
    if full_line.len() > MAX_LINE {
        return None;
    }
    let raw = declaration(full_line);
    let indent = full_line.len() - full_line.trim_start().len();
    let pos = at.checked_sub(line_start + indent)?;
    // Preserve trailing space at an incomplete argument.
    let call = if pos > raw.len() && full_line[indent..].trim_end() == raw {
        &full_line[indent..]
    } else {
        raw
    };
    let prefix = call.get(..pos)?;
    if prefix.contains('"') || prefix.starts_with("fn ") || prefix.contains(">>") {
        return None;
    }
    let mut opens = vec![];
    for (i, b) in prefix.bytes().enumerate() {
        match b {
            b'(' => opens.push(i),
            b')' => {
                opens.pop()?;
            }
            _ => {}
        }
    }
    let open = opens.pop()?;
    let head = call[..open].trim_end();
    let i = if head.ends_with(']') {
        let mut count = 0;
        head.char_indices().rev().find_map(|(i, c)| {
            if c == ']' {
                count += 1;
            }
            if c == '[' {
                count -= 1;
                if count == 0 {
                    return Some(i);
                }
            }
            None
        })?
    } else {
        head.len()
    };
    let plain = head[..i].trim_end();
    let callee = name(
        plain
            .rsplit(|c: char| !c.is_ascii_alphanumeric() && c != '_')
            .next()?,
    )?;
    if plain[..plain.len() - callee.len()]
        .trim_end()
        .ends_with('.')
    {
        return None;
    }
    let inside = &call[open..];
    if inside.contains('"') || inside.contains("lambda") || inside.contains(">>") {
        return None;
    }
    let values = arguments(inside, '(');
    let index = arguments(&prefix[open..], '(').len().checked_sub(1)?;
    let value = *values.get(index)?;
    let suffix = call.get(pos..)?;
    let ident = |c: char| c.is_ascii_alphanumeric() || c == '_';
    let start = at - (prefix.len() - prefix.trim_end_matches(ident).len());
    let end = at + suffix.len() - suffix.trim_start_matches(ident).len();
    if text.get(start..end)? != value || !value.is_empty() && name(value).is_none() {
        return None;
    }
    Some((callee, &head[i..], values, index, start..end))
}

type Signatures = BTreeMap<String, (Sig, usize, String)>;

fn signatures(text: &str, filter: Option<&str>) -> Signatures {
    let mut sigs = BTreeMap::new();
    let mut ambiguous = BTreeSet::new();
    let mut modules = BTreeSet::new();
    let mut add = |line: &str, pos: usize| {
        let tail = function(line)?;
        let token = identifier(tail)?.to_string();
        if pos == 0 && (token.starts_with('_') || filter.is_some_and(|callee| token != callee)) {
            return None;
        }
        if sigs.len() >= MAX_ITEMS {
            return None;
        }
        if sigs
            .insert(token.clone(), (signature(tail)?, pos, line.to_owned()))
            .is_some()
        {
            ambiguous.insert(token);
        }
        Some(())
    };
    for (i, line) in text.lines().enumerate() {
        if line.starts_with("fn ") {
            add(declaration(line), i + 1);
        }
        if let Some(module) = line.strip_prefix("import ez.") {
            if modules.len() < 128 && modules.insert(declaration(module)) {
                if let Some((_, src)) = SOURCES
                    .iter()
                    .find(|(key, _)| key.strip_prefix("ez.") == Some(declaration(module)))
                {
                    for decl in src.lines().filter(|s| s.starts_with("fn ")) {
                        add(declaration(decl), 0);
                    }
                }
            }
        }
    }
    sigs.retain(|k, _| !ambiguous.contains(k));
    sigs
}

// This is deliberately separate from the compiler's edge list. Source roles
// are only shown at a real call location in the plan, never as inferred edges.
#[derive(Debug, Clone)]
pub(crate) struct Roles(Signatures);

impl Roles {
    pub(crate) fn new(text: &str) -> Self {
        Self(signatures(text, None))
    }

    pub(crate) fn at(&self, site: &str) -> Vec<(String, String, Option<usize>)> {
        let tail = declaration(site);
        let Some(head) = identifier(tail) else {
            return vec![];
        };
        let Some((sig, _, _)) = self.0.get(head) else {
            return vec![];
        };
        let args = arguments(tail, '(');
        if args.len() != sig.roles.len() || !tail[head.len()..].trim_start().starts_with(['(', '['])
        {
            return vec![];
        }
        let mut rows = Vec::new();
        for (i, &value) in args.iter().enumerate() {
            let ty = &sig.ty.parts[i];
            if ty.name != "fn" {
                continue;
            }
            let Some(token) = identifier(value) else {
                continue;
            };
            let suffix = value[token.len()..].trim();
            if !suffix.is_empty() && !(suffix.starts_with('[') && suffix.ends_with(']')) {
                continue;
            }
            let decl = self.0.get(token);
            let target = decl.and_then(|(_, n, _)| (*n > 0).then_some(*n));
            let description = decl
                .map(|(_, _, s)| s.clone())
                .unwrap_or_else(|| ty.render());
            rows.push((format!("{} → {value}", sig.roles[i]), description, target));
        }
        rows
    }
}

pub(in crate::library) fn find(text: &str, at: usize) -> Option<Slot> {
    let (callee, explicit, args, index, span) = slot_hint(text, at)?;
    let sigs = signatures(text, Some(callee));
    let (sig, _, _) = sigs.get(callee)?;
    let role = sig.roles.get(index)?;
    let target = sig.ty.parts.get(index)?;
    if target.name != "fn" || args.len() > sig.roles.len() {
        return None;
    }
    let mut env = Env::new();
    if !explicit.is_empty() {
        let params = list(explicit, '[');
        if params.len() != sig.generic.len() {
            return None;
        }
        for (var, ty) in sig.generic.iter().zip(params) {
            let normalized = ty.replace('[', "<").replace(']', ">");
            env.insert(var.clone(), Type::parse(&normalized, 0)?);
        }
    }
    for (i, actual) in args.iter().enumerate() {
        if i == index || actual.is_empty() {
            continue;
        }
        let expected = &sig.ty.parts[i];
        let sibling = if expected.name == "fn" {
            sigs.get(*actual)
                .filter(|(s, _, _)| s.generic.is_empty())
                .map(|(s, _, _)| s.ty.clone())
        } else if matches!(*actual, "true" | "false") {
            Type::parse("bool", 0)
        } else if actual.parse::<i64>().is_ok() {
            Type::parse("int", 0)
        } else {
            None
        };
        if let Some(concrete) = sibling {
            if !expected.bind(&concrete, &sig.generic, &mut env) {
                return None;
            }
        }
    }
    let ty = target.resolve(&sig.generic, &env)?;
    let hint = format!("{callee}.{role}  ·  {}", ty.render());
    let mut candidates = Vec::new();
    for (token, (candidate, pos, source)) in sigs {
        if pos == 0 || !candidate.generic.is_empty() || candidate.ty != ty {
            continue;
        }
        let mut item = symbol(
            format!("{token}   ·   L{pos}   ·   {source}"),
            &token,
            &source,
            "Declared signature matches. Check the substituted draft before use.",
        );
        item.definition = Some(pos);
        candidates.push(item);
    }
    Some(Slot {
        hint,
        span,
        candidates,
    })
}
