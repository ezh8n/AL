use super::*;
use egui::{Event, Modifiers, PointerButton, Pos2, RawInput, Rect, Shape};
use serde_json::{json, Value};

fn fixture() -> Value {
    json!({
        "version":1, "time":"UNKNOWN", "extra_space":"UNKNOWN", "default_int":"i64",
        "scope":"Whole-program time includes input", "fused_loops":0, "dp":[], "aggregates":[],
        "input_widths":[{"field":"size","storage":"i32","arithmetic":"i64"}],
        "diagnostics":[{"line":20,"reason":"repeated membership scan"}],
        "algorithms":[{
            "requested":"auto","state":"a","update":"add","query":"sum","reference":"Direct",
            "name":"RangeSum","instance":"data","line":15,"selected":"TwoFenwick",
            "reason":"range addition and sum", "evidence":"CHECKED_CONSTRUCTION",
            "candidates":[
                {"name":"PrefixSum","build":"O(N)","update":"-","query":"O(1)","space":"O(N)",
                 "eligible":false,"reason":"requires immutable sums"},
                {"name":"TwoFenwick","build":"O(N)","update":"O(log N)","query":"O(log N)","space":"O(N)",
                 "eligible":true,"reason":"two moments"},
                {"name":"Direct","build":"O(N)","update":"O(N)","query":"O(N)","space":"O(N)",
                 "eligible":true,"reason":"element-wise"}
            ]
        }],
        "costs":[{"line":5,"instance":"data","metric":"update","declared":"O(log N)","derived":"O(log N)",
                 "status":"PROVEN_WITHIN_BOUND","reason":"logarithmic update"}]
    })
}
fn decode(v: &Value) -> io::Result<Explanation> {
    Explanation::decode(&serde_json::to_vec(v).unwrap())
}

#[test]
fn graph_tracks_call_context_costs_and_source_ownership() {
    let mut src = fixture();
    let text = "fn twice(v: int) -> int:\n    return v+v\nprint twice(3)\n";
    let invocation = json!({"caller":"<main>","callee":"twice","line":3,"column":7,"recursive_edge":false,
                          "per_invocation":{"worst":"O(1)","extra_space":"UNKNOWN"}});
    src["composition"] = json!({"calls":[invocation,invocation,
        {"caller":"twice","callee":"twice","line":2,"column":12,"recursive_edge":true,"per_invocation":null}],
        "truncated":true,"inlined":[{"callee":"twice","line":3,"column":7,"reason":"single-use"}]});
    let mut pair = comparison();
    pair.selected.analysis = decode(&src).unwrap();
    pair.bind_source(std::path::Path::new("sample.ez"), text.into());
    assert!(pair.allows_jump("sample.ez", text, 3));
    assert!(!pair.allows_jump("other.ez", text, 3));
    assert!(!pair.allows_jump("sample.ez", "changed", 3));
    assert!(!pair.allows_jump("sample.ez", text, 4));
    for (pointer, value) in [
        ("/composition/calls/0/column", json!(0)),
        ("/composition/calls/0/caller", json!(" ")),
        ("/composition/calls/0/per_invocation", Value::Null),
        ("/composition/calls/2/recursive_edge", json!(false)),
        ("/composition/inlined/0/line", json!(0)),
    ] {
        let mut bad = src.clone();
        *bad.pointer_mut(pointer).unwrap() = value;
        assert!(decode(&bad).is_err(), "{pointer}");
    }
    for width in [660., 1110.] {
        let ctx = egui::Context::default();
        let (labels, _) = render(&ctx, &pair, width, vec![]);
        for label in [
            "Composition graph",
            "3 call sites",
            "Partial graph",
            "extra space UNKNOWN",
            "Inlined twice",
            "print twice(3)",
        ] {
            assert!(
                labels.iter().any(|(s, _)| s.contains(label)),
                "missing {label}: {labels:?}"
            );
        }
        let click = |pos, pressed| {
            vec![
                Event::PointerMoved(pos),
                Event::PointerButton {
                    pos,
                    button: PointerButton::Primary,
                    pressed,
                    modifiers: Modifiers::NONE,
                },
            ]
        };
        for (line, label) in [(1, "Definition L1"), (3, "Go to call L3")] {
            let pos = labels.iter().find(|(s, _)| s == label).unwrap().1;
            render(&ctx, &pair, width, click(pos, true));
            assert_eq!(render(&ctx, &pair, width, click(pos, false)).1, Some(line));
        }
        let pos = labels.iter().find(|(s, _)| s == "twice · L3").unwrap().1;
        render(&ctx, &pair, width, click(pos, true));
        render(&ctx, &pair, width, click(pos, false));
        let (new_labels, _) = render(&ctx, &pair, width, vec![]);
        assert!(new_labels.iter().any(|(s, _)| s == "<main> · L3"));
    }
    src["composition"]["calls"] = json!([{"caller":"_$special$2","callee":"twice","line":3,"column":7,"recursive_edge":true,"per_invocation":null}]);
    src["composition"]["inlined"] = json!([]);
    pair.selected.analysis = decode(&src).unwrap();
    pair.bind_source(
        std::path::Path::new("sample.ez"),
        format!("import ez.graph\n{text}"),
    );
    let (labels, _) = render(&egui::Context::default(), &pair, 850., vec![]);
    assert!(labels.iter().any(|(s, _)| s == "Call source unresolved"));
}

#[test]
#[ignore = "set EZ_M5_EZC to a compiler with composition plan metadata"]
fn native_composition_graph() {
    let bin = std::env::var("EZ_M5_EZC").unwrap();
    let samples = std::path::Path::new(env!("CARGO_MANIFEST_DIR")).join("../examples/functions");
    for opt in [false, true] {
        let source = samples.join("adapters.ez");
        let mut cmd = std::process::Command::new(&bin);
        cmd.arg("plan").arg(&source).arg("--json");
        if opt {
            cmd.arg("--opt");
        }
        let report = cmd.output().unwrap();
        assert!(report.status.success());
        let mut pair = comparison();
        pair.selected.analysis = Explanation::decode(&report.stdout).unwrap();
        pair.bind_source(&source, std::fs::read_to_string(&source).unwrap());
        let (labels, _) = render(&egui::Context::default(), &pair, 900., vec![]);
        for target in [
            "Composition graph",
            "Go to call L19",
            "total += steps(next(i))",
        ] {
            assert!(labels.iter().any(|(s, _)| s.contains(target)), "{labels:?}");
        }
        assert_eq!(labels.iter().any(|(s, _)| s.starts_with("Inlined ")), opt);
    }
}
fn executed() -> Value {
    json!({"verdict":"AC",
        "reference":{"status":"OK","strategy":"Direct","stdout":"20\n","wall_us":1450,"peak_bytes":1048576},
        "selected":{"status":"OK","strategy":"TwoFenwick","stdout":"20\n","wall_us":250,"peak_bytes":0}})
}

#[test]
fn rejects_invalid_locations_unavailable_choices_and_duplicate_candidates() {
    let source = fixture();
    assert!(decode(&source).is_ok());
    for (path, value) in [
        ("/algorithms/0/line", json!(0)),
        ("/algorithms/0/selected", json!("PrefixSum")),
        ("/algorithms/0/selected", json!("missing")),
        ("/algorithms/0/candidates/1/name", json!("Direct")),
        ("/algorithms/0/candidates/0/reason", json!("")),
        ("/algorithms/0/evidence", json!("")),
        ("/input_widths/0/arithmetic", json!("")),
        ("/diagnostics/0/line", json!(0)),
        ("/costs/0/line", json!(-1)),
        ("/costs/0/status", json!("PROBABLY")),
    ] {
        let mut bad = source.clone();
        *bad.pointer_mut(path).unwrap() = value;
        assert!(decode(&bad).is_err(), "{path}");
    }
    for status in [
        "PROVEN_WITHIN_BOUND",
        "PROVEN_VIOLATION",
        "UPPER_BOUND_TOO_LOOSE",
        "RUNTIME_MEASURED",
        "UNKNOWN",
    ] {
        let mut accepted = source.clone();
        accepted["costs"][0]["status"] = json!(status);
        assert_eq!(decode(&accepted).unwrap().costs[0].status, status);
    }
}

#[test]
fn checks_exit_codes_and_preserves_byte_differences() {
    let mut sample = executed();
    for exit in [None, Some(1), Some(2)] {
        assert!(Execution::decode(&sample, exit).is_err());
    }
    sample["selected"]["stdout"] = json!("20\r\n");
    assert!(Execution::decode(&sample, Some(0)).is_err());
    sample["verdict"] = json!("WA");
    assert!(Execution::decode(&sample, Some(0)).is_err());
    assert!(Execution::decode(&sample, Some(1)).is_err());
    sample["first_difference_byte"] = json!(2);
    assert_eq!(
        Execution::decode(&sample, Some(1))
            .unwrap()
            .unwrap()
            .selected
            .stdout,
        "20\r\n"
    );
    sample["reference"]["wall_us"] = json!(-1);
    assert!(Execution::decode(&sample, Some(1)).is_err());
    for (status, exit) in [("RE", 1), ("TOOL_ERROR", 2), ("CANCELLED", 130)] {
        let failure = json!({"verdict":status});
        assert!(Execution::decode(&failure, Some(exit)).unwrap().is_none());
        assert!(Execution::decode(&failure, Some(0)).is_err());
    }
}

#[test]
fn measurements_must_belong_to_the_displayed_plan() {
    let mut pair = comparison();
    let mut sample = executed();
    sample["selected"]["strategy"] = json!("Direct");
    assert!(pair
        .attach(Execution::decode(&sample, Some(0)).unwrap().unwrap())
        .is_err());
    assert!(pair.execution.is_none());
    sample["selected"]["status"] = json!("RE");
    assert!(Execution::decode(&sample, Some(0)).is_err());
}

fn comparison() -> Comparison {
    let version = |source: &Value, cpp: &str| Version {
        analysis: decode(source).unwrap(),
        code: Listing::new(cpp.as_bytes().to_owned()).unwrap(),
    };
    let selected = fixture();
    let mut reference = selected.clone();
    reference["algorithms"][0]["selected"] = json!("Direct");
    reference["costs"][0]["status"] = json!("PROVEN_VIOLATION");
    Comparison::new(
        version(&reference, "int direct;"),
        version(&selected, "int optimized;"),
        true,
    )
}

// Exercise the actual egui layout and hit-testing without an OS window. Read
// painted text positions from egui itself, so changes in font size or spacing
// do not require clicking a fixed coordinate.
fn render(
    ctx: &egui::Context,
    pair: &Comparison,
    width: f32,
    events: Vec<Event>,
) -> (Vec<(String, Pos2)>, Option<usize>) {
    let mut jump = None;
    let output = ctx.run(
        RawInput {
            screen_rect: Some(Rect::from_min_size(Pos2::ZERO, egui::vec2(width, 1850.))),
            events,
            ..Default::default()
        },
        |ctx| {
            egui::CentralPanel::default().show(ctx, |ui| {
                jump = show(ui, pair);
            });
        },
    );
    let mut text = Vec::new();
    for painted in output.shapes {
        if let Shape::Text(t) = painted.shape {
            let rect = Rect::from_min_size(t.pos, t.galley.size());
            if painted.clip_rect.intersects(rect) {
                text.push((t.galley.text().to_owned(), rect.center()));
            }
        }
    }
    (text, jump)
}

#[test]
fn renders_evidence_costs_outputs_and_source_line_navigation() {
    let mut pair = comparison();
    for width in [660., 1110.] {
        let ctx = egui::Context::default();
        pair.execution = None;
        let (static_text, _) = render(&ctx, &pair, width, vec![]);
        assert!(static_text
            .iter()
            .any(|(s, _)| s == "Static analysis · no execution"));
        pair.attach(Execution::decode(&executed(), Some(0)).unwrap().unwrap())
            .unwrap();
        let (labels, jump) = render(&ctx, &pair, width, vec![]);
        assert_eq!(jump, None);
        for needle in [
            "Same output",
            "CHECKED_CONSTRUCTION",
            "TEST_EVIDENCE",
            "PrefixSum",
            "requires immutable sums",
            "PROVEN_WITHIN_BOUND",
            "O(log N)",
            "20\\n",
            "1.450 ms",
            "peak 1.00 MiB",
            "peak unavailable",
            "storage i32",
            "Generated C++20",
            "repeated membership scan",
        ] {
            assert!(
                labels.iter().any(|(s, _)| s.contains(needle)),
                "missing {needle} at width {width}: {labels:?}"
            );
        }
        assert!(!labels.iter().any(|(s, _)| s.contains("no execution")));
        for (line, label) in [(5, "L5"), (15, "L15"), (20, "L20")] {
            let pos = labels.iter().find(|(s, _)| s == label).unwrap().1;
            let click = |pressed| {
                vec![
                    Event::PointerMoved(pos),
                    Event::PointerButton {
                        pos,
                        button: PointerButton::Primary,
                        pressed,
                        modifiers: Modifiers::NONE,
                    },
                ]
            };
            render(&ctx, &pair, width, click(true));
            assert_eq!(render(&ctx, &pair, width, click(false)).1, Some(line));
        }
    }
}

#[test]
fn renders_first_mismatch_when_selected_has_a_shorter_output() {
    let mut pair = comparison();
    let mut wa = executed();
    wa["verdict"] = json!("WA");
    wa["first_difference_byte"] = json!(2);
    wa["selected"]["stdout"] = json!("20");
    pair.execution = Execution::decode(&wa, Some(1)).unwrap();
    let (text, _) = render(&egui::Context::default(), &pair, 870., vec![]);
    assert!(text
        .iter()
        .any(|(s, _)| s.contains("byte 2") && s.contains("0x0A vs EOF")));
}

#[test]
fn renders_resource_limits_and_body_shapes_without_treating_unknown_as_zero() {
    let mut raw = fixture();
    raw["resources"] = Value::Null;
    assert!(decode(&raw).unwrap().resources.is_none());
    raw["algorithms"][0]["body"] =
        json!({"arithmetic":"wrapping", "update_shape":"add", "query_shape":"sum"});
    let zero = json!({"growth":"O(1)", "upper":0});
    raw["resources"] = json!({
        "version":1,"scope":"N from the first input", "worst":"O(N)", "extra_space":"UNKNOWN",
        "calls":{"growth":"O(N)","upper":128}, "stack_frames":zero, "iterations":zero,
        "array_allocations":zero,"array_cells":zero,"auxiliary_cells":zero,
        "array_payload_bytes":{"growth":"UNKNOWN","upper":null}, "auxiliary_payload_bytes":zero,
        "operations":[{"line":7,"operation":"Vector.push_back","worst":"O(K)",
                       "amortized":"O(1)","expected":"UNKNOWN","assumption":"successive appends"}],
        "notes":["Check array lifetime"]
    });
    for (location, invalid) in [
        ("/resources/version", json!(2)),
        ("/resources/operations/0/line", json!(0)),
        ("/resources/iterations/upper", json!(-1)),
        ("/resources/calls/growth", json!("")),
        ("/algorithms/0/body/query_shape", json!("")),
    ] {
        let mut bad = raw.clone();
        *bad.pointer_mut(location).unwrap() = invalid;
        assert!(decode(&bad).is_err(), "{location}");
    }
    let mut pair = comparison();
    pair.selected.analysis = decode(&raw).unwrap();
    let ctx = egui::Context::default();
    ctx.style_mut(|style| style.animation_time = 0.);
    let (text, _) = render(&ctx, &pair, 900., vec![]);
    assert!(text.iter().any(|(s, _)| s == "wrapping"));
    let pos = text
        .iter()
        .find(|(s, _)| s == "Calls, storage and operation costs")
        .unwrap()
        .1;
    for pressed in [true, false] {
        render(
            &ctx,
            &pair,
            900.,
            vec![
                Event::PointerMoved(pos),
                Event::PointerButton {
                    pos,
                    button: PointerButton::Primary,
                    pressed,
                    modifiers: Modifiers::NONE,
                },
            ],
        );
    }
    let (expanded, _) = render(&ctx, &pair, 900., vec![]);
    for label in [
        "Function calls",
        "128",
        "0",
        "Unknown",
        "Vector.push_back",
        "L7",
        "Assumes successive appends",
        "Check array lifetime",
    ] {
        assert!(
            expanded.iter().any(|(s, _)| s == label),
            "{label} {expanded:?}"
        );
    }
}
