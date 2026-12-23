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

pub fn tool_path() -> String {
    let mut paths: Vec<_> = std::env::split_paths(&std::env::var_os("PATH").unwrap_or_default())
        .filter(|p| p.is_absolute())
        .collect();
    if cfg!(target_os = "macos") {
        for dir in [
            "/opt/homebrew/bin",
            "/usr/local/bin",
            "/Applications/Docker.app/Contents/Resources/bin",
            "/Library/Frameworks/Python.framework/Versions/Current/bin",
        ] {
            paths.push(dir.into());
        }
    }
    if cfg!(windows) {
        if let Some(p) = std::env::var_os("ProgramFiles") {
            paths.push(PathBuf::from(p).join(r"Docker\Docker\resources\bin"));
        }
        if let Some(p) = std::env::var_os("LOCALAPPDATA") {
            let root = PathBuf::from(p);
            paths.push(root.join("Microsoft/WinGet/Links"));
            for n in (310..=315).rev() {
                let d = root.join(format!("Programs/Python/Python{n}"));
                if d.is_dir() {
                    paths.insert(0, d);
                }
            }
        }
    }
    if let Ok(d) = crate::data_dir() {
        paths.insert(0, d.join("tools/kind-0.33"));
        paths.push(d.join("tools/maven/apache-maven-3.9.11/bin"));
    }
    std::env::join_paths(paths)
        .unwrap_or_default()
        .to_string_lossy()
        .into_owned()
}

pub async fn inspect(task: &Task, user: u64, prepare: bool, observation: Option<PathBuf>) -> Result<TestReport, String> {
    let (family, key, step, path) = target(task, user)?;
    let tmp = tempfile::tempdir().map_err(|e| e.to_string())?;
    for &(name, bytes) in FILES {
        let file = tmp.path().join(name);
        fs::create_dir_all(file.parent().unwrap())
            .and_then(|_| fs::write(file, bytes))
            .map_err(|e| e.to_string())?;
    }
    let python = tokio::task::spawn_blocking(move || runtime(key, prepare))
        .await
        .map_err(|e| e.to_string())??;
    let search = tool_path();
    let mut command = lesson_runner::command(python);
    command.env_remove("MQ_OBSERVATION");
    if let Some(path)=observation{command.env("MQ_OBSERVATION",path);}
    command
        .env("PATH", search)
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
    if (!result.success && prepare) || result.stderr.contains("환경 준비 필요") {
        return Err(format!(
            "환경 준비 필요 · {} {}",
            result.stderr, result.stdout
        ));
    }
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

#[cfg(not(target_os = "android"))]
fn provision(tool: &str) -> Result<PathBuf, String> {
    use sha2::{Digest, Sha256};
    let mac = cfg!(all(target_os = "macos", target_arch = "aarch64"));
    if !mac && !cfg!(all(windows, target_arch = "x86_64")) {
        return Err("Python 3.10 이상과 kind를 설치하고 다시 준비하세요.".into());
    }
    let kind = tool == "kind";
    let (file, url, expected) = if tool == "maven" {
        (if mac{"apache-maven-3.9.11/bin/mvn"}else{"apache-maven-3.9.11/bin/mvn.cmd"},"https://repo.maven.apache.org/maven2/org/apache/maven/apache-maven/3.9.11/apache-maven-3.9.11-bin.tar.gz","bcfe4fe305c962ace56ac7b5fc7a08b87d5abd8b7e89027ab251069faebee516b0ded8961445d6d91ec1985dfe30f8153268843c89aa392733d1a3ec956c9978")
    } else {
        match (kind,mac){
        (true,false)=>("kind.exe","https://github.com/kubernetes-sigs/kind/releases/download/v0.33.0/kind-windows-amd64","4b22adaa135368c5a465d56bbd8e520cbea87272a06ca00b6078e7b81515c9fc"),
        (true,true)=>("kind","https://github.com/kubernetes-sigs/kind/releases/download/v0.33.0/kind-darwin-arm64","0c8c7dbe5e23594a198b786c4bc13dacc101fa6196b0cb0b23a1ca44e61f4b4f"),
        (false,false)=>("python/python.exe","https://github.com/astral-sh/python-build-standalone/releases/download/20261215/cpython-3.13.18%2B20261215-x86_64-pc-windows-msvc-install_only_stripped.tar.gz","8eeb270d51cc9cd544cb6c314719f170b251859b61016ec7915494d016ef5932"),
        (false,true)=>("python/bin/python3","https://github.com/astral-sh/python-build-standalone/releases/download/20261215/cpython-3.13.18%2B20261215-aarch64-apple-darwin-install_only_stripped.tar.gz","d48c41b0e03bb060c3a87e18b00e4b1947671fb0286fa6c9066e1637f40c82c8")
    }
    };
    let base = crate::data_dir()?.join("tools");
    let dest = base.join(if tool == "maven" {
        "maven"
    } else if kind {
        "kind-0.33"
    } else {
        "cpython-3.13.18"
    });
    let result = dest.join(file);
    if result.is_file() {
        return Ok(result);
    }
    fs::create_dir_all(&base).map_err(|e| e.to_string())?;
    let tmp = tempfile::tempdir_in(&base).map_err(|e| e.to_string())?;
    let agent: ureq::Agent = ureq::Agent::config_builder()
        .tls_config(
            ureq::tls::TlsConfig::builder()
                .provider(ureq::tls::TlsProvider::NativeTls)
                .build(),
        )
        .timeout_global(Some(std::time::Duration::from_secs(240)))
        .build()
        .into();
    let bytes = agent
        .get(url)
        .call()
        .map_err(|e| format!("{file} 다운로드 실패 · 네트워크를 확인하고 다시 준비하세요. {e}"))?
        .body_mut()
        .with_config()
        .limit(100_000_000)
        .read_to_vec()
        .map_err(|e| e.to_string())?;
    let got = if tool == "maven" {
        format!("{:x}", sha2::Sha512::digest(&bytes))
    } else {
        format!("{:x}", Sha256::digest(&bytes))
    };
    if got != expected {
        return Err("도구의 해시가 다릅니다. 설치를 중단했어요.".into());
    }
    if kind {
        let path = tmp.path().join(file);
        fs::write(&path, bytes).map_err(|e| e.to_string())?;
        #[cfg(unix)]
        {
            use std::os::unix::fs::PermissionsExt;
            fs::set_permissions(path, fs::Permissions::from_mode(0o755))
                .map_err(|e| e.to_string())?;
        }
    } else {
        let archive = tmp.path().join("runtime.tar.gz");
        fs::write(&archive, bytes).map_err(|e| e.to_string())?;
        #[cfg(windows)]
        let mut tar = {
            use std::os::windows::process::CommandExt;
            let mut c = std::process::Command::new(
                PathBuf::from(std::env::var_os("SystemRoot").ok_or("Windows 경로 오류")?)
                    .join("System32/tar.exe"),
            );
            c.creation_flags(0x08000000);
            c
        };
        #[cfg(not(windows))]
        let mut tar = std::process::Command::new("/usr/bin/tar");
        if !tar
            .current_dir(tmp.path())
            .args(["-xzf", "runtime.tar.gz"])
            .status()
            .map_err(|e| e.to_string())?
            .success()
        {
            return Err("Python 압축을 풀 수 없어요. 여유 공간을 확인하세요.".into());
        }
        fs::remove_file(archive).map_err(|e| e.to_string())?;
    }
    if !tmp.path().join(file).is_file() {
        return Err("도구 파일이 없어요.".into());
    }
    if let Err(e) = fs::rename(tmp.path(), dest) {
        if !result.is_file() {
            return Err(e.to_string());
        }
    }
    Ok(result)
}
#[cfg(target_os = "android")]
fn runtime(_: &str, _: bool) -> Result<PathBuf, String> {
    Err("데스크톱에서 실습하세요.".into())
}
#[cfg(not(target_os = "android"))]
pub(crate) fn runtime(family: &str, prepare: bool) -> Result<PathBuf, String> {
    let find = |name: &str| {
        std::env::split_paths(&tool_path())
            .map(|d| d.join(format!("{}{}", name, std::env::consts::EXE_SUFFIX)))
            .find(|p| {
                p.is_file()
                    && !p.to_string_lossy().contains("WindowsApps")
                    && p != std::path::Path::new("/usr/bin/python3")
            })
    };
    if family.starts_with("spring-")
        && prepare
        && !std::env::split_paths(&tool_path()).any(|p| {
            p.join(if cfg!(windows) { "mvn.cmd" } else { "mvn" })
                .is_file()
        })
    {
        provision("maven")?;
    }
    if family == "kubernetes-lab" && prepare && find("kind").is_none() {
        provision("kind")?;
    }
    if let Some(p) = find(if cfg!(windows) { "python" } else { "python3" }) {
        let mut cmd = std::process::Command::new(&p);
        #[cfg(windows)]
        {
            use std::os::windows::process::CommandExt;
            cmd.creation_flags(0x08000000);
        }
        if cmd
            .args(["-I", "-c", "import sys;sys.exit(sys.version_info<(3,10))"])
            .output()
            .is_ok_and(|o| o.status.success())
        {
            return Ok(p);
        }
    }
    if !prepare && !crate::data_dir()?.join("tools/cpython-3.13.18").is_dir() {
        return Err("환경을 다시 준비하세요.".into());
    }
    provision("python")
}

pub fn edit_file(
    root: &std::path::Path,
    name: &str,
    save: Option<(&str, &str)>,
) -> Result<String, String> {
    use std::io::Write;
    let fail = "실습 폴더 안의 Java, JSON, YAML, SQL, properties 파일을 선택하세요.";
    let name = name.trim().replace('\\', "/");
    if root.is_symlink()
        || name.contains(':')
        || name
            .split('/')
            .any(|v| v.is_empty() || v.ends_with(['.', ' ']))
        || !matches!(
            name.rsplit('.').next(),
            Some("java" | "json" | "yaml" | "yml" | "sql" | "properties")
        )
    {
        return Err(fail.into());
    }
    let root = root.canonicalize().map_err(|_| fail)?;
    let path = root.join(name);
    let parent = path
        .parent()
        .ok_or(fail)?
        .canonicalize()
        .map_err(|_| fail)?;
    if !parent.starts_with(&root)
        || path.is_symlink()
        || path.exists()
            && (!path.is_file() || path.metadata().map_err(|_| fail)?.len() > 1_000_000)
    {
        return Err(fail.into());
    }
    let original = if path.exists() {
        fs::read_to_string(&path).map_err(|_| fail)?
    } else {
        String::new()
    };
    if let Some((before, body)) = save {
        if before != original {
            return Err("터미널에서 바뀐 파일이에요. 다시 열어 확인하세요.".into());
        }
        let mut tmp = tempfile::NamedTempFile::new_in(parent).map_err(|e| e.to_string())?;
        tmp.write_all(body.as_bytes()).map_err(|e| e.to_string())?;
        tmp.persist(path).map_err(|e| e.to_string())?;
        return Ok(body.into());
    }
    Ok(original)
}
#[cfg(all(test, windows))]
mod runtime_test {
    #[test]
    #[ignore]
    fn private_tools() {
        assert!(super::provision("maven").unwrap().is_file());
        for kind in [true, false] {
            let exe = super::provision(if kind { "kind" } else { "python" }).unwrap();
            let status = std::process::Command::new(exe)
                .arg(if kind { "version" } else { "--version" })
                .status()
                .unwrap();
            assert!(status.success());
        }
    }
}

pub fn is_survey(id:&str)->bool {
    STEPS.iter().any(|row|row.0==id && row.3=="start-server")
}
