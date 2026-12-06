// A step that serves its page and an API from two loopback origins (task `web_api`) needs lesson
// schema 5, so a player without that runner refuses the lesson instead of opening a step it cannot grade.
use molip_quest::repository_course::Lesson;

fn cors_lesson() -> serde_json::Value {
    serde_json::from_str(include_str!("../courses/redesigned/cors-origins.json")).unwrap()
}

fn parse(value: &serde_json::Value) -> Result<Lesson, String> {
    let lesson: Lesson = serde_json::from_value(value.clone()).map_err(|e| e.to_string())?;
    lesson.validate()?;
    Ok(lesson)
}

#[test]
fn the_cors_lesson_is_schema_five_and_every_server_step_names_its_api_file() {
    let lesson = parse(&cors_lesson()).unwrap();
    assert_eq!(lesson.schema_version, 5);
    assert_eq!(lesson.tasks.len(), 5);
    for task in &lesson.tasks {
        assert_eq!(task.web_api, "server.cjs", "{}", task.title);
        task.validate_web_api().unwrap();
        // Graded by the browser and the servers' log, never by a stdin/stdout test.
        assert!(task.tests.is_empty() && !task.web_checks.is_empty(), "{}", task.title);
    }
}

#[test]
fn schema_five_and_web_api_come_together() {
    let mut older = cors_lesson();
    older["schema_version"] = 2.into();
    assert!(parse(&older).unwrap_err().contains("수업 형식 5"));

    let mut without_api = cors_lesson();
    for task in without_api["tasks"].as_array_mut().unwrap() {
        task.as_object_mut().unwrap().remove("web_api");
    }
    assert!(parse(&without_api).unwrap_err().contains("수업 형식 5"));
}
