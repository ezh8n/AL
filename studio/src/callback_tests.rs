use super::*;

#[test]
fn lexical_role_navigation_only_links_to_local_declarations() {
    let symbols = Roles::new(MAZE);
    let roles = symbols.at(&MAZE[MAZE.rfind("flood(").unwrap()..]);
    assert_eq!(roles.len(), 5);
    assert_eq!(roles[0].2, None);
    assert_eq!(roles[2].0, "step → next_cell");
    assert!(MAZE
        .lines()
        .nth(roles[2].2.unwrap() - 1)
        .unwrap()
        .starts_with("fn next_cell("));
    assert!(symbols.at("flood(a,b)").is_empty());
}

const MAZE: &str = include_str!("../../solutions/extra/2178/traversal.ez");
const ACTION: &str = include_str!("../../solutions/extra/13925/aggregation.ez");
const FOLD: &str = include_str!("../../examples/functions/fold.ez");
const MINI:&str="fn transform(v: int, op: fn(int) -> int) -> int:\n    return op(v)\nfn twice(x: int) -> int:\n    return x+x\nfn is_even(x: int) -> bool:\n    return x%2 == 0\nprint transform(7, tw)\n";

fn names(slot: &Slot) -> Vec<&str> {
    slot.candidates.iter().map(|i| i.symbol.as_str()).collect()
}

#[test]
fn rendered_shortcut_and_enter_replace_the_full_identifier() {
    use egui::{Event, RawInput};
    let ctx = egui::Context::default();
    let mut text = MAZE.to_owned();
    let at = text.rfind("valid").unwrap();
    let mut b = Browser {
        cursor: at + 1,
        ..Default::default()
    };
    let mut frame = |key, modifiers| {
        let event = Event::Key {
            key,
            physical_key: Some(key),
            pressed: true,
            repeat: false,
            modifiers,
        };
        let mut action = None;
        let _ = ctx.run(
            RawInput {
                modifiers,
                events: vec![event],
                ..Default::default()
            },
            |ctx| {
                egui::CentralPanel::default().show(ctx, |ui| b.button(ui, &text));
                action = b.show(ctx, &mut text);
            },
        );
        (action, b.open, b.selected, b.signatures)
    };
    assert_eq!(frame(Key::Space, Modifiers::CTRL), (None, true, 0, true));
    assert_eq!(
        frame(Key::ArrowDown, Modifiers::NONE),
        (None, true, 1, true)
    );
    assert_eq!(frame(Key::ArrowUp, Modifiers::NONE), (None, true, 0, true));
    let (action, open, _, _) = frame(Key::Enter, Modifiers::NONE);
    assert!(!open);
    assert_eq!(action.unwrap().1, Some(at + "finish".len()));
    assert_eq!(text, MAZE.replace(",valid,finish)", ",finish,finish)"));
}

#[test]
fn local_functions_generic_siblings_and_imported_roles() {
    for (src, target, expected, choices) in [
        (
            MAZE,
            "next_cell",
            "flood.step  ·  fn(Maze, int, int) -> int",
            vec!["next_cell"],
        ),
        (
            MAZE,
            "valid",
            "flood.allow  ·  fn(Maze, int) -> bool",
            vec!["finish", "valid"],
        ),
        (
            ACTION,
            "compose",
            "range_apply.compose  ·  fn(Action, Action) -> Action",
            vec!["compose"],
        ),
        (
            ACTION,
            "merge",
            "range_apply.merge  ·  fn(int, int) -> int",
            vec!["merge"],
        ),
        (
            FOLD,
            "plus",
            "reduce.step  ·  fn(int, int) -> int",
            vec!["plus"],
        ),
        (MINI, "tw", "transform.op  ·  fn(int) -> int", vec!["twice"]),
    ] {
        let start = src.rfind(target).unwrap();
        for pos in [start, start + 1, start + target.len()] {
            let slot =
                callbacks::find(src, pos).unwrap_or_else(|| panic!("missing {target} at {pos}"));
            assert_eq!(slot.hint, expected);
            assert_eq!(names(&slot), choices);
            assert_eq!(&src[slot.span], target);
        }
    }
}

#[test]
fn replacement_preserves_buffer_and_utf8_and_rejects_ambiguous_types() {
    let mut src = format!("# 한글\n{}", MINI);
    let at = src.rfind("tw)").unwrap() + 1;
    let slot = callbacks::find(&src, at).unwrap();
    assert!(replace_slot(&mut src, &slot, "is_even").is_none());
    let (_, caret) = replace_slot(&mut src, &slot, "twice").unwrap();
    assert!(src[..caret].ends_with("twice"));
    assert_eq!(&src[caret..], ")\n");
    let head="fn use<T>(f: fn(mut Vector<T>, Pair<T,bool>) -> void) -> void:\n    assert true\nfn put(v: mut Vector<i32>, x: Pair<i32,bool>) -> void:\n    v.push_back(x.first)\nfn peek(v: Vector<i32>, x: Pair<i32,bool>) -> void:\n    assert true\n";
    let s = format!("{head}use[i32](");
    let slot = callbacks::find(&s, s.len()).unwrap();
    assert_eq!(names(&slot), ["put"]);
    for tail in ["use(", "# use[i32](", "a = \"use[i32](", "obj.use[i32]("] {
        let s = format!("{head}{tail}");
        assert!(callbacks::find(&s, s.len()).is_none());
    }
    let overloaded = format!("{head}{head}use[i32](");
    assert!(callbacks::find(&overloaded, overloaded.len()).is_none());
    let conflict = MAZE.replace("fn finish(g: Maze, p: int)", "fn finish(g: Maze, p: i32)");
    assert!(callbacks::find(&conflict, conflict.rfind("next_cell").unwrap()).is_none());
    for i in 0..=src.len() + 1 {
        let _ = callbacks::find(&src, i);
    }
}

#[test]
fn callback_latency_10000_lines() {
    let text = format!(
        "{}{}",
        "# comments\n".repeat(10_000 - MAZE.lines().count()),
        MAZE
    );
    let at = text.rfind("next_cell").unwrap();
    let mut us = vec![];
    for _ in 0..21 {
        let start = std::time::Instant::now();
        let locals = completion::local(&text);
        let slot = callbacks::find(&text, at).unwrap();
        us.push(start.elapsed().as_micros());
        assert!(!locals.is_empty());
        assert_eq!(names(&slot), ["next_cell"]);
    }
    us.remove(0);
    us.sort();
    println!("Local index + signatures, 10,000 lines (comment padding), 20 samples after warm-up, median {} us, p95 {} us", (us[9]+us[10])/2,us[18]);
}

#[test]
#[ignore = "set EZ_M5_EZC for a real ezc check with a disposable workspace"]
fn native_callback_draft() {
    use std::{
        fs, thread,
        time::{Duration, Instant, SystemTime, UNIX_EPOCH},
    };
    let path = std::env::temp_dir().join(format!(
        "ez-callback-{}-{}",
        std::process::id(),
        SystemTime::now()
            .duration_since(UNIX_EPOCH)
            .unwrap()
            .as_nanos()
    ));
    fs::create_dir(&path).unwrap();
    let mut ws = Workspace::open(&path).unwrap();
    ws.create("draft.ez", MINI.into()).unwrap();
    let ctx = egui::Context::default();
    let cfg = Settings {
        compiler: std::env::var("EZ_M5_EZC").unwrap(),
        ..Default::default()
    };
    for (suffix, accepted) in [("", true), ("print true+1\n", false)] {
        let draft = format!("{MINI}{suffix}");
        ws.active_mut().unwrap().text = draft.clone();
        let mut b = Browser {
            open: true,
            slot: callbacks::find(&draft, draft.rfind("tw)").unwrap()),
            check: Some(Check {
                token: "twice".into(),
                running: None,
                message: None,
            }),
            ..Default::default()
        };
        let now = Instant::now();
        loop {
            b.poll(&ctx, &ws, &cfg, 8);
            if let Some(msg) = &b.check.as_ref().unwrap().message {
                assert_eq!(msg.starts_with("ezc check accepted"), accepted, "{msg}");
                if !accepted {
                    assert!(msg.starts_with("CE"), "{msg}");
                }
                break;
            }
            assert!(now.elapsed() < Duration::from_secs(40));
            thread::sleep(Duration::from_millis(10));
        }
        assert_eq!(ws.active().unwrap().text, draft);
        assert!(!path.join("draft.ez").exists());
    }
    fs::remove_dir(path).unwrap();
}
