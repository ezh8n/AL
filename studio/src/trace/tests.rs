use super::*;
use serde_json::json;

fn log() -> Value {
    json!({
        "version":1, "run_id":"run-7", "limit":100000,
        "complete":true, "truncated":false, "events":[], "contracts":[]
    })
}

fn event(seq: usize, kind: &str, name: &str, key: i64, before: Option<i64>, after: i64) -> Value {
    json!({
        "seq":seq, "kind":kind, "line":seq+1, "column":3, "object":name,
        "key":key, "before": before, "after":after
    })
}

fn observed(pairs: &[(i64, i64)]) -> Value {
    let mut v = log();
    for (i, &(key, value)) in pairs.iter().enumerate() {
        let prev = i.checked_sub(1).map(|j| pairs[j].1);
        v["events"]
            .as_array_mut()
            .unwrap()
            .push(event(i, "observe", "best", key, prev, value));
    }
    v
}

fn full(pairs: &[(i64, i64)]) -> Trace {
    Trace::decode(&observed(pairs)).unwrap()
}

fn cut(pairs: &[(i64, i64)]) -> Trace {
    let mut v = observed(pairs);
    v["truncated"] = json!(true);
    v["complete"] = json!(false);
    v["limit"] = json!(pairs.len());
    Trace::decode(&v).unwrap()
}

fn contract() -> Value {
    json!({"id":"bounds", "kind":"invariant", "line":2, "column":4,
        "static_status":"unknown", "evidence":"runtime", "status":"failed",
        "checks":5, "values":[-2,5]})
}

#[test]
fn named_points_are_distinct_from_cells_and_ignore_keys_for_history() {
    let mut v = log();
    v["events"] = json!([
        event(0, "track", "dp", -1, None, 7),
        event(1, "observe", "dp", -1, None, 1),
        event(2, "track", "dp", 3, None, i64::MIN),
        event(3, "observe", "dp", 3, Some(1), i64::MAX),
        event(4, "track", "dp", -1, Some(7), 9)
    ]);
    let trace = Trace::decode(&json!({"trace":v, "verdict":"OK"})).unwrap();
    assert_eq!(trace.state_at(0), State::default());
    assert_eq!(trace.state_at(5).tracks["dp"][&-1], 9);
    let state = trace.state_at(2);
    assert_eq!(state.tracks["dp"], BTreeMap::from([(-1, 7)]));
    assert_eq!(state.observations["dp"], 1);
    assert_eq!(trace.state_at(3).tracks["dp"][&3], i64::MIN);
    assert_eq!(trace.state_at(4).observations["dp"], i64::MAX);
    assert_eq!(trace.state_at(usize::MAX), trace.state_at(5));
}

#[test]
fn every_seek_agrees_with_a_forward_map_simulation() {
    let mut v = log();
    let mut current = State::default();
    let mut states = vec![current.clone()];
    let mut seed = 819u32;
    for i in 0..257 {
        seed = seed.wrapping_mul(1664525).wrapping_add(1013904223);
        let name = ["p", "_x", "a2"][(seed % 3) as usize];
        let key = (seed / 11 % 9) as i64 - 4;
        let after = (seed as i32) as i64;
        let (kind, before) = if seed & 1 == 1 {
            (
                "track",
                current
                    .tracks
                    .entry(name.into())
                    .or_default()
                    .insert(key, after),
            )
        } else {
            ("observe", current.observations.insert(name.into(), after))
        };
        v["events"]
            .as_array_mut()
            .unwrap()
            .push(event(i, kind, name, key, before, after));
        states.push(current.clone());
    }
    let trace = Trace::decode(&v).unwrap();
    for i in (0..states.len()).rev() {
        assert_eq!(trace.state_at(i), states[i]);
    }
}

#[test]
fn divergence_reconvergence_and_occurrences_ignore_raw_track_offsets() {
    let a = full(&[(1, 7), (-2, 9), (1, 19), (1, 30)]);
    let mut b = observed(&[(1, 7), (-2, 9), (1, 21), (1, 30)]);
    for (i, e) in b["events"].as_array_mut().unwrap().iter_mut().enumerate() {
        e["seq"] = json!(i + 1);
        e["line"] = json!(25);
    }
    b["events"]
        .as_array_mut()
        .unwrap()
        .insert(0, event(0, "track", "best", 1, None, 9));
    let diff = a.compare(&Trace::decode(&b).unwrap());
    assert_eq!(diff.equal, Some(false));
    assert_eq!(diff.first_value_difference, Some(2));
    assert_eq!(diff.first_difference, Some(2));
    assert_eq!(diff.rows[2].left, Some(2));
    assert_eq!(diff.rows[2].right, Some(3));
    assert_eq!(diff.rows[2].occurrence, 2);
    assert_eq!(diff.rows[3].kind, MatchKind::Equal);
    assert_eq!((diff.compared, diff.differences, diff.unmatched), (4, 1, 0));
    b["events"][3]["after"] = json!(19);
    b["events"][4]["before"] = json!(19);
    assert_eq!(a.compare(&Trace::decode(&b).unwrap()).equal, Some(true));
}

#[test]
fn a_gap_precedes_a_later_value_difference_without_shifting_other_points() {
    let a = full(&[(1, 0), (2, 1), (4, 2)]);
    let b = full(&[(1, 0), (3, 1), (2, 9), (4, 2)]);
    for (first, second, kind) in [
        (&a, &b, MatchKind::RightOnly),
        (&b, &a, MatchKind::LeftOnly),
    ] {
        let diff = first.compare(second);
        assert_eq!(diff.rows[1].kind, kind);
        assert_eq!(diff.first_unmatched, Some(1));
        assert_eq!(diff.first_difference, Some(1));
        assert_eq!(diff.first_value_difference, Some(2));
        assert_eq!((diff.unmatched, diff.compared, diff.reordered), (1, 3, 0));
        assert_eq!(diff.rows[3].kind, MatchKind::Equal);
    }
}

#[test]
fn names_and_relative_order_are_semantic() {
    let a = full(&[(1, 7), (2, 9), (3, 10)]);
    let b = full(&[(2, 9), (1, 7), (3, 10)]);
    let diff = a.compare(&b);
    assert_eq!(diff.equal, Some(false));
    assert_eq!((diff.compared, diff.reordered, diff.differences), (3, 2, 0));
    assert_eq!(diff.first_difference, Some(0));
    assert_eq!(diff.rows[0].right, Some(1));
    assert_eq!(diff.rows[1].right, Some(0));
    assert!(!diff.rows[2].reordered);
    let reversed = full(&[(3, 10), (2, 9), (1, 7)]);
    assert!(a.compare(&reversed).rows.iter().all(|r| r.reordered));
    let mut renamed = observed(&[(1, 7)]);
    renamed["events"][0]["object"] = json!("next");
    let d = full(&[(1, 7)]).compare(&Trace::decode(&renamed).unwrap());
    assert_eq!((d.compared, d.unmatched), (0, 2));
    assert_eq!(d.equal, Some(false));
    assert_eq!(full(&[]).compare(&full(&[])).equal, None);
}

#[test]
fn partial_runs_separate_missing_observations_from_unseen_tails() {
    let a = full(&[(1, 4), (2, 5), (3, 6)]);
    let b = cut(&[(1, 4), (2, 5)]);
    for diff in [a.compare(&b), b.compare(&a)] {
        assert_eq!(diff.equal, None);
        assert_eq!(diff.first_difference, None);
        assert_eq!((diff.compared, diff.unavailable, diff.unmatched), (2, 1, 0));
        assert!(diff.rows[2].unavailable);
    }
    assert_eq!(a.compare(&cut(&[])).unavailable, 3);
    let gap = a.compare(&cut(&[(1, 4), (3, 6)]));
    assert_eq!((gap.first_unmatched, gap.unavailable), (Some(1), 0));
    let prefix = cut(&[(1, 3), (2, 5)]).compare(&b);
    assert_eq!(prefix.first_value_difference, Some(0));
    assert_eq!(prefix.equal, Some(false));
    let gap = cut(&[(1, 4), (5, 5)]).compare(&b);
    assert_eq!(gap.first_unmatched, Some(1));
    let mut interrupted = observed(&[(1, 4)]);
    interrupted["complete"] = json!(false);
    interrupted["contracts"] = json!([contract()]);
    let short = Trace::decode(&interrupted).unwrap();
    assert_eq!(short.contracts[0].status, "failed");
    assert_eq!(short.state_at(1).observations["best"], 4);
    assert_eq!(short.compare(&a).unavailable, 2);
}

#[test]
fn invalid_log_structure_and_broken_histories_are_rejected() {
    let v = observed(&[(0, 7), (1, 9)]);
    for (field, bad) in [
        ("version", json!(2)),
        ("limit", json!(100001)),
        ("limit", json!(1)),
        ("limit", json!(-1)),
        ("run_id", json!("")),
        ("complete", json!(0)),
        ("truncated", json!(true)),
        ("contracts", Value::Null),
        ("events", json!({})),
    ] {
        let mut damaged = v.clone();
        damaged[field] = bad;
        assert!(Trace::decode(&damaged).is_err(), "{field}");
    }
    for (field, bad) in [
        ("seq", json!(0)),
        ("kind", json!("other")),
        ("object", json!("3name")),
        ("line", json!(0)),
        ("column", json!(0)),
        ("key", json!(u64::MAX)),
        ("before", Value::Null),
        ("before", json!(5)),
        ("after", json!(0.5)),
        ("object", json!("x".repeat(65))),
    ] {
        let mut damaged = v.clone();
        damaged["events"][1][field] = bad;
        assert!(Trace::decode(&damaged).is_err(), "{field}");
    }
    let mut damaged = v.clone();
    damaged["events"][0]
        .as_object_mut()
        .unwrap()
        .remove("before");
    assert!(Trace::decode(&damaged).is_err());
    let mut damaged = v.clone();
    damaged["events"][1] = event(1, "track", "best", 0, Some(7), 42);
    assert!(Trace::decode(&damaged).is_err());
    let mut damaged = v;
    damaged["complete"] = json!(false);
    damaged["truncated"] = json!(true);
    assert!(Trace::decode(&damaged).is_err());
    damaged["limit"] = json!(2);
    assert!(Trace::decode(&damaged).is_ok());
}

#[test]
fn evidence_is_bounded_and_check_counts_do_not_request_allocations() {
    let mut v = log();
    v["contracts"] = json!([contract()]);
    v["contracts"][0]["checks"] = json!(u64::MAX);
    v["contracts"][0]["evidence"] = json!("finite");
    assert_eq!(Trace::decode(&v).unwrap().contracts[0].checks, u64::MAX);
    for (field, bad) in [
        ("id", json!("a b")),
        ("id", json!("x".repeat(65))),
        ("kind", json!("!")),
        ("static_status", json!("yes")),
        ("evidence", json!("probable")),
        ("checks", json!(0)),
        ("status", json!("not_run")),
        ("status", json!("maybe")),
        ("values", json!([1, 2, 3, 4, 5, 6, 7, 8, 9])),
    ] {
        let mut damaged = v.clone();
        damaged["contracts"][0][field] = bad;
        assert!(Trace::decode(&damaged).is_err(), "{field}");
    }
    v["contracts"][0]["status"] = json!("not_run");
    v["contracts"][0]["checks"] = json!(0);
    assert!(Trace::decode(&v).is_ok());
    v["contracts"] = json!([contract(), contract()]);
    assert!(Trace::decode(&v).is_err());
    v["contracts"] = Value::Array(vec![Value::Null; MAX_CONTRACTS + 1]);
    assert!(Trace::decode(&v).is_err());
}

#[test]
fn highest_event_budget_keeps_one_history_entry_per_change() {
    let mut v = log();
    let mut prev = None;
    let events = v["events"].as_array_mut().unwrap();
    for i in 0..MAX_EVENTS {
        events.push(event(
            i,
            "observe",
            "counter",
            (i % 257) as i64,
            prev,
            i as i64,
        ));
        prev = Some(i as i64);
    }
    let trace = Trace::decode(&v).unwrap();
    assert_eq!(trace.history.observations["counter"].len(), MAX_EVENTS);
    for applied in [1, 2, 127, 50000, 99999, 100000] {
        assert_eq!(
            trace.state_at(applied).observations["counter"],
            applied as i64 - 1
        );
    }
    v["events"].as_array_mut().unwrap().push(Value::Null);
    assert!(Trace::decode(&v).is_err());
    drop(v);
    let comparison = trace.compare(&trace);
    assert_eq!(comparison.compared, MAX_EVENTS);
    assert_eq!(comparison.rows.len(), MAX_EVENTS);
    assert_eq!(
        comparison.rows[MAX_EVENTS - 1].occurrence,
        (MAX_EVENTS - 1) / 257 + 1
    );
    assert_eq!(comparison.equal, Some(true));
}

#[test]
#[ignore = "set EZ_M5_EZC to the ezc executable and optionally CXX"]
fn native_trace_prefix_replay_and_rejoin() {
    use std::{env, fs, path::Path, process::Command};
    let dir = Path::new(env!("CARGO_MANIFEST_DIR")).join("../examples/m6");
    let input = fs::read_to_string(dir.join("rejoin.in")).unwrap();
    let mut numbers = input.split_whitespace();
    let n: usize = numbers.next().unwrap().parse().unwrap();
    let values: Vec<i64> = numbers.map(|s| s.parse().unwrap()).collect();
    assert_eq!(values.len(), n);
    let compiler = fs::canonicalize(env::var_os("EZ_M5_EZC").expect("set EZ_M5_EZC")).unwrap();
    let cxx = env::var("CXX").unwrap_or_default();
    let run = |name: &str| {
        let mut cmd = Command::new(&compiler);
        #[cfg(windows)]
        {
            use std::os::windows::process::CommandExt;
            // Match the Studio worker when launching ezc from the GUI subsystem.
            cmd.creation_flags(windows_sys::Win32::System::Threading::CREATE_NO_WINDOW);
        }
        cmd.current_dir(&dir).args([
            "trace",
            name,
            "--input",
            "rejoin.in",
            "--json",
            "--trace-limit",
            "10000",
        ]);
        crate::runner::configure_cxx(&mut cmd, &cxx).unwrap();
        let output = cmd.output().unwrap();
        assert!(output.status.success(), "{name}: {output:?}");
        let report: Value = serde_json::from_slice(&output.stdout).unwrap();
        assert_eq!(report["verdict"], "OK", "{report}");
        let trace = Trace::decode(&report).unwrap();
        assert_eq!((trace.version, trace.limit), (1, 10_000));
        assert!(!trace.run_id.is_empty() && trace.complete && !trace.truncated);
        assert_eq!(trace.events.len(), 2 * n);
        assert_eq!(trace.state_at(0), State::default());
        (trace, report["stdout"].as_str().unwrap().trim().to_owned())
    };
    let (prefix, answer) = run("prefix.ez");
    let (buggy, other) = run("buggy.ez");
    assert_ne!(prefix.run_id, buggy.run_id);
    assert!(buggy.contracts.is_empty());
    let source = fs::read_to_string(dir.join("prefix.ez")).unwrap();
    let location = |statement: &str| {
        source
            .lines()
            .enumerate()
            .find_map(|(i, line)| {
                line.trim_start().starts_with(statement).then(|| {
                    (
                        (i + 1) as u32,
                        (line.len() - line.trim_start().len() + 1) as u32,
                    )
                })
            })
            .unwrap()
    };
    assert_eq!(prefix.contracts.len(), 5);
    for (id, kind, proof, checks) in [
        ("valid_count", "contract", "proven", 1),
        ("within", "invariant", "unknown", n + 1),
        ("remaining", "decreases", "unknown", n + 1),
        ("complete", "ensures", "unknown", 1),
        ("dominates", "contract", "unknown", n),
    ] {
        let c = prefix.contracts.iter().find(|c| c.id == id).unwrap();
        assert_eq!(c.kind, kind);
        assert_eq!((c.line, c.column), location(&format!("{kind} {id},")));
        assert_eq!(c.static_status, proof);
        assert_eq!(c.evidence, "runtime");
        assert_eq!(c.status, "passed");
        assert_eq!(c.checks, checks as u64);
        assert!(c.values.is_empty());
    }
    // Enumerate every nonempty suffix directly instead of reusing either
    // solver's recurrence. Check the whole state after each individual event.
    let mut expected = State::default();
    let mut wrong = State::default();
    let mut best = i64::MIN;
    for i in 0..n {
        let ending = (0..=i)
            .map(|start| values[start..=i].iter().sum::<i64>())
            .max()
            .unwrap();
        best = best.max(ending);
        expected
            .tracks
            .entry("dp".into())
            .or_default()
            .insert(i as i64, ending);
        wrong
            .tracks
            .entry("totals".into())
            .or_default()
            .insert(i as i64, values[..=i].iter().sum());
        for (offset, statement) in [(0, "track dp,"), (1, "observe prefix,")] {
            let e = &prefix.events[2 * i + offset];
            assert_eq!(e.key, i as i64);
            assert_eq!((e.line, e.column), location(statement));
        }
        assert_eq!(prefix.state_at(2 * i + 1), expected);
        assert_eq!(buggy.state_at(2 * i + 1), wrong);
        expected.observations.insert("prefix".into(), best);
        wrong.observations.insert("prefix".into(), best.max(0));
        assert_eq!(prefix.state_at(2 * i + 2), expected);
        assert_eq!(buggy.state_at(2 * i + 2), wrong);
    }
    assert_eq!(answer, best.to_string());
    assert_eq!(other, answer);
    let comparison = prefix.compare(&buggy);
    assert_eq!(comparison.compared, n);
    assert_eq!(comparison.first_difference, Some(0));
    assert_eq!(comparison.first_value_difference, Some(0));
    assert_eq!(comparison.rows[0].kind, MatchKind::Different);
    assert_eq!(comparison.rows[1].kind, MatchKind::Equal);
    assert_eq!(comparison.differences, 1);
    assert_eq!(comparison.equal, Some(false));
}
