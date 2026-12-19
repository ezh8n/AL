//! Prepare the comparison on the same worker that owns the source snapshot.
//! Only the currently displayed states are retained by the player.
use crate::{
    runner::{self, Action, Job, Report},
    trace::{Comparison, Event, MatchKind, State, Trace},
};
use std::{
    io,
    path::PathBuf,
    sync::{
        atomic::{AtomicBool, Ordering},
        Arc,
    },
};

#[derive(Debug, Clone)]
pub enum Reference {
    File(PathBuf),
    Pinned(Arc<Capture>),
}

#[derive(Debug)]
pub struct Capture {
    pub file: String,
    pub trace: Trace,
    pub verdict: String,
    pub input: String,
    stdout: String,
    stderr: String,
}

impl Capture {
    fn summary(&self) -> serde_json::Value {
        serde_json::json!({
            "file": self.file, "verdict": self.verdict, "version": self.trace.version,
            "run_id": self.trace.run_id, "events": self.trace.events.len(),
            "limit": self.trace.limit, "complete": self.trace.complete,
            "truncated": self.trace.truncated, "contracts": self.trace.contracts.len()
        })
    }
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Mode {
    Observations,
    Left,
    Right,
}

#[derive(Debug, Clone)]
pub struct Session {
    pub left: Arc<Capture>,
    pub right: Option<Arc<Capture>>,
    pub pinned: bool,
    pub comparison: Option<Comparison>,
    pub rejoin: Option<usize>,
    positions: Vec<[usize; 2]>,
    pub mode: Mode,
    pub cursor: usize,
    pub applied: [usize; 2],
    pub states: [Option<State>; 2],
}

// An observation's key aligns runs, but the state stores its latest value by
// name. Only track keys identify independent cells. Trace::decode checked
// every before-value, so undoing a first write removes its cell entirely.
fn set_value(state: &mut State, event: &Event, value: Option<i64>) {
    if event.kind == "observe" {
        if let Some(value) = value {
            state.observations.insert(event.object.clone(), value);
        } else {
            state.observations.remove(&event.object);
        }
    } else if let Some(value) = value {
        state
            .tracks
            .entry(event.object.clone())
            .or_default()
            .insert(event.key, value);
    } else if let Some(cells) = state.tracks.get_mut(&event.object) {
        cells.remove(&event.key);
        if cells.is_empty() {
            state.tracks.remove(&event.object);
        }
    }
}

fn move_state(state: &mut State, trace: &Trace, from: usize, to: usize) {
    const MAX_STEPS: usize = 256;
    if from.abs_diff(to) > MAX_STEPS {
        *state = trace.state_at(to);
    } else if from < to {
        for event in &trace.events[from..to] {
            set_value(state, event, Some(event.after));
        }
    } else {
        for event in trace.events[to..from].iter().rev() {
            set_value(state, event, event.before);
        }
    }
}

impl Session {
    pub fn new(left: Arc<Capture>, right: Option<Arc<Capture>>, pinned: bool) -> Self {
        let comparison = right.as_ref().map(|r| left.trace.compare(&r.trace));
        let mut positions = vec![[0, 0]];
        let mut rejoin = None;
        if let Some(c) = &comparison {
            let mut last = [0, 0];
            for (i, row) in c.rows.iter().enumerate() {
                // A missing peer has no new state. Hold its last known position,
                // including when seeking backwards from the end of the trace.
                if let Some(n) = row.left {
                    last[0] = n + 1;
                }
                if let Some(n) = row.right {
                    last[1] = n + 1;
                }
                positions.push(last);
                if rejoin.is_none()
                    && c.first_difference.is_some_and(|first| i > first)
                    && row.kind == MatchKind::Equal
                    && !row.reordered
                    && !row.unavailable
                {
                    rejoin = Some(i);
                }
            }
        }
        let mode = if positions.len() > 1 {
            Mode::Observations
        } else {
            Mode::Left
        };
        let states = [
            Some(left.trace.state_at(0)),
            right.as_ref().map(|r| r.trace.state_at(0)),
        ];
        let mut session = Self {
            left,
            right,
            pinned,
            comparison,
            rejoin,
            positions,
            mode,
            cursor: 0,
            applied: [0, 0],
            states,
        };
        session.seek(1);
        session
    }

    pub fn end(&self) -> usize {
        match self.mode {
            Mode::Observations => self.positions.len() - 1,
            Mode::Left => self.left.trace.events.len(),
            Mode::Right => self.right.as_ref().map_or(0, |r| r.trace.events.len()),
        }
    }

    pub fn seek(&mut self, cursor: usize) {
        self.cursor = cursor.min(self.end());
        let mut next = self.applied;
        match self.mode {
            Mode::Observations => next = self.positions[self.cursor],
            Mode::Left => next[0] = self.cursor,
            Mode::Right => next[1] = self.cursor,
        }
        for (side, run) in std::iter::once(&self.left)
            .chain(self.right.iter())
            .enumerate()
        {
            if let Some(state) = &mut self.states[side] {
                move_state(state, &run.trace, self.applied[side], next[side]);
            }
        }
        self.applied = next;
    }

    pub fn select_mode(&mut self, mode: Mode) {
        if self.mode == mode {
            return;
        }
        let index = match mode {
            Mode::Left => self.applied[0],
            Mode::Right => self.applied[1],
            Mode::Observations => {
                let side = usize::from(self.mode == Mode::Right);
                // Common observation order can differ. Find the nearest event
                // in this run, rather than assuming both columns are sorted.
                self.positions
                    .iter()
                    .enumerate()
                    .filter(|(_, p)| p[side] >= self.applied[side])
                    .min_by_key(|(_, p)| p[side])
                    .map_or(self.positions.len() - 1, |(i, _)| i)
            }
        };
        self.mode = mode;
        self.seek(index);
    }

    pub fn observation(&mut self, index: usize) {
        self.mode = Mode::Observations;
        self.seek(index + 1);
    }

    pub fn first_difference(&mut self) {
        if let Some(i) = self.comparison.as_ref().and_then(|c| c.first_difference) {
            self.observation(i);
        }
    }
}

// Ordinary compile and execution errors still use the CLI's report. A failed
// contract may provide a complete, useful trace prefix even with an RE verdict.
fn run(job: Job, cancel: &Arc<AtomicBool>) -> io::Result<Result<Arc<Capture>, Report>> {
    let file = job.source.to_string_lossy().into_owned();
    let input = job.input.clone();
    let mut report = runner::execute(job, Action::Trace, cancel.clone())?;
    if report.json["trace"].is_null() && report.verdict != "OK" {
        report.status = format!("{} · {file}", report.status);
        return Ok(Err(report));
    }
    let trace = Trace::decode(&report.json["trace"])
        .map_err(|error| io::Error::other(format!("{file} · {error}")))?;
    Ok(Ok(Arc::new(Capture {
        file,
        input,
        trace,
        stdout: report.stdout,
        stderr: report.stderr,
        verdict: report.verdict,
    })))
}

pub fn capture(mut job: Job, cancel: Arc<AtomicBool>) -> io::Result<Report> {
    let peer = job.reference.take();
    if let Some(Reference::Pinned(old)) = &peer {
        if old.input != job.input {
            return Err(io::Error::other(
                "Select the pinned sample input or unpin the reference",
            ));
        }
    }
    let left = match run(job.clone(), &cancel)? {
        Ok(trace) => trace,
        Err(report) => return Ok(report),
    };
    if cancel.load(Ordering::Acquire) {
        return Err(io::Error::new(io::ErrorKind::Interrupted, "Cancelled"));
    }
    let pinned = matches!(&peer, Some(Reference::Pinned(_)));
    let right = match peer {
        None => None,
        Some(Reference::Pinned(old)) => Some(old),
        Some(Reference::File(file)) => {
            job.source = file;
            match run(job, &cancel)? {
                Ok(trace) => Some(trace),
                Err(report) => return Ok(report),
            }
        }
    };
    let mut result = Report {
        verdict: "OK".into(),
        ..Default::default()
    };
    let mut runs = Vec::new();
    for (side, item) in ["A", "B"]
        .into_iter()
        .zip(std::iter::once(&left).chain(right.iter()))
    {
        if result.verdict == "OK" && item.verdict != "OK" {
            result.verdict.clone_from(&item.verdict);
        }
        runs.push(item.summary());
        if !item.stdout.is_empty() {
            result.stdout += &format!(
                "{side}  {}  ·  {}\n{}\n",
                item.file, item.verdict, item.stdout
            );
        }
        if !item.stderr.is_empty() {
            result.stderr += &format!("{side}  {}\n{}\n", item.file, item.stderr);
        }
    }
    let session = Session::new(left, right, pinned);
    let comparison = match session.comparison.as_ref().map(|c| c.equal) {
        Some(Some(true)) => "observations match",
        Some(Some(false)) => "observations differ",
        Some(None) => "comparison inconclusive",
        None if session.left.trace.truncated => "truncated recording",
        None => "single run",
    };
    result.status = format!("Trace  ·  {}  ·  {comparison}", result.verdict);
    result.json = serde_json::json!({"verdict": result.verdict, "runs": runs, "pinned": pinned});
    if let Some(c) = &session.comparison {
        result.json["comparison"] = serde_json::json!({
            "compared": c.compared, "equal": c.equal, "differences": c.differences,
            "unmatched": c.unmatched, "unavailable": c.unavailable, "reordered": c.reordered,
            "first_difference": c.first_difference, "first_value_difference":c.first_value_difference,
            "first_unmatched": c.first_unmatched
        });
    }
    result.timeline = Some(Box::new(session));
    Ok(result)
}

#[cfg(test)]
mod tests {
    use super::*;
    use serde_json::json;

    fn fixture(points: &[(i64, i64)], truncated: bool) -> Arc<Capture> {
        let mut events = vec![];
        let mut last = None;
        let mut cells = std::collections::BTreeMap::new();
        for &(key, value) in points {
            let cell = cells.insert(key, value);
            for kind in ["track", "observe"] {
                events.push(json!({
                    "kind":kind, "seq":events.len(), "line": 2, "column": 1,
                    "object":if kind == "track" { "a" } else { "best" },
                    "key":key, "after":value, "before":if kind == "track" {cell} else {last}
                }));
            }
            last = Some(value);
        }
        let trace = Trace::decode(&json!({
            "version":1,"run_id":"test","complete":!truncated,"truncated":truncated,
            "limit":events.len(),"events":events,"contracts":[]
        }))
        .unwrap();
        Arc::new(Capture {
            file: "a.ez".into(),
            input: "1".into(),
            verdict: "OK".into(),
            stdout: String::new(),
            stderr: String::new(),
            trace,
        })
    }

    #[test]
    fn incremental_replay_matches_indexed_state_on_overwrites_and_jumps() {
        // Revisit sparse track cells while the observation's key keeps
        // changing. The two namespaces have different undo semantics.
        let points: Vec<_> = (0i64..600)
            .map(|i| ((i % 43 - 21) * 1_000_000_000, 2 * i - 99))
            .collect();
        let run = fixture(&points, false);
        let mut session = Session::new(run.clone(), None, false);
        let end = run.trace.events.len();
        let mut check = |position: usize| {
            session.seek(position);
            assert_eq!(session.applied, [position, 0]);
            assert_eq!(
                session.states[0].as_ref().unwrap(),
                &run.trace.state_at(position),
                "after {position} events"
            );
        };
        for i in (0..=end).chain((0..=end).rev()) {
            check(i);
        }
        for i in [256, 0, 257, 0, end, end - 256, end - 513, 1, 0] {
            check(i);
        }
        let mut seed = 42u32;
        for _ in 0..128 {
            seed = seed.wrapping_mul(1664525).wrapping_add(1013904223);
            let pos = seed as usize % end;
            check(pos);
            check(pos + 1);
            check(pos);
        }
    }

    #[test]
    fn seek_backwards_holds_a_missing_peer_and_restores_values() {
        let left = fixture(&[(0, 1), (1, 3), (2, 8), (3, 4)], false);
        let right = fixture(&[(0, 1), (1, 9), (3, 4)], false);
        let mut session = Session::new(left, Some(right), false);
        session.first_difference();
        assert_eq!(session.applied, [4, 4]);
        assert_eq!(session.states[0].as_ref().unwrap().tracks["a"][&1], 3);
        assert_eq!(session.states[1].as_ref().unwrap().tracks["a"][&1], 9);
        assert_eq!(session.rejoin, Some(3));
        session.observation(session.rejoin.unwrap());
        assert_eq!(session.applied, [8, 6]);
        session.seek(3);
        assert_eq!(session.applied, [6, 4]);
        assert_eq!(session.states[1].as_ref().unwrap().observations["best"], 9);
        session.seek(0);
        assert!(session
            .states
            .iter()
            .flatten()
            .all(|state| state == &State::default()));
    }

    #[test]
    fn moving_to_an_event_and_back_respects_reordered_observations() {
        let left = fixture(&[(0, 4), (1, 2)], false);
        let right = fixture(&[(1, 2), (0, 4)], false);
        let mut session = Session::new(left, Some(right), false);
        session.select_mode(Mode::Right);
        session.seek(2);
        session.select_mode(Mode::Observations);
        assert_eq!(session.applied, [4, 2]);
        assert_eq!(session.cursor, 2);
    }

    #[test]
    fn truncated_pinned_baseline_is_inconclusive_and_requires_the_same_input() {
        let baseline = fixture(&[(0, 4)], true);
        let left = fixture(&[(0, 4), (1, 2)], false);
        let session = Session::new(left, Some(baseline.clone()), true);
        let result = session.comparison.unwrap();
        assert_eq!(
            (result.first_difference, result.unavailable, result.equal),
            (None, 1, None)
        );
        let job = Job {
            reference: Some(Reference::Pinned(baseline)),
            input: "2".into(),
            ..Job::default()
        };
        let error = capture(job, Arc::default()).unwrap_err();
        assert!(error.to_string().contains("pinned sample"));
    }
}
