//! Reader for ezc trace v1. Event numbers are zero-based. Replay positions
//! count applied events, so position zero is the empty initial state.
use serde::Deserialize;
use serde_json::Value;
use std::collections::{BTreeMap, BTreeSet};

const MAX_EVENTS: usize = 100_000;
const MAX_CONTRACTS: usize = 4_096;
const MAX_VALUES: usize = 8;

#[derive(Clone, Debug, Deserialize, PartialEq, Eq)]
pub struct Event {
    pub seq: usize,
    pub kind: String,
    pub line: u32,
    pub column: u32,
    pub object: String,
    pub key: i64,
    pub before: Option<i64>,
    pub after: i64,
}

#[derive(Clone, Debug, Deserialize, PartialEq, Eq)]
pub struct Contract {
    pub id: String,
    pub kind: String,
    pub line: u32,
    pub column: u32,
    pub static_status: String,
    pub evidence: String,
    pub status: String,
    pub checks: u64,
    pub values: Vec<i64>,
}

#[derive(Clone, Debug, Default, PartialEq, Eq)]
pub struct State {
    pub tracks: BTreeMap<String, BTreeMap<i64, i64>>,
    pub observations: BTreeMap<String, i64>,
}

// Each event adds exactly one index to one version history. Event values
// stay in the original vector. No snapshot clones all earlier cells.
#[derive(Clone, Debug, Default)]
struct History {
    tracks: BTreeMap<String, BTreeMap<i64, Vec<usize>>>,
    observations: BTreeMap<String, Vec<usize>>,
}

#[derive(Clone, Debug)]
pub struct Trace {
    pub version: u32,
    pub run_id: String,
    pub events: Vec<Event>,
    pub truncated: bool,
    pub complete: bool,
    pub limit: u64,
    pub contracts: Vec<Contract>,
    history: History,
}

fn identifier(name: &str) -> bool {
    (1..=64).contains(&name.len())
        && name
            .bytes()
            .enumerate()
            .all(|(i, b)| b == b'_' || b.is_ascii_alphabetic() || (i != 0 && b.is_ascii_digit()))
}

fn array<'a>(v: &'a Value, field: &str, max: usize) -> Result<&'a [Value], String> {
    let items = v[field]
        .as_array()
        .ok_or_else(|| format!("trace: expected array {field}"))?;
    if items.len() > max {
        return Err(format!("trace: {field} exceeds {max} entries"));
    }
    Ok(items)
}

fn contracts(v: &Value) -> Result<Vec<Contract>, String> {
    let items = array(v, "contracts", MAX_CONTRACTS)?;
    let mut out = Vec::with_capacity(items.len());
    let mut names = BTreeSet::new();
    for (i, raw) in items.iter().enumerate() {
        array(raw, "values", MAX_VALUES).map_err(|e| format!("contract {i}: {e}"))?;
        let c = Contract::deserialize(raw).map_err(|e| format!("trace contract {i}: {e}"))?;
        if !identifier(&c.id) || !identifier(&c.kind) || !names.insert(c.id.clone()) {
            return Err(format!(
                "trace contract {i}: invalid identifier or duplicate id"
            ));
        }
        if c.line == 0
            || c.column == 0
            || !matches!(c.static_status.as_str(), "proven" | "unknown")
            || !matches!(c.evidence.as_str(), "runtime" | "finite")
            || !matches!(
                (c.status.as_str(), c.checks),
                ("not_run", 0) | ("passed" | "failed", 1..)
            )
        {
            return Err(format!(
                "trace contract {i}: inconsistent evidence, status or location"
            ));
        }
        out.push(c);
    }
    Ok(out)
}

impl Trace {
    /// Decode a CLI report or a standalone trace object. Valid incomplete
    /// prefixes remain replayable. Malformed logs never produce partial state.
    pub fn decode(report: &Value) -> Result<Self, String> {
        let v = report.get("trace").unwrap_or(report);
        if v["version"].as_u64() != Some(1) {
            return Err("trace: missing or unsupported version".into());
        }
        let run_id = v["run_id"]
            .as_str()
            .filter(|s| !s.trim().is_empty())
            .ok_or("trace: missing run id")?;
        let limit = v["limit"]
            .as_u64()
            .filter(|&n| n <= MAX_EVENTS as u64)
            .ok_or("trace: invalid event limit")?;
        let complete = v["complete"]
            .as_bool()
            .ok_or("trace: missing completion flag")?;
        let truncated = v["truncated"]
            .as_bool()
            .ok_or("trace: missing truncation flag")?;
        let events = array(v, "events", limit as usize)?;
        if truncated && (complete || events.len() as u64 != limit) {
            return Err("trace: inconsistent truncation flags or length".into());
        }
        let mut trace = Self {
            version: 1,
            run_id: run_id.to_owned(),
            events: Vec::with_capacity(events.len()),
            truncated,
            complete,
            limit,
            contracts: contracts(v)?,
            history: History::default(),
        };
        for (seq, raw) in events.iter().enumerate() {
            // Serde would otherwise accept an omitted Option as JSON null.
            if raw.get("before").is_none() {
                return Err(format!("trace event {seq}: missing before"));
            }
            let e = Event::deserialize(raw).map_err(|err| format!("trace event {seq}: {err}"))?;
            if e.seq != seq || e.line == 0 || e.column == 0 || !identifier(&e.object) {
                return Err(format!(
                    "trace event {seq}: invalid sequence, location or object"
                ));
            }
            // Observations describe a named point over time. Its semantic key
            // participates in comparison, but is not a separate storage cell.
            let changes = match e.kind.as_str() {
                "track" => trace
                    .history
                    .tracks
                    .entry(e.object.clone())
                    .or_default()
                    .entry(e.key)
                    .or_default(),
                "observe" => trace
                    .history
                    .observations
                    .entry(e.object.clone())
                    .or_default(),
                _ => return Err(format!("trace event {seq}: unknown kind")),
            };
            if e.before != changes.last().map(|&i| trace.events[i].after) {
                return Err(format!("trace event {seq}: inconsistent before value"));
            }
            changes.push(seq);
            trace.events.push(e);
        }
        Ok(trace)
    }

    /// Restore as of the first 'applied' events. Beyond a cut or interruption,
    /// only the final recorded state can be returned.
    pub fn state_at(&self, applied: usize) -> State {
        if applied == 0 {
            return State::default();
        }
        let value = |changes: &[usize]| {
            let count = changes.partition_point(|&seq| seq < applied);
            count.checked_sub(1).map(|i| self.events[changes[i]].after)
        };
        let mut state = State::default();
        for (object, cells) in &self.history.tracks {
            let live: BTreeMap<_, _> = cells
                .iter()
                .filter_map(|(&key, changes)| value(changes).map(|v| (key, v)))
                .collect();
            if !live.is_empty() {
                state.tracks.insert(object.clone(), live);
            }
        }
        for (name, changes) in &self.history.observations {
            if let Some(v) = value(changes) {
                state.observations.insert(name.clone(), v);
            }
        }
        state
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum MatchKind {
    Equal,
    Different,
    LeftOnly,
    RightOnly,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Row {
    /// Zero-based event numbers in their respective runs.
    pub left: Option<usize>,
    pub right: Option<usize>,
    pub kind: MatchKind,
    /// One-based occurrence of this (object, key) in each run.
    pub occurrence: usize,
    /// Only one side is recorded and the other side ended prematurely.
    pub unavailable: bool,
    /// This point crossed at least one other common observation.
    pub reordered: bool,
}

#[derive(Clone, Debug, Default, PartialEq, Eq)]
pub struct Comparison {
    pub rows: Vec<Row>,
    /// All three positions are indices into rows, not raw event numbers.
    pub first_difference: Option<usize>,
    pub first_unmatched: Option<usize>,
    pub first_value_difference: Option<usize>,
    /// None means no observation evidence, or an inconclusive prefix.
    pub equal: Option<bool>,
    pub unmatched: usize,
    pub differences: usize,
    pub compared: usize,
    pub reordered: usize,
    pub unavailable: usize,
}

impl Comparison {
    fn push(&mut self, row: Row) {
        let index = self.rows.len();
        if row.unavailable {
            self.unavailable += 1;
        } else {
            if row.reordered {
                self.reordered += 1;
            }
            if row.reordered || row.kind != MatchKind::Equal {
                self.first_difference.get_or_insert(index);
            }
            match row.kind {
                MatchKind::LeftOnly | MatchKind::RightOnly => {
                    self.first_unmatched.get_or_insert(index);
                    self.unmatched += 1;
                }
                MatchKind::Different => {
                    self.first_value_difference.get_or_insert(index);
                    self.differences += 1;
                    self.compared += 1;
                }
                MatchKind::Equal => self.compared += 1,
            }
        }
        self.rows.push(row);
    }
}

#[derive(Clone, Copy)]
struct Point<'a> {
    event: &'a Event,
    occurrence: usize,
}

impl<'a> Point<'a> {
    fn id(self) -> (&'a str, i64, usize) {
        (&self.event.object, self.event.key, self.occurrence)
    }

    fn gap(self, left: bool, unavailable: bool) -> Row {
        Row {
            left: left.then_some(self.event.seq),
            right: (!left).then_some(self.event.seq),
            kind: if left {
                MatchKind::LeftOnly
            } else {
                MatchKind::RightOnly
            },
            occurrence: self.occurrence,
            unavailable,
            reordered: false,
        }
    }
}

impl Trace {
    fn points(&self) -> Vec<Point<'_>> {
        let mut counts = BTreeMap::new();
        self.events
            .iter()
            .filter(|e| e.kind == "observe")
            .map(|event| {
                let count = counts.entry((&event.object, event.key)).or_insert(0);
                *count += 1;
                Point {
                    event,
                    occurrence: *count,
                }
            })
            .collect()
    }

    /// Pair every common semantic point once, including a moved point. The
    /// row order follows the left run, with right-only gaps inserted before
    /// the next matched point. Ranks among matched points expose permutations
    /// without treating a single missing event as a cascade of order errors.
    pub fn compare(&self, other: &Trace) -> Comparison {
        let left = self.points();
        let right = other.points();
        let positions: BTreeMap<_, _> =
            right.iter().enumerate().map(|(i, p)| (p.id(), i)).collect();
        let paired: Vec<_> = left
            .iter()
            .map(|p| positions.get(&p.id()).copied())
            .collect();
        drop(positions);
        let mut ranks = vec![None; right.len()];
        for &j in paired.iter().flatten() {
            ranks[j] = Some(0);
        }
        for (rank, slot) in ranks.iter_mut().flatten().enumerate() {
            *slot = rank;
        }

        // A missing observation before another match is a definite gap.
        // Past the final match, different recorded points on both sides
        // still establish a difference, even when both runs were cut short.
        let ltail = paired
            .iter()
            .rposition(Option::is_some)
            .map_or(0, |i| i + 1);
        let rtail = ranks.iter().rposition(Option::is_some).map_or(0, |i| i + 1);
        let overlap = (left.len() - ltail).min(right.len() - rtail);
        let mut result = Comparison {
            rows: Vec::with_capacity(right.len() + paired.iter().filter(|j| j.is_none()).count()),
            ..Comparison::default()
        };
        let mut next = 0;
        let mut rank = 0;
        for (i, &a) in left.iter().enumerate() {
            let Some(j) = paired[i] else {
                result.push(a.gap(true, !other.complete && i >= ltail + overlap));
                continue;
            };
            while next < j {
                if ranks[next].is_none() {
                    result.push(right[next].gap(false, false));
                }
                next += 1;
            }
            // In A B C versus C B A, B keeps its numeric rank but crosses
            // both neighbours. It must not appear as a false rejoin.
            let reordered = ranks[j] != Some(rank) || j < next;
            next = next.max(j + 1);
            let b = right[j];
            result.push(Row {
                left: Some(a.event.seq),
                right: Some(b.event.seq),
                kind: if a.event.after == b.event.after {
                    MatchKind::Equal
                } else {
                    MatchKind::Different
                },
                occurrence: a.occurrence,
                reordered,
                unavailable: false,
            });
            rank += 1;
        }
        for (j, b) in right.iter().enumerate().skip(next) {
            result.push(b.gap(false, !self.complete && j >= rtail + overlap));
        }
        result.equal = if result.first_difference.is_some() {
            Some(false)
        } else if self.complete && other.complete && result.compared != 0 {
            Some(true)
        } else {
            None
        };
        result
    }
}

#[cfg(test)]
#[path = "trace/tests.rs"]
mod tests;
