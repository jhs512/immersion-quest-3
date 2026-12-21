use molip_quest::{bundled_courses, lesson_runner, repository_course::{CourseManifest, Lesson}, task_interaction::Interaction};
use std::collections::HashSet;

#[tokio::test]
async fn offline_course_checks_every_answer_and_retry() {
    let repo = "jhs512/mq3-course-redesigned-backend-advanced";
    assert!(bundled_courses::REPOSITORIES.contains(&repo));
    let course = CourseManifest::parse(bundled_courses::course_source(repo).unwrap()).unwrap();
    assert_eq!(course.title, "백엔드 심화");
    let titles = ["카프카 기초", "스프링 카프카 기초", "엘라스틱서치 기초", "스프링 엘라스틱서치", "쿠버네티스 실습", "주문 한 건이 정산되기까지"];
    assert_eq!(course.lessons.len(), titles.len());
    let mut seen = HashSet::new();
    for (reference, title) in course.lessons.iter().zip(titles) {
        let lesson = Lesson::parse(bundled_courses::lesson_source(reference).unwrap(), reference).unwrap();
        assert_eq!(lesson.title, title);
        assert!(lesson.chapters.len() >= 2);
        for task in lesson.tasks {
            assert!(seen.insert(task.id.clone()));
            assert!(!task.retry_hint.is_empty() && !task.narration.is_empty());
            let wrong = match task.interaction.as_ref().unwrap() {
                Interaction::Choice { options, answer } => {
                    assert_eq!(options.len(), 2);
                    assert_ne!(options[0].text, options[1].text);
                    options.iter().find(|o| &o.id != answer).unwrap().id.as_str()
                }
                Interaction::Fill { .. } => "오답",
                _ => panic!("missing answer case"),
            };
            for attempt in [&task.starter_code[..], wrong, &task.solution] {
                let report = lesson_runner::check(&task, attempt).await.unwrap();
                assert_eq!(report.passed, attempt == task.solution, "{}", task.title);
            }
        }
    }
    assert_eq!(seen.len(), 211);
}
