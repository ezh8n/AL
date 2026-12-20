//! Local complexity and protocol tools share the editor's active file,
//! workspace snapshot, resource controls and cancellation lifecycle.
use super::*;
use analysis::{Interaction, Judge, Metric, Profile, Protocol};

fn run_button(ui: &mut egui::Ui, enabled: bool, text: &str, shortcut: &str) -> bool {
    ui.add_enabled(
        enabled,
        egui::Button::new(RichText::new(text).color(INK).strong()).fill(MINT),
    )
    .on_hover_text(shortcut)
    .clicked()
}

fn card() -> egui::Frame {
    egui::Frame::new()
        .fill(INK)
        .inner_margin(12)
        .corner_radius(6)
}

fn bound_label(metric: &Metric) -> RichText {
    match metric.upper {
        Some(bound) => RichText::new(bound.to_string()).color(BLUE),
        None => RichText::new("unknown").color(ALERT),
    }
    .monospace()
}

fn metrics(ui: &mut egui::Ui, profile: &Profile, show_zero: &mut bool) {
    if !profile.dp.is_empty() {
        ui.strong("DP strategy");
        card().show(ui, |ui| {
            ui.set_min_width(ui.available_width());
            for (i, decision) in profile.dp.iter().enumerate() {
                if i != 0 {
                    ui.separator();
                }
                ui.horizontal_wrapped(|ui| {
                    ui.monospace(&decision.name);
                    ui.small(format!("Line {}", decision.line));
                    ui.separator();
                    ui.colored_label(BLUE, format!("Requested   {}", decision.requested));
                    let changed = decision.requested != decision.selected;
                    ui.colored_label(
                        if changed { ALERT } else { MINT },
                        format!("Selected   {}", decision.selected),
                    );
                });
                ui.label(&decision.reason);
            }
        });
    }
    let unknown = profile.metrics.iter().filter(|m| m.upper.is_none()).count();
    let zero = |m: &Metric| m.upper == Some(0) && m.actual.unwrap_or_default() == 0;
    let zeros = profile.metrics.iter().filter(|m| zero(m)).count();
    let can_hide = zeros != 0 && zeros != profile.metrics.len();
    ui.horizontal_wrapped(|ui| {
        ui.strong(if profile.static_only {
            "Static analysis"
        } else {
            "Sample measurement"
        });
        ui.label(format!("{} metrics", profile.metrics.len()));
        ui.separator();
        ui.colored_label(BLUE, format!("{} bounded", profile.metrics.len() - unknown));
        if unknown > 0 {
            ui.colored_label(ALERT, format!("{unknown} unknown"));
        }
        if can_hide {
            ui.separator();
            ui.checkbox(show_zero, format!("Show {zeros} zero bounds"));
        }
    });
    card().show(ui, |ui| {
        ui.set_min_width(ui.available_width());
        ui.columns(4, |cols| {
            for (col, title) in
                cols.iter_mut()
                    .zip(["METRIC", "STATIC UPPER", "ACTUAL", "SHARE OF UPPER"])
            {
                col.colored_label(SOFT, RichText::new(title).small().strong());
            }
        });
        ui.separator();
        for m in &profile.metrics {
            if can_hide && !*show_zero && zero(m) {
                continue;
            }
            ui.columns(4, |cols| {
                cols[0]
                    .add(egui::Label::new(&m.name).truncate())
                    .on_hover_text(&m.name);
                cols[1].label(bound_label(m));
                if let Some(n) = m.actual {
                    cols[2].label(RichText::new(n.to_string()).monospace().color(MINT));
                } else {
                    cols[2].small("Not measured");
                }
                match (m.upper, m.actual) {
                    (Some(upper), Some(n)) if n > upper => {
                        cols[3].colored_label(ALERT, "Over bound");
                    }
                    (Some(upper), Some(n)) if upper > 0 => {
                        let fraction = n as f64 / upper as f64;
                        cols[3].add(
                            egui::ProgressBar::new(fraction as f32)
                                .fill(egui::Color32::from_rgb(33, 111, 99))
                                .text(format!("{:.1}%", fraction * 100.)),
                        );
                    }
                    _ => {
                        cols[3].colored_label(SOFT, "—");
                    }
                }
            });
        }
    });
    if !profile.assumptions.is_empty() {
        ui.add_space(4.);
        ui.strong("Assumptions");
        for item in &profile.assumptions {
            ui.label(format!("•  {item}"));
        }
    }
    ui.small(
        "Unknown means the analyzer could not establish a bound. Measurements describe one input.",
    );
}

fn settings(ui: &mut egui::Ui, judge: &mut Judge) -> bool {
    let mut changed = false;
    ui.horizontal_wrapped(|ui| {
        let old = judge.protocol;
        for (id, name) in [
            (Protocol::Cf1167b, "CF 1167B"),
            (Protocol::Sphinx, "ICPC Sphinx"),
        ] {
            changed |= ui.selectable_value(&mut judge.protocol, id, name).changed();
        }
        if judge.protocol != old {
            judge.hidden.clear();
            judge.lie = false;
        }
        ui.separator();
        ui.label("Seed");
        changed |= ui.add(egui::DragValue::new(&mut judge.seed)).changed();
        ui.label("Hidden");
        changed |= ui
            .add(
                egui::TextEdit::singleline(&mut judge.hidden)
                    .desired_width(140.)
                    .hint_text("Use seed"),
            )
            .on_hover_text(match judge.protocol {
                Protocol::Cf1167b => "Optional permutation, e.g. 4,8,15,16,23,42",
                Protocol::Sphinx => "Optional triple, e.g. 1,2,3",
            })
            .changed();
    });
    ui.horizontal_wrapped(|ui| {
        ui.label("Delay (ms)");
        changed |= ui
            .add(egui::DragValue::new(&mut judge.delay_ms).range(0..=60_000))
            .changed();
        ui.label("Idle (ms)");
        changed |= ui
            .add(egui::DragValue::new(&mut judge.idle_ms).range(1..=60_000))
            .changed();
        if judge.protocol == Protocol::Sphinx {
            ui.separator();
            changed |= ui.checkbox(&mut judge.lie, "Override one reply").changed();
            if judge.lie {
                ui.label("Turn");
                changed |= ui
                    .add(egui::DragValue::new(&mut judge.lie_at).range(1..=5))
                    .changed();
                ui.label("Reply");
                changed |= ui
                    .add(egui::DragValue::new(&mut judge.lie_value).range(0..=100_000))
                    .changed();
            }
        }
    });
    changed
}

fn details(ui: &mut egui::Ui, report: &Interaction, json: &serde_json::Value) {
    ui.collapsing("Judge state, limits and process exits", |ui| {
        ui.horizontal_wrapped(|ui| {
            if let Some(seed) = report.seed {
                ui.label(format!("Seed   {seed}"));
            }
            if let Some(hidden) = &report.hidden {
                ui.label(format!("Hidden   {hidden:?}"));
            }
            if let Some(delay) = report.delay_ms {
                ui.label(format!("Delay   {delay} ms"));
            }
            if let (Some(at @ 1..), Some(value)) = (report.lie_at, report.lie_value) {
                ui.label(format!("Reply at turn {at}   {value}"));
            }
        });
        ui.horizontal_wrapped(|ui| {
            for (field, label) in [
                ("time_ms", "Time (ms)"),
                ("memory_bytes", "Memory (B)"),
                ("output_bytes", "Output (B)"),
            ] {
                if let Some(n) = json[field].as_u64() {
                    ui.label(format!("{label}   {n}"));
                }
            }
        });
        for (name, child) in [("Solution", &report.solution), ("Judge", &report.judge)] {
            if let Some(child) = child {
                ui.monospace(format!(
                    "{name:<9} {}   exit {}   {} µs   peak {} B",
                    child.status, child.exit, child.wall_us, child.peak_bytes
                ));
            }
        }
    });
}

fn messages(ui: &mut egui::Ui, report: &Interaction, verdict: &str, json: &serde_json::Value) {
    let good = verdict == "AC";
    ui.horizontal_wrapped(|ui| {
        ui.colored_label(
            if good { MINT } else { ALERT },
            RichText::new(verdict).strong().size(18.),
        );
        ui.strong(if report.replay {
            "Replay"
        } else {
            "Local judge"
        });
        ui.label(report.protocol.name());
        ui.separator();
        ui.label(format!("{} / {} queries", report.queries, report.limit));
        ui.separator();
        ui.label(format!("{} messages", report.messages.len()));
        if report.truncated {
            ui.colored_label(ALERT, "Truncated");
        }
        if report.turn > 0 {
            ui.colored_label(ALERT, format!("Turn {}", report.turn));
        }
    });
    if !report.reason.is_empty() {
        ui.label(&report.reason);
    }
    details(ui, report, json);
    if verdict == "MISMATCH" || !report.expected.is_empty() || !report.actual.is_empty() {
        card().show(ui, |ui| {
            ui.set_min_width(ui.available_width());
            ui.colored_label(ALERT, format!("First difference  ·  turn {}", report.turn));
            ui.columns(2, |cols| {
                for (col, (label, line)) in cols
                    .iter_mut()
                    .zip([("Expected", &report.expected), ("Actual", &report.actual)])
                {
                    col.small(label);
                    col.add(
                        egui::Label::new(RichText::new(format!("{line:?}")).monospace()).wrap(),
                    );
                }
            });
        });
    }
    if report.messages.is_empty() {
        ui.small("No messages were exchanged.");
        return;
    }
    card().show(ui, |ui| {
        ui.set_min_width(ui.available_width());
        ui.horizontal(|ui| {
            ui.strong("Transcript");
            ui.separator();
            ui.small("Turn   ·   direction   ·   message");
            ui.with_layout(egui::Layout::right_to_left(egui::Align::Center), |ui| {
                ui.small("Bytes   /   time (µs)   /   delivery (µs)");
            });
        });
        ui.separator();
        egui::ScrollArea::vertical()
            .id_salt("messages")
            .max_height(ui.available_height().clamp(155., 540.))
            .show_rows(ui, 25., report.messages.len(), |ui, rows| {
                for i in rows {
                    let m = &report.messages[i];
                    let delivery = match m.delivered {
                        Some(false) => "—".into(),
                        _ => m.delivery_us.to_string(),
                    };
                    let (name, color) = if m.from == "judge" {
                        ("←  Judge", BLUE)
                    } else {
                        ("→  Solution", MINT)
                    };
                    ui.horizontal(|ui| {
                        let marked = report.turn != 0 && report.turn == m.turn;
                        ui.colored_label(
                            if marked { ALERT } else { SOFT },
                            RichText::new(format!("{:>2}", m.turn)).monospace(),
                        );
                        ui.add_sized(
                            [86., 25.],
                            egui::Label::new(RichText::new(name).color(color).strong()),
                        );
                        ui.with_layout(egui::Layout::right_to_left(egui::Align::Center), |ui| {
                            ui.label(
                                RichText::new(format!(
                                    "{:>5}   {:>9}   {:>9}",
                                    m.bytes.unwrap_or(m.text.len() as u64),
                                    m.at_us,
                                    delivery
                                ))
                                .color(SOFT)
                                .monospace(),
                            ).on_hover_text("Message bytes, time and delivery in µs. A dash means no delivery was recorded.");
                            ui.with_layout(
                                egui::Layout::left_to_right(egui::Align::Center),
                                |ui| {
                                    let text = format!("{:?}", m.text);
                                    ui.add(
                                        egui::Label::new(RichText::new(&text).monospace())
                                            .truncate(),
                                    )
                                    .on_hover_text(text);
                                },
                            );
                        });
                    });
                }
            });
    });
}

impl Studio {
    fn heading(&mut self, ui: &mut egui::Ui, title: &str, ez_only: bool) -> bool {
        let source = self.ws.active().map(|b| b.path.as_str()).unwrap_or("");
        let valid = if ez_only {
            source.ends_with(".ez")
        } else {
            runnable(source)
        };
        ui.horizontal(|ui| {
            if ui.button("Editor").clicked() {
                self.view = View::Editor;
            }
            ui.heading(title);
            ui.separator();
            if valid {
                ui.add(egui::Label::new(RichText::new(source).color(BLUE)).truncate())
                    .on_hover_text(source);
            } else {
                ui.colored_label(
                    ALERT,
                    if ez_only {
                        "Select an ez solution"
                    } else {
                        "Select an ez or C++ solution"
                    },
                );
            }
        });
        valid && self.task.is_none()
    }

    pub fn complexity_view(&mut self, ui: &mut egui::Ui) {
        egui::ScrollArea::vertical().id_salt("complexity").auto_shrink([false,false]).show(ui, |ui| {
            let ready = self.heading(ui, "Complexity Explorer", true);
            let mut changed = false;
            let mut action = None;
            ui.horizontal_wrapped(|ui| {
                egui::ComboBox::from_id_salt("profile-sample").width(90.)
                    .selected_text(format!("Sample {}", self.cfg.selected + 1)).show_ui(ui, |ui| {
                        for i in 0..self.cfg.samples.len() {
                            changed |= ui.selectable_value(&mut self.cfg.selected, i, format!("Sample {}", i+1)).changed();
                        }
                    });
                if run_button(ui, ready, "Measure sample", "Ctrl+Shift+P") {
                    action = Some(Action::Profile);
                }
                if ui.add_enabled(ready, egui::Button::new("Static only")).on_hover_text("Analyze without running the program").clicked() {
                    action = Some(Action::StaticProfile);
                }
                if ui.add_enabled(ready, egui::Button::new("Plan")).on_hover_text("Ctrl+Shift+A · Explain and compare strategies and generated C++ without execution").clicked() {
                    action = Some(Action::Explain);
                }
                if ui.add_enabled(ready, egui::Button::new("Run both")).on_hover_text("Ctrl+Shift+K · Run the reference and selected strategy on this sample").clicked() {
                    action = Some(Action::Compare);
                }
                if ui.add_enabled(self.task.is_none(), egui::Button::new("New RangeSum demo")).on_hover_text("Open an unsaved example and add its sample. Existing files and samples are kept.").clicked() {
                    if let Err(e)=self.range_example() {
                        self.note=e.to_string();
                    }
                }
                let sample = &self.cfg.samples[self.cfg.selected].input;
                ui.small(format!("Input   {}", sample.lines().next().unwrap_or("").chars().take(56).collect::<String>()));
            });
            if changed { self.changed(); }
            if let Some(action) = action { self.start(ui.ctx(), action, false); }
            ui.separator();
            if let Some(pair) = &self.result.comparison {
                if !self.result.stderr.is_empty() {
                    ui.collapsing("Run diagnostics", |ui| {ui.monospace(&self.result.stderr);});
                }
                if let Some(line)=strategy::show(ui,pair).filter(|&line| self.ws.active().is_some_and(|b| {
                    !b.conflict && pair.allows_jump(&b.path,&b.text,line)
                })){
                    self.view=View::Editor;
                    self.edit.jump(line);
                }
            } else if let Some(profile) = &self.result.profile {
                metrics(ui, profile, &mut self.show_zero_metrics);
            } else if self.task.is_some() {
                ui.spinner();
            } else if !self.result.stderr.is_empty() {
                ui.colored_label(ALERT,&self.result.status);
                ui.monospace(&self.result.stderr);
            } else {
                ui.label("Plan shows the compiler's decisions and generated C++ without running the solution.");
                ui.label("Run both compares the reference and selected outputs on the current sample.");
                ui.small("Edit inputs under Editor → Samples. Use Verify to set time and memory limits.");
            }
        });
    }

    pub fn interactive_view(&mut self, ui: &mut egui::Ui) {
        egui::ScrollArea::vertical().id_salt("interactive").auto_shrink([false,false]).show(ui, |ui| {
            let ready = self.heading(ui, "Interactive", false);
            if settings(ui, &mut self.cfg.judge) { self.changed(); }
            let mut action = None;
            ui.horizontal_wrapped(|ui| {
                if run_button(ui, ready, "Run judge", "Ctrl+Shift+I") {
                    action = Some(Action::Interact);
                }
                if ui.add_enabled(ready && self.last_recording.is_some(), egui::Button::new("Replay last"))
                    .on_hover_text("Ctrl+Shift+L  ·  Run the current solution against recorded messages").clicked() {
                    action = Some(Action::ReplayInteraction);
                }
                if let Some(log) = &self.last_recording {
                    ui.small(format!("Recorded   {}  ·  {}  ·  {}", log.source, log.protocol.name(), log.verdict));
                } else {
                    ui.small("No recording in this session");
                }
            });
            if let Some(action) = action { self.start(ui.ctx(), action, false); }
            ui.separator();
            if let Some(report) = &self.result.interaction {
                messages(ui, report, &self.result.verdict, &self.result.json);
            } else if self.task.is_some() {
                ui.spinner();
            } else {
                ui.label("Run a local judge. Leave Hidden empty to generate a case from the seed.");
                ui.small("Replay uses the last recording and current code. New judge settings only apply to a fresh run.");
                ui.small("Time and memory limits come from Editor → Verify. The idle timeout applies to both runs and replays.");
            }
        });
    }
}
