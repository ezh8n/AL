//! Large files stay editable without constructing an entire 10,000-line galley each frame.
use eframe::egui::{self, Color32, FontId, Key, RichText};

const LINES: usize = 160;
fn range(text: &str, part: usize) -> std::ops::Range<usize> {
    let mut breaks = text.match_indices('\n').map(|(i, _)| i + 1);
    let start = if part == 0 {
        0
    } else {
        breaks.nth(part * LINES - 1).unwrap_or(text.len())
    };
    let end = breaks.nth(LINES - 1).unwrap_or(text.len());
    start..end
}
#[derive(Default)]
pub struct Editor {
    pub part: usize,
    pub target: usize,
    pub focus: bool,
    pub cursor: usize,
    pub nonce: u64,
    library: crate::library::Browser,
}
impl Editor {
    pub fn show(&mut self, ui: &mut egui::Ui, path: &str, text: &mut String) -> bool {
        let count = text.as_bytes().iter().filter(|&&c| c == b'\n').count() + 1;
        let last = (count - 1) / LINES;
        self.part = self.part.min(last);
        ui.horizontal(|ui| {
            if path.ends_with(".ez") {
                self.library.button(ui, text);
            }
            ui.strong(path);
            ui.with_layout(egui::Layout::right_to_left(egui::Align::Center), |ui| {
                if ui.small_button("Go").clicked() {
                    self.jump(self.target.clamp(1, count));
                }
                ui.add(
                    egui::DragValue::new(&mut self.target)
                        .range(1..=count)
                        .prefix("Ln "),
                );
                if last > 0 {
                    if ui
                        .add_enabled(self.part < last, egui::Button::new("Next"))
                        .clicked()
                    {
                        self.jump((self.part + 1) * LINES + 1);
                    }
                    if ui
                        .add_enabled(self.part > 0, egui::Button::new("Prev"))
                        .clicked()
                    {
                        self.jump((self.part - 1) * LINES + 1);
                    }
                    ui.small(format!(
                        "{}–{} / {count}",
                        self.part * LINES + 1,
                        ((self.part + 1) * LINES).min(count)
                    ));
                } else {
                    ui.small(format!("{count} lines"));
                }
            });
        });
        if last != 0 {
            if ui.input_mut(|i| i.consume_key(egui::Modifiers::CTRL, Key::PageDown))
                && self.part < last
            {
                self.jump((self.part + 1) * LINES + 1);
            }
            if ui.input_mut(|i| i.consume_key(egui::Modifiers::CTRL, Key::PageUp)) && self.part > 0
            {
                self.jump((self.part - 1) * LINES + 1);
            }
        }
        ui.separator();
        let span = range(text, self.part);
        let mut piece = text[span.clone()].to_owned();
        let first = self.part * LINES + 1;
        let n = piece.bytes().filter(|c| *c == b'\n').count() + 1;
        let font = FontId::monospace(15.);
        let line = ui.fonts(|f| f.row_height(&font));
        let mut changed = false;
        let id = ui.make_persistent_id(("source", path, self.part, self.nonce));
        let mut scroll = egui::ScrollArea::both()
            .id_salt((path, self.part, self.nonce))
            .auto_shrink([false, false]);
        if self.focus {
            scroll = scroll
                .vertical_scroll_offset((self.target.saturating_sub(first + 3)) as f32 * line);
        }
        scroll.show(ui, |ui| {
            ui.horizontal_top(|ui| {
                let numbers = (first..first + n)
                    .map(|i| format!("{i:>4}"))
                    .collect::<Vec<_>>()
                    .join("\n");
                ui.add(
                    egui::Label::new(
                        RichText::new(numbers)
                            .font(font.clone())
                            .color(Color32::from_rgb(110, 133, 158)),
                    )
                    .selectable(false),
                );
                let mut code = egui::TextEdit::multiline(&mut piece)
                    .id(id)
                    .font(font)
                    .code_editor()
                    .frame(false)
                    .desired_rows(30)
                    .desired_width(f32::INFINITY)
                    .margin(egui::Margin::ZERO)
                    .lock_focus(true);
                let mut layout = |ui: &egui::Ui, s: &dyn egui::TextBuffer, _: f32| {
                    ui.fonts(|f| {
                        f.layout_no_wrap(
                            s.as_str().to_owned(),
                            FontId::monospace(15.),
                            Color32::from_rgb(220, 232, 241),
                        )
                    })
                };
                code = code.layouter(&mut layout);
                let mut output = code.show(ui);
                if self.focus {
                    output.response.request_focus();
                    let offset = piece
                        .split_inclusive('\n')
                        .take(self.target.saturating_sub(first))
                        .map(|s| s.chars().count())
                        .sum();
                    output
                        .state
                        .cursor
                        .set_char_range(Some(egui::text::CCursorRange::one(
                            egui::text::CCursor::new(offset),
                        )));
                    output.state.store(ui.ctx(), id);
                    self.focus = false;
                }
                if let Some(r) = output.cursor_range {
                    self.library.cursor = span.start
                        + piece
                            .char_indices()
                            .nth(r.primary.index)
                            .map_or(piece.len(), |(byte, _)| byte);
                    self.cursor = first
                        + piece
                            .chars()
                            .take(r.primary.index)
                            .filter(|c| *c == '\n')
                            .count();
                }
                changed = output.response.changed();
            });
        });
        if changed {
            text.replace_range(span, &piece);
        }
        if path.ends_with(".ez") {
            if let Some(line) = self.library.show(ui.ctx(), text) {
                self.nonce += 1;
                self.jump(line);
                return true;
            }
        }
        changed
    }
    pub fn jump(&mut self, line: usize) {
        self.target = line.max(1);
        self.part = (self.target - 1) / LINES;
        self.focus = true;
    }
    pub fn reset(&mut self) {
        self.library = Default::default();
        self.nonce += 1;
        self.jump(1);
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn pages_cover_unicode_file_without_losing_newlines() {
        let text = (0..10000)
            .map(|i| format!("# {i} 경계\n"))
            .collect::<String>();
        let parts = (0..=10000 / LINES)
            .map(|i| &text[range(&text, i)])
            .collect::<String>();
        assert_eq!(text, parts);
        assert!(text[range(&text, 62)].starts_with("# 9920 "));
    }
}
