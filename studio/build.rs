use std::{
    env, fs,
    path::{Path, PathBuf},
};

fn add(rows: &mut Vec<(String, PathBuf)>, dir: &Path, prefix: &str) {
    println!("cargo:rerun-if-changed={}", dir.display());
    for file in fs::read_dir(dir).unwrap() {
        let file = file.unwrap().path();
        if file.extension().is_some_and(|e| e == "ez") && file.is_file() {
            let stem = file.file_stem().unwrap().to_str().unwrap();
            rows.push((format!("{prefix}{stem}"), file.canonicalize().unwrap()));
        }
    }
}

fn main() {
    let mut rows = Vec::new();
    add(&mut rows, Path::new("../stdlib"), "ez.");
    let root = Path::new("../solutions/boj");
    println!("cargo:rerun-if-changed={}", root.display());
    for entry in fs::read_dir(root).unwrap() {
        let path = entry.unwrap().path();
        if let Some(id) = path
            .file_name()
            .and_then(|s| s.to_str())
            .and_then(|s| s.parse::<u32>().ok())
        {
            if path.is_dir() {
                add(&mut rows, &path, &format!("BOJ {id} · "));
            }
        }
    }
    rows.sort();
    let mut table = String::from("static SOURCES: &[(&str,&str)] = &[\n");
    for (name, path) in rows {
        table.push_str(&format!("({name:?},include_str!({path:?})),\n"));
    }
    table.push_str("];\n");
    fs::write(
        PathBuf::from(env::var_os("OUT_DIR").unwrap()).join("sources.rs"),
        table,
    )
    .unwrap();
}
