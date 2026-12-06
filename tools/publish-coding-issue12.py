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
    # 정보처리기사 batch 1 of 4 (os·network·build); later batches add their lessons here.
    'engineer-practical': ['engineer-os', 'engineer-network', 'engineer-build'],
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
    'engineer-practical': '운영체제·네트워크·빌드와 배포 3수업의 손 계산·선택 문제 39개를 코드를 고쳐 실행하는 문제로 바꿨어요.',
}
remaining.DETAILS = {
    'aice-associate': ['선택·품질·회귀·모델·튜닝·학습 개선 6수업에서 해석을 고르던 7문제를 코드로 바꿨어요. 상관의 방향, 관측값 없는 열의 확인, '
                       '이상값 표시, 음수 거리 거르기, 중복 열의 중요도 합, 검증 자료로 고르기, 검증 오차가 가장 작은 에포크를 직접 써요.',
                       '상관·중요도가 원인 증명이 아니라는 점과 최종 테스트를 선택에 다시 쓰지 않는 이유는 문제와 해설에서 그대로 짚어요.',
                       '채점은 실제 파이썬·pandas·scikit-learn 실행 결과로 해요. 다른 준비 자료로도 다시 실행해 결과를 글자로 적은 답은 통과하지 못해요.',
                       '이제 AICE 과정에 보기를 고르는 문제가 없어요.',
                       '본질이 바뀐 문제는 새 문제로 열려요. 이전 문제의 완료 기록은 이전 버전에 남아요.'],
    'engineer-practical': ['운영체제 14문제: FCFS·SJF·RR 스케줄링, 반환 시간, 페이지 번호와 물리 주소, 페이지 폴트, FIFO·LRU 교체, '
                           '순환 대기와 자원 순서, 교착 회피의 안전 순서, 대기 상태를 작은 모델의 한 줄을 고쳐 계산해요.',
                           '네트워크 14문제: 호스트 비트, 주소 수, 브로드캐스트, 서브넷 마스크, 서브네팅, /31 점대점, DNS 조회, '
                           'TCP 스트림, UDP 데이터그램, 다음 홉(최장 일치), IPv6 길이를 코드로 확인해요.',
                           '빌드와 배포 11문제: 빌드·패키징, 검증한 커밋, SHA-256 무결성, 설치 준비, SemVer PATCH·MINOR·MAJOR, '
                           '버전 비교, 변경 이력, 되돌림 준비를 코드로 판단해요. 마지막 도전은 변경을 분류해 다음 버전을 계산해요.',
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
