//! Local release test. Needs the three previous commits, unavailable in shallow CI.
use molip_quest::{bundled_courses, content_updates, github_player::Github, issue_progress::*};
#[test]
#[ignore = "requires full git history of builds 219, 220 and 221"]
fn installed_219_to_221_upgrade_without_reusing_quiz_success() {
    std::env::set_var("MOLIP_PILOT", "1");
    let store = content_updates::installed_store().unwrap();
    let repo = "jhs512/mq3-course-redesigned-backend-advanced";
    for (commit, manifest) in [
        ("1c168462",include_str!("../tools/backend_advanced/build221.json")),
        (
            "3d390ff6",
            include_str!("../tools/backend_advanced/build219.json"),
        ),
        (
            "c92f6885",
            include_str!("../tools/backend_advanced/build220.json"),
        ),
    ] {
        let old = store
            .prepare(repo, manifest, |reference| {
                let key = reference.revision.rsplit_once('-').unwrap().0;
                let out = std::process::Command::new("git")
                    .args(["show", &format!("{commit}:courses/redesigned/{key}.json")])
                    .output()
                    .unwrap();
                assert!(out.status.success());
                Ok(String::from_utf8(out.stdout).unwrap())
            })
            .unwrap();
        store.apply(&old).unwrap();
        let current = Github::new().installed_course(repo).unwrap();
        assert_eq!(current.lessons.len(), 6);
        let active = store.active(repo).unwrap().unwrap();
        for (before, after) in old.course().lessons.iter().zip(&current.lessons) {
            assert_eq!(before.id, after.id);
            assert!(after.revision.ends_with("-4"));
            let lesson = old.lesson(before).unwrap();
            let new = active.lesson(after).unwrap();
            let key = ProgressKey {
                user_id: 42,
                course_id: current.id.clone(),
                lesson_id: before.id.clone(),
            };
            let mut events = vec![];
            for id in lesson.required_tasks() {
                let mut event = LearningEvent::new(
                    key.clone(),
                    &before.revision,
                    StudyMode::Full,
                    "old",
                    EventKind::Attempt,
                );
                event.task_id = Some(id);
                event.passed = true;
                events.push(event);
            }
            let mut completed = LearningEvent::new(
                key,
                &before.revision,
                StudyMode::Full,
                "old",
                EventKind::Completed,
            );
            completed.required = lesson.required_tasks();
            events.push(completed);
            let status = status(&events, &after.revision, &new.required_tasks());
            assert!(status.completed);
            if commit!="1c168462" || new.required_tasks()!=lesson.required_tasks(){assert!(!status.current);}
            assert_eq!(status.full_completions, 1);
            assert!(bundled_courses::lesson_source(after).is_some());
        }
    }
}
