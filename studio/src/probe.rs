//! Windows integration fixture. Only compiled with gui-tests. Exercises the real
//! Studio app, its renderer and native jobs using egui's event queue, without
//! sending any system-wide keyboard commands.
use super::*;
use egui::{Event, RawInput};

pub struct Probe {
    dir: PathBuf,
    phase: u32,
    step: usize,
    started: Instant,
    events: Vec<String>,
    revision: u64,
}
pub fn setup() -> io::Result<Option<(Workspace, Settings, String)>> {
    if std::env::args().nth(1).as_deref() != Some("--gui-test") {
        return Ok(None);
    }
    let dir = test_root()?;
    let project = dir.join("한글 workspace");
    let state = dir.join("session.json");
    let restart = std::env::args().nth(3).as_deref() == Some("--restart");
    std::env::set_var("EZ_STUDIO_STATE", &state);
    std::env::set_var(
        "EZ_STUDIO_TIMINGS",
        dir.join(if restart { "restart.csv" } else { "frames.csv" }),
    );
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
        let phase = if std::env::args().nth(3).as_deref() == Some("--restart") {
            80
        } else {
            0
        };
        Some(Self {
            dir: test_root().ok()?,
            phase,
            step: 0,
            started: Instant::now(),
            events: vec![],
            revision: 0,
        })
    }
    fn record(&mut self, line: &str) {
        self.events.push(format!("{} {}", self.phase, line));
        let log = if self.phase >= 80 {
            "restart.log"
        } else {
            "steps.log"
        };
        fs::write(self.dir.join(log), self.events.join("\n")).unwrap();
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
        assert!(
            self.started.elapsed() < Duration::from_secs(210),
            "GUI regression timed out"
        );
        if self.phase == 99 {
            return;
        }
        ctx.request_repaint_after(Duration::from_millis(15));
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
                self.expect(app, "STALE");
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
                self.record("PASS");
                ctx.send_viewport_cmd(egui::ViewportCommand::Close);
                self.phase = 99;
                return;
            }
            80 => {
                assert!(app.case.reduced.contains("-1"));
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
