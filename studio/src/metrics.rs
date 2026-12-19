//! Opt-in timing. No file names, typed characters or source contents are recorded.
use eframe::egui::{self, Event};
use std::{path::PathBuf, time::Instant};

#[derive(Default)]
pub struct Frames {
    path: Option<PathBuf>,
    start: Option<(Instant, bool)>,
    pending: Option<(Instant, bool, u64)>,
    timings: Vec<(u128, bool)>,
}
impl Frames {
    pub fn new() -> Self {
        Self {
            path: std::env::var_os("EZ_STUDIO_TIMINGS").map(Into::into),
            ..Default::default()
        }
    }
    pub fn input(&mut self, ctx: &egui::Context, raw: &egui::RawInput, running: bool) {
        if self.path.is_none() {
            return;
        }
        if self
            .pending
            .is_some_and(|(_, _, frame)| frame < ctx.cumulative_frame_nr())
        {
            let (ts, busy, _) = self.pending.take().unwrap();
            self.timings.push((ts.elapsed().as_micros(), busy));
        }
        self.start = raw
            .events
            .iter()
            .any(|e| matches!(e, Event::Text(_) | Event::Key { pressed: true, .. }))
            .then(|| (Instant::now(), running));
    }
    pub fn edited(&mut self, ctx: &egui::Context) {
        if let Some((start, busy)) = self.start.take() {
            self.pending = Some((start, busy, ctx.cumulative_frame_nr()));
            ctx.request_repaint();
        }
    }
    pub fn finish(&self) {
        use std::io::Write;
        if let Some(path) = &self.path {
            if let Ok(mut out) = std::fs::OpenOptions::new()
                .write(true)
                .create_new(true)
                .open(path)
            {
                let _ = writeln!(out, "input_to_next_frame_us,worker_active");
                for (n, b) in &self.timings {
                    let _ = writeln!(out, "{n},{b}");
                }
            }
        }
    }
}
