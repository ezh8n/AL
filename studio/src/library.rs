//! Local source browser. Only an explicit edit changes the in-memory document.
use eframe::egui::{self, Key, Modifiers};
use std::sync::OnceLock;
include!(concat!(env!("OUT_DIR"), "/sources.rs"));

#[derive(Default)]
pub struct Browser {
    open: bool,
    query: String,
    selected: usize,
    pub cursor: usize,
}

struct Item {
    label: String,
    source: &'static str,
    module: Option<&'static str>,
    symbol: &'static str,
    notes: String,
}
fn items() -> &'static [Item] {
    static INDEX: OnceLock<Vec<Item>> = OnceLock::new();
    INDEX.get_or_init(|| {
        let mut index = Vec::new();
        let data: serde_json::Value =
            serde_json::from_str(include_str!("../../stdlib/catalog.json")).unwrap();
        let entries = data["algorithms"].as_array().unwrap();
        for &(name, src) in SOURCES {
            let module = name.starts_with("ez.").then_some(name);
            index.push(Item {
                label: name.to_owned(),
                source: src,
                module,
                symbol: "",
                notes: String::new(),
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
                            "{}   ·   Time {}   ·   Space {}",
                            a["name"].as_str().unwrap_or(""),
                            a["time"].as_str().unwrap_or(""),
                            a["space"].as_str().unwrap_or("")
                        )
                    })
                    .unwrap_or_default();
                let source = tail.split("\nfn ").next().unwrap().trim_end();
                index.push(Item {
                    label: format!("{name}    {signature}"),
                    source,
                    module,
                    symbol,
                    notes,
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
fn insert(text: &mut String, at: usize, item: &Item) -> usize {
    let module = item.module.unwrap();
    let import = format!("import {module}");
    if !item.symbol.is_empty() && text.is_char_boundary(at) {
        let before = prefix(text, at);
        let start = if item.symbol.starts_with(before) {
            at - before.len()
        } else {
            at
        };
        text.replace_range(start..at, item.symbol);
    } else if item.symbol.is_empty() && text.is_char_boundary(at) {
        let line_start = text[..at].rfind('\n').map_or(0, |i| i + 1);
        if text[line_start..at].starts_with("import ") && import.starts_with(&text[line_start..at])
        {
            text.replace_range(line_start..at, &import);
            return 1 + text[..line_start].matches('\n').count();
        }
    }
    let mut line = 1 + text.get(..at).unwrap_or_default().matches('\n').count();
    if !text.lines().any(|l| l.trim() == import) {
        text.insert_str(0, &format!("{import}\n"));
        line += 1;
    }
    line
}

impl Browser {
    pub fn button(&mut self, ui: &mut egui::Ui, src: &str) {
        let hot = ui.input_mut(|i| i.consume_key(Modifiers::CTRL, Key::Space));
        if hot
            || ui
                .small_button("Library")
                .on_hover_text("Ctrl+Space · Modules, signatures and solutions")
                .clicked()
        {
            self.query = if hot {
                prefix(src, self.cursor).to_owned()
            } else {
                String::new()
            };
            self.open = true;
            self.selected = 0;
        }
    }
    pub fn show(&mut self, ctx: &egui::Context, text: &mut String) -> Option<usize> {
        if !self.open {
            return None;
        }
        let mut edit = None;
        egui::Window::new("ez library & BOJ examples")
            .open(&mut self.open)
            .default_size([670.0, 460.0])
            .show(ctx, |ui| {
                if ui
                    .add(
                        egui::TextEdit::singleline(&mut self.query)
                            .hint_text("Filter by module, function or BOJ number")
                            .desired_width(f32::INFINITY),
                    )
                    .changed()
                {
                    self.selected = 0;
                }
                let key = self.query.to_ascii_lowercase();
                let matches: Vec<_> = items()
                    .iter()
                    .filter(|x| x.label.to_ascii_lowercase().contains(&key))
                    .collect();
                if matches.is_empty() {
                    ui.label("No matching entries");
                    return;
                }
                self.selected = self.selected.min(matches.len() - 1);
                egui::ScrollArea::both()
                    .id_salt("choices")
                    .max_height(138.)
                    .show(ui, |ui| {
                        for (i, entry) in matches.iter().enumerate() {
                            if ui
                                .selectable_label(self.selected == i, &entry.label)
                                .clicked()
                            {
                                self.selected = i;
                            }
                        }
                    });
                let item = matches[self.selected];
                ui.separator();
                ui.horizontal(|ui| {
                    if item.module.is_some() {
                        let label = if item.symbol.is_empty() {
                            "Insert import"
                        } else {
                            "Complete & import"
                        };
                        if ui.button(label).clicked() {
                            edit = Some(insert(text, self.cursor, item));
                        }
                    } else if ui
                        .add_enabled(text.is_empty(), egui::Button::new("Load in empty editor"))
                        .on_disabled_hover_text("Use an empty .ez tab to keep existing work")
                        .clicked()
                    {
                        text.push_str(item.source);
                        edit = Some(1);
                    }
                    if ui.button("Copy source").clicked() {
                        ui.ctx().copy_text(item.source.to_owned());
                    }
                    ui.small(format!("{} matches", matches.len()));
                });
                if !item.notes.is_empty() {
                    ui.label(&item.notes);
                }
                egui::ScrollArea::both()
                    .id_salt(("definition", &item.label))
                    .show(ui, |ui| {
                        ui.monospace(item.source);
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
        insert(&mut s, at, d);
        assert_eq!(s, "import ez.graph\n# 거리\ndijkstra");
        let at = s.len();
        insert(&mut s, at, d);
        assert_eq!(s.lines().filter(|l| *l == "import ez.graph").count(), 1);
    }
}
