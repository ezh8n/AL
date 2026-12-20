#![cfg_attr(target_os = "windows", windows_subsystem = "windows")]
mod analysis;
mod client;
mod editor;
mod explorer;
mod library;
mod metrics;
mod panels;
mod playback;
#[cfg(feature = "gui-tests")]
mod probe;
mod runner;
mod strategy;
mod timeline;
mod trace;
mod workspace;
use client::{Settings, Task};
use eframe::egui::{self, Color32, Key, Modifiers, RichText};
use runner::{Action, Report};
use std::{
    fs, io,
    path::{Path, PathBuf},
    sync::mpsc::{self, Receiver},
    thread,
    time::{Duration, Instant},
};
use workspace::{Scan, Workspace};

const MINT: Color32 = Color32::from_rgb(79, 222, 179);
const SOFT: Color32 = Color32::from_rgb(151, 173, 199);
const INK: Color32 = Color32::from_rgb(15, 22, 34);
const PANEL: Color32 = Color32::from_rgb(22, 31, 46);
const ALERT: Color32 = Color32::from_rgb(255, 163, 127);
const BLUE: Color32 = Color32::from_rgb(122, 190, 254);

#[derive(PartialEq, Eq, Clone, Copy)]
enum View {
    Editor,
    Trace,
    Complexity,
    Interactive,
}

struct Studio {
    ws: Workspace,
    cfg: Settings,
    edit: editor::Editor,
    result: Report,
    diagnostics: Option<Report>,
    revision: u64,
    task: Option<Task>,
    trace_panel: timeline::Panel,
    view: View,
    last_recording: Option<analysis::Recording>,
    show_zero_metrics: bool,
    pending_exit: bool,
    discard_session: bool,
    #[cfg(feature = "gui-tests")]
    probe: Option<probe::Probe>,
    last_scan: Instant,
    scan: Option<Receiver<io::Result<Scan>>>,
    folder: String,
    new_file: String,
    use_template: bool,
    dialog: Option<&'static str>,
    note: String,
    case: client::Case,
    cases: Vec<String>,
    logs: Vec<String>,
    metrics: metrics::Frames,
    show_files: bool,
}

fn native_path(p: &Path) -> String {
    let s = p.to_string_lossy();
    s.strip_prefix(r"\\?\").unwrap_or(&s).to_string()
}
fn runnable(p: &str) -> bool {
    matches!(
        Path::new(p).extension().and_then(|s| s.to_str()),
        Some("ez" | "cpp" | "cc" | "cxx")
    )
}

fn starter(path: &str) -> &'static str {
    match Path::new(path).extension().and_then(|e| e.to_str()) {
        Some("ez") => include_str!("../../templates/main.ez"),
        Some("cpp" | "cc" | "cxx") => include_str!("../../templates/main.cpp"),
        _ => "",
    }
}

fn starter_sample() -> client::Sample {
    client::Sample {
        input: include_str!("../../templates/sample.in").replace("\r\n", "\n"),
        expected: include_str!("../../templates/sample.out").replace("\r\n", "\n"),
        compare: true,
    }
}
fn open_at(p: &Path) -> io::Result<Workspace> {
    let mut ws = Workspace::open(if p.is_file() {
        p.parent().unwrap_or(Path::new("."))
    } else {
        p
    })?;
    let first = if p.is_file() {
        p.file_name().map(|s| s.to_string_lossy().into_owned())
    } else if ws.files.iter().any(|s| s == "main.ez") {
        Some("main.ez".into())
    } else {
        ws.files.iter().find(|s| runnable(s)).cloned()
    };
    if let Some(path) = first {
        ws.open_file(&path)?;
    }
    Ok(ws)
}

fn recovered(settings: serde_json::Value) -> Settings {
    let old_tools = settings.get("custom_ezc").is_none();
    let mut cfg: Settings = serde_json::from_value(settings).unwrap_or_default();
    if old_tools {
        // Old versions persisted automatic choices as paths. In particular,
        // the old working-directory fallback could point into a project.
        let old = Path::new(&cfg.compiler);
        let old_build = old
            .parent()
            .and_then(Path::file_name)
            .and_then(|s| s.to_str())
            .is_some_and(|s| s.eq_ignore_ascii_case("build"));
        if matches!(cfg.compiler.as_str(), "ezc.exe" | "ezc")
            || runner::tool_path("").is_ok_and(|p| p == old)
            || (old
                .file_stem()
                .and_then(|s| s.to_str())
                .is_some_and(|s| s.eq_ignore_ascii_case("ezc"))
                && (old_build || !old.is_file() || old.with_file_name("ez-studio.exe").is_file()))
        {
            cfg.compiler.clear();
        }
        if cfg.cxx == "g++" {
            cfg.cxx.clear();
        }
    }
    if cfg.samples.is_empty() {
        cfg.samples.push(Default::default());
    }
    cfg.selected = cfg.selected.min(cfg.samples.len() - 1);
    cfg.tab = cfg.tab.min(3);
    cfg.trace_limit = cfg.trace_limit.min(100_000);
    cfg
}

fn load_project(path: &Path, defaults: Settings) -> io::Result<(Workspace, Settings)> {
    let path = path.canonicalize()?;
    let file = path.is_file();
    let root = if file {
        path.parent()
            .ok_or_else(|| io::Error::other("No parent directory"))?
    } else {
        &path
    };
    if let Some((mut ws, settings)) = Workspace::restore_for(root)? {
        if file {
            let name = path
                .file_name()
                .and_then(|s| s.to_str())
                .ok_or_else(|| io::Error::other("Invalid source name"))?;
            ws.open_file(name)?;
        }
        return Ok((ws, recovered(settings)));
    }
    Ok((open_at(&path)?, defaults))
}

fn initial() -> io::Result<(Workspace, Settings, String)> {
    #[cfg(feature = "gui-tests")]
    if let Some(test) = probe::setup()? {
        return Ok(test);
    }
    initial_path(std::env::args_os().nth(1).map(PathBuf::from))
}

fn initial_path(supplied: Option<PathBuf>) -> io::Result<(Workspace, Settings, String)> {
    let mut note = "Ready  ·  Local trusted projects only".to_owned();
    if let Some(p) = &supplied {
        match load_project(p, Settings::default()) {
            Ok((ws, cfg)) => return Ok((ws, cfg, note)),
            Err(e) => note = format!("Open failed: {e}"),
        }
    }
    match Workspace::restore() {
        Ok(Some((ws, settings))) => {
            if supplied.is_none() {
                note = "Restored workspace".into();
            }
            return Ok((ws, recovered(settings), note));
        }
        Err(e) if supplied.is_none() => note = format!("Session: {e}"),
        _ => {}
    }
    let path = workspace::state_path()?
        .parent()
        .ok_or_else(|| io::Error::other("No local data folder"))?
        .join("Practice");
    fs::create_dir_all(&path)?;
    if let Ok(Some((ws, settings))) = Workspace::restore_for(&path) {
        return Ok((ws, recovered(settings), note));
    }
    let mut ws = open_at(&path)?;
    let mut cfg = Settings::default();
    if ws.tabs.is_empty() {
        ws.create("main.ez", starter("main.ez").into())?;
        cfg.samples = vec![starter_sample()];
        note = "Press F5 to run the example  ·  Expected sum 15".into();
    }
    Ok((ws, cfg, note))
}

impl Studio {
    fn new(ws: Workspace, cfg: Settings, note: String) -> Self {
        let mut app = Self {
            folder: native_path(&ws.root),
            new_file: "main.ez".into(),
            use_template: true,
            cases: client::cases(&ws.root),
            ws,
            cfg,
            case: Default::default(),
            edit: Default::default(),
            result: Default::default(),
            diagnostics: None,
            task: None,
            trace_panel: Default::default(),
            view: View::Editor,
            last_recording: None,
            show_zero_metrics: false,
            revision: 0,
            pending_exit: false,
            discard_session: false,
            #[cfg(feature = "gui-tests")]
            probe: probe::Probe::new(),
            last_scan: Instant::now(),
            scan: None,
            dialog: None,
            note,
            logs: vec![],
            metrics: metrics::Frames::new(),
            show_files: true,
        };
        app.edit.reset();
        if !app.cfg.case.is_empty() {
            app.read_case();
        }
        app
    }
    fn persist(&self) -> io::Result<()> {
        self.ws.session(serde_json::to_value(&self.cfg)?).save()
    }
    fn switch_project(&mut self) -> io::Result<()> {
        if self.task.is_some() {
            return Err(io::Error::other(
                "Stop the current job before opening a workspace",
            ));
        }
        self.persist()?;
        let defaults = Settings {
            compiler: self.cfg.compiler.clone(),
            cxx: self.cfg.cxx.clone(),
            ..Default::default()
        };
        let (ws, cfg) = load_project(Path::new(&self.folder), defaults)?;
        self.ws = ws;
        self.cfg = cfg;
        self.diagnostics = None;
        self.trace_panel = Default::default();
        self.view = View::Editor;
        self.last_recording = None;
        self.folder = native_path(&self.ws.root);
        self.cases = client::cases(&self.ws.root);
        self.case = Default::default();
        self.logs.clear();
        self.scan = None;
        self.changed();
        self.edit.reset();
        if !self.cfg.case.is_empty() {
            self.read_case();
        }
        Ok(())
    }
    fn changed(&mut self) {
        self.revision += 1;
        self.edit.dismiss_completion();
        self.trace_panel.pause();
        self.result = Report::default();
        self.note = if self.task.is_some() {
            "Edited during execution · result will be discarded"
        } else {
            "Ready · previous output cleared"
        }
        .into();
    }
    fn select(&mut self, path: &str) {
        if self.ws.active().is_some_and(|b| b.path == path) {
            self.edit.focus = true;
            return;
        }
        match self.ws.open_file(path) {
            Ok(()) => {
                self.changed();
                self.edit.reset();
            }
            Err(e) => self.note = e.to_string(),
        }
    }
    fn unused_name(&self, stem: &str) -> String {
        (1..)
            .map(|n| {
                if n == 1 {
                    format!("{stem}.ez")
                } else {
                    format!("{stem}{n}.ez")
                }
            })
            .find(|name| {
                !self.ws.files.contains(name) && !self.ws.tabs.iter().any(|b| &b.path == name)
            })
            .unwrap()
    }
    fn new_dialog(&mut self) {
        self.use_template = true;
        self.new_file = self.unused_name("main");
        self.dialog = Some("New file");
    }
    fn range_example(&mut self) -> io::Result<()> {
        self.ws.create(
            &self.unused_name("range-demo"),
            strategy::RANGE_EXAMPLE.into(),
        )?;
        let demo = client::Sample {
            input: strategy::RANGE_INPUT.into(),
            compare: true,
            expected: "20\n".into(),
        };
        let position = self
            .cfg
            .samples
            .iter()
            .position(|s| s.compare && s.input == demo.input && s.expected == demo.expected)
            .unwrap_or_else(|| {
                self.cfg.samples.push(demo);
                self.cfg.samples.len() - 1
            });
        self.cfg.selected = position;
        self.cfg.tab = 0;
        self.changed();
        self.edit.reset();
        self.view = View::Editor;
        self.note = "RangeSum draft ready  ·  Ctrl+Shift+A plan  ·  Ctrl+Shift+K run both".into();
        Ok(())
    }
    fn create_file(&mut self) -> io::Result<()> {
        let body = if self.use_template {
            starter(&self.new_file)
        } else {
            ""
        };
        self.ws.create(&self.new_file, body.into())?;
        let sample = &mut self.cfg.samples[self.cfg.selected];
        if !body.is_empty()
            && !sample.compare
            && sample.input.is_empty()
            && sample.expected.is_empty()
        {
            *sample = starter_sample();
        }
        self.view = View::Editor;
        self.cfg.tab = 0;
        self.changed();
        self.edit.reset();
        Ok(())
    }
    fn save(&mut self) {
        match self.ws.save(self.ws.selected).and_then(|_| self.persist()) {
            Ok(()) => self.note = "Saved".into(),
            Err(e) => self.note = e.to_string(),
        }
    }
    fn read_case(&mut self) {
        self.case = match client::read_case(&self.ws.root, &self.cfg.case) {
            Ok(c) => c,
            Err(e) => {
                self.note = e.to_string();
                Default::default()
            }
        };
    }
    fn start(&mut self, ctx: &egui::Context, action: Action, all: bool) {
        if self.task.is_some() {
            return;
        }
        if action == Action::Doctor {
            self.diagnostics = None;
            self.task = Some(Task::start(
                ctx,
                self.revision,
                action,
                workspace::Snapshot {
                    root: self.ws.root.clone(),
                    buffers: Vec::new(),
                },
                self.ws.fingerprint,
                self.cfg.job("", &self.ws.root),
                None,
            ));
            self.note = "Checking toolchain…".into();
            return;
        }
        if self.ws.tabs.iter().any(|b| b.conflict) {
            self.note = "Resolve external edits before starting".into();
            return;
        }
        let Some(source) = self
            .ws
            .active()
            .map(|b| b.path.as_str())
            .filter(|s| runnable(s))
        else {
            self.note = "Select an ez or C++ solution".into();
            return;
        };
        let mut job = self.cfg.job(source, &self.ws.root);
        self.trace_panel.pause();
        self.view = match action {
            Action::Trace => View::Trace,
            Action::Profile | Action::StaticProfile | Action::Explain | Action::Compare => {
                View::Complexity
            }
            Action::Interact | Action::ReplayInteraction => View::Interactive,
            _ => View::Editor,
        };
        if self.view == View::Complexity && !source.ends_with(".ez") {
            self.note = "Select an ez source to profile".into();
            return;
        }
        if action == Action::ReplayInteraction {
            let Some(log) = &self.last_recording else {
                self.note = "Run the local judge before replaying".into();
                return;
            };
            job.recording = Some(log.clone());
        }
        if action == Action::Trace {
            if !source.ends_with(".ez") {
                self.note = "Select an ez source to trace".into();
                return;
            }
            if let Some(pin) = &self.trace_panel.pin {
                if pin.input != job.input {
                    self.note = "The pinned input differs. Select its sample or unpin.".into();
                    return;
                }
                job.reference = Some(playback::Reference::Pinned(pin.clone()));
            } else if self.cfg.trace_peer == source {
                self.note = "Choose a different reference file or a single run".into();
                return;
            }
        }
        let batch = all.then(|| self.cfg.samples.clone());
        self.task = Some(Task::start(
            ctx,
            self.revision,
            action,
            self.ws.snapshot(),
            self.ws.fingerprint,
            job,
            batch,
        ));
        self.result = Report::default();
        self.note = format!("{action:?} · {source}");
        self.cfg.tab = match action {
            Action::Sample => 0,
            Action::Verify | Action::Stress => 1,
            Action::Replay => 2,
            Action::Export | Action::Build => 3,
            _ => self.cfg.tab,
        };
    }
    fn poll(&mut self, ctx: &egui::Context) {
        if let Some(rx) = &self.scan {
            match rx.try_recv() {
                Ok(value) => {
                    self.scan = None;
                    match value {
                        Ok(s) => {
                            if self.ws.apply_scan(s) {
                                self.changed();
                                self.note = "File changed on disk · check tabs".into();
                            }
                        }
                        Err(e) => {
                            self.changed();
                            self.note = e.to_string();
                        }
                    }
                }
                Err(mpsc::TryRecvError::Disconnected) => self.scan = None,
                Err(_) => {}
            }
        }
        if self.scan.is_none() && self.last_scan.elapsed() > Duration::from_millis(750) {
            let (tx, rx) = mpsc::channel();
            let root = self.ws.root.clone();
            let ui = ctx.clone();
            self.scan = Some(rx);
            self.last_scan = Instant::now();
            thread::spawn(move || {
                let _ = tx.send(workspace::scan(&root));
                ui.request_repaint();
            });
        }
        if let Some(t) = &self.task {
            if let Some(mut r) = t.poll(self.revision) {
                #[cfg(feature = "gui-tests")]
                if let Some(probe) = &mut self.probe {
                    probe.completed(t.revision, self.revision, &r);
                }
                if t.action == Action::Doctor {
                    self.task = None;
                    self.note = r.status.clone();
                    self.diagnostics = Some(r);
                    return;
                }
                if t.action == Action::Build {
                    client::publish_binary(&self.ws.root, &mut r);
                }
                // Only a current job can publish a new recording. Keep the
                // previous one across edits or failed attempts to compile.
                if t.action == Action::Interact && r.interaction.is_some() {
                    self.last_recording = r.recording.take();
                }
                self.logs.push(format!(
                    "{:?}    {}    {:.2}s",
                    t.action,
                    r.verdict,
                    t.started.elapsed().as_secs_f32()
                ));
                if self.logs.len() > 32 {
                    self.logs.remove(0);
                }
                self.task = None;
                self.note = r.status.clone();
                if let Some(session) = r.timeline.as_deref() {
                    self.trace_panel.attach(session);
                }
                if let Some(dir) = &r.directory {
                    self.cases = client::cases(&self.ws.root);
                    if let Some(name) = dir.file_name().and_then(|n| n.to_str()) {
                        self.cfg.case = name.to_owned();
                        self.read_case();
                        self.cfg.tab = 2;
                    }
                }
                self.result = r;
            }
        }
        ctx.request_repaint_after(Duration::from_millis(if self.task.is_some() {
            65
        } else {
            775
        }));
    }
    fn shortcuts(&mut self, ctx: &egui::Context) {
        let key = |m, k| ctx.input_mut(|i| i.consume_key(m, k));
        if key(Modifiers::NONE, Key::Escape) {
            if self.dialog.take().is_none() && !self.edit.dismiss_completion() {
                if let Some(t) = &self.task {
                    t.cancel();
                    self.note = "Stopping…".into();
                }
            }
            return;
        }
        if self.dialog.is_some() {
            return;
        }
        let c = Modifiers::CTRL;
        let shift = c | Modifiers::SHIFT;
        // Match Ctrl+Shift+P before the less specific Ctrl+P.
        for (button, action) in [
            (Key::B, Action::Build),
            (Key::P, Action::Profile),
            (Key::A, Action::Explain),
            (Key::K, Action::Compare),
            (Key::I, Action::Interact),
            (Key::L, Action::ReplayInteraction),
        ] {
            if key(shift, button) {
                self.start(ctx, action, false);
            }
        }
        if key(c, Key::S) {
            self.save();
        }
        if key(c, Key::P) {
            self.dialog = Some("Open workspace");
        }
        if key(c, Key::N) {
            self.new_dialog();
        }
        if key(c, Key::B) {
            self.show_files = !self.show_files;
        }
        if key(c, Key::Tab) && !self.ws.tabs.is_empty() {
            self.ws.selected = (self.ws.selected + 1) % self.ws.tabs.len();
            self.changed();
            self.edit.reset();
        }
        if key(Modifiers::NONE, Key::F8) {
            if let Some((line, _)) = editor::diagnostic(&self.result.stderr) {
                self.view = View::Editor;
                self.edit.jump(line);
            }
        }
        if key(Modifiers::SHIFT, Key::F5) {
            self.start(ctx, Action::Sample, true);
        } else if key(Modifiers::NONE, Key::F5) {
            self.start(ctx, Action::Sample, false);
        }
        if key(Modifiers::NONE, Key::F6) {
            self.start(ctx, Action::Verify, false);
        }
        if key(Modifiers::NONE, Key::F7) {
            self.start(ctx, Action::Stress, false);
        }
        if key(Modifiers::NONE, Key::F9) {
            self.start(ctx, Action::Replay, false);
        }
        if key(Modifiers::NONE, Key::F10) {
            self.start(ctx, Action::Trace, false);
        }
        if self.view == View::Trace {
            if let Some(session) = self.result.timeline.as_deref_mut() {
                self.trace_panel.shortcuts(ctx, session);
            }
        }
        if key(shift, Key::T) {
            self.view = View::Editor;
            self.trace_panel.pause();
            self.cfg.tab = 1;
        }
        if key(shift, Key::R) {
            self.view = View::Editor;
            self.trace_panel.pause();
            self.cfg.tab = 2;
        }
        if key(shift, Key::E) {
            self.start(ctx, Action::Export, false);
        }
    }
}

impl eframe::App for Studio {
    fn raw_input_hook(&mut self, ctx: &egui::Context, raw: &mut egui::RawInput) {
        #[cfg(feature = "gui-tests")]
        if let Some(mut p) = self.probe.take() {
            p.input(self, ctx, raw);
            self.probe = Some(p);
        }
        self.metrics.input(ctx, raw, self.task.is_some());
    }
    fn update(&mut self, ctx: &egui::Context, _: &mut eframe::Frame) {
        self.poll(ctx);
        if !self.discard_session
            && (ctx.input(|i| i.viewport().close_requested()) || self.pending_exit)
        {
            if let Some(t) = &self.task {
                t.cancel();
                self.pending_exit = true;
                ctx.send_viewport_cmd(egui::ViewportCommand::CancelClose);
            } else if let Err(e) = self.persist() {
                self.pending_exit = false;
                ctx.send_viewport_cmd(egui::ViewportCommand::CancelClose);
                self.note = format!("Session not saved: {e}");
                self.dialog = Some("Exit without recovery?");
            } else if self.pending_exit {
                self.pending_exit = false;
                ctx.send_viewport_cmd(egui::ViewportCommand::Close);
            }
        }
        self.shortcuts(ctx);
        self.toolbar(ctx);
        self.bottom(ctx);
        if self.show_files {
            self.files(ctx);
        }
        if self.view == View::Editor {
            self.tools(ctx);
        }
        egui::CentralPanel::default().show(ctx, |ui| {
            if self.view == View::Trace {
                self.trace_view(ui);
            } else if self.view == View::Complexity {
                self.complexity_view(ui);
            } else if self.view == View::Interactive {
                self.interactive_view(ui);
            } else if let Some(b) = self.ws.active_mut() {
                if self.edit.show(ui, &b.path, &mut b.text) {
                    self.metrics.edited(ctx);
                    self.changed();
                }
                self.edit.library.poll(ctx, &self.ws, &self.cfg, self.revision);
            } else {
                ui.vertical_centered(|ui| {
                    ui.add_space(90.);
                    ui.heading("Open a solution to begin");
                    ui.label("Ctrl+P   Open folder     ·     Ctrl+N   New file");
                });
            }
        });
        self.popup(ctx);
        #[cfg(feature = "gui-tests")]
        if let Some(probe) = &self.probe {
            probe.capture_frame(ctx);
        }
    }
    fn on_exit(&mut self, _gl: Option<&eframe::glow::Context>) {
        if !self.discard_session {
            let _ = self.persist();
        }
        self.metrics.finish();
    }
}

fn style(ctx: &egui::Context) {
    let mut v = egui::Visuals::dark();
    v.panel_fill = PANEL;
    v.window_fill = PANEL;
    v.extreme_bg_color = INK;
    v.selection.bg_fill = Color32::from_rgb(32, 93, 114);
    v.selection.stroke.color = Color32::WHITE;
    v.widgets.inactive.bg_fill = Color32::from_rgb(37, 51, 70);
    v.widgets.hovered.bg_fill = Color32::from_rgb(50, 76, 92);
    v.override_text_color = Some(Color32::from_rgb(222, 234, 244));
    ctx.set_visuals(v);
    ctx.style_mut(|s| {
        s.spacing.item_spacing = egui::vec2(7., 7.);
        s.spacing.button_padding = egui::vec2(9., 6.);
        s.spacing.interact_size.y = 25.;
        s.spacing.scroll.floating = false;
    });
    #[cfg(windows)]
    if let Ok(font) = fs::read(r"C:\Windows\Fonts\malgun.ttf") {
        let mut fonts = egui::FontDefinitions::default();
        fonts
            .font_data
            .insert("KR".to_owned(), egui::FontData::from_owned(font).into());
        for names in fonts.families.values_mut() {
            names.push("KR".to_owned());
        }
        ctx.set_fonts(fonts);
    }
}
#[cfg(windows)]
fn windows_renderer(mut opts: eframe::NativeOptions, mode: &str) -> eframe::NativeOptions {
    use eframe::{egui_wgpu::WgpuSetupCreateNew, Renderer};

    if mode.eq_ignore_ascii_case("glow") {
        opts.renderer = Renderer::Glow;
        return opts;
    }
    // Normal DX12 selection ranks surface-compatible GPUs ahead of CPU
    // adapters. Use Windows' FXC without requiring extra DXC libraries.
    opts.renderer = Renderer::Wgpu;
    // DX12 supports mailbox presentation. Prefer the newest completed
    // edit over queueing stale frames. The editor uses mostly solid fills,
    // so skip per-pixel noise in the fragment shader, including on WARP.
    opts.wgpu_options.present_mode = wgpu::PresentMode::Mailbox;
    opts.dithering = false;
    let mut setup = WgpuSetupCreateNew::default();
    setup.instance_descriptor.backends = wgpu::Backends::DX12;
    setup
        .instance_descriptor
        .backend_options
        .dx12
        .shader_compiler = wgpu::Dx12Compiler::Fxc;
    setup.power_preference = wgpu::PowerPreference::HighPerformance;
    if mode.eq_ignore_ascii_case("software") {
        // An explicit software test must not silently pass on real GPU hardware.
        setup.native_adapter_selector = Some(std::sync::Arc::new(|adapters, surface| {
            adapters
                .iter()
                .find(|a| {
                    a.get_info().device_type == wgpu::DeviceType::Cpu
                        && surface.is_none_or(|s| a.is_surface_supported(s))
                })
                .cloned()
                .ok_or_else(|| "No compatible DX12 software adapter".into())
        }));
    }
    opts.wgpu_options.wgpu_setup = setup.into();
    opts
}

#[cfg(all(test, windows))]
#[test]
fn windows_renderer_modes() {
    use eframe::{egui_wgpu::WgpuSetup, Renderer};

    let options = |mode| windows_renderer(eframe::NativeOptions::default(), mode);
    assert!(matches!(options("glow").renderer, Renderer::Glow));
    for mode in ["", "software"] {
        let opts = options(mode);
        assert!(matches!(opts.renderer, Renderer::Wgpu));
        assert_eq!(opts.wgpu_options.present_mode, wgpu::PresentMode::Mailbox);
        assert!(!opts.dithering);
        let WgpuSetup::CreateNew(setup) = opts.wgpu_options.wgpu_setup else {
            panic!("expected eframe to create a new device");
        };
        assert_eq!(setup.instance_descriptor.backends, wgpu::Backends::DX12);
        let selector = setup.native_adapter_selector;
        assert_eq!(selector.is_some(), mode == "software");
        if let Some(select) = selector {
            assert!(select(&[], None).is_err());
        }
    }
}

fn main() -> eframe::Result {
    let (ws, cfg, note) = initial().map_err(|e| eframe::Error::AppCreation(Box::new(e)))?;
    let opts = eframe::NativeOptions {
        viewport: egui::ViewportBuilder::default()
            .with_inner_size([1270., 805.])
            .with_min_inner_size([920., 590.]),
        ..Default::default()
    };
    #[cfg(windows)]
    let opts = windows_renderer(
        opts,
        &std::env::var("EZ_STUDIO_RENDERER").unwrap_or_default(),
    );
    eframe::run_native(
        "ez Studio",
        opts,
        Box::new(move |cc| {
            #[cfg(windows)]
            if std::env::var_os("EZ_STUDIO_RENDERER_DIAGNOSTICS").is_some() {
                if let Some(state) = &cc.wgpu_render_state {
                    let info = state.adapter.get_info();
                    eprintln!(
                        "EZ_STUDIO_RENDERER={:?}/{:?}",
                        info.backend, info.device_type
                    );
                } else {
                    eprintln!("EZ_STUDIO_RENDERER=Glow");
                }
            }
            style(&cc.egui_ctx);
            Ok(Box::new(Studio::new(ws, cfg, note)))
        }),
    )
}
