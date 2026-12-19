//! Adapter for trusted local tools. Only alc owns native builds, limits and verdicts.
use serde::Deserialize;
use std::{
    fs::{self, File},
    io::{self, Read},
    path::{Path, PathBuf},
    process::{Command, Stdio},
    thread,
    time::{Duration, Instant, SystemTime, UNIX_EPOCH},
};

const MAX_OUTPUT: u64 = 1024 * 1024;
// Each of two capped byte streams can expand to six bytes per JSON escape.
const MAX_REPLY: u64 = 12 * MAX_OUTPUT + 1024 * 1024;

struct TempDir(PathBuf);
impl TempDir {
    fn new() -> io::Result<Self> {
        let stamp = SystemTime::now()
            .duration_since(UNIX_EPOCH)
            .unwrap_or_default()
            .as_nanos();
        for i in 0..100 {
            let p =
                std::env::temp_dir().join(format!("al-studio-{}-{stamp}-{i}", std::process::id()));
            #[cfg(unix)]
            let created = std::os::unix::fs::DirBuilderExt::mode(&mut fs::DirBuilder::new(), 0o700)
                .create(&p);
            #[cfg(not(unix))]
            let created = fs::create_dir(&p);
            match created {
                Ok(()) => return Ok(Self(p)),
                Err(e) if e.kind() == io::ErrorKind::AlreadyExists => continue,
                Err(e) => return Err(e),
            }
        }
        Err(io::Error::new(
            io::ErrorKind::AlreadyExists,
            "cannot create workspace",
        ))
    }
}
impl Drop for TempDir {
    fn drop(&mut self) {
        let _ = fs::remove_dir_all(&self.0);
    }
}

#[derive(Default, Debug)]
pub struct Report {
    pub cpp: String,
    pub stdout: String,
    pub stderr: String,
    pub status: String,
    pub debug: bool,
}

#[derive(Clone)]
pub struct Job {
    pub source: String,
    pub input: String,
    pub expected: String,
    pub compare: bool,
    pub compiler: String,
    pub cxx: String,
    pub debug: bool,
}

#[derive(Deserialize)]
struct Reply {
    verdict: String,
    stdout: String,
    stderr: String,
    wall_us: Option<u64>,
    peak_bytes: Option<u64>,
}

fn decode(bytes: &[u8], exit: Option<i32>, compare: bool) -> io::Result<Report> {
    let reply: Reply = serde_json::from_slice(bytes).map_err(|e| {
        io::Error::new(
            io::ErrorKind::InvalidData,
            format!("Invalid alc run JSON ({exit:?}) · {e}"),
        )
    })?;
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
        return Err(io::Error::new(
            io::ErrorKind::InvalidData,
            format!("Unexpected alc verdict {verdict} (exit {exit:?}, compare {compare})"),
        ));
    }
    let mut status = format!("{verdict} (sample)");
    if let Some(us) = reply.wall_us {
        status.push_str(&format!(" · {:.2} ms", us as f64 / 1000.0));
    }
    if let Some(peak) = reply.peak_bytes.filter(|bytes| *bytes > 0) {
        status.push_str(&format!(" · peak {:.2} MiB", peak as f64 / 1048576.0));
    }
    Ok(Report {
        status,
        stdout: reply.stdout,
        stderr: reply.stderr,
        ..Default::default()
    })
}

fn tool_path(s: &str) -> io::Result<PathBuf> {
    let path = PathBuf::from(s);
    if path.is_absolute() || path.components().count() == 1 {
        Ok(path)
    } else {
        Ok(std::env::current_dir()?.join(path))
    }
}

fn command(j: &Job, run: bool) -> io::Result<Command> {
    let mut cmd = Command::new(tool_path(&j.compiler)?);
    if run {
        // Omitting time and memory overrides keeps the ProblemSpec budgets.
        cmd.args([
            "run",
            "main.al",
            if j.debug { "--debug" } else { "--release" },
            "--cxx",
        ])
        .arg(tool_path(&j.cxx)?)
        .args(["--input", "sample.in", "--output-bytes"])
        .arg(MAX_OUTPUT.to_string())
        .args(["--json", "--export-cpp", "main.cpp"]);
        if j.compare {
            cmd.args(["--expected", "sample.out"]);
        }
    } else {
        cmd.args(["emit", "main.al", "--release", "-o", "main.cpp"]);
    }
    Ok(cmd)
}

fn read_limited(path: &Path, limit: u64) -> io::Result<Vec<u8>> {
    let mut bytes = Vec::new();
    File::open(path)?.take(limit + 1).read_to_end(&mut bytes)?;
    if bytes.len() as u64 > limit {
        return Err(io::Error::new(
            io::ErrorKind::InvalidData,
            "alc response exceeds limit",
        ));
    }
    Ok(bytes)
}

fn emit(cmd: &mut Command) -> io::Result<std::process::ExitStatus> {
    let mut child = cmd.spawn()?;
    let started = Instant::now();
    loop {
        let error = match child.try_wait() {
            Ok(Some(status)) => return Ok(status),
            Ok(None) if started.elapsed() < Duration::from_secs(10) => {
                thread::sleep(Duration::from_millis(5));
                continue;
            }
            Ok(None) => io::Error::new(io::ErrorKind::TimedOut, "AL translation timed out"),
            Err(e) => e,
        };
        let _ = child.kill();
        let _ = child.wait();
        return Err(error);
    }
}

pub fn execute(j: Job, run: bool) -> io::Result<Report> {
    let tmp = TempDir::new()?;
    let dir = &tmp.0;
    fs::write(dir.join("main.al"), &j.source)?;
    if run {
        fs::write(dir.join("sample.in"), &j.input)?;
        if j.compare {
            fs::write(dir.join("sample.out"), &j.expected)?;
        }
    }
    let out = dir.join("result");
    let err = dir.join("diagnostics");
    let mut cmd = command(&j, run)?;
    cmd.current_dir(dir)
        .stdin(Stdio::null())
        .stdout(File::create(&out)?)
        .stderr(File::create(&err)?);
    let exit = if run { cmd.status()? } else { emit(&mut cmd)? };
    drop(cmd);
    let diagnostic = String::from_utf8_lossy(&read_limited(&err, MAX_OUTPUT)?).into_owned();
    let bytes = read_limited(&out, if run { MAX_REPLY } else { MAX_OUTPUT })?;
    let mut report = if run {
        decode(&bytes, exit.code(), j.compare)
            .map_err(|e| io::Error::new(e.kind(), format!("{e}\n{diagnostic}")))?
    } else if exit.success() {
        Report {
            status: "AL translation successful".into(),
            ..Default::default()
        }
    } else {
        return Ok(Report {
            status: format!("AL compile failed ({exit})"),
            stderr: diagnostic,
            stdout: String::from_utf8_lossy(&bytes).into_owned(),
            ..Default::default()
        });
    };
    if !diagnostic.is_empty() {
        if !report.stderr.is_empty() {
            report.stderr.push('\n');
        }
        report.stderr.push_str(&diagnostic);
    }
    report.debug = run && j.debug;
    let cpp = dir.join("main.cpp");
    if !run || exit.success() || cpp.exists() {
        report.cpp = fs::read_to_string(cpp)?;
    }
    Ok(report)
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::Studio;

    fn args(job: &Job, run: bool) -> Vec<String> {
        command(job, run)
            .unwrap()
            .get_args()
            .map(|a| a.to_str().unwrap().to_owned())
            .collect()
    }

    #[test]
    fn native_request_keeps_empty_expectation_distinct_from_no_oracle() {
        let mut j = Studio::default().draft;
        j.expected.clear();
        j.cxx = "cxx with spaces".into();
        let argv = args(&j, true);
        assert_eq!(
            argv,
            [
                "run",
                "main.al",
                "--debug",
                "--cxx",
                "cxx with spaces",
                "--input",
                "sample.in",
                "--output-bytes",
                "1048576",
                "--json",
                "--export-cpp",
                "main.cpp",
                "--expected",
                "sample.out"
            ]
        );
        j.compare = false;
        j.debug = false;
        let argv = args(&j, true);
        assert!(argv.contains(&"--release".into()));
        assert!(!argv.contains(&"--expected".into()));
        j.debug = true;
        assert_eq!(
            args(&j, false),
            ["emit", "main.al", "--release", "-o", "main.cpp"]
        );
    }

    #[test]
    fn structured_reply_preserves_streams_and_engine_metrics() {
        let reply = br#"{"verdict":"WA","stdout":"6\r\n14\n4\n","stderr":"\uC624\uB958\t\"x\"",
                       "wall_us":12340,"peak_bytes":3145728,"future_field":{"nested":[null]}}"#;
        let report = decode(reply, Some(1), true).unwrap();
        assert_eq!(report.stdout, "6\r\n14\n4\n");
        assert_eq!(report.stderr, "오류\t\"x\"");
        assert!(report.status.starts_with("WA (sample)"));
        assert!(report.status.contains("12.34 ms"));
        assert!(report.status.contains("3.00 MiB"));
    }

    #[test]
    fn engine_verdict_and_exit_must_agree() {
        for (verdict, exit) in [
            ("AC", 0),
            ("OK", 0),
            ("WA", 1),
            ("CE", 1),
            ("RE", 1),
            ("TLE", 1),
            ("OLE", 1),
            ("MLE", 1),
            ("TOOL_ERROR", 2),
            ("CANCELLED", 130),
        ] {
            let json =
                serde_json::json!({"verdict":verdict,"stdout":"","stderr":"","peak_bytes":null})
                    .to_string();
            let compare = verdict != "OK";
            let parsed = decode(json.as_bytes(), Some(exit), compare).unwrap();
            assert!(parsed.status.starts_with(verdict));
            assert!(!parsed.status.contains("MiB"));
            assert!(decode(json.as_bytes(), Some(9), compare).is_err());
            if matches!(verdict, "AC" | "OK" | "WA") {
                assert!(decode(json.as_bytes(), Some(exit), !compare).is_err());
            }
        }
        assert!(decode(b"not JSON", Some(0), true).is_err());
        assert!(decode(br#"{"verdict":"AC"}"#, Some(0), true).is_err());
        assert!(decode(
            br#"{"verdict":"OTHER","stdout":"","stderr":""}"#,
            Some(1),
            true
        )
        .is_err());
    }

    #[test]
    #[ignore = "set AL_M3_ALC to an absolute alc path and optionally CXX, then run cargo test -- --ignored"]
    fn native_engine_sample_and_export() {
        let mut job = Studio::default().draft;
        job.compiler = std::env::var("AL_M3_ALC").expect("set AL_M3_ALC");
        job.cxx = std::env::var("CXX").unwrap_or_else(|_| "g++".into());
        job.expected = "6\t14  4\n".into();
        let ac = execute(job.clone(), true).unwrap();
        assert!(ac.status.starts_with("AC (sample)"), "{ac:?}");
        assert_eq!(ac.stdout.replace("\r\n", "\n"), crate::EXPECTED);
        assert!(ac.debug && ac.cpp.contains("int main"));

        job.debug = false;
        job.expected.clear();
        let wa = execute(job.clone(), true).unwrap();
        assert!(wa.status.starts_with("WA (sample)"), "{wa:?}");
        assert!(!wa.debug && wa.cpp.contains("int main"));
        job.compare = false;
        let ok = execute(job.clone(), true).unwrap();
        assert!(ok.status.starts_with("OK (sample)"), "{ok:?}");
        let release = execute(job.clone(), false).unwrap();
        assert!(!release.debug && !release.cpp.is_empty());
        assert_eq!(
            release.cpp.replace("\r\n", "\n"),
            ok.cpp.replace("\r\n", "\n")
        );
        job.source = "print missing_value\n".into();
        let ce = execute(job, true).unwrap();
        assert!(ce.status.starts_with("CE (sample)"), "{ce:?}");
        assert!(!ce.stderr.is_empty() && ce.cpp.is_empty());
    }
}
