//! Local source browser. Only an explicit edit changes the in-memory document.
use crate::{
    client::{Settings, Task},
    runner::Action,
    workspace::Workspace,
};
pub(crate) use callbacks::Roles;
use completion::composition_index::callbacks::{self, Slot};
use eframe::egui::{self, Key, Modifiers};
use std::sync::OnceLock;
include!(concat!(env!("OUT_DIR"), "/sources.rs"));

#[derive(Default)]
pub struct Browser {
    open: bool,
    fresh: bool,
    query: String,
    selected: usize,
    pub cursor: usize,
    local: Vec<Item>,
    slot: Option<Slot>,
    signatures: bool,
    check: Option<Check>,
}

struct Check {
    token: String,
    running: Option<Task>,
    message: Option<String>,
}

fn replace_slot(text: &mut String, slot: &Slot, token: &str) -> Option<(usize, usize)> {
    let old = text.get(slot.span.clone())?;
    if !old.bytes().all(|b| b.is_ascii_alphanumeric() || b == b'_')
        || !slot.candidates.iter().any(|i| i.symbol == token)
    {
        return None;
    }
    let line = 1 + text[..slot.span.start].matches('\n').count();
    text.replace_range(slot.span.clone(), token);
    Some((line, slot.span.start + token.len()))
}

struct Item {
    label: String,
    source: String,
    module: Option<&'static str>,
    symbol: String,
    notes: String,
    definition: Option<usize>,
}
#[path = "completion.rs"]
mod completion;
fn items() -> &'static [Item] {
    static INDEX: OnceLock<Vec<Item>> = OnceLock::new();
    INDEX.get_or_init(|| {
        let mut index = completion::language();
        let data: serde_json::Value =
            serde_json::from_str(include_str!("../../stdlib/catalog.json")).unwrap();
        let entries = data["algorithms"].as_array().unwrap();
        for &(name, src) in SOURCES {
            let module = name.starts_with("ez.").then_some(name);
            index.push(Item {
                label: name.to_owned(),
                source: src.to_owned(),
                module,
                symbol: String::new(),
                notes: String::new(),
                definition: None,
            });
            if module.is_none() {
                continue;
            }
            for (offset, _) in src.match_indices("fn ") {
                if offset != 0 && src.as_bytes()[offset - 1] != b'\n' {
                    continue;
                }
                let tail = &src[offset..];
                let signature = tail.lines().next().unwrap();
                let symbol = signature[3..].split(['(', '<']).next().unwrap();
                if symbol.starts_with('_') {
                    continue;
                }
                let notes = entries
                    .iter()
                    .find(|a| {
                        a["module"] == name
                            && a["library"]["api"].as_str().is_some_and(|api| {
                                api.split(|c: char| !c.is_ascii_alphanumeric() && c != '_')
                                    .any(|w| w == symbol)
                            })
                    })
                    .map(|a| {
                        format!(
                            "{}   ·   Time {}   ·   Space {}   {}",
                            a["name"].as_str().unwrap_or(""),
                            a["time"].as_str().unwrap_or(""),
                            a["space"].as_str().unwrap_or(""),
                            a["status"].as_str().unwrap_or("")
                        )
                    })
                    .unwrap_or_default();
                let source = tail.split("\nfn ").next().unwrap().trim_end();
                index.push(Item {
                    label: format!("{name}    {signature}"),
                    source: source.to_owned(),
                    module,
                    symbol: symbol.to_owned(),
                    notes,
                    definition: None,
                });
            }
        }
        index
    })
}
fn prefix(text: &str, at: usize) -> &str {
    text.get(..at)
        .unwrap_or_default()
        .rsplit(|c: char| !c.is_ascii_alphanumeric() && c != '_' && c != '.')
        .next()
        .unwrap_or_default()
}
fn insert(text: &mut String, at: usize, item: &Item) -> (usize, usize) {
    let mut line = 1 + text.get(..at).unwrap_or_default().matches('\n').count();
    if !text.is_char_boundary(at) {
        return (line, 0);
    }
    let mut caret = at;
    let import = format!("import {}", item.module.unwrap_or_default());
    if !item.symbol.is_empty() && text.is_char_boundary(at) {
        let before = prefix(text, at);
        let before = before.rsplit('.').next().unwrap_or_default();
        let start = if item
            .symbol
            .to_ascii_lowercase()
            .starts_with(&before.to_ascii_lowercase())
        {
            at - before.len()
        } else {
            at
        };
        text.replace_range(start..at, &item.symbol);
        caret = start + item.symbol.len();
    } else if item.symbol.is_empty() && text.is_char_boundary(at) {
        let line_start = text[..at].rfind('\n').map_or(0, |i| i + 1);
        if text[line_start..at].starts_with("import ") && import.starts_with(&text[line_start..at])
        {
            text.replace_range(line_start..at, &import);
            return (line, line_start + import.len());
        }
    }
    if item.module.is_none() {
        return (line, caret);
    }
    if !text.lines().any(|l| l.trim() == import) {
        text.insert_str(0, &format!("{import}\n"));
        line += 1;
        caret += import.len() + 1;
    }
    (line, caret)
}

impl Browser {
    #[cfg(feature = "gui-tests")]
    pub(crate) fn has_candidate(&self, role: &str, symbol: &str) -> bool {
        self.open && self.signatures && self.slot.as_ref().is_some_and(|s| {
            s.hint.starts_with(role) && s.candidates.iter().any(|i| i.symbol == symbol)
        })
    }

    pub fn dismiss(&mut self) -> bool {
        self.check = None;
        self.slot = None;
        std::mem::take(&mut self.open)
    }

    // Reuse the ordinary background worker with an overlay. Never change the
    // active document, publish an execution report or execute the candidate.
    pub fn poll(&mut self, ctx: &egui::Context, ws: &Workspace, cfg: &Settings, revision: u64) {
        if !self.open {
            self.check = None;
            return;
        }
        let (Some(check), Some(slot), Some(active)) = (&mut self.check, &self.slot, ws.active())
        else {
            return;
        };
        if check.message.is_some() {
            return;
        }
        if let Some(task) = &check.running {
            if let Some(report) = task.poll(revision) {
                check.message = Some(if report.verdict == "OK" {
                    "ezc check accepted this draft. Algorithm laws remain unchecked.".into()
                } else {
                    format!(
                        "{} · {}",
                        report.verdict,
                        report
                            .stderr
                            .lines()
                            .next()
                            .unwrap_or(&report.status)
                            .chars()
                            .take(300)
                            .collect::<String>()
                    )
                });
                check.running = None;
                ctx.request_repaint();
            }
            return;
        }
        if ws.tabs.iter().any(|b| b.conflict) {
            check.message = Some("Resolve external edits before checking.".into());
            return;
        }
        let mut snapshot = ws.snapshot();
        if snapshot
            .buffers
            .iter_mut()
            .find(|(name, _)| *name == active.path)
            .and_then(|(_, text)| replace_slot(text, slot, &check.token))
            .is_none()
        {
            check.message = Some("Reopen completion for the current buffer.".into());
            return;
        }
        check.running = Some(Task::start(
            ctx,
            revision,
            Action::CheckCallback,
            snapshot,
            ws.fingerprint,
            cfg.job(&active.path, &ws.root),
            None,
        ));
    }

    pub fn button(&mut self, ui: &mut egui::Ui, src: &str) {
        let hot = ui.input_mut(|i| i.consume_key(Modifiers::CTRL, Key::Space));
        if hot
            || ui
                .small_button("Library")
                .on_hover_text("Ctrl+Space · Modules, signatures and solutions")
                .clicked()
        {
            self.local = completion::local(src);
            self.check = None;
            self.slot = hot.then(|| callbacks::find(src, self.cursor)).flatten();
            self.signatures = self.slot.as_ref().is_some_and(|s| !s.candidates.is_empty());
            self.query = if hot && !self.signatures {
                let name = prefix(src, self.cursor);
                if name.starts_with("ez.") {
                    name
                } else {
                    name.rsplit('.').next().unwrap_or_default()
                }
                .to_owned()
            } else {
                String::new()
            };
            self.open = true;
            self.fresh = true;
            self.selected = 0;
        }
    }
    // Navigation returns no edit caret and must not invalidate a saved plan.
    pub fn show(
        &mut self,
        ctx: &egui::Context,
        text: &mut String,
    ) -> Option<(usize, Option<usize>)> {
        if !self.open {
            return None;
        }
        let mut edit = None;
        egui::Window::new("ez completion · Library & examples")
            .open(&mut self.open)
            .default_size([670.0, 460.0])
            .show(ctx, |ui| {
                let pressed = |k| ctx.input_mut(|i| i.consume_key(Modifiers::NONE, k));
                let up = pressed(Key::ArrowUp);
                let down = pressed(Key::ArrowDown);
                let confirm = pressed(Key::Enter);
                if let Some(slot) = &self.slot {
                    ui.horizontal_wrapped(|ui| {
                        ui.strong(&slot.hint);
                        if slot.candidates.is_empty() {
                            ui.small("No local signature matches · showing all symbols");
                        } else {
                            if ui
                                .selectable_value(
                                    &mut self.signatures,
                                    true,
                                    format!("Signature matches ({})", slot.candidates.len()),
                                )
                                .changed()
                                | ui.selectable_value(&mut self.signatures, false, "All symbols")
                                    .changed()
                            {
                                self.selected = 0;
                                self.query.clear();
                                self.fresh = true;
                                self.check = None;
                            }
                        }
                    });
                }
                let filter = ui.add(
                    egui::TextEdit::singleline(&mut self.query)
                        .hint_text(
                            "Find a local declaration, type, operation, module or BOJ number",
                        )
                        .desired_width(f32::INFINITY),
                );
                if self.fresh {
                    filter.request_focus();
                }
                if filter.changed() {
                    self.selected = 0;
                }
                let key = self.query.to_ascii_lowercase();
                let slot = self.slot.as_ref().filter(|_| self.signatures);
                let local = slot.map_or(self.local.as_slice(), |s| s.candidates.as_slice());
                let rest = if slot.is_some() { &[][..] } else { items() };
                let mut matches: Vec<_> = local
                    .iter()
                    .chain(rest)
                    .filter(|x| x.label.to_ascii_lowercase().contains(&key))
                    .collect();
                if !key.is_empty() {
                    matches.sort_by_key(|x| {
                        let symbol = x.symbol.to_ascii_lowercase();
                        if symbol == key {
                            0
                        } else if symbol.starts_with(&key) {
                            1
                        } else {
                            2
                        }
                    });
                }
                if matches.is_empty() {
                    self.fresh = false;
                    ui.label("No matching entries");
                    return;
                }
                if up {
                    self.selected = self.selected.saturating_sub(1);
                }
                if down {
                    self.selected += 1;
                }
                self.selected = self.selected.min(matches.len() - 1);
                let mut choices = egui::ScrollArea::both().id_salt("choices").max_height(138.);
                if self.fresh || up || down || filter.changed() {
                    self.fresh = false;
                    choices = choices.vertical_scroll_offset(
                        self.selected.saturating_sub(2) as f32
                            * (ui.spacing().interact_size.y + ui.spacing().item_spacing.y),
                    );
                }
                choices.show_rows(
                    ui,
                    ui.spacing().interact_size.y,
                    matches.len(),
                    |ui, visible| {
                        for i in visible {
                            let entry = matches[i];
                            if ui
                                .add(
                                    egui::Button::selectable(self.selected == i, &entry.label)
                                        .truncate(),
                                )
                                .on_hover_text(&entry.label)
                                .clicked()
                            {
                                self.selected = i;
                            }
                        }
                    },
                );
                let item = matches[self.selected];
                if self.check.as_ref().is_some_and(|v| v.token != item.symbol) {
                    self.check = None;
                }
                ui.separator();
                ui.horizontal_wrapped(|ui| {
                    if let Some(slot) = slot {
                        if ui.button("Use callback").clicked() || confirm {
                            if let Some((line, caret)) = replace_slot(text, slot, &item.symbol) {
                                edit = Some((line, Some(caret)));
                            }
                        }
                        if ui
                            .button("Check replacement")
                            .on_hover_text(
                                "Run ezc check on a separate draft. No edit or execution.",
                            )
                            .clicked()
                        {
                            self.check = Some(Check {
                                token: item.symbol.clone(),
                                running: None,
                                message: None,
                            });
                        }
                    } else if item.module.is_some() || !item.symbol.is_empty() {
                        let label = if item.module.is_none() {
                            "Complete symbol"
                        } else if item.symbol.is_empty() {
                            "Insert import"
                        } else {
                            "Complete & import"
                        };
                        if ui.button(label).clicked() || confirm {
                            let (line, caret) = insert(text, self.cursor, item);
                            edit = Some((line, Some(caret)));
                        }
                    } else if ui
                        .add_enabled(text.is_empty(), egui::Button::new("Load in empty editor"))
                        .on_disabled_hover_text("Use an empty .ez tab to keep existing work")
                        .clicked()
                    {
                        text.push_str(&item.source);
                        edit = Some((1, Some(0)));
                    }
                    if let Some(line) = item.definition {
                        if ui
                            .button(format!("Go to L{line}"))
                            .on_hover_text("First indexed declaration in this file")
                            .clicked()
                        {
                            edit = Some((line, None));
                        }
                    }
                    if ui.button("Copy source").clicked() {
                        ui.ctx().copy_text(item.source.to_owned());
                    }
                    ui.small(format!(
                        "{} matches · ↑ ↓ select · Enter complete",
                        matches.len()
                    ));
                });
                if let Some(check) = &self.check {
                    ui.label(format!(
                        "{} · {}",
                        check.token,
                        check.message.as_deref().unwrap_or("Checking draft…")
                    ));
                } else if !item.notes.is_empty() {
                    ui.label(&item.notes);
                }
                egui::ScrollArea::both()
                    .id_salt(("definition", &item.label))
                    .show(ui, |ui| {
                        ui.monospace(&item.source);
                    });
            });
        if edit.is_some() || !self.open {
            self.dismiss();
        }
        edit
    }
}
#[cfg(test)]
#[path = "callback_tests.rs"]
mod callback_tests;
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn bundled_examples_and_utf8_completion() {
        let items = items();
        assert!(items.iter().any(|it| it.label == "BOJ 10999 · manual"));
        let d = items.iter().find(|it| it.symbol == "dijkstra").unwrap();
        let mut s = String::from("# 거리\ndij");
        let at = s.len();
        let (line, caret) = insert(&mut s, at, d);
        assert_eq!((line, caret), (3, s.len()));
        assert_eq!(s, "import ez.graph\n# 거리\ndijkstra");
        let at = s.len();
        insert(&mut s, at, d);
        assert_eq!(s.lines().filter(|l| *l == "import ez.graph").count(), 1);
    }
}
