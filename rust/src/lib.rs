#![forbid(unsafe_code)]

use std::collections::HashMap;

pub const VERSION: &str = env!("CARGO_PKG_VERSION");

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct TaskInput {
    pub id: String,
    pub writes: Vec<String>,
    pub reads: Vec<String>,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct PartitionOutput {
    pub stages: Vec<Vec<String>>,
    pub conflicts: Vec<String>,
    pub max_concurrency: usize,
}

fn intern_path(
    path: &str,
    path_to_id: &mut HashMap<String, usize>,
    last_writer: &mut Vec<isize>,
    last_reader: &mut Vec<isize>,
) -> usize {
    if let Some(&id) = path_to_id.get(path) {
        id
    } else {
        let id = path_to_id.len();
        path_to_id.insert(path.to_string(), id);
        last_writer.push(-1);
        last_reader.push(-1);
        id
    }
}

/// O(sum(|R_i| + |W_i|)) path-interned earliest-wave Bernstein scheduler.
pub fn partition_bernstein(tasks: &[TaskInput]) -> PartitionOutput {
    let mut path_to_id: HashMap<String, usize> = HashMap::new();
    let mut last_writer: Vec<isize> = Vec::new();
    let mut last_reader: Vec<isize> = Vec::new();

    let mut waves: Vec<Vec<String>> = Vec::new();
    let mut conflicts: Vec<String> = Vec::new();

    for task in tasks {
        if task.id.is_empty() {
            continue;
        }
        let mut read_ids = Vec::with_capacity(task.reads.len());
        for r in &task.reads {
            read_ids.push(intern_path(r, &mut path_to_id, &mut last_writer, &mut last_reader));
        }
        let mut write_ids = Vec::with_capacity(task.writes.len());
        for w in &task.writes {
            write_ids.push(intern_path(w, &mut path_to_id, &mut last_writer, &mut last_reader));
        }

        let mut wave: isize = 0;
        for &rid in &read_ids {
            let req = last_writer[rid] + 1;
            if req > wave {
                wave = req;
            }
        }
        for &wid in &write_ids {
            let req = last_writer[wid].max(last_reader[wid]) + 1;
            if req > wave {
                wave = req;
            }
        }

        let wave_idx = wave as usize;
        if wave_idx > 0 {
            conflicts.push(format!(
                "Task '{}' deferred to stage {} due to Bernstein conflict",
                task.id,
                wave_idx + 1
            ));
        }

        while waves.len() <= wave_idx {
            waves.push(Vec::new());
        }
        waves[wave_idx].push(task.id.clone());

        for &rid in &read_ids {
            if wave > last_reader[rid] {
                last_reader[rid] = wave;
            }
        }
        for &wid in &write_ids {
            if wave > last_writer[wid] {
                last_writer[wid] = wave;
            }
        }
    }

    let max_concurrency = waves.iter().map(|w| w.len()).max().unwrap_or(0);
    PartitionOutput {
        stages: waves,
        conflicts,
        max_concurrency,
    }
}

fn json_escape(s: &str) -> String {
    let mut out = String::with_capacity(s.len() + 2);
    out.push('"');
    for ch in s.chars() {
        match ch {
            '"' => out.push_str("\\\""),
            '\\' => out.push_str("\\\\"),
            '\n' => out.push_str("\\n"),
            '\r' => out.push_str("\\r"),
            '\t' => out.push_str("\\t"),
            c if (c as u32) < 0x20 => out.push_str(&format!("\\u{:04x}", c as u32)),
            c => out.push(c),
        }
    }
    out.push('"');
    out
}

/// Protocol:
/// - `PING` -> `{"ok":true,"version":"..."}`
/// - `PARTITION\n<id>\t<w1,w2>\t<r1,r2>\n...` -> `{"ok":true,"stages":[[...]],"conflicts":[...],"max_concurrency":N}`
pub fn handle_worker_request(payload: &str) -> String {
    if payload == "PING" {
        return format!("{{\"ok\":true,\"version\":{}}}", json_escape(VERSION));
    }
    if let Some(rest) = payload.strip_prefix("PARTITION\n") {
        let mut tasks = Vec::new();
        for line in rest.lines() {
            if line.is_empty() {
                continue;
            }
            let mut parts = line.splitn(3, '\t');
            let id = parts.next().unwrap_or("").to_string();
            let w_str = parts.next().unwrap_or("");
            let r_str = parts.next().unwrap_or("");
            let writes: Vec<String> = w_str
                .split(',')
                .filter(|s| !s.is_empty())
                .map(|s| s.to_string())
                .collect();
            let reads: Vec<String> = r_str
                .split(',')
                .filter(|s| !s.is_empty())
                .map(|s| s.to_string())
                .collect();
            tasks.push(TaskInput { id, writes, reads });
        }
        let out = partition_bernstein(&tasks);
        let stages_json: Vec<String> = out
            .stages
            .iter()
            .map(|w| {
                let ids: Vec<String> = w.iter().map(|id| json_escape(id)).collect();
                format!("[{}]", ids.join(","))
            })
            .collect();
        let conflicts_json: Vec<String> = out.conflicts.iter().map(|c| json_escape(c)).collect();
        return format!(
            "{{\"ok\":true,\"stages\":[{}],\"conflicts\":[{}],\"max_concurrency\":{}}}",
            stages_json.join(","),
            conflicts_json.join(","),
            out.max_concurrency
        );
    }
    "{\"ok\":false,\"error\":\"unknown command\"}".to_string()
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_symmetric_bernstein_read_write_conflict() {
        let tasks = vec![
            TaskInput {
                id: "t1".into(),
                writes: vec!["a.py".into()],
                reads: vec![],
            },
            TaskInput {
                id: "t2".into(),
                writes: vec![],
                reads: vec!["a.py".into()],
            },
            TaskInput {
                id: "t3".into(),
                writes: vec!["a.py".into()],
                reads: vec![],
            },
        ];
        let out = partition_bernstein(&tasks);
        assert_eq!(out.stages, vec![vec!["t1"], vec!["t2"], vec!["t3"]]);
        assert_eq!(out.max_concurrency, 1);
    }

    #[test]
    fn test_concurrent_readers_share_wave() {
        let tasks = vec![
            TaskInput {
                id: "r1".into(),
                writes: vec![],
                reads: vec!["cfg.json".into()],
            },
            TaskInput {
                id: "r2".into(),
                writes: vec![],
                reads: vec!["cfg.json".into()],
            },
            TaskInput {
                id: "w1".into(),
                writes: vec!["cfg.json".into()],
                reads: vec![],
            },
        ];
        let out = partition_bernstein(&tasks);
        assert_eq!(out.stages, vec![vec!["r1", "r2"], vec!["w1"]]);
        assert_eq!(out.max_concurrency, 2);
    }

    #[test]
    fn test_disjoint_tasks_parallel() {
        let tasks = vec![
            TaskInput {
                id: "a".into(),
                writes: vec!["f1".into()],
                reads: vec![],
            },
            TaskInput {
                id: "b".into(),
                writes: vec!["f2".into()],
                reads: vec![],
            },
        ];
        let out = partition_bernstein(&tasks);
        assert_eq!(out.stages, vec![vec!["a", "b"]]);
        assert!(out.conflicts.is_empty());
    }

    #[test]
    fn test_worker_protocol_roundtrip() {
        let ping = handle_worker_request("PING");
        assert!(ping.contains("\"ok\":true"));
        let part = handle_worker_request("PARTITION\nt1\ta.py\t\nt2\t\ta.py\n");
        assert!(part.contains("\"stages\":[[\"t1\"],[\"t2\"]]"));
    }
}
