use molip_quest::{
    bundled_courses, lesson_runner,
    repository_course::{CourseManifest, Lesson},
    task_interaction::Interaction,
};
use sha2::{Digest, Sha256};
use std::collections::HashSet;

#[tokio::test]
async fn offline_course_checks_every_answer_and_retry() {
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
    let mut ids = Sha256::new();
    ids.update(&course.id);
    let mut seen = HashSet::new();
    for (reference, title) in course.lessons.iter().zip(titles) {
        let lesson = Lesson::parse(
            bundled_courses::lesson_source(reference).unwrap(),
            reference,
        )
        .unwrap();
        ids.update(&lesson.id);
        assert_eq!(lesson.title, title);
        assert!(lesson.chapters.len() >= 2);
        let key = reference.revision.strip_suffix("-2").unwrap();
        let cases: serde_json::Value = serde_json::from_str(
            &std::fs::read_to_string(format!("tests/lesson-cases/{key}.json")).unwrap(),
        )
        .unwrap();
        for (index, task) in lesson.tasks.into_iter().enumerate() {
            ids.update(&task.id);
            assert!(seen.insert(task.id.clone()));
            assert!(!task.retry_hint.is_empty() && !task.narration.is_empty());
            let Interaction::Fill { accepted } = task.interaction.as_ref().unwrap() else {
                panic!("expected written practice: {}", task.title);
            };
            let replacement = &cases["reject"][index]["replacements"][0];
            assert_eq!(replacement[0], task.solution);
            let wrong = replacement[1].as_str().unwrap();
            assert_ne!(wrong, "오답");
            for attempt in ["", "a", "b", wrong] {
                assert!(
                    !lesson_runner::check(&task, attempt).await.unwrap().passed,
                    "{}",
                    task.title
                );
            }
            for attempt in accepted {
                assert!(
                    lesson_runner::check(&task, attempt).await.unwrap().passed,
                    "{}",
                    task.title
                );
            }
        }
    }
    assert_eq!(seen.len(), 211);
    // Course, lesson and required step IDs in the order shipped with build 219.
    assert_eq!(
        format!("{:x}", ids.finalize()),
        "91662d4b09256b2fdd2b2857c73281ca16e569e0cf8db290f66440bf50e65839"
    );
}
