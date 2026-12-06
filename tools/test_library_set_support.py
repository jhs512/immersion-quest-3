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
    """One public release, build 194, that is also the latest and the only supported one."""
    def api(path,*args,**kwargs):
        if path.endswith('/releases/latest'):return dict(release,tag_name='v0.1.0-build.194')
        if '/releases?' in path:return [dict(release,tag_name='v0.1.0-build.194')]
        if '/releases/tags/' in path:return release
        if '/contents/src/library_sets.rs' in path:return {'content':base64.b64encode(source.encode()).decode()}
        if '/contents/src/repository_course.rs' in path:return {'content':base64.b64encode(lesson_source.encode()).decode()}
        raise AssertionError(path)
    return api


PUBLIC={'draft':False,'prerelease':False,'assets':[{'name':'molip-quest-3-windows-x64-setup.exe'},{'name':'molip-quest-3-macos-arm64.dmg'}]}
CURRENT=(Path(support.ROOT)/'src/repository_course.rs').read_text(encoding='utf-8')
CURRENT_SETS=(Path(support.ROOT)/support.SOURCE).read_text(encoding='utf-8')


def encoded(text):
    return {'encoding':'base64','content':base64.b64encode(text if isinstance(text,bytes) else text.encode()).decode()}


def releases(players,extra=(),lessons=None):
    """A fake gh with several public releases: `players` maps a tag to its (library_sets.rs,
    repository_course.rs); the highest build is the latest. `lessons` maps revisions to lesson.json."""
    latest=max(players,key=lambda tag:int(support.BUILD.search(tag).group(1)))
    rows=[dict(PUBLIC,tag_name=tag) for tag in players]+list(extra)
    def api(path,*args,**kwargs):
        if path.endswith('/releases/latest'):return dict(PUBLIC,tag_name=latest)
        if '/releases?' in path:return rows if path.endswith('page=1') else []
        tag=path.rsplit('ref=',1)[-1]
        if '/contents/src/library_sets.rs' in path:return encoded(players[tag][0])
        if '/contents/src/repository_course.rs' in path:return encoded(players[tag][1])
        if '/contents/lesson.json' in path:return encoded(lessons[tag])
        raise AssertionError(path)
    return api


def supported_from(build):
    """Run a test with `min_supported_build` set to `build`."""
    original=support.min_supported_build
    support.min_supported_build=lambda:build
    return original


class SupportTests(unittest.TestCase):
    def setUp(self):
        original=supported_from(194)
        self.addCleanup(setattr,support,'min_supported_build',original)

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
        self.assertEqual(support.require_publishable('lesson.json',json.dumps({'tasks':[{'libraries':['h2']}]}).encode(),old),['v0.1.0-build.194'])
        self.assertIsNone(support.require_publishable('lesson.json',b'{"tasks":[{}]}',None))
        # The gate runs before either shared publisher reads or writes the repository: the fake
        # gh answers only release questions, so any repository call would fail differently.
        spec=importlib.util.spec_from_file_location('redesigned',Path(__file__).with_name('publish-redesigned-courses.py'))
        redesigned=importlib.util.module_from_spec(spec);spec.loader.exec_module(redesigned)
        redesigned.gh=old
        redesigned.library_sets.min_supported_build=lambda:194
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
        self.assertEqual(support.require_publishable('lesson.json',lesson,fake(PUBLIC,OLD_SOURCE,current)),['v0.1.0-build.194'])
        # Schemas every public release accepts never ask GitHub.
        self.assertIsNone(support.require_publishable('lesson.json',json.dumps({'schema_version':4,'tasks':[{}]}).encode(),None))

    def test_the_supported_minimum_is_a_setting(self):
        spec=importlib.util.spec_from_file_location('fresh_support',Path(__file__).with_name('library_sets')/'support.py')
        fresh=importlib.util.module_from_spec(spec);spec.loader.exec_module(fresh)
        setting=json.loads(fresh.SUPPORTED.read_text(encoding='utf-8'))['min_supported_build']
        self.assertEqual(fresh.min_supported_build(),setting)
        self.assertGreaterEqual(setting,support.BASELINE_SINCE)

    def test_every_release_from_the_supported_minimum_must_open_the_lesson(self):
        # The 2026-12-06 incident: build 206 (latest) accepts schema 5, build 203 does not, and
        # learners still run 203. Checking only the latest let the CORS lesson through.
        lesson=json.dumps({'id':'cors','schema_version':5,'tasks':[{'web_api':'server.cjs'}]}).encode()
        api=releases({'v0.1.0-build.203':(CURRENT_SETS,OLD_SCHEMAS),'v0.1.0-build.206':(CURRENT_SETS,'if !matches!(self.schema_version,1|2|3|4|5) ||')})
        with self.assertRaisesRegex(ValueError,'v0.1.0-build.203 does not accept lesson schema 5'):
            support.require_publishable('lesson.json',lesson,api)
        # Once 203 is below the supported minimum, only 206 decides.
        supported_from(206)
        self.assertEqual(support.require_publishable('lesson.json',lesson,api),['v0.1.0-build.206'])

    def test_a_course_is_checked_with_every_lesson_it_pins(self):
        import hashlib
        cors=json.dumps({'id':'cors','schema_version':5,'tasks':[{'web_api':'server.cjs'}]}).encode()
        plain=json.dumps({'id':'plain','schema_version':2,'tasks':[{}]}).encode()
        ref=lambda id,raw:{'id':id,'repository':f'jhs512/{id}','revision':f'{id}-1','sha256':hashlib.sha256(raw).hexdigest()}
        course=json.dumps({'lessons':[ref('plain',plain),ref('cors',cors)]}).encode()
        old=releases({'v0.1.0-build.203':(CURRENT_SETS,OLD_SCHEMAS),'v0.1.0-build.206':(CURRENT_SETS,CURRENT)},lessons={'plain-1':plain,'cors-1':cors})
        # A course.json publication carries the schema-5 lesson to build 203, which refuses the course.
        with self.assertRaisesRegex(ValueError,'cors: v0.1.0-build.203 does not accept lesson schema 5'):
            support.require_publishable('course.json',course,old)
        # A pinned document that differs from its hash is never trusted.
        tampered=releases({'v0.1.0-build.206':(CURRENT_SETS,CURRENT)},lessons={'plain-1':plain+b' ','cors-1':cors})
        with self.assertRaisesRegex(ValueError,'differs from the pinned sha256'):
            support.require_publishable('course.json',course,tampered)
        # Documents in hand are used instead of reading the pinned revision.
        self.assertEqual(support.require_publishable('course.json',course,releases({'v0.1.0-build.206':(CURRENT_SETS,CURRENT)}),
            lessons={'plain':plain,'cors':cors}),['v0.1.0-build.206'])
        # Without the schema-5 lesson every supported release opens the course.
        self.assertIsNone(support.require_publishable('course.json',json.dumps({'lessons':[ref('plain',plain)]}).encode(),old))

    def test_a_player_that_skips_newer_lessons_only_hides_them_but_the_latest_must_open_them(self):
        lesson=json.dumps({'id':'next','schema_version':6,'tasks':[{}]}).encode()
        skipping=releases({'v0.1.0-build.210':(CURRENT_SETS,CURRENT),'v0.1.0-build.220':(CURRENT_SETS,CURRENT.replace('LESSON_SCHEMA_MAX: u32 = 5','LESSON_SCHEMA_MAX: u32 = 6'))})
        supported_from(210)
        self.assertEqual(support.require_publishable('lesson.json',lesson,skipping),['v0.1.0-build.210','v0.1.0-build.220'])
        nobody=releases({'v0.1.0-build.210':(CURRENT_SETS,CURRENT)})
        with self.assertRaisesRegex(ValueError,'v0.1.0-build.210 does not accept lesson schema 6'):
            support.require_publishable('lesson.json',lesson,nobody)
        # Library sets are never skipped: an unknown set breaks the lesson in every player.
        with self.assertRaisesRegex(ValueError,'v0.1.0-build.194 does not support library sets: spring-boot-web'):
            supported_from(194)
            support.require_publishable('lesson.json',json.dumps({'tasks':[{'libraries':['spring-boot-web']}]}).encode(),
                releases({'v0.1.0-build.194':(OLD_SOURCE,CURRENT),'v0.1.0-build.220':(CURRENT_SETS,CURRENT)}))

    def test_drafts_prereleases_and_builds_below_the_minimum_are_not_supported_releases(self):
        api=releases({'v0.1.0-build.203':(CURRENT_SETS,CURRENT),'v0.1.0-build.206':(CURRENT_SETS,CURRENT)},
            extra=[dict(PUBLIC,tag_name='v0.1.0-build.204',draft=True),dict(PUBLIC,tag_name='v0.1.0-build.205',prerelease=True),
                   dict(PUBLIC,tag_name='v0.1.0-build.202',assets=PUBLIC['assets'][:1]),dict(PUBLIC,tag_name='v0.1.0-build.150')])
        supported_from(160)
        self.assertEqual(support.supported_releases(api),['v0.1.0-build.203','v0.1.0-build.206'])

    def test_every_publisher_writes_contents_only_through_the_gate(self):
        import re
        tools=Path(__file__).parent
        put=re.compile(r"""['"]PUT['"]""")
        offenders=[]
        for path in sorted(tools.rglob('*.py')):
            if path.name.startswith('test_') or path.parent.name=='principles_lessons':continue
            for number,line in enumerate(path.read_text(encoding='utf-8').splitlines(),1):
                if put.search(line) and 'gated_put(' not in line:offenders.append(f'{path.relative_to(tools)}:{number}')
        self.assertEqual(offenders,[])

    def test_the_gate_runs_before_the_write_and_stops_it(self):
        lesson=json.dumps({'tasks':[{'libraries':['spring-boot-web']}]}).encode()
        sent=[]
        body={'message':'m','content':base64.b64encode(lesson).decode()}
        with self.assertRaisesRegex(ValueError,'does not support library sets'):
            support.gated_put(lambda *a,**k:sent.append(a),'repos/jhs512/x/contents/lesson.json','PUT',body,gate_api=fake(PUBLIC,OLD_SOURCE))
        self.assertEqual(sent,[])
        support.gated_put(lambda *a,**k:sent.append((a,k)),'repos/jhs512/x/contents/README.md','--method','PUT',body={'content':body['content']},gate_api=None)
        self.assertEqual(len(sent),1)
        self.assertNotIn('gate_api',sent[0][1])

if __name__=='__main__':unittest.main()
