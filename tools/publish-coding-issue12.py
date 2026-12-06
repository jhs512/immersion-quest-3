"""Publish the issue #12 choice-to-coding conversions (2026-12-06), one course group at a time.

Same guarantees and code path as tools/publish-coding-remaining.py (which this loads and re-targets):
  - Only the listed lesson rows change (`revision`, `sha256`); order, prerequisites, categories, tracks,
    previews, challenge designations and every other lesson stay as the remote has them.
  - The remote pin of every listed lesson must still be the revision named by the catalog at BASELINE
    (origin/main fe496069 = public release v0.1.0-build.194), or already the new one.
  - Every lesson needs passing validator evidence for its exact bytes (target/mcq/<key>.json, written by
    `python tools/coding_conversion.py verify <key>`); every converted step must be a coding step under its
    new step code, with the old choice step code gone.
  - Lesson tags are immutable (an existing tag with other bytes stops the run; no tag is moved or deleted).
    The course write is a compare-and-swap on the course.json blob sha, then every byte is read back.
Lesson content only: the converted steps use prepared Python checks that build 194 already runs.

Default: verify and print the plan (no writes). --publish performs the writes (owner-approved only).
    python tools/publish-coding-issue12.py aice-associate [--publish]
"""
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('coding_remaining', ROOT / 'tools/publish-coding-remaining.py')
remaining = importlib.util.module_from_spec(spec)
spec.loader.exec_module(remaining)

# The release the courses are published against, and the catalog this work started from.
remaining.RELEASE = 'v0.1.0-build.194'
remaining.RUNTIME = 'fe496069af688851f8106e06f0a315dfc04900d0'
remaining.BASELINE = remaining.RUNTIME
remaining.LESSONS = {
    'aice-associate': ['aice-selection', 'aice-quality', 'aice-regression', 'aice-models', 'aice-tuning', 'aice-training'],
    # 정보처리기사 batch 4 of 4 (design·server·ui·security·mixed). Published so far: batch 1 (os·network·build)
    # course commit 72f034a2, batch 2 (db-storage·sql-change) d962302e, batch 3 (requirements·interfaces·test-cases·
    # test-integration) 955e1926.
    'engineer-practical': ['engineer-design', 'engineer-server', 'engineer-ui', 'engineer-security', 'engineer-mixed'],
}
remaining.COURSE = {}
# The public engineer course has 62 lessons; this repository's app bundle has 30. The other 32 (bottom-up
# lessons, course commit c026f867) come from the reviewed organization plan and are never touched here.
_bundle = {row['repository'].removeprefix(remaining.PREFIX) for row in json.loads(
    (ROOT / 'courses/redesigned-courses/engineer-practical.json').read_text(encoding='utf-8'))['lessons']}
_plan = json.loads((ROOT / 'tools/redesigned_courses/engineer-organization.json').read_text(encoding='utf-8'))['order']
remaining.REMOTE_ONLY = {'engineer-practical': sorted(set(_plan) - _bundle)}
if len(remaining.REMOTE_ONLY['engineer-practical']) != 32 or not _bundle <= set(_plan):
    raise ValueError('The engineer organization plan no longer matches the 30 + 32 split')
remaining.CHALLENGE_MOVES = {}
remaining.PUBLISHED = {}
remaining.SUMMARY = {
    'aice-associate': '마지막으로 남은 AICE 선택 문제 7개도 직접 코드를 고쳐 실행하는 문제로 바꿨어요.',
    'engineer-practical': '설계 패턴·서버 모듈·화면·보안·종합 5수업의 판단·용어 문제 75개를 코드를 고쳐 실행하는 문제로 바꿨어요.',
}
remaining.DETAILS = {
    'aice-associate': ['선택·품질·회귀·모델·튜닝·학습 개선 6수업에서 해석을 고르던 7문제를 코드로 바꿨어요. 상관의 방향, 관측값 없는 열의 확인, '
                       '이상값 표시, 음수 거리 거르기, 중복 열의 중요도 합, 검증 자료로 고르기, 검증 오차가 가장 작은 에포크를 직접 써요.',
                       '상관·중요도가 원인 증명이 아니라는 점과 최종 테스트를 선택에 다시 쓰지 않는 이유는 문제와 해설에서 그대로 짚어요.',
                       '채점은 실제 파이썬·pandas·scikit-learn 실행 결과로 해요. 다른 준비 자료로도 다시 실행해 결과를 글자로 적은 답은 통과하지 못해요.',
                       '이제 AICE 과정에 보기를 고르는 문제가 없어요.',
                       '본질이 바뀐 문제는 새 문제로 열려요. 이전 문제의 완료 기록은 이전 버전에 남아요.'],
    'engineer-practical': ['설계 28문제: 클래스·시퀀스·상태 머신 모델과 합성, 생성 패턴(팩터리 메서드·추상 팩터리·싱글턴·빌더·프로토타입), '
                           '구조 패턴(어댑터·브리지·컴포지트·데코레이터·퍼사드·플라이웨이트·프록시), 행위 패턴(책임 연쇄·커맨드·인터프리터·이터레이터·'
                           '미디에이터·메멘토·옵서버·상태·전략·템플릿 메서드·비지터)을 작은 Python 프로그램에서 한 줄씩 고쳐 실행해요. '
                           '마지막 도전은 전략·어댑터·옵서버를 함께 써요.',
                           '서버 23문제: 응집과 결합, 공개 약속과 인터페이스, 공통 규칙, 환경별 설정, 형상 기준선, 중복 없는 재처리, 맥락 있는 로그, 배치 처리를 고치고, '
                           '결합도 다섯 종류는 실행 중 측정하고 응집도 일곱 종류는 분류 규칙으로 써요.',
                           '화면 9문제: 라벨 연결, 계속 보이는 범위 안내, 구체적인 오류, 프로토타입 동선, 키보드 초점, 검토와 확정의 구별, 입력 보존, 역할 흐름 확인을 '
                           'HTML과 html.parser로 실제 검사해요.',
                           '보안 15문제: 인증과 인가, 서버 쪽 권한 검사, 최소 권한, 거절 기본값, sqlite3 매개변수 바인딩, HTML 이스케이프, 범위 검사, 안전한 오류와 기록, '
                           'PBKDF2, 대칭·비대칭 키, 무결성 해시, 서명 검증, 거절 사례 검사, 수정 뒤 확인을 실행해요.',
                           '종합 5문제: 요구의 반례 검사, 경계 바로 밖의 값, 스텁, 검증 출처, 확인 범위를 코드로 확인해요. 기존 코드 문제 10개는 그대로예요.',
                           '시험 용어는 문제·출력·해설에 그대로 나와요. 채점은 실제 Python 실행 결과로 하고, 다른 준비 값으로도 다시 실행해 결과를 적은 답은 통과하지 못해요.',
                           '본질이 바뀐 문제는 새 문제로 열려요. 이전 문제의 완료 기록은 이전 버전에 남아요.'],
}
remaining.REASON = ('사용자 결정(이슈 #12, 2026-10-26): 「전체적으로 객관식 다 빼」. 남은 해석 선택 문제도 학생이 직접 코드를 '
                    '고쳐 실행하는 문제로 바꾸고, 해석의 요점은 문제와 해설에 남겨요.')
# The change-history reason per course (the AICE entry above is already published with the default).
REASONS = {'engineer-practical': ('사용자 결정(이슈 #12, 2026-10-26·2026-12-06): 「전체적으로 객관식 다 빼」. 손 계산·용어·판단 문제도 '
                                  '학생이 직접 코드를 고쳐 실행하는 문제로 바꾸고, 시험 용어는 문제·출력·해설에 그대로 남겨요.')}
import sys  # noqa: E402
if len(sys.argv) > 1 and sys.argv[1] in REASONS:
    remaining.REASON = REASONS[sys.argv[1]]

if __name__ == '__main__':
    remaining.main()
