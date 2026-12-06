"""engineer-requirements: every step is a coding step (issue #12, 2026-12-06).

The 8 judgment choices (measurable condition, functional vs non-functional, conflicting rules, the
requirement-test trace, actor vs internal module, state machine, requirement validation vs a passing
build, change impact) become one-line edits in small Python models of a requirement list. The output
prints the term next to the result. The final challenge (three typed answers: 비기능, 1, T2) now
classifies R2, checks the 95th-percentile response against the changed limit and follows the trace
table to the test to rerun. Prepared cases rerun with other requirements, times and links."""
from _kit import Script, code_step, one_line_step

PRD_SCOPE = ['2챕터·2단원·8스텝으로 같은 재고 정정 요구를 점진적으로 바꿔요.',
             '요구의 측정 조건·종류·상충·추적·행위자·상태·검증·변경 영향을 작은 Python 모델의 한 줄을 고쳐 실행해요.']
PRD_GRADING = ['모든 스텝: 시작 코드는 실패하고 정답은 통과해요. 실제 Python으로 실행하고 준비 값을 바꾼 사례로 다시 실행해, 결과를 적은 답과 흔한 실수를 거절해요.',
               '마지막 도전: 다른 요구·응답 시간·연결표로도 요구 종류, 바뀐 한도의 95% 응답 판정, 다시 할 시험을 함께 확인해요.']


def edit(before, after):
    return f'`{before.strip()}`를 `{after.strip()}`로 고치세요.'


def swap(after, wrong, label):
    return ([[after, wrong]], label)


r1 = ('# 재고 조회 요청 10개를 동시에 보내 잰 응답 시간(초)이에요.\ntimes = [0.4, 0.8, 1.3]\nlimit = 1.0\n'
      '# 이 줄을 고쳐 「각 응답은 limit초 이내」라는 확인 가능한 조건으로 판정하세요.\npassed = True\n'
      'print("확인 가능한 조건:", f"각 응답 {limit}초 이내")\nprint("요구 충족:", passed)\n')
r2 = ('reqs = [("수량 정정", "점원이 재고 수량을 고친다"), ("응답 시간", "동시 요청 10개에 각각 1초 이내로 응답한다")]\n'
      '# 성능 같은 품질 조건을 나타내는 낱말이에요.\nquality_words = ["이내", "동시", "%"]\n\n\n'
      'def kind(text):\n    # 이 줄을 고쳐 품질 조건 낱말이 있으면 "비기능", 없으면 "기능"으로 분류하세요.\n    return "기능"\n\n\n'
      'for name, text in reqs:\n    print(name, "→", kind(text), "요구")\n')
r3 = ('# (대상, 결론, 출처)예요.\nrules = [("음수 정정", "금지", "요구서 3.1"), ("음수 정정", "관리자 허용", "운영 문서 2"), ("수량 상한", "9", "요구서 3.2")]\n'
      '# 이 줄을 고쳐 같은 대상에 서로 다른 결론이 있는 대상(상충)을 찾으세요.\nconflicts = []\n'
      'print("상충하는 대상:", conflicts)\nprint("다음 할 일:", "담당자와 하나의 조건으로 확정" if conflicts else "그대로 구현")\n')
r4 = ('reqs = ["R1 수량 정정", "R2 음수 정정 거절", "R3 정정 이력 조회"]\n# 테스트 → 검증하는 요구예요.\ntests = {"T1": "R1", "T3": "R3"}\n'
      '# 이 줄을 고쳐 검증하는 테스트가 연결되지 않은 요구를 찾으세요.\nmissing = []\n'
      'print("추적 연결:", tests)\nprint("테스트 없는 요구:", missing)\n')
r5 = ('elements = [("관리자", "사람"), ("재고 표", "DB 테이블"), ("결제 시스템", "외부 시스템"), ("검증 모듈", "내부 모듈")]\n'
      '# 이 줄을 고쳐 시스템 밖에서 상호작용하는 것(사람·외부 시스템)만 행위자로 고르세요.\n'
      'actors = [name for name, kind in elements]\nprint("유스케이스 행위자:", actors)\n')
r6 = ('# 상태 머신이에요. (현재 상태, 사건) → 다음 상태\n'
      'transitions = {("대기", "승인"): "승인됨", ("승인됨", "반영"): "반영됨", ("대기", "거절"): "거절됨"}\n'
      'state = "대기"\nevents = ["반영", "승인", "반영"]\nfor event in events:\n'
      '    # 이 줄을 고쳐 표에 있는 전이만 따르고, 표에 없는 전이는 무시하세요.\n    state = event + "됨"\n'
      '    print(event, "→", state)\n')
r7 = ('# 점원 인터뷰에서 확인한 실제 필요예요.\nneeds = ["수량 정정", "정정 이력 조회"]\n# 요구서에 적힌 기능이에요.\nspec = ["수량 정정"]\n'
      'tests_passed = True\n# 이 줄을 고쳐 요구서가 실제 필요를 모두 담았는지 확인하세요(요구 검증).\nvalid = tests_passed\n'
      'print("테스트 통과:", tests_passed)\nprint("요구 검증 통과:", valid)\nprint("빠진 필요:", sorted(set(needs) - set(spec)))\n')
r8 = ('# 요구 → 연결된 설계·저장·검증 항목(추적표)이에요.\n'
      'links = {"R5 이력 조회 기간": ["설계 D2 조회 기간", "저장 S1 보관 기간", "시험 T5 기간 경계"], "R1 수량 정정": ["설계 D1", "시험 T1"]}\n'
      'changed = "R5 이력 조회 기간"\n# 이 줄을 고쳐 바뀐 요구에 연결된 모든 항목을 영향 범위로 잡으세요.\nimpact = links[changed][:1]\n'
      'print("바뀐 요구:", changed)\nprint("영향 받는 항목:", impact)\n')

c9 = '''reqs = {"R1": "배송 상태를 조회한다", "R2": "동시 사용자 100명에서 조회 응답의 95%가 2초 이내"}
links = {"R1": ["T1"], "R2": ["T2"]}
quality_words = ["이내", "동시", "%"]
# R2의 한도를 2초에서 1초로 바꿨어요.
limit = 1.0
# 성능시험에서 잰 응답 시간(초) 20개예요.
times = [0.3, 0.4, 0.5, 0.5, 0.6, 0.6, 0.6, 0.7, 0.7, 0.7, 0.8, 0.8, 0.8, 0.9, 0.9, 0.9, 0.9, 1.0, 1.4, 1.8]
changed = "R2"
# 1) 이 줄을 고쳐 품질 조건 낱말이 있으면 "비기능", 없으면 "기능"으로 분류하세요.
kind = "기능"
print(changed, "→", kind, "요구")
# 95번째 백분위 응답 시간이에요. 응답의 95%가 이 값 이하예요.
p95 = sorted(times)[int(len(times) * 0.95) - 1]
# 2) 이 줄을 고쳐 바뀐 한도(limit)와 비교하세요.
ok = p95 <= 2.0
print("95% 응답:", p95, "초, 한도", limit, "초 충족:", ok)
# 3) 이 줄을 고쳐 추적표에서 바뀐 요구에 연결된 시험을 고르세요.
retest = links["R1"]
print("다시 할 시험:", retest)
'''
K_OLD, K_NEW = 'kind = "기능"\n', 'kind = "비기능" if any(w in reqs[changed] for w in quality_words) else "기능"\n'
O_OLD, O_NEW = 'ok = p95 <= 2.0\n', 'ok = p95 <= limit\n'
T_OLD, T_NEW = 'retest = links["R1"]\n', 'retest = links[changed]\n'
c9_sol = (c9.replace(K_OLD, '# 응답 시간 같은 품질 조건은 비기능 요구예요. 기능 요구는 시스템이 할 일이에요.\n' + K_NEW)
          .replace(O_OLD, '# 요구가 바뀌면 검증 기준도 같은 값으로 바뀌어야 해요.\n' + O_NEW)
          .replace(T_OLD, '# 추적표를 따라 바뀐 요구에 연결된 시험부터 고쳐요.\n' + T_NEW))
x9 = (Script(c9)
      .say('마지막 도전이에요. 바뀐 성능 요구의 종류, 검증 한도, 다시 할 시험을 한 프로그램에서 고쳐요.',
           'text:바뀐 성능 요구의 종류, 검증 한도, 다시 할 시험을 한 프로그램에서 고쳐요.')
      .run('print(changed', 'print("다시')
      .say('R2가 기능 요구로, 한도는 옛 2초로, 시험은 T1로 나왔어요. 셋 다 틀렸어요.', 'output')
      .patch(K_OLD, K_NEW, '요구 문장에 품질 조건 낱말이 있는지 봐요.')
      .run('print(changed', 'print(changed')
      .say('R2는 비기능 요구예요. 「95%가 2초 이내」는 성능 조건이죠.', 'output')
      .patch(O_OLD, O_NEW, '2.0 대신 바뀐 한도 limit와 비교해요.')
      .run('print("95%', 'print("95%')
      .say('95% 응답은 1.4초라 1초 한도를 넘어요. 충족이 False예요.', 'output')
      .patch(T_OLD, T_NEW, '추적표에서 바뀐 요구 R2의 시험을 골라요.')
      .run('print("다시', 'print("다시')
      .say('다시 할 시험은 T2예요.', 'output')
      .say('조심하세요. 한도 숫자만 고치고 연결된 시험을 그대로 두면 옛 기준으로 통과했다고 잘못 보고해요.',
           'code:retest = links[changed]'))

SPECS = [
    one_line_step('stp_1054a198-b02f-40e0-9eec-de3b4e66d291', '모호한 요구를 확인 가능한 조건으로 판정하세요',
                  '「빠르게」 같은 모호한 요구를 측정 가능한 조건으로 바꿔 실제 값으로 판정해요.',
                  '요구서에 「재고를 빠르게 조회」만 있어요. 빠른지 아닌지 판정할 기준이 없어요.\n\n'
                  '확인 가능한 요구는 측정값과 비교할 수 있는 조건이에요. 예를 들어 「동시 요청 10개의 각 응답은 1초 이내」예요. '
                  'times는 잰 응답 시간, limit은 한도예요.',
                  'passed 줄을 고쳐 「각 응답은 limit초 이내」라는 확인 가능한 조건으로 판정하세요. 채점은 다른 측정값으로도 실행해요.',
                  r1, 'passed = True\n', 'passed = all(t <= limit for t in times)\n',
                  ['모든 응답이 한도 이내여야 해요. 하나라도 넘으면 요구를 못 지켜요.'],
                  ('모호한 요구를 확인 가능한 조건으로 바꾸는 문제예요.', '1.3초 응답이 있는데 요구 충족이 True예요. 판정하지 않았거든요.',
                   '모든 응답이 limit 이내인지 확인해요.', '요구 충족이 False예요. 1.3초가 1초 한도를 넘어요.',
                   '조심하세요. 평균으로 판정하면 0.83초라 통과해요. 각 응답 조건은 하나씩 확인해야 해요.'),
                  edit('passed = True', 'passed = all(t <= limit for t in times)'), 'all(t <= limit for t in times)',
                  '이 스텝의 실제 실수(평균으로 판정하기)와 그 결과를 정확히 말해요.',
                  first='print("확인', last='print("요구',
                  cases=[{'times': [0.2, 0.9], 'limit': 1.0}, {'times': [1.5, 2.5], 'limit': 2.0}],
                  reject=[swap('passed = all(t <= limit for t in times)\n', 'passed = sum(times) / len(times) <= limit\n', 'Average instead of each'),
                          swap('passed = all(t <= limit for t in times)\n', 'passed = False\n', 'Typing the result')],
                  accept=[swap('passed = all(t <= limit for t in times)\n', 'passed = max(times) <= limit\n', 'Maximum')]),
    one_line_step('stp_4aaad241-80fa-4aeb-a4d6-903be8dec520', '기능 요구와 비기능 요구를 나누세요',
                  '시스템이 할 일(기능 요구)과 성능 같은 품질 조건(비기능 요구)을 코드로 구별해요.',
                  '요구서에 「수량 정정」과 「동시 요청 10개에 각각 1초 이내 응답」이 있어요.\n\n'
                  '기능 요구는 시스템이 하는 일이에요. 비기능 요구는 성능·보안·가용성처럼 그 일을 얼마나 잘 하는지의 품질 조건이에요. '
                  '여기서는 품질 조건 낱말(quality_words)로 나눠요.',
                  'kind 함수의 return 줄을 고쳐 품질 조건 낱말이 있으면 "비기능", 없으면 "기능"으로 분류하세요. 채점은 다른 요구로도 실행해요.',
                  r2, '    return "기능"\n', '    return "비기능" if any(word in text for word in quality_words) else "기능"\n',
                  ['응답 시간 같은 품질 조건이 있으면 비기능 요구예요.'],
                  ('기능 요구와 비기능 요구를 나누는 문제예요.', '두 요구가 모두 기능 요구로 나왔어요. 화면에서 하는 일처럼 보였거든요.',
                   '품질 조건 낱말이 있는지 봐요.', '수량 정정은 기능, 응답 시간은 비기능 요구예요.',
                   '조심하세요. 화면에서 확인할 수 있다고 모두 기능 요구로 두면 성능 조건을 검증하지 않게 돼요.'),
                  edit('return "기능"', 'return "비기능" if any(word in text for word in quality_words) else "기능"'),
                  'any(word in text for word in quality_words)',
                  '이 스텝의 실제 실수(화면에서 하는 일이면 모두 기능으로 보기)와 그 결과를 정확히 말해요.',
                  first='for name', last='    print(name',
                  cases=[{'reqs': [['이력 조회', '정정 이력을 날짜순으로 보여 준다'], ['가용성', '월 가동률 99.9% 이상을 유지한다']]}],
                  reject=[swap('    return "비기능" if any(word in text for word in quality_words) else "기능"\n', '    return "비기능"\n', 'Everything non-functional')],
                  accept=[swap('    return "비기능" if any(word in text for word in quality_words) else "기능"\n',
                               '    for word in quality_words:\n        if word in text:\n            return "비기능"\n    return "기능"\n', 'Loop')]),
    one_line_step('stp_1cc7f584-28c0-434d-94d1-7aa29616ea67', '상충하는 업무 규칙을 찾으세요',
                  '같은 대상에 서로 다른 결론을 내는 규칙(상충)을 코드로 찾아 확정할 대상으로 남겨요.',
                  '음수 정정은 금지인데, 다른 문서에는 관리자면 허용이라고 해요.\n\n'
                  '요구 분석에서는 같은 대상에 서로 다른 결론이 있으면 상충으로 찾고, 담당자와 하나의 조건으로 확정해요. '
                  '어느 문서가 최근인지로 혼자 고르지 않아요. rules는 (대상, 결론, 출처) 목록이에요.',
                  'conflicts 줄을 고쳐 같은 대상에 서로 다른 결론이 있는 대상(상충)을 찾으세요. 채점은 다른 규칙으로도 실행해요.',
                  r3, 'conflicts = []\n', 'conflicts = sorted({t for t, r, _ in rules for t2, r2, _ in rules if t == t2 and r != r2})\n',
                  ['같은 대상끼리 결론이 다른 짝이 있으면 그 대상은 상충이에요.'],
                  ('상충하는 업무 규칙을 찾는 문제예요.', '상충이 없어 그대로 구현한다고 나왔어요. 찾지 않았거든요.',
                   '같은 대상에 다른 결론이 있는 짝을 찾아요.', '음수 정정이 상충이에요. 담당자와 확정할 일로 나왔어요.',
                   '조심하세요. 최근 문서를 따르면 상충이 숨어요. 다른 문서를 믿은 사용자에게 오류가 돼요.'),
                  edit('conflicts = []', 'conflicts = sorted({t for t, r, _ in rules for t2, r2, _ in rules if t == t2 and r != r2})'),
                  'if t == t2 and r != r2',
                  '이 스텝의 실제 실수(최근 문서로 혼자 고르기)와 그 결과를 정확히 말해요.',
                  first='print("상충', last='print("다음',
                  cases=[{'rules': [['수량 상한', '9', 'a'], ['수량 상한', '9', 'b']]},
                         {'rules': [['정정 사유', '필수', 'a'], ['정정 사유', '선택', 'b'], ['음수 정정', '금지', 'c']]}],
                  reject=[swap('conflicts = sorted({t for t, r, _ in rules for t2, r2, _ in rules if t == t2 and r != r2})\n',
                               'conflicts = ["음수 정정"]\n', 'Typing the result')],
                  accept=[swap('conflicts = sorted({t for t, r, _ in rules for t2, r2, _ in rules if t == t2 and r != r2})\n',
                               'conflicts = sorted(t for t in {t for t, _, _ in rules} if len({r for t2, r, _ in rules if t2 == t}) > 1)\n', 'Count conclusions')]),
    one_line_step('stp_cc9c7c62-398b-424c-9c64-e4c38ddf29fa', '테스트와 연결되지 않은 요구를 찾으세요',
                  '요구와 테스트의 추적 연결(추적성)로 검증되지 않은 요구를 코드로 찾아요.',
                  '음수 정정 거절 요구가 구현돼 있어요. 그런데 이 요구를 검증하는 테스트가 있을까요?\n\n'
                  '추적성(traceability)은 요구가 설계·코드·테스트와 어떻게 이어지는지 따라갈 수 있는 성질이에요. '
                  'tests는 테스트 → 검증하는 요구 번호예요. 요구 문자열의 첫 낱말이 번호예요.',
                  'missing 줄을 고쳐 검증하는 테스트가 연결되지 않은 요구를 찾으세요. 채점은 다른 요구와 테스트로도 실행해요.',
                  r4, 'missing = []\n', 'missing = [r for r in reqs if r.split()[0] not in tests.values()]\n',
                  ['테스트가 가리키는 요구 번호에 없으면 검증되지 않은 요구예요.'],
                  ('요구와 테스트의 빈 연결을 찾는 문제예요.', '테스트 없는 요구가 비어 있어요. 연결을 따라가지 않았거든요.',
                   '테스트가 가리키는 번호에 없는 요구를 골라요.', 'R2 음수 정정 거절이 테스트와 연결되지 않았어요.',
                   '조심하세요. 구현 코드가 있다고 검증된 것은 아니에요. 테스트가 연결돼야 해요.'),
                  edit('missing = []', 'missing = [r for r in reqs if r.split()[0] not in tests.values()]'), 'not in tests.values()',
                  '이 스텝의 실제 실수(구현이 있으면 검증됐다고 보기)와 그 결과를 정확히 말해요.',
                  first='print("추적', last='print("테스트',
                  cases=[{'reqs': ['R1 조회', 'R2 정정'], 'tests': {'T9': 'R2', 'T8': 'R1'}},
                         {'reqs': ['R4 내보내기', 'R5 알림', 'R6 로그인'], 'tests': {'T1': 'R5'}}],
                  reject=[swap('missing = [r for r in reqs if r.split()[0] not in tests.values()]\n', 'missing = ["R2 음수 정정 거절"]\n', 'Typing the result')],
                  accept=[swap('missing = [r for r in reqs if r.split()[0] not in tests.values()]\n',
                               'missing = [r for r in reqs if not any(v == r.split()[0] for v in tests.values())]\n', 'any()')]),
    one_line_step('stp_e92fc298-d5f0-49c8-8f1e-4f444aa255af', '유스케이스의 행위자만 고르세요',
                  '행위자는 시스템 밖에서 상호작용하는 사람·외부 시스템이고, 내부 저장소·모듈이 아님을 코드로 구별해요.',
                  '재고 정정 유스케이스를 그려요. 후보에 관리자, 재고 표, 결제 시스템, 검증 모듈이 있어요.\n\n'
                  '유스케이스의 행위자(actor)는 시스템 밖에서 시스템과 상호작용하는 사람의 역할이나 외부 시스템이에요. '
                  'DB 테이블이나 내부 모듈은 시스템 안의 부품이라 행위자가 아니에요.',
                  'actors 줄을 고쳐 시스템 밖에서 상호작용하는 것(사람·외부 시스템)만 행위자로 고르세요. 채점은 다른 후보로도 실행해요.',
                  r5, 'actors = [name for name, kind in elements]\n',
                  'actors = [name for name, kind in elements if kind in ("사람", "외부 시스템")]\n',
                  ['시스템 밖의 사람 역할과 외부 시스템만 행위자예요.'],
                  ('유스케이스의 행위자를 고르는 문제예요.', '재고 표와 검증 모듈까지 행위자로 나왔어요.',
                   '사람과 외부 시스템만 남겨요.', '관리자와 결제 시스템만 행위자예요.',
                   '조심하세요. DB 테이블만 빼면 내부 모듈이 남아요. 시스템 안의 부품은 모두 빼야 해요.'),
                  edit('actors = [name for name, kind in elements]', 'actors = [name for name, kind in elements if kind in ("사람", "외부 시스템")]'),
                  'if kind in ("사람", "외부 시스템")',
                  '이 스텝의 실제 실수(DB 테이블만 빼기)와 그 결과를 정확히 말해요.',
                  first='print("유스', last='print("유스',
                  cases=[{'elements': [['점원', '사람'], ['감사 로그', '내부 모듈'], ['창고 API', '외부 시스템'], ['상품 표', 'DB 테이블']]}],
                  reject=[swap('actors = [name for name, kind in elements if kind in ("사람", "외부 시스템")]\n',
                               'actors = [name for name, kind in elements if kind != "DB 테이블"]\n', 'Dropping only the table')],
                  accept=[swap('actors = [name for name, kind in elements if kind in ("사람", "외부 시스템")]\n',
                               'actors = [name for name, kind in elements if kind not in ("DB 테이블", "내부 모듈")]\n', 'Excluding the inside')]),
    one_line_step('stp_687536f9-1b95-49da-9876-05157da8c6c5', '상태 머신의 전이만 따르게 하세요',
                  '상태 머신 모델은 상태와 허용된 전이를 정의하고, 표에 없는 전이를 막음을 코드로 확인해요.',
                  '정정 요청은 대기 → 승인됨 → 반영됨으로 바뀌어요. 승인 전에 반영되면 안 돼요.\n\n'
                  '이런 상태 변화는 상태 머신 모델(상태 다이어그램)로 나타내요. transitions는 (현재 상태, 사건) → 다음 상태 표예요. '
                  '`dict.get(키, 기본값)`은 키가 없으면 기본값을 돌려줘요.',
                  'state 줄을 고쳐 표에 있는 전이만 따르고, 표에 없는 전이는 무시하세요. 채점은 다른 사건 순서로도 실행해요.',
                  r6, '    state = event + "됨"\n', '    state = transitions.get((state, event), state)\n',
                  ['표에 없는 (상태, 사건)이면 상태를 그대로 둬요.'],
                  ('상태 머신으로 상태 변화를 막는 문제예요.', '대기에서 바로 반영됨이 됐어요. 승인 전인데요.',
                   '전이 표에 있는 것만 따라요.', '첫 반영은 무시돼 대기이고, 승인 뒤에야 반영됨이에요.',
                   '조심하세요. 사건 이름으로 상태를 바로 정하면 허용되지 않은 순서도 그대로 통과해요.'),
                  edit('state = event + "됨"', 'state = transitions.get((state, event), state)'), 'transitions.get((state, event), state)',
                  '이 스텝의 실제 실수(사건 이름으로 상태를 정하기)와 그 결과를 정확히 말해요.',
                  first='state = "대기"', last='    print(event',
                  cases=[{'events': ['거절', '승인', '반영']}, {'events': ['승인', '승인', '반영']}],
                  reject=[swap('    state = transitions.get((state, event), state)\n', '    state = transitions[(state, event)]\n', 'Crashing on an unknown transition')],
                  accept=[swap('    state = transitions.get((state, event), state)\n',
                               '    state = transitions[(state, event)] if (state, event) in transitions else state\n', 'Membership test')]),
    one_line_step('stp_588a7b86-d20d-4908-bf65-3a32e4685e4d', '요구가 실제 필요를 담았는지 검증하세요',
                  '요구 검증(validation)은 요구가 실제 사용자 필요를 담았는지 보는 일이고, 테스트 통과와 다름을 코드로 확인해요.',
                  '프로그램은 컴파일되고 테스트도 통과해요. 그런데 점원이 원한 정정 이력은 안 보여요.\n\n'
                  '테스트 통과는 요구서대로 만들었는지(검사)를 보여 줘요. 요구 검증은 요구서가 실제 필요를 바르게 담았는지 확인해요. '
                  'needs는 인터뷰로 확인한 필요, spec은 요구서의 기능이에요. `set(a) <= set(b)`는 a의 항목이 모두 b에 있는지예요.',
                  'valid 줄을 고쳐 요구서가 실제 필요를 모두 담았는지 확인하세요. 채점은 다른 필요와 요구서로도 실행해요.',
                  r7, 'valid = tests_passed\n', 'valid = set(needs) <= set(spec)\n',
                  ['요구서(spec)가 실제 필요(needs)를 모두 담아야 검증을 통과해요.'],
                  ('요구 검증과 테스트 통과를 구별하는 문제예요.', '테스트가 통과해 요구 검증도 True로 나왔어요. 정정 이력이 빠졌는데요.',
                   'needs가 spec에 다 들어 있는지 봐요.', '요구 검증이 False예요. 빠진 필요는 정정 이력 조회예요.',
                   '조심하세요. 테스트는 요구서를 기준으로 해요. 요구서가 틀리면 테스트가 통과해도 필요를 놓쳐요.'),
                  edit('valid = tests_passed', 'valid = set(needs) <= set(spec)'), 'set(needs) <= set(spec)',
                  '이 스텝의 실제 실수(테스트 통과를 요구 검증으로 보기)와 그 결과를 정확히 말해요.',
                  first='print("테스트', last='print("빠진',
                  cases=[{'needs': ['수량 정정'], 'spec': ['수량 정정', '이력 조회']}, {'needs': ['조회', '내보내기'], 'spec': ['조회']}],
                  reject=[swap('valid = set(needs) <= set(spec)\n', 'valid = False\n', 'Typing the result')],
                  accept=[swap('valid = set(needs) <= set(spec)\n', 'valid = not (set(needs) - set(spec))\n', 'Empty difference')]),
    one_line_step('stp_20749f7e-dcbd-48bd-a93f-f0176170be00', '바뀐 요구의 영향을 추적표로 모두 찾으세요',
                  '요구가 바뀌면 추적표로 연결된 설계·저장·검증 항목 전체를 영향 범위로 잡음을 코드로 확인해요.',
                  '이력 조회 기간이 7일에서 30일로 바뀌었어요.\n\n'
                  '추적표(links)는 요구마다 연결된 설계·저장·검증 항목이에요. 변경 영향 분석은 이 연결을 따라가 고칠 곳을 모두 찾는 일이에요. '
                  '`목록[:1]`은 첫 항목만 잘라요.',
                  'impact 줄을 고쳐 바뀐 요구에 연결된 모든 항목을 영향 범위로 잡으세요. 채점은 다른 추적표로도 실행해요.',
                  r8, 'impact = links[changed][:1]\n', 'impact = links[changed]\n',
                  ['연결된 설계·저장·검증 항목이 모두 영향을 받아요.'],
                  ('바뀐 요구의 영향을 따라가는 문제예요.', '영향 받는 항목이 설계 D2 하나뿐이에요. 첫 항목만 봤거든요.',
                   '연결된 항목을 모두 잡아요.', '설계 D2, 저장 S1, 시험 T5가 모두 영향 범위예요.',
                   '조심하세요. 코드의 상수 한 곳만 고치면 보관 기간과 시험 경계가 옛 7일로 남아요.'),
                  edit('impact = links[changed][:1]', 'impact = links[changed]'), 'impact = links[changed]',
                  '이 스텝의 실제 실수(코드 상수 한 곳만 고치기)와 그 결과를 정확히 말해요.',
                  first='print("바뀐', last='print("영향',
                  cases=[{'changed': 'R1 수량 정정'}, {'links': {'R9 알림': ['설계 D9', '시험 T9', '시험 T10']}, 'changed': 'R9 알림'}],
                  reject=[swap('impact = links[changed]\n', 'impact = ["설계 D2 조회 기간", "저장 S1 보관 기간", "시험 T5 기간 경계"]\n', 'Typing the items')],
                  accept=[swap('impact = links[changed]\n', 'impact = list(links[changed])\n', 'Copy')]),
    code_step('stp_0fb235ea-afe4-4401-9087-c04d884d4fb8', '배송 요구와 검증·변경 영향을 연결하세요',
              '바뀐 성능 요구의 종류, 검증 한도, 다시 할 시험을 한 프로그램에서 고쳐요.',
              '처음 코드는 R2를 기능 요구로 분류하고, 95% 응답을 옛 2초 한도와 비교하고, R1의 시험을 고른다. '
              '품질 조건 낱말로 비기능을 판정하고, limit와 비교하고, 추적표에서 바뀐 요구의 시험을 골라 비기능·충족 False·T2를 확인한다. 채점은 다른 요구·측정값·연결표로 실행한다.',
              '바뀐 성능 요구의 종류, 검증 한도, 다시 할 시험을 한 프로그램에서 고쳐요.\n\n'
              'R1은 배송 상태 조회 기능이에요. R2는 「동시 사용자 100명에서 조회 응답의 95%가 2초 이내」였고, 이번에 한도를 1초로 바꿨어요. '
              '추적표 links에는 R2 → 성능시험 T2가 있어요. p95는 응답 시간을 정렬했을 때 95%가 그 이하인 값이에요.',
              '세 주석의 지시대로 고치세요. 채점은 다른 요구·측정값·연결표로도 실행해요.',
              ['코드 실행을 눌러 수정 전 결과를 확인하세요.', 'kind 줄에서 품질 조건 낱말로 비기능 요구를 판정하세요.',
               'ok 줄에서 2.0 대신 limit와 비교하세요.', 'retest 줄에서 `links[changed]`를 고르세요.',
               '다시 실행해 결과를 확인하고 작성한 코드를 제출하세요.'],
              c9, c9_sol, x9, {x9.actions[-1]['text']: '연결된 시험을 갱신하지 않는 실제 실수와 그 결과를 정확히 말해요.'},
              cases=[{'limit': 1.5}, {'changed': 'R1', 'limit': 1.0},
                     {'reqs': {'R1': '주문을 접수한다', 'R2': '응답의 95%가 3초 이내'}, 'links': {'R1': ['T7'], 'R2': ['T8', 'T9']}, 'limit': 2.0}],
              reject=[([[O_NEW, 'ok = p95 <= 1.0\n']], 'Typing the new limit'),
                      ([[T_NEW, 'retest = ["T2"]\n']], 'Typing the test')],
              accept=[([[T_NEW, 'retest = list(links[changed])\n']], 'Copy of the linked tests')]),
]
