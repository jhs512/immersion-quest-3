"""Register the three web-server lessons (issue #29) in the Java course without changing existing lessons.

Idempotent. Existing lessons keep their ids, revisions, order and content. The new lessons go right
after docker-network-ports (Docker networks and loopback ports) and before sql-first, in the order
static files -> reverse proxy -> name routing. Adding lessons changes the course flow, so the canonical
(network-, cloud-) previews' course_intent_sha256 and their alignment hashes are re-stamped; their
learner-facing preview text is not touched.
Run from the repository root after `python tools/principles_lessons/make.py --only <keys>`.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
sys.path.insert(0, str(ROOT / 'tools/principles_lessons'))
from make import load, uid  # noqa: E402
from web_common import ADDED_ON, DECIDED_BY, ORIGIN  # noqa: E402

LESSONS = [  # (module, prerequisites, final challenge title, reason)
    ('w1_static_sites', ['docker-network-ports', 'network-http'],
     '두 관 안내 사이트를 각자의 포트와 주소로 완성하세요',
     '포트로 사이트를 고르는 listen과 경로를 파일로 찾는 try_files를 함께 맞추는 마지막 문제를 실제 응답과 nginx 기록으로 채점해요.'),
    ('w2_reverse_proxy', ['web-static-sites'],
     '앞 포트 두 개를 각자의 앱에 연결하세요',
     '앞 서버의 포트별 사이트와 뒤 앱의 포트를 함께 맞추는 마지막 문제를 실제 응답과 nginx 기록으로 채점해요.'),
    ('w3_name_routing', ['web-reverse-proxy', 'network-dns'],
     '이름별 분배의 두 고장을 찾아 고치세요',
     '이름 등록과 앱 포트의 두 고장을 한 설정에서 찾아 고치는 마지막 문제를 실제 응답과 nginx 기록으로 채점해요.'),
]
AFTER = 'docker-network-ports'


def read(path):
    return json.loads((ROOT / path).read_text(encoding='utf-8'))


def save(path, value):
    (ROOT / path).write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8', newline='\n')


def main():
    lessons = [(load(module), prerequisites, title, reason) for module, prerequisites, title, reason in LESSONS
               if (ROOT / f'tools/principles_lessons/{module}.py').exists()]
    keys = [lesson['key'] for lesson, *_ in lessons]

    catalog = read('tools/redesigned_courses/catalog.json')
    java = next(c for c in catalog['courses'] if c['key'] == 'java')
    java['lessons'] = [item for item in java['lessons'] if item['key'] not in keys]
    at = next(i for i, item in enumerate(java['lessons']) if item['key'] == AFTER) + 1
    for offset, (lesson, *_rest) in enumerate(lessons):
        java['lessons'].insert(at + offset, {
            'key': lesson['key'], 'id': uid('lsn', lesson['key'], 'lesson'), 'title': lesson['title'],
            'objectives': lesson['objectives'], 'authoring_prd': f"tools/redesigned_lessons/{lesson['folder']}/approved-prd.json",
            'continuing_situation': lesson['description'], 'revision': f"{lesson['key']}-{lesson['revision']}", 'required': False,
            'added_on': ADDED_ON, 'origin': ORIGIN,
            'validation': {'pilot': lesson['pilot'], 'driver': 'code', 'label': lesson['key'], 'modifications': {'1': {'correct': True}}}})
    save('tools/redesigned_courses/catalog.json', catalog)

    sequence = read('tools/redesigned_courses/backend-sequence.json')
    sequence['order'] = [key for key in sequence['order'] if key not in keys]
    at = sequence['order'].index(AFTER) + 1
    sequence['order'][at:at] = keys
    for lesson, prerequisites, *_ in lessons:
        sequence['prerequisites'][lesson['key']] = prerequisites
    sequence['web_server_rationale'] = (
        '웹서버 세 수업은 Docker 네트워크 뒤, SQL 앞에 둔다. HTTP 요청·응답(network-http), DNS(network-dns), '
        'Compose와 127.0.0.1 빈 포트(docker-network-ports)를 다시 가르치지 않고 파일 제공 → 리버스 프록시 → 이름별 분배 순서로 쓴다'
        '(2026-12-06 이슈 #29, 오너 위임). 기존 수업의 상대 순서와 선수 관계는 유지한다.')
    save('tools/redesigned_courses/backend-sequence.json', sequence)

    challenges = read('tools/redesigned_courses/java/lesson-challenges.json')
    for lesson, _prerequisites, title, reason in lessons:
        slug = lesson['representative']['slug']
        challenges['lessons'][lesson['key']] = {'task_id': uid('stp', lesson['key'], slug), 'title': title, 'reason': reason}
    save('tools/redesigned_courses/java/lesson-challenges.json', challenges)

    classes = read('tools/redesigned_courses/lesson-classification.json')
    for lesson, *_ in lessons:
        classes['courses']['java']['lessons'][lesson['key']] = {
            'category': lesson['category'], 'track': None, 'status': 'approved', 'decided_by': DECIDED_BY, 'decided_on': ADDED_ON,
            'title': lesson['title'], 'evidence': {'category': lesson['category_evidence'], 'track': '새 트랙이나 진도 잠금은 만들지 않아요.'}}
    save('tools/redesigned_courses/lesson-classification.json', classes)

    release = read('tools/redesigned_courses/release.json')
    entry = {'at': f'{ADDED_ON}T12:00:00Z', 'summary': '웹서버 세 수업(파일 제공·리버스 프록시·이름별 분배)을 추가했어요.',
             'reason': '이슈 #29의 계획대로 Docker 네트워크 뒤에 nginx 웹서버 선택 수업 세 개를 만들었어요.',
             'details': ['nginx가 파일을 응답으로 보내고, 앞 서버가 뒤 앱에 다시 요청하고, 같은 IP·포트에서 이름으로 앱을 고르는 과정을 차례로 다뤄요.',
                         '실제 Docker·nginx의 요청 기록과 127.0.0.1 빈 포트의 응답으로 채점하는 터미널 실습이에요.',
                         '이름(nip.io)은 Host 헤더로 채점해요. 공개 DNS가 없어도 실습할 수 있어요.',
                         '기존 수업의 순서·문제·학습 기록은 그대로예요. 새 앱 기능 없이 지금 플레이어로 실행돼요.']}
    if not any(item['summary'] == entry['summary'] for item in release['course_changes']['java']):
        release['course_changes']['java'].insert(0, entry)
    save('tools/redesigned_courses/release.json', release)

    for lesson, *_ in lessons:
        pilot = ROOT / f"tests/fixtures/player-pilot/{lesson['pilot']}/course.json"
        if not pilot.exists():
            template = read('tests/fixtures/player-pilot/넷/course.json')
            template['lessons'][0].update(id=uid('lsn', lesson['key'], 'lesson'), title=lesson['title'],
                                          revision=f"{lesson['key']}-{lesson['revision']}", sha256='0' * 64)
            pilot.parent.mkdir(parents=True, exist_ok=True)
            pilot.write_text(json.dumps(template, ensure_ascii=False, indent=2) + '\n', encoding='utf-8', newline='\n')

    # Course intent now covers the new flow: re-stamp the canonical previews' metadata only.
    from curriculum_authority import CANONICAL_PREVIEW_PREFIXES, alignment_source, course_intent, digest
    intent = digest(course_intent(java))
    for item in java['lessons']:
        if item['key'] in keys or not item['key'].startswith(CANONICAL_PREVIEW_PREFIXES):
            continue
        folder = ROOT / Path(item['authoring_prd']).parent
        preview = json.loads((folder / 'lesson-preview.json').read_text(encoding='utf-8'))
        if preview['course_intent_sha256'] == intent:
            continue
        binding = json.loads((folder / 'preview-alignment.json').read_text(encoding='utf-8'))
        prd = json.loads((folder / 'approved-prd.json').read_text(encoding='utf-8'))
        authored = json.loads((folder / 'content.json').read_text(encoding='utf-8'))
        if binding['source_sha256'] != digest(alignment_source(preview, prd, authored)):
            raise SystemExit(f"{item['key']}: alignment was already stale before this change")
        preview['course_intent_sha256'] = intent
        (folder / 'lesson-preview.json').write_text(json.dumps(preview, ensure_ascii=False, indent=2) + '\n', encoding='utf-8', newline='\n')
        binding['source_sha256'] = digest(alignment_source(preview, prd, authored))
        binding['intent_restamped'] = ('2026-12-06: 자바 과정 흐름에 웹서버 세 수업을 추가해 course_intent_sha256만 다시 찍었어요. '
                                       '이 수업의 예고·PRD·본편은 바뀌지 않아 기존 검토를 유지해요.')
        (folder / 'preview-alignment.json').write_text(json.dumps(binding, ensure_ascii=False, indent=2) + '\n', encoding='utf-8', newline='\n')
    print('registered', keys)


if __name__ == '__main__':
    main()
