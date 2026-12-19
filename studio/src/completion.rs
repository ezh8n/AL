//! The completion window is a source index. Type errors and scope remain the
//! compiler's responsibility. Build a local index only when opening the window.
use super::Item;
use std::collections::BTreeSet;

fn symbol(label: String, token: &str, source: &str, notes: &str) -> Item {
    Item {
        label,
        symbol: token.to_owned(),
        source: source.to_owned(),
        module: None,
        notes: notes.to_owned(),
        definition: None,
    }
}

pub(super) fn language() -> Vec<Item> {
    let mut items = Vec::new();
    for &(name,signature,code) in &[
        ("fn","fn identity<T>(x: T) -> T","fn identity<T>(x: T) -> T:\n    return x\nprint identity(7), identity[bool](false)"),
        ("struct","struct Box<T>","struct Box<T>:\n    value: T\nprint Box(7).value"),
        ("Vector","Vector<T>","rows: Vector<Vector<int>>\npush_back(rows,Vector[int]())\npush_back(rows[0],42)\nprint rows[0][0]"),
        ("Array","Array<T>(size, value)","a = Array[int](5,0)\nprint len(a)"),
        ("Pair","Pair<A,B>","p = Pair(3,true)\nprint p.first,p.second"),
        ("Tuple","Tuple<A,B,C>","p = Tuple(3,true,8)\nprint p._2"),
        ("Slice","Slice<T> · read-only","fn head(a: Slice<int>) -> int:\n    return a[0]\nv = Vector[int](3,7)\nprint head(slice(v,1,3))"),
        ("Map","Map<K,V>","m: Map<int,Vector<int>>\nput(m,7,Vector[int]())\npush_back(m[7],42)\nprint m[7][0]"),
        ("Set","Set<T>","s: Set<Pair<int,int>>\ninsert(s,Pair(3,4))\nprint contains(s,Pair(3,4))"),
        ("Multiset","Multiset<T>","s: Multiset<int>\ninsert(s,7)\nprint count(s,7)"),
        ("HashMap","HashMap<K,V>","m: HashMap<string,int>\nput(m,\"key\",9)\nprint m[\"key\"]"),
        ("HashSet","HashSet<T>","s: HashSet<int>\ninsert(s,5)\nprint contains(s,5)"),
        ("Bitset","Bitset(n)","s = Bitset(10)\ns[1] = true\nprint count(s)"),
        ("Deque","Deque<T>","q: Deque<int>\npush_front(q,2)\nprint back(q)"),
        ("Queue","Queue<T>","q: Queue<int>\npush(q,7)\nprint front(q)"),
        ("Stack","Stack<T>","s: Stack<int>\npush(s,4)\nprint top(s)"),
        ("PriorityQueue","PriorityQueue<T> · max first","p: PriorityQueue<int>\npush(p,2)\npush(p,5)\nprint top(p)"),
        ("clone","clone(container)","a = Vector[int](2,4)\nb = clone(a)\nb[0] = 5\nprint a[0], b[0]"),
        ("push_back","push_back(vector, value)","v: Vector<int>\npush_back(v,3)\nprint v[0]"),
        ("put","put(map, key, value)","m: Map<int,int>\nput(m,1,42)\nprint m[1]"),
        ("keys","keys(map_or_set)","s: Set<int>\ninsert(s,5)\nprint keys(s)[0]"),
        ("insert","insert(set, value)","s: Set<int>\ninsert(s,2)\nprint contains(s,2)"),
        ("erase","erase(container, key)","s: Set<int>\ninsert(s,2)\nerase(s,2)\nprint empty(s)"),
        ("contains","contains(container, key)","s: Set<int>\nprint contains(s,5)"),
        ("when","when(condition, yes, no)","read n: int\nprint when(n==0,0,42/n)"),
        ("sum","sum(term for x in range where condition)","print sum(i*i for i in 0..<6 where i>1)"),
        ("product","product(term for x in range)","print product(i for i in 1..=5)"),
        ("count","count(x in range where condition)","print count(i in 1..=8 where i%2==0)"),
        ("any","any(x in range where condition)","print any(i in 1..=4 where i==3)"),
        ("all","all(x in range where condition)","print all(i in 1..=4 where 0<i<5)"),
        ("min","min(term for x in range)","print min(i*i for i in 2..=5)"),
        ("max","max(term for x in range)","print max(i*i for i in 2..=5)"),
        ("slice","slice(array, start, end)","a: int[5] = 2\nprint sum(x for x in slice(a,1,4))"),
        ("strategy","strategy auto · prefix · reference",crate::strategy::EXAMPLE),
        ("algorithm","algorithm RangeSum · state · cost · verify",crate::strategy::RANGE_EXAMPLE),
        ("collection","collection data = RangeSum(a) using auto",crate::strategy::RANGE_EXAMPLE),
        ("with","with location = value","visited: int[3] = 0\nwith visited[2] = 1:\n    print visited[2]\nprint visited[2]"),
        ("rollback","with rollback(dsu)","d: dsu[3]\nwith rollback(d):\n    unite(d,0,1)\n    print same(d,0,1)\nprint same(d,0,1)"),
    ] {
        items.push(symbol(format!("Language    {signature}"),name,code,"Built in · no import"));
    }
    for t in [
        "int", "bool", "string", "i8", "i16", "i32", "i64", "i128", "u8", "u16", "u32", "u64",
        "u128", "f32", "f64", "char",
    ] {
        let example = match t {
            "int" => "x: int = 7".to_owned(),
            "bool" => "x: bool = true".to_owned(),
            "string" => "x: string = \"hello\"".to_owned(),
            _ => format!("x: {t} = {t}(7)"),
        };
        items.push(symbol(
            format!("Type    {t}"),
            t,
            &example,
            "Scalar declaration",
        ));
    }
    for (title, source) in [
        (
            "Nested records & inference",
            include_str!("../../examples/m9/generics.ez"),
        ),
        (
            "Nested containers & loans",
            include_str!("../../examples/m9/containers.ez"),
        ),
        (
            "State restoration & rollback",
            include_str!("../../examples/m11/search.ez"),
        ),
        (
            "RangeSum · Direct and TwoFenwick",
            crate::strategy::RANGE_EXAMPLE,
        ),
    ] {
        items.push(symbol(
            format!("Example    {title}"),
            "",
            source,
            "Open in an empty ez buffer",
        ));
    }
    items
}

fn identifier(s: &str) -> Option<&str> {
    let token = s
        .trim_start()
        .split(|c: char| !c.is_ascii_alphanumeric() && c != '_')
        .next()?;
    token
        .starts_with(|c: char| c.is_ascii_alphabetic() || c == '_')
        .then_some(token)
}

pub(super) fn local(text: &str) -> Vec<Item> {
    let mut result = Vec::new();
    let mut seen = BTreeSet::new();
    for (i, raw) in text.lines().enumerate() {
        if result.len() >= 1024 {
            break;
        }
        let line = raw.trim();
        if line.is_empty() || line.starts_with('#') || line.len() > 1024 {
            continue;
        }
        let mut add = |name: &str, kind: &str| {
            if let Some(token) = identifier(name) {
                if seen.insert(token.to_owned()) {
                    let heading = if kind == "fn" || kind == "struct" {
                        line
                    } else {
                        token
                    };
                    let mut item = symbol(
                        format!("Local    {heading}  ·  L{}", i + 1),
                        token,
                        line,
                        "Active file · source declaration, scope checked on compile",
                    );
                    item.definition = Some(i + 1);
                    result.push(item);
                }
            }
        };
        let line = line.strip_prefix("extern cpp ").unwrap_or(line);
        if let Some(rest) = line.strip_prefix("fn ") {
            add(rest, "fn");
            if let Some((_, params)) = rest.split_once('(') {
                for param in params.split(')').next().unwrap_or_default().split(',') {
                    if let Some((name, _)) = param.split_once(':') {
                        add(name, "parameter");
                    }
                }
            }
        } else if let Some(rest) = line.strip_prefix("struct ") {
            add(rest, "struct");
        } else if let Some(rest) = line.strip_prefix("algorithm ") {
            add(rest, "algorithm");
        } else if let Some(rest) = line.strip_prefix("collection ") {
            add(rest, "collection");
        } else if let Some(rest) = line.strip_prefix("strategy ") {
            if rest.contains(" for ") {
                add(rest, "strategy");
            }
        } else if let Some(rest) = line.strip_prefix("read ") {
            for name in rest.split(':').next().unwrap_or_default().split(',') {
                add(name, "read");
            }
        } else if let Some(rest) = line
            .strip_prefix("for ")
            .or_else(|| line.strip_prefix("domain "))
        {
            add(rest, "local");
        } else if let Some(token) = identifier(line) {
            let rest = line[token.len()..].trim_start();
            if rest.starts_with(':') || rest.starts_with('=') && !rest.starts_with("==") {
                add(token, "local");
            }
        }
    }
    result
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn local_types_signatures_and_fields_share_the_active_index() {
        let entries=local("struct Node<T>:\n    cost: T\nfn solve<K,V>(m: Map<K,V>, target: K) -> bool:\n    return true\nread a,b: int\n# fake: int = 1");
        for name in ["Node", "cost", "solve", "m", "target", "a", "b"] {
            assert!(entries.iter().any(|i| i.symbol == name), "{name}");
        }
        assert!(!entries.iter().any(|i| i.symbol == "fake"));
        let mut text = String::from("# 한글\nnode.co");
        let at = text.len();
        let cost = entries.iter().find(|i| i.symbol == "cost").unwrap();
        super::super::insert(&mut text, at, cost);
        assert_eq!(text, "# 한글\nnode.cost");
    }
    #[test]
    fn builtin_completion_does_not_add_imports() {
        let entries = language();
        for token in [
            "Vector",
            "Map",
            "i128",
            "count",
            "with",
            "rollback",
            "strategy",
            "algorithm",
            "collection",
        ] {
            let item = entries.iter().find(|v| v.symbol == token).unwrap();
            let mut text = token[..2].to_owned();
            super::super::insert(&mut text, 2, item);
            assert_eq!(text, token);
        }
    }

    #[test]
    fn range_example_exposes_algorithm_instance_and_named_strategy() {
        let index = local(crate::strategy::RANGE_EXAMPLE);
        for (name, line) in [("RangeSum", 1), ("data", 15), ("Fast", 10)] {
            assert!(index
                .iter()
                .any(|item| item.symbol == name && item.definition == Some(line)));
        }
    }

    #[test]
    #[ignore = "set EZ_M5_EZC to the current native compiler"]
    fn native_language_examples() {
        use std::{
            env, fs,
            process::Command,
            time::{SystemTime, UNIX_EPOCH},
        };
        let compiler = env::var("EZ_M5_EZC").unwrap();
        let stamp = SystemTime::now()
            .duration_since(UNIX_EPOCH)
            .unwrap()
            .as_nanos();
        let dir =
            env::temp_dir().join(format!("ez studio examples {}-{stamp}", std::process::id()));
        fs::create_dir(&dir).unwrap();
        let mut failures = Vec::new();
        let items = language();
        // Keep declarations and imports in independent translation units.
        // Give each unit its own name so an OS or compiler failure is reproducible.
        for (index, item) in items.iter().enumerate() {
            let file = dir.join(format!(
                "{:02}-{}.ez",
                index + 1,
                if item.symbol.is_empty() {
                    "example"
                } else {
                    &item.symbol
                }
            ));
            fs::write(&file, &item.source).unwrap();
            let mut command = Command::new(&compiler);
            #[cfg(windows)]
            {
                use std::os::windows::process::CommandExt;
                // The Studio test binary uses the Windows GUI subsystem. Match
                // Studio's worker so each invocation avoids creating a console.
                command.creation_flags(windows_sys::Win32::System::Threading::CREATE_NO_WINDOW);
            }
            let result = command.arg("check").arg(&file).output();
            match result {
                Ok(output) if output.status.success() => {}
                Ok(output) => failures.push(format!(
                    "{} ({}) · {} · status {:?} · stdout {:?} · stderr {:?}",
                    item.label,
                    file.display(),
                    output.status,
                    output.status.code(),
                    String::from_utf8_lossy(&output.stdout),
                    String::from_utf8_lossy(&output.stderr)
                )),
                Err(error) => failures.push(format!(
                    "{} ({}) · unable to launch ezc · {error}",
                    item.label,
                    file.display()
                )),
            }
            fs::remove_file(file).unwrap();
        }
        fs::remove_dir(dir).unwrap();
        assert!(failures.is_empty(), "{}", failures.join("\n"));
        eprintln!("{} language examples checked", items.len());
    }
}
