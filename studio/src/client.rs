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
    pub trace_peer: String,
    pub trace_limit: u64,
    pub judge: crate::analysis::Judge,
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
            trace_peer: String::new(),
            trace_limit: 10_000,
            judge: Default::default(),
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
            trace_limit: self.trace_limit,
            reference: optional(&self.trace_peer).map(crate::playback::Reference::File),
            judge: self.judge.clone(),
            recording: None,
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

// Keep the CLI reports in sample order. A successful unchecked run cannot
// establish AC for the batch, even if the last sample matched its answer.
fn run_samples(
    mut job: Job,
    samples: Vec<Sample>,
    mut run: impl FnMut(Job) -> io::Result<Report>,
) -> io::Result<Report> {
    if samples.is_empty() {
        return Err(io::Error::other("Add a sample before running"));
    }
    let mut result = Report {
        debug: job.debug,
        ..Default::default()
    };
    let mut replies = Vec::with_capacity(samples.len());
    let (mut accepted, mut unchecked, mut failed) = (0usize, 0usize, 0usize);
    let mut builds = 0u64;
    for (i, sample) in samples.into_iter().enumerate() {
        job.input = sample.input;
        job.expected = sample.compare.then_some(sample.expected);
        let report = run(job.clone())?;
        let n = i + 1;
        match report.verdict.as_str() {
            "CANCELLED" => return Ok(cancelled()),
            "AC" => accepted += 1,
            "OK" => unchecked += 1,
            verdict => {
                if failed == 0 {
                    result.verdict = verdict.to_owned();
                }
                failed += 1;
            }
        }
        result.stdout += &format!("Sample {n}  {}\n{}\n", report.verdict, report.stdout);
        if !report.stderr.is_empty() {
            result.stderr += &format!("Sample {n}  {}\n{}\n", report.verdict, report.stderr);
        }
        if i == 0 {
            result.cpp = report.cpp;
        } else if result.cpp != report.cpp {
            result.cpp.clear();
        }
        builds += report.json["builds"].as_u64().unwrap_or_default();
        replies.push(report.json);
    }
    if failed == 0 {
        result.verdict = if unchecked == 0 { "AC" } else { "OK" }.into();
    }
    result.status =
        format!("All samples  ·  {accepted} AC  ·  {unchecked} unchecked  ·  {failed} failed");
    result.json = serde_json::json!({
        "verdict": result.verdict,
        "cases": replies.len(),
        "accepted": accepted,
        "unchecked": unchecked,
        "failed": failed,
        "builds": builds,
    });
    result.json["samples"] = serde_json::Value::Array(replies);
    Ok(result)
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
                    run_samples(job, list, |sample| {
                        if flag.load(Ordering::Acquire) {
                            return Ok(cancelled());
                        }
                        runner::execute(sample, Action::Sample, flag.clone())
                    })?
                } else if action == Action::Trace {
                    crate::playback::capture(job, flag.clone())?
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
#[derive(Debug)]
struct Stale;

impl std::fmt::Display for Stale {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        f.write_str("Workspace changed. Previous result discarded.")
    }
}
impl std::error::Error for Stale {}

fn stale() -> io::Error {
    io::Error::other(Stale)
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
        verdict: if err.get_ref().is_some_and(|e| e.is::<Stale>()) {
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

    fn batch(verdicts: &[&str]) -> Report {
        let samples = verdicts
            .iter()
            .enumerate()
            .map(|(i, &verdict)| Sample {
                input: i.to_string(),
                compare: verdict != "OK",
                expected: String::new(),
            })
            .collect();
        let mut calls = 0;
        run_samples(Job::default(), samples, |job| {
            let verdict = verdicts[calls];
            assert_eq!(job.input, calls.to_string());
            assert_eq!(job.expected.as_deref(), (verdict != "OK").then_some(""));
            calls += 1;
            Ok(Report {
                verdict: verdict.into(),
                stdout: format!("output {calls}"),
                stderr: if matches!(verdict, "AC" | "OK") {
                    String::new()
                } else {
                    format!("error {calls}")
                },
                cpp: "int main() {}".into(),
                json: serde_json::json!({"verdict": verdict, "cases": 1, "builds": 1}),
                ..Default::default()
            })
        })
        .unwrap()
    }

    #[test]
    fn batch_requires_every_sample_to_be_checked_for_ac() {
        for pair in [["OK", "AC"], ["AC", "OK"], ["OK", "OK"], ["AC", "AC"]] {
            let r = batch(&pair);
            let unchecked = pair.iter().filter(|&&v| v == "OK").count();
            assert_eq!(r.verdict, if unchecked == 0 { "AC" } else { "OK" });
            assert_eq!(r.json["verdict"], r.verdict);
            assert_eq!(r.json["cases"], 2);
            assert_eq!(r.json["builds"], 2);
            assert_eq!(r.json["failed"], 0);
            assert_eq!(r.json["accepted"], 2 - unchecked);
            assert_eq!(r.json["unchecked"], unchecked);
            assert_eq!(r.json["samples"][0]["verdict"], pair[0]);
            assert_eq!(r.json["samples"][1]["verdict"], pair[1]);
            assert!(!r.cpp.is_empty() && r.debug);
        }
    }

    #[test]
    fn batch_preserves_first_failure_and_each_diagnostic() {
        let r = batch(&["OK", "WA", "RE", "AC"]);
        assert_eq!(r.verdict, "WA");
        assert_eq!(r.json["failed"], 2);
        assert_eq!(r.json["cases"], 4);
        assert_eq!(r.json["samples"][2]["verdict"], "RE");
        assert!(r.status.contains("2 failed"));
        assert!(r.stdout.contains("Sample 4  AC"));
        assert!(!r.stdout.contains("error"));
        assert!(r.stderr.contains("Sample 2  WA\nerror 2"));
        assert!(r.stderr.contains("Sample 3  RE\nerror 3"));
    }

    #[test]
    fn cancelled_batch_discards_partial_report_and_preview() {
        let r = batch(&["AC", "CANCELLED", "AC"]);
        assert_eq!(r.verdict, "CANCELLED");
        assert!(r.stdout.is_empty() && r.cpp.is_empty() && r.json.is_null());
    }

    #[test]
    fn invalid_engine_output_is_a_tool_failure() {
        let data = io::Error::new(io::ErrorKind::InvalidData, "unexpected response");
        assert_eq!(failure(data).verdict, "TOOL_ERROR");
        assert_eq!(failure(stale()).verdict, "STALE");
    }

    #[test]
    fn stale_and_cancelled_exports_and_recordings_never_publish() {
        for (action, stop) in [
            (Action::Export, false),
            (Action::Export, true),
            (Action::Interact, false),
            (Action::Interact, true),
        ] {
            let (tx, rx) = mpsc::channel();
            let task = Task {
                revision: 3,
                action,
                started: Instant::now(),
                stop: Arc::new(AtomicBool::new(stop)),
                rx,
            };
            assert!(task.poll(4).is_none());
            tx.send(Ok(Report {
                cpp: "outdated".into(),
                recording: Some(crate::analysis::Recording {
                    data: b"unpublished".as_slice().into(),
                    source: "previous.cpp".into(),
                    verdict: "AC".into(),
                    protocol: Default::default(),
                }),
                ..Default::default()
            }))
            .unwrap();
            let report = task.poll(4).unwrap();
            assert!(report.cpp.is_empty());
            assert!(report.recording.is_none());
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
