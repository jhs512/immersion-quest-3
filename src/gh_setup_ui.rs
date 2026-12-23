use dioxus::prelude::*;

fn command(text:&str) {
    document::eval(&format!("window.mq3SetupTerminal?.command({});",serde_json::to_string(text).unwrap()));
}

#[component]
pub fn GhSetup(message:String,checking:bool,onretry:EventHandler<()>,#[props(default)] reconnecting:bool,#[props(default)] signed_out:bool)->Element {
    let mut ready=use_signal(||false);
    if checking {return rsx!{section {class:"gh-checking",role:"status",h2 {"GitHub 연결을 확인하고 있어요"}p {"설치된 gh의 로그인 상태를 확인해요."}}};}
    rsx!{
        section {class:"gh-setup-card",aria_label:"GitHub CLI 준비",
            div {class:"gh-setup-intro",p {class:"gh-setup-kicker","GITHUB CLI"}h2 {if signed_out {"다시 쓰려면 로그인하고 연결하세요"}else if reconnecting {"GitHub에 다시 로그인하세요"}else{"여기서 준비하고 바로 시작해요"}}
                p {if signed_out {"「GitHub 다시 로그인」을 눌러야 로그인이 시작돼요. 그다음 「다시 연결」을 누르세요."}else if reconnecting {"로그인이 만료되면 새 수업을 받을 수 없어요. 아래에서 다시 로그인하세요."}else{"아래 터미널에서 gh를 설치하고 로그인하세요."}}
                p {"GitHub 승인은 브라우저에서 진행해요."}
            }
            div {class:"gh-setup-commands",
                if !reconnecting {button {disabled:!ready(),onclick:move |_|command(if cfg!(windows){"winget install --id GitHub.cli --exact --source winget"}else if cfg!(target_os="macos"){"brew install gh"}else{"sudo apt install gh"}),"1 · gh 설치"}}
                button {disabled:!ready(),onclick:move |_|command("gh auth login --hostname github.com --git-protocol https --web"),if reconnecting {"GitHub 다시 로그인"}else{"2 · GitHub 로그인"}}
                button {disabled:!ready(),onclick:move |_|command("gh auth status --hostname github.com"),"로그인 상태 확인"}
            }
            div {class:"gh-terminal-frame",
                div {class:"gh-terminal-heading",span {"이 컴퓨터의 터미널"}span {"직접 입력할 수 있어요"}}
                EmbeddedSetupTerminal {onready:move |value|ready.set(value)}
            }
            p {class:"gh-setup-help",if signed_out {"gh에 다른 계정이 로그인돼 있으면 「다시 연결」이 그 계정으로 연결해요."}else if reconnecting {"로그인이 계속 실패하면 GH_TOKEN·GITHUB_TOKEN 환경변수도 확인하세요."}else{"이미 gh가 있으면 로그인부터 진행하세요. 질문에는 터미널에서 직접 답하면 돼요."}}
            div {class:"gh-setup-footer",
                a {href:"https://cli.github.com/",target:"_blank",rel:"noopener noreferrer","gh 설치 안내"}
                button {class:"primary",onclick:move |_|onretry.call(()),if signed_out {"다시 연결"}else{"준비 완료 · 연결 확인"}}
            }
            if !message.is_empty() {details {class:"gh-setup-error",summary {"연결 확인 내용"}pre {"{message}"}}}
        }
    }
}

#[cfg(not(target_os="android"))]
#[component]
pub(crate) fn EmbeddedSetupTerminal(onready:EventHandler<bool>,#[props(default)] lab:Option<std::path::PathBuf>,#[props(default)] onobserved:Option<EventHandler<()>>)->Element {
    use base64::Engine;
    use molip_quest::setup_terminal::SetupTerminal;

    #[derive(serde::Deserialize)]
    struct Input {kind:String,#[serde(default)] data:String,#[serde(default)] rows:u16,#[serde(default)] cols:u16}
    let local=use_hook(LiveShell::default);
    let shared=if lab.is_some(){use_context::<LiveShell>()}else{local};
    let terminal=shared.0.clone();
    let keep=lab.is_some();
    let mut error=use_signal(String::new);
    let cleanup=terminal.clone();
    use_drop(move ||{
        if !keep {let shell=cleanup.lock().unwrap_or_else(|e|e.into_inner()).take();
        // ConPTY may drain pending output while closing. Never hold the UI thread there.
        if let Some(shell)=shell {std::thread::spawn(move ||drop(shell));}}
        document::eval("window.mq3SetupTerminal?.dispose()");
    });
    use_future(move ||{
        let terminal=terminal.clone();
        let shared=shared.clone();let lab=lab.clone();
        async move {
            let live=lab.is_some();
            let kind=lab.as_ref().is_some_and(|p|p.ends_with("kubernetes-lab"));
            let mut receiver=shared.1.lock().await;
            if terminal.lock().unwrap().is_none(){
            let opened=tokio::task::spawn_blocking(move||match lab{Some(path)=>SetupTerminal::open_live(&path),None=>SetupTerminal::open()}).await;
            let (mut shell,output)=match opened {
                Ok(Ok(pair))=>pair,
                Ok(Err(e))=>{error.set(format!("터미널을 열지 못했어요. {e}"));return;},
                Err(e)=>{error.set(format!("터미널을 열지 못했어요. {e}"));return;},
            };
            if live && kind {
                let setup=if cfg!(windows){r#"$lab=Get-Content cluster-name.txt; $port=Get-Content port.txt; function mqk {kubectl --kubeconfig $env:KUBECONFIG --context "kind-$lab" @args}"#}
                else{r#"lab=$(cat cluster-name.txt); port=$(cat port.txt); mqk(){ kubectl --kubeconfig "$KUBECONFIG" --context "kind-$lab" "$@"; }"#};
                let _=shell.input(&format!("{setup}\r"));
            }
            *terminal.lock().unwrap_or_else(|e|e.into_inner())=Some(shell);
            *receiver=Some(output);
            }
            let Some(output)=receiver.as_mut() else{return};

            let mut bridge=document::eval("(async()=>{await new Promise(done=>window.mq3SetupTerminal.mount(event=>dioxus.send(event),done));})()");
            let input_terminal=terminal.clone();
            spawn(async move {
                while let Ok(event)=bridge.recv::<Input>().await {
                    let mut guard=input_terminal.lock().unwrap_or_else(|e|e.into_inner());
                    let Some(shell)=guard.as_mut() else{break};
                    match event.kind.as_str() {
                        "input"=>{let _=shell.input(&event.data);},
                        "resize"=>{let _=shell.resize(event.rows,event.cols);},
                        _=>{},
                    }
                }
            });
            // Replaying ConPTY's cursor/device queries would send a second reply
            // into the running program and consume the next keystroke.
            let history:Vec<u8>=shared.2.lock().unwrap().iter().flatten().copied().collect();
            if !history.is_empty(){
                let queries=regex::bytes::Regex::new(r"\x1b\[[0-9;?>]*[cn]|\x1b\][^\x07\x1b]*;\?(?:\x07|\x1b\\)").unwrap();
                let encoded=base64::engine::general_purpose::STANDARD.encode(queries.replace_all(&history,b"".as_slice()));
                document::eval(&format!("window.mq3SetupTerminal?.write('{encoded}')"));
            }
            let receipt=shared.observation();
            let modified=||receipt.as_ref()?.metadata().ok()?.modified().ok();
            let mut last=modified();
            onready.call(true);
            while let Some(bytes)=output.recv().await {
                if let Some(handler)=onobserved {
                    let now=modified();
                    if now.is_some()&&last!=now{handler.call(());}
                    last=now;
                }
                if live {let mut history=shared.2.lock().unwrap();history.push_back(bytes.clone());if history.len()>96{history.pop_front();}}
                let encoded=base64::engine::general_purpose::STANDARD.encode(bytes);
                document::eval(&format!("window.mq3SetupTerminal?.write('{encoded}')"));
            }
            onready.call(false);
            terminal.lock().unwrap_or_else(|e|e.into_inner()).take();
            error.set("터미널이 종료됐어요. 다시 열어 주세요.".into());
        }
    });
    rsx!{div {id:"gh-setup-terminal",aria_label:"터미널",style:"height:100%;min-height:220px"}
        if !error().is_empty() {p {class:"gh-terminal-error",role:"status","{error}"}}
    }
}

#[cfg(target_os="android")]
#[component]
pub(crate) fn EmbeddedSetupTerminal(onready:EventHandler<bool>,#[props(default)] lab:Option<std::path::PathBuf>,#[props(default)] onobserved:Option<EventHandler<()>>)->Element {
    rsx!{p {"터미널은 데스크톱 앱에서 사용할 수 있어요."}}
}

#[cfg(not(target_os="android"))]
#[derive(Default,Clone)]
pub(crate) struct LiveShell(
    std::sync::Arc<std::sync::Mutex<Option<molip_quest::setup_terminal::SetupTerminal>>>,
    std::sync::Arc<tokio::sync::Mutex<Option<tokio::sync::mpsc::Receiver<Vec<u8>>>>>,
    std::sync::Arc<std::sync::Mutex<std::collections::VecDeque<Vec<u8>>>>,
);
#[cfg(not(target_os="android"))]
impl LiveShell{
    pub fn observation(&self)->Option<std::path::PathBuf>{self.0.lock().ok()?.as_ref()?.observation.as_ref().map(|d|d.path().join("observed.json"))}
    pub fn stop(&self){
        if let Some(shell)=self.0.lock().unwrap().take(){std::thread::spawn(move||drop(shell));}
        self.2.lock().unwrap().clear();
    }
}

#[cfg(target_os="android")]
#[derive(Default,Clone)]
pub(crate) struct LiveShell;
#[cfg(target_os="android")]
impl LiveShell {pub fn observation(&self)->Option<std::path::PathBuf>{None} pub fn stop(&self){}}
