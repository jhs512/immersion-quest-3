"""A course naming a library set waits for a public app release that pins it."""
import base64
import importlib.util
import json
from pathlib import Path
import unittest

spec=importlib.util.spec_from_file_location('library_set_support',Path(__file__).with_name('library_sets')/'support.py')
support=importlib.util.module_from_spec(spec)
spec.loader.exec_module(support)

OLD_SOURCE='match name {"h2"=>Some(H2),"postgresql-jdbc"=>Some(POSTGRESQL_JDBC),_=>None}'


OLD_SCHEMAS='if !matches!(self.schema_version,1|2|3|4) || self.id.is_empty()'


def fake(release,source,lesson_source=OLD_SCHEMAS):
    def api(path,*args,**kwargs):
        if path.endswith('/releases/latest'):return dict(release,tag_name='v0.1.0-build.194')
        if '/releases/tags/' in path:return release
        if '/contents/src/library_sets.rs' in path:return {'content':base64.b64encode(source.encode()).decode()}
        if '/contents/src/repository_course.rs' in path:return {'content':base64.b64encode(lesson_source.encode()).decode()}
        raise AssertionError(path)
    return api


PUBLIC={'draft':False,'prerelease':False,'assets':[{'name':'molip-quest-3-windows-x64-setup.exe'},{'name':'molip-quest-3-macos-arm64.dmg'}]}


class SupportTests(unittest.TestCase):
    def test_this_checkout_pins_the_spring_sets(self):
        names=support.local_names()
        for name in ['h2','postgresql-jdbc','spring-context','spring-boot-web','spring-boot-jpa','spring-boot-security','spring-websocket','mysql-connector-j']:
            self.assertIn(name,names)

    def test_lesson_sets_collects_every_task(self):
        lessons=[{'tasks':[{'libraries':['spring-boot-web','spring-boot-jpa']},{}]},{'tasks':[{'libraries':['spring-boot-web']}]}]
        self.assertEqual(support.lesson_sets(lessons),['spring-boot-jpa','spring-boot-web'])

    def test_an_older_release_without_the_set_is_rejected(self):
        with self.assertRaisesRegex(ValueError,'does not support library sets: spring-boot-web'):
            support.require_release_supports('v0.1.0-build.194',['h2','spring-boot-web'],fake(PUBLIC,OLD_SOURCE))

    def test_a_release_that_pins_the_sets_is_accepted(self):
        source=(Path(support.ROOT)/support.SOURCE).read_text(encoding='utf-8')
        support.require_release_supports('v0.1.0-build.300',['spring-boot-web','h2'],fake(PUBLIC,source))

    def test_drafts_and_single_platform_releases_are_rejected(self):
        source=(Path(support.ROOT)/support.SOURCE).read_text(encoding='utf-8')
        with self.assertRaisesRegex(ValueError,'public stable'):
            support.require_release_supports('draft',['h2'],fake(dict(PUBLIC,draft=True),source))
        with self.assertRaisesRegex(ValueError,'installer'):
            support.require_release_supports('windows-only',['h2'],fake(dict(PUBLIC,assets=PUBLIC['assets'][:1]),source))

    def test_shared_publishers_refuse_a_lesson_the_latest_release_cannot_run(self):
        lesson=json.dumps({'tasks':[{'libraries':['spring-boot-web']}]}).encode()
        old=fake(PUBLIC,OLD_SOURCE)
        with self.assertRaisesRegex(ValueError,'does not support library sets: spring-boot-web'):
            support.require_publishable('lesson.json',lesson,old)
        self.assertIsNone(support.require_publishable('course.json',lesson,old))
        self.assertEqual(support.require_publishable('lesson.json',json.dumps({'tasks':[{'libraries':['h2']}]}).encode(),old),'v0.1.0-build.194')
        self.assertIsNone(support.require_publishable('lesson.json',b'{"tasks":[{}]}',None))
        # The gate runs before either shared publisher reads or writes the repository: the fake
        # gh answers only release questions, so any repository call would fail differently.
        spec=importlib.util.spec_from_file_location('redesigned',Path(__file__).with_name('publish-redesigned-courses.py'))
        redesigned=importlib.util.module_from_spec(spec);spec.loader.exec_module(redesigned)
        redesigned.gh=old
        with self.assertRaisesRegex(ValueError,'does not support'):
            redesigned.publish_file('jhs512/mq3-lesson-redesigned-x','lesson.json',lesson)
        principles=Path(__file__).with_name('publish-principles-course.py').read_text(encoding='utf-8')
        self.assertLess(principles.index('library_sets.require_publishable'),principles.index("gh(f'repos/{repo}/contents/{filename}', optional=True)"))

    def test_a_newer_lesson_schema_waits_for_a_release_that_accepts_it(self):
        # Schema 5 (a web page with its own API origin): build 203 and older accept only 1-4.
        lesson=json.dumps({'schema_version':5,'tasks':[{'web_api':'server.cjs'}]}).encode()
        with self.assertRaisesRegex(ValueError,'does not accept lesson schema 5'):
            support.require_publishable('lesson.json',lesson,fake(PUBLIC,OLD_SOURCE))
        current=(Path(support.ROOT)/'src/repository_course.rs').read_text(encoding='utf-8')
        self.assertIn(5,support.release_schemas('local',fake(PUBLIC,OLD_SOURCE,current)))
        self.assertEqual(support.require_publishable('lesson.json',lesson,fake(PUBLIC,OLD_SOURCE,current)),'v0.1.0-build.194')
        # Schemas every public release accepts never ask GitHub.
        self.assertIsNone(support.require_publishable('lesson.json',json.dumps({'schema_version':4,'tasks':[{}]}).encode(),None))

if __name__=='__main__':unittest.main()
