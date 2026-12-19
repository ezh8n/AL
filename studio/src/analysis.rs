//! Additional ezc reports. The worker validates the version and shape once.
//! A replay accepts bytes from the last recording, never a saved command.
use serde::{Deserialize, Serialize};
use serde_json::Value;
use std::{collections::BTreeSet, io, sync::Arc};

#[derive(Debug, Clone, Copy, Default, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "lowercase")]
pub enum Protocol {
    #[default]
    Cf1167b,
    Sphinx,
}

impl Protocol {
    pub fn name(self) -> &'static str {
        match self {
            Self::Cf1167b => "cf1167b",
            Self::Sphinx => "sphinx",
        }
    }
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(default)]
pub struct Judge {
    pub protocol: Protocol,
    pub seed: u64,
    pub delay_ms: u64,
    pub idle_ms: u64,
    pub hidden: String,
    pub lie: bool,
    pub lie_at: u64,
    pub lie_value: u64,
}

impl Default for Judge {
    fn default() -> Self {
        Self {
            protocol: Protocol::default(),
            seed: 32,
            delay_ms: 0,
            idle_ms: 1_000,
            hidden: String::new(),
            lie: false,
            lie_at: 1,
            lie_value: 0,
        }
    }
}

pub const RECORD_LIMIT: usize = 4 * 1024 * 1024;

#[derive(Debug, Clone)]
pub struct Recording {
    pub data: Arc<[u8]>,
    pub source: String,
    pub verdict: String,
    pub protocol: Protocol,
}

#[derive(Debug, Clone, Deserialize)]
pub struct Metric {
    pub name: String,
    // A null upper means unknown. An absent field is malformed.
    #[serde(deserialize_with = "Deserialize::deserialize")]
    pub upper: Option<u64>,
    #[serde(deserialize_with = "Deserialize::deserialize")]
    pub actual: Option<u64>,
}

#[derive(Debug, Clone, Deserialize)]
pub struct Decision {
    pub name: String,
    pub line: u32,
    pub requested: String,
    pub selected: String,
    pub reason: String,
}

#[derive(Debug, Clone, Deserialize)]
pub struct Profile {
    version: u32,
    pub metrics: Vec<Metric>,
    pub assumptions: Vec<String>,
    #[serde(default)]
    pub dp: Vec<Decision>,
    #[serde(skip)]
    pub static_only: bool,
}

impl Profile {
    pub fn decode(json: &Value, static_only: bool) -> io::Result<Self> {
        let mut p = Self::deserialize(json).map_err(io::Error::other)?;
        let mut names = BTreeSet::new();
        if p.version != 1
            || p.metrics.is_empty()
            || p.dp.iter().any(|d| {
                d.line == 0 || d.name.is_empty() || d.requested.is_empty() || d.selected.is_empty()
            })
            || p.metrics.iter().any(|m| {
                m.name.trim().is_empty()
                    || !names.insert(&m.name)
                    || static_only && m.actual.is_some()
            })
        {
            return Err(io::Error::other("Invalid or unsupported ezc profile"));
        }
        p.static_only = static_only;
        Ok(p)
    }
}

#[derive(Debug, Clone, Deserialize)]
pub struct Message {
    pub turn: u64,
    pub from: String,
    pub text: String,
    pub at_us: u64,
    pub delivery_us: u64,
    pub bytes: Option<u64>,
    pub delivered: Option<bool>,
}

#[derive(Debug, Clone, Deserialize)]
pub struct Process {
    pub status: String,
    pub exit: i32,
    pub wall_us: u64,
    pub peak_bytes: u64,
}

#[derive(Debug, Clone, Deserialize)]
pub struct Interaction {
    version: u32,
    pub protocol: Protocol,
    pub queries: u64,
    pub limit: u64,
    pub reason: String,
    pub turn: u64,
    pub expected: String,
    pub actual: String,
    pub messages: Vec<Message>,
    #[serde(default)]
    pub truncated: bool,
    pub hidden: Option<Vec<i64>>,
    pub seed: Option<u64>,
    pub delay_ms: Option<u64>,
    pub lie_at: Option<u64>,
    pub lie_value: Option<u64>,
    pub solution: Option<Process>,
    pub judge: Option<Process>,
    #[serde(skip)]
    pub replay: bool,
}

impl Interaction {
    pub fn decode(json: &Value, protocol: Protocol, replay: bool) -> io::Result<Self> {
        let mut report = Self::deserialize(json).map_err(io::Error::other)?;
        if report.version != 1
            || report.protocol != protocol
            || report
                .messages
                .iter()
                .any(|m| !matches!(m.from.as_str(), "solution" | "judge"))
        {
            return Err(io::Error::other("Invalid or unsupported ezc interaction"));
        }
        report.replay = replay;
        Ok(report)
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use serde_json::json;

    #[test]
    fn profile_retains_the_compilers_dp_choice_and_explanation() {
        let mut report = json!({
            "version":1, "assumptions":[],
            "metrics":[{"name":"iterations","upper":null,"actual":null}]
        });
        assert!(Profile::decode(&report, true).unwrap().dp.is_empty());
        report["dp"] = json!([{"name":"d","line":3,"requested":"tails",
                               "selected":"reference","reason":"strategy does not match recurrence"}]);
        let profile = Profile::decode(&report, true).unwrap();
        let d = &profile.dp[0];
        assert_eq!(d.requested, "tails");
        assert_eq!(d.selected, "reference");
        assert_eq!(d.reason, "strategy does not match recurrence");
        report["dp"][0]["line"] = json!(0);
        assert!(Profile::decode(&report, true).is_err());
    }

    #[test]
    fn distinguishes_zero_unknown_and_unmeasured() {
        let mut j = json!({
            "version":1, "assumptions":["test upper"],
            "metrics":[{"name":"iterations","upper":null,"actual":0},
                       {"name":"array_cells","upper":0,"actual":null}]
        });
        let p = Profile::decode(&j, false).unwrap();
        assert_eq!((p.metrics[0].upper, p.metrics[0].actual), (None, Some(0)));
        assert_eq!((p.metrics[1].upper, p.metrics[1].actual), (Some(0), None));
        assert!(Profile::decode(&j, true).is_err());
        j["metrics"][0]["actual"] = Value::Null;
        assert!(Profile::decode(&j, true).unwrap().static_only);
        j["metrics"][0].as_object_mut().unwrap().remove("upper");
        assert!(Profile::decode(&j, false).is_err());
        j["metrics"][0]["upper"] = json!(u64::MAX);
        assert_eq!(
            Profile::decode(&j, false).unwrap().metrics[0].upper,
            Some(u64::MAX)
        );
        j["metrics"][0]["name"] = json!("array_cells");
        assert!(Profile::decode(&j, false).is_err());
    }

    #[test]
    fn retains_first_divergence_and_exact_dialogue() {
        let mut j = json!({
            "version":1, "protocol":"cf1167b", "queries":1, "limit":4,
            "turn":2, "expected":"? 2 3\n", "actual":"? 3 4\n", "reason":"first difference",
            "messages":[
                {"turn":1,"from":"solution","text":"? 1 2\r\n","at_us":1,"delivery_us":4},
                {"turn":1,"from":"judge","text":"32\n","at_us":8,"delivery_us":9}
            ],
            "extra":"future data"
        });
        let r = Interaction::decode(&j, Protocol::Cf1167b, true).unwrap();
        assert!(r.replay);
        assert_eq!(r.turn, 2);
        assert_eq!(r.expected, "? 2 3\n");
        assert_eq!(r.actual, "? 3 4\n");
        assert_eq!(r.messages[0].text, "? 1 2\r\n");
        assert_eq!(r.messages[1].from, "judge");
        assert_eq!(r.messages[1].delivery_us, 9);
        assert!(Interaction::decode(&j, Protocol::Sphinx, true).is_err());
        j["version"] = json!(2);
        assert!(Interaction::decode(&j, Protocol::Cf1167b, true).is_err());
        j["version"] = json!(1);
        j["messages"][1]["from"] = json!("invalid");
        assert!(Interaction::decode(&j, Protocol::Cf1167b, true).is_err());
    }
}
