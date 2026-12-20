//! Studio delegates native builds, execution limits and verdicts to ezc.
//! Each request operates on an already materialized snapshot of the workspace.
#[path = "process.rs"]
mod process;

use crate::analysis::{Interaction, Judge, Profile, Protocol, Recording, RECORD_LIMIT};
use serde::Deserialize;
use serde_json::Value;
use std::{
    fs, io,
    path::{Component, Path, PathBuf},
    process::Command,
    sync::{
        atomic::{AtomicBool, Ordering},
        Arc,
    },
    time::{SystemTime, UNIX_EPOCH},
};

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Action {
    Sample,
    Verify,
    Stress,
    Replay,
    Export,
    Trace,
    Profile,
    StaticProfile,
    Explain,
    CheckCallback,
    Compare,
    Interact,
    ReplayInteraction,
    Doctor,
    Build,
}

impl Action {
    fn label(self) -> &'static str {
        match self {
            Self::Sample => "sample",
            Self::Verify => "verify",
            Self::Stress => "stress",
            Self::Replay => "replay",
            Self::Export => "export",
            Self::Trace => "trace",
            Self::Profile => "profile",
            Self::StaticProfile => "static profile",
            Self::Explain => "plan",
            Self::CheckCallback => "check",
            Self::Compare => "compare",
            Self::Interact => "interact",
            Self::ReplayInteraction => "interaction replay",
            Self::Doctor => "doctor",
            Self::Build => "build",
        }
    }
}

#[derive(Debug, Clone)]
pub struct Job {
    pub root: PathBuf,
    pub cases: PathBuf,
    pub source: PathBuf,
    pub input: String,
    pub expected: Option<String>,
    pub compiler: String,
    pub cxx: String,
    pub oracle: Option<PathBuf>,
    pub checker: Option<PathBuf>,
    pub schema: Option<PathBuf>,
    pub case: Option<PathBuf>,
    pub shrink: Option<String>,
    pub budget: u64,
    pub trials: u64,
    pub seed: u64,
    pub debug: bool,
    pub time_ms: Option<u64>,
    pub memory_mib: Option<u64>,
    pub opt: bool,
    pub exact: bool,
    pub boundary: bool,
    pub trace_limit: u64,
    pub reference: Option<crate::playback::Reference>,
    pub judge: Judge,
    pub recording: Option<Recording>,
}

impl Default for Job {
    fn default() -> Self {
        Self {
            root: PathBuf::new(),
            cases: PathBuf::new(),
            source: "main.ez".into(),
            input: String::new(),
            expected: None,
            compiler: String::new(),
            cxx: String::new(),
            oracle: None,
            checker: None,
            schema: None,
            case: None,
            shrink: None,
            budget: 200,
            trials: 100,
            seed: 1,
            debug: true,
            time_ms: None,
            memory_mib: None,
            opt: false,
            exact: false,
            boundary: false,
            trace_limit: 10_000,
            reference: None,
            judge: Judge::default(),
            recording: None,
        }
    }
}

#[derive(Default, Debug, Clone)]
pub struct Report {
    pub cpp: String,
    pub stdout: String,
    pub stderr: String,
    pub verdict: String,
    pub status: String,
    pub debug: bool,
    pub directory: Option<PathBuf>,
    pub json: Value,
    pub timeline: Option<Box<crate::playback::Session>>,
    pub profile: Option<Profile>,
    pub comparison: Option<Box<crate::strategy::Comparison>>,
    pub interaction: Option<Box<Interaction>>,
    pub recording: Option<Recording>,
    pub binary: Option<Vec<u8>>,
    pub artifact: Option<PathBuf>,
}

fn invalid(msg: impl Into<String>) -> io::Error {
    io::Error::new(io::ErrorKind::InvalidInput, msg.into())
}

// Never search the project, working directory or PATH for ezc. An empty
// setting follows the installation, including when a portable folder moves.
pub(crate) fn tool_path(name: &str) -> io::Result<PathBuf> {
    if name.trim().is_empty() {
        return Ok(std::env::current_exe()?.with_file_name(if cfg!(windows) {
            "ezc.exe"
        } else {
            "ezc"
        }));
    }
    let path = PathBuf::from(name.trim());
    if !path.is_absolute() {
        return Err(invalid(
            "Enter an absolute ezc path or restore automatic selection in Tools",
        ));
    }
    Ok(path)
}

// All selection, including the bundled toolchain and system fallback, is
// handled by the same driver as 'ezc doctor'. No process-wide PATH changes.
pub(crate) fn configure_cxx(cmd: &mut Command, name: &str) -> io::Result<()> {
    if !name.trim().is_empty() {
        cmd.arg("--cxx").arg(name.trim());
    }
    Ok(())
}

// ezc already excludes its working directory and source tree. Studio runs
// in a snapshot, so the original workspace also needs to be excluded.
fn compiler_command(j: &Job) -> io::Result<Command> {
    let mut cmd = Command::new(tool_path(&j.compiler)?);
    if let (Some(project), Some(path)) = (j.cases.parent(), std::env::var_os("PATH")) {
        if project.is_absolute() && project.parent().is_some() {
            let project = project
                .canonicalize()
                .unwrap_or_else(|_| project.to_owned());
            let outside = std::env::split_paths(&path).filter(|p| {
                p.is_absolute() && p.canonicalize().is_ok_and(|dir| !dir.starts_with(&project))
            });
            cmd.env(
                "PATH",
                std::env::join_paths(outside).map_err(io::Error::other)?,
            );
        }
    }
    cmd.current_dir(&j.root);
    Ok(cmd)
}

fn source_path(root: &Path, path: &Path, schema: bool) -> io::Result<()> {
    let ext = path.extension().and_then(|s| s.to_str());
    let supported = ext == Some("ez") || !schema && matches!(ext, Some("cpp" | "cc" | "cxx"));
    if !supported
        || path
            .components()
            .any(|p| !matches!(p, Component::Normal(_) | Component::CurDir))
    {
        return Err(invalid(format!(
            "Unsupported workspace file: {}",
            path.display()
        )));
    }
    let local = root.join(path);
    if !local.is_file() || !local.canonicalize()?.starts_with(root.canonicalize()?) {
        return Err(invalid(format!(
            "Missing file in workspace: {}",
            path.display()
        )));
    }
    Ok(())
}

// Only paths owned by this invocation can be removed. Input, expected output
// and generated C++ never overwrite the user's filenames, including main.cpp.
struct Scratch(PathBuf);

impl Scratch {
    fn create(root: &Path) -> io::Result<Self> {
        let stamp = SystemTime::now()
            .duration_since(UNIX_EPOCH)
            .unwrap_or_default()
            .as_nanos();
        for i in 0..100 {
            let path = root.join(format!(".ez-job-{}-{stamp}-{i}", std::process::id()));
            match fs::create_dir(&path) {
                Ok(()) => return Ok(Self(path)),
                Err(e) if e.kind() == io::ErrorKind::AlreadyExists => continue,
                Err(e) => return Err(e),
            }
        }
        Err(io::Error::new(
            io::ErrorKind::AlreadyExists,
            "Cannot create job directory",
        ))
    }

    fn arg(&self, name: &str) -> PathBuf {
        Path::new(self.0.file_name().unwrap()).join(name)
    }

    fn data(&self, name: &str, text: &str) -> io::Result<PathBuf> {
        fs::write(self.0.join(name), text)?;
        Ok(self.arg(name))
    }
}

impl Drop for Scratch {
    fn drop(&mut self) {
        let _ = fs::remove_dir_all(&self.0);
    }
}

// Windows may convert argv to the active ANSI code page before ezc sees it.
// In that case give ezc a relative ASCII path and transfer data via Rust.
fn stage(path: &Path) -> bool {
    cfg!(windows) && !path.as_os_str().as_encoded_bytes().is_ascii()
}

fn check_cases(cases: &Path) -> io::Result<()> {
    if !cases.is_absolute() || cases.file_name().and_then(|s| s.to_str()) != Some(".ez-cases") {
        return Err(invalid(
            "Expected an absolute workspace .ez-cases directory",
        ));
    }
    match fs::symlink_metadata(cases) {
        Ok(m) if !m.is_dir() || m.is_symlink() => Err(invalid("Invalid .ez-cases directory")),
        Err(e) if e.kind() != io::ErrorKind::NotFound => Err(e),
        _ => Ok(()),
    }
}

fn replay_path(j: &Job, scratch: &Scratch) -> io::Result<PathBuf> {
    check_cases(&j.cases)?;
    let case = j
        .case
        .as_deref()
        .ok_or_else(|| invalid("Select a saved case"))?;
    if case.parent() != Some(j.cases.as_path()) || !fs::symlink_metadata(case)?.is_dir() {
        return Err(invalid("Select a case in this workspace"));
    }
    // ezc replays the original and reduced inputs against the current sources.
    // Neither saved command lines nor executable snapshots are ever consulted.
    let staged = stage(case);
    if staged {
        fs::create_dir(scratch.0.join("replay"))?;
    }
    for name in ["index.txt", "original.in", "reduced.in", "schema.ez"] {
        let file = case.join(name);
        match fs::symlink_metadata(&file) {
            Err(e) if name == "schema.ez" && e.kind() == io::ErrorKind::NotFound => continue,
            Ok(m) if m.is_file() => (),
            _ => return Err(invalid(format!("Incomplete case: {}", file.display()))),
        }
        if staged {
            fs::copy(&file, scratch.0.join("replay").join(name))?;
        }
    }
    Ok(if staged {
        scratch.arg("replay")
    } else {
        case.to_owned()
    })
}

// A separate volume can prevent a directory rename. Copy only ordinary case
// files and publish the index last, matching ezc's completion protocol.
fn copy_case(src: &Path, dest: &Path) -> io::Result<()> {
    fs::create_dir(dest)?;
    for file in fs::read_dir(src)? {
        let file = file?;
        let name = file.file_name();
        if name == "index.txt" {
            continue;
        }
        let ty = file.file_type()?;
        if ty.is_file() {
            fs::copy(file.path(), dest.join(name))?;
        } else if ty.is_dir() && name == "original" {
            let to = dest.join(name);
            fs::create_dir(&to)?;
            for child in fs::read_dir(file.path())? {
                let child = child?;
                if !child.file_type()?.is_file() {
                    return Err(invalid("Unexpected case entry"));
                }
                fs::copy(child.path(), to.join(child.file_name()))?;
            }
        } else {
            return Err(invalid("Unexpected case entry"));
        }
    }
    fs::copy(src.join("index.txt"), dest.join("index.txt"))?;
    Ok(())
}

struct CaseOutput {
    dest: PathBuf,
    arg: PathBuf,
}

impl CaseOutput {
    fn new(j: &Job, scratch: &Scratch) -> io::Result<Self> {
        check_cases(&j.cases)?;
        let id = scratch.0.file_name().unwrap().to_string_lossy();
        let dest = j
            .cases
            .join(format!("case-{}", id.trim_start_matches(".ez-job-")));
        let arg = if stage(&dest) {
            scratch.arg("case")
        } else {
            dest.clone()
        };
        Ok(Self { dest, arg })
    }

    fn finish(&self, root: &Path, report: &mut Report) -> io::Result<()> {
        // Never follow a path from the CLI response. Check the one we assigned.
        if report.json.get("directory").is_none() {
            return Ok(());
        }
        let saved = root.join(&self.arg);
        if !fs::symlink_metadata(saved.join("index.txt"))?.is_file() {
            return Err(invalid("Incomplete ezc case"));
        }
        if saved != self.dest {
            fs::create_dir_all(self.dest.parent().unwrap())?;
            if fs::rename(&saved, &self.dest).is_err() {
                copy_case(&saved, &self.dest)?;
            }
            report.stderr = report.stderr.replace(
                self.arg.to_string_lossy().as_ref(),
                self.dest.to_string_lossy().as_ref(),
            );
        }
        report.json["directory"] = Value::String(self.dest.to_string_lossy().into_owned());
        report.directory = Some(self.dest.clone());
        Ok(())
    }
}

struct Request {
    cmd: Command,
    save: Option<CaseOutput>,
    compare: bool,
    preview: bool,
}

fn interactive_args(cmd: &mut Command, j: &Job, scratch: &Scratch, replay: bool) -> io::Result<()> {
    let judge = &j.judge;
    if !(1..=60_000).contains(&judge.idle_ms) {
        return Err(invalid("Idle timeout must be 1–60000 ms"));
    }
    cmd.arg("--idle-ms").arg(judge.idle_ms.to_string());
    if replay {
        let log = j
            .recording
            .as_ref()
            .ok_or_else(|| invalid("Run a local judge first"))?;
        if log.data.is_empty() || log.data.len() > RECORD_LIMIT {
            return Err(invalid("Invalid replay length (maximum 4 MiB)"));
        }
        fs::write(scratch.0.join("replay.log"), &log.data)?;
        cmd.arg("--replay").arg(scratch.arg("replay.log"));
        return Ok(());
    }
    cmd.arg("--protocol")
        .arg(judge.protocol.name())
        .arg("--seed")
        .arg(judge.seed.to_string())
        .arg("--delay-ms")
        .arg(judge.delay_ms.to_string())
        .arg("--record")
        .arg(scratch.arg("interaction.log"));
    if !judge.hidden.trim().is_empty() {
        cmd.arg("--hidden").arg(judge.hidden.trim());
    }
    if judge.protocol == Protocol::Sphinx && judge.lie {
        cmd.arg("--lie-at")
            .arg(judge.lie_at.to_string())
            .arg("--lie-value")
            .arg(judge.lie_value.to_string());
    }
    Ok(())
}

fn strategy_command(j: &Job, source: bool, reference: bool) -> io::Result<Command> {
    source_path(&j.root, &j.source, true)?;
    let mut cmd = compiler_command(j)?;
    cmd.arg(if source { "emit" } else { "plan" })
        .arg(&j.source)
        .arg(if source { "--release" } else { "--json" });
    if reference {
        cmd.args(["--strategy", "reference"]);
    }
    if j.opt {
        cmd.arg("--opt");
    }
    configure_cxx(&mut cmd, &j.cxx)?;
    Ok(cmd)
}

// A separate, explicit action runs both strategies. Never add an expected
// answer or an oracle to this comparison of the two actual byte streams.
fn compare_command(j: &Job, scratch: &Scratch) -> io::Result<Command> {
    source_path(&j.root, &j.source, true)?;
    let mut cmd = compiler_command(j)?;
    cmd.arg("compare")
        .arg(&j.source)
        .args(["--json", "--input"])
        .arg(scratch.data("compare.in", &j.input)?)
        .args(["--output-bytes", "1048576"]);
    if let Some(ms) = j.time_ms {
        cmd.arg("--time-ms").arg(ms.to_string());
    }
    if let Some(mib) = j.memory_mib {
        cmd.arg("--memory-mib").arg(mib.to_string());
    }
    if j.opt {
        cmd.arg("--opt");
    }
    configure_cxx(&mut cmd, &j.cxx)?;
    Ok(cmd)
}

fn comparison_report(
    output: std::process::Output,
    mut pair: crate::strategy::Comparison,
) -> io::Result<Report> {
    let diagnostic = String::from_utf8_lossy(&output.stderr);
    let json: Value = serde_json::from_slice(&output.stdout)
        .map_err(|e| io::Error::other(format!("Invalid ezc compare JSON: {e}\n{diagnostic}")))?;
    let execution = crate::strategy::Execution::decode(&json, output.status.code())?;
    let verdict = json["verdict"].as_str().unwrap_or_default().to_owned();
    let mut messages = Vec::new();
    for (side, data) in [
        ("Comparison", &json),
        ("Reference", &json["reference"]),
        ("Selected", &json["selected"]),
    ] {
        if let Some(s) = data["stderr"].as_str().filter(|s| !s.is_empty()) {
            messages.push(format!("{side}\n{s}"));
        }
    }
    if !diagnostic.is_empty() {
        messages.push(diagnostic.into_owned());
    }
    let mut report = Report {
        status: format!("{verdict} (compare)"),
        verdict,
        stderr: messages.join("\n"),
        json,
        ..Default::default()
    };
    if let Some(execution) = execution {
        report.stdout = execution.selected.stdout.clone();
        pair.attach(execution)?;
        report.comparison = Some(Box::new(pair));
    } else if report.stderr.is_empty() {
        report.stderr =
            "The two runs did not both complete. Check the compiler and sample input.".into();
    }
    Ok(report)
}

// The same isolated snapshot and optimizer flags feed all requests.
// A cancelled or failed command never publishes a half-finished comparison.
fn compare_strategies(
    j: &Job,
    action: Action,
    scratch: &Scratch,
    cancel: &AtomicBool,
) -> io::Result<Report> {
    use crate::strategy::{Comparison, Explanation, Listing, Version};
    let mut pair = Vec::with_capacity(2);
    for reference in [true, false] {
        let mut parts = Vec::with_capacity(2);
        for source in [false, true] {
            let cmd = strategy_command(j, source, reference)?;
            let Some(output) = process::run(cmd, &scratch.0, cancel)? else {
                return Ok(cancelled(action, false));
            };
            if !output.status.success() {
                let verdict = if output.status.code() == Some(1) {
                    "CE"
                } else {
                    "TOOL_ERROR"
                };
                let stage = if source { "emit" } else { "plan" };
                return Ok(Report {
                    status: format!("{verdict} ({stage})"),
                    verdict: verdict.into(),
                    stderr: String::from_utf8_lossy(&output.stderr).into_owned(),
                    ..Default::default()
                });
            }
            parts.push(output.stdout);
        }
        let code = Listing::new(parts.pop().unwrap())?;
        let analysis = Explanation::decode(&parts[0])?;
        pair.push(Version { analysis, code });
    }
    let selected = pair.pop().unwrap();
    let reference = pair.pop().unwrap();
    let mut pair = Comparison::new(reference, selected, j.opt);
    pair.bind_source(&j.source, fs::read_to_string(j.root.join(&j.source))?);
    if action == Action::Compare {
        let cmd = compare_command(j, scratch)?;
        let Some(output) = process::run(cmd, &scratch.0, cancel)? else {
            return Ok(cancelled(action, false));
        };
        return comparison_report(output, pair);
    }
    Ok(Report {
        status: "OK (strategy comparison)".into(),
        verdict: "OK".into(),
        comparison: Some(Box::new(pair)),
        ..Default::default()
    })
}

fn request(j: &Job, action: Action, scratch: &Scratch) -> io::Result<Request> {
    if action == Action::Doctor {
        let mut cmd = compiler_command(j)?;
        cmd.args(["doctor", "--json"]);
        configure_cxx(&mut cmd, &j.cxx)?;
        return Ok(Request {
            cmd,
            save: None,
            compare: false,
            preview: false,
        });
    }
    let profile = matches!(action, Action::Profile | Action::StaticProfile);
    let dialogue = matches!(action, Action::Interact | Action::ReplayInteraction);
    source_path(&j.root, &j.source, action == Action::Trace || profile)?;
    let mut cmd = compiler_command(j)?;
    cmd.arg(match action {
        Action::Sample => "run",
        Action::StaticProfile => "profile",
        Action::ReplayInteraction => "interact",
        _ => action.label(),
    })
    .arg(&j.source);
    if action == Action::StaticProfile {
        cmd.args(["--static", "--json"]);
        if j.opt {
            cmd.arg("--opt");
        }
        return Ok(Request {
            cmd,
            save: None,
            compare: false,
            preview: false,
        });
    }
    if action != Action::Trace && !profile && !dialogue {
        cmd.arg(
            if !matches!(action, Action::Build | Action::Export) && j.debug {
                "--debug"
            } else {
                "--release"
            },
        );
    }
    configure_cxx(&mut cmd, &j.cxx)?;
    if j.opt {
        cmd.arg("--opt");
    }
    if action == Action::Export {
        cmd.args(["--target", "cpp", "-o"])
            .arg(scratch.arg("submission.cpp"));
        return Ok(Request {
            cmd,
            save: None,
            compare: false,
            preview: true,
        });
    }
    if action == Action::Build {
        cmd.args(["--json", "-o"]).arg(scratch.arg("program.exe"));
        return Ok(Request {
            cmd,
            save: None,
            compare: false,
            preview: false,
        });
    }
    cmd.args(["--json", "--output-bytes", "1048576"]);
    if let Some(ms) = j.time_ms {
        cmd.arg("--time-ms").arg(ms.to_string());
    }
    if let Some(mib) = j.memory_mib {
        cmd.arg("--memory-mib").arg(mib.to_string());
    }
    if matches!(
        action,
        Action::Sample | Action::Verify | Action::Trace | Action::Profile
    ) {
        cmd.arg("--input").arg(scratch.data("sample.in", &j.input)?);
    }
    if dialogue || profile || action == Action::Trace {
        if dialogue {
            interactive_args(&mut cmd, j, scratch, action == Action::ReplayInteraction)?;
        } else if action == Action::Trace {
            cmd.arg("--trace-limit").arg(j.trace_limit.to_string());
        }
        return Ok(Request {
            cmd,
            save: None,
            compare: dialogue,
            preview: false,
        });
    }
    let compare = action != Action::Sample || j.expected.is_some();
    if compare && j.exact {
        cmd.arg("--exact");
    }
    if action != Action::Stress && (action == Action::Sample || j.oracle.is_none()) {
        if let Some(expected) = &j.expected {
            cmd.arg("--expected")
                .arg(scratch.data("expected.txt", expected)?);
        }
    }
    // C++ can be run directly even when it contains local includes that cannot
    // be bundled. Only an explicit export asks ezc to bundle such a program.
    let preview = action == Action::Sample && j.source.extension().is_some_and(|x| x == "ez");
    if preview {
        cmd.arg("--export-cpp").arg(scratch.arg("submission.cpp"));
    }
    if action != Action::Sample {
        for (key, path) in [
            ("--against", &j.oracle),
            ("--checker", &j.checker),
            ("--schema", &j.schema),
        ] {
            if let Some(p) = path {
                source_path(&j.root, p, key == "--schema")?;
                cmd.arg(key).arg(p);
            }
        }
    }
    if action == Action::Stress {
        cmd.arg("--trials")
            .arg(j.trials.to_string())
            .arg("--seed")
            .arg(j.seed.to_string());
        if j.boundary {
            cmd.arg("--boundary");
        }
    }
    if action == Action::Replay {
        cmd.arg("--case").arg(replay_path(j, scratch)?);
    }
    let save = if matches!(action, Action::Verify | Action::Stress) {
        let out = CaseOutput::new(j, scratch)?;
        cmd.arg("--out").arg(&out.arg);
        if let Some(shape) = &j.shrink {
            cmd.arg("--shrink")
                .arg(shape)
                .arg("--budget")
                .arg(j.budget.to_string());
        }
        Some(out)
    } else {
        None
    };
    Ok(Request {
        cmd,
        save,
        compare,
        preview,
    })
}

#[derive(Deserialize)]
struct Reply {
    verdict: String,
    stdout: String,
    stderr: String,
    wall_us: u64,
    peak_bytes: u64,
    cases: u64,
}

fn decode(bytes: &[u8], exit: Option<i32>, action: Action, compare: bool) -> io::Result<Report> {
    let invalid_data = |why: String| {
        io::Error::new(
            io::ErrorKind::InvalidData,
            format!(
                "Unexpected ezc {} reply (exit {exit:?}): {why}",
                action.label()
            ),
        )
    };
    let json: Value = serde_json::from_slice(bytes).map_err(|e| invalid_data(e.to_string()))?;
    if action == Action::Doctor {
        let ok = match (json["ok"].as_bool(), exit) {
            (Some(true), Some(0)) => true,
            (Some(false), Some(2)) => false,
            _ => return Err(invalid_data("inconsistent doctor result".into())),
        };
        if ok
            && (!matches!(
                json["source"].as_str(),
                Some("explicit" | "bundled" | "system")
            ) || ["path", "version"]
                .iter()
                .any(|&k| json[k].as_str().is_none_or(str::is_empty))
                || ["version", "cpp20", "int128", "run"]
                    .iter()
                    .any(|&k| json["checks"][k] != true))
        {
            return Err(invalid_data("missing toolchain checks".into()));
        }
        return Ok(Report {
            status: if ok {
                "Toolchain ready"
            } else {
                "Toolchain needs attention"
            }
            .into(),
            verdict: if ok { "OK" } else { "TOOL_ERROR" }.into(),
            stderr: if ok {
                String::new()
            } else {
                json["message"]
                    .as_str()
                    .unwrap_or("Compiler check failed")
                    .into()
            },
            json,
            ..Default::default()
        });
    }
    let reply = Reply::deserialize(&json).map_err(|e| invalid_data(e.to_string()))?;
    let verdict = reply.verdict.as_str();
    let valid = match (verdict, exit) {
        ("AC", Some(0)) | ("WA", Some(1)) => compare,
        ("OK", Some(0)) => !compare,
        ("PROTOCOL_ERROR" | "IDLE" | "MISMATCH" | "INCOMPLETE" | "JUDGE_ERROR", Some(1)) => {
            matches!(action, Action::Interact | Action::ReplayInteraction)
        }
        ("CE" | "RE" | "TLE" | "OLE" | "MLE", Some(1))
        | ("TOOL_ERROR", Some(2))
        | ("CANCELLED", Some(130)) => true,
        _ => false,
    };
    if !valid {
        return Err(invalid_data(format!("verdict {verdict}")));
    }
    let mut status = format!("{verdict} ({})", action.label());
    if reply.cases > 1 {
        status.push_str(&format!(" · {} cases", reply.cases));
    }
    if reply.wall_us > 0 {
        status.push_str(&format!(" · {:.2} ms", reply.wall_us as f64 / 1000.0));
    }
    if reply.peak_bytes > 0 {
        status.push_str(&format!(
            " · peak {:.2} MiB",
            reply.peak_bytes as f64 / 1048576.0
        ));
    }
    Ok(Report {
        verdict: reply.verdict,
        stdout: reply.stdout,
        stderr: reply.stderr,
        status,
        json,
        ..Default::default()
    })
}

fn cancelled(action: Action, debug: bool) -> Report {
    Report {
        verdict: "CANCELLED".into(),
        status: format!("CANCELLED ({})", action.label()),
        debug,
        ..Default::default()
    }
}

pub fn execute(j: Job, action: Action, cancel: Arc<AtomicBool>) -> io::Result<Report> {
    let debug = match action {
        Action::Trace => true,
        Action::Export
        | Action::Build
        | Action::Doctor
        | Action::Profile
        | Action::StaticProfile
        | Action::Explain
        | Action::Compare
        | Action::Interact
        | Action::ReplayInteraction => false,
        _ => j.debug,
    };
    if cancel.load(Ordering::Acquire) {
        return Ok(cancelled(action, debug));
    }
    let scratch = Scratch::create(&j.root)?;
    if matches!(action, Action::Explain | Action::Compare) {
        return compare_strategies(&j, action, &scratch, &cancel);
    }
    if action == Action::CheckCallback {
        source_path(&j.root, &j.source, true)?;
        let mut cmd = compiler_command(&j)?;
        cmd.arg("check").arg(&j.source);
        let Some(output) = process::run(cmd, &scratch.0, &cancel)? else {
            return Ok(cancelled(action, false));
        };
        let verdict = match output.status.code() {
            Some(0) => "OK",
            Some(1) => "CE",
            _ => "TOOL_ERROR",
        };
        return Ok(Report {
            verdict: verdict.into(),
            stderr: String::from_utf8_lossy(&output.stderr).into_owned(),
            ..Default::default()
        });
    }
    let Request {
        cmd,
        save,
        compare,
        preview,
    } = request(&j, action, &scratch)?;
    if !Path::new(cmd.get_program()).is_file() {
        return Err(invalid(format!(
            "Missing ezc at {}. Open Tools to restore automatic selection, reinstall ez Studio or extract the full portable archive.",
            Path::new(cmd.get_program()).display()
        )));
    }
    let Some(output) = process::run(cmd, &scratch.0, &cancel)? else {
        return Ok(cancelled(action, debug));
    };
    let diagnostic = String::from_utf8_lossy(&output.stderr);
    let mut report = if action == Action::Export {
        // export has no --json mode. Return a release preview, never a path
        // into the temporary workspace that the GUI must keep alive.
        let verdict = match output.status.code() {
            Some(0) => "OK",
            Some(1) => "CE",
            _ => "TOOL_ERROR",
        };
        Report {
            status: format!("{verdict} (export)"),
            verdict: verdict.into(),
            stdout: String::from_utf8_lossy(&output.stdout).into_owned(),
            ..Default::default()
        }
    } else {
        decode(&output.stdout, output.status.code(), action, compare)
            .map_err(|e| io::Error::new(e.kind(), format!("{e}\n{diagnostic}")))?
    };
    report.debug = debug;
    if !diagnostic.is_empty() {
        if !report.stderr.is_empty() {
            report.stderr.push('\n');
        }
        report.stderr.push_str(&diagnostic);
    }
    if let Some(out) = save {
        out.finish(&j.root, &mut report)?;
    }
    if action == Action::Replay {
        report.directory = j.case;
    }
    if action == Action::Build && report.verdict == "OK" {
        let binary = scratch.0.join("program.exe");
        if !fs::symlink_metadata(&binary)?.is_file() {
            return Err(invalid("Compiler returned an invalid executable"));
        }
        let bytes = process::read_limited(&binary, 128 * 1024 * 1024)?;
        if bytes.is_empty() {
            return Err(invalid("Compiler returned an empty executable"));
        }
        report.binary = Some(bytes);
    }
    if matches!(action, Action::Profile | Action::StaticProfile)
        && (report.verdict == "OK" || !report.json["profile"].is_null())
    {
        report.profile = Some(Profile::decode(
            &report.json["profile"],
            action == Action::StaticProfile,
        )?);
    }
    if matches!(action, Action::Interact | Action::ReplayInteraction)
        && (matches!(report.verdict.as_str(), "AC" | "WA" | "MISMATCH")
            || !report.json["interaction"].is_null())
    {
        let replay = action == Action::ReplayInteraction;
        let protocol = if replay {
            j.recording
                .as_ref()
                .ok_or_else(|| invalid("Missing replay"))?
                .protocol
        } else {
            j.judge.protocol
        };
        report.interaction = Some(Box::new(Interaction::decode(
            &report.json["interaction"],
            protocol,
            replay,
        )?));
        if !replay {
            // Only inspect our own path. An interrupted dialogue may have
            // useful turns even when no replay file could be finalized.
            let path = scratch.0.join("interaction.log");
            if let Ok(info) = fs::symlink_metadata(&path) {
                if info.is_file() && (1..=RECORD_LIMIT as u64).contains(&info.len()) {
                    report.recording = Some(Recording {
                        data: process::read_limited(&path, RECORD_LIMIT as u64)?.into(),
                        protocol,
                        source: j.source.to_string_lossy().into_owned(),
                        verdict: report.verdict.clone(),
                    });
                }
            }
        }
    }
    let cpp = scratch.0.join("submission.cpp");
    if preview && (output.status.success() || (action == Action::Sample && cpp.is_file())) {
        let data = process::read_limited(&cpp, 64 * 1024 * 1024)?;
        report.cpp =
            String::from_utf8(data).map_err(|e| io::Error::new(io::ErrorKind::InvalidData, e))?;
    }
    Ok(report)
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::{io::Write, thread, time::Duration};

    fn fixture() -> (Scratch, Job) {
        let tmp = Scratch::create(&std::env::temp_dir()).unwrap();
        let root = tmp.0.join("snapshot with spaces");
        fs::create_dir(&root).unwrap();
        fs::write(root.join("main.ez"), "read n: int\nprint n+1\n").unwrap();
        fs::write(
            root.join("answer.cpp"),
            "#include <iostream>\nint main(){int n;std::cin>>n;std::cout<<n;}\n",
        )
        .unwrap();
        let j = Job {
            root,
            cases: tmp.0.join("예제 폴더/.ez-cases"),
            input: "5\n".into(),
            expected: Some(" 6 \n".into()),
            ..Default::default()
        };
        (tmp, j)
    }

    fn args(j: &Job, action: Action, scratch: &Scratch) -> Vec<String> {
        request(j, action, scratch)
            .unwrap()
            .cmd
            .get_args()
            .map(|a| a.to_string_lossy().into_owned())
            .collect()
    }

    #[test]
    fn explanation_uses_identical_flags_and_never_executes_the_solution() {
        let (_tmp, mut job) = fixture();
        job.opt = true;
        for source in [true, false] {
            for reference in [true, false] {
                let cmd = strategy_command(&job, source, reference).unwrap();
                let args = cmd
                    .get_args()
                    .map(|s| s.to_str().unwrap())
                    .collect::<Vec<_>>();
                let mut expected = vec![
                    if source { "emit" } else { "plan" },
                    "main.ez",
                    if source { "--release" } else { "--json" },
                ];
                if reference {
                    expected.extend(["--strategy", "reference"]);
                }
                expected.push("--opt");
                assert_eq!(args, expected);
            }
        }
        job.source = "answer.cpp".into();
        assert!(strategy_command(&job, false, false).is_err());
    }

    #[test]
    #[ignore = "set EZ_M5_EZC to a compiler supporting --strategy reference"]
    fn native_strategy_comparison() {
        let (_tmp, mut job) = fixture();
        job.compiler = std::env::var("EZ_M5_EZC").unwrap();
        let path = job.root.join("main.ez");
        fs::write(&path, crate::strategy::EXAMPLE).unwrap();
        let report = execute(job.clone(), Action::Explain, Arc::default()).unwrap();
        assert_eq!(report.verdict, "OK", "{report:?}");
        let pair = report.comparison.unwrap();
        assert_eq!(pair.reference.analysis.time, "O(N^2)");
        assert_eq!(pair.selected.analysis.time, "O(N)");
        assert_eq!(pair.selected.analysis.aggregates[0].selected, "prefix");
        assert!(pair.first_change.is_some());
        fs::write(path, "print missing_variable\n").unwrap();
        let failed = execute(job, Action::Explain, Arc::default()).unwrap();
        assert_eq!(failed.verdict, "CE");
        assert!(failed.comparison.is_none() && failed.stderr.contains("ez:1:"));
    }

    #[test]
    fn compare_forwards_limits_and_sample_only() {
        let (_outer, mut job) = fixture();
        let scratch = Scratch::create(&job.root).unwrap();
        job.input = "3 한글\n".into();
        job.cxx = "compiler with spaces".into();
        job.opt = true;
        job.time_ms = Some(1234);
        job.memory_mib = Some(96);
        job.oracle = Some("ignored.cpp".into());
        let cmd = compare_command(&job, &scratch).unwrap();
        let args = cmd
            .get_args()
            .map(|arg| arg.to_str().unwrap())
            .collect::<Vec<_>>();
        assert_eq!(&args[..4], ["compare", "main.ez", "--json", "--input"]);
        assert_eq!(
            fs::read_to_string(job.root.join(args[4])).unwrap(),
            job.input
        );
        assert_eq!(
            &args[5..],
            [
                "--output-bytes",
                "1048576",
                "--time-ms",
                "1234",
                "--memory-mib",
                "96",
                "--opt",
                "--cxx",
                "compiler with spaces"
            ]
        );
        job.source = "answer.cpp".into();
        assert!(compare_command(&job, &scratch).is_err());
        let cancelled = execute(job, Action::Compare, Arc::new(AtomicBool::new(true))).unwrap();
        assert_eq!(cancelled.verdict, "CANCELLED");
        assert!(cancelled.comparison.is_none());
    }

    #[test]
    #[ignore = "set EZ_M5_EZC to a compiler with plan and compare"]
    fn native_range_plan_and_sample() {
        let (_outer, mut job) = fixture();
        job.compiler = std::env::var("EZ_M5_EZC").unwrap();
        job.cxx = std::env::var("CXX").unwrap_or_default();
        fs::write(job.root.join("main.ez"), crate::strategy::RANGE_EXAMPLE).unwrap();
        let planned = execute(job.clone(), Action::Explain, Arc::default()).unwrap();
        assert_eq!(planned.verdict, "OK", "{planned:?}");
        let pair = planned.comparison.unwrap();
        assert!(pair.execution.is_none() && pair.first_change.is_some());
        assert_eq!(pair.reference.analysis.algorithms[0].selected, "Direct");
        let selected = &pair.selected.analysis;
        let a = &selected.algorithms[0];
        assert_eq!(a.name, "RangeSum");
        assert_eq!(a.instance, "data");
        assert_eq!(a.selected, "TwoFenwick");
        assert!(a
            .candidates
            .iter()
            .any(|c| !c.eligible && c.name == "PrefixSum"));
        assert_eq!(selected.costs.len(), 3);
        assert!(selected
            .costs
            .iter()
            .all(|c| c.status == "PROVEN_WITHIN_BOUND"));
        job.opt = true;
        job.time_ms = Some(5000);
        job.memory_mib = Some(256);
        job.input = crate::strategy::RANGE_INPUT.into();
        job.expected = Some("Intentionally wrong expected answer".into());
        let report = execute(job, Action::Compare, Arc::default()).unwrap();
        assert_eq!(report.verdict, "AC", "{report:?}");
        let pair = report.comparison.unwrap();
        assert!(pair.opt);
        let result = pair.execution.unwrap();
        assert_eq!(result.reference.stdout.trim(), "20");
        assert_eq!(result.selected.stdout, result.reference.stdout);
    }

    #[test]
    fn automatic_tool_selection_preserves_only_explicit_overrides() {
        let (_temp, mut j) = fixture();
        let scratch = Scratch::create(&j.root).unwrap();
        assert_eq!(
            tool_path("").unwrap().parent(),
            std::env::current_exe().unwrap().parent()
        );
        for bad in ["ezc", "build/ezc.exe", "./ezc", "../ezc"] {
            assert!(tool_path(bad).is_err());
        }
        assert_eq!(args(&j, Action::Doctor, &scratch), ["doctor", "--json"]);
        for action in [
            Action::Sample,
            Action::Build,
            Action::Trace,
            Action::Profile,
            Action::Interact,
        ] {
            let argv = args(&j, action, &scratch);
            assert!(!argv.iter().any(|a| a == "--cxx"));
        }
        j.cxx = j
            .root
            .join("한글 및 공백/cxx.exe")
            .to_string_lossy()
            .into_owned();
        for action in [Action::Sample, Action::Build, Action::Doctor] {
            let argv = args(&j, action, &scratch);
            assert!(argv
                .windows(2)
                .any(|pair| pair == ["--cxx", j.cxx.as_str()]));
        }
        let argv = args(&j, Action::Build, &scratch);
        assert_eq!(&argv[..3], ["build", "main.ez", "--release"]);
        assert!(argv.iter().any(|a| a == "--json"));
        assert!(argv
            .windows(2)
            .any(|pair| pair[0] == "-o" && pair[1].ends_with("program.exe")));
        assert!(!argv.iter().any(|a| matches!(
            a.as_str(),
            "--input" | "--expected" | "--debug" | "--export-cpp"
        )));
    }

    #[test]
    fn doctor_requires_successful_compilation_and_runtime() {
        let mut result = serde_json::json!({
            "ok":true, "source":"bundled", "path":"sample/clang++.exe",
            "version":"test driver", "message":"ready",
            "checks":{"version":true,"cpp20":true,"int128":true,"run":true}
        });
        let parse = |json: &Value, exit| {
            decode(
                json.to_string().as_bytes(),
                Some(exit),
                Action::Doctor,
                false,
            )
        };
        assert_eq!(parse(&result, 0).unwrap().verdict, "OK");
        assert!(parse(&result, 2).is_err());
        result["checks"]["run"] = false.into();
        assert!(parse(&result, 0).is_err());
        result["ok"] = false.into();
        result["message"] = "missing runtime".into();
        let failure = parse(&result, 2).unwrap();
        assert_eq!(failure.verdict, "TOOL_ERROR");
        assert_eq!(failure.stderr, "missing runtime");
    }

    #[test]
    fn static_and_sample_profiles_have_distinct_inputs() {
        let (_temp, mut j) = fixture();
        let scratch = Scratch::create(&j.root).unwrap();
        j.time_ms = Some(900);
        j.exact = true;
        j.oracle = Some("answer.cpp".into());
        let analysis = args(&j, Action::StaticProfile, &scratch);
        assert_eq!(analysis, ["profile", "main.ez", "--static", "--json"]);
        j.opt = true;
        assert!(args(&j, Action::StaticProfile, &scratch)
            .iter()
            .any(|a| a == "--opt"));
        assert!(!scratch.0.join("sample.in").exists());
        let measured = args(&j, Action::Profile, &scratch);
        assert!(measured.iter().any(|a| a == "--opt"));
        assert_eq!(&measured[..2], ["profile", "main.ez"]);
        assert!(measured.windows(2).any(|a| a == ["--time-ms", "900"]));
        assert_eq!(
            fs::read_to_string(scratch.0.join("sample.in")).unwrap(),
            j.input
        );
        assert!(!measured.iter().any(|a| matches!(
            a.as_str(),
            "--static" | "--expected" | "--exact" | "--against" | "--release" | "--debug"
        )));
        j.source = "answer.cpp".into();
        for action in [Action::Profile, Action::StaticProfile] {
            assert!(request(&j, action, &scratch).is_err());
        }
    }

    #[test]
    fn replay_only_supplies_record_bytes_to_the_current_source() {
        let (_temp, mut j) = fixture();
        let scratch = Scratch::create(&j.root).unwrap();
        j.source = "answer.cpp".into();
        j.oracle = Some("answer.cpp".into());
        j.judge = Judge {
            protocol: Protocol::Sphinx,
            seed: 98,
            delay_ms: 10,
            idle_ms: 1300,
            hidden: "1,2,3".into(),
            lie: true,
            lie_at: 3,
            lie_value: 50,
        };
        let live = args(&j, Action::Interact, &scratch);
        assert_eq!(&live[..2], ["interact", "answer.cpp"]);
        for pair in [
            ["--seed", "98"],
            ["--protocol", "sphinx"],
            ["--delay-ms", "10"],
            ["--idle-ms", "1300"],
            ["--hidden", "1,2,3"],
            ["--lie-at", "3"],
            ["--lie-value", "50"],
        ] {
            assert!(live.windows(2).any(|a| a == pair));
        }
        assert!(live.iter().any(|a| a == "--record"));
        assert!(!scratch.0.join("interaction.log").exists());
        assert!(request(&j, Action::ReplayInteraction, &scratch).is_err());
        let data = b"recorded bytes:\r\n\x00\xff";
        j.recording = Some(Recording {
            data: data.as_slice().into(),
            source: "old.cpp".into(),
            verdict: "AC".into(),
            protocol: Protocol::Cf1167b,
        });
        j.source = "main.ez".into();
        let replay = args(&j, Action::ReplayInteraction, &scratch);
        assert_eq!(&replay[..2], ["interact", "main.ez"]);
        assert!(replay.windows(2).any(|a| a == ["--idle-ms", "1300"]));
        assert!(replay.iter().any(|a| a == "--replay"));
        assert_eq!(fs::read(scratch.0.join("replay.log")).unwrap(), data);
        assert!(!replay.iter().any(|a| matches!(
            a.as_str(),
            "--record"
                | "--seed"
                | "--protocol"
                | "--hidden"
                | "--delay-ms"
                | "--lie-at"
                | "--lie-value"
                | "old.cpp"
        )));
        assert!(!live.iter().chain(replay.iter()).any(|a| matches!(
            a.as_str(),
            "--expected" | "--input" | "--exact" | "--against" | "--debug" | "--release"
        )));
        j.recording.as_mut().unwrap().data = vec![1; RECORD_LIMIT + 1].into();
        assert!(request(&j, Action::ReplayInteraction, &scratch).is_err());
    }

    #[test]
    fn protocol_verdicts_require_interaction_and_matching_exit() {
        for verdict in [
            "PROTOCOL_ERROR",
            "MISMATCH",
            "IDLE",
            "INCOMPLETE",
            "JUDGE_ERROR",
        ] {
            let json = serde_json::json!({"verdict": verdict, "stdout": "", "stderr":"",
                "wall_us":1, "peak_bytes":22, "cases":1})
            .to_string();
            let bytes = json.as_bytes();
            assert!(decode(bytes, Some(1), Action::ReplayInteraction, true).is_ok());
            assert!(decode(bytes, Some(0), Action::ReplayInteraction, true).is_err());
            assert!(decode(bytes, Some(1), Action::Verify, true).is_err());
        }
    }

    #[test]
    fn trace_uses_the_sample_and_limits_without_judging_or_exporting() {
        let (_temp, mut j) = fixture();
        let scratch = Scratch::create(&j.root).unwrap();
        j.trace_limit = 314;
        j.opt = true;
        j.exact = true;
        j.time_ms = Some(888);
        j.memory_mib = Some(128);
        j.oracle = Some("answer.cpp".into());
        let argv = args(&j, Action::Trace, &scratch);
        assert_eq!(&argv[..2], ["trace", "main.ez"]);
        assert_eq!(
            fs::read_to_string(scratch.0.join("sample.in")).unwrap(),
            j.input
        );
        for pair in [
            ["--trace-limit", "314"],
            ["--time-ms", "888"],
            ["--memory-mib", "128"],
        ] {
            assert!(argv.windows(2).any(|a| a == pair));
        }
        for flag in ["--json", "--input", "--opt"] {
            assert!(argv.iter().any(|a| a == flag));
        }
        assert!(!argv.iter().any(|a| matches!(
            a.as_str(),
            "--against" | "--debug" | "--release" | "--expected" | "--exact" | "--export-cpp"
        )));
        j.source = "answer.cpp".into();
        assert!(request(&j, Action::Trace, &scratch).is_err());
    }

    #[test]
    fn sample_and_export_are_distinct_requests() {
        let (_temp, mut j) = fixture();
        let scratch = Scratch::create(&j.root).unwrap();
        j.expected = Some(String::new());
        j.cxx = "cxx with spaces".into();
        j.oracle = Some("answer.cpp".into());
        j.exact = true;
        let sample = args(&j, Action::Sample, &scratch);
        assert_eq!(sample[0], "run");
        for arg in [
            "--debug",
            "--input",
            "--expected",
            "--exact",
            "--export-cpp",
            "cxx with spaces",
        ] {
            assert!(sample.iter().any(|a| a == arg));
        }
        assert!(!sample
            .iter()
            .any(|s| matches!(s.as_str(), "--against" | "--memory-mib" | "--time-ms")));
        assert_eq!(fs::read(scratch.0.join("expected.txt")).unwrap().len(), 0);
        j.expected = None;
        j.source = "answer.cpp".into();
        let sample = args(&j, Action::Sample, &scratch);
        assert!(!sample
            .iter()
            .any(|s| matches!(s.as_str(), "--expected" | "--exact" | "--export-cpp")));
        let export = args(&j, Action::Export, &scratch);
        assert_eq!(&export[..3], ["export", "answer.cpp", "--release"]);
        assert!(export.windows(2).any(|a| a == ["--target", "cpp"]));
        assert!(!export.iter().any(|s| s == "--json"));
    }

    #[test]
    fn stress_and_replay_use_only_current_configuration() {
        let (_temp, mut j) = fixture();
        let scratch = Scratch::create(&j.root).unwrap();
        j.oracle = Some("answer.cpp".into());
        j.checker = Some("answer.cpp".into());
        j.schema = Some("main.ez".into());
        j.seed = 0;
        j.trials = 83;
        j.time_ms = Some(320);
        j.memory_mib = Some(128);
        j.debug = false;
        j.shrink = Some("array".into());
        j.budget = 44;
        j.boundary = true;
        let stress = args(&j, Action::Stress, &scratch);
        for pair in [
            ["--against", "answer.cpp"],
            ["--checker", "answer.cpp"],
            ["--schema", "main.ez"],
            ["--shrink", "array"],
            ["--budget", "44"],
            ["--trials", "83"],
            ["--seed", "0"],
            ["--time-ms", "320"],
            ["--memory-mib", "128"],
        ] {
            assert!(stress.windows(2).any(|a| a == pair));
        }
        assert!(stress.iter().any(|a| a == "--boundary"));
        assert!(!stress
            .iter()
            .any(|s| matches!(s.as_str(), "--input" | "--expected")));
        let saved = j.cases.join("case number one");
        fs::create_dir_all(&saved).unwrap();
        fs::write(saved.join("meta.json"), r#"{"arguments":["untrusted"]}"#).unwrap();
        for name in ["original.in", "reduced.in", "index.txt"] {
            fs::write(saved.join(name), "data").unwrap();
        }
        j.case = Some(saved);
        let replay = args(&j, Action::Replay, &scratch);
        assert!(replay.iter().any(|a| a == "--case"));
        assert!(!replay.iter().any(|s| matches!(
            s.as_str(),
            "--out" | "--input" | "--expected" | "--shrink" | "--trials" | "untrusted"
        )));
        j.case = Some(j.root.clone());
        assert!(request(&j, Action::Replay, &scratch).is_err());
        for bad in ["unrelated.txt", "../outside.cpp", "old.al"] {
            j.source = bad.into();
            assert!(request(&j, Action::Sample, &scratch).is_err());
        }
    }

    #[test]
    fn validates_verdict_against_exit_and_keeps_case_evidence() {
        for (verdict, exit) in [
            ("OK", 0),
            ("AC", 0),
            ("WA", 1),
            ("CE", 1),
            ("RE", 1),
            ("TLE", 1),
            ("OLE", 1),
            ("MLE", 1),
            ("TOOL_ERROR", 2),
            ("CANCELLED", 130),
        ] {
            let json = serde_json::json!({
                "verdict":verdict, "stdout":"6\n", "stderr":"", "wall_us":320,
                "peak_bytes":65536, "cases":2, "reason":"evidence", "reduced":"1 2"
            })
            .to_string();
            let compare = verdict != "OK";
            let report = decode(json.as_bytes(), Some(exit), Action::Sample, compare).unwrap();
            assert_eq!(report.json["reduced"], "1 2");
            assert_eq!(report.stdout, "6\n");
            assert!(report.status.contains("ms") && report.status.contains("MiB"));
            assert!(decode(json.as_bytes(), Some(9), Action::Sample, compare).is_err());
            if matches!(verdict, "OK" | "AC" | "WA") {
                assert!(decode(json.as_bytes(), Some(exit), Action::Sample, !compare).is_err());
            }
        }
        for malformed in ["not json", r#"{"verdict":"AC"}"#] {
            assert!(decode(malformed.as_bytes(), Some(0), Action::Sample, true).is_err());
        }
        let flag = Arc::new(AtomicBool::new(true));
        assert_eq!(
            execute(Job::default(), Action::Stress, flag)
                .unwrap()
                .verdict,
            "CANCELLED"
        );
    }

    // A tiny subprocess fixture in the test binary. No shell, compiler, or
    // external program is required to check the worker's process handling.
    fn helper(mode: &str, root: &Path) -> Command {
        let mut cmd = Command::new(std::env::current_exe().unwrap());
        cmd.arg("studio_child_fixture")
            .arg("--nocapture")
            .env("EZ_STUDIO_TEST_CHILD", mode)
            .current_dir(root);
        cmd
    }

    #[test]
    fn studio_child_fixture() {
        match std::env::var("EZ_STUDIO_TEST_CHILD").as_deref() {
            Ok("streams") => {
                io::stderr().write_all(&vec![b'e'; 256 * 1024]).unwrap();
                io::stdout().write_all(&vec![b'o'; 256 * 1024]).unwrap();
            }
            Ok("parent") => {
                helper("descendant", Path::new(".")).status().unwrap();
            }
            Ok("descendant") => {
                fs::write("started", "ready").unwrap();
                thread::sleep(Duration::from_millis(900));
                fs::write("escaped", "still running").unwrap();
            }
            _ => (),
        }
    }

    #[test]
    fn drains_both_streams_and_cancels_descendants() {
        let dir = Scratch::create(&std::env::temp_dir()).unwrap();
        let cancel = Arc::new(AtomicBool::new(false));
        let r = process::run(helper("streams", &dir.0), &dir.0, &cancel)
            .unwrap()
            .unwrap();
        assert!(r.status.success() && r.stdout.len() >= 256 * 1024 && r.stderr.len() >= 256 * 1024);
        let trigger = cancel.clone();
        let started = dir.0.join("started");
        let signal = thread::spawn(move || {
            for _ in 0..1500 {
                if started.is_file() {
                    break;
                }
                thread::sleep(Duration::from_millis(10));
            }
            trigger.store(true, Ordering::Release);
            assert!(started.is_file());
        });
        let r = process::run(helper("parent", &dir.0), &dir.0, &cancel).unwrap();
        signal.join().unwrap();
        assert!(r.is_none());
        thread::sleep(Duration::from_secs(1));
        assert!(!dir.0.join("escaped").exists());
    }

    #[test]
    #[ignore = "set EZ_M5_EZC to an absolute ezc path with automatic toolchain discovery"]
    fn native_starters_doctor_and_executable() {
        let (_temp, mut j) = fixture();
        j.compiler = std::env::var("EZ_M5_EZC").expect("set EZ_M5_EZC");
        let run = |j: &Job, action| execute(j.clone(), action, Arc::default()).unwrap();
        let doctor = run(&j, Action::Doctor);
        assert_eq!(doctor.verdict, "OK", "{doctor:?}");
        let sample = crate::starter_sample();
        j.input = sample.input;
        j.expected = Some(sample.expected);
        for source in ["main.ez", "example sum.cpp"] {
            j.source = source.into();
            fs::write(j.root.join(source), crate::starter(source)).unwrap();
            let result = run(&j, Action::Sample);
            assert_eq!(result.verdict, "AC", "{result:?}");
            assert_eq!(result.stdout.trim(), "15");
        }
        let mut binary = run(&j, Action::Build);
        assert_eq!(binary.verdict, "OK", "{}", binary.stderr);
        crate::client::publish_binary(&j.root, &mut binary);
        let path = binary.artifact.unwrap();
        let mut child = Command::new(&path)
            .current_dir(path.parent().unwrap())
            .stdin(std::process::Stdio::piped())
            .stdout(std::process::Stdio::piped())
            .spawn()
            .unwrap();
        child
            .stdin
            .take()
            .unwrap()
            .write_all(j.input.as_bytes())
            .unwrap();
        let output = child.wait_with_output().unwrap();
        assert!(output.status.success());
        assert_eq!(String::from_utf8(output.stdout).unwrap().trim(), "15");
    }

    #[test]
    #[ignore = "set EZ_M5_EZC to the ezc executable and optionally CXX"]
    fn native_profile_and_interaction_replay() {
        let (_temp, mut job) = fixture();
        job.compiler = std::env::var("EZ_M5_EZC").expect("set EZ_M5_EZC");
        job.cxx = std::env::var("CXX").unwrap_or_default();
        let run = |j: &Job, action| execute(j.clone(), action, Arc::default()).unwrap();
        fs::write(
            job.root.join("main.ez"),
            "read n: int\nfor i in 0..<3:\n    print n\n",
        )
        .unwrap();
        for action in [Action::StaticProfile, Action::Profile] {
            let report = run(&job, action);
            assert_eq!(report.verdict, "OK", "{report:?}");
            let p = report.profile.unwrap();
            let loops = p.metrics.iter().find(|m| m.name == "iterations").unwrap();
            assert_eq!(loops.upper, Some(3));
            assert_eq!(loops.actual, (action == Action::Profile).then_some(3));
        }
        job.source = "answer.cpp".into();
        fs::write(
            job.root.join(&job.source),
            include_str!("../../examples/m7/lost.cpp"),
        )
        .unwrap();
        let live = run(&job, Action::Interact);
        assert_eq!(live.verdict, "AC", "{live:?}");
        assert_eq!(live.interaction.as_ref().unwrap().queries, 4);
        job.recording = live.recording;
        // Replay must use the recorded protocol and only the current solution.
        job.judge.protocol = Protocol::Sphinx;
        let same = run(&job, Action::ReplayInteraction);
        assert_eq!(same.verdict, "AC", "{same:?}");
        assert!(same.interaction.as_ref().unwrap().replay);
        fs::write(
            job.root.join(&job.source),
            "#include <iostream>\nint main(){std::cout << \"? 2 2\" << std::endl;int x;std::cin>>x;}\n",
        )
        .unwrap();
        let changed = run(&job, Action::ReplayInteraction);
        assert_eq!(changed.verdict, "MISMATCH", "{changed:?}");
        let difference = changed.interaction.unwrap();
        assert_eq!(difference.turn, 1);
        assert_ne!(difference.expected, difference.actual);
    }

    #[test]
    #[ignore = "set EZ_M5_EZC to the ezc executable and optionally CXX"]
    fn native_engine_sample_and_export() {
        let (_temp, mut j) = fixture();
        j.compiler = std::env::var("EZ_M5_EZC").expect("set EZ_M5_EZC");
        j.cxx = std::env::var("CXX").unwrap_or_default();
        let run = |j: &Job, action| execute(j.clone(), action, Arc::default()).unwrap();
        let ac = run(&j, Action::Sample);
        assert_eq!(ac.verdict, "AC", "{ac:?}");
        assert!(ac.debug && ac.cpp.contains("int main") && ac.stdout.trim() == "6");
        j.debug = false;
        j.expected = Some(String::new());
        assert_eq!(run(&j, Action::Sample).verdict, "WA");
        j.expected = None;
        let ok = run(&j, Action::Sample);
        assert_eq!(ok.verdict, "OK");
        let export = run(&j, Action::Export);
        assert!(!export.debug && !export.cpp.is_empty());
        assert_eq!(
            export.cpp.replace("\r\n", "\n"),
            ok.cpp.replace("\r\n", "\n")
        );
        fs::write(j.root.join("main.ez"), "print missing_value").unwrap();
        let ce = run(&j, Action::Sample);
        assert_eq!(ce.verdict, "CE");
        assert!(!ce.stderr.is_empty() && ce.cpp.is_empty());

        let schema = "problem:\n    n: int in 1..=4\n    a: int[n]\n    each(a) in -2..=2\n";
        fs::write(j.root.join("main.ez"), format!("{schema}print n+1\n")).unwrap();
        j.input = "3 1 -1 2".into();
        j.oracle = Some("answer.cpp".into());
        j.shrink = Some("array".into());
        j.budget = 9;
        let wa = run(&j, Action::Verify);
        assert_eq!(wa.verdict, "WA", "{wa:?}");
        let case = wa.directory.unwrap();
        assert!(case.starts_with(&j.cases) && case.join("index.txt").is_file());
        assert_eq!(
            fs::read_to_string(case.join("original.in")).unwrap(),
            j.input
        );
        assert!(wa.json["shrink_calls"].as_u64().unwrap() > 0);
        j.case = Some(case);
        fs::write(j.root.join("main.ez"), format!("{schema}print n\n")).unwrap();
        let replay = run(&j, Action::Replay);
        assert_eq!(replay.json["original"]["verdict"], "AC");
        assert_eq!(replay.json["reduced_result"]["verdict"], "AC");
        j.trials = 4;
        j.seed = 77;
        j.boundary = true;
        let stress = run(&j, Action::Stress);
        assert_eq!(stress.verdict, "AC", "{stress:?}");
        assert_eq!(stress.json["cases"], 4);
        assert_eq!(stress.json["seed"], 77);
        assert_eq!(stress.json["builds"], 2);
    }
}
