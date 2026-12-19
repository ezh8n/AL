//! The trace workspace replaces the editor pane while the player is open.
use super::*;
use crate::{
    playback::{Capture, Mode, Session},
    trace::{Event, MatchKind, Row, State},
};
use std::sync::Arc;

#[derive(Default, Clone, Copy, PartialEq, Eq)]
enum Inspector {
    #[default]
    State,
    Events,
    Contracts,
}

#[derive(Default)]
pub struct Panel {
    pub pin: Option<Arc<Capture>>,
    next: Option<Instant>,
    inspector: Inspector,
}

impl Panel {
    pub fn playing(&self) -> bool {
        self.next.is_some()
    }

    pub fn attach(&mut self, session: &Session) {
        self.pause();
        self.inspector = if std::iter::once(&session.left)
            .chain(session.right.iter())
            .any(|c| {
                c.trace.limit == 0 || c.trace.contracts.iter().any(|item| item.status == "failed")
            }) {
            Inspector::Contracts
        } else {
            Inspector::State
        };
    }

    pub fn pause(&mut self) {
        self.next = None;
    }

    fn play_pause(&mut self, session: &mut Session) {
        if self.playing() || session.end() == 0 {
            self.pause();
        } else {
            if session.cursor == session.end() {
                session.seek(0);
            }
            self.next = Some(Instant::now());
        }
    }

    pub fn shortcuts(&mut self, ctx: &egui::Context, session: &mut Session) {
        let key = |k| ctx.input_mut(|i| i.consume_key(Modifiers::NONE, k));
        if key(Key::F11) {
            self.pause();
            session.first_difference();
        }
        if ctx.wants_keyboard_input() {
            return;
        }
        if key(Key::Space) {
            self.play_pause(session);
        }
        let target = if key(Key::ArrowLeft) {
            session.cursor.saturating_sub(1)
        } else if key(Key::ArrowRight) {
            session.cursor + 1
        } else if key(Key::Home) {
            0
        } else if key(Key::End) {
            session.end()
        } else {
            return;
        };
        self.pause();
        session.seek(target);
    }

    fn controls(&mut self, ui: &mut egui::Ui, session: &mut Session) {
        if let Some(next) = self.next {
            let now = Instant::now();
            if now >= next {
                session.seek(session.cursor + 1);
                self.next =
                    (session.cursor < session.end()).then(|| now + Duration::from_millis(400));
            }
            if let Some(at) = self.next {
                ui.ctx()
                    .request_repaint_after(at.saturating_duration_since(now));
            }
        }
        let mut jump = None;
        if let Some(c) = &session.comparison {
            ui.horizontal_wrapped(|ui| {
                let (label, color) = match c.equal {
                    Some(true) => ("Observations match", MINT),
                    Some(false) => ("Divergence", ALERT),
                    None if c.rows.is_empty() => ("No observations", SOFT),
                    None => ("Incomplete comparison", ALERT),
                };
                ui.label(RichText::new(label).strong().color(color));
                ui.label(format!("{} compared", c.compared));
                for (count, label) in [
                    (
                        c.differences,
                        if c.differences == 1 {
                            "value difference"
                        } else {
                            "value differences"
                        },
                    ),
                    (c.reordered, "reordered"),
                    (c.unmatched, "unmatched"),
                    (c.unavailable, "unconfirmed"),
                ] {
                    if count > 0 {
                        ui.colored_label(ALERT, format!("{count} {label}"));
                    }
                }
            });
            if !c.rows.is_empty() {
                ui.horizontal_wrapped(|ui| {
                    for (label, idx) in [
                        ("First difference  F11", c.first_difference),
                        ("First value change", c.first_value_difference),
                        ("First unmatched", c.first_unmatched),
                        ("Rejoin", session.rejoin),
                    ] {
                        if ui
                            .add_enabled(idx.is_some(), egui::Button::new(label))
                            .on_hover_text(if label == "Rejoin" {
                                "First matching observation after the initial divergence"
                            } else {
                                "Seek both runs to the same named observation"
                            })
                            .clicked()
                        {
                            jump = idx;
                        }
                    }
                });
            }
        }
        if let Some(i) = jump {
            self.pause();
            session.observation(i);
        }

        ui.horizontal_wrapped(|ui| {
            if session.right.is_some() {
                for (mode, label) in [
                    (Mode::Observations, "Aligned"),
                    (Mode::Left, "A events"),
                    (Mode::Right, "B events"),
                ] {
                    if mode == Mode::Observations
                        && session
                            .comparison
                            .as_ref()
                            .is_none_or(|c| c.rows.is_empty())
                    {
                        continue;
                    }
                    if ui.selectable_label(session.mode == mode, label).clicked() {
                        self.pause();
                        session.select_mode(mode);
                    }
                }
                ui.separator();
            }
            let end = session.end();
            if ui
                .add_enabled(
                    end > 0,
                    egui::Button::new(if self.next.is_some() { "Pause" } else { "Play" }),
                )
                .on_hover_text("Space")
                .clicked()
            {
                self.play_pause(session);
            }
            let mut pos = session.cursor;
            if ui.add_enabled(pos > 0, egui::Button::new("Prev")).clicked() {
                pos = pos.saturating_sub(1);
            }
            if ui
                .add_enabled(pos < end, egui::Button::new("Next"))
                .clicked()
            {
                pos += 1;
            }
            ui.add_enabled(
                end > 0,
                egui::Slider::new(&mut pos, 0..=end).show_value(false),
            );
            ui.add(egui::DragValue::new(&mut pos).range(0..=end));
            ui.monospace(format!("/ {end}"));
            if pos != session.cursor {
                self.pause();
                session.seek(pos);
            }
        });
        ui.horizontal_wrapped(|ui| {
            for (tab, title) in [
                (Inspector::State, "State"),
                (Inspector::Events, "Events"),
                (Inspector::Contracts, "Contracts"),
            ] {
                ui.selectable_value(&mut self.inspector, tab, title);
            }
            ui.separator();
            if self.inspector == Inspector::Contracts {
                ui.small("Evidence for the whole run");
            } else if let Some(row) = row_at(session) {
                let (text, color) = row_label(row);
                ui.colored_label(color, format!("{text}  ·  occurrence {}", row.occurrence));
            } else if session.cursor == 0 {
                ui.small("Initial state");
            } else if session.right.is_some() {
                ui.small("Independent positions");
            }
        });
    }
}

fn row_at(s: &Session) -> Option<&Row> {
    if s.mode != Mode::Observations {
        return None;
    }
    s.comparison.as_ref()?.rows.get(s.cursor.checked_sub(1)?)
}

fn row_label(row: &Row) -> (&'static str, Color32) {
    if row.unavailable {
        return ("Unconfirmed · incomplete peer", ALERT);
    }
    if row.reordered {
        return (
            if row.kind == MatchKind::Different {
                "Order and value differ"
            } else {
                "Order differs"
            },
            ALERT,
        );
    }
    match row.kind {
        MatchKind::Equal => ("Equal", MINT),
        MatchKind::Different => ("Values differ", ALERT),
        MatchKind::LeftOnly => ("Only in A", ALERT),
        MatchKind::RightOnly => ("Only in B", ALERT),
    }
}

fn delta(event: &Event) -> String {
    let before = event
        .before
        .map_or_else(|| "–".to_owned(), |v| v.to_string());
    format!(
        "{}[{}]   {} → {}",
        event.object, event.key, before, event.after
    )
}

fn state_rows(ui: &mut egui::Ui, state: &State, event: Option<&Event>, height: f32) {
    let count = state.observations.len()
        + state
            .tracks
            .values()
            .map(|cells| cells.len())
            .sum::<usize>();
    if count == 0 {
        ui.small("No values recorded at this position.");
        return;
    }
    let observations = state
        .observations
        .iter()
        .map(|(name, value)| (name, None, value));
    let tracks = state.tracks.iter().flat_map(|(name, cells)| {
        cells
            .iter()
            .map(move |(&key, value)| (name, Some(key), value))
    });
    egui::ScrollArea::vertical()
        .id_salt("state")
        .max_height(height)
        .show_rows(ui, 21., count, |ui, rows| {
            for (name, key, value) in observations.chain(tracks).skip(rows.start).take(rows.len()) {
                let current = event.is_some_and(|e| {
                    &e.object == name
                        && if e.kind == "observe" {
                            key.is_none()
                        } else {
                            key == Some(e.key)
                        }
                });
                let title =
                    key.map_or_else(|| format!("observe  {name}"), |k| format!("{name}[{k}]"));
                ui.allocate_ui_with_layout(
                    egui::vec2(ui.available_width(), 21.),
                    egui::Layout::right_to_left(egui::Align::Center),
                    |ui| {
                        let color = if current { MINT } else { Color32::WHITE };
                        ui.label(RichText::new(value.to_string()).monospace().color(color));
                        ui.with_layout(egui::Layout::left_to_right(egui::Align::Center), |ui| {
                            ui.add(
                                egui::Label::new(
                                    RichText::new(&title).monospace().color(if current {
                                        MINT
                                    } else {
                                        SOFT
                                    }),
                                )
                                .truncate(),
                            )
                            .on_hover_text(title);
                        });
                    },
                );
            }
        });
}

fn side(ui: &mut egui::Ui, s: &Session, side: usize, inspector: Inspector) -> Option<usize> {
    let (tag, item) = if side == 0 {
        ("A", &s.left)
    } else {
        ("B", s.right.as_ref()?)
    };
    let trace = &item.trace;
    let applied = s.applied[side];
    let event = applied.checked_sub(1).and_then(|i| trace.events.get(i));
    let held = row_at(s).is_some_and(|r| {
        if side == 0 {
            r.left.is_none()
        } else {
            r.right.is_none()
        }
    });
    let mut clicked = None;
    egui::Frame::new()
        .fill(INK)
        .inner_margin(10)
        .corner_radius(6)
        .show(ui, |ui| {
            ui.set_min_width(ui.available_width());
            ui.horizontal(|ui| {
                ui.label(
                    RichText::new(tag)
                        .strong()
                        .color(if side == 0 { MINT } else { BLUE }),
                );
                if side == 1 && s.pinned {
                    ui.colored_label(BLUE, "PIN");
                }
                ui.colored_label(
                    if item.verdict == "OK" { MINT } else { ALERT },
                    &item.verdict,
                );
                ui.add(egui::Label::new(RichText::new(&item.file).strong()).truncate())
                    .on_hover_text(format!("{}\nRun {}", item.file, trace.run_id));
            });
            ui.horizontal_wrapped(|ui| {
                ui.small(format!("Events  {applied} / {}", trace.events.len()));
                if trace.truncated {
                    ui.colored_label(ALERT, format!("Truncated at {}", trace.limit));
                } else if !trace.complete {
                    ui.colored_label(ALERT, "Incomplete");
                }
                let failed = trace
                    .contracts
                    .iter()
                    .filter(|c| c.status == "failed")
                    .count();
                if failed > 0 {
                    ui.colored_label(ALERT, format!("Failed contracts  {failed}"));
                } else {
                    ui.small(format!("Contracts  {}", trace.contracts.len()));
                }
            });
            if held {
                ui.colored_label(ALERT, "No matching event · previous state held");
            } else if let Some(e) = event {
                let text = format!("{}  ·  {}  ·  {}:{}", e.kind, delta(e), e.line, e.column);
                ui.add(egui::Label::new(RichText::new(&text).monospace().color(BLUE)).truncate())
                    .on_hover_text(text);
                if e.kind == "track" {
                    let generated = |prefix| {
                        e.object
                            .strip_prefix(prefix)
                            .is_some_and(|s| s.parse::<usize>().is_ok())
                    };
                    if generated("checkpoint_") {
                        ui.small("with rollback · checkpoint tracks active DSU scope depth");
                    } else if generated("restore_") {
                        ui.small("with · track the temporary value and its restoration on exit");
                    }
                }
            } else {
                ui.small("Before the first event");
            }
            ui.separator();
            let height = ui.available_height().clamp(130., 520.);
            match inspector {
                Inspector::State => state_rows(ui, s.states[side].as_ref().unwrap(), event, height),
                Inspector::Events => {
                    if trace.events.is_empty() {
                        ui.small("No recorded events.");
                    }
                    egui::ScrollArea::vertical()
                        .id_salt("events")
                        .max_height(height)
                        .show_rows(ui, 24., trace.events.len(), |ui, rows| {
                            for i in rows {
                                let e = &trace.events[i];
                                let text = format!("{:>4}  {}  {}", i + 1, e.kind, delta(e));
                                if ui
                                    .add_sized(
                                        [ui.available_width(), 24.],
                                        egui::Button::selectable(
                                            applied == i + 1,
                                            RichText::new(&text).monospace(),
                                        )
                                        .truncate(),
                                    )
                                    .on_hover_text(format!(
                                        "{text}\nLine {}, column {}",
                                        e.line, e.column
                                    ))
                                    .clicked()
                                {
                                    clicked = Some(i + 1);
                                }
                            }
                        });
                }
                Inspector::Contracts => {
                    if trace.contracts.is_empty() {
                        ui.small("No contracts declared.");
                    }
                    egui::ScrollArea::vertical()
                        .id_salt("contracts")
                        .max_height(height)
                        .show_rows(ui, 66., trace.contracts.len(), |ui, rows| {
                            for i in rows {
                                let c = &trace.contracts[i];
                                let color = match c.status.as_str() {
                                    "failed" => ALERT,
                                    "passed" => MINT,
                                    _ => SOFT,
                                };
                                let title =
                                    format!("{}  ·  {}   {}:{}", c.id, c.status, c.line, c.column);
                                let evidence = format!(
                                    "{}  ·  static {}  ·  {} × {}",
                                    c.kind, c.static_status, c.evidence, c.checks
                                );
                                ui.allocate_ui(egui::vec2(ui.available_width(), 66.), |ui| {
                                    ui.add(
                                        egui::Label::new(
                                            RichText::new(&title).strong().color(color),
                                        )
                                        .truncate(),
                                    )
                                    .on_hover_text(title);
                                    ui.add(egui::Label::new(&evidence).truncate())
                                        .on_hover_text(evidence);
                                    let values = format!("Values  {:?}", c.values);
                                    ui.add(
                                        egui::Label::new(
                                            RichText::new(&values).monospace().color(SOFT),
                                        )
                                        .truncate(),
                                    )
                                    .on_hover_text(values);
                                });
                            }
                        });
                }
            }
        });
    clicked
}

impl Studio {
    pub fn trace_view(&mut self, ui: &mut egui::Ui) {
        egui::ScrollArea::vertical().id_salt("trace").auto_shrink([false,false]).show(ui, |ui| {
            let active = self.ws.active().map(|b| b.path.clone()).unwrap_or_default();
            let mut changed = false;
            let mut capture = false;
            ui.horizontal_wrapped(|ui| {
                if ui.button("Editor").clicked() {
                    self.view = View::Editor;
                    self.trace_panel.pause();
                }
                ui.heading("Trace");
                ui.separator();
                ui.label("B");
                if let Some(pinned) = &self.trace_panel.pin {
                    ui.colored_label(BLUE, format!("Pinned  {}",pinned.file));
                    if ui.small_button("Unpin").clicked() {
                        self.trace_panel.pin = None;
                        changed = true;
                    }
                } else {
                    let peer = &mut self.cfg.trace_peer;
                    egui::ComboBox::from_id_salt("trace-peer").width(165.)
                        .selected_text(if peer.is_empty() { "Single run" } else { peer.as_str() })
                        .show_ui(ui,|ui| {
                            changed |= ui.selectable_value(peer, String::new(), "Single run").changed();
                            for path in self.ws.files.iter().chain(self.ws.tabs.iter().map(|b| &b.path)
                                .filter(|p| !self.ws.files.contains(p))) {
                                if path != &active && path.ends_with(".ez") {
                                    changed |= ui.selectable_value(peer,path.clone(),path).changed();
                                }
                            }
                        });
                }
                let selected = &mut self.cfg.selected;
                egui::ComboBox::from_id_salt("trace-sample").width(80.)
                    .selected_text(format!("Sample {}", *selected+1)).show_ui(ui,|ui| {
                        for i in 0..self.cfg.samples.len() {
                            changed |= ui.selectable_value(selected,i,format!("Sample {}",i+1)).changed();
                        }
                    });
                ui.label("Limit");
                changed |= ui.add(egui::DragValue::new(&mut self.cfg.trace_limit).range(0..=100_000))
                    .on_hover_text("Maximum events per run. Set 0 for contract evidence only.").changed();
                capture = ui.add_enabled(self.task.is_none() && active.ends_with(".ez"),
                    egui::Button::new(RichText::new("Capture  F10").color(INK).strong()).fill(MINT)).clicked();
                if let Some(s) = &self.result.timeline {
                    if ui.button("Pin A").on_hover_text("Keep A as the reference while editing").clicked() {
                        self.trace_panel.pin = Some(s.left.clone());
                        self.cfg.trace_peer.clear();
                        changed = true;
                    }
                }
            });
            ui.horizontal(|ui| {
                ui.colored_label(MINT,"A");
                ui.add(egui::Label::new(if active.ends_with(".ez") { active.as_str() } else { "Select an ez solution" }).truncate());
                ui.separator();
                let input = &self.cfg.samples[self.cfg.selected].input;
                let first = input.lines().next().unwrap_or_default();
                ui.add(egui::Label::new(RichText::new(format!("Input   {}",first.chars().take(80).collect::<String>())).color(SOFT)).truncate())
                    .on_hover_text("Edit the selected sample in the editor");
            });
            if changed { self.changed(); }
            if capture { self.start(ui.ctx(), Action::Trace, false); }
            ui.separator();
            let Some(session) = self.result.timeline.as_deref_mut() else {
                ui.add_space(18.);
                if self.task.is_some() {
                    ui.spinner();
                    ui.label("Waiting for the worker…");
                } else {
                    ui.strong("Inspect one run or choose a second ez file for B.");
                    ui.label("Capture uses the selected sample and unsaved edits. Pin A to compare later edits on the same input.");
                    ui.add_space(10.);
                    ui.monospace("track cell, i, value\nobserve prefix, i, value\ncontract nonnegative, i >= 0");
                    ui.add_space(8.);
                    ui.small("Only observations align across runs, by name, key and occurrence.");
                }
                return;
            };
            self.trace_panel.controls(ui,session);
            let inspector = self.trace_panel.inspector;
            let mut target = None;
            if session.right.is_some() {
                ui.columns(2,|cols| {
                    for (i, col) in cols.iter_mut().enumerate() {
                        if let Some(n) = side(col,session,i,inspector) { target = Some((i,n)); }
                    }
                });
            } else if let Some(n) = side(ui,session,0,inspector) {
                target = Some((0,n));
            }
            if let Some((side,n)) = target {
                self.trace_panel.pause();
                session.mode = if side == 0 {Mode::Left} else {Mode::Right};
                session.seek(n);
            }
        });
    }
}
