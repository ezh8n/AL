//! The completion window is a source index. Type errors and scope remain the
//! compiler's responsibility. Build a local index only when opening the window.
use super::Item;
#[path = "composition_index.rs"]
pub(super) mod composition_index;

const NODES: &str = include_str!("../../examples/functions/nodes.ez");
const CAPTURES: &str = include_str!("../../examples/functions/captures.ez");
const OUTCOMES: &str = include_str!("../../examples/functions/outcomes.ez");
const RANGE_BODY: &str = include_str!("../../examples/bodies/range.ez");
const ENERGY: &str = include_str!("../../examples/bodies/energy.ez");
const DAG: &str = include_str!("../../examples/m15/critical_path.ez");
const TREE: &str = include_str!("../../examples/m15/subtrees.ez");
const INTERVAL: &str = include_str!("../../examples/m15/adjacent_merge.ez");
const SUBSETS: &str = include_str!("../../examples/m15/assignment.ez");
const TRAITS: &str = include_str!("../../examples/functions/traits.ez");
const CHOICES: &str = include_str!("../../examples/functions/commands.ez");
const COMPOSITION: &str = include_str!("../../examples/functions/composition.ez");
const MATRIX: &str = include_str!("../../examples/m9/matrix.ez");
const SEQUENCES: &str = include_str!("../../examples/m10/sequences.ez");
const MAZE: &str = include_str!("../../solutions/extra/2178/traversal.ez");
const AFFINE: &str = include_str!("../../solutions/extra/13925/aggregation.ez");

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
        ("struct","struct Entry<T>","struct Entry<T>:\n    value: T\nprint Entry(7).value"),
        ("Box","Box<T> · recursive owner",NODES),
        ("Fixed","Fixed<T,N> · fixed length, Fixed[int,4]()",MATRIX),
        ("const","const N: int · generic dimension",MATRIX),
        ("trait","trait Combine<T> · static method signatures",TRAITS),
        ("impl","impl Combine<int> · method bindings",TRAITS),
        ("::","T::combine(a,b) · trait method",TRAITS),
        ("enum","enum Command<T> · Put(int,T) · Add(T) · Reset",CHOICES),
        ("match","match command · bind enum fields",CHOICES),
        ("partial","partial(multiply,2) · bind leading arguments",COMPOSITION),
        (">>","add >> square · static composition",COMPOSITION),
        ("|>","x |> fun · pipeline",COMPOSITION),
        ("=>","x => x*x · typed lambda",COMPOSITION),
        ("collect","collect(term for x in a where test) · Vector",SEQUENCES),
        ("distinct","distinct(term for x in a) · Set",SEQUENCES),
        ("unbox","unbox(box) · check empty first",NODES),
        ("swap_boxes","swap_boxes(left, right) · distinct writable owners",NODES),
        ("lambda","lambda[bias: int](x: int) -> int: x+bias · capture by value",CAPTURES),
        ("Optional","Optional<T> · Some(value) or None[T]()",OUTCOMES),
        ("Result","Result<T,E> · Ok[T,E](value) or Err[T,E](error)",OUTCOMES),
        ("unwrap","unwrap(value) · Some or Ok",OUTCOMES),
        ("unwrap_or","unwrap_or(value, fallback) · evaluates both",OUTCOMES),
        ("unwrap_err","unwrap_err(value) · Err",OUTCOMES),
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
        ("operation","operation credit(l, r, x) · bound range update",RANGE_BODY),
        ("forall","forall i in l..<r · cell update",ENERGY),
        ("dp","dp finish[v: n via dag(src,dst)] · dependency order",DAG),
        ("dag","dag(src,dst) · critical path",DAG),
        ("tree","tree(child,parent) · subtree sizes",TREE),
        ("interval","interval(n) · adjacent merge",INTERVAL),
        ("subsets","subsets · minimum assignment cost",SUBSETS),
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
        ("Recursive Box · linked nodes", NODES),
        ("Lambda captures · scalar and vector", CAPTURES),
        (
            "Composition · partial · lambda · add >> double >> square · |> pipeline",
            COMPOSITION,
        ),
        ("Trait and impl · generic reducer · T::combine", TRAITS),
        ("Enum and match · generic commands and payloads", CHOICES),
        ("Fixed matrix · const dimensions · method calls", MATRIX),
        (
            "Sequence · collect, distinct and index/value pairs",
            SEQUENCES,
        ),
        (
            "Aggregation · custom nodes · maximum subarray",
            include_str!("../../solutions/extra/16993/aggregation.ez"),
        ),
        ("Aggregation · lazy tree · affine actions", AFFINE),
        ("Traversal · flood · maze transitions and goal", MAZE),
        (
            "Traversal · weighted · graph and frontier",
            include_str!("../../solutions/extra/1753/traversal.ez"),
        ),
        (
            "Generic fold · callback and scalar accumulator",
            include_str!("../../examples/functions/fold.ez"),
        ),
        (
            "Numeric widths · i128 and nested keys",
            include_str!("../../examples/m9/widths.ez"),
        ),
        ("Optional and Result · checked lookup", OUTCOMES),
        ("Operation body · range add and sum", RANGE_BODY),
        ("Operation body · Direct sum of squares", ENERGY),
        ("DP · DAG critical path", DAG),
        ("DP · tree sizes in topological order", TREE),
        ("DP · interval merge", INTERVAL),
        ("DP · subsets assignment", SUBSETS),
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
    composition_index::local(text)
}

#[cfg(test)]
mod tests {
    use super::*;
    fn at<'a>(items: &'a [Item], symbol: &str, line: usize) -> &'a Item {
        items
            .iter()
            .find(|i| i.symbol == symbol && i.definition == Some(line))
            .unwrap_or_else(|| panic!("missing {symbol} on L{line}"))
    }

    #[test]
    fn trait_signatures_and_implementation_targets_have_separate_jumps() {
        let src = "\
trait Order<T>:
    fn less(a: T, b: T) -> bool
impl Order<int>:
    less = below  # actual target is declared below
fn below(x: int, y: int) -> bool:
    return x < y
fn choose<T: Order>(a: T, b: T) -> T:
    return when(T::less(a,b),a,b)";
        let entries = local(src);
        assert!(at(&entries, "Order", 1).label.contains("trait Order<T>"));
        assert!(at(&entries, "Order", 3).label.contains("impl Order<int>"));
        let method = at(&entries, "less", 2);
        assert!(method.label.contains("Order::less"));
        assert!(method.source.contains("fn less(a: T, b: T) -> bool"));
        let binding = at(&entries, "less", 4);
        assert!(binding.label.contains("Order<int>"));
        assert_eq!(binding.source, "less = below");
        assert!(binding.notes.contains("L5  fn below"));
        assert!(at(&entries, "choose", 7).source.contains("<T: Order>"));
        let mut text = String::from("# 한글\nT::le");
        let end = text.len();
        let pos = super::super::insert(&mut text, end, method);
        assert_eq!(text, "# 한글\nT::less");
        assert_eq!(pos, (2, text.len()));
    }

    #[test]
    fn generic_parameters_ignore_nested_commas_and_arrows() {
        let entries = local(
            "fn update<K,V,const N: int>(m: Map<K,Vector<Pair<K,V>>>, transform: fn(K,V) -> V, tail: Fixed<int,4>) -> V:\n    return tail[0]",
        );
        for symbol in ["K", "V", "N", "m", "transform", "tail"] {
            at(&entries, symbol, 1);
        }
        assert_eq!(entries.len(), 7);
        let matrix = local(MATRIX);
        for symbol in ["Matrix", "T", "R", "C"] {
            at(&matrix, symbol, 1);
        }
        assert!(at(&matrix, "data", 2)
            .source
            .contains("Fixed<Fixed<T,C>,R>"));
        assert!(local("fn in_progress<T>(t: T, f: fn(T,T) -> T, draft: ")
            .iter()
            .any(|i| i.symbol == "draft"));
    }

    #[test]
    fn enum_constructors_and_match_bindings_do_not_replace_each_other() {
        let source = "enum Event<T>:\n    Put(T,int)\n    Reset\nmatch v:\n    Put(value,pos):\n        print value\n    Reset:\n        print 0";
        let entries = local(source);
        assert!(at(&entries, "Put", 2).label.contains("Event::Put"));
        assert_eq!(at(&entries, "Reset", 3).source, "Reset");
        for name in ["value", "pos"] {
            at(&entries, name, 5);
        }
        assert_eq!(entries.iter().filter(|x| x.symbol == "Put").count(), 1);
        assert!(!entries.iter().any(|x| x.symbol == "match"));
    }

    #[test]
    fn composition_points_to_both_the_binding_and_its_stages() {
        let src =
            format!("{COMPOSITION}\nanswer = 2 |> score\n# skipped = 1\ns = \"#\" # no fake = 1\n");
        let entries = local(&src);
        let chain = at(&entries, "score", 14);
        assert!(chain.label.contains("add >> double >> square"));
        for name in ["add:", "double:", "square:"] {
            assert!(chain.notes.contains(name), "{}", chain.notes);
        }
        assert!(at(&entries, "double", 12).notes.contains("fn multiply"));
        assert!(at(&entries, "square", 13).label.contains("lambda"));
        assert!(entries
            .iter()
            .any(|i| i.symbol == "answer" && i.label.contains("pipeline")));
        assert!(!entries
            .iter()
            .any(|i| matches!(i.symbol.as_str(), "skipped" | "fake")));
        assert_eq!(
            entries.iter().find(|i| i.symbol == "s").unwrap().source,
            "s = \"#\""
        );
        assert_eq!(
            local(&(0..1200).map(|i| format!("x{i} = 1\n")).collect::<String>()).len(),
            1024
        );
    }

    #[test]
    fn callback_roles_are_linked_to_actual_definitions_from_source_signatures() {
        for (text, role, target, other) in [
            (MAZE, "flood.step", "next_cell", "goal  →  finish"),
            (AFFINE, "range_apply.compose", "compose", "apply  →  apply"),
            ("fn next(x: int) -> int:\n    return x+1\nfn pair(g: fn(int) -> int, x: int) -> int:\n    return g(g(x))\nprint pair(next,2)", "pair.g", "next", "g  →  next")
        ] {
            let entries = local(text);
            let row = entries.iter().find(|i| i.label.contains(role)).unwrap();
            assert_eq!(row.symbol, target);
            let original = text.lines().nth(row.definition.unwrap() - 1).unwrap();
            assert_eq!(row.source, original);
            assert!(row.notes.contains(other), "{}", row.notes);
        }
        assert!(!local("answer = flood(s,m,d,k,f,g,h,i)")
            .iter()
            .any(|i| i.label.contains("Stage")));
    }

    #[test]
    fn operator_completion_and_bundled_modules_use_the_real_import_path() {
        let items = super::super::items();
        for name in [
            "trait", "impl", "::", "enum", "match", "partial", ">>", "|>", "=>", "Fixed",
            "collect", "distinct",
        ] {
            let item = items
                .iter()
                .find(|i| i.symbol == name && i.module.is_none())
                .unwrap();
            let mut text = String::from("# 조합\n");
            let at = text.len();
            super::super::insert(&mut text, at, item);
            assert_eq!(text, format!("# 조합\n{name}"));
        }
        for (module, name) in [("ez.aggregation", "lazy_tree"), ("ez.traversal", "search")] {
            let item = items
                .iter()
                .find(|i| i.module == Some(module) && i.symbol == name)
                .unwrap();
            assert!(item.source.starts_with(&format!("fn {name}<")));
            let mut text = String::from(&name[..2]);
            for _ in 0..2 {
                let at = text.len();
                super::super::insert(&mut text, at, item);
            }
            assert_eq!(text, format!("import {module}\n{name}"));
        }
        for &(module, source) in super::super::SOURCES {
            if !module.starts_with("ez.") {
                continue;
            }
            for sig in source.lines().filter_map(|line| line.strip_prefix("fn ")) {
                let name = identifier(sig).unwrap();
                assert_eq!(
                    items
                        .iter()
                        .any(|i| i.module == Some(module) && i.symbol == name),
                    !name.starts_with('_'),
                    "{module}.{name}"
                );
            }
        }
    }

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
            "Box",
            "unbox",
            "swap_boxes",
            "lambda",
            "operation",
            "forall",
            "dp",
            "dag",
            "tree",
            "interval",
            "subsets",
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
    fn operation_and_dp_names_jump_to_bound_declarations() {
        for (src, name, line) in [
            (RANGE_BODY, "credit", 3),
            (RANGE_BODY, "x", 3),
            (RANGE_BODY, "i", 4),
            (RANGE_BODY, "subtotal", 6),
            (DAG, "finish", 7),
            (TREE, "size", 4),
            (INTERVAL, "r", 8),
            (SUBSETS, "mask", 4),
            (CAPTURES, "lookup", 9),
        ] {
            let entries = local(src);
            let item = entries.iter().find(|x| x.symbol == name).unwrap();
            assert_eq!(item.definition, Some(line), "{name}");
            let mut input = format!("# 한글\n{}", &name[..1]);
            let at = input.len();
            let (row, end) = super::super::insert(&mut input, at, item);
            assert_eq!(input, format!("# 한글\n{name}"));
            assert_eq!((row, end), (2, input.len()));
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
                } else if identifier(&item.symbol).is_none() {
                    "operator"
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
