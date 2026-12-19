//! Local source browser. Only an explicit edit changes the in-memory document.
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
    pub fn dismiss(&mut self) -> bool {
        std::mem::take(&mut self.open)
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
            self.query = if hot {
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
                let mut matches: Vec<_> = self
                    .local
                    .iter()
                    .chain(items())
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
                ui.separator();
                ui.horizontal_wrapped(|ui| {
                    if item.module.is_some() || !item.symbol.is_empty() {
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
                if !item.notes.is_empty() {
                    ui.label(&item.notes);
                }
                egui::ScrollArea::both()
                    .id_salt(("definition", &item.label))
                    .show(ui, |ui| {
                        ui.monospace(&item.source);
                    });
            });
        if edit.is_some() {
            self.open = false;
        }
        edit
    }
}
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
