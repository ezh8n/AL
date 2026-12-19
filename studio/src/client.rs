//! The UI polls the mailbox. Only the worker owns a command or waits for it.
use crate::{
    runner::{self, Action, Job, Report},
    workspace::{self, Snapshot},
};
use serde::{Deserialize, Serialize};
use std::{
    fs, io,
    path::{Path, PathBuf},
    sync::{
        atomic::{AtomicBool, Ordering},
        mpsc::{self, Receiver, TryRecvError},
        Arc,
    },
    thread,
    time::{Instant, SystemTime, UNIX_EPOCH},
};

#[derive(Clone, Debug, Serialize, Deserialize, Default)]
#[serde(default)]
pub struct Sample {
    pub input: String,
    pub compare: bool,
    pub expected: String,
}

#[derive(Clone, Debug, Serialize, Deserialize)]
#[serde(default)]
pub struct Settings {
    pub compiler: String,
    pub cxx: String,
    pub debug: bool,
    pub opt: bool,
    pub exact: bool,
    pub oracle: String,
    pub checker: String,
    pub schema: String,
    pub shrink: String,
    pub seed: u64,
    pub trials: u64,
    pub budget: u64,
    pub boundary: bool,
    pub time_ms: u64,
    pub memory_mib: u64,
    pub samples: Vec<Sample>,
    pub selected: usize,
    pub case: String,
    pub tab: usize,
}

impl Default for Settings {
    fn default() -> Self {
        let name = if cfg!(windows) { "ezc.exe" } else { "ezc" };
        let adjacent = std::env::current_exe()
            .ok()
            .and_then(|p| Some(p.parent()?.join(name)));
        let path = adjacent.filter(|p| p.is_file()).or_else(|| {
            let p = std::env::current_dir().ok()?.join("build").join(name);
            p.is_file().then_some(p)
        });
        Self {
            compiler: path
                .unwrap_or_else(|| name.into())
                .to_string_lossy()
                .into_owned(),
            cxx: "g++".into(),
            debug: false,
            opt: false,
            exact: false,
            oracle: String::new(),
            checker: String::new(),
            schema: String::new(),
            shrink: String::new(),
            seed: 32,
            trials: 100,
            budget: 100,
            boundary: false,
            time_ms: 0,
            memory_mib: 0,
            selected: 0,
            tab: 0,
            case: String::new(),
            samples: vec![Sample::default()],
        }
    }
}
fn optional(s: &str) -> Option<PathBuf> {
    (!s.trim().is_empty()).then(|| s.trim().into())
}

impl Settings {
    pub fn job(&self, source: &str, root: &Path) -> Job {
        let sample = &self.samples[self.selected];
        let cases = root.join(".ez-cases");
        Job {
            root: PathBuf::new(),
            source: source.into(),
            input: sample.input.clone(),
            expected: sample.compare.then(|| sample.expected.clone()),
            compiler: self.compiler.clone(),
            cxx: self.cxx.clone(),
            oracle: optional(&self.oracle),
            checker: optional(&self.checker),
            schema: optional(&self.schema),
            case: single_name(&self.case).then(|| cases.join(&self.case)),
            cases,
            shrink: (!self.shrink.is_empty()).then(|| self.shrink.clone()),
            budget: self.budget,
            trials: self.trials,
            seed: self.seed,
            debug: self.debug,
            time_ms: (self.time_ms > 0).then_some(self.time_ms),
            memory_mib: (self.memory_mib > 0).then_some(self.memory_mib),
            opt: self.opt,
            exact: self.exact,
            boundary: self.boundary,
        }
    }
}

fn single_name(s: &str) -> bool {
    Path::new(s).file_name().and_then(|x| x.to_str()) == Some(s)
}

struct Tree(PathBuf);
impl Tree {
    fn new() -> io::Result<Self> {
        let path = std::env::temp_dir().join(format!(
            "ez-studio-{}-{}",
            std::process::id(),
            SystemTime::now()
                .duration_since(UNIX_EPOCH)
                .unwrap_or_default()
                .as_nanos()
        ));
        fs::create_dir(&path)?;
        Ok(Self(path))
    }
}
impl Drop for Tree {
    fn drop(&mut self) {
        let _ = fs::remove_dir_all(&self.0);
    }
}

pub struct Task {
    pub revision: u64,
    pub action: Action,
    pub started: Instant,
    stop: Arc<AtomicBool>,
    rx: Receiver<io::Result<Report>>,
}
impl Task {
    pub fn start(
        ctx: &eframe::egui::Context,
        revision: u64,
        action: Action,
        snapshot: Snapshot,
        fingerprint: u64,
        mut job: Job,
        batch: Option<Vec<Sample>>,
    ) -> Self {
        let (tx, rx) = mpsc::channel();
        let stop = Arc::new(AtomicBool::new(false));
        let flag = stop.clone();
        let ui = ctx.clone();
        thread::spawn(move || {
            let result = (|| {
                let tree = Tree::new()?;
                if snapshot.materialize(&tree.0)? != fingerprint {
                    return Err(stale());
                }
                job.root = tree.0.clone();
                let mut result = if let Some(list) = batch {
                    let mut summary = String::new();
                    let mut failures = 0;
                    let mut last = Report::default();
                    for (i, s) in list.into_iter().enumerate() {
                        if flag.load(Ordering::Acquire) {
                            break;
                        }
                        job.input = s.input;
                        job.expected = s.compare.then_some(s.expected);
                        let report = runner::execute(job.clone(), Action::Sample, flag.clone())?;
                        summary +=
                            &format!("Sample {}  {}\n{}\n", i + 1, report.verdict, report.stdout);
                        if !matches!(report.verdict.as_str(), "OK" | "AC") {
                            failures += 1;
                            summary += &report.stderr;
                            if failures == 1 {
                                last = report;
                            }
                        } else if failures == 0 {
                            last = report;
                        }
                    }
                    last.status = format!("All samples  ·  {failures} failed");
                    last.stdout = summary;
                    last
                } else {
                    runner::execute(job, action, flag.clone())?
                };
                if flag.load(Ordering::Acquire) {
                    return Ok(cancelled());
                }
                if workspace::scan(&snapshot.root)?.fingerprint != fingerprint {
                    return Err(stale());
                }
                if action == Action::Export {
                    result.debug = false;
                }
                Ok(result)
            })();
            let _ = tx.send(result);
            ui.request_repaint();
        });
        Self {
            revision,
            action,
            started: Instant::now(),
            stop,
            rx,
        }
    }
    pub fn cancel(&self) {
        self.stop.store(true, Ordering::Release);
    }
    pub fn poll(&self, revision: u64) -> Option<Report> {
        let result = match self.rx.try_recv() {
            Ok(r) => r,
            Err(TryRecvError::Empty) => return None,
            Err(TryRecvError::Disconnected) => Err(io::Error::other("Worker disconnected")),
        };
        if self.stop.load(Ordering::Acquire) {
            return Some(cancelled());
        }
        if revision != self.revision {
            return Some(failure(stale()));
        }
        Some(result.unwrap_or_else(failure))
    }
}
impl Drop for Task {
    fn drop(&mut self) {
        self.cancel();
    }
}
fn stale() -> io::Error {
    io::Error::new(
        io::ErrorKind::InvalidData,
        "Workspace changed. Previous result discarded.",
    )
}
fn cancelled() -> Report {
    Report {
        status: "Cancelled".into(),
        verdict: "CANCELLED".into(),
        ..Default::default()
    }
}
fn failure(err: io::Error) -> Report {
    Report {
        status: err.to_string(),
        verdict: if err.kind() == io::ErrorKind::InvalidData {
            "STALE"
        } else {
            "TOOL_ERROR"
        }
        .into(),
        stderr: err.to_string(),
        ..Default::default()
    }
}

#[derive(Default, Debug)]
pub struct Case {
    pub original: String,
    pub reduced: String,
    pub details: String,
}
fn local_dir(root: &Path, name: &str) -> io::Result<PathBuf> {
    let p = root.join(name);
    if !p.exists() {
        fs::create_dir(&p)?;
    }
    if !p.is_dir() || p.canonicalize()? != root.canonicalize()?.join(name) {
        return Err(io::Error::other("Invalid project directory"));
    }
    Ok(p)
}
pub fn cases(root: &Path) -> Vec<String> {
    let dir = root.join(".ez-cases");
    if !dir.is_dir() || local_dir(root, ".ez-cases").is_err() {
        return Vec::new();
    }
    let mut names: Vec<_> = fs::read_dir(dir)
        .into_iter()
        .flatten()
        .flatten()
        .filter(|e| e.file_type().is_ok_and(|t| t.is_dir()) && e.path().join("index.txt").is_file())
        .filter_map(|e| e.file_name().into_string().ok())
        .collect();
    names.sort_unstable_by(|a, b| b.cmp(a));
    names
}
pub fn read_case(root: &Path, name: &str) -> io::Result<Case> {
    if !single_name(name) {
        return Err(io::Error::other("Choose a case"));
    }
    let dir = local_dir(root, ".ez-cases")?.join(name);
    let read = |file: &str| -> io::Result<String> {
        let path = dir.join(file);
        if path.canonicalize()? != path || fs::metadata(&path)?.len() > 16 << 20 {
            return Err(io::Error::other("Invalid case data"));
        }
        Ok(String::from_utf8_lossy(&fs::read(path)?).into_owned())
    };
    let meta: serde_json::Value = serde_json::from_str(&read("meta.json")?)?;
    let mut details = String::new();
    for field in [
        "verdict",
        "property",
        "seed",
        "shrink_calls",
        "history",
        "original",
        "reduced_result",
    ] {
        if let Some(v) = meta.get(field) {
            details += &format!("{field}  {v}\n");
        }
    }
    Ok(Case {
        original: read("original.in")?,
        reduced: read("reduced.in")?,
        details,
    })
}
pub fn save_submission(root: &Path, cpp: &str) -> io::Result<PathBuf> {
    use std::io::Write;
    if cpp.is_empty() {
        return Err(io::Error::other("Export a submission first"));
    }
    let dir = local_dir(root, ".ez-export")?;
    for n in 0..10000 {
        let p = dir.join(if n == 0 {
            "submission.cpp".into()
        } else {
            format!("submission-{n}.cpp")
        });
        match fs::OpenOptions::new().write(true).create_new(true).open(&p) {
            Ok(mut f) => {
                f.write_all(cpp.as_bytes())?;
                f.sync_all()?;
                return Ok(p);
            }
            Err(e) if e.kind() == io::ErrorKind::AlreadyExists => continue,
            Err(e) => return Err(e),
        }
    }
    Err(io::Error::other("Submission folder is full"))
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn stale_results_and_cancelled_exports_never_publish() {
        for stop in [false, true] {
            let (tx, rx) = mpsc::channel();
            let task = Task {
                revision: 3,
                action: Action::Export,
                started: Instant::now(),
                stop: Arc::new(AtomicBool::new(stop)),
                rx,
            };
            assert!(task.poll(4).is_none());
            tx.send(Ok(Report {
                cpp: "outdated".into(),
                ..Default::default()
            }))
            .unwrap();
            let report = task.poll(4).unwrap();
            assert!(report.cpp.is_empty());
            assert_eq!(report.verdict, if stop { "CANCELLED" } else { "STALE" });
        }
    }
    #[test]
    fn export_creates_new_files() {
        let root = Tree::new().unwrap();
        let first = save_submission(&root.0, "first").unwrap();
        let second = save_submission(&root.0, "second").unwrap();
        assert_ne!(first, second);
        assert_eq!(fs::read_to_string(first).unwrap(), "first");
    }
    #[test]
    fn cases_are_data_only() {
        let root = Tree::new().unwrap();
        assert!(read_case(&root.0, "../out").is_err());
        let mut c = Settings::default();
        assert!(c.job("main.ez", &root.0).expected.is_none());
        c.samples[0].compare = true;
        assert_eq!(c.job("main.ez", &root.0).expected, Some(String::new()));
    }
}
