use super::*;

fn label(ui: &mut egui::Ui, s: &str) {
    ui.label(RichText::new(s).size(12.).color(SOFT).strong());
}
fn field(ui: &mut egui::Ui, k: &str, v: &mut String) -> bool {
    ui.horizontal(|ui| {
        ui.add_sized([79., 23.], egui::Label::new(k));
        ui.add(egui::TextEdit::singleline(v).desired_width(f32::INFINITY))
            .changed()
    })
    .inner
}
fn number(ui: &mut egui::Ui, l: &str, n: &mut u64) -> bool {
    ui.label(l);
    ui.add(egui::DragValue::new(n).speed(1.)).changed()
}
fn view(ui: &mut egui::Ui, id: &str, text: &str, h: f32) {
    label(ui, id);
    egui::Frame::new()
        .fill(INK)
        .inner_margin(8)
        .corner_radius(4)
        .show(ui, |ui| {
            ui.set_min_width(ui.available_width());
            egui::ScrollArea::both()
                .id_salt(id)
                .max_height(h)
                .auto_shrink([false, true])
                .show(ui, |ui| {
                    let mut sample = text;
                    let cut = sample.char_indices().nth(32000).map(|(i, _)| i);
                    if let Some(i) = cut {
                        sample = &sample[..i];
                    }
                    ui.add(
                        egui::Label::new(RichText::new(sample).monospace())
                            .selectable(true)
                            .extend(),
                    );
                    if cut.is_some() {
                        ui.small("Preview limited to 32,000 characters");
                    }
                });
        });
}
impl Studio {
    pub fn toolbar(&mut self, ctx: &egui::Context) {
        egui::TopBottomPanel::top("toolbar")
            .frame(egui::Frame::new().fill(INK).inner_margin(10))
            .show(ctx, |ui| {
                ui.horizontal_wrapped(|ui| {
                    ui.label(RichText::new("ez").size(24.).color(MINT).strong());
                    ui.label(RichText::new("Studio").size(19.).strong());
                    ui.separator();
                    if ui
                        .button("Open")
                        .on_hover_text("Open project  Ctrl+P")
                        .clicked()
                    {
                        self.dialog = Some("Open workspace");
                    }
                    if ui
                        .button("Save")
                        .on_hover_text("Save file  Ctrl+S")
                        .clicked()
                    {
                        self.save();
                    }
                    if ui
                        .button("Tools")
                        .on_hover_text("Check or select the compiler")
                        .clicked()
                    {
                        self.dialog = Some("Toolchain");
                    }
                    ui.separator();
                    let idle = self.task.is_none();
                    if ui
                        .add_enabled(
                            idle,
                            egui::Button::new(RichText::new("Run   F5").strong().color(INK))
                                .fill(MINT),
                        )
                        .clicked()
                    {
                        self.start(ctx, Action::Sample, false);
                    }
                    for (title, act) in [
                        ("Verify   F6", Action::Verify),
                        ("Stress   F7", Action::Stress),
                        ("Replay   F9", Action::Replay),
                        ("Export", Action::Export),
                    ] {
                        if ui.add_enabled(idle, egui::Button::new(title)).clicked() {
                            self.start(ctx, act, false);
                        }
                    }
                    for (view, title, hint) in [
                        (View::Trace, "Trace", "Inspect states and contracts  ·  F10"),
                        (
                            View::Complexity,
                            "Complexity",
                            "Explore bounds and measure a sample  ·  Ctrl+Shift+P",
                        ),
                        (
                            View::Interactive,
                            "Interactive",
                            "Run a local judge  ·  Ctrl+Shift+I",
                        ),
                    ] {
                        if ui
                            .selectable_label(self.view == view, title)
                            .on_hover_text(hint)
                            .clicked()
                        {
                            self.view = if self.view == view {
                                View::Editor
                            } else {
                                view
                            };
                            self.trace_panel.pause();
                        }
                    }
                    if ui
                        .add_enabled(
                            !idle,
                            egui::Button::new(RichText::new("Stop  Esc").color(ALERT)),
                        )
                        .clicked()
                    {
                        if let Some(t) = &self.task {
                            t.cancel();
                            self.note = "Stopping…".into();
                        }
                    }
                    if ui.checkbox(&mut self.cfg.debug, "Debug").changed() {
                        self.changed();
                    }
                });
            });
    }
    pub fn bottom(&mut self, ctx: &egui::Context) {
        egui::TopBottomPanel::bottom("status")
            .exact_height(31.)
            .frame(egui::Frame::new().fill(INK).inner_margin(4))
            .show(ctx, |ui| {
                ui.horizontal(|ui| {
                    if let Some(t) = &self.task {
                        ui.spinner();
                        ui.colored_label(
                            MINT,
                            format!("{:?}   {:.1}s", t.action, t.started.elapsed().as_secs_f32()),
                        );
                    } else {
                        let v = self.result.verdict.as_str();
                        ui.colored_label(
                            if matches!(v, "OK" | "AC" | "") {
                                MINT
                            } else {
                                ALERT
                            },
                            if v.is_empty() { "READY" } else { v },
                        );
                    }
                    ui.separator();
                    ui.with_layout(egui::Layout::right_to_left(egui::Align::Center), |ui| {
                        ui.small(format!(
                            "Ln {}    ·    UTF-8    ·    v{}",
                            self.edit.cursor,
                            env!("CARGO_PKG_VERSION")
                        ));
                        ui.with_layout(egui::Layout::left_to_right(egui::Align::Center), |ui| {
                            ui.add(egui::Label::new(&self.note).truncate())
                                .on_hover_text(&self.note);
                        });
                    });
                });
            });
        egui::TopBottomPanel::bottom("console")
            .resizable(true)
            .default_height(133.)
            .height_range(66.0..=320.)
            .show(ctx, |ui| {
                ui.add_space(3.);
                ui.horizontal(|ui| {
                    label(ui, "OUTPUT");
                    if !self.result.verdict.is_empty() {
                        ui.label(RichText::new(&self.result.status).color(BLUE));
                    }
                    if let Some(a) = self.result.json["shared_headers"]
                        .as_array()
                        .filter(|a| !a.is_empty())
                    {
                        ui.colored_label(ALERT, format!("{} shared header(s)", a.len()))
                            .on_hover_text(format!("{a:?}"));
                    }
                    if let Some(v) = self.result.json["cases"].as_u64() {
                        ui.small(format!("{v} cases"));
                    }
                    if let Some((line, kind)) = editor::diagnostic(&self.result.stderr) {
                        if ui
                            .small_button(RichText::new(format!("{kind} · L{line}")).color(ALERT))
                            .on_hover_text("Go to diagnostic · F8")
                            .clicked()
                        {
                            self.view = View::Editor;
                            self.edit.jump(line);
                        }
                    }
                    ui.with_layout(egui::Layout::right_to_left(egui::Align::Center), |ui| {
                        if ui.small_button("History").clicked() {
                            self.dialog = Some("Run history");
                        }
                        if !self.result.json.is_null() && ui.small_button("JSON").clicked() {
                            self.dialog = Some("Engine report");
                        }
                    });
                });
                ui.separator();
                egui::ScrollArea::both()
                    .id_salt("stdout")
                    .auto_shrink([false, false])
                    .show(ui, |ui| {
                        let r = &self.result;
                        if r.stdout.is_empty() && r.stderr.is_empty() {
                            ui.colored_label(
                                SOFT,
                                if self.task.is_some() {
                                    "Running in a separate process…"
                                } else if r.verdict.is_empty() {
                                    "Run a sample with F5 or choose a judge in Verify."
                                } else {
                                    "No standard output"
                                },
                            );
                        }
                        for (s, c) in [(&r.stdout, MINT), (&r.stderr, ALERT)] {
                            if !s.is_empty() {
                                let end = s.char_indices().nth(16000).map_or(s.len(), |(n, _)| n);
                                ui.add(
                                    egui::Label::new(RichText::new(&s[..end]).monospace().color(c))
                                        .extend()
                                        .selectable(true),
                                );
                                if end < s.len() {
                                    ui.small("Preview limited to 16,000 characters");
                                }
                            }
                        }
                    });
            });
    }

    pub fn files(&mut self, ctx: &egui::Context) {
        egui::SidePanel::left("workspace")
            .default_width(190.)
            .width_range(135.0..=355.)
            .resizable(true)
            .show(ctx, |ui| {
                ui.add_space(6.);
                ui.horizontal(|ui| {
                    label(ui, "WORKSPACE");
                    if ui.small_button("+ New").clicked() {
                        self.new_dialog();
                    }
                });
                ui.add(
                    egui::Label::new(
                        RichText::new(
                            self.ws
                                .root
                                .file_name()
                                .unwrap_or_default()
                                .to_string_lossy(),
                        )
                        .color(MINT)
                        .strong(),
                    )
                    .truncate(),
                )
                .on_hover_text(&self.folder);
                ui.separator();
                let mut choose = None;
                label(ui, "OPEN EDITORS");
                for (i, b) in self.ws.tabs.iter().enumerate() {
                    let sign = if b.conflict {
                        "!  "
                    } else if b.dirty() {
                        "*  "
                    } else {
                        ""
                    };
                    if ui
                        .add(
                            egui::Button::selectable(
                                i == self.ws.selected,
                                format!("{sign}{}", b.path),
                            )
                            .truncate(),
                        )
                        .on_hover_text(&b.path)
                        .clicked()
                    {
                        choose = Some(b.path.clone());
                    }
                }
                if self.ws.active().is_some() {
                    ui.horizontal(|ui| {
                        if ui.small_button("Close").clicked() {
                            if self.ws.close(self.ws.selected, false).is_ok() {
                                self.changed();
                                self.edit.reset();
                            } else {
                                self.dialog = Some("Discard tab?");
                            }
                        }
                        if ui.small_button("Reload").clicked() {
                            self.dialog = Some("Reload from disk?");
                        }
                    });
                }
                ui.separator();
                label(ui, "PROJECT FILES");
                egui::ScrollArea::vertical()
                    .auto_shrink([false, false])
                    .show(ui, |ui| {
                        for file in &self.ws.files {
                            if !(runnable(file)
                                || [
                                    ".hpp", ".h", ".hh", ".hxx", ".inc", ".in", ".out", ".txt",
                                    ".md",
                                ]
                                .iter()
                                .any(|x| file.ends_with(x)))
                            {
                                continue;
                            }
                            let color = if file.ends_with(".ez") {
                                MINT
                            } else if runnable(file) {
                                BLUE
                            } else {
                                SOFT
                            };
                            if ui
                                .add(
                                    egui::Button::new(RichText::new(file).color(color))
                                        .frame(false)
                                        .truncate(),
                                )
                                .on_hover_text(file)
                                .clicked()
                            {
                                choose = Some(file.clone());
                            }
                        }
                    });
                if let Some(f) = choose {
                    self.select(&f);
                }
            });
    }
    pub fn tools(&mut self, ctx: &egui::Context) {
        egui::SidePanel::right("tests")
            .default_width(355.)
            .width_range(310.0..=590.)
            .show(ctx, |ui| {
                ui.add_space(5.);
                ui.horizontal(|ui| {
                    for (i, name) in ["Samples", "Verify", "Cases", "C++"].iter().enumerate() {
                        ui.selectable_value(&mut self.cfg.tab, i, *name);
                    }
                });
                ui.separator();
                egui::ScrollArea::vertical()
                    .id_salt(self.cfg.tab)
                    .auto_shrink([false, false])
                    .show(ui, |ui| match self.cfg.tab {
                        0 => self.samples(ui),
                        1 => self.judge(ui),
                        2 => self.explorer(ui),
                        _ => self.export(ui),
                    });
            });
    }
    fn samples(&mut self, ui: &mut egui::Ui) {
        let mut changed = false;
        ui.horizontal_wrapped(|ui| {
            for i in 0..self.cfg.samples.len() {
                changed |= ui
                    .selectable_value(&mut self.cfg.selected, i, (i + 1).to_string())
                    .changed();
            }
            if ui.small_button("+ Add").clicked() {
                self.cfg.samples.push(Default::default());
                self.cfg.selected = self.cfg.samples.len() - 1;
                changed = true;
            }
            if self.cfg.samples.len() > 1 && ui.small_button("Remove").clicked() {
                self.cfg.samples.remove(self.cfg.selected);
                self.cfg.selected = self.cfg.selected.saturating_sub(1);
                changed = true;
            }
        });
        let s = &mut self.cfg.samples[self.cfg.selected];
        label(ui, "STANDARD INPUT");
        changed |= ui
            .add(
                egui::TextEdit::multiline(&mut s.input)
                    .code_editor()
                    .desired_rows(6)
                    .desired_width(f32::INFINITY),
            )
            .changed();
        changed |= ui
            .checkbox(&mut s.compare, "Compare expected output")
            .changed();
        if s.compare {
            changed |= ui
                .add(
                    egui::TextEdit::multiline(&mut s.expected)
                        .code_editor()
                        .desired_rows(4)
                        .desired_width(f32::INFINITY),
                )
                .changed();
            changed |= ui.checkbox(&mut self.cfg.exact, "Exact bytes").changed();
        }
        if changed {
            self.changed();
        }
        if ui
            .add_enabled(
                self.task.is_none(),
                egui::Button::new("Run all samples    Shift+F5"),
            )
            .clicked()
        {
            self.start(ui.ctx(), Action::Sample, true);
        }
        if let Some(expected) = self.result.json["expected"].as_str() {
            view(ui, "EXPECTED", expected, 100.);
        }
    }
    fn judge(&mut self, ui: &mut egui::Ui) {
        label(ui, "JUDGE  /  WORKSPACE PATHS");
        let c = &mut self.cfg;
        let mut changed = field(ui, "Oracle", &mut c.oracle);
        changed |= field(ui, "Checker", &mut c.checker);
        changed |= field(ui, "Schema", &mut c.schema);
        ui.small(
            "Verify uses the selected sample. Stress needs a schema or an embedded problem block.",
        );
        ui.separator();
        label(ui, "STRESS");
        ui.horizontal_wrapped(|ui| {
            changed |= number(ui, "Seed", &mut c.seed);
            changed |= number(ui, "Trials", &mut c.trials);
        });
        changed |= ui.checkbox(&mut c.boundary, "Boundary cases").changed();
        ui.horizontal_wrapped(|ui| {
            ui.label("Shrink");
            egui::ComboBox::from_id_salt("shape")
                .width(95.)
                .selected_text(if c.shrink.is_empty() {
                    "Off"
                } else {
                    &c.shrink
                })
                .show_ui(ui, |ui| {
                    for name in [
                        "",
                        "array",
                        "graph",
                        "tree",
                        "permutation",
                        "string",
                        "grid",
                        "queries",
                    ] {
                        changed |= ui
                            .selectable_value(
                                &mut c.shrink,
                                name.to_owned(),
                                if name.is_empty() { "Off" } else { name },
                            )
                            .changed();
                    }
                });
            changed |= number(ui, "Budget", &mut c.budget);
        });
        ui.separator();
        label(ui, "LIMITS  /  0 USES DEFAULT");
        ui.horizontal_wrapped(|ui| {
            changed |= number(ui, "ms", &mut c.time_ms);
            changed |= number(ui, "MiB", &mut c.memory_mib);
        });
        if changed {
            self.changed();
        }
        ui.horizontal(|ui| {
            for (act, title) in [
                (Action::Verify, "Verify  F6"),
                (Action::Stress, "Stress  F7"),
            ] {
                if ui
                    .add_enabled(self.task.is_none(), egui::Button::new(title))
                    .clicked()
                {
                    self.start(ui.ctx(), act, false);
                }
            }
        });
    }
    fn explorer(&mut self, ui: &mut egui::Ui) {
        ui.horizontal(|ui| {
            label(ui, "SAVED CASES");
            if ui.small_button("Refresh").clicked() {
                self.cases = client::cases(&self.ws.root);
            }
        });
        let mut change = false;
        egui::ComboBox::from_id_salt("cases")
            .width(ui.available_width() - 12.)
            .selected_text(if self.cfg.case.is_empty() {
                "Select a failure"
            } else {
                &self.cfg.case
            })
            .show_ui(ui, |ui| {
                for p in &self.cases {
                    change |= ui
                        .selectable_value(&mut self.cfg.case, p.clone(), p)
                        .changed();
                }
            });
        if change {
            self.changed();
            self.read_case();
        }
        if self.cfg.case.is_empty() {
            ui.small("Verify or stress a solution to save a failure.");
            return;
        }
        if ui
            .add_enabled(
                self.task.is_none(),
                egui::Button::new("Replay original + reduced   F9"),
            )
            .clicked()
        {
            self.start(ui.ctx(), Action::Replay, false);
        }
        for key in ["original", "reduced_result"] {
            if let Some(v) = self.result.json[key]["verdict"].as_str() {
                ui.colored_label(MINT, format!("{key}  {v}"));
            }
        }
        view(ui, "ORIGINAL INPUT", &self.case.original, 83.);
        view(ui, "REDUCED INPUT", &self.case.reduced, 83.);
        if ui.small_button("Use reduced as new sample").clicked() {
            self.cfg.samples.push(client::Sample {
                input: self.case.reduced.clone(),
                ..Default::default()
            });
            self.cfg.selected = self.cfg.samples.len() - 1;
            self.cfg.tab = 0;
            self.changed();
        }
        view(ui, "FAILURE & HISTORY", &self.case.details, 170.);
    }
    fn export(&mut self, ui: &mut egui::Ui) {
        label(ui, "RELEASE  /  EXECUTABLE");
        if ui
            .add_enabled(
                self.task.is_none(),
                egui::Button::new("Build executable    Ctrl+Shift+B"),
            )
            .on_hover_text("Save a new executable in .ez-export without running it")
            .clicked()
        {
            self.start(ui.ctx(), Action::Build, false);
        }
        if let Some(path) = &self.result.artifact {
            let path = native_path(path);
            ui.add(
                egui::Label::new(RichText::new(&path).color(MINT))
                    .wrap()
                    .selectable(true),
            );
            if ui.small_button("Copy path").clicked() {
                ui.ctx().copy_text(path);
            }
        }
        ui.separator();
        label(ui, "RELEASE  /  C++20");
        if ui
            .add_enabled(
                self.task.is_none(),
                egui::Button::new("Generate    Ctrl+Shift+E"),
            )
            .clicked()
        {
            self.start(ui.ctx(), Action::Export, false);
        }
        let ready = self.task.is_none() && !self.result.cpp.is_empty() && !self.result.debug;
        ui.horizontal_wrapped(|ui| {
            if ui
                .add_enabled(ready, egui::Button::new("Copy C++"))
                .clicked()
            {
                ui.ctx().copy_text(self.result.cpp.clone());
                self.note = "Copied Release C++".into();
            }
            if ui
                .add_enabled(ready, egui::Button::new("Save .cpp"))
                .clicked()
            {
                self.note = match client::save_submission(&self.ws.root, &self.result.cpp) {
                    Ok(p) => format!(
                        "Saved .ez-export/{}",
                        p.file_name().unwrap().to_string_lossy()
                    ),
                    Err(e) => e.to_string(),
                };
            }
        });
        if self.result.debug && !self.result.cpp.is_empty() {
            ui.colored_label(ALERT, "Debug preview · generate Release to submit");
        }
        if !self.result.cpp.is_empty() {
            view(
                ui,
                "SUBMISSION",
                &self.result.cpp,
                ui.available_height().min(480.),
            );
        }
    }
    fn toolchain(&mut self, ui: &mut egui::Ui) {
        let busy = self.task.is_some();
        let mut changed = false;
        let mut check = false;
        ui.label("Leave both fields empty to use the installation defaults.");
        ui.add_enabled_ui(!busy, |ui| {
            for (title, value, hint) in [
                (
                    "ezc",
                    &mut self.cfg.compiler,
                    "Automatic  ·  next to Studio",
                ),
                (
                    "C++20",
                    &mut self.cfg.cxx,
                    "Automatic  ·  bundled, then system",
                ),
            ] {
                ui.horizontal(|ui| {
                    ui.add_sized([64., 24.], egui::Label::new(title));
                    changed |= ui
                        .add(
                            egui::TextEdit::singleline(value)
                                .hint_text(hint)
                                .desired_width(f32::INFINITY),
                        )
                        .changed();
                });
            }
            ui.small("Use absolute paths for trusted custom compilers.");
            ui.horizontal_wrapped(|ui| {
                check = ui.button("Check toolchain").clicked();
                if ui.button("Restore automatic").clicked() {
                    self.cfg.compiler.clear();
                    self.cfg.cxx.clear();
                    changed = true;
                    check = true;
                }
            });
        });
        if changed {
            self.diagnostics = None;
            self.changed();
        }
        if check {
            self.start(ui.ctx(), Action::Doctor, false);
        }
        ui.separator();
        if let Some(t) = &self.task {
            if t.action == Action::Doctor {
                ui.horizontal(|ui| {
                    ui.spinner();
                    ui.label("Checking version, compilation and execution…");
                    if ui.button("Stop").clicked() {
                        t.cancel();
                    }
                });
            } else {
                ui.small("Finish or stop the current job before changing compilers.");
            }
        } else if let Some(d) = &self.diagnostics {
            let ready = d.verdict == "OK";
            ui.horizontal_wrapped(|ui| {
                ui.colored_label(
                    if ready { MINT } else { ALERT },
                    RichText::new(&d.status).strong(),
                );
                if let Some(name) = d.json["source"].as_str() {
                    ui.label(name);
                }
            });
            for field in ["version", "path"] {
                if let Some(v) = d.json[field].as_str().filter(|s| !s.is_empty()) {
                    ui.add(egui::Label::new(RichText::new(v).monospace()).truncate())
                        .on_hover_text(v);
                }
            }
            if let Some(checks) = d.json["checks"].as_object() {
                ui.horizontal_wrapped(|ui| {
                    for (key, title) in [
                        ("version", "Version"),
                        ("cpp20", "C++20"),
                        ("int128", "__int128"),
                        ("run", "Execution"),
                    ] {
                        let ok = checks.get(key).and_then(|v| v.as_bool()) == Some(true);
                        ui.colored_label(
                            if ok { MINT } else { ALERT },
                            format!("{}  {title}", if ok { "✓" } else { "–" }),
                        );
                    }
                });
            }
            if !ready {
                egui::ScrollArea::vertical().max_height(110.).show(ui, |ui| {
                    if !d.stderr.is_empty() { ui.label(&d.stderr); }
                    ui.small("Restore automatic selection. If files are missing, rerun the Full installer or extract the complete portable archive.");
                });
            }
        } else {
            ui.small("Check the compiler without building your project.");
        }
        ui.separator();
        if ui
            .add_enabled(
                !busy,
                egui::Checkbox::new(&mut self.cfg.opt, "Enable safe IR optimizations"),
            )
            .changed()
        {
            self.changed();
        }
        ui.small("Use trusted local code and compilers only.");
        ui.label("Ctrl+P  Folder   ·   Ctrl+N  New   ·   Ctrl+Tab  Switch   ·   Ctrl+B  Sidebar");
        ui.label("F8  Diagnostic   ·   Ctrl+PgUp / PgDn  Code pages   ·   Esc  Cancel");
        ui.label("Ctrl+Space  Library and completion   ·   Ctrl+Shift+A  Plan   ·   Ctrl+Shift+K  Run both");
        ui.label("F10  Trace   ·   F11  First difference   ·   Space  Play or pause");
    }
    pub fn popup(&mut self, ctx: &egui::Context) {
        let Some(name) = self.dialog else { return };
        let mut close = false;
        egui::Modal::new(egui::Id::new(("dialog", name))).show(ctx, |ui| {
            ui.set_width(490.);
            ui.heading(name);
            match name {
                "Open workspace" | "New file" => {
                    let open = name == "Open workspace";
                    ui.label(if open {
                        "Local folder or source file"
                    } else {
                        "Relative path including .ez, .cpp or .hpp"
                    });
                    if !open {
                        ui.horizontal(|ui| {
                            for (ext, title) in [("ez", "ez"), ("cpp", "C++20")] {
                                let p = Path::new(&self.new_file);
                                let selected =
                                    self.use_template && p.extension().is_some_and(|x| x == ext);
                                if ui.selectable_label(selected, title).clicked() {
                                    self.new_file =
                                        p.with_extension(ext).to_string_lossy().into_owned();
                                    self.use_template = true;
                                }
                            }
                            if ui.selectable_label(!self.use_template, "Blank").clicked() {
                                self.use_template = false;
                            }
                        });
                        if self.use_template && runnable(&self.new_file) {
                            ui.small("Starter program   ·   Read integers and print their sum");
                        }
                    }
                    let path = if open {
                        &mut self.folder
                    } else {
                        &mut self.new_file
                    };
                    let field =
                        ui.add(egui::TextEdit::singleline(path).desired_width(f32::INFINITY));
                    if !field.has_focus() && !field.lost_focus() {
                        field.request_focus();
                    }
                    if ui.button(if open { "Open" } else { "Create" }).clicked()
                        || ui.input(|i| i.key_pressed(Key::Enter))
                    {
                        let result = if open {
                            self.switch_project()
                        } else {
                            self.create_file()
                        };
                        match result {
                            Ok(()) => close = true,
                            Err(e) => self.note = e.to_string(),
                        }
                    }
                    ui.small(&self.note);
                }
                "Toolchain" => self.toolchain(ui),
                "Run history" => {
                    for msg in self.logs.iter().rev().take(12) {
                        ui.monospace(msg);
                    }
                }
                "Engine report" => {
                    let text = serde_json::to_string_pretty(&self.result.json).unwrap_or_default();
                    let title = if self.result.timeline.is_some() {
                        "TRACE SUMMARY"
                    } else {
                        "CLI JSON"
                    };
                    view(ui, title, &text, 420.);
                }
                "Exit without recovery?" => {
                    ui.label(&self.note);
                    if ui.button("Exit anyway").clicked() {
                        self.discard_session = true;
                        ctx.send_viewport_cmd(egui::ViewportCommand::Close);
                        close = true;
                    }
                }
                _ => {
                    ui.label("Discard changes to this tab?");
                    if let Some(tab) = self.ws.active() {
                        ui.monospace(&tab.path);
                    }
                    if ui.button("Discard edits").clicked() {
                        let result = if name == "Discard tab?" {
                            self.ws.close(self.ws.selected, true)
                        } else {
                            self.ws.reload(self.ws.selected)
                        };
                        match result {
                            Ok(()) => {
                                self.changed();
                                self.edit.reset();
                                close = true;
                            }
                            Err(e) => self.note = e.to_string(),
                        }
                    }
                    ui.small(&self.note);
                }
            }
            if ui.button("Close    Esc").clicked() {
                close = true;
            }
        });
        if close {
            self.dialog = None;
        }
    }
}
