mod runner;

use eframe::egui;
use runner::{Job, Report};
use std::{
    fs,
    path::Path,
    sync::mpsc::{self, Receiver},
    thread,
    time::Duration,
};

const SOURCE: &str = include_str!("../../examples/prefix.al");
const SAMPLE: &str = "5 3\n1 2 3 4 5\n1 3\n2 5\n4 4\n";
const EXPECTED: &str = "6\n14\n4\n";

struct Studio {
    draft: Job,
    path: String,
    result: Report,
    receiver: Option<Receiver<Report>>,
    edited_during_job: bool,
    page: usize,
}

impl Default for Studio {
    fn default() -> Self {
        let local = if cfg!(windows) {
            "build/alc.exe"
        } else {
            "build/alc"
        };
        Self {
            draft: Job {
                source: SOURCE.into(),
                input: SAMPLE.into(),
                expected: EXPECTED.into(),
                compare: true,
                compiler: if Path::new(local).exists() {
                    local.into()
                } else {
                    "alc".into()
                },
                cxx: "g++".into(),
                debug: true,
            },
            path: "main.al".into(),
            result: Report {
                status: "Ready · local trusted code only".into(),
                ..Default::default()
            },
            receiver: None,
            edited_during_job: false,
            page: 0,
        }
    }
}

impl Studio {
    fn invalidate(&mut self) {
        self.edited_during_job = self.receiver.is_some();
        self.result = Report {
            status: "Edited · run or generate again".into(),
            ..Default::default()
        };
    }

    fn start(&mut self, run: bool) {
        if self.receiver.is_some() {
            return;
        }
        let job = self.draft.clone();
        let (tx, rx) = mpsc::channel();
        self.receiver = Some(rx);
        self.edited_during_job = false;
        self.result = Report {
            status: "Working…".into(),
            ..Default::default()
        };
        thread::spawn(move || {
            let report = runner::execute(job, run).unwrap_or_else(|e| Report {
                status: "Toolchain error".into(),
                stderr: e.to_string(),
                ..Default::default()
            });
            let _ = tx.send(report);
        });
    }

    fn poll(&mut self, ctx: &egui::Context) {
        if let Some(rx) = &self.receiver {
            let report = match rx.try_recv() {
                Ok(report) => report,
                Err(mpsc::TryRecvError::Empty) => {
                    ctx.request_repaint_after(Duration::from_millis(50));
                    return;
                }
                Err(mpsc::TryRecvError::Disconnected) => Report {
                    status: "Worker stopped".into(),
                    ..Default::default()
                },
            };
            self.receiver = None;
            if !self.edited_during_job {
                self.result = report;
            }
        }
    }
}
impl eframe::App for Studio {
    fn update(&mut self, ctx: &egui::Context, _frame: &mut eframe::Frame) {
        self.poll(ctx);
        egui::TopBottomPanel::top("toolbar").show(ctx, |ui| {
            ui.horizontal(|ui| {
                ui.heading("AL Studio");
                ui.label(concat!("v", env!("CARGO_PKG_VERSION"), " · prototype"));
                ui.separator();
                let idle = self.receiver.is_none();
                if ui
                    .add_enabled(idle, egui::Button::new("Generate release C++"))
                    .clicked()
                {
                    self.start(false);
                    self.page = 1;
                }
                if ui
                    .add_enabled(idle, egui::Button::new("Run sample"))
                    .clicked()
                {
                    self.start(true);
                    self.page = 0;
                }
                if ui.checkbox(&mut self.draft.debug, "Debug checks").changed() {
                    self.invalidate();
                }
                ui.label(&self.result.status);
            });
            ui.horizontal(|ui| {
                ui.label("AL compiler");
                if ui.text_edit_singleline(&mut self.draft.compiler).changed() {
                    self.invalidate();
                }
                ui.label("C++ compiler");
                if ui.text_edit_singleline(&mut self.draft.cxx).changed() {
                    self.invalidate();
                }
                ui.label("AL file");
                ui.text_edit_singleline(&mut self.path);
                if ui.button("Open").clicked() {
                    match fs::read_to_string(&self.path) {
                        Ok(s) => {
                            self.draft.source = s;
                            self.invalidate();
                            self.result.status = "Opened".into();
                        }
                        Err(e) => self.result.status = e.to_string(),
                    }
                }
                if ui.button("Save").clicked() {
                    self.result.status = match fs::write(&self.path, &self.draft.source) {
                        Ok(()) => "Saved".into(),
                        Err(e) => e.to_string(),
                    };
                }
            });
        });
        egui::SidePanel::right("sample")
            .resizable(true)
            .default_width(400.0)
            .show(ctx, |ui| {
                ui.horizontal(|ui| {
                    ui.selectable_value(&mut self.page, 0, "Sample");
                    ui.selectable_value(&mut self.page, 1, "Generated C++");
                });
                ui.separator();
                egui::ScrollArea::vertical().show(ui, |ui| {
                    if self.page == 0 {
                        ui.label("Input");
                        if ui
                            .add(
                                egui::TextEdit::multiline(&mut self.draft.input)
                                    .code_editor()
                                    .desired_rows(6)
                                    .desired_width(f32::INFINITY),
                            )
                            .changed()
                        {
                            self.invalidate();
                        }
                        if ui
                            .checkbox(
                                &mut self.draft.compare,
                                "Compare whitespace-delimited output",
                            )
                            .changed()
                        {
                            self.invalidate();
                        }
                        ui.label("Expected");
                        if ui
                            .add(
                                egui::TextEdit::multiline(&mut self.draft.expected)
                                    .code_editor()
                                    .desired_rows(4)
                                    .desired_width(f32::INFINITY),
                            )
                            .changed()
                        {
                            self.invalidate();
                        }
                        ui.label("Actual");
                        ui.add(
                            egui::TextEdit::multiline(&mut self.result.stdout)
                                .code_editor()
                                .interactive(false)
                                .desired_rows(5)
                                .desired_width(f32::INFINITY),
                        );
                        ui.label("Diagnostics");
                        ui.add(
                            egui::TextEdit::multiline(&mut self.result.stderr)
                                .code_editor()
                                .interactive(false)
                                .desired_rows(5)
                                .desired_width(f32::INFINITY),
                        );
                    } else {
                        if self.result.cpp.is_empty() && !self.result.stderr.is_empty() {
                            ui.label(&self.result.stderr);
                        }
                        if self.result.debug {
                            ui.label("Debug translation. Generate release C++ before exporting.");
                        }
                        if ui
                            .add_enabled(
                                !self.result.debug
                                    && !self.result.cpp.is_empty()
                                    && self.receiver.is_none(),
                                egui::Button::new("Copy release C++"),
                            )
                            .clicked()
                        {
                            ui.ctx().copy_text(self.result.cpp.clone());
                        }
                        ui.add(
                            egui::TextEdit::multiline(&mut self.result.cpp)
                                .code_editor()
                                .interactive(false)
                                .desired_width(f32::INFINITY)
                                .desired_rows(30),
                        );
                    }
                });
            });
        egui::CentralPanel::default().show(ctx, |ui| {
            ui.label("AL source");
            egui::ScrollArea::both().show(ui, |ui| {
                if ui
                    .add(
                        egui::TextEdit::multiline(&mut self.draft.source)
                            .code_editor()
                            .desired_width(f32::INFINITY)
                            .desired_rows(35),
                    )
                    .changed()
                {
                    self.invalidate();
                }
            });
        });
    }
}
fn main() -> eframe::Result {
    let options = eframe::NativeOptions {
        viewport: egui::ViewportBuilder::default().with_inner_size([1280.0, 820.0]),
        ..Default::default()
    };
    eframe::run_native(
        "AL Studio",
        options,
        Box::new(|_| Ok(Box::new(Studio::default()))),
    )
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn editing_invalidates_finished_and_inflight_exports() {
        let mut studio = Studio::default();
        studio.result.cpp = "old.cpp".into();
        studio.invalidate();
        assert!(studio.result.cpp.is_empty());

        let (tx, rx) = mpsc::channel();
        studio.receiver = Some(rx);
        studio.draft.source = "print 10".into();
        studio.invalidate();
        tx.send(Report {
            cpp: "old.cpp".into(),
            status: "AC (sample)".into(),
            ..Default::default()
        })
        .unwrap();
        studio.poll(&egui::Context::default());
        assert!(studio.receiver.is_none());
        assert!(studio.result.cpp.is_empty());
        assert!(studio.result.status.starts_with("Edited"));
    }
}
