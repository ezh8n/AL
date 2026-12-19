//! Studio delegates native builds, execution limits and verdicts to ezc.
//! Each request operates on an already materialized snapshot of the workspace.
#[path = "process.rs"]
mod process;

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
}

impl Default for Job {
    fn default() -> Self {
        Self {
            root: PathBuf::new(),
            cases: PathBuf::new(),
            source: "main.ez".into(),
            input: String::new(),
            expected: None,
            compiler: "ezc".into(),
            cxx: "g++".into(),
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
}

fn invalid(msg: impl Into<String>) -> io::Error {
    io::Error::new(io::ErrorKind::InvalidInput, msg.into())
}

fn tool_path(name: &str) -> io::Result<PathBuf> {
    if name.trim().is_empty() {
        return Err(invalid("Missing tool name"));
    }
    let path = PathBuf::from(name);
    if path.is_absolute() || path.components().count() == 1 {
        Ok(path)
    } else {
        Ok(std::env::current_dir()?.join(path))
    }
}

// Discover a standard MSYS2 installation only for the default driver.
// Keep the environment local to this job and its native children.
pub(crate) fn configure_cxx(cmd: &mut Command, name: &str) -> io::Result<()> {
    let path = tool_path(name)?;
    #[cfg(windows)]
    let path = {
        let env_path = std::env::var_os("PATH").unwrap_or_default();
        let dirs: Vec<_> = std::env::split_paths(&env_path)
            .filter(|p| p.is_absolute())
            .collect();
        let tool = if name == "g++" {
            dirs.iter()
                .map(|dir| dir.join("g++.exe"))
                .chain([
                    PathBuf::from(r"C:\msys64\mingw64\bin\g++.exe"),
                    PathBuf::from(r"C:\msys64\ucrt64\bin\g++.exe"),
                ])
                .find(|p| p.is_file())
                .unwrap_or(path)
        } else {
            path
        };
        if let Some(dir) = tool.parent().filter(|p| p.is_absolute()) {
            let new_path = std::env::join_paths(
                std::iter::once(dir.to_path_buf()).chain(std::env::split_paths(&env_path)),
            )
            .map_err(io::Error::other)?;
            cmd.env("PATH", new_path);
        }
        tool
    };
    cmd.arg("--cxx").arg(path);
    Ok(())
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

fn request(j: &Job, action: Action, scratch: &Scratch) -> io::Result<Request> {
    source_path(&j.root, &j.source, action == Action::Trace)?;
    let mut cmd = Command::new(tool_path(&j.compiler)?);
    cmd.current_dir(&j.root)
        .arg(if action == Action::Sample {
            "run"
        } else {
            action.label()
        })
        .arg(&j.source);
    if action != Action::Trace {
        cmd.arg(if action != Action::Export && j.debug {
            "--debug"
        } else {
            "--release"
        });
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
    cmd.args(["--json", "--output-bytes", "1048576"]);
    if let Some(ms) = j.time_ms {
        cmd.arg("--time-ms").arg(ms.to_string());
    }
    if let Some(mib) = j.memory_mib {
        cmd.arg("--memory-mib").arg(mib.to_string());
    }
    if matches!(action, Action::Sample | Action::Verify | Action::Trace) {
        cmd.arg("--input").arg(scratch.data("sample.in", &j.input)?);
    }
    if action == Action::Trace {
        cmd.arg("--trace-limit").arg(j.trace_limit.to_string());
        return Ok(Request {
            cmd,
            save: None,
            compare: false,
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
    let reply = Reply::deserialize(&json).map_err(|e| invalid_data(e.to_string()))?;
    let verdict = reply.verdict.as_str();
    let valid = match (verdict, exit) {
        ("AC", Some(0)) | ("WA", Some(1)) => compare,
        ("OK", Some(0)) => !compare,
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
    let debug = action != Action::Export && j.debug;
    if cancel.load(Ordering::Acquire) {
        return Ok(cancelled(action, debug));
    }
    let scratch = Scratch::create(&j.root)?;
    let Request {
        cmd,
        save,
        compare,
        preview,
    } = request(&j, action, &scratch)?;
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
        for flag in ["--json", "--input", "--opt", "--cxx"] {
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
    #[ignore = "set EZ_M5_EZC to the ezc executable and optionally CXX"]
    fn native_engine_sample_and_export() {
        let (_temp, mut j) = fixture();
        j.compiler = std::env::var("EZ_M5_EZC").expect("set EZ_M5_EZC");
        j.cxx = std::env::var("CXX").unwrap_or_else(|_| "g++".into());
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
