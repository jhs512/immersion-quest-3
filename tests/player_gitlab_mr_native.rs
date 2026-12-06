#![cfg(all(feature="desktop",debug_assertions))]
#[allow(dead_code)]
#[path="support/native_player.rs"] mod native_player;

/// Issue #19: the whole GitLab MR lesson in the real player, each step's 제출 enabled and passing.
#[test]
#[ignore="Requires an interactive desktop, Docker and the owned local GitLab"]
fn gitlab_mr_lesson_submits_every_step_in_the_real_player() {
    let session=molip_quest::pilot_session::PilotSession::new().unwrap();
    let mut command=std::process::Command::new(env!("CARGO_BIN_EXE_molip-quest"));
    native_player::configure(&session,&mut command,"gitlab-mr");
    command.env("MOLIP_PILOT_SELF_TEST","gitlab-mr");
    // One owned GitLab per machine: reuse the regular lab state rather than start a second container.
    if let Some(state)=std::env::var_os("MQ3_GITLAB_STATE") {command.env("MQ3_GITLAB_STATE",state);}
    let status=native_player::wait(&mut command.spawn().unwrap(),5400,"gitlab-mr");
    let raw=std::fs::read_to_string("target/pilot-native-result.json").unwrap();
    let result:serde_json::Value=serde_json::from_str(&raw).unwrap();
    let log=std::fs::read_to_string(session.directory().join("gitlab-mr.log")).unwrap_or_default();
    // Per-step timings and readiness, kept with the result as evidence.
    println!("{log}");
    assert!(status.success()&&result["passed"]==true,"{result}\n{log}");
    assert_eq!(result["checked"].as_array().unwrap().len(),10);
}
