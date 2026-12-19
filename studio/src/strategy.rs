//! Compiler decisions and generated C++ for one source snapshot. Cost bounds
//! are kept separate from the measured counters in the profile view.
use crate::analysis::Decision;
use crate::{egui, RichText, ALERT, BLUE, INK, MINT, SOFT};
use serde::Deserialize;
use std::io;

// Keep the prefix demand in an unconditional binding. A nested print expression
// alone does not qualify for this transformation.
pub const EXAMPLE:&str="read s: string\nfor i in 0..<len(s) strategy auto:\n    n = count(j in 0..<i where byte(s,j)==80)\n    print n\n";

#[derive(Debug, Clone, Deserialize)]
pub struct Aggregate {
    pub operation: String,
    pub line: u32,
    pub column: u32,
    pub requested: String,
    pub selected: String,
    pub reason: String,
    pub time: String,
    pub extra_space: String,
}

#[derive(Debug, Clone, Deserialize)]
pub struct Explanation {
    version: u32,
    pub time: String,
    pub extra_space: String,
    pub default_int: String,
    pub fused_loops: u64,
    pub scope: String,
    pub aggregates: Vec<Aggregate>,
    pub dp: Vec<Decision>,
}

impl Explanation {
    pub fn decode(bytes: &[u8]) -> io::Result<Self> {
        let result: Self = serde_json::from_slice(bytes).map_err(io::Error::other)?;
        if result.version != 1
            || result.time.is_empty()
            || result.extra_space.is_empty()
            || result.default_int.is_empty()
            || result.aggregates.iter().any(|a| {
                a.operation.is_empty()
                    || a.line == 0
                    || a.column == 0
                    || a.requested.is_empty()
                    || a.selected.is_empty()
                    || a.time.is_empty()
                    || a.extra_space.is_empty()
            })
            || result.dp.iter().any(|d| {
                d.name.is_empty() || d.line == 0 || d.requested.is_empty() || d.selected.is_empty()
            })
        {
            return Err(io::Error::new(
                io::ErrorKind::InvalidData,
                "Invalid or unsupported ezc explanation",
            ));
        }
        Ok(result)
    }
}

#[derive(Debug, Clone)]
pub struct Listing {
    source: String,
    starts: Vec<usize>,
}
impl Listing {
    pub fn new(bytes: Vec<u8>) -> io::Result<Self> {
        if bytes.is_empty() || bytes.len() > 32 * 1024 * 1024 {
            return Err(io::Error::other(
                "Expected a nonempty C++ preview up to 32 MiB",
            ));
        }
        let source = String::from_utf8(bytes).map_err(io::Error::other)?;
        let mut starts = vec![0];
        starts.extend(
            source
                .match_indices('\n')
                .map(|(i, _)| i + 1)
                .filter(|&i| i < source.len())
                .take(1_000_000),
        );
        if starts.len() > 1_000_000 {
            return Err(io::Error::other("C++ preview exceeds one million lines"));
        }
        Ok(Self { source, starts })
    }
    fn line(&self, i: usize) -> Option<&str> {
        let start = *self.starts.get(i)?;
        let end = self.starts.get(i + 1).copied().unwrap_or(self.source.len());
        Some(self.source[start..end].trim_end_matches(['\r', '\n']))
    }
}

#[derive(Debug, Clone)]
pub struct Version {
    pub analysis: Explanation,
    pub code: Listing,
}

#[derive(Debug, Clone)]
pub struct Comparison {
    pub reference: Version,
    pub selected: Version,
    pub first_change: Option<usize>,
    pub opt: bool,
}
impl Comparison {
    pub fn new(reference: Version, selected: Version, opt: bool) -> Self {
        let n = reference.code.starts.len().max(selected.code.starts.len());
        let first_change = (0..n).find(|&i| reference.code.line(i) != selected.code.line(i));
        Self {
            reference,
            selected,
            first_change,
            opt,
        }
    }
}

fn bound(ui: &mut egui::Ui, name: &str, value: &str) {
    ui.small(name);
    ui.colored_label(
        if value.eq_ignore_ascii_case("unknown") {
            ALERT
        } else {
            MINT
        },
        RichText::new(value).monospace().strong(),
    );
}

fn overview(ui: &mut egui::Ui, title: &str, v: &Version, jump: &mut Option<usize>) {
    let a = &v.analysis;
    egui::Frame::new()
        .fill(INK)
        .inner_margin(10)
        .corner_radius(6)
        .show(ui, |ui| {
            ui.set_min_width(ui.available_width());
            ui.horizontal_wrapped(|ui| {
                ui.colored_label(BLUE, RichText::new(title).strong());
                ui.small(format!(
                    "{} bytes · {} fused",
                    v.code.source.len(),
                    a.fused_loops
                ));
            });
            ui.horizontal_wrapped(|ui| {
                bound(ui, "Time", &a.time);
                ui.separator();
                bound(ui, "Extra space", &a.extra_space);
                ui.separator();
                ui.small(format!("int = {}", a.default_int));
            });
            if a.aggregates.is_empty() && a.dp.is_empty() {
                ui.label("No strategy decisions reported.");
            }
            for (line, at, what, requested, selected, reason, cost) in a
                .aggregates
                .iter()
                .map(|d| {
                    (
                        d.line,
                        format!("{}:{}", d.line, d.column),
                        &d.operation,
                        &d.requested,
                        &d.selected,
                        &d.reason,
                        Some(format!("Time {} · Extra space {}", d.time, d.extra_space)),
                    )
                })
                .chain(a.dp.iter().map(|d| {
                    (
                        d.line,
                        d.line.to_string(),
                        &d.name,
                        &d.requested,
                        &d.selected,
                        &d.reason,
                        None,
                    )
                }))
                .take(24)
            {
                ui.separator();
                ui.horizontal_wrapped(|ui| {
                    if ui
                        .small_button(format!("L{at}"))
                        .on_hover_text("Go to source line")
                        .clicked()
                    {
                        *jump = Some(line as usize);
                    }
                    ui.monospace(what);
                    ui.label(format!("{requested} → {selected}"));
                });
                ui.label(reason);
                if let Some(c) = cost {
                    ui.colored_label(SOFT, c);
                }
            }
            if a.aggregates.len() + a.dp.len() > 24 {
                ui.small(format!(
                    "Showing the first 24 of {} decisions",
                    a.aggregates.len() + a.dp.len()
                ));
            }
        });
}

pub fn show(ui: &mut egui::Ui, comparison: &Comparison) -> Option<usize> {
    let mut jump = None;
    let versions = [&comparison.reference, &comparison.selected];
    ui.horizontal_wrapped(|ui| {
        ui.strong("Strategy comparison");
        ui.small(if comparison.opt {
            "Release · --opt"
        } else {
            "Release"
        });
        ui.small("Static analysis · no execution");
    });
    ui.columns(2, |cols| {
        overview(&mut cols[0], "Reference", versions[0], &mut jump);
        overview(&mut cols[1], "Source strategy", versions[1], &mut jump);
    });
    if versions[0].analysis.scope == versions[1].analysis.scope {
        ui.small(&versions[1].analysis.scope);
    }
    ui.small("Reference disables prefix replacement and fusion. UNKNOWN means no whole-program bound was proved.");
    ui.add_space(6.);
    let mut seek = None;
    ui.horizontal_wrapped(|ui| {
        ui.strong("Generated C++20");
        if let Some(i) = comparison.first_change {
            if ui
                .small_button(format!("First changed line  {}", i + 1))
                .clicked()
            {
                seek = Some(i.saturating_sub(2));
            }
            if ui.small_button("Top").clicked() {
                seek = Some(0);
            }
        } else {
            ui.colored_label(MINT, "Identical lines");
        }
        for (side, label) in versions.iter().zip(["Copy reference", "Copy selected"]) {
            if ui.small_button(label).clicked() {
                ui.ctx().copy_text(side.code.source.clone());
            }
        }
    });
    let count = versions[0]
        .code
        .starts
        .len()
        .max(versions[1].code.starts.len());
    let height = ui.text_style_height(&egui::TextStyle::Monospace);
    let mut scroll = egui::ScrollArea::vertical()
        .id_salt("cpp-strategy")
        .max_height(370.)
        .auto_shrink([false, false]);
    if let Some(line) = seek {
        scroll =
            scroll.vertical_scroll_offset(line as f32 * (height + ui.spacing().item_spacing.y));
    }
    scroll.show_rows(ui, height, count, |ui, visible| {
        for i in visible {
            let lines = versions.map(|v| v.code.line(i));
            let changed = lines[0] != lines[1];
            ui.columns(2, |cols| {
                for (column, line) in cols.iter_mut().zip(lines) {
                    let value = line.unwrap_or("");
                    let snippet = if value.len() > 600 {
                        format!("{}…", value.chars().take(600).collect::<String>())
                    } else {
                        value.to_owned()
                    };
                    let text = RichText::new(format!("{:>4}  {}", i + 1, snippet))
                        .monospace()
                        .color(if changed { ALERT } else { SOFT });
                    column
                        .add(egui::Label::new(text).truncate())
                        .on_hover_ui(|ui| {
                            ui.monospace(value.chars().take(4096).collect::<String>());
                        });
                }
            });
        }
    });
    ui.small("Compared by line number. Hover for details or copy a complete listing.");
    jump
}

#[cfg(test)]
mod tests {
    use super::*;
    use serde_json::json;
    #[test]
    fn rejects_inconsistent_metadata_and_preserves_unknown_costs() {
        let mut raw = json!({"version":1,"time":"UNKNOWN","extra_space":"UNKNOWN","default_int":"i64",
            "fused_loops":0,"scope":"bytes","dp":[],"aggregates":[{"operation":"count","line":2,
            "column":3,"requested":"auto","selected":"reference","reason":"mutation",
            "time":"O(N^2)","extra_space":"O(1)"}]});
        let decoded = Explanation::decode(raw.to_string().as_bytes()).unwrap();
        assert_eq!(decoded.time, "UNKNOWN");
        assert_eq!(decoded.aggregates[0].reason, "mutation");
        raw["aggregates"][0]["line"] = json!(0);
        assert!(Explanation::decode(raw.to_string().as_bytes()).is_err());
        raw["aggregates"] = json!([]);
        raw["version"] = json!(2);
        assert!(Explanation::decode(raw.to_string().as_bytes()).is_err());
    }
    #[test]
    fn line_ranges_are_utf8_safe_and_handle_unequal_endings() {
        let listing = Listing::new("한글\r\n\nx".as_bytes().to_vec()).unwrap();
        assert_eq!(listing.line(0), Some("한글"));
        assert_eq!(listing.line(1), Some(""));
        assert_eq!(listing.line(2), Some("x"));
        assert_eq!(listing.line(3), None);
        assert!(Listing::new(vec![0xff]).is_err());
    }
}
