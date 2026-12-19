//! Paths in tabs, scans and snapshots are UTF-8, relative to a single workspace.
//! No filesystem access in dirty(), snapshot(), session(), or apply_scan().
//! Background workers scan projects and materialize execution snapshots.
use serde::{Deserialize, Serialize};
use serde_json::Value;
use std::{
    collections::{hash_map::DefaultHasher, BTreeMap},
    env,
    fs::{self, File, OpenOptions},
    hash::{Hash, Hasher},
    io::{self, ErrorKind, Read, Write},
    path::{Path, PathBuf},
    sync::atomic::{AtomicU64, Ordering},
    time::Instant,
};

type Stamps = BTreeMap<String, u64>;

fn invalid(reason: &str) -> io::Error {
    io::Error::new(ErrorKind::InvalidInput, reason)
}

// Only for cache invalidation. The save precondition compares the full contents.
fn stamp<T: Hash + ?Sized>(value: &T) -> u64 {
    let mut hasher = DefaultHasher::new();
    value.hash(&mut hasher);
    hasher.finish()
}

fn ignored(name: &str) -> bool {
    let lower = name.to_ascii_lowercase();
    lower.starts_with('.')
        || lower.ends_with(".al")
        || matches!(
            lower.as_str(),
            "build" | "target" | "node_modules" | "__pycache__" | "cmakefiles"
        )
        || lower.starts_with("cmake-build-")
}

fn allowed(part: &str) -> bool {
    let stem = part
        .split('.')
        .next()
        .unwrap_or_default()
        .to_ascii_uppercase();
    let device = matches!(stem.as_str(), "NUL" | "AUX" | "CON" | "PRN")
        || matches!(
            stem.as_bytes(),
            [b'C', b'O', b'M', b'1'..=b'9'] | [b'L', b'P', b'T', b'1'..=b'9']
        );
    !part.is_empty()
        && !ignored(part)
        && !part.ends_with(['.', ' '])
        && !part.contains(['\\', ':', '\0', '<', '>', '"', '|', '?', '*'])
        && !device
}

fn relative(path: &str) -> io::Result<String> {
    let path = path.replace('\\', "/");
    if !path.split('/').all(allowed) {
        return Err(invalid("Invalid, unsupported or excluded workspace path"));
    }
    Ok(path)
}

fn linked(meta: &fs::Metadata) -> bool {
    #[cfg(windows)]
    {
        use std::os::windows::fs::MetadataExt;
        // Junctions and other reparse points can redirect even a directory.
        meta.file_attributes() & 0x400 != 0
    }
    #[cfg(not(windows))]
    meta.file_type().is_symlink()
}

fn directory(path: &Path) -> io::Result<()> {
    let meta = fs::symlink_metadata(path)?;
    if linked(&meta) || !meta.is_dir() {
        return Err(invalid("Expected a regular workspace directory"));
    }
    Ok(())
}

// Check each existing component, including parents of a not-yet-saved draft.
fn file_path(root: &Path, path: &str, create_parents: bool) -> io::Result<PathBuf> {
    directory(root)?;
    let path = relative(path)?;
    let mut target = root.to_path_buf();
    let mut parts = path.split('/').peekable();
    while let Some(part) = parts.next() {
        target.push(part);
        let parent = parts.peek().is_some();
        match fs::symlink_metadata(&target) {
            Ok(meta) => {
                let normal = if parent {
                    meta.is_dir()
                } else {
                    meta.is_file()
                };
                if linked(&meta) || !normal {
                    return Err(invalid(
                        "Workspace path is a link or has the wrong file type",
                    ));
                }
            }
            Err(e) if e.kind() == ErrorKind::NotFound => {
                if parent && create_parents {
                    fs::create_dir(&target)?;
                    directory(&target)?;
                }
            }
            Err(e) => return Err(e),
        }
    }
    Ok(target)
}

fn read_if_present(path: &Path) -> io::Result<Option<String>> {
    match fs::read_to_string(path) {
        Ok(text) => Ok(Some(text)),
        Err(e) if e.kind() == ErrorKind::NotFound => Ok(None),
        Err(e) => Err(e),
    }
}

fn same_path(a: &str, b: &str) -> bool {
    a == b || (cfg!(windows) && a.to_lowercase() == b.to_lowercase())
}

#[derive(Clone, Debug)]
pub struct Buffer {
    pub path: String,
    pub text: String,
    pub conflict: bool,
    saved: Option<String>,
    baseline: Option<u64>,
}

impl Buffer {
    fn new(path: String, text: String, saved: Option<String>) -> Self {
        let baseline = saved.as_deref().map(text_stamp);
        Self {
            path,
            text,
            saved,
            baseline,
            conflict: false,
        }
    }

    pub fn dirty(&self) -> bool {
        self.saved.as_ref() != Some(&self.text)
    }
}

#[derive(Clone, Debug)]
pub struct Scan {
    pub fingerprint: u64,
    pub files: Vec<String>,
    root: PathBuf,
    started: Instant,
    stamps: Stamps,
}

#[derive(Clone, Debug)]
pub struct Snapshot {
    pub root: PathBuf,
    pub buffers: Vec<(String, String)>,
}

fn destination(dest: &Path, path: &str) -> io::Result<File> {
    let target = file_path(dest, path, true)?;
    OpenOptions::new().create_new(true).write(true).open(target)
}

// Hash fixed-size blocks both in memory and when streaming arbitrary team
// files. A single large asset should not be loaded into RAM for each scan.
const BLOCK: usize = 64 * 1024;

fn text_stamp(text: &str) -> u64 {
    let mut hash = DefaultHasher::new();
    for chunk in text.as_bytes().chunks(BLOCK) {
        chunk.hash(&mut hash);
    }
    hash.finish()
}

fn copy_and_stamp(path: &Path, mut output: Option<File>, buf: &mut Vec<u8>) -> io::Result<u64> {
    let mut source = File::open(path)?;
    let mut hash = DefaultHasher::new();
    loop {
        buf.clear();
        let n = (&mut source).take(BLOCK as u64).read_to_end(buf)?;
        if n == 0 {
            break;
        }
        buf.as_slice().hash(&mut hash);
        if let Some(file) = output.as_mut() {
            file.write_all(buf)?;
        }
        if n < BLOCK {
            break;
        }
    }
    Ok(hash.finish())
}

// The fingerprint describes the originals, never the overlay. Read each file
// once so the copied bytes and their hash refer to the same version.
fn collect(
    root: &Path,
    dest: Option<&Path>,
    mut overlay: BTreeMap<String, &str>,
) -> io::Result<Scan> {
    let started = Instant::now();
    let mut stamps = Stamps::new();
    let mut buf = Vec::with_capacity(BLOCK + 1);
    let mut dirs = vec![(root.to_path_buf(), String::new())];
    while let Some((dir, prefix)) = dirs.pop() {
        directory(&dir)?;
        for item in fs::read_dir(&dir)? {
            let item = item?;
            let name = item
                .file_name()
                .into_string()
                .map_err(|_| invalid("Non-UTF-8 filename"))?;
            if !allowed(&name) {
                continue;
            }
            let meta = fs::symlink_metadata(item.path())?;
            if linked(&meta) {
                continue;
            }
            let path = format!("{prefix}{name}");
            if meta.is_dir() {
                dirs.push((item.path(), format!("{path}/")));
            } else if meta.is_file() {
                let mut output = dest.map(|d| destination(d, &path)).transpose()?;
                if let Some(text) = overlay.remove(&path) {
                    if let Some(mut file) = output.take() {
                        file.write_all(text.as_bytes())?;
                    }
                }
                stamps.insert(path, copy_and_stamp(&item.path(), output, &mut buf)?);
            }
        }
    }
    if let Some(dest) = dest {
        for (path, text) in overlay {
            destination(dest, &path)?.write_all(text.as_bytes())?;
        }
    }
    Ok(Scan {
        fingerprint: stamp(&stamps),
        files: stamps.keys().cloned().collect(),
        root: root.to_owned(),
        started,
        stamps,
    })
}

pub fn scan(root: &Path) -> io::Result<Scan> {
    directory(root)?;
    collect(&fs::canonicalize(root)?, None, BTreeMap::new())
}

impl Snapshot {
    /// The caller owns a private, empty directory outside the original tree.
    pub fn materialize(&self, destination: &Path) -> io::Result<u64> {
        directory(destination)?;
        let dest = fs::canonicalize(destination)?;
        if dest.starts_with(fs::canonicalize(&self.root)?) || fs::read_dir(&dest)?.next().is_some()
        {
            return Err(invalid(
                "Snapshot needs an empty folder outside the workspace",
            ));
        }
        let mut overlay = BTreeMap::new();
        for (path, text) in &self.buffers {
            let key = relative(path)?;
            file_path(&self.root, &key, false)?;
            if overlay.insert(key, text.as_str()).is_some() {
                return Err(invalid("Duplicate tab in workspace snapshot"));
            }
        }
        Ok(collect(&self.root, Some(&dest), overlay)?.fingerprint)
    }
}

#[derive(Debug)]
pub struct Workspace {
    pub root: PathBuf,
    pub files: Vec<String>,
    pub tabs: Vec<Buffer>,
    pub selected: usize,
    pub fingerprint: u64,
    stamps: Stamps,
    updated: Instant,
}

impl Workspace {
    pub fn open(root: impl AsRef<Path>) -> io::Result<Self> {
        let root = fs::canonicalize(root)?;
        let s = scan(&root)?;
        Ok(Self {
            root,
            files: s.files,
            tabs: Vec::new(),
            selected: 0,
            fingerprint: s.fingerprint,
            stamps: s.stamps,
            updated: s.started,
        })
    }

    pub fn active(&self) -> Option<&Buffer> {
        self.tabs.get(self.selected)
    }

    pub fn active_mut(&mut self) -> Option<&mut Buffer> {
        self.tabs.get_mut(self.selected)
    }

    fn tab(&self, path: &str) -> Option<usize> {
        self.tabs.iter().position(|t| same_path(&t.path, path))
    }

    pub fn open_file(&mut self, path: &str) -> io::Result<()> {
        let mut path = relative(path)?;
        if let Some(i) = self.tab(&path) {
            self.selected = i;
            return Ok(());
        }
        if let Some(actual) = self.files.iter().find(|p| same_path(p, &path)) {
            path = actual.clone();
        }
        let text = fs::read_to_string(file_path(&self.root, &path, false)?)?;
        self.tabs.push(Buffer::new(path, text.clone(), Some(text)));
        self.selected = self.tabs.len() - 1;
        Ok(())
    }

    pub fn create(&mut self, path: &str, text: String) -> io::Result<()> {
        let path = relative(path)?;
        if self.tab(&path).is_some() || file_path(&self.root, &path, false)?.try_exists()? {
            return Err(io::Error::new(
                ErrorKind::AlreadyExists,
                "File or tab already exists",
            ));
        }
        self.tabs.push(Buffer::new(path, text, None));
        self.selected = self.tabs.len() - 1;
        Ok(())
    }

    pub fn close(&mut self, i: usize, discard: bool) -> io::Result<()> {
        let tab = self.tabs.get(i).ok_or_else(|| invalid("Unknown tab"))?;
        if !discard && (tab.dirty() || tab.conflict) {
            return Err(invalid("Save the draft or explicitly discard it"));
        }
        self.tabs.remove(i);
        if self.selected > i || self.selected >= self.tabs.len() {
            self.selected = self.selected.saturating_sub(1);
        }
        Ok(())
    }

    /// Explicit discard/reload. Scans never replace an editor's text.
    pub fn reload(&mut self, i: usize) -> io::Result<()> {
        let tab = self.tabs.get_mut(i).ok_or_else(|| invalid("Unknown tab"))?;
        let text = fs::read_to_string(file_path(&self.root, &tab.path, false)?)?;
        *tab = Buffer::new(tab.path.clone(), text.clone(), Some(text));
        Ok(())
    }

    pub fn save(&mut self, i: usize) -> io::Result<()> {
        let tab = self.tabs.get_mut(i).ok_or_else(|| invalid("Unknown tab"))?;
        let target = file_path(&self.root, &tab.path, true)?;
        let check = || {
            file_path(&self.root, &tab.path, false)?;
            let disk = match fs::read(&target) {
                Ok(bytes) => Some(bytes),
                Err(e) if e.kind() == ErrorKind::NotFound => None,
                Err(e) => return Err(e),
            };
            if disk.as_deref() != tab.saved.as_deref().map(str::as_bytes) {
                return Err(io::Error::new(
                    ErrorKind::AlreadyExists,
                    "File changed outside Studio. Reload or save to another name.",
                ));
            }
            Ok(())
        };
        let result = check().and_then(|_| {
            let permissions = if tab.saved.is_some() {
                let perms = fs::metadata(&target)?.permissions();
                if perms.readonly() {
                    return Err(io::Error::new(
                        ErrorKind::PermissionDenied,
                        "Read-only file",
                    ));
                }
                Some(perms)
            } else {
                None
            };
            replace(
                &target,
                tab.text.as_bytes(),
                tab.saved.is_none(),
                permissions,
                check,
            )
        });
        if let Err(e) = result {
            if e.kind() == ErrorKind::AlreadyExists {
                tab.conflict = true;
            }
            return Err(e);
        }
        let hash = text_stamp(&tab.text);
        tab.saved = Some(tab.text.clone());
        tab.baseline = Some(hash);
        tab.conflict = false;
        self.stamps.insert(tab.path.clone(), hash);
        self.files = self.stamps.keys().cloned().collect();
        self.fingerprint = stamp(&self.stamps);
        self.updated = Instant::now();
        Ok(())
    }

    pub fn apply_scan(&mut self, s: Scan) -> bool {
        if self.root != s.root || s.started < self.updated {
            return false;
        }
        self.updated = s.started;
        let changed = self.stamps != s.stamps;
        for tab in &mut self.tabs {
            tab.conflict = s.stamps.get(&tab.path).copied() != tab.baseline;
        }
        self.stamps = s.stamps;
        self.files = s.files;
        self.fingerprint = s.fingerprint;
        changed
    }

    pub fn snapshot(&self) -> Snapshot {
        Snapshot {
            root: self.root.clone(),
            buffers: self
                .tabs
                .iter()
                .map(|t| (t.path.clone(), t.text.clone()))
                .collect(),
        }
    }

    pub fn session(&self, settings: Value) -> Session {
        Session {
            version: 1,
            root: self.root.clone(),
            tabs: self
                .tabs
                .iter()
                .map(|t| StoredTab {
                    path: t.path.clone(),
                    saved: t.saved.clone(),
                    draft: t.dirty().then(|| t.text.clone()),
                })
                .collect(),
            selected: self.selected,
            settings,
        }
    }

    pub fn restore() -> io::Result<Option<(Self, Value)>> {
        Session::load(&state_path()?)
    }

    /// Restore this folder without changing which session opens at startup.
    pub fn restore_for(root: &Path) -> io::Result<Option<(Self, Value)>> {
        Session::load_for(&state_path()?, root)
    }
}

// Stage in the same directory. A new file must never replace a file created
// by another editor after the original existence check.
fn replace(
    path: &Path,
    data: &[u8],
    new_file: bool,
    permissions: Option<fs::Permissions>,
    before_publish: impl FnOnce() -> io::Result<()>,
) -> io::Result<()> {
    static NEXT: AtomicU64 = AtomicU64::new(0);
    let dir = path
        .parent()
        .ok_or_else(|| invalid("Missing parent directory"))?;
    let mut options = OpenOptions::new();
    options.write(true).create_new(true);
    #[cfg(unix)]
    {
        use std::os::unix::fs::OpenOptionsExt;
        options.mode(0o600);
    }
    let (temp, mut file) = loop {
        let id = NEXT.fetch_add(1, Ordering::Relaxed);
        let tmp = dir.join(format!(".ez-save-{}-{id}", std::process::id()));
        match options.open(&tmp) {
            Ok(f) => break (tmp, f),
            Err(e) if e.kind() == ErrorKind::AlreadyExists => continue,
            Err(e) => return Err(e),
        }
    };
    let result = (|| {
        file.write_all(data)?;
        if let Some(permissions) = permissions {
            file.set_permissions(permissions)?;
        }
        file.sync_all()?;
        drop(file);
        before_publish()?;
        if new_file {
            fs::hard_link(&temp, path)
        } else {
            fs::rename(&temp, path)
        }
    })();
    if result.is_err() || new_file {
        let _ = fs::remove_file(temp);
    }
    result
}

#[derive(Clone, Debug, Serialize, Deserialize)]
struct StoredTab {
    path: String,
    saved: Option<String>,
    draft: Option<String>,
}

#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct Session {
    version: u32,
    root: PathBuf,
    tabs: Vec<StoredTab>,
    selected: usize,
    settings: Value,
}

pub fn state_path() -> io::Result<PathBuf> {
    let setting = |name: &str| {
        env::var_os(name)
            .filter(|s| !s.is_empty())
            .map(PathBuf::from)
    };
    if let Some(file) = setting("EZ_STUDIO_STATE") {
        return Ok(env::current_dir()?.join(file));
    }
    #[cfg(windows)]
    let dir = setting("LOCALAPPDATA")
        .or_else(|| setting("APPDATA"))
        .map(|d| d.join("EZ Studio"));
    #[cfg(not(windows))]
    let dir = setting("XDG_STATE_HOME")
        .filter(|d| d.is_absolute())
        .or_else(|| setting("HOME").map(|d| d.join(".local/state")))
        .map(|d| d.join("ez-studio"));
    Ok(dir
        .ok_or_else(|| invalid("No user data folder. Set EZ_STUDIO_STATE."))?
        .join("session.json"))
}

impl Session {
    pub fn save(&self) -> io::Result<()> {
        self.save_at(&state_path()?)
    }

    // A stable filename across toolchain updates. The stored absolute root is
    // checked separately on every read and before replacing an archive.
    fn archive(path: &Path, root: &Path) -> io::Result<PathBuf> {
        let name = path
            .file_name()
            .ok_or_else(|| invalid("Missing state filename"))?;
        let text = root
            .to_str()
            .ok_or_else(|| invalid("Non-UTF-8 workspace path"))?;
        let mut id = 0xcbf29ce484222325u64;
        for byte in text.bytes() {
            id = (id ^ u64::from(byte)).wrapping_mul(0x100000001b3);
        }
        let mut name = name.to_os_string();
        name.push(format!(".{id:016x}.json"));
        Ok(path.with_file_name(name))
    }

    // Reading a recovery record deliberately does not touch the project. A
    // removable drive may be offline while the user switches to another root.
    fn record(path: &Path, expected: Option<&Path>) -> io::Result<Option<(Self, String)>> {
        match fs::symlink_metadata(path) {
            Err(e) if e.kind() == ErrorKind::NotFound => return Ok(None),
            Err(e) => return Err(e),
            Ok(meta) if linked(&meta) || !meta.is_file() => {
                return Err(invalid("Expected a regular Studio recovery file"));
            }
            Ok(_) => {}
        }
        let data = fs::read_to_string(path)?;
        let s: Self = serde_json::from_str(&data)?;
        if s.version != 1 || !s.root.is_absolute() {
            return Err(invalid("Unsupported Studio session"));
        }
        if expected.is_some_and(|root| root != s.root.as_path()) {
            return Err(invalid("Recovery record belongs to another workspace"));
        }
        if fs::canonicalize(path)?.starts_with(&s.root) {
            return Err(invalid("Refusing a project-local recovery file"));
        }
        Ok(Some((s, data)))
    }

    fn publish(path: &Path, data: &[u8], previous: Option<&str>) -> io::Result<()> {
        replace(path, data, false, None, || {
            if read_if_present(path)?.as_deref() != previous {
                return Err(invalid("Studio session changed during save"));
            }
            Ok(())
        })
    }

    fn save_at(&self, path: &Path) -> io::Result<()> {
        let dir = path
            .parent()
            .ok_or_else(|| invalid("Missing state directory"))?;
        fs::create_dir_all(dir)?;
        if fs::canonicalize(dir)?.starts_with(&self.root) {
            return Err(invalid("The recovery file must be outside the workspace"));
        }
        let archive = Self::archive(path, &self.root)?;
        let previous = Self::record(&archive, Some(&self.root))?;
        // Keep the per-folder draft even if the last-session file is damaged.
        let data = serde_json::to_vec(self)?;
        Self::publish(&archive, &data, previous.as_ref().map(|(_, s)| s.as_str()))?;
        let current = Self::record(path, None)?;
        if let Some((old, raw)) = &current {
            if old.root != self.root {
                // Migrate the old single-file v1 format byte for byte. Do not
                // replace an existing archive with a potentially older copy.
                let backup = Self::archive(path, &old.root)?;
                if Self::record(&backup, Some(&old.root))?.is_none() {
                    Self::publish(&backup, raw.as_bytes(), None)?;
                }
            }
        }
        Self::publish(path, &data, current.as_ref().map(|(_, s)| s.as_str()))
    }

    fn load(path: &Path) -> io::Result<Option<(Workspace, Value)>> {
        let Some((s, _)) = Self::record(path, None)? else {
            return Ok(None);
        };
        s.recover().map(Some)
    }

    fn load_for(path: &Path, root: &Path) -> io::Result<Option<(Workspace, Value)>> {
        let root = fs::canonicalize(root)?;
        let archive = Self::archive(path, &root)?;
        if let Some((s, _)) = Self::record(&archive, Some(&root))? {
            return s.recover().map(Some);
        }
        // A v1 session may predate per-workspace recovery.
        match Self::record(path, None)? {
            Some((s, _)) if s.root == root => s.recover().map(Some),
            _ => Ok(None),
        }
    }

    fn recover(self) -> io::Result<(Workspace, Value)> {
        let mut ws = Workspace::open(&self.root)?;
        if ws.root != self.root {
            return Err(invalid(
                "Workspace location changed since the session was saved",
            ));
        }
        for entry in self.tabs {
            let key = relative(&entry.path)?;
            if ws.tab(&key).is_some() {
                return Err(invalid("Duplicate tab in Studio session"));
            }
            let disk = read_if_present(&file_path(&ws.root, &key, false)?)?;
            let mut tab = match (entry.draft, disk.as_ref()) {
                // Clean tabs follow the disk. Missing files still have a recoverable copy.
                (None, Some(text)) => Buffer::new(key, text.clone(), Some(text.clone())),
                (draft, _) => {
                    let text = draft
                        .or_else(|| entry.saved.clone())
                        .ok_or_else(|| invalid("Missing draft in Studio session"))?;
                    Buffer::new(key, text, entry.saved)
                }
            };
            tab.conflict = disk != tab.saved;
            ws.tabs.push(tab);
        }
        ws.selected = self.selected.min(ws.tabs.len().saturating_sub(1));
        Ok((ws, self.settings))
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    struct Scratch(PathBuf);

    impl Scratch {
        fn new() -> Self {
            static ID: AtomicU64 = AtomicU64::new(0);
            let id = ID.fetch_add(1, Ordering::Relaxed);
            let dir = env::temp_dir().join(format!("ez-studio-ws-{}-{id}", std::process::id()));
            fs::create_dir(&dir).unwrap();
            fs::create_dir(dir.join("연습 문제")).unwrap();
            Self(dir)
        }

        fn root(&self) -> PathBuf {
            self.0.join("연습 문제")
        }

        fn dest(&self) -> PathBuf {
            let dest = self.0.join("run");
            fs::create_dir(&dest).unwrap();
            dest
        }
    }

    impl Drop for Scratch {
        fn drop(&mut self) {
            let _ = fs::remove_dir_all(&self.0);
        }
    }

    #[test]
    fn snapshot_uses_every_open_tab_and_unopened_team_files() -> io::Result<()> {
        let tmp = Scratch::new();
        let root = tmp.root();
        fs::create_dir(root.join("팀 노트"))?;
        for name in [
            "풀이.ez",
            "slow.cpp",
            "a.cc",
            "b.cxx",
            "팀 노트/a.h",
            "팀 노트/b.hpp",
        ] {
            fs::write(root.join(name), "original")?;
        }
        fs::write(root.join("팀 노트/table.custom"), [0, 255, 2])?;
        for name in ["build", "target", ".git", ".ez-cases", ".ez-export"] {
            fs::create_dir(root.join(name))?;
            fs::write(root.join(name).join("ignored.cpp"), "generated")?;
        }
        let mut ws = Workspace::open(&root)?;
        assert_eq!(ws.files.len(), 7);
        for name in ["풀이.ez", "slow.cpp", "팀 노트/b.hpp"] {
            ws.open_file(name)?;
            ws.active_mut().unwrap().text = format!("draft of {name}");
        }
        ws.create("추가/detail.inc", "new".into())?;
        let snap = ws.snapshot();
        ws.active_mut().unwrap().text.push('!');
        let dest = tmp.dest();
        assert_eq!(snap.materialize(&dest)?, ws.fingerprint);
        for name in ["풀이.ez", "slow.cpp", "팀 노트/b.hpp"] {
            assert_eq!(
                fs::read_to_string(dest.join(name))?,
                format!("draft of {name}")
            );
            assert_eq!(fs::read_to_string(root.join(name))?, "original");
        }
        assert_eq!(fs::read_to_string(dest.join("추가/detail.inc"))?, "new");
        assert_eq!(fs::read(dest.join("팀 노트/table.custom"))?, [0, 255, 2]);
        assert_eq!(fs::read_to_string(dest.join("팀 노트/a.h"))?, "original");
        assert!(!root.join("추가").exists());
        assert!(!dest.join(".ez-export").exists());
        assert!(snap.materialize(&dest).is_err());
        Ok(())
    }

    #[test]
    fn changed_bytes_addition_deletion_and_stale_scan() -> io::Result<()> {
        let tmp = Scratch::new();
        let root = tmp.root();
        let src = root.join("main.ez");
        fs::write(&src, "print 1")?;
        let mut ws = Workspace::open(&root)?;
        ws.open_file("main.ez")?;
        let old = scan(&root)?;
        assert!(!ws.apply_scan(old.clone()));
        ws.active_mut().unwrap().text = "print 3".into();
        fs::write(&src, "print 2")?;
        assert!(ws.save(0).is_err()); // No scan is needed to detect a conflict on save.
        assert_eq!(fs::read_to_string(&src)?, "print 2");
        assert!(ws.apply_scan(scan(&root)?));
        assert!(!ws.apply_scan(old));
        assert!(ws.tabs[0].conflict && ws.tabs[0].dirty());
        assert!(ws.close(0, false).is_err());
        ws.reload(0)?;
        assert_eq!(ws.active().unwrap().text, "print 2");
        fs::write(root.join("team.hpp"), "v1")?;
        assert!(ws.apply_scan(scan(&root)?));
        fs::write(root.join("team.hpp"), "v2")?;
        assert!(ws.apply_scan(scan(&root)?));
        fs::remove_file(&src)?;
        assert!(ws.apply_scan(scan(&root)?));
        assert!(ws.tabs[0].conflict && ws.save(0).is_err());
        ws.close(0, true)?;
        assert!(ws.active().is_none());
        Ok(())
    }

    #[test]
    fn new_files_are_explicit_and_refuse_overwrite() -> io::Result<()> {
        let tmp = Scratch::new();
        let root = tmp.root();
        let mut ws = Workspace::open(&root)?;
        ws.create("team/solve.ez", String::new())?;
        assert!(ws.active().unwrap().dirty());
        assert!(!root.join("team").exists());
        ws.save(0)?;
        let large = "print 8\n".repeat(10_000);
        ws.active_mut().unwrap().text = large.clone();
        ws.save(0)?;
        assert_eq!(fs::read_to_string(root.join("team/solve.ez"))?, large);
        assert!(!ws.tabs[0].dirty());
        assert!(!ws.apply_scan(scan(&root)?));
        ws.open_file("team\\solve.ez")?;
        assert_eq!(ws.tabs.len(), 1);
        ws.create("fresh.hpp", "draft".into())?;
        fs::write(root.join("fresh.hpp"), "external")?;
        assert!(ws.save(1).is_err());
        assert_eq!(fs::read_to_string(root.join("fresh.hpp"))?, "external");
        ws.close(0, false)?;
        assert_eq!(ws.active().unwrap().path, "fresh.hpp");
        Ok(())
    }

    #[test]
    fn restore_selection_settings_drafts_and_external_conflicts() -> io::Result<()> {
        let tmp = Scratch::new();
        let state = tmp.0.join("state/session.json");
        let root = tmp.root();
        assert!(Session::load(&state)?.is_none());
        fs::write(root.join("main.ez"), "base")?;
        fs::write(root.join("test.cpp"), "clean")?;
        let mut ws = Workspace::open(&root)?;
        ws.open_file("test.cpp")?;
        ws.open_file("main.ez")?;
        ws.active_mut().unwrap().text = "print 1\n".repeat(10_000);
        ws.create("team/미저장.hpp", "".into())?;
        ws.open_file("main.ez")?;
        let config = serde_json::json!({"samples":[{"in":"1 2\n","out":null}], "future": 5});
        let session = ws.session(config.clone());
        assert!(session.save_at(&root.join("main.ez")).is_err());
        session.save_at(&state)?;
        session.save_at(&state)?;
        assert_eq!(fs::read_to_string(root.join("main.ez"))?, "base");
        fs::write(root.join("main.ez"), "changed outside")?;
        fs::write(root.join("test.cpp"), "updated clean file")?;
        let (mut recovered, settings) = Session::load(&state)?.unwrap();
        assert_eq!(config, settings);
        assert_eq!(recovered.tabs.len(), 3);
        assert_eq!(recovered.selected, 1);
        assert_eq!(recovered.tabs[0].text, "updated clean file");
        assert_eq!(recovered.active().unwrap().text.lines().count(), 10_000);
        assert!(recovered.tabs[1].dirty() && recovered.tabs[1].conflict);
        assert!(recovered.tabs[2].dirty() && !recovered.tabs[2].conflict);
        assert!(recovered.save(1).is_err());
        assert!(!root.join("team").exists());
        Ok(())
    }

    #[test]
    fn switching_roots_restores_independent_tabs_preferences_and_drafts() -> io::Result<()> {
        let tmp = Scratch::new();
        let state = tmp.0.join("session.json");
        let second = tmp.0.join("다른 문제");
        fs::create_dir(&second)?;
        let mut a = Workspace::open(tmp.root())?;
        let mut b = Workspace::open(&second)?;
        a.create("main.ez", "first".into())?;
        a.create("team.hpp", "header".into())?;
        a.session(serde_json::json!({"id":1})).save_at(&state)?;
        assert!(Session::load_for(&state, &second)?.is_none());
        b.create("main.ez", "second".into())?;
        b.session(serde_json::json!({"id":2})).save_at(&state)?;
        let (mut first, prefs) = Session::load_for(&state, &tmp.root())?.unwrap();
        assert_eq!(prefs["id"], 1);
        assert_eq!(first.selected, 1);
        assert_eq!(first.active().unwrap().text, "header");
        assert_eq!(first.tabs[0].text, "first");
        assert_eq!(Session::load(&state)?.unwrap().0.root, b.root);
        first.tabs[0].text.push('!');
        first.session(prefs).save_at(&state)?;
        let (restored, prefs) = Session::load_for(&state, &second)?.unwrap();
        assert_eq!(prefs["id"], 2);
        assert_eq!(restored.active().unwrap().text, "second");
        assert_eq!(Session::load(&state)?.unwrap().0.tabs[0].text, "first!");
        assert!(!tmp.root().join("main.ez").exists() && !second.join("main.ez").exists());
        Ok(())
    }

    #[test]
    fn migrates_single_v1_record_even_when_original_drive_is_offline() -> io::Result<()> {
        let tmp = Scratch::new();
        let state = tmp.0.join("last.json");
        let mut a = Workspace::open(tmp.root())?;
        a.create("old.ez", "unsaved".into())?;
        let raw = serde_json::to_vec_pretty(&a.session(Value::Null))?;
        fs::write(&state, &raw)?;
        let backup = Session::archive(&state, &a.root)?;
        assert!(!backup.exists());
        assert!(Session::load_for(&state, &tmp.root())?.is_some());
        let disconnected = tmp.0.join("offline");
        fs::rename(tmp.root(), &disconnected)?;
        assert!(Session::load(&state).is_err());
        assert_eq!(fs::read(&state)?, raw);
        let b = Workspace::open(tmp.dest())?;
        b.session(Value::Null).save_at(&state)?;
        assert_eq!(fs::read(&backup)?, raw);
        assert_eq!(Session::load(&state)?.unwrap().0.root, b.root);
        fs::rename(disconnected, tmp.root())?;
        let (a, _) = Session::load_for(&state, &tmp.root())?.unwrap();
        assert_eq!(a.active().unwrap().text, "unsaved");
        Ok(())
    }

    #[test]
    fn malformed_or_mismatched_recovery_files_are_not_overwritten() -> io::Result<()> {
        let tmp = Scratch::new();
        let state = tmp.0.join("last.json");
        let mut a = Workspace::open(tmp.root())?;
        a.create("new.ez", "draft".into())?;
        let s = a.session(Value::Null);
        let archive = Session::archive(&state, &a.root)?;
        fs::write(&state, [0xff, 0xfe])?;
        assert!(s.save_at(&state).is_err());
        assert_eq!(fs::read(&state)?, [0xff, 0xfe]);
        let (recovered, _) = Session::load_for(&state, &a.root)?.unwrap();
        assert_eq!(recovered.active().unwrap().text, "draft");
        let raw = serde_json::to_vec(&s)?;
        fs::write(&state, &raw)?;
        let b = Workspace::open(tmp.dest())?;
        for bad in [b"{".to_vec(), serde_json::to_vec(&b.session(Value::Null))?] {
            fs::write(&archive, &bad)?;
            assert!(Session::load_for(&state, &a.root).is_err());
            assert!(s.save_at(&state).is_err());
            assert_eq!(fs::read(&archive)?, bad);
            assert_eq!(fs::read(&state)?, raw);
        }
        Ok(())
    }

    #[test]
    fn legacy_sources_and_unsafe_names_never_enter_workspace() -> io::Result<()> {
        let tmp = Scratch::new();
        let root = tmp.root();
        fs::write(root.join("old.al"), "ignored")?;
        fs::write(root.join("other.AL"), "ignored")?;
        fs::write(root.join("main.ez"), "print 1")?;
        let mut ws = Workspace::open(&root)?;
        assert_eq!(ws.files, ["main.ez"]);
        for name in [
            "old.al",
            "other.AL",
            "new.al",
            "../out.ez",
            "dir\\..\\out.ez",
            "/root.cpp",
            "D:\\abs.cpp",
            ".git/x",
            ".ez-cases/x",
            ".ez-export/out.cpp",
        ] {
            assert!(ws.open_file(name).is_err());
            assert!(ws.create(name, String::new()).is_err());
        }
        let dest = tmp.dest();
        let mut snap = ws.snapshot();
        snap.buffers.push(("../out.ez".into(), "outside".into()));
        assert!(snap.materialize(&dest).is_err());
        assert!(!tmp.0.join("out.ez").exists());
        ws.snapshot().materialize(&dest)?;
        assert!(!dest.join("old.al").exists());
        assert!(!dest.join("other.AL").exists());
        Ok(())
    }

    #[cfg(unix)]
    #[test]
    fn links_do_not_redirect_saves_or_enter_snapshots() -> io::Result<()> {
        let tmp = Scratch::new();
        let root = tmp.root();
        fs::write(tmp.0.join("secret.hpp"), "outside")?;
        std::os::unix::fs::symlink(&tmp.0, root.join("link"))?;
        let mut ws = Workspace::open(&root)?;
        assert!(ws.open_file("link/secret.hpp").is_err());
        assert!(ws.create("link/new.ez", String::new()).is_err());
        let dest = tmp.dest();
        ws.snapshot().materialize(&dest)?;
        assert!(!dest.join("link").exists());
        Ok(())
    }
}
