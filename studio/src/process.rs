//! Worker-side subprocess management. The GUI just signals the cancellation flag.
use std::{
    fs::File,
    io::{self, Read},
    path::Path,
    process::{Command, Output, Stdio},
    sync::atomic::{AtomicBool, Ordering},
    thread,
    time::Duration,
};

// A failed stress trial may include two large inputs, expected output and
// escaped diagnostics. These are adapter limits, separate from ezc's limits.
const MAX_REPLY: u64 = 96 * 1024 * 1024;
const MAX_DIAGNOSTIC: u64 = 8 * 1024 * 1024;

pub(super) fn read_limited(path: &Path, limit: u64) -> io::Result<Vec<u8>> {
    let mut bytes = Vec::new();
    File::open(path)?.take(limit + 1).read_to_end(&mut bytes)?;
    if bytes.len() as u64 > limit {
        return Err(too_large());
    }
    Ok(bytes)
}

fn too_large() -> io::Error {
    io::Error::new(
        io::ErrorKind::InvalidData,
        "ezc response exceeds Studio limit",
    )
}

/// None means the caller cancelled. Independent files avoid filling a pipe
/// while the other stream is being read or waiting for an inherited pipe EOF.
pub(super) fn run(
    mut cmd: Command,
    scratch: &Path,
    cancel: &AtomicBool,
) -> io::Result<Option<Output>> {
    if cancel.load(Ordering::Acquire) {
        return Ok(None);
    }
    let stdout = scratch.join("result");
    let stderr = scratch.join("diagnostics");
    let out = File::create(&stdout)?;
    let err = File::create(&stderr)?;
    cmd.stdin(Stdio::null())
        .stdout(out.try_clone()?)
        .stderr(err.try_clone()?);
    let mut group = platform::spawn(&mut cmd)?;
    drop(cmd);
    let status = loop {
        if cancel.load(Ordering::Acquire) {
            return Ok(None);
        }
        if let Some(exit) = group.child.try_wait()? {
            group.finished = true;
            break exit;
        }
        if out.metadata()?.len() > MAX_REPLY || err.metadata()?.len() > MAX_DIAGNOSTIC {
            return Err(too_large());
        }
        thread::sleep(Duration::from_millis(10));
    };
    drop(group);
    drop((out, err));
    Ok(Some(Output {
        status,
        stdout: read_limited(&stdout, MAX_REPLY)?,
        stderr: read_limited(&stderr, MAX_DIAGNOSTIC)?,
    }))
}

#[cfg(windows)]
mod platform {
    use std::{
        io,
        mem::size_of,
        os::windows::{
            io::{AsRawHandle, FromRawHandle, OwnedHandle},
            process::CommandExt,
        },
        process::{Child, Command},
        ptr::null,
    };
    use windows_sys::Win32::{
        Foundation::INVALID_HANDLE_VALUE,
        System::{
            Diagnostics::ToolHelp::{
                CreateToolhelp32Snapshot, Thread32First, Thread32Next, TH32CS_SNAPTHREAD,
                THREADENTRY32,
            },
            JobObjects::{
                AssignProcessToJobObject, CreateJobObjectW, JobObjectExtendedLimitInformation,
                SetInformationJobObject, TerminateJobObject, JOBOBJECT_EXTENDED_LIMIT_INFORMATION,
                JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE,
            },
            Threading::{
                OpenThread, ResumeThread, CREATE_NO_WINDOW, CREATE_SUSPENDED, THREAD_SUSPEND_RESUME,
            },
        },
    };

    pub(super) struct Group {
        pub child: Child,
        job: OwnedHandle,
        pub finished: bool,
    }

    impl Drop for Group {
        fn drop(&mut self) {
            if !self.finished {
                // The direct kill also covers an error assigning the suspended child.
                unsafe { TerminateJobObject(self.job.as_raw_handle(), 130) };
                let _ = self.child.kill();
                let _ = self.child.wait();
            }
            // Closing our only job handle also reaps descendants on normal exit.
        }
    }

    fn create_job() -> io::Result<OwnedHandle> {
        // SAFETY: kernel handles are checked before adopting them. The null
        // security attributes make the job handle non-inheritable.
        unsafe {
            let raw = CreateJobObjectW(null(), null());
            if raw.is_null() {
                return Err(io::Error::last_os_error());
            }
            let job = OwnedHandle::from_raw_handle(raw);
            let mut limits = JOBOBJECT_EXTENDED_LIMIT_INFORMATION::default();
            limits.BasicLimitInformation.LimitFlags = JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE;
            if SetInformationJobObject(
                raw,
                JobObjectExtendedLimitInformation,
                std::ptr::addr_of!(limits).cast(),
                size_of::<JOBOBJECT_EXTENDED_LIMIT_INFORMATION>() as u32,
            ) == 0
            {
                return Err(io::Error::last_os_error());
            }
            Ok(job)
        }
    }

    fn resume(child: &Child) -> io::Result<()> {
        // std::process exposes the process handle. Look up the primary thread
        // of this still-suspended process before allowing it to launch ezc jobs.
        unsafe {
            let raw = CreateToolhelp32Snapshot(TH32CS_SNAPTHREAD, 0);
            if raw == INVALID_HANDLE_VALUE {
                return Err(io::Error::last_os_error());
            }
            let snapshot = OwnedHandle::from_raw_handle(raw);
            let mut entry = THREADENTRY32 {
                dwSize: size_of::<THREADENTRY32>() as u32,
                ..Default::default()
            };
            let mut found = Thread32First(snapshot.as_raw_handle(), &mut entry);
            while found != 0 {
                if entry.th32OwnerProcessID == child.id() {
                    let raw = OpenThread(THREAD_SUSPEND_RESUME, 0, entry.th32ThreadID);
                    if raw.is_null() {
                        return Err(io::Error::last_os_error());
                    }
                    let thread = OwnedHandle::from_raw_handle(raw);
                    if ResumeThread(thread.as_raw_handle()) == u32::MAX {
                        return Err(io::Error::last_os_error());
                    }
                    return Ok(());
                }
                entry.dwSize = size_of::<THREADENTRY32>() as u32;
                found = Thread32Next(snapshot.as_raw_handle(), &mut entry);
            }
            Err(io::Error::last_os_error())
        }
    }

    pub(super) fn spawn(cmd: &mut Command) -> io::Result<Group> {
        let job = create_job()?;
        let child = cmd
            .creation_flags(CREATE_NO_WINDOW | CREATE_SUSPENDED)
            .spawn()?;
        let group = Group {
            child,
            job,
            finished: false,
        };
        // Both handles remain live until the worker finishes or is cancelled.
        unsafe {
            if AssignProcessToJobObject(group.job.as_raw_handle(), group.child.as_raw_handle()) == 0
            {
                return Err(io::Error::last_os_error());
            }
        }
        resume(&group.child)?;
        Ok(group)
    }
}

#[cfg(unix)]
mod platform {
    use std::{
        io,
        os::unix::process::CommandExt,
        process::{Child, Command},
        thread,
        time::Duration,
    };

    pub(super) struct Group {
        pub child: Child,
        pub finished: bool,
    }
    impl Drop for Group {
        fn drop(&mut self) {
            if self.finished {
                return;
            }
            // ezc puts each native tool in its own process group. Give ezc's
            // SIGTERM handler time to stop that group and reap its leader.
            let pgid = self.child.id() as libc::pid_t;
            unsafe { libc::kill(-pgid, libc::SIGTERM) };
            for _ in 0..100 {
                if matches!(self.child.try_wait(), Ok(Some(_))) {
                    return;
                }
                thread::sleep(Duration::from_millis(10));
            }
            unsafe { libc::kill(-pgid, libc::SIGKILL) };
            let _ = self.child.kill();
            let _ = self.child.wait();
        }
    }

    pub(super) fn spawn(cmd: &mut Command) -> io::Result<Group> {
        Ok(Group {
            child: cmd.process_group(0).spawn()?,
            finished: false,
        })
    }
}
