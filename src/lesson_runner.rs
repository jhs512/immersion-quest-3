//! Real local execution for repository lessons. Each attempt gets a fresh workspace.
use crate::{repository_course::{Task,TaskLanguage},runner::{Execution,TestReport,TestCaseResult}};
use std::{path::{Path,PathBuf},process::Stdio,time::Duration};
use tokio::{process::Command,io::{AsyncReadExt,AsyncWriteExt}};

pub(crate) fn command(executable:impl AsRef<std::ffi::OsStr>)->Command {
    let mut command=Command::new(executable);
    command.kill_on_drop(true).env_remove("JAVA_TOOL_OPTIONS").env_remove("JDK_JAVA_OPTIONS").env_remove("_JAVA_OPTIONS");
    #[cfg(windows)] command.creation_flags(0x08000000);
    command
}
pub(crate) async fn process(mut cmd:Command,dir:&Path,input:&str,seconds:u64)->Result<Execution,String> {
    cmd.current_dir(dir).stdin(Stdio::piped()).stdout(Stdio::piped()).stderr(Stdio::piped());
    let mut child=cmd.spawn().map_err(|e|format!("실행 도구를 찾지 못했어요. 설치 경로를 확인하세요: {e}"))?;
    let mut stdin=child.stdin.take().ok_or("입력 연결 실패")?;
    let out=child.stdout.take().ok_or("출력 연결 실패")?;let err=child.stderr.take().ok_or("오류 연결 실패")?;
    let read=async move {let write=async {let _=stdin.write_all(input.as_bytes()).await;drop(stdin);Ok::<(),std::io::Error>(())};
        let stdout=async {let mut b=vec![];out.take(65537).read_to_end(&mut b).await?;Ok::<_,std::io::Error>(b)};
        let stderr=async {let mut b=vec![];err.take(65537).read_to_end(&mut b).await?;Ok::<_,std::io::Error>(b)};
        tokio::try_join!(stdout,stderr,child.wait(),write)};
    match tokio::time::timeout(Duration::from_secs(seconds),read).await {
        Ok(Ok((out,err,status,())))=>{let limited=out.len()>65536||err.len()>65536;Ok(Execution{stdout:String::from_utf8_lossy(&out[..out.len().min(65536)]).replace("\r\n","\n"),stderr:String::from_utf8_lossy(&err[..err.len().min(65536)]).replace("\r\n","\n"),success:status.success()&&!limited,state:if limited{"output_limit"}else if status.success(){"finished"}else{"runtime_error"}.into(),artifacts:vec![]})},
        Ok(Err(e))=>Err(e.to_string()),Err(_)=>Ok(Execution{stdout:String::new(),stderr:"실행 시간을 초과했어요. 종료 조건을 확인하세요.".into(),success:false,state:"timeout".into(),artifacts:vec![]})
    }
}
fn prepare(task:&Task,source:&str)->Result<tempfile::TempDir,String> {
    if source.len()>65536 {return Err("작성 코드는 64KB 이하여야 해요.".into())}
    let dir=tempfile::tempdir().map_err(|e|e.to_string())?;
    for (name,content) in &task.files {write_file(dir.path(),name,content)?}
    let entry=if task.entry_file.is_empty(){task.language.filename()}else{&task.entry_file};
    write_file(dir.path(),entry,source)?;
    Ok(dir)
}
fn write_file(root:&Path,name:&str,content:&str)->Result<(),String> {
    if !crate::repository_course::safe_file(name) {return Err("실습 파일 경로를 확인하세요.".into())}
    let path=root.join(name);
    std::fs::create_dir_all(path.parent().ok_or("파일 경로 오류")?).map_err(|e|e.to_string())?;
    std::fs::write(path,content).map_err(|e|e.to_string())
}
pub fn node()->String {crate::node_tools::executable().to_string_lossy().into_owned()}

/// Execute the separately prepared example; answer IDs never become its source.
pub async fn run_example(task:&Task,source:&str,input:&str)->Result<Execution,String> {
    if !task.has_runnable_example(){return Err("실행할 예제 코드 구성을 확인하세요.".into())}
    let mut example=task.clone();example.interaction=None;
    run(&example,source,input).await
}

pub async fn run(task:&Task,source:&str,input:&str)->Result<Execution,String> {
    use opentelemetry::trace::FutureExt;
    let mut span=crate::telemetry::operation("code.execute",vec![opentelemetry::KeyValue::new("task.id",task.id.clone()),opentelemetry::KeyValue::new("task.language",format!("{:?}",task.language))]);
    let result=run_inner(task,source,input).with_context(span.context()).await;
    span.finish(match &result {Ok(result) if result.success=>"finished",Ok(result) if result.state=="timeout"=>"timeout",Ok(_)=>"not_passed",Err(_)=>"error"});result
}
async fn run_inner(task:&Task,source:&str,input:&str)->Result<Execution,String> {
    if task.interaction.is_some() {return Err("답안을 고른 뒤 제출해 보세요.".into())}
    if task.language==TaskLanguage::Java {return crate::java::run_files(source,input,&task.files).await}
    if task.language==TaskLanguage::Python {return crate::runner::execute_python_files(source,input,None,&task.files).await}
    if task.language==TaskLanguage::Sql {return crate::sql_practice::execute(&task.files,source).await}
    if task.language==TaskLanguage::JavaLibraries {
        let classpath=crate::library_sets::classpath(&task.libraries).await?;
        return crate::java::run_files_with(source,input,&task.files,&classpath).await
    }
    if task.language==TaskLanguage::Docker {return crate::docker_lab::run(task,source,input).await}
    let dir=prepare(task,source)?;
    match task.language {
        TaskLanguage::Live=>Err("로컬 실습 화면에서 직접 검사해 주세요.".into()),
        TaskLanguage::Java|TaskLanguage::Sql|TaskLanguage::JavaLibraries|TaskLanguage::Docker=>unreachable!(),
        TaskLanguage::JavaProject=>{
            crate::java::version().await?;
            let mut cmd=command(crate::java::executable());
            cmd.args(["-Xmx128m","-Dfile.encoding=UTF-8","-Dstdout.encoding=UTF-8","--source","25","Main.java"]);
            process(cmd,dir.path(),input,25).await
        },
        TaskLanguage::Junit=>run_junit(task,dir.path()).await,
        TaskLanguage::Git=>{
            // A local bare repository is the remote; no real account is modified by exercises.
            let mut init=command("git");init.args(["init","--bare","remote.git"]);
            let initialized=process(init,dir.path(),"",10).await?;if !initialized.success{return Ok(initialized)}
            let bash=if cfg!(windows){"C:/Program Files/Git/bin/bash.exe"}else{"bash"};
            let mut cmd=command(bash);cmd.arg("practice.sh").env("GIT_CONFIG_GLOBAL",if cfg!(windows){"NUL"}else{"/dev/null"}).env("GIT_AUTHOR_NAME","학습자").env("GIT_AUTHOR_EMAIL","learner@example.invalid").env("GIT_COMMITTER_NAME","학습자").env("GIT_COMMITTER_EMAIL","learner@example.invalid");
            process(cmd,dir.path(),input,20).await
        },
        TaskLanguage::Javascript=>{let mut cmd=crate::node_tools::command(Path::new(&node()));cmd.arg("main.js");process(cmd,dir.path(),input,15).await},
        TaskLanguage::Python=>{let mut cmd=command(crate::runner::python_executable());cmd.args(["-X","utf8","main.py"]).env("MPLBACKEND","Agg").env("TF_CPP_MIN_LOG_LEVEL","3");process(cmd,dir.path(),input,60).await},
        TaskLanguage::Web=>run_web(task,source,false).await,
        TaskLanguage::C=>run_c(dir.path(),input).await,
        TaskLanguage::Cpp=>crate::native_trace::run(crate::native_trace::NativeLanguage::Cpp,source,input).await,
        TaskLanguage::Rust=>crate::native_trace::run(crate::native_trace::NativeLanguage::Rust,source,input).await,
    }
}

/// TinyCC 0.9.27 for Windows from the GNU Savannah release, pinned by hash. Other systems use cc.
// Fixed hosts in order, not download.savannah.gnu.org: that redirector sends each request to a
// random mirror, and some of those time out on connect or serve a chain outside the trusted roots.
const TCC_SOURCES:&[&str]=&["https://download-mirror.savannah.gnu.org/releases/tinycc/tcc-0.9.27-win64-bin.zip","https://mirrors.ocf.berkeley.edu/nongnu/tinycc/tcc-0.9.27-win64-bin.zip"];
const TCC_SHA256:&str="34a721949a2583fdff725312da092fa0f5f1f284b702e6f811c6954714faabb2";
fn installed_c_compiler()->Option<PathBuf> {
    if !cfg!(windows){return Some(PathBuf::from(std::env::var("MOLIP_CC").unwrap_or_else(|_|"cc".into())));}
    if let Ok(path)=std::env::var("MOLIP_TCC"){return Some(path.into());}
    let path=crate::data_dir().ok()?.join("course-tools/tcc-0.9.27/tcc/tcc.exe");
    path.is_file().then_some(path)
}
pub(crate) async fn inspect_c()->Result<String,String> {
    if installed_c_compiler().is_none(){return Err("C 실행 도구가 없어요. 환경 설치로 준비하세요.".into());}
    let temporary=tempfile::tempdir().map_err(|e|e.to_string())?;
    std::fs::write(temporary.path().join("main.c"),"#include <stdio.h>\nint main(void){printf(\"MQ3_C_READY\");return 0;}").map_err(|e|e.to_string())?;
    let result=run_c(temporary.path(),"").await?;
    if result.success&&result.stdout=="MQ3_C_READY"{Ok("C · 컴파일과 실행을 확인했어요.".into())}else{Err(format!("C 실행을 확인하지 못했어요. {}",result.stderr))}
}
pub(crate) async fn prepare_c()->Result<String,String> {c_compiler().await?;inspect_c().await}
pub(crate) async fn c_compiler()->Result<PathBuf,String> {
    if !cfg!(windows) {return Ok(PathBuf::from(std::env::var("MOLIP_CC").unwrap_or_else(|_|"cc".into())))}
    if let Ok(path)=std::env::var("MOLIP_TCC") {return Ok(PathBuf::from(path))}
    let root=crate::data_dir()?.join("course-tools");
    let folder=root.join("tcc-0.9.27");
    let exe=folder.join("tcc").join("tcc.exe");
    if exe.is_file() {return Ok(exe)}
    let archive=dependency_from("tcc-0.9.27-win64-bin.zip",TCC_SOURCES,TCC_SHA256).await?;
    // Extract beside the final folder, then rename, so a half-written compiler is never used.
    let pending=root.join(format!("tcc-0.9.27.{}.tmp",crate::issue_progress::new_id()));
    std::fs::create_dir_all(&pending).map_err(|e|e.to_string())?;
    let tar=std::env::var("SystemRoot").map(|r|PathBuf::from(r).join("System32").join("tar.exe")).unwrap_or_else(|_|PathBuf::from("tar"));
    let mut cmd=command(tar);cmd.arg("-xf").arg(&archive).arg("-C").arg(&pending);
    let extracted=process(cmd,&root,"",60).await?;
    if !extracted.success||!pending.join("tcc").join("tcc.exe").is_file() {let _=std::fs::remove_dir_all(&pending);return Err(format!("C 컴파일러 압축을 풀지 못했어요. {}",extracted.stderr))}
    if std::fs::rename(&pending,&folder).is_err() {let _=std::fs::remove_dir_all(&pending);}
    if exe.is_file() {Ok(exe)} else {Err("C 컴파일러를 준비하지 못했어요.".into())}
}
async fn run_c(dir:&Path,input:&str)->Result<Execution,String> {
    let compiler=c_compiler().await?;
    if cfg!(windows) {
        // tcc -run compiles in memory and runs at once; no executable file is written.
        let mut cmd=command(&compiler);cmd.args(["-run","main.c"]);
        return process(cmd,dir,input,15).await;
    }
    let mut compile=command(&compiler);compile.args(["-std=c11","-o","main","main.c"]);
    let compiled=process(compile,dir,"",30).await.map_err(|e|format!("C 컴파일러(cc)를 찾지 못했어요. Xcode 명령행 도구나 gcc를 설치하세요. {e}"))?;
    if !compiled.success {return Ok(compiled)}
    process(command(dir.join("main")),dir,input,15).await
}

/// Replace the initializer of the first declaration of `name` (`int n = 3;`, `int *p = &a;`, `char s[] = "x";`).
/// Comments, strings and character literals are skipped. Returns None when no such declaration exists.
pub fn mutate_c(source:&str,name:&str,value:&str)->Option<String> {
    let (begin,end)=*c_initializers(source,name).first()?;
    Some(format!("{} {}{}",&source[..begin],value.trim(),&source[end..]))
}

/// Replace the initializer of the prepared declaration of `name`: the one whose initializer the
/// starter gave it. A learner's own local with the same name (`Box a = new Box(original.count);`
/// inside a helper above `main`) keeps its value. Falls back to the first declaration when the
/// learner changed the prepared initializer itself.
pub fn mutate_prepared(starter:&str,source:&str,name:&str,value:&str)->Option<String> {
    let found=c_initializers(source,name);
    let prepared=c_initializers(starter,name).first().map(|&(b,e)|starter[b..e].trim().to_string());
    let (begin,end)=*prepared.and_then(|text|found.iter().find(|&&(b,e)|source[b..e].trim()==text)).or(found.first())?;
    Some(format!("{} {}{}",&source[..begin],value.trim(),&source[end..]))
}

/// Byte ranges of every declaration initializer of `name`, in source order.
fn c_initializers(source:&str,name:&str)->Vec<(usize,usize)> {
    let mut found=vec![];
    let bytes=source.as_bytes();let mut i=0;let mut previous=b';';
    let ident=|c:u8|c.is_ascii_alphanumeric()||c==b'_';
    while i<bytes.len() {
        let c=bytes[i];
        if c==b'/'&&bytes.get(i+1)==Some(&b'/') {while i<bytes.len()&&bytes[i]!=b'\n'{i+=1}continue}
        if c==b'/'&&bytes.get(i+1)==Some(&b'*') {i+=2;while i+1<bytes.len()&&!(bytes[i]==b'*'&&bytes[i+1]==b'/'){i+=1}i+=2;continue}
        if c==b'"'||c==b'\'' {i+=1;while i<bytes.len()&&bytes[i]!=c{if bytes[i]==b'\\'{i+=1}i+=1}i+=1;previous=c;continue}
        if ident(c) {
            let start=i;while i<bytes.len()&&ident(bytes[i]){i+=1}
            let declared=ident(previous)||previous==b'*'||previous==b','||previous==b']';
            if &source[start..i]==name&&declared&&(start==0||!ident(bytes[start-1])) {
                let mut j=i;
                loop {
                    while j<bytes.len()&&bytes[j].is_ascii_whitespace(){j+=1}
                    if bytes.get(j)==Some(&b'[') {while j<bytes.len()&&bytes[j]!=b']'{j+=1}j+=1;continue}
                    break;
                }
                if bytes.get(j)==Some(&b'=')&&bytes.get(j+1)!=Some(&b'=') {
                    let begin=j+1;let mut end=begin;let mut depth=0i32;
                    while end<bytes.len() {
                        match bytes[end] {
                            b'('|b'{'|b'['=>depth+=1, b')'|b'}'|b']'=>depth-=1,
                            b'"'|b'\''=>{let q=bytes[end];end+=1;while end<bytes.len()&&bytes[end]!=q{if bytes[end]==b'\\'{end+=1}end+=1}},
                            b';'|b',' if depth==0=>break,
                            _=>{}
                        }
                        end+=1;
                    }
                    if end>=bytes.len() {break}
                    found.push((begin,end));
                }
            }
            previous=bytes[i-1];continue;
        }
        if !c.is_ascii_whitespace() {previous=c}
        i+=1;
    }
    found
}

async fn check_c(task:&Task,source:&str)->Result<TestReport,String> {
    let mut cases=vec![];
    for test in &task.tests {
        let result=run(task,source,&test.input).await?;
        let passed=result.success && result.stdout.trim_end_matches('\n')==test.expected.trim_end_matches('\n');
        cases.push(TestCaseResult{input:test.input.clone(),expected:test.expected.clone(),stdout:result.stdout,stderr:result.stderr,passed,state:result.state});
    }
    append_prepared_variations(task,source,&mut cases).await?;
    Ok(TestReport{passed:cases.iter().all(|c|c.passed),cases})
}

async fn append_prepared_variations(task:&Task,source:&str,cases:&mut Vec<TestCaseResult>)->Result<(),String> {
    // Changed prepared values only count once the program is right as given.
    if cases.iter().all(|c|c.passed) {
        for variation in &task.variations {
            let label=format!("준비 값 바꿈: {}",variation.values.iter().map(|(k,v)|format!("{k} = {v}")).collect::<Vec<_>>().join(", "));
            let mut changed=source.to_string();let mut missing=None;
            for (name,value) in &variation.values {let next=if task.language==TaskLanguage::Rust {crate::rust_prepared::replace_initializer(&changed,name,value)}else{mutate_prepared(&task.starter_code,&changed,name,value)};match next {Some(next)=>changed=next,None=>{missing=Some(name.clone());break}}}
            if let Some(name)=missing {
                cases.push(TestCaseResult{input:label,expected:variation.expected.clone(),stdout:String::new(),stderr:format!("준비 코드의 {name} 선언과 처음 값은 그대로 두세요."),passed:false,state:"concept_error".into()});
                continue;
            }
            let mut prepared=task.clone();prepared.files.extend(variation.files.clone());prepared.expected_files.extend(variation.expected_files.clone());
            let result=if prepared.language==TaskLanguage::Java {crate::java::run_files_checked(&changed,"",&prepared.files,&prepared.expected_files).await?}
                else if prepared.language==TaskLanguage::JavaLibraries {
                    let classpath=crate::library_sets::classpath(&prepared.libraries).await?;
                    crate::java::run_files_checked_with(&changed,"",&prepared.files,&prepared.expected_files,&classpath).await?
                }else{run(&prepared,&changed,"").await?};
            let passed=result.success && result.stdout.trim_end_matches('\n')==variation.expected.trim_end_matches('\n');
            let stderr=if passed||!result.success{result.stderr}else{"값이 바뀌어도 맞는 식인지 확인하세요.".into()};
            cases.push(TestCaseResult{input:label,expected:variation.expected.clone(),stdout:result.stdout,stderr,passed,state:result.state});
        }
    }
    Ok(())
}
pub async fn check(task:&Task,source:&str)->Result<TestReport,String> {
    use opentelemetry::trace::FutureExt;
    let mut span=crate::telemetry::operation("submission.check",vec![opentelemetry::KeyValue::new("task.id",task.id.clone())]);
    let result=check_inner(task,source).with_context(span.context()).await;
    span.finish(match &result {Ok(report) if report.passed=>"passed",Ok(_)=>"not_passed",Err(_)=>"error"});result
}
async fn check_inner(task:&Task,source:&str)->Result<TestReport,String> {
    if task.language==TaskLanguage::Live{return Err("로컬 실습 화면에서 직접 검사해 주세요.".into())}
    if let Some(interaction) = &task.interaction {return interaction.check(source)}
    if task.language==TaskLanguage::Sql {return check_sql(task,source).await}
    if task.language==TaskLanguage::Python {
        if let Some(checker)=task.checker.as_deref().filter(|c|!c.trim().is_empty()) {
            let result=crate::runner::execute_python_files(source,"",Some(checker),&task.files).await?;
            return Ok(report_execution(result,"다른 데이터로 원리 검사"));
        }
    }
    if task.language==TaskLanguage::Java {
        let unit:crate::Unit=serde_json::from_value(serde_json::json!({"id":task.id,"title":task.title,"language":"java","starter_code":task.starter_code,"solution":task.solution,"tests":task.tests,"checker":task.checker})).map_err(|e|e.to_string())?;
        let mut report=crate::runner::check_unit_prepared(&unit,source,&task.files,&task.expected_files).await?;
        append_prepared_variations(task,source,&mut report.cases).await?;
        report.passed=report.cases.iter().all(|case|case.passed);
        return Ok(report);
    }
    if task.language==TaskLanguage::JavaLibraries {return check_java_libraries(task,source).await}
    if task.language==TaskLanguage::Docker {return check_docker(task,source).await}
    if task.language==TaskLanguage::Git {return check_git(task,source).await}
    if matches!(task.language,TaskLanguage::C|TaskLanguage::Cpp|TaskLanguage::Rust) {return check_c(task,source).await}
    if task.language==TaskLanguage::Web {
        let result=run_web(task,source,true).await?;
        return Ok(report_execution(result,"브라우저 동작 검사"));
    }
    if task.language==TaskLanguage::Junit {
        let result=run(task,source,"").await?;
        let mut report=report_execution(result,"JUnit 테스트");
        if report.passed {
            for (index,files) in task.mutations.iter().enumerate() {
                let mut mutant=task.clone();mutant.files.extend(files.clone());
                let result=run(&mutant,source,"").await?;
                let detected=!result.success && result.stdout.contains("tests failed");
                report.cases.push(TestCaseResult{input:format!("결함 구현 {} 탐지",index+1),expected:"작성한 테스트가 결함 구현을 거부해요.".into(),stdout:result.stdout,stderr:result.stderr,passed:detected,state:result.state});
            }
            report.passed=report.cases.iter().all(|c|c.passed);
        }
        return Ok(report);
    }
    if task.tests.is_empty(){return Err("입출력 검사 사례가 없어요.".into())}
    let mut cases=vec![];
    for test in &task.tests {
        let result=run(task,source,&test.input).await?;
        let passed=result.success && result.stdout.trim_end_matches('\n')==test.expected.trim_end_matches('\n');
        cases.push(TestCaseResult{input:test.input.clone(),expected:test.expected.clone(),stdout:result.stdout,stderr:result.stderr,passed,state:result.state});
    }
    Ok(TestReport{passed:cases.iter().all(|c|c.passed),cases})
}
async fn check_java_libraries(task:&Task,source:&str)->Result<TestReport,String> {
    if task.tests.is_empty(){return Err("입출력 검사 사례가 없어요.".into())}
    let classpath=crate::library_sets::classpath(&task.libraries).await?;
    let mut cases=vec![];
    for test in &task.tests {
        let result=crate::java::run_files_checked_with(source,&test.input,&task.files,&task.expected_files,&classpath).await?;
        let passed=result.success && result.stdout.trim_end_matches('\n')==test.expected.trim_end_matches('\n');
        cases.push(TestCaseResult{input:test.input.clone(),expected:test.expected.clone(),stdout:result.stdout,stderr:result.stderr,passed,state:result.state});
    }
    append_prepared_variations(task,source,&mut cases).await?;
    Ok(TestReport{passed:cases.iter().all(|c|c.passed),cases})
}

/// Each case is a full lab run on the real engine. Changed prepared files run only once the
/// given ones pass, like the other graders, so a learner reads one failure at a time.
async fn check_docker(task:&Task,source:&str)->Result<TestReport,String> {
    check_docker_with_session(task,source,None).await
}

pub async fn check_in_lesson(task:&Task,source:&str,session:&crate::docker_lab::LessonSession)->Result<TestReport,String> {
    if task.language==TaskLanguage::Docker {check_docker_with_session(task,source,Some(session)).await}else{check(task,source).await}
}

async fn check_docker_with_session(task:&Task,source:&str,session:Option<&crate::docker_lab::LessonSession>)->Result<TestReport,String> {
    if task.tests.is_empty(){return Err("입출력 검사 사례가 없어요.".into())}
    let mut cases=vec![];
    for test in &task.tests {
        let result=if let Some(session)=session {session.check_case(task,source,&test.input).await?}else{crate::docker_lab::check_case(task,source,&test.input).await?};
        let passed=result.success && result.stdout.trim_end_matches('\n')==test.expected.trim_end_matches('\n');
        cases.push(TestCaseResult{input:if test.input.is_empty(){"준비된 실습".into()}else{test.input.clone()},expected:test.expected.clone(),stdout:result.stdout,stderr:result.stderr,passed,state:result.state});
    }
    if cases.iter().all(|c|c.passed) {
        for (index,variation) in task.variations.iter().enumerate() {
            let mut changed=task.clone();changed.files.extend(variation.files.clone());
            let result=if let Some(session)=session {session.check_case(&changed,source,"").await?}else{crate::docker_lab::check_case(&changed,source,"").await?};
            let passed=result.success && result.stdout.trim_end_matches('\n')==variation.expected.trim_end_matches('\n');
            cases.push(TestCaseResult{input:format!("바뀐 준비 자료 {}",index+1),expected:variation.expected.clone(),stdout:result.stdout,stderr:result.stderr,passed,state:result.state});
        }
    }
    Ok(TestReport{passed:cases.iter().all(|c|c.passed),cases})
}

fn report_execution(result:Execution,name:&str)->TestReport {TestReport{passed:result.success,cases:vec![TestCaseResult{input:name.into(),expected:"실제 실행 검사 통과".into(),stdout:result.stdout,stderr:result.stderr,passed:result.success,state:result.state}]}}

async fn check_git(task:&Task,source:&str)->Result<TestReport,String> {
    let dir=prepare(task,source)?;
    let mut init=command("git");init.args(["init","--bare","remote.git"]);process(init,dir.path(),"",10).await?;
    let bash=if cfg!(windows){"C:/Program Files/Git/bin/bash.exe"}else{"bash"};
    let mut cmd=command(bash);cmd.arg("practice.sh").env("GIT_CONFIG_GLOBAL",if cfg!(windows){"NUL"}else{"/dev/null"}).env("GIT_AUTHOR_NAME","Learner").env("GIT_AUTHOR_EMAIL","learner@example.invalid").env("GIT_COMMITTER_NAME","Learner").env("GIT_COMMITTER_EMAIL","learner@example.invalid");
    let result=process(cmd,dir.path(),"",20).await?;
    if !result.success{return Ok(report_execution(result,"Git 실습 실행"))}
    let checks=task.git_checks.as_ref().ok_or("Git 산출물 검사 기준이 없어요.")?;
    let mut cases=vec![];
    for test in &task.tests {
        cases.push(TestCaseResult{input:"Git 실행 결과".into(),expected:test.expected.clone(),stdout:result.stdout.clone(),stderr:result.stderr.clone(),passed:result.stdout.trim_end_matches('\n')==test.expected.trim_end_matches('\n'),state:"git_output".into()});
    }
    let mut queries=vec![("커밋 개수",vec!["rev-list","--count","HEAD"],checks.minimum_commits.to_string()),("마지막 커밋",vec!["log","-1","--format=%s"],checks.head_message.clone()),("작업 폴더",vec!["status","--porcelain"],String::new())];
    if let Some(branch)=&checks.branch {queries.push(("현재 브랜치",vec!["branch","--show-current"],branch.clone()))}
    for (title,args,expected) in queries {
        let mut cmd=command("git");cmd.arg("-C").arg("work").args(args);
        let result=process(cmd,dir.path(),"",10).await?;
        let matched=if title=="커밋 개수" {result.stdout.trim().parse::<usize>().is_ok_and(|n|n>=checks.minimum_commits)}else{result.stdout.trim_end()==expected};
        cases.push(TestCaseResult{input:title.into(),expected,stdout:result.stdout,stderr:result.stderr,passed:result.success&&matched,state:"git_artifact".into()});
    }
    for (file,expected) in &checks.tracked_files {
        if !crate::repository_course::safe_file(file){return Err("Git 검사 경로 오류".into())}
        let mut cmd=command("git");cmd.arg("-C").arg("work").args(["show",&format!("HEAD:{file}")]);
        let result=process(cmd,dir.path(),"",10).await?;
        cases.push(TestCaseResult{input:format!("추적 파일 {file}"),expected:expected.clone(),passed:result.success&&result.stdout==*expected,stdout:result.stdout,stderr:result.stderr,state:"git_artifact".into()});
    }
    if checks.pushed {
        let mut local=command("git");local.args(["-C","work","rev-parse","HEAD"]);
        let local_head=process(local,dir.path(),"",10).await?;
        let mut cmd=command("git");cmd.args(["--git-dir=remote.git","show","--format=%s","--no-patch","refs/heads/main"]);
        let result=process(cmd,dir.path(),"",10).await?;
        cases.push(TestCaseResult{input:"원격 main 커밋".into(),expected:checks.head_message.clone(),passed:result.success&&result.stdout.trim()==checks.head_message,stdout:result.stdout,stderr:result.stderr,state:"git_artifact".into()});
        let mut remote=command("git");remote.args(["--git-dir=remote.git","rev-parse","refs/heads/main"]);
        let remote_head=process(remote,dir.path(),"",10).await?;
        cases.push(TestCaseResult{input:"로컬과 원격의 같은 커밋".into(),expected:local_head.stdout.clone(),passed:local_head.success&&remote_head.success&&local_head.stdout==remote_head.stdout,stdout:remote_head.stdout,stderr:remote_head.stderr,state:"git_artifact".into()});
    }
    Ok(TestReport{passed:cases.iter().all(|c|c.passed),cases})
}

pub(crate) async fn dependency(name:&str,url:&str,expected:&str)->Result<PathBuf,String> {dependency_from(name,&[url],expected).await}
/// Saves the first source that downloads with the expected hash.
pub(crate) async fn dependency_from(name:&str,sources:&[&str],expected:&str)->Result<PathBuf,String> {
    use sha2::{Digest,Sha256};
    let root=crate::data_dir()?.join("course-tools");std::fs::create_dir_all(&root).map_err(|e|e.to_string())?;
    let target=root.join(name);
    if let Ok(bytes)=std::fs::read(&target){if format!("{:x}",Sha256::digest(&bytes))==expected{return Ok(target)}}
    let target_copy=target.clone();let sources:Vec<String>=sources.iter().map(|s|s.to_string()).collect();let expected=expected.to_string();
    crate::github_player::background(move ||{
        let bytes=fetch_first(&sources,&expected)?;
        let pending=target_copy.with_extension(format!("{}.tmp",crate::issue_progress::new_id()));
        std::fs::write(&pending,&bytes).map_err(|e|e.to_string())?;
        std::fs::rename(&pending,&target_copy).map_err(|e|e.to_string())?;
        Ok(target_copy)
    }).await
}
/// Each source keeps TLS verification and the hash check; a later source is tried only after an
/// earlier one fails. The error lists every source's failure.
fn fetch_first(sources:&[String],expected:&str)->Result<Vec<u8>,String> {
    use sha2::{Digest,Sha256};
    let mut failures=vec![];
    // Library jars reach 13 MB (hibernate-core), so a slow connection gets minutes, not 25 s.
    let agent:ureq::Agent=ureq::Agent::config_builder().tls_config(ureq::tls::TlsConfig::builder().provider(ureq::tls::TlsProvider::NativeTls).build()).timeout_global(Some(std::time::Duration::from_secs(300))).build().into();
    for url in sources {
        match agent.get(url).call().map_err(|e|e.to_string()).and_then(|mut r|r.body_mut().with_config().limit(64_000_000).read_to_vec().map_err(|e|e.to_string())) {
            Ok(bytes) if format!("{:x}",Sha256::digest(&bytes))==expected=>return Ok(bytes),
            Ok(_)=>failures.push("검사 도구의 해시가 맞지 않아요.".to_string()),
            Err(error)=>failures.push(error),
        }
    }
    Err(failures.join(" / "))
}

#[cfg(test)]
mod dependency_tests {
    use sha2::{Digest,Sha256};
    /// One local HTTP server answering every request with `body`.
    fn serve(body:&'static [u8])->String {
        let listener=std::net::TcpListener::bind("127.0.0.1:0").unwrap();let address=listener.local_addr().unwrap();
        std::thread::spawn(move ||for stream in listener.incoming() {
            use std::io::{Read,Write};
            let Ok(mut stream)=stream else {continue};let mut request=[0u8;2048];let _=stream.read(&mut request);
            let _=stream.write_all(format!("HTTP/1.1 200 OK\r\nContent-Length: {}\r\nConnection: close\r\n\r\n",body.len()).as_bytes());let _=stream.write_all(body);
        });
        format!("http://{address}/tool.zip")
    }
    #[test]
    fn a_failing_or_tampered_source_falls_through_to_one_with_the_expected_hash() {
        let closed={let listener=std::net::TcpListener::bind("127.0.0.1:0").unwrap();format!("http://{}/tool.zip",listener.local_addr().unwrap())};
        let expected=format!("{:x}",Sha256::digest(b"tool"));
        let sources=vec![closed,serve(b"tampered"),serve(b"tool")];
        assert_eq!(super::fetch_first(&sources,&expected).unwrap(),b"tool");
        let error=super::fetch_first(&sources[..2],&expected).unwrap_err();
        assert!(error.contains(" / ")&&error.ends_with("검사 도구의 해시가 맞지 않아요."),"{error}");
    }
}
async fn run_junit(task:&Task,dir:&Path)->Result<Execution,String> {
    crate::java::version().await?;
    let junit=dependency("junit-platform-console-standalone-1.13.4.jar","https://repo.maven.apache.org/maven2/org/junit/platform/junit-platform-console-standalone/1.13.4/junit-platform-console-standalone-1.13.4.jar","3fdfc37e29744a9a67dd5365e81467e26fbde0b7aa204e6f8bbe79eeaa7ae892").await?;
    let assertj=dependency("assertj-core-3.27.7.jar","https://repo.maven.apache.org/maven2/org/assertj/assertj-core/3.27.7/assertj-core-3.27.7.jar","c4a445426c3c2861666863b842cc4ec7bbb1c4226fefd370b6d2fe83d6c4ff0f").await?;
    let separator=if cfg!(windows){";"}else{":"};let classpath=format!("{}{separator}{}",junit.display(),assertj.display());
    let executable=crate::java::executable();let javac=if executable=="java"{PathBuf::from("javac")}else{Path::new(&executable).with_file_name(if cfg!(windows){"javac.exe"}else{"javac"})};
    let mut cmd=command(javac);cmd.args(["--release","25","-encoding","UTF-8","-cp",&classpath,"-d","classes"]);
    let entry=if task.entry_file.is_empty(){"Main.java"}else{&task.entry_file};cmd.arg(entry);
    for file in task.files.keys().filter(|f|f.ends_with(".java")){cmd.arg(file);}
    let compiled=process(cmd,dir,"",30).await?;if !compiled.success{return Ok(compiled)}
    let mut cmd=command(executable);cmd.args(["-Dfile.encoding=UTF-8","-Dstdout.encoding=UTF-8","-jar"]).arg(junit).args(["execute","--disable-banner","--disable-ansi-colors","--fail-if-no-tests","--class-path",&format!("classes{separator}{}",assertj.display()),"--scan-class-path"]);
    process(cmd,dir,"",30).await
}

fn node_module_path(path:&Path)->&Path {dunce::simplified(path)}

async fn install_web_runtime(root:&Path)->Result<Execution,String> {
    std::fs::create_dir_all(root).map_err(|e|e.to_string())?;
    let mut cmd=crate::node_tools::npm_command()?;
    // npm's Windows realpath cache recurses on canonical \\?\ prefixes.
    // The child already runs in this directory; a relative prefix keeps both
    // ordinary and canonical data paths valid without changing their identity.
    cmd.args(["install","--prefix",".","playwright-core@1.64.0","esbuild@0.28.2","react@19.3.1","react-dom@19.3.1","@tailwindcss/browser@4.3.3","--no-audit","--no-fund"]);
    process(cmd,root,"",180).await
}

async fn run_web(task:&Task,source:&str,grade:bool)->Result<Execution,String> {
    let dir=prepare(task,source)?;
    let request=serde_json::json!({"entry":if task.entry_file.is_empty(){"index.html"}else{&task.entry_file},"api":task.web_api,"grade":grade,
        // A plain run of a step with an API server still does what the checks do (typing, clicks, requests
        // from outside the browser) so the run prints the requests they cause, but asserts nothing.
        "checks":if grade{task.web_checks.clone()}else if task.web_api.is_empty(){vec![]}else{task.web_checks.iter().filter(|c|matches!(c.get("kind").and_then(|k|k.as_str()),Some("fill"|"click"|"press"|"direct"))).cloned().collect()}});
    write_file(dir.path(),"request.json",&serde_json::to_string(&request).map_err(|e|e.to_string())?)?;
    write_file(dir.path(),"web-runner.cjs",include_str!("../assets/web-runner.cjs"))?;
    let local=Path::new(env!("CARGO_MANIFEST_DIR")).join("target/ui-tests/node_modules/playwright-core");
    let runtime=if cfg!(debug_assertions)&&local.is_dir()&&local.parent().unwrap().join("react").is_dir(){local}else{
        let root=crate::data_dir()?.join("web-runtime");std::fs::create_dir_all(&root).map_err(|e|e.to_string())?;
        let package=root.join("node_modules/playwright-core");
        let ready=||package.is_dir()&&root.join("node_modules/react").is_dir();
        if !ready(){
            // One install at a time: two runs on a fresh runtime (a preview and a check) would
            // otherwise both run npm in the same node_modules and fail with ENOTEMPTY.
            static INSTALLING:tokio::sync::Mutex<()>=tokio::sync::Mutex::const_new(());
            let _installing=INSTALLING.lock().await;
            if !ready(){let result=install_web_runtime(&root).await?;if !result.success{return Ok(result)}}
        }
        package
    };
    write_file(dir.path(),"web-browser.cjs",include_str!("../assets/web-browser.cjs"))?;
    let runtime=node_module_path(&runtime);
    let mut prepare_browser=crate::node_tools::command(Path::new(&node()));prepare_browser.arg("web-browser.cjs").env("MQ3_PLAYWRIGHT",runtime);
    let prepared=process(prepare_browser,dir.path(),"",240).await?;
    if !prepared.success {return Ok(prepared)}
    write_file(dir.path(),".mq3-browser.json",&prepared.stdout)?;
    let mut cmd=crate::node_tools::command(Path::new(&node()));cmd.arg("web-runner.cjs").env("MQ3_PLAYWRIGHT",runtime);
    let mut result=process(cmd,dir.path(),"",35).await?;
    // A page with its own API servers cannot run inside the srcdoc preview (no servers there); the
    // run output lists what the servers received and the page's final text instead.
    if !task.web_api.is_empty() {return Ok(result)}
    if let Ok(html)=std::fs::read_to_string(dir.path().join("preview.html")) {if html.len()<2_000_000 {
        // srcdoc has an opaque sandbox origin. Give its preview isolated in-memory storage;
        // grading still exercises the real browser localStorage, including page reloads.
        let storage=r#"<script>(()=>{const values=new Map();Object.defineProperty(window,'localStorage',{value:{getItem:k=>values.has(String(k))?values.get(String(k)):null,setItem:(k,v)=>values.set(String(k),String(v)),removeItem:k=>values.delete(String(k)),clear:()=>values.clear()}})})()</script>"#;
        // The tutor can click or type in the preview through this message bridge (assets/layout/web-bridge.js).
        let bridge=concat!("<script>",include_str!("../assets/layout/web-bridge.js"),"</script>");
        result.artifacts.push(crate::runner::Artifact::Html{title:task.title.clone(),srcdoc:format!("{storage}{bridge}{html}")})
    }}
    Ok(result)
}

#[cfg(test)]
mod c_tests {
    use super::mutate_c;
    #[test]
    fn mutate_c_replaces_only_the_first_declaration() {
        let source="int main(void) {\n    // int n = 9;\n    int n = 3, m = 4;\n    int *p = &n;\n    char s[] = \"a;b\";\n    n = 7;\n    printf(\"%d\", n == 3);\n}\n";
        assert_eq!(mutate_c(source,"n","5").unwrap().matches("int n = 5, m = 4;").count(),1);
        assert!(mutate_c(source,"m","8").unwrap().contains("int n = 3, m = 8;"));
        assert!(mutate_c(source,"p","&m").unwrap().contains("int *p = &m;"));
        assert!(mutate_c(source,"s","\"xy\"").unwrap().contains("char s[] = \"xy\";"));
        assert!(mutate_c(source,"missing","1").is_none());
        assert!(mutate_c("int f(int k) { return k; }","k","1").is_none());
    }
    #[test]
    fn mutate_prepared_targets_the_starter_declaration_not_an_earlier_same_name_local() {
        let starter="static Box copy(Box o) {\n return o;\n}\nvoid main() {\n Box a = new Box(5);\n}\n";
        let source="static Box copy(Box o) {\n Box a = new Box(o.count);\n return a;\n}\nvoid main() {\n Box a = new Box(5);\n}\n";
        let changed=super::mutate_prepared(starter,source,"a","new Box(1)").unwrap();
        assert!(changed.contains("Box a = new Box(o.count);")&&changed.contains("Box a = new Box(1);"),"{changed}");
        // A learner who rewrote the prepared initializer still gets the first declaration changed.
        let rewritten=source.replace("new Box(5)","new Box(9)");
        assert!(super::mutate_prepared(starter,&rewritten,"a","new Box(1)").unwrap().contains("Box a = new Box(1);\n return a;"));
    }
}

#[cfg(test)]
mod java_array_prepared_tests {
    #[test]
    fn java_array_initializers_can_be_replaced_without_touching_comments_or_later_assignments() {
        let source="void main() {\n // int[] prices = {9};\n int[] prices = {2, 4};\n prices = new int[]{8};\n}\n";
        let changed=super::mutate_c(source,"prices","{}").expect("prepared Java array declaration");
        assert!(changed.contains("int[] prices = {};"));
        assert!(changed.contains("// int[] prices = {9};"));
        assert!(changed.contains("prices = new int[]{8};"));
    }
}

#[cfg(test)]
mod managed_web_tests {
#[test]
fn npm_uses_the_selected_node_without_node_on_path() {hidden_node_fixture(false);}
#[test]
#[cfg(not(windows))]
fn finder_finds_nvm_node_without_shell_initialization() {hidden_node_fixture(true);}
fn hidden_node_fixture(nvm:bool) {
    let node=std::env::var_os("MOLIP_NODE").map(std::path::PathBuf::from).unwrap_or_else(|| {
        let file=if cfg!(windows){"node.exe"}else{"node"};
        std::env::split_paths(&std::env::var_os("PATH").unwrap_or_default()).map(|d|d.join(file)).find(|p|p.is_file()).expect("Node fixture")
    });
    let root=tempfile::tempdir().unwrap();let bin=if nvm {root.path().join(".nvm/versions/node/v24.10.0/bin")} else {root.path().join("node with spaces")};std::fs::create_dir_all(&bin).unwrap();
    let local=bin.join(if cfg!(windows){"node.exe"}else{"node"});
    // Homebrew Node may depend on libraries relative to its real installation.
    // Keep that installation intact while testing discovery through an isolated bin.
    #[cfg(unix)]
    std::os::unix::fs::symlink(node.canonicalize().unwrap(),&local).unwrap();
    #[cfg(not(unix))]
    std::fs::copy(node.canonicalize().unwrap(),&local).unwrap();
    let npm=if cfg!(windows){bin.join("node_modules/npm/bin")}else{bin.parent().unwrap().join("lib/node_modules/npm/bin")};std::fs::create_dir_all(&npm).unwrap();
    std::fs::write(npm.join("npm-cli.js"),r#"const {spawnSync}=require('node:child_process');const result=spawnSync('node',['-e','process.stdout.write("MQ_NODE_CHILD_OK")'],{encoding:'utf8'});if(result.error||result.status!==0)process.exit(74);process.stdout.write(result.stdout);process.exit(73);"#).unwrap();
    let path=root.path().join("empty-path");std::fs::create_dir(&path).unwrap();
    let mut command=std::process::Command::new(std::env::current_exe().unwrap());command.args(["--exact","lesson_runner::managed_web_tests::web_install_worker","--ignored","--nocapture"])
        .env("PATH",path).env("MOLIP_DATA_DIR",root.path().join("data")).env("MQ_NODE_PATH_TEST","1");
    if nvm {command.env_remove("MOLIP_NODE").env("HOME",root.path()).env("NVM_DIR",root.path().join(".nvm"));}else{command.env("MOLIP_NODE",local);}
    let output=command.output().unwrap();
    assert!(output.status.success(),"{}\n{}",String::from_utf8_lossy(&output.stdout),String::from_utf8_lossy(&output.stderr));
}
#[test]
#[ignore="Only launched in an isolated subprocess by the parent test"]
fn web_install_worker() {
    assert_eq!(std::env::var("MQ_NODE_PATH_TEST").unwrap(),"1");
    let runtime=tokio::runtime::Runtime::new().unwrap();
    let root=std::path::PathBuf::from(std::env::var_os("MOLIP_DATA_DIR").unwrap());
    let result=runtime.block_on(super::install_web_runtime(&root)).unwrap();
    assert!(result.stdout.contains("MQ_NODE_CHILD_OK"),"npm never reached its Node child: {} / {}",result.stdout,result.stderr);
}

    #[tokio::test]
    #[ignore="Requires npm and network access for a genuinely empty runtime"]
    async fn fresh_runtime_accepts_a_canonical_data_directory() {
        let temporary=tempfile::Builder::new().prefix("mq3-web-runtime-").tempdir().unwrap();
        let path=temporary.path().join("runtime with spaces");std::fs::create_dir(&path).unwrap();
        let canonical=path.canonicalize().unwrap();
        let result=super::install_web_runtime(&canonical).await.unwrap();
        assert!(result.success,"{}\n{}",result.stdout,result.stderr);
        for package in ["playwright-core","esbuild","react","react-dom","@tailwindcss/browser"] {
            assert!(canonical.join("node_modules").join(package).join("package.json").is_file(),"missing {package}");
        }
        let package=canonical.join("node_modules/playwright-core");
        let mut node=super::command(super::node());
        node.args(["-e","if(!require(process.argv[1]).chromium)process.exit(1)"]).arg(super::node_module_path(&package));
        let loaded=super::process(node,&canonical,"",10).await.unwrap();
        assert!(loaded.success,"{}\n{}",loaded.stdout,loaded.stderr);
    }

    #[tokio::test]
    async fn reported_tailwind_title_runs_and_checks_its_real_font_weight() {
        let lesson:crate::repository_course::Lesson=serde_json::from_str(include_str!("../courses/redesigned/java-tailwind.json")).unwrap();
        let task=lesson.tasks.iter().find(|t|t.title=="클래스로 제목의 굵기를 바꿔요").unwrap();
        let preview=super::run(task,&task.starter_code,"").await.unwrap();
        assert!(preview.success,"{}",preview.stderr);
        assert!(preview.artifacts.iter().any(|a|matches!(a,crate::runner::Artifact::Html{..})));
        // The starter must be rejected by the font-weight check itself, not by a timeout.
        let starter=super::check(task,&task.starter_code).await.unwrap();
        assert!(!starter.passed&&starter.cases.iter().all(|c|c.state!="timeout"),"{}",serde_json::to_string(&starter).unwrap());
        let solution=super::check(task,&task.solution).await.unwrap();
        assert!(solution.passed,"{}",serde_json::to_string(&solution).unwrap());
    }

    #[tokio::test]
    async fn authored_web_checks_run_real_interactions_and_keep_a_preview() {
        let task:crate::repository_course::Task=serde_json::from_value(serde_json::json!({
            "id":"browser-probe","title":"버튼","goal":"클릭 결과를 확인해요.","language":"web",
            "starter_code":"<button>0</button>","solution":"", "entry_file":"index.html",
            "web_checks":[{"kind":"click","selector":"button"},{"kind":"text","selector":"button","pattern":"^1$"}]
        })).unwrap();
        assert!(!super::check(&task,&task.starter_code).await.unwrap().passed);
        let source=r#"<button onclick="this.textContent=Number(this.textContent)+1">0</button>"#;
        assert!(super::check(&task,source).await.unwrap().passed);
        let preview=super::run(&task,source,"").await.unwrap();
        assert!(preview.success,"{}",preview.stderr);
        assert!(preview.artifacts.iter().any(|item|matches!(item,crate::runner::Artifact::Html{srcdoc,..} if srcdoc.contains("<button"))));
    }
}

#[cfg(test)]
mod web_api_origin_tests {
    const PAGE:&str=r#"<!doctype html><html><head><meta charset="utf-8"></head><body>
<output id="same"></output> <output id="cross"></output> <output id="put"></output>
<script>
const show=(id,text)=>{document.getElementById(id).textContent=text;};
fetch('/api/notes').then(r=>r.json()).then(d=>show('same','같은 출처: '+d[0])).catch(()=>show('same','같은 출처 실패'));
fetch(API_ORIGIN+'/api/notes').then(r=>r.json()).then(d=>show('cross','다른 출처: '+d[0])).catch(()=>show('cross','다른 출처 실패'));
fetch(API_ORIGIN+'/api/notes',{method:'PUT',headers:{'Content-Type':'application/json'},body:'["새 메모"]'}).then(r=>show('put','저장: '+r.status)).catch(()=>show('put','저장 실패'));
</script></body></html>"#;
    const STARTER:&str="module.exports=(request,response)=>{\n  if(request.url==='/api/notes'){\n    response.setHeader('Content-Type','application/json');\n    response.end('[\"첫 메모\"]');\n    return;\n  }\n  response.statusCode=404;\n  response.end();\n};\n";

    fn task(checks:serde_json::Value)->crate::repository_course::Task {
        serde_json::from_value(serde_json::json!({
            "id":"cors-probe","title":"다른 출처","goal":"다른 출처의 응답을 읽어요.","language":"web",
            "starter_code":STARTER,"solution":"","entry_file":"server.cjs","web_api":"server.cjs",
            "files":{"index.html":PAGE},"web_checks":checks
        })).unwrap()
    }

    #[tokio::test]
    async fn a_real_browser_blocks_the_other_origin_until_the_server_allows_it() {
        let task=task(serde_json::json!([
            {"kind":"text","selector":"#same","pattern":"^같은 출처: 첫 메모$"},
            {"kind":"text","selector":"#cross","pattern":"^다른 출처: 첫 메모$"},
            {"kind":"log","pattern":"\\[API 출처 서버\\] GET /api/notes · Origin: 페이지 출처"},
            {"kind":"direct","path":"/api/notes","status":200,"pattern":"첫 메모"}
        ]));
        task.validate_web_api().unwrap();
        // Same origin works; the other origin is refused by the browser although its server answered.
        let starter=super::run(&task,STARTER,"").await.unwrap();
        assert!(starter.stdout.contains("[API 출처 서버] GET /api/notes · Origin: 페이지 출처"),"{}",starter.stdout);
        assert!(starter.stdout.contains("CORS policy")&&starter.stdout.contains("(페이지 출처)"),"{}",starter.stdout);
        assert!(starter.stdout.contains("[화면] 같은 출처: 첫 메모 다른 출처 실패"),"{}",starter.stdout);
        assert!(!starter.stdout.contains("127.0.0.1"),"ports are relabelled: {}",starter.stdout);
        assert!(starter.artifacts.is_empty());
        assert!(!super::check(&task,STARTER).await.unwrap().passed);
        // One response header lets the page read it; the JSON PUT still needs a preflight answer.
        let allowed=STARTER.replace("    response.setHeader('Content-Type','application/json');\n","    response.setHeader('Access-Control-Allow-Origin',process.env.PAGE_ORIGIN);\n    response.setHeader('Content-Type','application/json');\n");
        let report=super::check(&task,&allowed).await.unwrap();
        assert!(report.passed,"{}",serde_json::to_string(&report).unwrap());
        let run=super::run(&task,&allowed,"").await.unwrap();
        assert!(run.stdout.contains("[API 출처 서버] OPTIONS /api/notes · Origin: 페이지 출처")&&run.stdout.contains("저장 실패"),"{}",run.stdout);
        // A plain run prints the outside-the-browser request too, without grading it.
        assert!(run.stdout.contains("[API 출처 서버] GET /api/notes · Origin: 없음 → 200\n[브라우저 밖 요청] GET /api/notes → 200 [\"첫 메모\"]")&&!run.stdout.contains("브라우저 검사"),"{}",run.stdout);
    }

    #[test]
    fn an_api_file_must_be_a_web_practice_cjs_file() {
        let mut bad=task(serde_json::json!([{"kind":"log","pattern":"GET"}]));
        bad.web_api="index.html".into();
        assert!(bad.validate_web_api().is_err());
        let mut missing=task(serde_json::json!([{"kind":"log","pattern":"GET"}]));
        missing.web_api="other.cjs".into();
        assert!(missing.validate_web_api().is_err());
        let mut java=task(serde_json::json!([]));
        java.language=crate::repository_course::TaskLanguage::Java;
        assert!(java.validate_web_api().is_err());
        assert_eq!(task(serde_json::json!([])).editor_language(),"javascript");
    }
}

#[cfg(test)]
mod quoted_web_output_tests {
    #[tokio::test]
    async fn quoted_empty_text_is_checked_after_a_reload() {
        let task:crate::repository_course::Task=serde_json::from_value(serde_json::json!({
            "id":"quote-probe","title":"빈 글","goal":"표시된 글을 확인해요.","language":"web",
            "starter_code":"", "solution":"", "entry_file":"index.html",
            "web_checks":[{"kind":"reload"},{"kind":"text","selector":"output","pattern":"^\"\"$"}]
        })).unwrap();
        let result=super::check(&task,"<output>\"\"</output>").await.unwrap();
        assert!(result.passed,"{}",serde_json::to_string(&result).unwrap());
    }
}

async fn check_sql(task:&Task,source:&str)->Result<TestReport,String> {
    let mut cases=vec![];
    for test in &task.tests {
        let result=crate::sql_practice::execute(&task.files,source).await?;
        let passed=result.success&&result.stdout.trim_end_matches('\n')==test.expected.trim_end_matches('\n');
        cases.push(TestCaseResult{input:"준비된 표".into(),expected:test.expected.clone(),stdout:result.stdout,stderr:result.stderr,passed,state:result.state});
    }
    if cases.iter().all(|case|case.passed) {
        for (index,variation) in task.variations.iter().enumerate() {
            let mut files=task.files.clone();files.extend(variation.files.clone());
            for (key,value) in &variation.values {files.insert(format!("{key}.sql"),value.clone());}
            let result=crate::sql_practice::execute(&files,source).await?;
            let passed=result.success&&result.stdout.trim_end_matches('\n')==variation.expected.trim_end_matches('\n');
            cases.push(TestCaseResult{input:format!("바꾼 표 {}",index+1),expected:variation.expected.clone(),stdout:result.stdout,stderr:result.stderr,passed,state:result.state});
        }
    }
    Ok(TestReport{passed:!cases.is_empty()&&cases.iter().all(|case|case.passed),cases})
}

#[cfg(test)]
mod prepared_variation_shadow_tests {
    fn reference_task()->crate::repository_course::Task {
        let lesson:crate::repository_course::Lesson=serde_json::from_str(include_str!("../courses/redesigned/java-references.json")).unwrap();
        lesson.tasks.into_iter().find(|t|t.id=="stp_8b3e5a19-4c72-4d06-a9f1-2e6c7b04d38f").unwrap()
    }

    #[tokio::test]
    async fn a_local_named_like_the_prepared_variable_does_not_steal_the_changed_value() {
        // Reported: naming copy's local box `a` made every changed run print 7 for a.count.
        let task=reference_task();
        let shadowing=task.solution.replace("return new Box(original.count);","Box a = new Box(original.count);\n        return a;");
        assert_ne!(shadowing,task.solution);
        let report=super::check(&task,&shadowing).await.unwrap();
        assert!(report.passed,"{}",serde_json::to_string(&report).unwrap());
        let wrong=shadowing.replace("return a;","return original;");
        assert!(!super::check(&task,&wrong).await.unwrap().passed);
        assert!(!super::check(&task,&task.starter_code).await.unwrap().passed);
        assert!(super::check(&task,&task.solution).await.unwrap().passed);
    }
}
