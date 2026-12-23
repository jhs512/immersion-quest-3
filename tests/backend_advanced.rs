use molip_quest::{
    bundled_courses, lesson_runner, live_lab,
    repository_course::TaskLanguage,
    repository_course::{CourseManifest, Lesson},
};
use sha2::{Digest, Sha256};
use std::collections::HashSet;

#[tokio::test]
async fn live_course_never_grades_answers_or_reuses_quiz_completions() {
    let repo = "jhs512/mq3-course-redesigned-backend-advanced";
    assert!(bundled_courses::REPOSITORIES.contains(&repo));
    let course = CourseManifest::parse(bundled_courses::course_source(repo).unwrap()).unwrap();
    assert_eq!(course.title, "백엔드 심화");
    let titles = [
        "카프카 기초",
        "스프링 카프카 기초",
        "엘라스틱서치 기초",
        "스프링 엘라스틱서치",
        "쿠버네티스 기초",
        "주문 한 건이 정산되기까지",
    ];
    assert_eq!(course.lessons.len(), titles.len());
    let old: serde_json::Value =
        serde_json::from_str(include_str!("../tools/backend_advanced/build220.json")).unwrap();
    let ids: serde_json::Value =
        serde_json::from_str(include_str!("../tools/backend_advanced/ids.json")).unwrap();
    assert_eq!(old["id"], course.id);
    let mut seen = HashSet::new();
    for (index, (reference, title)) in course.lessons.iter().zip(titles).enumerate() {
        assert_eq!(old["lessons"][index]["id"], reference.id);
        assert!(reference.revision.ends_with(
            if matches!(
                reference.title.as_str(),
                "쿠버네티스 기초" | "주문 한 건이 정산되기까지"
            ) {
                "-4"
            } else {
                "-5"
            }
        ));
        let raw = bundled_courses::lesson_source(reference).unwrap();
        let lesson = Lesson::parse(raw, reference).unwrap();
        assert_eq!(lesson.title, title);
        let mut other = reference.clone();
        let changed = format!("{raw} ");
        other.sha256 = format!("{:x}", Sha256::digest(&changed));
        assert!(Lesson::parse(&changed, &other).is_err());
        for task in lesson.tasks {
            assert!(seen.insert(task.id.clone()));
            assert_eq!(task.language, TaskLanguage::Live);
            assert!(
                task.checker.is_none() && task.interaction.is_none() && task.solution.is_empty()
            );
            assert!(task.required && live_lab::known_step(&task.id) && !task.retry_hint.is_empty());
            for input in ["", "a", "true", "SUCCESS"] {
                assert!(lesson_runner::check(&task, input).await.is_err());
            }
        }
    }
    let prior: Vec<_> = ids
        .as_object()
        .unwrap()
        .iter()
        .filter(|(key, _)| key.starts_with("stp/") && !key.contains("/live/"))
        .collect();
    assert_eq!(prior.len(), 211);
    for (_, id) in prior {
        assert!(!seen.contains(id.as_str().unwrap()));
    }
}

#[test]
fn installed_quiz_pins_never_roll_the_app_back() {
    use molip_quest::content_updates::SnapshotStore;
    let dir = tempfile::tempdir().unwrap();
    let store = SnapshotStore::new(dir.path());
    for raw in [
        include_str!("../tools/backend_advanced/build219.json"),
        include_str!("../tools/backend_advanced/build220.json"),
    ] {
        let legacy = CourseManifest::parse(raw).unwrap();
        assert!(bundled_courses::quiz_snapshot(&legacy));
        let next = bundled_courses::prepare_update(&store, &legacy.repository, raw, |_| {
            panic!("quiz download")
        })
        .unwrap();
        assert!(next.course().lessons.iter().all(|r| r.revision.ends_with(
            if matches!(
                r.title.as_str(),
                "쿠버네티스 기초" | "주문 한 건이 정산되기까지"
            ) {
                "-4"
            } else {
                "-5"
            }
        )));
        store.apply(&next).unwrap();
        let active = store.active(&legacy.repository).unwrap().unwrap();
        assert_eq!(next.fingerprint(), active.fingerprint());
        assert!(!bundled_courses::quiz_snapshot(active.course()));
    }
}
