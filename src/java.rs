//! JDK 25 source-file execution. Each attempt has a fresh Main.java and working folder.
use crate::{library_sets::Classpath, runner::Execution};
use std::{path::PathBuf, process::Stdio, time::Duration};
use tokio::{
    io::{AsyncRead, AsyncReadExt, AsyncWriteExt},
    process::Command,
};

const LIMIT: usize = 65536;

pub fn executable() -> String {
    if let Ok(path) = std::env::var("MOLIP_JAVA") {
        return path;
    }
    if let Some(path) = crate::runtime_setup::managed_java() {return path.to_string_lossy().into_owned();}
    if let Some(home) = std::env::var_os("JAVA_HOME") {
        let path =
            PathBuf::from(home)
                .join("bin")
                .join(if cfg!(windows) { "java.exe" } else { "java" });
        if path.is_file() {
            return path.to_string_lossy().into_owned();
        }
    }
    #[cfg(target_os = "macos")]
    if let Ok(output) = std::process::Command::new("/usr/libexec/java_home").args(["-v", "25"]).output() {
        if output.status.success() {
            let path = PathBuf::from(String::from_utf8_lossy(&output.stdout).trim()).join("bin/java");
            if path.is_file() { return path.to_string_lossy().into_owned(); }
        }
    }
    "java".into()
}

fn command() -> Command {
    let mut cmd = Command::new(executable());
    cmd.env_remove("JDK_JAVA_OPTIONS")
        .env_remove("JAVA_TOOL_OPTIONS")
        .env_remove("_JAVA_OPTIONS")
        .kill_on_drop(true);
    #[cfg(windows)]
    cmd.creation_flags(0x08000000);
    cmd
}

pub fn is_jdk25(version: &str) -> bool {
    let mut tokens = version.split_whitespace();
    matches!(tokens.next(), Some("openjdk" | "java"))
        && tokens
            .next()
            .is_some_and(|v| v.trim_matches('"').split(['.', '-']).next() == Some("25"))
}

pub async fn version() -> Result<String, String> {
    let mut cmd = command();
    cmd.arg("--version")
        .stdin(Stdio::null())
        .stdout(Stdio::piped())
        .stderr(Stdio::piped());
    let output = tokio::time::timeout(Duration::from_secs(10), cmd.output()).await
        .map_err(|_| "JDK 버전 확인 시간이 초과됐어요.".to_string())?
        .map_err(|e| format!("JDK 25를 찾지 못했어요. 앱 설정의 환경 설치로 준비하세요: {e}"))?;
    let text = String::from_utf8_lossy(&output.stdout).trim().to_string();
    if !output.status.success() || !is_jdk25(&text) {
        return Err(format!(
            "이 과정은 JDK 25가 필요해요. 확인한 버전: {}",
            if text.is_empty() {
                "확인 실패"
            } else {
                &text
            }
        ));
    }
    Ok(text)
}

async fn read<R: AsyncRead + Unpin>(pipe: R) -> std::io::Result<Vec<u8>> {
    let mut bytes = Vec::new();
    pipe.take((LIMIT + 1) as u64)
        .read_to_end(&mut bytes)
        .await?;
    Ok(bytes)
}

pub async fn run(code: &str, input: &str) -> Result<Execution, String> {
    run_files(code, input, &std::collections::BTreeMap::new()).await
}

/// Restore authored files into a fresh directory for every execution.
pub async fn run_files(code: &str, input: &str, files: &std::collections::BTreeMap<String,String>) -> Result<Execution, String> {
    execute(code, input, None, files, &Classpath::default()).await
}

/// The same execution with app-pinned jars (crate::library_sets) on the class path.
pub async fn run_files_with(code: &str, input: &str, files: &std::collections::BTreeMap<String,String>, classpath: &Classpath) -> Result<Execution, String> {
    execute(code, input, None, files, classpath).await
}

/// A grading wrapper checks disk state after main returns, before the fresh directory disappears.
pub async fn run_files_checked(code: &str, input: &str, files: &std::collections::BTreeMap<String,String>, expected: &std::collections::BTreeMap<String,String>) -> Result<Execution, String> {
    run_files_checked_with(code,input,files,expected,&Classpath::default()).await
}

pub async fn run_files_checked_with(code: &str, input: &str, files: &std::collections::BTreeMap<String,String>, expected: &std::collections::BTreeMap<String,String>, classpath: &Classpath) -> Result<Execution, String> {
    use sha2::{Digest,Sha256};
    if expected.is_empty() { return run_files_with(code,input,files,classpath).await; }
    let witness=format!("MQ3_FILE_CHECK_{}",crate::issue_progress::new_id());
    let mut checks=String::from("class QuestContract { public static void main(String[] args) throws Exception { Main.main(args);\n");
    for (name,content) in expected {
        if !crate::repository_course::safe_file(name) {return Err("검사할 파일 경로를 확인하세요.".into());}
        let name=serde_json::to_string(name).map_err(|e|e.to_string())?;
        // A fixed-size digest avoids Java's 65,535-byte string constant limit.
        let digest=format!("{:x}",Sha256::digest(content.as_bytes()));
        checks.push_str(&format!("if (!java.util.HexFormat.of().formatHex(java.security.MessageDigest.getInstance(\"SHA-256\").digest(java.nio.file.Files.readAllBytes(java.nio.file.Path.of({name})))).equals(\"{digest}\")) throw new AssertionError(\"저장한 파일 내용을 확인하세요.\");\n"));
    }
    checks.push_str(&format!("System.err.println({}); }} }}",serde_json::to_string(&witness).map_err(|e|e.to_string())?));
    let mut result=execute(code,input,Some(&checks),files,classpath).await?;
    if let Some(prefix)=result.stderr.strip_suffix(&format!("{witness}\n")) {
        result.stderr=prefix.to_string();
    } else if result.success {
        result.success=false;
        result.state="concept_error".into();
        result.stderr="저장한 파일 검사까지 실행을 마쳐야 해요.".into();
    }
    Ok(result)
}

/// Execute an authored contract against the student's separately compiled source.
pub async fn contract(code: &str, checker: &str) -> Result<Execution, String> {
    contract_files(code, checker, &std::collections::BTreeMap::new()).await
}

pub async fn contract_files(code: &str, checker: &str, files: &std::collections::BTreeMap<String,String>) -> Result<Execution, String> {
    execute(code, "", Some(checker), files, &Classpath::default()).await
}

async fn execute(code: &str, input: &str, checker: Option<&str>, files: &std::collections::BTreeMap<String,String>, classpath: &Classpath) -> Result<Execution, String> {
    if code.len() > LIMIT || input.len() > LIMIT {
        return Err("코드와 입력은 각각 64KB 이하여야 해요.".into());
    }
    version().await?;
    let directory = tempfile::tempdir().map_err(|e| e.to_string())?;
    for (name, content) in files {
        if !crate::repository_course::safe_file(name) {
            return Err("실습 파일 경로를 확인하세요.".into());
        }
        let path=directory.path().join(name);
        std::fs::create_dir_all(path.parent().ok_or("파일 경로 오류")?).map_err(|e|e.to_string())?;
        std::fs::write(path,content).map_err(|e|e.to_string())?;
    }
    std::fs::write(directory.path().join("Main.java"), code).map_err(|e| e.to_string())?;
    let mut cmd = command();
    // Only app-pinned jars; a stray CLASSPATH from the user's shell is never inherited.
    cmd.env_remove("CLASSPATH");
    let seconds = if classpath.compiled {
        match compile(directory.path(), code, checker, files, &classpath.jars).await? {
            Ok(main) => {
                spring_launch(&mut cmd, directory.path(), &classpath.jars, &main)?;
                SPRING_SECONDS
            }
            Err(failed) => return Ok(failed),
        }
    } else {
        let entry = if let Some(checker) = checker {
            std::fs::write(directory.path().join("QuestContract.java"), checker)
                .map_err(|e| e.to_string())?;
            "QuestContract.java"
        } else {
            "Main.java"
        };
        if !classpath.jars.is_empty() {
            cmd.arg("--class-path").arg(crate::library_sets::joined(&classpath.jars));
        }
        cmd.args([
            "-Xmx128m",
            "-Dfile.encoding=UTF-8",
            "-Dstdout.encoding=UTF-8",
            "-Dstderr.encoding=UTF-8",
            "--source",
            "25",
            entry,
        ]);
        20
    };
    cmd.current_dir(directory.path())
    .stdin(Stdio::piped())
    .stdout(Stdio::piped())
    .stderr(Stdio::piped());
    let mut child = cmd
        .spawn()
        .map_err(|e| format!("JDK 25 실행에 실패했어요: {e}"))?;
    let mut stdin = child.stdin.take().ok_or("입력을 연결하지 못했어요.")?;
    let stdout = child.stdout.take().ok_or("출력을 연결하지 못했어요.")?;
    let stderr = child
        .stderr
        .take()
        .ok_or("오류 출력을 연결하지 못했어요.")?;
    let collected = async {
        let write = async {
            let _ = stdin.write_all(input.as_bytes()).await;
            drop(stdin);
            Ok::<(), std::io::Error>(())
        };
        tokio::try_join!(read(stdout), read(stderr), child.wait(), write)
    };
    match tokio::time::timeout(Duration::from_secs(seconds), collected).await {
        Ok(Ok((out, err, status, ()))) => {
            let limited = out.len() > LIMIT || err.len() > LIMIT;
            let stderr =
                String::from_utf8_lossy(&err[..err.len().min(LIMIT)]).replace("\r\n", "\n");
            let state = if limited {
                "output_limit"
            } else if status.success() {
                "finished"
            } else if stderr.contains("error:") {
                "compile_error"
            } else {
                "runtime_error"
            };
            Ok(Execution {
                stdout: String::from_utf8_lossy(&out[..out.len().min(LIMIT)]).replace("\r\n", "\n"),
                stderr: if limited {
                    format!("{stderr}\n출력 제한 64KB를 초과했어요.")
                } else {
                    stderr
                },
                success: status.success() && !limited,
                state: state.into(),
                artifacts: vec![],
            })
        }
        Ok(Err(e)) => {
            let _ = child.kill().await;
            Err(e.to_string())
        }
        Err(_) => {
            let _ = child.kill().await;
            Ok(Execution {
                stdout: String::new(),
                stderr: if classpath.compiled {
                    format!("실행 시간 제한 {seconds}초를 초과했어요. Spring 앱은 컨텍스트를 닫아야 끝나요. try (var context = SpringApplication.run(...)) 처럼 닫았는지 확인하세요.")
                } else {
                    "실행 시간 제한 20초를 초과했어요. 반복문의 종료 조건을 확인하세요.".into()
                },
                success: false,
                state: "timeout".into(),
                artifacts: vec![],
            })
        }
    }
}

/// Spring runs: javac + context start + the lesson's own HTTP checks, measured in
/// `library_sets::runtime_tests` (see the PR for the numbers on Windows and macOS).
const SPRING_SECONDS: u64 = 60;
/// Heap for one Spring run. Boot + Tomcat + Hibernate + H2 stay well inside it; see the probes.
const SPRING_HEAP: &str = "-Xmx256m";
/// Boot logs go to stderr so the graded stdout holds only what the program prints.
const SPRING_LOGBACK: &str = r#"<configuration>
  <include resource="org/springframework/boot/logging/logback/defaults.xml"/>
  <appender name="CONSOLE" class="ch.qos.logback.core.ConsoleAppender">
    <target>System.err</target>
    <encoder><pattern>${CONSOLE_LOG_PATTERN}</pattern><charset>UTF-8</charset></encoder>
  </appender>
  <root level="INFO"><appender-ref ref="CONSOLE"/></root>
</configuration>
"#;

/// `package a.b;` at the top of Main.java, ignoring blank lines and comments before it.
pub(crate) fn package_name(code: &str) -> Option<String> {
    let mut rest = code.trim_start_matches('\u{feff}');
    loop {
        rest = rest.trim_start();
        if let Some(after) = rest.strip_prefix("//") {
            rest = after.split_once('\n').map_or("", |(_, tail)| tail);
        } else if let Some(after) = rest.strip_prefix("/*") {
            rest = after.split_once("*/").map_or("", |(_, tail)| tail);
        } else {
            break;
        }
    }
    let (name, _) = rest.strip_prefix("package")?.split_once(';')?;
    let name = name.trim();
    let valid = !name.is_empty()
        && name.split('.').all(|part| {
            part.chars().next().is_some_and(|c| c.is_alphabetic() || c == '_')
                && part.chars().all(|c| c.is_alphanumeric() || c == '_')
        });
    valid.then(|| name.to_string())
}

/// Compiles Main.java, every prepared `.java` file and the grading contract into `.mq-runtime/classes`. `Ok(Err(..))` is a
/// compile error to show the learner; the outer `Err` is a broken installation.
async fn compile(
    directory: &std::path::Path,
    code: &str,
    checker: Option<&str>,
    files: &std::collections::BTreeMap<String,String>,
    jars: &[PathBuf],
) -> Result<Result<String, Execution>, String> {
    let classes = directory.join(".mq-runtime").join("classes");
    std::fs::create_dir_all(&classes).map_err(|e| e.to_string())?;
    let package = package_name(code);
    let qualified = |class: &str| package.as_ref().map_or(class.to_string(), |p| format!("{p}.{class}"));
    let (_, javac) = tokio::task::spawn_blocking(crate::git_practice::java_build_practice::jdk_tools)
        .await
        .map_err(|e| e.to_string())??;
    let mut cmd = crate::lesson_runner::command(javac);
    cmd.env_remove("CLASSPATH").args([
        "-encoding", "UTF-8", "--release", "25", "-parameters", "-proc:none", "-J-Dfile.encoding=UTF-8",
        "-J-Dstdout.encoding=UTF-8", "-J-Dstderr.encoding=UTF-8", "-d",
    ]);
    cmd.arg(&classes).arg("-cp").arg(crate::library_sets::joined(jars)).arg("Main.java");
    // Prepared sources (`app/Memo.java`) compile with Main, so scanning sees them even when
    // nothing in Main names them.
    for name in files.keys().filter(|name| name.ends_with(".java") && *name != "Main.java" && *name != "QuestContract.java") {
        cmd.arg(name);
    }
    let main = if let Some(checker) = checker {
        // The contract calls Main.main, so it lives in Main's package.
        let header = package.as_ref().map_or(String::new(), |p| format!("package {p};\n"));
        std::fs::write(directory.join("QuestContract.java"), format!("{header}{checker}")).map_err(|e| e.to_string())?;
        cmd.arg("QuestContract.java");
        qualified("QuestContract")
    } else {
        qualified("Main")
    };
    let result = crate::lesson_runner::process(cmd, directory, "", SPRING_SECONDS).await?;
    if result.success {
        return Ok(Ok(main));
    }
    let stderr = format!("{}{}", result.stdout, result.stderr);
    Ok(Err(Execution {
        stdout: String::new(),
        state: if result.state == "timeout" { "timeout" } else { "compile_error" }.into(),
        stderr,
        success: false,
        artifacts: vec![],
    }))
}

/// `java -cp classes:jars` with a loopback-only, auto-assigned server port.
fn spring_launch(cmd: &mut Command, directory: &std::path::Path, jars: &[PathBuf], main: &str) -> Result<(), String> {
    let runtime = directory.join(".mq-runtime");
    let logback = runtime.join("logback.xml");
    std::fs::write(&logback, SPRING_LOGBACK).map_err(|e| e.to_string())?;
    let mut paths = vec![runtime.join("classes")];
    paths.extend_from_slice(jars);
    let logback = logback.to_string_lossy().replace('\\', "/");
    cmd.arg("-cp").arg(crate::library_sets::joined(&paths)).args([
        SPRING_HEAP,
        "-XX:TieredStopAtLevel=1",
        "-XX:+UseSerialGC",
        "-Dfile.encoding=UTF-8",
        "-Dstdout.encoding=UTF-8",
        "-Dstderr.encoding=UTF-8",
        "-Dspring.main.banner-mode=off",
        "-Dserver.port=0",
        "-Dserver.address=127.0.0.1",
    ]);
    cmd.arg(format!("-Dlogback.configurationFile={logback}"))
        .arg(format!("-Dlogging.config=file:{logback}"))
        .arg(main);
    Ok(())
}

#[cfg(test)]
mod tests {
    #[test]
    fn accepts_only_25() {
        for text in ["openjdk 25.0.3 2026-04-21", "java 25 2025-09-16"] {
            assert!(super::is_jdk25(text));
        }
        for text in [
            "openjdk 21.0.9",
            "openjdk 26",
            "openjdk 250",
            "",
            "error 25",
        ] {
            assert!(!super::is_jdk25(text));
        }
    }
}

#[cfg(test)]
mod prepared_file_tests {
    #[tokio::test]
    async fn disk_checks_support_the_allowed_file_size_without_java_constants() {
        let expected=std::collections::BTreeMap::from([("result.txt".to_string(),"a".repeat(200_000))]);
        let files=std::collections::BTreeMap::from([("seed.txt".to_string(),"a".repeat(200_000))]);
        let source="import java.nio.file.*; class Main { public static void main(String[] args) throws Exception { Files.copy(Path.of(\"seed.txt\"),Path.of(\"result.txt\")); } }";
        let result=super::run_files_checked(source,"",&files,&expected).await.unwrap();
        assert!(result.success,"{}",result.stderr);
    }

    #[tokio::test]
    async fn grading_uses_changed_files_and_rejects_overwriting_old_text() {
        let task:crate::repository_course::Task=serde_json::from_value(serde_json::json!({
            "id":"file-probe","title":"저장","goal":"이전 글을 남겨요.","language":"java",
            "starter_code":"", "solution":"", "files":{"quotes.txt":"시작\n"},
            "tests":[{"input":"","expected":"시작\n다음"}],
            "expected_files":{"quotes.txt":"시작\n다음\n"},
            "variations":[{"files":{"quotes.txt":""},"expected":"다음","expected_files":{"quotes.txt":"다음\n"}},
                {"files":{"quotes.txt":"이전\n"},"expected":"이전\n다음","expected_files":{"quotes.txt":"이전\n다음\n"}}]
        })).unwrap();
        let source=r#"import java.nio.file.*;
class Main { public static void main(String[] args) throws Exception {
    Path file=Path.of("quotes.txt");
    Files.writeString(file,"다음\n",StandardOpenOption.CREATE,StandardOpenOption.APPEND);
    System.out.print(Files.readString(file));
} }"#;
        let result=crate::lesson_runner::check(&task,source).await.unwrap();
        assert!(result.passed);
        assert_eq!(result.cases.len(),3);
        let wrong=source.replace(",StandardOpenOption.CREATE,StandardOpenOption.APPEND","");
        assert!(!crate::lesson_runner::check(&task,&wrong).await.unwrap().passed);
        let memory_only=source.replace("Files.writeString(file,\"다음\\n\",StandardOpenOption.CREATE,StandardOpenOption.APPEND);","String previous=Files.readString(file);")
            .replace("System.out.print(Files.readString(file));","System.out.print(previous+\"다음\\n\");");
        assert!(!crate::lesson_runner::check(&task,&memory_only).await.unwrap().passed);
        let exit_early=source.replace("System.out.print(Files.readString(file));","System.out.print(Files.readString(file)); System.exit(0);");
        assert!(!crate::lesson_runner::check(&task,&exit_early).await.unwrap().passed);
    }

    #[tokio::test]
    async fn each_java_run_restores_utf8_files_and_nested_paths() {
        let files=std::collections::BTreeMap::from([("data/quotes.txt".to_string(), "시작".to_string())]);
        let source=r#"import java.nio.file.*;
class Main { public static void main(String[] args) throws Exception {
    Path file=Path.of("data", "quotes.txt");
    System.out.println(Files.readString(file));
    Files.writeString(file,"수정");
} }"#;
        for _ in 0..2 {
            let result=super::run_files(source,"",&files).await.unwrap();
            assert!(result.success,"{}",result.stderr);
            assert_eq!(result.stdout,"시작\n");
        }
        let unsafe_files=std::collections::BTreeMap::from([("../escape.txt".to_string(), "x".to_string())]);
        assert!(super::run_files(source,"",&unsafe_files).await.is_err());
    }
}
