//! Decisions belong to the compiler. Studio checks the shape of a reply and
//! keeps static evidence distinct from a single execution on the chosen input.
use super::{egui, Deserialize, RichText, ALERT, BLUE, INK, MINT, SOFT};
use std::{collections::BTreeSet, io};

#[derive(Clone, Debug, Deserialize)]
pub struct Candidate {
    pub name: String,
    build: String,
    update: String,
    query: String,
    space: String,
    pub eligible: bool,
    reason: String,
}

#[derive(Clone, Debug, Deserialize)]
struct OperationBody {
    arithmetic: String,
    update_shape: String,
    query_shape: String,
}

#[derive(Clone, Debug, Deserialize)]
pub struct Algorithm {
    pub line: u32,
    pub name: String,
    pub instance: String,
    pub selected: String,
    pub reason: String,
    pub candidates: Vec<Candidate>,
    pub evidence: String,
    requested: String,
    state: String,
    update: String,
    query: String,
    reference: String,
    #[serde(default)]
    body: Option<OperationBody>,
}

impl Algorithm {
    pub fn valid(&self) -> bool {
        let mut names = BTreeSet::new();
        self.line > 0
            && !self.name.trim().is_empty()
            && !self.instance.trim().is_empty()
            && !self.evidence.trim().is_empty()
            && !self.requested.trim().is_empty()
            && !self.state.trim().is_empty()
            && !self.query.trim().is_empty()
            && self.body.as_ref().is_none_or(|body| {
                !body.arithmetic.trim().is_empty()
                    && !body.query_shape.trim().is_empty()
                    && (self.update.is_empty() == body.update_shape.is_empty())
            })
            && !self.reason.trim().is_empty()
            && self.candidates.iter().all(|c| {
                !c.name.trim().is_empty()
                    && names.insert(&c.name)
                    && !c.build.trim().is_empty()
                    && !c.update.trim().is_empty()
                    && !c.query.trim().is_empty()
                    && !c.space.trim().is_empty()
                    && (c.eligible || !c.reason.trim().is_empty())
            })
            && self
                .candidates
                .iter()
                .any(|c| c.name == self.selected && c.eligible)
    }
}

#[derive(Clone, Debug, Deserialize)]
pub struct Cost {
    pub line: u32,
    instance: String,
    metric: String,
    declared: String,
    derived: String,
    pub status: String,
    reason: String,
}

impl Cost {
    pub fn valid(&self) -> bool {
        self.line > 0
            && !self.instance.trim().is_empty()
            && !self.metric.trim().is_empty()
            && !self.declared.trim().is_empty()
            && !self.derived.trim().is_empty()
            && !self.reason.trim().is_empty()
            && matches!(
                self.status.as_str(),
                "PROVEN_WITHIN_BOUND"
                    | "PROVEN_VIOLATION"
                    | "UPPER_BOUND_TOO_LOOSE"
                    | "RUNTIME_MEASURED"
                    | "UNKNOWN"
            )
    }
}

#[derive(Clone, Debug, Deserialize)]
pub struct Diagnostic {
    pub line: u32,
    pub reason: String,
}

#[derive(Clone, Debug, Deserialize)]
pub struct Width {
    pub field: String,
    pub storage: String,
    pub arithmetic: String,
}

#[derive(Clone, Debug, Deserialize)]
pub struct Trial {
    pub strategy: String,
    pub stdout: String,
    status: String,
    wall_us: u64,
    peak_bytes: u64,
}

#[derive(Clone, Debug, Deserialize)]
pub struct Execution {
    pub verdict: String,
    pub reference: Trial,
    pub selected: Trial,
    first_difference_byte: Option<u64>,
}

impl Execution {
    // A failed or interrupted run has diagnostics but no pair of measurements.
    // Non-UTF8 bytes can appear identical after JSON escaping or replacement.
    pub fn decode(json: &serde_json::Value, exit: Option<i32>) -> io::Result<Option<Self>> {
        let invalid = || {
            io::Error::new(
                io::ErrorKind::InvalidData,
                "Inconsistent ezc compare result",
            )
        };
        match (json["verdict"].as_str(), exit) {
            (Some("AC"), Some(0)) | (Some("WA"), Some(1)) => (),
            (Some("CE" | "RE" | "MLE" | "TLE" | "OLE"), Some(1))
            | (Some("CANCELLED"), Some(130))
            | (Some("TOOL_ERROR"), Some(2)) => return Ok(None),
            _ => return Err(invalid()),
        }
        let result = Self::deserialize(json).map_err(io::Error::other)?;
        if result.reference.strategy.trim().is_empty()
            || result.selected.strategy.trim().is_empty()
            || result.reference.status != "OK"
            || result.selected.status != "OK"
            || (result.verdict == "AC"
                && (result.reference.stdout != result.selected.stdout
                    || result.first_difference_byte.is_some()))
            || (result.verdict == "WA" && result.first_difference_byte.is_none())
        {
            return Err(invalid());
        }
        Ok(Some(result))
    }

    pub fn show(&self, ui: &mut egui::Ui) {
        let ok = self.verdict == "AC";
        ui.horizontal_wrapped(|ui| {
            ui.colored_label(
                if ok { MINT } else { ALERT },
                RichText::new(if ok {
                    "AC  ·  Same output"
                } else {
                    "WA  ·  Different output"
                })
                .strong(),
            );
            ui.small("TEST_EVIDENCE  ·  one sample, byte comparison");
        });
        ui.columns(2, |cols| {
            for (ui, (role, trial)) in cols
                .iter_mut()
                .zip([("Reference", &self.reference), ("Selected", &self.selected)])
            {
                egui::Frame::new()
                    .fill(INK)
                    .inner_margin(8)
                    .corner_radius(6)
                    .show(ui, |ui| {
                        ui.set_min_width(ui.available_width());
                        ui.horizontal_wrapped(|ui| {
                            ui.small(role);
                            ui.colored_label(BLUE, RichText::new(&trial.strategy).strong());
                            ui.monospace(format!("{:.3} ms", trial.wall_us as f64 / 1000.));
                            let peak = if trial.peak_bytes == 0 {
                                "peak unavailable".to_owned()
                            } else {
                                format!("peak {:.2} MiB", trial.peak_bytes as f64 / 1048576.)
                            };
                            ui.monospace(peak);
                        });
                        ui.horizontal(|ui| {
                            if ui.small_button("Copy output").clicked() {
                                ui.ctx().copy_text(trial.stdout.clone());
                            }
                            let preview = if trial.stdout.is_empty() {
                                "(empty)".into()
                            } else {
                                let mut text = trial.stdout.chars().take(160).collect::<String>();
                                if text.len() < trial.stdout.len() {
                                    text.push('…');
                                }
                                text.replace('\r', "\\r")
                                    .replace('\n', "\\n")
                                    .replace('\t', "\\t")
                            };
                            ui.add(
                                egui::Label::new(RichText::new(&preview).monospace()).truncate(),
                            )
                            .on_hover_text(preview);
                        });
                    });
            }
        });
        if let Some(offset) = self.first_difference_byte {
            let a = self.reference.stdout.as_bytes();
            let b = self.selected.stdout.as_bytes();
            let n = offset as usize;
            let shown = if a.get(n) != b.get(n) {
                let describe = |s: &[u8]| {
                    s.get(n)
                        .map_or_else(|| "EOF".to_owned(), |x| format!("0x{x:02X}"))
                };
                format!("  ·  {} vs {} in displayed text", describe(a), describe(b))
            } else {
                String::new()
            };
            ui.colored_label(
                ALERT,
                format!("First difference at byte {offset} (zero-based){shown}"),
            );
        }
        ui.small("RUNTIME_MEASURED  ·  Wall time and peak memory include process overhead. The expected-answer box is not used.");
    }
}

fn source(ui: &mut egui::Ui, line: u32, jump: &mut Option<usize>) {
    if ui
        .small_button(format!("L{line}"))
        .on_hover_text("Open this line in the source")
        .clicked()
    {
        *jump = Some(line as usize);
    }
}

pub(super) fn algorithms(ui: &mut egui::Ui, rows: &[Algorithm], jump: &mut Option<usize>) {
    for row in rows {
        ui.separator();
        ui.horizontal_wrapped(|ui| {
            source(ui, row.line, jump);
            ui.strong(format!("{}  ·  {}", row.name, row.instance));
            ui.monospace(format!("{} →", row.requested));
            ui.colored_label(MINT, RichText::new(&row.selected).strong());
            ui.colored_label(BLUE, &row.evidence);
        });
        ui.horizontal_wrapped(|ui| {
            ui.small(format!(
                "State  {}   ·   Update  {}   ·   Query  {}",
                row.state,
                if row.update.is_empty() {
                    "—"
                } else {
                    &row.update
                },
                row.query
            ));
            if !row.reference.is_empty() {
                ui.small(format!("·   Declared reference  {}", row.reference));
            }
            ui.small("·   N = collection length");
        });
        if let Some(body) = &row.body {
            ui.horizontal_wrapped(|ui| {
                ui.small("Operation body");
                ui.monospace(&body.arithmetic);
                if !body.update_shape.is_empty() {
                    ui.small("Update shape");
                    ui.monospace(&body.update_shape);
                }
                ui.small("Query shape");
                ui.monospace(&body.query_shape);
            });
        }
        ui.label(&row.reason);
        egui::Frame::new()
            .fill(INK)
            .inner_margin(8)
            .corner_radius(6)
            .show(ui, |ui| {
                ui.set_min_width(ui.available_width());
                // Fixed fractions leave room for a wrapped eligibility reason even
                // in the minimum window with the project sidebar open.
                let w = ui.available_width();
                let fractions = [0.19, 0.105, 0.105, 0.105, 0.105];
                let table_row = |ui: &mut egui::Ui,
                                 cells: [&str; 5],
                                 final_text: &str,
                                 color,
                                 heading: bool| {
                    ui.horizontal_top(|ui| {
                        for (i, text) in cells.into_iter().enumerate() {
                            let label = if heading {
                                RichText::new(text).small().color(SOFT)
                            } else if i == 0 {
                                RichText::new(text).strong().color(color)
                            } else {
                                RichText::new(text).monospace()
                            };
                            ui.add_sized([w * fractions[i], 17.0], egui::Label::new(label).wrap());
                        }
                        if heading {
                            ui.small(final_text);
                        } else {
                            ui.add(egui::Label::new(RichText::new(final_text).color(color)).wrap());
                        }
                    });
                };
                table_row(
                    ui,
                    ["Strategy", "Build", "Update", "Query", "Space"],
                    "Eligibility and reason",
                    SOFT,
                    true,
                );
                for c in &row.candidates {
                    let (state, color) = if row.selected == c.name {
                        ("Selected", MINT)
                    } else if c.eligible {
                        ("Eligible", SOFT)
                    } else {
                        ("Excluded", ALERT)
                    };
                    let reason = if c.reason.is_empty() {
                        state.to_owned()
                    } else {
                        format!("{state} · {}", c.reason)
                    };
                    table_row(
                        ui,
                        [&c.name, &c.build, &c.update, &c.query, &c.space],
                        &reason,
                        color,
                        false,
                    );
                }
            });
    }
}

#[derive(Clone, Debug, Deserialize)]
struct Bound {
    growth: String,
    upper: Option<u64>,
}

#[derive(Clone, Debug, Deserialize)]
struct OperationCost {
    line: u32,
    operation: String,
    worst: String,
    amortized: String,
    expected: String,
    assumption: String,
}

#[derive(Clone, Debug, Deserialize)]
pub(super) struct Resources {
    version: u32,
    scope: String,
    worst: String,
    extra_space: String,
    calls: Bound,
    stack_frames: Bound,
    iterations: Bound,
    array_allocations: Bound,
    array_cells: Bound,
    auxiliary_cells: Bound,
    array_payload_bytes: Bound,
    auxiliary_payload_bytes: Bound,
    notes: Vec<String>,
    operations: Vec<OperationCost>,
}

impl Resources {
    fn rows(&self) -> [(&'static str, &Bound); 8] {
        [
            ("Function calls", &self.calls),
            ("Stack frames", &self.stack_frames),
            ("Loop iterations", &self.iterations),
            ("Array allocations", &self.array_allocations),
            ("Array cells", &self.array_cells),
            ("Auxiliary cells", &self.auxiliary_cells),
            ("Array payload (bytes)", &self.array_payload_bytes),
            ("Auxiliary payload (bytes)", &self.auxiliary_payload_bytes),
        ]
    }

    pub(super) fn valid(&self) -> bool {
        self.version == 1
            && !self.scope.trim().is_empty()
            && !self.worst.trim().is_empty()
            && !self.extra_space.trim().is_empty()
            && self.rows().iter().all(|(_, b)| !b.growth.trim().is_empty())
            && self.operations.iter().all(|op| {
                op.line > 0
                    && [&op.operation, &op.worst, &op.amortized, &op.expected]
                        .iter()
                        .all(|s| !s.trim().is_empty())
            })
    }

    pub(super) fn show(&self, ui: &mut egui::Ui, jump: &mut Option<usize>) {
        ui.separator();
        ui.horizontal_wrapped(|ui| {
            ui.strong("Static resource bounds");
            super::bound(ui, "Worst time", &self.worst);
            super::bound(ui, "Extra space", &self.extra_space);
        });
        ui.small(&self.scope);
        ui.collapsing("Calls, storage and operation costs", |ui| {
            ui.small("Upper limits for successful runs. Stack frames exclude main. Payload counts logical bytes.");
            egui::Grid::new("resources").striped(true).show(ui, |ui| {
                ui.strong("Resource");
                ui.strong("Growth");
                ui.strong("Upper limit");
                ui.end_row();
                for (label, bound) in self.rows() {
                    ui.label(label);
                    ui.monospace(&bound.growth);
                    if let Some(upper) = bound.upper {
                        ui.monospace(upper.to_string());
                    } else {
                        ui.colored_label(SOFT,"Unknown");
                    }
                    ui.end_row();
                }
            });
            for note in &self.notes {
                ui.label(note);
            }
            if !self.operations.is_empty() {
                ui.small("K = current container size");
            }
            for op in &self.operations {
                ui.horizontal_wrapped(|ui| {
                    source(ui, op.line, jump);
                    ui.strong(&op.operation);
                    super::bound(ui, "Worst", &op.worst);
                    super::bound(ui, "Amortized", &op.amortized);
                    super::bound(ui, "Expected", &op.expected);
                });
                if !op.assumption.is_empty() {
                    ui.small(format!("Assumes {}", op.assumption));
                }
            }
        });
    }
}

pub(super) fn costs(ui: &mut egui::Ui, title: &str, rows: &[Cost], jump: &mut Option<usize>) {
    if rows.is_empty() {
        return;
    }
    ui.separator();
    ui.strong(title);
    for row in rows {
        let color = match row.status.as_str() {
            "PROVEN_WITHIN_BOUND" => MINT,
            "PROVEN_VIOLATION" => ALERT,
            "RUNTIME_MEASURED" => BLUE,
            _ => SOFT,
        };
        ui.horizontal_wrapped(|ui| {
            source(ui, row.line, jump);
            ui.strong(format!("{} · {}", row.instance, row.metric));
            ui.small("Declared");
            ui.monospace(&row.declared);
            ui.small("Derived");
            ui.monospace(&row.derived);
            ui.colored_label(color, &row.status);
        });
        ui.label(&row.reason);
    }
}

pub(super) fn diagnostics(ui: &mut egui::Ui, rows: &[Diagnostic], jump: &mut Option<usize>) {
    if rows.is_empty() {
        return;
    }
    ui.separator();
    ui.strong("Cost diagnostics");
    for d in rows {
        ui.horizontal_top(|ui| {
            source(ui, d.line, jump);
            ui.add(egui::Label::new(RichText::new(&d.reason).color(ALERT)).wrap());
        });
    }
}
