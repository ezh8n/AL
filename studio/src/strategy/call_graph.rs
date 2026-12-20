//! Explore compiler-reported call sites, preserving duplicate invocation
//! contexts. Coordinates may originate in modules, so only link locations
//! attributable to the active source snapshot.
use super::{egui, Deserialize, RichText, ALERT, BLUE, MINT, SOFT};
use std::{
    collections::BTreeMap,
    path::{Path, PathBuf},
    sync::atomic::{AtomicU64, Ordering},
};

#[derive(Clone, Debug, Deserialize)]
struct Cost {
    worst: String,
    extra_space: String,
}

#[derive(Clone, Debug, Deserialize)]
struct Edge {
    caller: String,
    callee: String,
    line: usize,
    column: usize,
    recursive_edge: bool,
    per_invocation: Option<Cost>,
}

#[derive(Clone, Debug, Deserialize)]
struct Inline {
    line: usize,
    column: usize,
    callee: String,
    reason: String,
}

#[derive(Clone, Debug, Deserialize)]
pub(super) struct Graph {
    calls: Vec<Edge>,
    truncated: bool,
    inlined: Vec<Inline>,
}

#[derive(Clone, Debug)]
pub(super) struct Source {
    serial: u64,
    path: PathBuf,
    source: String,
    starts: Vec<usize>,
    declarations: BTreeMap<String, usize>,
    imported: bool,
    roles: crate::library::Roles,
}

impl Source {
    pub(super) fn new(path: &Path, source: String) -> Self {
        static SERIAL: AtomicU64 = AtomicU64::new(1);
        let mut starts = vec![];
        let mut declarations = BTreeMap::new();
        let mut imported = false;
        let mut offset = 0;
        for (i, line) in source.split_inclusive('\n').enumerate() {
            starts.push(offset);
            offset += line.len();
            imported |= line.starts_with("import ") || line.starts_with("from ");
            if let Some(tail) = line.strip_prefix("fn ") {
                if let Some(name) = tail
                    .split(['<', '('])
                    .next()
                    .map(str::trim)
                    .filter(|s| !s.is_empty())
                {
                    declarations
                        .entry(name.to_string())
                        .and_modify(|n| *n = 0)
                        .or_insert(i + 1);
                }
            }
        }
        Self {
            serial: SERIAL.fetch_add(1, Ordering::Relaxed),
            path: path.into(),
            roles: crate::library::Roles::new(&source),
            source,
            starts,
            declarations,
            imported,
        }
    }

    pub(super) fn matches(&self, path: &str, text: &str, line: usize) -> bool {
        line > 0 && line <= self.starts.len() && Path::new(path) == self.path && text == self.source
    }

    fn definition(&self, name: &str) -> Option<usize> {
        self.declarations.get(name).copied().filter(|&i| i > 0)
    }

    fn line(&self, line: usize) -> Option<&str> {
        let start = *self.starts.get(line.checked_sub(1)?)?;
        let end = self.starts.get(line).copied().unwrap_or(self.source.len());
        Some(self.source[start..end].trim_end_matches(['\r', '\n']))
    }

    // v1 has no file identifiers. Do not map imported or unqualified
    // specialized call bodies by matching coincidental line numbers.
    fn site(&self, caller: Option<&str>, line: usize, column: usize) -> Option<&str> {
        if self.imported && !caller.is_some_and(|c| c == "<main>" || self.definition(c).is_some()) {
            return None;
        }
        let src = self.line(line)?;
        let from = src.get(column.checked_sub(1)?..)?;
        if from.is_empty() || from.starts_with(char::is_whitespace) || src.trim().starts_with('#') {
            return None;
        }
        Some(src.trim())
    }
}

fn valid_word(s: &str) -> bool {
    !s.trim().is_empty() && s.len() <= 1024 && !s.chars().any(char::is_control)
}

impl Edge {
    fn title(&self) -> String {
        format!(
            "L{}:{}    {} → {}",
            self.line, self.column, self.caller, self.callee
        )
    }
    fn cost(&self) -> String {
        self.per_invocation.as_ref().map_or_else(
            || "Recursive edge · included in parent".into(),
            |v| {
                format!(
                    "Per invocation   ·   worst {}   ·   extra space {}",
                    v.worst, v.extra_space
                )
            },
        )
    }
}

#[derive(Clone, Copy)]
struct Selection {
    serial: u64,
    edge: usize,
    at_callee: bool,
}

impl Graph {
    #[cfg(feature = "gui-tests")]
    pub(super) fn has_role(&self, src: &Source, name: &str) -> bool {
        self.calls.iter().any(|edge| {
            edge.caller == "<main>" && src.line(edge.line)
                .and_then(|l| l.get(edge.column.checked_sub(1)?..))
                .is_some_and(|site| src.roles.at(site).iter().any(|(role, _, def)| {
                    role == name && def.is_some()
                }))
        })
    }

    pub(super) fn valid(&self) -> bool {
        self.calls.len() <= 128
            && self.calls.iter().all(|e| {
                e.line > 0
                    && e.column > 0
                    && valid_word(&e.caller)
                    && valid_word(&e.callee)
                    && e.recursive_edge == e.per_invocation.is_none()
                    && e.per_invocation
                        .as_ref()
                        .is_none_or(|c| valid_word(&c.worst) && valid_word(&c.extra_space))
            })
            && self.inlined.iter().all(|i| {
                i.line > 0 && i.column > 0 && valid_word(&i.callee) && valid_word(&i.reason)
            })
    }

    fn adjacent(&self, center: &str, incoming: bool, selected: usize) -> Vec<usize> {
        let mut edges: Vec<_> = self
            .calls
            .iter()
            .enumerate()
            .filter(|(_, e)| {
                if incoming {
                    e.callee == center
                } else {
                    e.caller == center
                }
            })
            .map(|(i, _)| i)
            .collect();
        if let Some(pos) = edges
            .iter()
            .position(|&i| i == selected)
            .filter(|&p| p >= 4)
        {
            edges.swap(3, pos);
        }
        edges
    }

    fn diagram(&self, ui: &mut egui::Ui, sel: &mut Selection) {
        let edge = &self.calls[sel.edge];
        let center = if sel.at_callee {
            &edge.callee
        } else {
            &edge.caller
        };
        let incoming = self.adjacent(center, true, sel.edge);
        let outgoing = self.adjacent(center, false, sel.edge);
        let rows = incoming.len().max(outgoing.len()).min(4);
        let (area, _) = ui.allocate_exact_size(
            egui::vec2(ui.available_width().max(1.), (rows * 36 + 6) as f32),
            egui::Sense::hover(),
        );
        let gap = (area.width() * 0.075).min(64.);
        let w = (area.width() - 2. * gap) / 3.;
        let node = |x, y| egui::Rect::from_center_size(egui::pos2(x, y), egui::vec2(w, 29.));
        let middle = node(area.center().x, area.center().y);
        let painter = ui.painter_at(area);
        painter.rect_filled(middle, 5., egui::Color32::from_rgb(22, 72, 90));
        ui.put(
            middle,
            egui::Label::new(RichText::new(center).monospace().strong().color(MINT)).truncate(),
        )
        .on_hover_text(center);
        let selected = sel.edge;
        for (left, ids) in [(true, &incoming), (false, &outgoing)] {
            let x = if left {
                area.left() + w / 2.
            } else {
                area.right() - w / 2.
            };
            for (j, &idx) in ids.iter().take(4).enumerate() {
                let e = &self.calls[idx];
                let peer = if left { &e.caller } else { &e.callee };
                let y = area.center().y + (j as f32 - (ids.len().min(4) - 1) as f32 / 2.) * 36.;
                let side = node(x, y);
                let (a, b) = if left {
                    (side.right_center(), middle.left_center())
                } else {
                    (middle.right_center(), side.left_center())
                };
                let stroke = if idx == selected {
                    egui::Stroke::new(2., MINT)
                } else {
                    egui::Stroke::new(1., BLUE)
                };
                painter.arrow(a, b - a, stroke);
                let response = ui
                    .push_id(("call-site", idx, left), |ui| {
                        ui.put(
                            side,
                            egui::Button::selectable(
                                idx == selected,
                                format!("{peer} · L{}", e.line),
                            )
                            .truncate(),
                        )
                    })
                    .inner;
                if response
                    .on_hover_text(format!("{}\n{}\nFollow this call", e.title(), e.cost()))
                    .clicked()
                {
                    sel.edge = idx;
                    sel.at_callee = !left;
                }
            }
        }
        if incoming.len() > 4 || outgoing.len() > 4 {
            ui.small("Up to four edges per side · select any recorded site above");
        }
    }

    pub(super) fn show(
        &self,
        ui: &mut egui::Ui,
        source: Option<&Source>,
        jump: &mut Option<usize>,
    ) {
        if self.calls.is_empty() && self.inlined.is_empty() && !self.truncated {
            return;
        }
        egui::Frame::group(ui.style()).show(ui,|ui|{
            ui.horizontal_wrapped(|ui|{
                ui.strong("Composition graph");
                ui.small(format!("Selected plan · {} call sites · {} inline decisions",self.calls.len(),self.inlined.len()));
                if self.truncated{ui.colored_label(ALERT,"Partial graph · call detail truncated");}
            });
            if !self.calls.is_empty(){
                let serial=source.map_or(0,|s|s.serial);
                let id=ui.make_persistent_id("composition-focus");
                let first=self.calls.iter().position(|e|e.caller=="<main>").unwrap_or(0);
                let mut sel=ui.data_mut(|d|d.get_temp::<Selection>(id)).filter(|s| s.serial==serial&&s.edge<self.calls.len())
                    .unwrap_or(Selection{serial,edge:first,at_callee:false});
                ui.horizontal_wrapped(|ui| {
                    if ui.small_button("Root").clicked(){sel.edge=first;sel.at_callee=false;}
                    egui::ComboBox::from_id_salt("plan-call-site")
                        .width((ui.available_width()-12.).clamp(100.,500.))
                        .selected_text(format!("#{}   {}",sel.edge+1,self.calls[sel.edge].title()))
                        .show_ui(ui, |ui| {
                            for (i,edge) in self.calls.iter().enumerate(){
                                if ui.selectable_value(&mut sel.edge,i,format!("#{}   {}",i+1,edge.title())).clicked(){
                                    sel.at_callee=false;
                                }
                            }
                        });
                });
                self.diagram(ui,&mut sel);
                let e=&self.calls[sel.edge];
                ui.horizontal_wrapped(|ui|{
                    if let Some(code)=source.and_then(|s|s.site(Some(&e.caller),e.line,e.column)){
                        if ui.small_button(format!("Go to call L{}",e.line)).on_hover_text(code).clicked(){*jump=Some(e.line);}
                    }else{
                        ui.small("Call source unresolved");
                    }
                    if let Some(line)=source.and_then(|s|s.definition(&e.callee)){
                        if ui.small_button(format!("Definition L{line}")).on_hover_text(&e.callee).clicked(){*jump=Some(line);}
                    }
                    ui.colored_label(BLUE,e.cost());
                });
                if let Some(code)=source.and_then(|s|s.site(Some(&e.caller),e.line,e.column)){
                    ui.add(egui::Label::new(RichText::new(code).monospace().color(SOFT)).truncate()).on_hover_text(code);
                    if let Some(s)=source {
                        if let Some(site)=s.line(e.line).and_then(|l|l.get(e.column-1..)){
                            let roles=s.roles.at(site);
                            if !roles.is_empty(){
                                ui.horizontal_wrapped(|ui|{
                                    ui.small("Source roles");
                                    for (label,desc,def) in roles{
                                        if let Some(line)=def{
                                            if ui.small_button(format!("{label} · L{line}")).on_hover_text(desc).clicked(){
                                                *jump=Some(line);
                                            }
                                        }else{
                                            ui.monospace(label).on_hover_text(desc);
                                        }
                                    }
                                });
                            }
                        }
                    }
                }
                ui.small("Select an adjacent node to follow a call. Repeated sites keep distinct contexts.");
                ui.data_mut(|d|d.insert_temp(id,sel));
            }
            for record in self.inlined.iter().take(32){
                ui.horizontal_wrapped(|ui|{
                    let location=source.and_then(|s|s.site(None,record.line,record.column));
                    let response=ui.add_enabled(location.is_some(),egui::Button::new(format!("L{}:{}",record.line,record.column)).small());
                    if response.on_hover_text(location.unwrap_or("Source unresolved")).clicked(){*jump=Some(record.line);}
                    ui.label(format!("Inlined {} · {}",record.callee,record.reason));
                });
            }
            if self.inlined.len()>32{ui.small("First 32 inline decisions shown");}
        });
    }
}
