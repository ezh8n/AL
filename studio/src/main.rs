use eframe::egui;
use std::{
    fs::{self, File}, io::{self, Read, Write}, path::{Path, PathBuf},
    process::{Command, Stdio}, sync::mpsc::{self, Receiver},
    thread, time::{Duration, Instant, SystemTime, UNIX_EPOCH},
};

const SOURCE: &str = include_str!("../../examples/prefix.al");
const SAMPLE: &str = "5 3\n1 2 3 4 5\n1 3\n2 5\n4 4\n";
const EXPECTED: &str = "6\n14\n4\n";
const MAX_OUTPUT: u64 = 1024 * 1024;

struct TempDir(PathBuf);
impl TempDir {
    fn new() -> io::Result<Self> {
        let stamp = SystemTime::now().duration_since(UNIX_EPOCH).unwrap_or_default().as_nanos();
        for i in 0..100 {
            let p = std::env::temp_dir().join(format!("al-studio-{}-{stamp}-{i}", std::process::id()));
            match fs::create_dir(&p) {
                Ok(()) => return Ok(Self(p)),
                Err(e) if e.kind() == io::ErrorKind::AlreadyExists => continue,
                Err(e) => return Err(e),
            }
        }
        Err(io::Error::new(io::ErrorKind::AlreadyExists, "cannot create workspace"))
    }
}
impl Drop for TempDir { fn drop(&mut self) { let _ = fs::remove_dir_all(&self.0); } }

#[derive(Default)]
struct Report { cpp: String, stdout: String, stderr: String, status: String, debug: bool }
struct Job { source: String, input: String, expected: String, compare: bool, compiler: String, cxx: String, debug: bool, run: bool }
struct Proc { success: bool, out: String, err: String, elapsed: Duration, cause: String }
fn bounded_read(p: &Path) -> io::Result<String> {
    let mut bytes = Vec::new();
    File::open(p)?.take(MAX_OUTPUT).read_to_end(&mut bytes)?;
    Ok(String::from_utf8_lossy(&bytes).into_owned())
}
fn tool_path(s: &str) -> io::Result<PathBuf> {
    let p = PathBuf::from(s);
    if p.is_absolute() || p.components().count() == 1 { return Ok(p); }
    Ok(std::env::current_dir()?.join(p))
}
fn execute(mut cmd: Command, dir: &Path, input: &str, limit: Duration) -> io::Result<Proc> {
    let ip = dir.join("stdin.tmp"); let op = dir.join("stdout.tmp"); let ep = dir.join("stderr.tmp");
    File::create(&ip)?.write_all(input.as_bytes())?;
    let start = Instant::now();
    let mut child = cmd.current_dir(dir).stdin(File::open(&ip)?)
        .stdout(Stdio::from(File::create(&op)?)).stderr(Stdio::from(File::create(&ep)?)).spawn()?;
    let (success, cause) = loop {
        let large = [&op, &ep].iter().any(|p| fs::metadata(p).map(|m| m.len() > MAX_OUTPUT).unwrap_or(false));
        if large || start.elapsed() >= limit {
            let _ = child.kill(); let _ = child.wait();
            break (false, if large { "output limit exceeded" } else { "time limit exceeded" }.to_owned());
        }
        match child.try_wait() {
            Ok(Some(s)) => break (s.success(), s.to_string()),
            Ok(None) => thread::sleep(Duration::from_millis(5)),
            Err(e) => { let _ = child.kill(); let _ = child.wait(); return Err(e); }
        }
    };
    let large = [&op, &ep].iter().any(|p| fs::metadata(p).map(|m| m.len() > MAX_OUTPUT).unwrap_or(false));
    Ok(Proc { success: success && !large, cause: if large { "output limit exceeded".into() } else { cause }, elapsed: start.elapsed(), out: bounded_read(&op)?, err: bounded_read(&ep)? })
}
fn equal(a: &str, b: &str) -> bool { a.split_whitespace().eq(b.split_whitespace()) }
fn job(j: Job) -> Result<Report, Box<dyn std::error::Error>> {
    let tmp = TempDir::new()?; let dir = &tmp.0;
    let src = dir.join("main.al"); let cpp = dir.join("main.cpp");
    let bin = dir.join(if cfg!(windows) { "main.exe" } else { "main" });
    fs::write(&src, &j.source)?;
    let mut emit = Command::new(tool_path(&j.compiler)?);
    emit.arg("emit").arg(&src).arg("-o").arg(&cpp).arg(if j.debug { "--debug" } else { "--release" });
    let r = execute(emit, dir, "", Duration::from_secs(10))?;
    if !r.success { return Ok(Report {status: format!("AL compile failed: {}",r.cause),stderr: r.err,stdout:r.out,..Default::default()}); }
    let mut report = Report {cpp:fs::read_to_string(&cpp)?,status:"AL translation successful".into(),debug:j.debug,..Default::default()};
    if !j.run { return Ok(report); }
    let mut native = Command::new(tool_path(&j.cxx)?);
    native.arg("-std=c++20").arg(if j.debug { "-O0" } else { "-O2" }).arg(&cpp).arg("-o").arg(&bin);
    let r = execute(native, dir, "", Duration::from_secs(60))?;
    if !r.success {report.status=format!("C++ compile failed: {}",r.cause); report.stderr=r.err;report.stdout=r.out;return Ok(report);}
    let r = execute(Command::new(&bin), dir, &j.input, Duration::from_secs(2))?;
    report.status = if !r.success {format!("Runtime failure: {}",r.cause)}
      else if !j.compare {format!("Finished · wall {:.1} ms",r.elapsed.as_secs_f64()*1000.0)}
      else {format!("{} · wall {:.1} ms",if equal(&r.out,&j.expected){"AC (sample)"}else{"WA (sample)"},r.elapsed.as_secs_f64()*1000.0)};
    report.stdout=r.out;report.stderr=r.err;Ok(report)
}

struct Studio {
    source: String, input: String, expected: String, compare: bool, compiler: String,
    cxx: String, path: String, debug: bool, result: Report, receiver: Option<Receiver<Report>>,
    page: usize,
}
impl Default for Studio {
    fn default() -> Self {
        let local = if cfg!(windows) { "build/alc.exe" } else { "build/alc" };
        Self { source:SOURCE.into(),input:SAMPLE.into(),expected:EXPECTED.into(),compare:true,
            compiler: if Path::new(local).exists(){local.into()}else{"alc".into()},cxx:"g++".into(),path:"main.al".into(),debug:true,
            result:Report{status:"Ready · local trusted code only".into(),..Default::default()},receiver:None,page:0 }
    }
}
impl Studio {
    fn start(&mut self, run: bool) {
        if self.receiver.is_some(){return;}
        let j=Job{source:self.source.clone(),input:self.input.clone(),expected:self.expected.clone(),compare:self.compare,
            compiler:self.compiler.clone(),cxx:self.cxx.clone(),debug:run && self.debug,run};
        let (tx,rx)=mpsc::channel();self.receiver=Some(rx);
        self.result=Report{status:"Working…".into(),..Default::default()};
        thread::spawn(move||{let r=job(j).unwrap_or_else(|e|Report{status:"Toolchain error".into(),stderr:e.to_string(),..Default::default()});let _=tx.send(r);});
    }
    fn poll(&mut self,ctx:&egui::Context) {
        if let Some(rx)=&self.receiver {
            match rx.try_recv(){
                Ok(r)=>{self.result=r;self.receiver=None;},
                Err(mpsc::TryRecvError::Empty)=>ctx.request_repaint_after(Duration::from_millis(50)),
                Err(mpsc::TryRecvError::Disconnected)=>{self.result.status="Worker stopped".into();self.receiver=None;},
            }
        }
    }
}
impl eframe::App for Studio {
    fn update(&mut self,ctx:&egui::Context,_frame:&mut eframe::Frame){
        self.poll(ctx);
        egui::TopBottomPanel::top("toolbar").show(ctx,|ui|{
            ui.horizontal(|ui|{
                ui.heading("AL Studio");ui.label("v0.1.0 · prototype");ui.separator();
                let idle=self.receiver.is_none();
                if ui.add_enabled(idle,egui::Button::new("Generate release C++")).clicked(){self.start(false);self.page=1;}
                if ui.add_enabled(idle,egui::Button::new("Run sample")).clicked(){self.start(true);self.page=0;}
                ui.checkbox(&mut self.debug,"Debug checks");ui.label(&self.result.status);
            });
            ui.horizontal(|ui|{
                ui.label("AL compiler");ui.text_edit_singleline(&mut self.compiler);
                ui.label("C++ compiler");ui.text_edit_singleline(&mut self.cxx);
                ui.label("AL file");ui.text_edit_singleline(&mut self.path);
                if ui.button("Open").clicked(){match fs::read_to_string(&self.path){Ok(s)=>{self.source=s;self.result.status="Opened".into();},Err(e)=>self.result.status=e.to_string()}}
                if ui.button("Save").clicked(){self.result.status=match fs::write(&self.path,&self.source){Ok(())=>"Saved".into(),Err(e)=>e.to_string()};}
            });
        });
        egui::SidePanel::right("sample").resizable(true).default_width(400.0).show(ctx,|ui|{
            ui.horizontal(|ui|{ui.selectable_value(&mut self.page,0,"Sample");ui.selectable_value(&mut self.page,1,"Generated C++");});
            ui.separator();
            egui::ScrollArea::vertical().show(ui,|ui|{
                if self.page==0{
                    ui.label("Input");ui.add(egui::TextEdit::multiline(&mut self.input).code_editor().desired_rows(6).desired_width(f32::INFINITY));
                    ui.checkbox(&mut self.compare,"Compare whitespace-delimited output");
                    ui.label("Expected");ui.add(egui::TextEdit::multiline(&mut self.expected).code_editor().desired_rows(4).desired_width(f32::INFINITY));
                    ui.label("Actual");ui.add(egui::TextEdit::multiline(&mut self.result.stdout).code_editor().interactive(false).desired_rows(5).desired_width(f32::INFINITY));
                    ui.label("Diagnostics");ui.add(egui::TextEdit::multiline(&mut self.result.stderr).code_editor().interactive(false).desired_rows(5).desired_width(f32::INFINITY));
                }else{
                    if self.result.debug { ui.label("Debug translation. Generate release C++ before exporting."); }
                    if ui.add_enabled(!self.result.debug && !self.result.cpp.is_empty() && self.receiver.is_none(),egui::Button::new("Copy release C++")).clicked(){ui.ctx().copy_text(self.result.cpp.clone());}
                    ui.add(egui::TextEdit::multiline(&mut self.result.cpp).code_editor().interactive(false).desired_width(f32::INFINITY).desired_rows(30));
                }
            });
        });
        egui::CentralPanel::default().show(ctx,|ui|{
            ui.label("AL source");
            egui::ScrollArea::both().show(ui,|ui|{ui.add(egui::TextEdit::multiline(&mut self.source).code_editor().desired_width(f32::INFINITY).desired_rows(35));});
        });
    }
}
fn main()->eframe::Result {
    let options=eframe::NativeOptions{viewport:egui::ViewportBuilder::default().with_inner_size([1280.0,820.0]),..Default::default()};
    eframe::run_native("AL Studio",options,Box::new(|_|Ok(Box::new(Studio::default()))))
}
#[cfg(test)]
mod tests{use super::*;#[test]fn whitespace(){assert!(equal("1 2\n3","1\n2 3\n"));assert!(!equal("1 2","1 3"));}}
