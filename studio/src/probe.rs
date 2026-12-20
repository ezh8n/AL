//! Windows integration fixture. Only compiled with gui-tests. Exercises the real
//! Studio app, its renderer and native jobs using egui's event queue, without
//! sending any system-wide keyboard commands.
use super::*;
use egui::{Event, RawInput};
use std::sync::OnceLock;

static BOOT: OnceLock<Instant> = OnceLock::new();

pub struct Probe {
    dir: PathBuf,
    phase: u32,
    step: usize,
    started: Instant,
    events: Vec<String>,
    revision: u64,
    stale_received: bool,
}
pub fn setup() -> io::Result<Option<(Workspace, Settings, String)>> {
    if std::env::args().nth(1).as_deref() != Some("--gui-test") {
        return Ok(None);
    }
    BOOT.get_or_init(Instant::now);
    let dir = test_root()?;
    let project = dir.join("한글 workspace");
    let state = dir.join("session.json");
    let restart = std::env::args().nth(3).as_deref() == Some("--restart");
    std::env::set_var("EZ_STUDIO_STATE", &state);
    std::env::set_var(
        "EZ_STUDIO_TIMINGS",
        dir.join(if restart { "restart.csv" } else { "frames.csv" }),
    );
    if std::env::args().nth(3).as_deref() == Some("--fresh") {
        fs::create_dir(&dir)?;
        let (ws, mut cfg, note) = initial_path(None)?;
        assert!(cfg.compiler.is_empty() && cfg.cxx.is_empty());
        // The test-only renderer may live in a different Cargo target from
        // the packaged ezc. Keep C++ discovery fully automatic.
        let compiler = std::env::var("EZ_M5_EZC").map_err(|_| io::Error::other("Set EZ_M5_EZC"))?;
        if runner::tool_path("")? != Path::new(&compiler) {
            cfg.compiler = compiler;
        }
        return Ok(Some((ws, cfg, note)));
    }
    if restart {
        let (ws, cfg, note) = initial_from_session()?;
        let (selected, prefs) = load_project(&project.join("main.ez"), Settings::default())?;
        if selected.active().map(|b| b.path.as_str()) != Some("main.ez")
            || !selected
                .tabs
                .iter()
                .any(|b| b.path == "team.hpp" && b.dirty())
            || prefs.oracle != "oracle.cpp"
        {
            return Err(io::Error::other("Explicit file lost restored workspace"));
        }
        if ws.root != project.canonicalize()?
            || cfg.oracle != "oracle.cpp"
            || ws.active().map(|t| t.path.as_str()) != Some("team.hpp")
            || !ws.active().is_some_and(|t| t.dirty())
            || !ws
                .tabs
                .iter()
                .any(|t| t.path == "main.ez" && t.text.lines().count() == 10000)
            || cfg.case.is_empty()
            || !client::cases(&ws.root).contains(&cfg.case)
        {
            return Err(io::Error::other("session mismatch"));
        }
        return Ok(Some((ws, cfg, note)));
    }
    fs::create_dir(&dir)?;
    fs::create_dir(&project)?;
    let mut main =
        String::from("# edit\nimport cpp \"team.hpp\"\nextern cpp fn keep(x: int) -> int\n");
    main.push_str(
        &include_str!("../../examples/kadane.ez")
            .replace("print best", "print keep(best)")
            .replace("\r\n", "\n"),
    );
    if !main.ends_with('\n') {
        main.push('\n');
    }
    main.push_str(&"# workspace fixture\n".repeat(9999 - main.lines().count()));
    main.push_str("# end");
    assert_eq!(main.lines().count(), 10000);
    fs::write(project.join("main.ez"), main)?;
    fs::write(
        project.join("oracle.cpp"),
        include_str!("../../examples/stress_demo/oracle.cpp"),
    )?;
    fs::write(
        project.join("arrays.ez"),
        include_str!("../../examples/stress_demo/arrays.ez"),
    )?;
    fs::write(
        project.join("buggy.ez"),
        include_str!("../../examples/stress_demo/buggy.ez"),
    )?;
    fs::write(
        project.join("team.hpp"),
        "#pragma once\n#include <cstdint>\ninline std::int64_t keep(std::int64_t x) {return x;}\n",
    )?;
    let trace = "read n: int\nread a: int[n]\ncontract valid_count, n >= 0\n\
                 for i in 0..<n:\n    x = a[i]\n    track values, i, x\n    observe prefix, i, x\nprint n\n";
    fs::write(project.join("left.ez"), trace)?;
    let peer = trace
        .replace("x = a[i]", "x = a[i]\n    if i == 1:\n        x += 1")
        .replace("print n", "observe tail, n, 0\nprint n");
    fs::write(project.join("right.ez"), peer)?;
    fs::write(
        project.join("count.ez"),
        "read n: int\nread a: int[n]\ntotal = 0\nfor i in 0..<3:\n    total += a[i]\nprint total\n",
    )?;
    fs::write(
        project.join("lost.cpp"),
        include_str!("../../examples/m7/lost.cpp"),
    )?;
    let compiler = std::env::var("EZ_M5_EZC").map_err(|_| io::Error::other("Set EZ_M5_EZC"))?;
    let cfg = Settings {
        compiler,
        oracle: "oracle.cpp".into(),
        schema: "arrays.ez".into(),
        shrink: "array".into(),
        seed: 32,
        trials: 8,
        budget: 40,
        samples: vec![client::Sample {
            input: "3 -7 -11 -1\n".into(),
            compare: true,
            expected: "-1\n".into(),
        }],
        ..Default::default()
    };
    Ok(Some((
        open_at(&project)?,
        cfg,
        "Isolated Windows GUI regression".into(),
    )))
}

fn initial_from_session() -> io::Result<(Workspace, Settings, String)> {
    let (ws, settings) = Workspace::restore()?.ok_or_else(|| io::Error::other("No session"))?;
    Ok((
        ws,
        serde_json::from_value(settings)?,
        "Restored workspace".into(),
    ))
}
fn test_root() -> io::Result<PathBuf> {
    let p = std::env::args_os()
        .nth(2)
        .map(PathBuf::from)
        .ok_or_else(|| io::Error::other("Test folder required"))?;
    if !p.is_absolute() {
        return Err(io::Error::other("Use an absolute test folder"));
    }
    Ok(p)
}
fn key(raw: &mut RawInput, key: Key, modifiers: Modifiers) {
    for pressed in [true, false] {
        raw.events.push(Event::Key {
            key,
            physical_key: Some(key),
            pressed,
            repeat: false,
            modifiers,
        });
    }
}
impl Probe {
    pub fn new() -> Option<Self> {
        if std::env::args().nth(1).as_deref() != Some("--gui-test") {
            return None;
        }
        let phase = match std::env::args().nth(3).as_deref() {
            Some("--fresh") => 60,
            Some("--restart") => 80,
            _ => 0,
        };
        Some(Self {
            dir: test_root().ok()?,
            phase,
            step: 0,
            started: Instant::now(),
            events: vec![],
            revision: 0,
            stale_received: false,
        })
    }
    // Only the synthetic workspace is captured, never the user's desktop.
    pub fn capture_frame(&self, ctx: &egui::Context) {
        if matches!(self.phase, 31 | 39 | 42 | 62 | 69 | 71 | 73 | 76 | 82 | 84 | 87 | 90) {
            ctx.send_viewport_cmd(egui::ViewportCommand::Screenshot(Default::default()));
        }
    }
    fn screenshot(&self, raw: &RawInput, name: &str) -> bool {
        let Some(image) = raw.events.iter().find_map(|event| {
            if let Event::Screenshot { image, .. } = event {
                Some(image)
            } else {
                None
            }
        }) else {
            return false;
        };
        let pixels: Vec<_> = image.pixels.iter().flat_map(|p| p.to_array()).collect();
        let output = fs::File::create_new(self.dir.join(name)).unwrap();
        let mut encoder = png::Encoder::new(output, image.width() as u32, image.height() as u32);
        encoder.set_color(png::ColorType::Rgba);
        encoder.set_depth(png::BitDepth::Eight);
        let mut writer = encoder.write_header().unwrap();
        writer.write_image_data(&pixels).unwrap();
        writer.finish().unwrap();
        true
    }
    fn record(&mut self, line: &str) {
        self.events.push(format!("{} {}", self.phase, line));
        let log = if self.phase == 80 {
            "restart.log"
        } else {
            "steps.log"
        };
        fs::write(self.dir.join(log), self.events.join("\n")).unwrap();
    }
    // A worker can finish on the same frame as an edit. Studio::poll
    // publishes the verdict before the editor clears the old output.
    pub fn completed(&mut self, submitted: u64, current: u64, report: &Report) {
        if matches!(self.phase, 4 | 5) {
            assert_ne!(submitted, current, "sample must predate the edit");
            assert_eq!(report.verdict, "STALE");
            assert!(report.stdout.is_empty() && report.cpp.is_empty());
            self.stale_received = true;
        }
    }
    fn expect(&mut self, app: &Studio, verdict: &str) {
        if app.result.verdict != verdict {
            let msg = format!(
                "expected {verdict}, saw {} / {} / {}",
                app.result.verdict, app.result.status, app.result.stderr
            );
            self.record(&msg);
            panic!("{msg}");
        }
        self.record(verdict)
    }
    pub fn input(&mut self, app: &mut Studio, ctx: &egui::Context, raw: &mut RawInput) {
        // Only scripted input belongs in the synthetic workspace. Native
        // close requests are viewport events and remain available.
        raw.events.retain(|e| matches!(e, Event::Screenshot { .. }));
        // m5_gui.ps1 owns the whole-probe timeout, including compiler launches.
        // The frame latency gate is independent of total job duration.
        if self.phase == 99 {
            return;
        }
        ctx.request_repaint_after(Duration::from_millis(15));
        if self.phase == 60 && ctx.cumulative_frame_nr() > 0 && self.events.is_empty() {
            self.record(&format!(
                "probe_setup_to_second_frame_us={}",
                BOOT.get().unwrap().elapsed().as_micros()
            ));
        }
        if ctx.cumulative_frame_nr() < 8 {
            return;
        }
        if app.task.is_some() && !matches!(self.phase, 4 | 15) {
            return;
        }
        let ctrl = Modifiers::CTRL;
        let none = Modifiers::NONE;
        match self.phase {
            0 => {
                self.revision = app.revision;
                key(raw, Key::End, none);
            }
            1 | 4 => {
                // Exercise the text editor with alternating insertion and deletion.
                if self.phase == 4 && self.step > 0 && app.task.is_none() {
                    self.record("Job finished during edits");
                    self.phase = 5;
                    return;
                }
                if self.step % 2 == 0 {
                    raw.events.push(Event::Text("x".into()));
                } else {
                    key(raw, Key::Backspace, none);
                }
                self.step += 1;
                if self.step < if self.phase == 1 { 60 } else { 24 } {
                    return;
                }
                self.step = 0;
            }
            2 => {
                assert!(app.revision >= self.revision + 60);
                raw.events.push(Event::Text("saved".into()));
            }
            3 => {
                key(raw, Key::S, ctrl);
                key(raw, Key::F5, none);
            }
            5 => {
                assert!(self.stale_received, "no stale sample was delivered");
                assert!(matches!(app.result.verdict.as_str(), "" | "STALE"));
                assert!(app.result.stdout.is_empty() && app.result.cpp.is_empty());
                self.record("STALE");
                key(raw, Key::F5, none);
            }
            6 => {
                self.expect(app, "AC");
                key(raw, Key::F6, none);
            }
            7 => {
                self.expect(app, "AC");
                key(raw, Key::F7, none);
            }
            8 => {
                self.expect(app, "AC");
                app.select("buggy.ez");
            }
            9 => {
                key(raw, Key::F6, none);
            }
            10 => {
                self.expect(app, "WA");
                assert_eq!(app.case.original.split_whitespace().count(), 4);
                assert_eq!(
                    app.case.reduced.split_whitespace().collect::<Vec<_>>(),
                    ["1", "-1"]
                );
                key(raw, Key::F9, none);
            }
            11 => {
                self.expect(app, "WA");
                app.select("main.ez");
            }
            12 => key(raw, Key::F9, none),
            13 => {
                self.expect(app, "AC");
                key(raw, Key::E, ctrl | Modifiers::SHIFT);
            }
            14 => {
                self.expect(app, "OK");
                assert!(!app.result.cpp.is_empty());
                assert!(!app.result.cpp.contains("#include \"team.hpp\""));
                client::save_submission(&app.ws.root, &app.result.cpp).unwrap();
                app.cfg.trials = 1000;
                key(raw, Key::F7, none);
            }
            15 => {
                if !app
                    .task
                    .as_ref()
                    .is_some_and(|t| t.started.elapsed() > Duration::from_millis(300))
                {
                    return;
                }
                key(raw, Key::Escape, none);
            }
            16 => {
                self.expect(app, "CANCELLED");
                app.select("oracle.cpp");
            }
            17 => key(raw, Key::F5, none),
            18 => {
                self.expect(app, "AC");
                app.select("team.hpp");
            }
            19 => {
                key(raw, Key::End, none);
            }
            20 => {
                raw.events.push(Event::Text(" // draft".into()));
            }
            21 => {
                key(raw, Key::Tab, ctrl);
            }
            22 => {
                assert_eq!(app.ws.active().unwrap().path, "main.ez");
                key(raw, Key::F5, none);
            }
            23 => {
                self.expect(app, "AC");
                app.select("team.hpp");
            }
            24 => {
                assert!(app.ws.active().unwrap().dirty());
                let other = self.dir.join("second project");
                fs::create_dir(&other).unwrap();
                fs::write(other.join("main.ez"), "print 7\n").unwrap();
                app.folder = native_path(&other);
                key(raw, Key::P, ctrl);
            }
            25 | 28 => {
                assert_eq!(app.dialog, Some("Open workspace"));
                key(raw, Key::Enter, none);
            }
            26 => {
                assert_eq!(app.ws.active().unwrap().text.trim(), "print 7");
                assert!(app.cfg.case.is_empty());
                app.cfg.samples = vec![
                    client::Sample {
                        compare: true,
                        expected: "7".into(),
                        ..Default::default()
                    },
                    client::Sample::default(),
                ];
                key(raw, Key::F5, Modifiers::SHIFT);
            }
            27 => {
                self.expect(app, "OK");
                assert_eq!(app.result.json["accepted"], 1);
                assert_eq!(app.result.json["unchecked"], 1);
                app.folder = native_path(&self.dir.join("한글 workspace"));
                key(raw, Key::P, ctrl);
            }
            29 => {
                assert_eq!(app.ws.active().unwrap().path, "team.hpp");
                assert!(app.ws.active().unwrap().dirty());
                assert!(app.case.reduced.contains("-1"));
                app.select("left.ez");
                app.cfg.trace_peer = "right.ez".into();
                key(raw, Key::F10, none);
            }
            30 => {
                self.expect(app, "OK");
                let s = app.result.timeline.as_ref().unwrap();
                let c = s.comparison.as_ref().unwrap();
                assert_eq!((c.first_difference, s.rejoin), (Some(1), Some(2)));
                assert_eq!((c.compared, c.differences, c.unmatched), (3, 1, 1));
                assert_eq!(s.left.trace.contracts[0].status, "passed");
                assert_eq!(s.applied, [2, 2]);
                self.record("Trace pair · one differing observation, one missing peer");
                key(raw, Key::F11, none);
            }
            31 => {
                if !self.screenshot(raw, "comparison.png") {
                    return;
                }
                let s = app.result.timeline.as_ref().unwrap();
                assert_eq!(s.cursor, 2);
                assert_eq!(s.states[0].as_ref().unwrap().tracks["values"][&1], -11);
                assert_eq!(s.states[1].as_ref().unwrap().tracks["values"][&1], -10);
                key(raw, Key::ArrowRight, none);
            }
            32 => {
                let s = app.result.timeline.as_ref().unwrap();
                assert_eq!(s.cursor, 3);
                for state in &s.states {
                    assert_eq!(state.as_ref().unwrap().observations["prefix"], -1);
                }
                self.record("Trace first difference and rejoin");
                key(raw, Key::Home, none);
            }
            33 => {
                let s = app.result.timeline.as_ref().unwrap();
                assert_eq!(s.applied, [0, 0]);
                assert!(s.states[0].as_ref().unwrap().tracks.is_empty());
                key(raw, Key::Space, none);
            }
            34 => {
                assert!(app.result.timeline.as_ref().unwrap().cursor > 0);
                key(raw, Key::Space, none);
            }
            35 => {
                assert!(!app.trace_panel.playing());
                let earlier = app.result.timeline.as_ref().unwrap().left.clone();
                app.trace_panel.pin = Some(earlier);
                app.cfg.trace_peer.clear();
                app.cfg.trace_limit = 1;
                app.changed();
                key(raw, Key::F10, none);
            }
            36 => {
                self.expect(app, "OK");
                let s = app.result.timeline.as_ref().unwrap();
                assert!(s.pinned && s.left.trace.truncated);
                assert_eq!(s.left.trace.events.len(), 1);
                let c = s.comparison.as_ref().unwrap();
                assert_eq!((c.equal, c.unmatched, c.unavailable), (None, 0, 3));
                self.record("Trace seek, play, pause and truncated prefix vs pinned capture");
                app.trace_panel.pin = None;
                app.cfg.trace_limit = 0;
                app.changed();
                key(raw, Key::F10, none);
            }
            37 => {
                self.expect(app, "OK");
                let s = app.result.timeline.as_ref().unwrap();
                assert!(s.left.trace.events.is_empty());
                assert_eq!(s.left.trace.contracts[0].checks, 1);
                self.record("Trace evidence without events");
                app.cfg.trace_limit = 10_000;
                app.select("count.ez");
                key(raw, Key::P, ctrl | Modifiers::SHIFT);
            }
            38 => {
                self.expect(app, "OK");
                let profile = app.result.profile.as_ref().unwrap();
                assert!(app.view == View::Complexity && !profile.static_only);
                let loops = profile
                    .metrics
                    .iter()
                    .find(|m| m.name == "iterations")
                    .unwrap();
                assert_eq!((loops.upper, loops.actual), (Some(3), Some(3)));
                self.record("Complexity · known loop bound and sample count");
            }
            39 => {
                if !self.screenshot(raw, "complexity.png") {
                    return;
                }
                app.start(ctx, Action::StaticProfile, false);
            }
            40 => {
                self.expect(app, "OK");
                let profile = app.result.profile.as_ref().unwrap();
                assert!(profile.static_only && profile.metrics.iter().all(|m| m.actual.is_none()));
                self.record("Static only · no execution counters");
                app.select("lost.cpp");
                key(raw, Key::I, ctrl | Modifiers::SHIFT);
            }
            41 => {
                self.expect(app, "AC");
                let report = app.result.interaction.as_ref().unwrap();
                assert!(app.view == View::Interactive && !report.replay);
                assert_eq!((report.queries, report.limit), (4, 4));
                assert!(report.messages.iter().any(|m| m.from == "judge"));
                assert!(report.messages.iter().any(|m| m.from == "solution"));
                assert!(app.last_recording.is_some());
                self.record("Interactive · CF 1167B · four queries and both directions");
            }
            42 => {
                if !self.screenshot(raw, "interactive.png") {
                    return;
                }
                key(raw, Key::L, ctrl | Modifiers::SHIFT);
            }
            43 => {
                self.expect(app, "AC");
                assert!(app.result.interaction.as_ref().unwrap().replay);
                self.record("Interactive · replay of current C++ solution");
                app.ws.active_mut().unwrap().text =
                    "#include <iostream>\nint main(){std::cout << \"? 2 2\" << std::endl;int x;std::cin>>x;}\n"
                        .into();
                app.changed();
                key(raw, Key::L, ctrl | Modifiers::SHIFT);
            }
            44 => {
                self.expect(app, "MISMATCH");
                let report = app.result.interaction.as_ref().unwrap();
                assert_eq!(report.turn, 1);
                assert_ne!(report.expected, report.actual);
                self.record("Interactive · first changed request in unsaved solution");
                app.ws.active_mut().unwrap().text =
                    include_str!("../../examples/m7/lost.cpp").into();
                app.view = View::Editor;
                app.select("team.hpp");
            }
            45 => {
                assert!(app.ws.active().unwrap().dirty());
                assert!(app.case.reduced.contains("-1"));
                self.record("PASS");
                ctx.send_viewport_cmd(egui::ViewportCommand::Close);
                self.phase = 99;
                return;
            }
            60 => {
                let tab = app.ws.active().unwrap();
                assert!(tab.dirty() && tab.path == "main.ez");
                assert_eq!(tab.text, starter("main.ez"));
                assert!(!app.ws.root.join("main.ez").exists());
                assert!(app.dialog.is_none() && app.cfg.cxx.is_empty());
                self.started = Instant::now();
                key(raw, Key::F5, none);
            }
            61 => {
                self.expect(app, "AC");
                assert_eq!(app.result.stdout.trim(), "15");
                self.record(&format!(
                    "First ez F5 · sum=15 · elapsed_us={} run_us={} peak_bytes={}",
                    self.started.elapsed().as_micros(),
                    app.result.json["wall_us"],
                    app.result.json["peak_bytes"]
                ));
            }
            62 => {
                if !self.screenshot(raw, "first-run.png") {
                    return;
                }
                key(raw, Key::N, ctrl);
            }
            63 => {
                assert_eq!(app.dialog, Some("New file"));
                app.new_file = "example sum.cpp".into();
                key(raw, Key::Enter, none);
            }
            64 => {
                let tab = app.ws.active().unwrap();
                assert!(tab.dirty() && tab.path == "example sum.cpp");
                assert_eq!(tab.text, starter("example sum.cpp"));
                key(raw, Key::F5, none);
            }
            65 => {
                self.expect(app, "AC");
                assert_eq!(app.result.stdout.trim(), "15");
                self.record("Unsaved C++20 template · F5 · sum=15");
                key(raw, Key::B, ctrl | Modifiers::SHIFT);
            }
            66 => {
                self.expect(app, "OK");
                assert!(app.result.artifact.as_ref().is_some_and(|p| p.is_file()));
                self.record("Exported executable from current buffer");
                app.dialog = Some("Toolchain");
                app.start(ctx, Action::Doctor, false);
            }
            67 => {
                let d = app.diagnostics.as_ref().expect("doctor returned no report");
                if d.verdict != "OK" {
                    self.record(&format!("Doctor failed · {} · {}", d.status, d.stderr));
                    panic!("Doctor failed");
                }
                let source = d.json["source"].as_str().unwrap();
                self.record(&format!("Doctor source={source}"));
                if std::env::var_os("EZ_GUI_REQUIRE_BUNDLED").is_some() {
                    assert_eq!(source, "bundled");
                }
                assert!(!app.ws.root.join("main.ez").exists());
                assert!(!app.ws.root.join("example sum.cpp").exists());
                app.dialog = None;
                app.ws
                    .create("lis.ez", include_str!("../../examples/m8/lis.ez").into())
                    .unwrap();
                app.changed();
                app.start(ctx, Action::StaticProfile, false);
            }
            68 => {
                self.expect(app, "OK");
                let profile = app.result.profile.as_ref().unwrap();
                assert!(profile.static_only && app.view == View::Complexity);
                let decision = profile.dp.first().expect("Missing DP decision");
                assert_eq!(decision.requested, "tails");
                assert_eq!(decision.selected, "tails");
                assert!(!decision.reason.is_empty());
                self.record("DP strategy · static profile · tails");
            }
            69 => {
                if !self.screenshot(raw, "dp-strategy.png") {
                    return;
                }
                app.ws
                    .create("strategy.ez", strategy::EXAMPLE.into())
                    .unwrap();
                app.changed();
                app.view = View::Editor;
                key(raw, Key::A, ctrl | Modifiers::SHIFT);
            }
            70 => {
                self.expect(app, "OK");
                let pair = app.result.comparison.as_ref().unwrap();
                assert!(app.view == View::Complexity && pair.first_change.is_some());
                assert_eq!(pair.reference.analysis.time, "O(N^2)");
                assert_eq!(pair.selected.analysis.time, "O(N)");
                assert_eq!(pair.selected.analysis.aggregates[0].selected, "prefix");
                self.record("Explain · reference and prefix · different C++ listings");
            }
            71 => {
                if !self.screenshot(raw, "strategy-comparison.png") {
                    return;
                }
                app.ws
                    .create(
                        "restore.ez",
                        include_str!("../../examples/m11/search.ez").into(),
                    )
                    .unwrap();
                app.cfg.trace_peer.clear();
                app.changed();
                key(raw, Key::F10, none);
            }
            72 => {
                self.expect(app, "OK");
                let session = app.result.timeline.as_mut().unwrap();
                let trace = &session.left.trace;
                assert!(trace.complete && !trace.truncated);
                assert_eq!(trace.events.len(), 26);
                let after: Vec<_> = trace.events.iter().map(|e| e.after).collect();
                assert_eq!(&after[..10], &[1, 1, 1, 1, 1, 0, 0, 0, 0, 0]);
                assert_eq!(&after[22..], &[1, 2, 1, 0]);
                let mark = trace.events.last().unwrap().object.clone();
                assert!(mark.starts_with("checkpoint_"));
                session.seek(26);
                assert_eq!(
                    session.states[0].as_ref().unwrap().tracks[&mark]
                        .values()
                        .next(),
                    Some(&0)
                );
                self.record("Trace · recursion and rollback · 26 scope events");
            }
            73 => {
                if !self.screenshot(raw, "restoration.png") {
                    return;
                }
                app.ws.create("complete.ez", "values: Vec".into()).unwrap();
                app.changed();
                app.edit.reset();
                app.view = View::Editor;
            }
            74 => key(raw, Key::End, none),
            75 => key(raw, Key::Space, ctrl),
            76 => {
                if !self.screenshot(raw, "completion.png") {
                    return;
                }
                key(raw, Key::Enter, none);
            }
            77 => {
                assert_eq!(app.ws.active().unwrap().text, "values: Vector");
                self.record("Ctrl+Space · Vector completion and inline example");
                let previous = app.cfg.samples[0].input.clone();
                app.range_example().unwrap();
                let demo = app.ws.active().unwrap();
                assert!(demo.dirty() && !app.ws.root.join(&demo.path).exists());
                assert_eq!(app.cfg.samples[0].input, previous);
                assert_eq!(
                    app.cfg.samples[app.cfg.selected].input,
                    strategy::RANGE_INPUT
                );
                key(raw, Key::A, ctrl | Modifiers::SHIFT);
                self.phase = 81;
                return;
            }
            80 => {
                assert!(app.case.reduced.contains("-1"));
                self.record("PASS");
                ctx.send_viewport_cmd(egui::ViewportCommand::Close);
                self.phase = 99;
                return;
            }
            81 => {
                self.expect(app, "OK");
                let pair = app.result.comparison.as_ref().unwrap();
                assert!(app.view == View::Complexity && pair.execution.is_none());
                assert_eq!(pair.reference.analysis.algorithms[0].selected, "Direct");
                let a = &pair.selected.analysis.algorithms[0];
                assert_eq!(a.selected, "TwoFenwick");
                assert!(a.candidates.iter().any(|c| !c.eligible));
                assert_eq!(pair.selected.analysis.costs.len(), 3);
                assert!(pair.first_change.is_some());
                self.record("RangeSum plan · Direct and TwoFenwick · costs and evidence");
            }
            82 => {
                if !self.screenshot(raw, "algorithm-plan.png") {
                    return;
                }
                key(raw, Key::K, ctrl | Modifiers::SHIFT);
            }
            83 => {
                self.expect(app, "AC");
                let run = app
                    .result
                    .comparison
                    .as_ref()
                    .unwrap()
                    .execution
                    .as_ref()
                    .unwrap();
                assert_eq!(run.reference.stdout.trim(), "20");
                assert_eq!(run.selected.stdout, run.reference.stdout);
                self.record("RangeSum compare · one sample · both outputs 20");
            }
            84 => {
                if !self.screenshot(raw, "algorithm-compare.png") {
                    return;
                }
                let src = include_str!("../../solutions/extra/2178/traversal.ez");
                app.ws.create("maze-callback.ez", src.into()).unwrap();
                app.changed();
                app.edit.reset();
                app.view = View::Editor;
                let at = src.rfind("next_cell").unwrap();
                app.edit.jump(src[..at].lines().count());
            }
            85 => {
                let source = &app.ws.active().unwrap().text;
                app.edit.library.cursor = source.rfind("next_cell").unwrap();
                key(raw, Key::Space, ctrl);
            }
            86 => {
                assert!(app.edit.library.has_candidate("flood.step", "next_cell"));
                self.record("Ctrl+Space · flood.step · next_cell signature match");
            }
            87 => {
                if !self.screenshot(raw, "callback-matches.png") {
                    return;
                }
                key(raw, Key::Escape, none);
            }
            88 => {
                assert!(!app.edit.library.has_candidate("flood.step", "next_cell"));
                key(raw, Key::A, ctrl | Modifiers::SHIFT);
            }
            89 => {
                self.expect(app, "OK");
                let pair = app.result.comparison.as_ref().unwrap();
                assert!(app.view == View::Complexity && pair.has_role("step → next_cell"));
                let b = app.ws.active().unwrap();
                assert!(pair.allows_jump(&b.path, &b.text, 1));
                assert!(b.dirty() && !app.ws.root.join(&b.path).exists());
                self.record("Composition graph · compiler call linked to local callback");
            }
            90 => {
                if !self.screenshot(raw, "composition-graph.png") {
                    return;
                }
                self.record("PASS");
                ctx.send_viewport_cmd(egui::ViewportCommand::Close);
                self.phase = 99;
                return;
            }
            _ => panic!("Unknown phase"),
        }
        self.phase += 1;
    }
}
