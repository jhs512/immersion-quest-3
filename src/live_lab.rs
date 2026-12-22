//! Only locally compiled lessons can select a checker. No shell command comes from JSON.
use crate::{
    lesson_runner,
    repository_course::{Task, TaskLanguage},
    runner::{TestCaseResult, TestReport},
};
use std::{fs, path::PathBuf};
include!("live_assets.rs");

fn target(
    task: &Task,
    user: u64,
) -> Result<(&'static str, &'static str, &'static str, PathBuf), String> {
    let (_, family, key, step) = STEPS
        .iter()
        .find(|v| v.0 == task.id && task.language == TaskLanguage::Live)
        .ok_or("MQ에 포함되지 않은 실습이에요.")?;
    let base = crate::data_dir()?.join("labs-v3").join(user.to_string());
    fs::create_dir_all(&base).map_err(|e| e.to_string())?;
    Ok((family, key, step, base.join(key)))
}

pub fn directory(task: &Task, user: u64) -> Result<PathBuf, String> {
    Ok(target(task, user)?.3)
}

pub fn open(task: &Task, user: u64, terminal: bool) -> Result<(), String> {
    let path = directory(task, user)?;
    if !path.is_dir() || path.is_symlink() {
        return Err("먼저 실습 폴더를 준비하세요.".into());
    }
    #[cfg(windows)]
    let mut cmd = {
        let root =
            PathBuf::from(std::env::var_os("SystemRoot").ok_or("Windows 경로를 확인하세요.")?);
        if terminal {
            use std::os::windows::process::CommandExt;
            let mut cmd = std::process::Command::new(
                root.join(r"System32\WindowsPowerShell\v1.0\powershell.exe"),
            );
            cmd.args(["-NoLogo", "-NoProfile", "-NoExit"])
                .creation_flags(0x10);
            cmd
        } else {
            let mut cmd = std::process::Command::new(root.join("explorer.exe"));
            cmd.arg(&path);
            cmd
        }
    };
    #[cfg(not(windows))]
    let mut cmd = {
        let mut cmd = std::process::Command::new(if cfg!(target_os = "macos") {
            "/usr/bin/open"
        } else if terminal {
            "x-terminal-emulator"
        } else {
            "xdg-open"
        });
        if cfg!(target_os = "macos") && terminal {
            cmd.args(["-a", "Terminal"]);
        }
        if cfg!(target_os = "macos") || !terminal {
            cmd.arg(&path);
        }
        cmd
    };
    let mut child = cmd.current_dir(path).spawn().map_err(|e| e.to_string())?;
    std::thread::spawn(move || {
        let _ = child.wait();
    });
    Ok(())
}

pub async fn inspect(task: &Task, user: u64, prepare: bool) -> Result<TestReport, String> {
    let (family, key, step, path) = target(task, user)?;
    let tmp = tempfile::tempdir().map_err(|e| e.to_string())?;
    for &(name, bytes) in FILES {
        let file = tmp.path().join(name);
        fs::create_dir_all(file.parent().unwrap())
            .and_then(|_| fs::write(file, bytes))
            .map_err(|e| e.to_string())?;
    }
    let mut command = lesson_runner::command(if cfg!(windows) {
        "python.exe"
    } else {
        "python3"
    });
    #[cfg(target_os = "macos")]
    {
        let path = format!(
            "/opt/homebrew/bin:/usr/local/bin:{}",
            std::env::var("PATH").unwrap_or_default()
        );
        command.env("PATH", path);
    }
    command
        .args([
            "-I",
            "-X",
            "utf8",
            "live/run.py",
            family,
            key,
            step,
            if prepare { "prepare" } else { "check" },
        ])
        .arg(path);
    let result = lesson_runner::process(command, tmp.path(), "", 900).await?;
    let passed = result.success && !prepare && !result.stdout.trim().is_empty();
    let case = TestCaseResult {
        input: task.title.clone(),
        expected: "실제 환경에서 확인".into(),
        stdout: result.stdout,
        stderr: result.stderr,
        passed,
        state: result.state,
    };
    Ok(TestReport {
        passed,
        cases: vec![case],
    })
}

pub fn registered(key: &str) -> bool {
    STEPS.iter().any(|s| s.2 == key)
}
pub fn known_step(id: &str) -> bool {
    STEPS.iter().any(|s| s.0 == id)
}
