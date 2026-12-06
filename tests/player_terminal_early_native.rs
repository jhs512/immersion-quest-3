#![cfg(all(feature="desktop",debug_assertions))]
#[allow(dead_code)]
#[path="support/native_player.rs"] mod native_player;
/// Issue #13: macOS CI stopped on a student terminal whose mount script ran before App's page runtime
/// effect had installed the terminal bridge ("undefined is not an object (evaluating
/// 'window.mq3GitTerminal.mount')"). Effects run only once no task or render is pending, so a busy
/// startup can delay them past the first lesson. This holds that effect back on purpose.
#[test]
#[ignore="Requires an interactive native desktop"]
fn first_git_terminal_is_ready_while_the_page_runtime_effect_is_pending(){
    let session=molip_quest::pilot_session::PilotSession::new().unwrap();
    let mut command=std::process::Command::new(env!("CARGO_BIN_EXE_molip-quest"));
    native_player::configure(&session,&mut command,"terminal-early");
    command.env("MOLIP_PILOT_SELF_TEST","terminal-early").env("MOLIP_PILOT_HOLD_PAGE_RUNTIME_MS","60000");
    let status=native_player::wait(&mut command.spawn().unwrap(),180,"terminal-early");
    let log=std::fs::read_to_string(session.directory().join("terminal-early.log")).unwrap_or_default();
    std::fs::write("target/pilot-terminal-early-native.log",&log).unwrap();
    let result:serde_json::Value=serde_json::from_str(&std::fs::read_to_string("target/pilot-native-result.json").unwrap()).unwrap();
    std::fs::copy("target/pilot-native-result.json","target/pilot-terminal-early-native-result.json").unwrap();
    let marks=log.lines().filter(|line|line.starts_with("practice terminal ")||line.starts_with("app ")).collect::<Vec<_>>().join("\n");
    assert!(status.success()&&result["passed"]==true,"{result}\n{marks}");
}
