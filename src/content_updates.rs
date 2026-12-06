//! A complete validated course snapshot is the unit of content installation.
//! Preparing a candidate never changes the installed snapshot or learning records.
use crate::repository_course::{CourseManifest,Lesson,LessonRef};
use serde::{Deserialize,Serialize};
use std::{collections::{BTreeMap,HashSet},path::{Path,PathBuf},io::Write};
use sha2::{Digest,Sha256};

#[derive(Clone,Debug,PartialEq)]
pub struct Snapshot { course:CourseManifest, lessons:BTreeMap<String,Lesson>, document:StoredSnapshot }
#[derive(Clone,Debug,Deserialize,Serialize,PartialEq)]
struct StoredSnapshot { repository:String, course:String, lessons:BTreeMap<String,String>, #[serde(default)] remote:bool }
#[derive(Clone,Debug,Default,PartialEq)]
pub struct ContentChanges { pub added:Vec<String>, pub removed:Vec<String>, pub modified:Vec<String> }
impl Snapshot {
    pub fn is_remote(&self)->bool {self.document.remote}
    /// The pinned document, also for a lesson only a newer app opens, so an update reuses it.
    /// Compared by pin, not the whole reference: installed prerequisites may omit skipped lessons.
    pub fn lesson_source(&self,reference:&LessonRef)->Option<&str> {
        let same=|pinned:&&LessonRef|pinned.id==reference.id&&pinned.repository==reference.repository
            &&pinned.revision==reference.revision&&pinned.sha256==reference.sha256;
        if !self.course.lessons.iter().chain(&self.course.unsupported_lessons).any(|pinned|same(&pinned)) {return None}
        self.document.lessons.get(&reference.id).map(String::as_str)
    }
    /// Published lessons this app cannot open; they wait in the stored snapshot for a newer app.
    pub fn unsupported_lessons(&self)->&[LessonRef] { &self.course.unsupported_lessons }
    pub(crate) fn packaged(mut self)->Self {self.document.remote=false;self}
    pub fn course(&self)->&CourseManifest { &self.course }
    pub fn lesson(&self,reference:&LessonRef)->Option<&Lesson> {
        self.course.lessons.iter().find(|installed|*installed==reference)?;
        self.lessons.get(&reference.id)
    }
    pub fn history(&self)->Vec<crate::change_history::HistoryRow> {
        use crate::change_history::HistoryRow;
        let mut rows=self.course.change_history.iter().map(|entry|HistoryRow{origin:self.course.title.clone(),entry:entry.clone()}).collect::<Vec<_>>();
        for lesson in self.lessons.values() {rows.extend(lesson.change_history.iter().map(|entry|HistoryRow{origin:lesson.title.clone(),entry:entry.clone()}));}
        rows.sort_by(|a,b|b.entry.at.cmp(&a.entry.at).then_with(||a.origin.cmp(&b.origin)).then_with(||a.entry.summary.cmp(&b.entry.summary)));
        rows
    }
    pub fn changes_from(&self,previous:&Snapshot)->ContentChanges {
        let tasks=|snapshot:&Snapshot| snapshot.lessons.values().flat_map(|lesson|lesson.tasks.iter().map(move|task|((lesson.id.clone(),task.id.clone()),task.clone()))).collect::<BTreeMap<_,_>>();
        let before=tasks(previous); let after=tasks(self);
        let id=|key:&(String,String)|key.1.clone();
        ContentChanges {
            added:after.keys().filter(|key|!before.contains_key(*key)).map(id).collect(),
            removed:before.keys().filter(|key|!after.contains_key(*key)).map(id).collect(),
            modified:after.iter().filter(|(key,value)|before.get(*key).is_some_and(|old|old!=*value)).map(|(key,_)|id(key)).collect(),
        }
    }
    /// Skipped lessons count only when present, so a snapshot without them keeps its old fingerprint
    /// and a new pin of a skipped lesson is still a change worth storing.
    pub fn fingerprint(&self)->String {
        let bytes=if self.course.unsupported_lessons.is_empty() {serde_json::to_vec(&(&self.course,&self.lessons))}
            else {serde_json::to_vec(&(&self.course,&self.lessons,&self.course.unsupported_lessons))};
        format!("{:x}",Sha256::digest(bytes.expect("snapshot serialization")))
    }
}
/// Shown when every lesson of a course needs a newer app.
pub const NEEDS_NEWER_APP:&str="이 코스의 수업은 새 앱에서 열려요. 앱을 업데이트하세요.";
#[derive(Clone)]
pub struct SnapshotStore { root:PathBuf }
impl SnapshotStore {
    pub fn new(root:impl AsRef<Path>)->Self { Self{root:root.as_ref().to_owned()} }
    fn path(&self,repository:&str)->Result<PathBuf,String> {
        if !crate::repository_course::valid_repository(repository) {return Err("코스 저장소를 확인하세요.".into())}
        Ok(self.root.join(format!("{:x}.json",Sha256::digest(repository.as_bytes()))))
    }
    pub fn prepare(&self,repository:&str,raw:&str,mut fetch:impl FnMut(&LessonRef)->Result<String,String>)->Result<Snapshot,String> {
        self.path(repository)?;
        let mut course=CourseManifest::parse(raw)?;
        if course.repository!=repository {return Err("코스의 저장소 식별자가 맞지 않아요.".into())}
        let mut lessons=BTreeMap::new();
        let mut documents=BTreeMap::new();
        let mut resource_codes=HashSet::new();
        let mut unsupported=Vec::new();
        for reference in &course.lessons {
            let document=fetch(reference)?;
            // A lesson made for a newer app is set aside, not a reason to refuse the whole course.
            // Its pinned bytes stay in the stored snapshot so the updated app opens it at once.
            if Lesson::needs_newer_app(&document,reference) {
                unsupported.push(reference.clone());
                documents.insert(reference.id.clone(),document);
                continue;
            }
            let lesson=Lesson::parse(&document,reference)?;
            // Schema 1 used lesson-local task names; stable schema 2 codes are global.
            if lesson.schema_version>=2 {
                for chapter in &lesson.chapters {
                    let codes=std::iter::once(&chapter.id).chain(chapter.units.iter().flat_map(|unit|
                        std::iter::once(&unit.id).chain(unit.steps.iter().map(|step|&step.id))));
                    for code in codes {
                        if !resource_codes.insert(code.clone()) {return Err("수업 사이에 중복된 리소스 코드가 있어요.".into())}
                    }
                }
            }
            lessons.insert(reference.id.clone(),lesson);
            documents.insert(reference.id.clone(),document);
        }
        if !unsupported.is_empty() {
            if unsupported.len()==course.lessons.len() {return Err(NEEDS_NEWER_APP.into())}
            let skipped=unsupported.iter().map(|reference|reference.id.clone()).collect::<HashSet<_>>();
            course.lessons.retain(|reference|!skipped.contains(&reference.id));
            for reference in &mut course.lessons {reference.prerequisites.retain(|id|!skipped.contains(id));}
            course.lesson_previews.retain(|id,_|!skipped.contains(id));
            course.unsupported_lessons=unsupported;
        }
        Ok(Snapshot{course,lessons,document:StoredSnapshot{repository:repository.into(),course:raw.into(),lessons:documents,remote:true}})
    }
    pub fn active(&self,repository:&str)->Result<Option<Snapshot>,String> {
        let raw=match std::fs::read(self.path(repository)?) {Ok(raw)=>raw,Err(e) if e.kind()==std::io::ErrorKind::NotFound=>return Ok(None),Err(e)=>return Err(e.to_string())};
        let stored:StoredSnapshot=serde_json::from_slice(&raw).map_err(|e|e.to_string())?;
        if stored.repository!=repository {return Err("저장된 코스 식별자가 맞지 않아요.".into())}
        self.prepare(repository,&stored.course,|reference|stored.lessons.get(&reference.id).cloned().ok_or_else(||"저장된 수업이 없어요.".into())).map(|mut snapshot|{snapshot.document.remote=stored.remote;Some(snapshot)})
    }
    pub fn remove(&self,repository:&str)->Result<(),String> {
        match std::fs::remove_file(self.path(repository)?) { Ok(())=>Ok(()),Err(e) if e.kind()==std::io::ErrorKind::NotFound=>Ok(()),Err(e)=>Err(e.to_string()) }
    }
    pub fn apply(&self,candidate:&Snapshot)->Result<(),String> {
        let path=self.path(&candidate.course.repository)?;
        if self.active(&candidate.course.repository)?.is_some_and(|current|current.course.id!=candidate.course.id) {
            return Err("코스의 고유 코드가 바뀌었어요. 새 코스로 추가하세요.".into())
        }
        std::fs::create_dir_all(&self.root).map_err(|e|e.to_string())?;
        let mut temporary=tempfile::NamedTempFile::new_in(&self.root).map_err(|e|e.to_string())?;
        serde_json::to_writer(&mut temporary,&candidate.document).map_err(|e|e.to_string())?;
        temporary.flush().map_err(|e|e.to_string())?;
        temporary.as_file().sync_all().map_err(|e|e.to_string())?;
        temporary.persist(path).map_err(|e|e.to_string())?;
        Ok(())
    }
}

pub fn installed_store()->Result<SnapshotStore,String> { Ok(SnapshotStore::new(crate::data_dir()?.join("content-snapshots"))) }

#[cfg(test)]
mod tests {
    use super::*;
    use crate::repository_course::LESSON_SCHEMA_MAX;
    use sha2::{Digest,Sha256};

    const JAVA:&str="jhs512/mq3-course-redesigned-java-backend";

    /// The packaged Java course with its first lesson (a prerequisite and previewed lesson) rewritten
    /// as a lesson for a newer app. Returns the course text and the pinned lesson documents.
    fn course_with_newer_lesson(newer:serde_json::Value)->(String,BTreeMap<String,String>,String) {
        let mut course:serde_json::Value=serde_json::from_str(crate::bundled_courses::course_source(JAVA).unwrap()).unwrap();
        let parsed=CourseManifest::parse(crate::bundled_courses::course_source(JAVA).unwrap()).unwrap();
        let mut documents=parsed.lessons.iter().map(|reference|(reference.id.clone(),crate::bundled_courses::lesson_source(reference).unwrap().to_owned())).collect::<BTreeMap<_,_>>();
        let target=parsed.lessons[0].id.clone();
        let document=newer.to_string();
        course["lessons"][0]["sha256"]=format!("{:x}",Sha256::digest(document.as_bytes())).into();
        documents.insert(target.clone(),document);
        (course.to_string(),documents,target)
    }
    fn newer_lesson(reference:&LessonRef)->serde_json::Value {
        serde_json::json!({"schema_version":LESSON_SCHEMA_MAX+1,"id":reference.id,"revision":reference.revision,"title":"새 형식 수업","feature_from_the_future":true})
    }

    #[test]
    fn a_lesson_for_a_newer_app_is_set_aside_and_the_rest_of_the_course_applies() {
        let first=CourseManifest::parse(crate::bundled_courses::course_source(JAVA).unwrap()).unwrap().lessons[0].clone();
        let (raw,documents,target)=course_with_newer_lesson(newer_lesson(&first));
        let directory=tempfile::tempdir().unwrap();
        let store=SnapshotStore::new(directory.path());
        let snapshot=store.prepare(JAVA,&raw,|reference|Ok(documents[&reference.id].clone())).unwrap();

        // Every other lesson applies; the newer one waits for an app update.
        let course=snapshot.course();
        assert_eq!(course.lessons.len(),documents.len()-1);
        assert_eq!(snapshot.unsupported_lessons().iter().map(|reference|reference.id.as_str()).collect::<Vec<_>>(),[target.as_str()]);
        assert!(course.lessons.iter().all(|reference|reference.id!=target));
        // Progress reads each listed lesson from the snapshot; none may fall back to the network.
        assert!(course.lessons.iter().all(|reference|snapshot.lesson(reference).is_some()));
        // Prerequisites and previews no longer point at the skipped lesson, so the manifest stays valid.
        assert!(course.lessons.iter().all(|reference|!reference.prerequisites.contains(&target)));
        assert!(!course.lesson_previews.contains_key(&target));
        CourseManifest::parse(&serde_json::to_string(course).unwrap()).unwrap();

        // The stored snapshot keeps the original text, so it reopens the same way, and the update
        // check reuses the pinned bytes of the skipped lesson instead of downloading them again.
        store.apply(&snapshot).unwrap();
        let reopened=store.active(JAVA).unwrap().unwrap();
        assert_eq!(reopened.fingerprint(),snapshot.fingerprint());
        assert_eq!(reopened.lesson_source(&snapshot.unsupported_lessons()[0]),Some(documents[&target].as_str()));
        let again=store.prepare(JAVA,&raw,|reference|reopened.lesson_source(reference).map(str::to_owned).ok_or_else(||"downloaded".to_string())).unwrap();
        assert_eq!(again.fingerprint(),snapshot.fingerprint());

        // A newer pin of the skipped lesson is still a change worth storing.
        let mut changed=newer_lesson(&first);changed["title"]="고친 새 형식 수업".into();
        let (raw2,documents2,_)=course_with_newer_lesson(changed);
        let next=store.prepare(JAVA,&raw2,|reference|Ok(documents2[&reference.id].clone())).unwrap();
        assert_ne!(next.fingerprint(),snapshot.fingerprint());
    }

    #[test]
    fn only_an_unknown_schema_number_is_skipped_never_a_damaged_lesson() {
        let first=CourseManifest::parse(crate::bundled_courses::course_source(JAVA).unwrap()).unwrap().lessons[0].clone();
        let store=SnapshotStore::new(tempfile::tempdir().unwrap().path());
        let mut wrong_id=newer_lesson(&first);wrong_id["id"]="lsn_00000000-0000-4000-8000-000000000000".into();
        let mut wrong_revision=newer_lesson(&first);wrong_revision["revision"]="other-1".into();
        let mut known_but_broken=newer_lesson(&first);known_but_broken["schema_version"]=LESSON_SCHEMA_MAX.into();
        for damaged in [wrong_id,wrong_revision,known_but_broken] {
            let (raw,documents,_)=course_with_newer_lesson(damaged);
            assert!(store.prepare(JAVA,&raw,|reference|Ok(documents[&reference.id].clone())).is_err());
        }
        // A hash that does not match the pin is a damaged publication, whatever the schema says.
        let (raw,mut documents,target)=course_with_newer_lesson(newer_lesson(&first));
        documents.get_mut(&target).unwrap().push(' ');
        assert!(store.prepare(JAVA,&raw,|reference|Ok(documents[&reference.id].clone())).is_err());
    }

    #[test]
    fn a_course_made_only_of_newer_lessons_asks_for_an_app_update() {
        let course=serde_json::json!({"schema_version":1,"id":"newer","title":"t","description":"d","repository":"o/newer",
            "lessons":[{"id":"l1","title":"l1","repository":"o/l1","revision":"r1","sha256":"0".repeat(64)}]});
        let reference:LessonRef=serde_json::from_value(course["lessons"][0].clone()).unwrap();
        let document=newer_lesson(&reference).to_string();
        let mut course=course;course["lessons"][0]["sha256"]=format!("{:x}",Sha256::digest(document.as_bytes())).into();
        let store=SnapshotStore::new(tempfile::tempdir().unwrap().path());
        assert_eq!(store.prepare("o/newer",&course.to_string(),|_|Ok(document.clone())).unwrap_err(),NEEDS_NEWER_APP);
    }
}
