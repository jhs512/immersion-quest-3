"""engineer-test-cases: every step is a coding step (issue #12, 2026-12-06).

The 8 choice and fill steps (oracle from the requirement, equivalence partitioning, the two values just
outside the boundaries, fixing a wrong expected result, failure vs defect, a reproducible report,
regression testing) become one-line edits in a small Python model of the quantity check 1-9. The output
prints the term next to the result. The final challenge (three typed answers: 2, 9, 회귀 테스트) now
computes both outside values from the range and reruns the earlier passing inputs, which exposes the
regression the shared fix introduced. Prepared cases rerun with other ranges and inputs."""
from _kit import Script, code_step, one_line_step

PRD_SCOPE = ['2챕터·2단원·8스텝으로 같은 수량 검사(정수 1~9)의 시험을 점진적으로 설계해요.',
             '테스트 오라클·동등 분할·경곗값·기대 결과 수정·실패와 결함·재현 기록·회귀 테스트를 작은 Python 모델의 한 줄을 고쳐 실행해요.']
PRD_GRADING = ['모든 스텝: 시작 코드는 실패하고 정답은 통과해요. 실제 Python으로 실행하고 준비 값을 바꾼 사례로 다시 실행해, 결과를 적은 답과 흔한 실수를 거절해요.',
               '마지막 도전: 다른 허용 범위로도 양쪽 경계 바로 밖의 값과 회귀 테스트로 드러나는 결함을 함께 확인해요.']


def edit(before, after):
    return f'`{before.strip()}`를 `{after.strip()}`로 고치세요.'


def swap(after, wrong, label):
    return ([[after, wrong]], label)


RANGE = '# 요구: 수량은 정수 low~high만 허용해요.\nlow = 1\nhigh = 9\n'
t1 = (RANGE + '\n\ndef program(qty):\n    # 지금 프로그램이에요. 결함이 있어요.\n    return qty >= low\n\n\n'
      'value = 10\n# 이 줄을 고쳐 기대 결과를 프로그램이 아니라 요구(low~high)에서 정하세요.\nexpected = program(value)\nactual = program(value)\n'
      'print("입력", value, "기대", "허용" if expected else "거절", "실제", "허용" if actual else "거절")\n'
      'print("시험 결과:", "통과" if expected == actual else "실패")\n')
t2 = (RANGE + 'inputs = [-3, 0, 1, 5, 9, 10, 42]\n\n\ndef partition(x):\n'
      '    # 이 줄을 고쳐 같은 성질(최솟값 미만·허용·최댓값 초과)의 입력을 같은 분할로 묶으세요.\n    return x\n\n\n'
      'classes = {}\nfor x in inputs:\n    classes.setdefault(partition(x), []).append(x)\n'
      'print("동등 분할:", classes)\nprint("분할마다 대표값 하나면 시험", len(classes), "개")\n')
t3 = (RANGE + '# 이 줄을 고쳐 허용 최솟값 바로 아래 정수를 구하세요.\nbelow = low\n'
      'print("최솟값", low, "바로 밖:", below, "→", "허용" if low <= below <= high else "거절")\n')
t4 = (RANGE + '# 이 줄을 고쳐 허용 최댓값 바로 위 정수를 구하세요.\nabove = high\n'
      'print("최댓값", high, "바로 밖:", above, "→", "허용" if low <= above <= high else "거절")\n')
t5 = (RANGE + '# (입력, 기대 결과) 시험표예요. 마지막 기대 결과가 요구와 달라요.\ntests = [[1, True], [9, True], [10, True]]\n\n\n'
      'def program(qty):\n    return low <= qty <= high + 1\n\n\n'
      '# 이 줄을 고쳐 기대 결과를 요구에서 다시 계산해 시험표를 바로잡으세요.\nfixed = tests\n'
      'for value, expected in fixed:\n    print(value, "기대", expected, "실제", program(value), "통과" if expected == program(value) else "실패")\n')
t6 = (RANGE + '\n\ndef check(qty):\n    return low <= qty <= high + 1\n\n\n'
      'inputs = [9, 10]\nobserved = {q: check(q) for q in inputs}\n'
      '# 이 줄을 고쳐 요구와 다르게 동작한 입력(실패)을 고르세요.\nfailures = []\n'
      'print("관찰:", observed)\nprint("실패(관찰한 현상):", failures)\nprint("결함(원인):", "high + 1 비교식" if failures else "없음")\n')
t7 = ('report = {"제목": "수량 오류"}\n'
      'details = {"버전": "1.4.2", "준비": "P1 재고 3", "입력": 10, "기대": "거절", "실제": "허용"}\n'
      'needed = ["버전", "준비", "입력", "기대", "실제"]\n'
      '# 이 줄을 고쳐 재현에 필요한 기록(details)을 결함 보고에 모두 더하세요.\nreport.update({})\n'
      'print("빠진 기록:", [k for k in needed if k not in report])\nprint("재현 가능:", all(k in report for k in needed))\n')
t8 = (RANGE + '\n\ndef check(qty):\n    # 10을 거절하도록 고친 비교식이에요. 최솟값 쪽도 함께 바뀌었어요.\n    return low < qty <= high\n\n\n'
      'fixed_case = [10]\nold_cases = [1, 5, 9]\n'
      '# 이 줄을 고쳐 수정 확인(fixed_case)과 함께 기존 정상 입력(old_cases)도 다시 실행하세요.\nrun = fixed_case\n'
      'for q in run:\n    print(q, "실제", "허용" if check(q) else "거절", "기대", "허용" if low <= q <= high else "거절")\n'
      'print("다시 실행한 시험:", len(run))\n')

c9 = '''# 요구: 수량은 정수 low~high만 허용해요. low와 high의 성공 시험은 이미 있어요.
low = 3
high = 8
inputs_before = [3, 5, 8]


def check(qty):
    # 공통 검증 함수를 고쳤어요. 최솟값 쪽 비교가 함께 바뀌었어요.
    return low < qty <= high


# 1) 이 줄을 고쳐 최솟값 바로 밖의 입력을 구하세요.
low_out = low
# 2) 이 줄을 고쳐 최댓값 바로 밖의 입력을 구하세요.
high_out = high
for q in (low_out, high_out):
    print("경계 밖", q, "→", "허용" if check(q) else "거절")
# 3) 이 줄을 고쳐 이전에 통과한 입력도 다시 실행하세요(회귀 테스트).
regression = []
broken = [q for q in regression if not check(q)]
print("회귀 테스트로 깨진 입력:", broken)
'''
L_OLD, L_NEW = 'low_out = low\n', 'low_out = low - 1\n'
H_OLD, H_NEW = 'high_out = high\n', 'high_out = high + 1\n'
G_OLD, G_NEW = 'regression = []\n', 'regression = inputs_before\n'
c9_sol = (c9.replace(L_OLD, '# 경곗값 분석: 경계 바로 밖은 최솟값보다 1 작은 값이에요.\n' + L_NEW)
          .replace(H_OLD, '# 최댓값 쪽 바로 밖은 1 큰 값이에요.\n' + H_NEW)
          .replace(G_OLD, '# 수정 뒤 예전에 통과한 입력을 다시 돌려 기존 기능이 깨지지 않았는지 봐요.\n' + G_NEW))
x9 = (Script(c9)
      .say('마지막 도전이에요. 양쪽 경계 밖 시험과 수정 뒤 회귀 테스트를 한 프로그램에서 고쳐요.',
           'text:양쪽 경계 밖 시험과 수정 뒤 회귀 테스트를 한 프로그램에서 고쳐요.')
      .run('for q in', 'print("회귀')
      .say('경계 밖이 3과 8이에요. 사실 경계값이죠. 회귀 테스트는 비어 있어요.', 'output')
      .patch(L_OLD, L_NEW, '최솟값에서 1을 빼요.')
      .patch(H_OLD, H_NEW, '최댓값에 1을 더해요.')
      .run('for q in', '    print("경계')
      .say('2와 9가 모두 거절돼요.', 'output')
      .patch(G_OLD, G_NEW, '예전에 통과한 입력을 다시 돌려요.')
      .run('print("회귀', 'print("회귀')
      .say('3이 깨졌어요. 수정이 최솟값을 거절하게 만들었어요.', 'output')
      .say('조심하세요. 새 경계 시험만 돌리면 2와 9가 거절돼 통과한 것처럼 보여요. 깨진 3은 회귀 테스트만 잡아요.',
           'code:regression = inputs_before'))

SPECS = [
    one_line_step('stp_fabeca8f-a0c1-4de6-904d-49fe0be81187', '기대 결과를 요구에서 정하세요',
                  '시험의 기대 결과(테스트 오라클)는 지금 프로그램이 아니라 요구에서 정함을 코드로 확인해요.',
                  '요구는 수량을 정수 1~9만 허용해요. 입력 10을 넣는 시험을 만들어요.\n\n'
                  '기대 결과를 정하는 기준을 테스트 오라클이라고 해요. 기준은 요구예요. 지금 프로그램의 동작을 기대 결과로 쓰면 결함도 통과해요.',
                  'expected 줄을 고쳐 기대 결과를 프로그램이 아니라 요구(low~high)에서 정하세요. 채점은 다른 입력으로도 실행해요.',
                  t1, 'expected = program(value)\n', 'expected = low <= value <= high\n',
                  ['요구 범위 안이면 허용, 밖이면 거절이 기대 결과예요.'],
                  ('기대 결과를 요구에서 정하는 문제예요.', '기대와 실제가 모두 허용이라 통과했어요. 프로그램을 기준으로 삼았거든요.',
                   '기대 결과를 요구 범위로 계산해요.', '기대는 거절, 실제는 허용이라 시험이 실패해요. 결함을 찾았어요.',
                   '조심하세요. 지금 프로그램의 결과를 기대값으로 쓰면 어떤 결함도 시험을 통과해요.'),
                  edit('expected = program(value)', 'expected = low <= value <= high'), 'expected = low <= value <= high',
                  '이 스텝의 실제 실수(프로그램 결과를 기대값으로 쓰기)와 그 결과를 정확히 말해요.',
                  first='print("입력', last='print("시험',
                  cases=[{'value': 5}, {'value': 15}, {'value': 25, 'high': 20}],
                  reject=[swap('expected = low <= value <= high\n', 'expected = False\n', 'Typing the result')],
                  accept=[swap('expected = low <= value <= high\n', 'expected = value in range(low, high + 1)\n', 'range()')]),
    one_line_step('stp_74c2b906-7b49-45d8-94be-477c9888df9e', '같은 성질의 입력을 동등 분할로 묶으세요',
                  '같은 결과를 내는 입력을 한 분할로 묶어 대표값만 시험하는 동등 분할을 코드로 확인해요.',
                  '입력 후보가 여러 개예요. 모두 시험하지 않고 같은 성질끼리 묶으려고 해요.\n\n'
                  '동등 분할은 프로그램이 같게 처리할 입력을 한 묶음(분할)으로 나누는 설계 기법이에요. '
                  '여기서는 최솟값 미만, 허용, 최댓값 초과의 세 분할이에요. 경곗값 분석은 분할의 경계를 따로 보는 기법이에요.',
                  'partition의 return 줄을 고쳐 같은 성질(최솟값 미만·허용·최댓값 초과)의 입력을 같은 분할로 묶으세요. 채점은 다른 범위와 입력으로도 실행해요.',
                  t2, '    return x\n', '    return "미만" if x < low else "초과" if x > high else "허용"\n',
                  ['결과가 같을 입력끼리 같은 이름의 분할로 묶어요.'],
                  ('동등 분할로 입력을 묶는 문제예요.', '입력마다 따로 분할이 생겨 시험이 7개예요.',
                   '미만·허용·초과로 묶어요.', '분할이 세 개라 대표값 시험도 3개면 돼요.',
                   '조심하세요. high 이하인지만 보면 0 이하와 허용 범위가 한 분할로 섞여요.'),
                  edit('return x', 'return "미만" if x < low else "초과" if x > high else "허용"'), '"미만" if x < low',
                  '이 스텝의 실제 실수(한쪽 경계만 보기)와 그 결과를 정확히 말해요.',
                  first='print("동등', last='print("분할',
                  cases=[{'low': 3, 'high': 8, 'inputs': [1, 3, 8, 9]}, {'inputs': [5, 6]}],
                  reject=[swap('    return "미만" if x < low else "초과" if x > high else "허용"\n', '    return x <= high\n', 'One boundary only')],
                  accept=[swap('    return "미만" if x < low else "초과" if x > high else "허용"\n',
                               '    if x < low:\n        return "미만"\n    if x > high:\n        return "초과"\n    return "허용"\n', 'if statements')]),
    one_line_step('stp_22256978-ba41-479a-a271-d04b9c73fac6', '허용 최솟값 바로 밖을 구하세요',
                  '경곗값 분석으로 허용 최솟값 바로 아래 값을 범위에서 계산해요.',
                  '허용 범위가 정해졌어요. 결함은 경계에서 자주 생겨요.\n\n'
                  '경곗값 분석은 경계값과 그 바로 밖의 값을 시험하는 기법이에요. 정수 범위의 최솟값 바로 밖은 최솟값보다 1 작은 값이에요.',
                  'below 줄을 고쳐 허용 최솟값 바로 아래 정수를 구하세요. 채점은 다른 범위로도 실행해요.',
                  t3, 'below = low\n', 'below = low - 1\n',
                  ['최솟값보다 1 작은 값이 바로 밖이에요.'],
                  ('허용 최솟값 바로 밖을 찾는 문제예요.', '바로 밖이 1이라 허용돼요. 경계값 자체거든요.',
                   '최솟값에서 1을 빼요.', '바로 밖은 0이고 거절돼요.',
                   '조심하세요. 0을 그대로 적으면 범위가 바뀔 때 시험이 경계에서 벗어나요.'),
                  edit('below = low', 'below = low - 1'), 'below = low - 1',
                  '이 스텝의 실제 실수(값을 고정해 적기)와 그 결과를 정확히 말해요.',
                  first='print("최솟값', last='print("최솟값',
                  cases=[{'low': 3, 'high': 8}, {'low': -2, 'high': 2}],
                  reject=[swap('below = low - 1\n', 'below = 0\n', 'Typing 0')],
                  accept=[swap('below = low - 1\n', 'below = -1 + low\n', 'Reordered')]),
    one_line_step('stp_dd1b78b0-e017-4daa-8938-d83fb0cb1a0f', '허용 최댓값 바로 밖을 구하세요',
                  '경곗값 분석으로 허용 최댓값 바로 위 값을 범위에서 계산해요.',
                  '이번에는 최댓값 쪽 경계예요.\n\n'
                  '정수 범위의 최댓값 바로 밖은 최댓값보다 1 큰 값이에요. 앞 스텝의 최솟값 쪽과 함께 두면 경계 양쪽을 시험할 수 있어요.',
                  'above 줄을 고쳐 허용 최댓값 바로 위 정수를 구하세요. 채점은 다른 범위로도 실행해요.',
                  t4, 'above = high\n', 'above = high + 1\n',
                  ['최댓값보다 1 큰 값이 바로 밖이에요.'],
                  ('허용 최댓값 바로 밖을 찾는 문제예요.', '바로 밖이 9라 허용돼요. 경계값 자체거든요.',
                   '최댓값에 1을 더해요.', '바로 밖은 10이고 거절돼요.',
                   '조심하세요. 최댓값을 그대로 시험하면 경계 안쪽만 확인해 「10 허용」 결함을 놓쳐요.'),
                  edit('above = high', 'above = high + 1'), 'above = high + 1',
                  '이 스텝의 실제 실수(경계값만 시험하기)와 그 결과를 정확히 말해요.',
                  first='print("최댓값', last='print("최댓값',
                  cases=[{'low': 3, 'high': 8}, {'low': 0, 'high': 99}],
                  reject=[swap('above = high + 1\n', 'above = 10\n', 'Typing 10')],
                  accept=[swap('above = high + 1\n', 'above = 1 + high\n', 'Reordered')]),
    one_line_step('stp_f786cc4c-2ff5-4e0d-8758-fc259d9ed336', '요구와 다른 기대값을 바로잡으세요',
                  '시험표의 기대 결과가 요구와 다르면 코드보다 먼저 기대 결과(오라클)를 바로잡음을 코드로 확인해요.',
                  '요구는 1~9만 허용하는데, 시험표에는 10을 허용한다고 적혀 있어요. 그래서 결함이 있는 프로그램이 통과해요.\n\n'
                  '시험표가 틀리면 시험은 결함을 지켜 줘요. 기대 결과를 요구에서 다시 계산해 시험표를 바로잡아요. '
                  'tests는 [입력, 기대 결과] 목록이에요.',
                  'fixed 줄을 고쳐 기대 결과를 요구에서 다시 계산해 시험표를 바로잡으세요. 채점은 다른 시험표와 범위로도 실행해요.',
                  t5, 'fixed = tests\n', 'fixed = [[value, low <= value <= high] for value, expected in tests]\n',
                  ['적힌 기대 결과는 버리고 요구 범위로 다시 계산해요.'],
                  ('잘못된 기대값을 바로잡는 문제예요.', '세 시험이 모두 통과해요. 10을 허용한다는 잘못된 기대 때문이에요.',
                   '기대 결과를 요구 범위로 다시 계산해요.', '10의 기대가 False가 되어 시험이 실패해요. 결함이 드러났어요.',
                   '조심하세요. 시험이 통과한다고 코드를 10 허용에 맞추면 요구를 어긴 동작이 굳어져요.'),
                  edit('fixed = tests', 'fixed = [[value, low <= value <= high] for value, expected in tests]'), 'low <= value <= high]',
                  '이 스텝의 실제 실수(통과하는 시험에 코드를 맞추기)와 그 결과를 정확히 말해요.',
                  first='for value', last='    print(value',
                  cases=[{'tests': [[0, True], [5, True]]}, {'low': 2, 'high': 4, 'tests': [[2, False], [5, True], [4, True]]}],
                  reject=[swap('fixed = [[value, low <= value <= high] for value, expected in tests]\n', 'fixed = [[1, True], [9, True], [10, False]]\n', 'Typing the table')],
                  accept=[swap('fixed = [[value, low <= value <= high] for value, expected in tests]\n',
                               'fixed = [[value, value in range(low, high + 1)] for value, _ in tests]\n', 'range()')]),
    one_line_step('stp_d860c32e-84c2-4c89-8330-d48b19eb8c61', '실패 현상과 원인 결함을 나누세요',
                  '관찰한 잘못된 동작(실패)과 그 원인인 코드의 잘못(결함)을 코드로 구별해요.',
                  '시험에서 10이 허용됐어요. 코드를 보니 비교식이 high + 1이에요.\n\n'
                  '실패(failure)는 요구와 다르게 동작하는 관찰한 현상이에요. 결함(defect)은 그 원인인 코드의 잘못이에요. '
                  'observed는 입력 → 프로그램이 허용했는지예요.',
                  'failures 줄을 고쳐 요구와 다르게 동작한 입력(실패)을 고르세요. 채점은 다른 범위와 입력으로도 실행해요.',
                  t6, 'failures = []\n', 'failures = [q for q, ok in observed.items() if ok != (low <= q <= high)]\n',
                  ['관찰한 결과가 요구와 다른 입력이 실패예요.'],
                  ('실패와 결함을 구별하는 문제예요.', '실패도 결함도 없다고 나왔어요. 관찰을 요구와 비교하지 않았거든요.',
                   '관찰 결과가 요구와 다른 입력을 골라요.', '실패는 10이고, 원인 결함은 high + 1 비교식이에요.',
                   '조심하세요. 비교식을 실패로, 10 허용을 결함으로 부르면 거꾸로예요. 현상이 실패, 원인이 결함이에요.'),
                  edit('failures = []', 'failures = [q for q, ok in observed.items() if ok != (low <= q <= high)]'), 'ok != (low <= q <= high)',
                  '이 스텝의 실제 실수(현상과 원인을 바꿔 부르기)와 그 결과를 정확히 말해요.',
                  first='print("관찰', last='print("결함',
                  cases=[{'inputs': [3, 4]}, {'low': 2, 'high': 5, 'inputs': [5, 6, 7]}],
                  reject=[swap('failures = [q for q, ok in observed.items() if ok != (low <= q <= high)]\n', 'failures = [10]\n', 'Typing the input')],
                  accept=[swap('failures = [q for q, ok in observed.items() if ok != (low <= q <= high)]\n',
                               'failures = [q for q in observed if observed[q] != (low <= q <= high)]\n', 'Index lookup')]),
    one_line_step('stp_4a1f990b-1167-458b-b66b-5e476385ce9c', '결함 보고에 재현 조건을 남기세요',
                  '다른 사람이 같은 결함을 재현할 수 있게 버전·준비 상태·입력·기대·실제 결과를 보고에 남겨요.',
                  '「수량 오류」라는 제목만 있는 결함 보고가 왔어요. 개발자는 무엇을 해야 오류가 나는지 몰라요.\n\n'
                  '재현 가능한 결함 보고에는 버전, 준비 상태, 입력, 기대 결과, 실제 결과가 있어요. '
                  '`dict.update(다른 dict)`는 다른 dict의 항목을 모두 더해요.',
                  'report.update 줄을 고쳐 재현에 필요한 기록(details)을 결함 보고에 모두 더하세요. 채점은 다른 기록으로도 실행해요.',
                  t7, 'report.update({})\n', 'report.update(details)\n',
                  ['버전·준비·입력·기대·실제가 있어야 다른 사람이 같은 실패를 재현해요.'],
                  ('재현 가능한 결함 보고를 만드는 문제예요.', '제목만 있어서 다섯 기록이 모두 빠졌어요.',
                   'details를 보고에 더해요.', '빠진 기록이 없고 재현 가능이 True예요.',
                   '조심하세요. 제목만 자세히 고쳐도 입력과 준비 상태가 없으면 재현할 수 없어요.'),
                  edit('report.update({})', 'report.update(details)'), 'report.update(details)',
                  '이 스텝의 실제 실수(제목만 자세히 쓰기)와 그 결과를 정확히 말해요.',
                  first='print("빠진', last='print("재현',
                  cases=[{'details': {'버전': '2.0', '입력': 0}, 'needed': ['버전', '입력']}, {'details': {'버전': '2.0'}, 'needed': ['버전', '입력']}],
                  reject=[swap('report.update(details)\n', 'report.update({"제목": "수량 10 입력 시 허용되는 오류"})\n', 'Longer title only')],
                  accept=[swap('report.update(details)\n', 'report.update(**details)\n', 'Keyword unpacking')]),
    one_line_step('stp_c3c2feb3-ed82-416b-aefe-d6b8786b0c8f', '수정 뒤 기존 입력도 다시 실행하세요',
                  '수정 확인과 별도로 기존 정상 동작을 다시 확인하는 회귀 테스트를 코드로 실행해요.',
                  '비교식을 고쳐 10이 거절되게 했어요. 그런데 고친 식이 최솟값 쪽도 바꿨어요.\n\n'
                  '수정 확인은 고친 결함(10)만 봐요. 회귀 테스트는 수정이 기존 정상 동작을 깨뜨리지 않았는지 이전에 통과한 입력을 다시 실행해요.',
                  'run 줄을 고쳐 수정 확인(fixed_case)과 함께 기존 정상 입력(old_cases)도 다시 실행하세요. 채점은 다른 범위로도 실행해요.',
                  t8, 'run = fixed_case\n', 'run = fixed_case + old_cases\n',
                  ['수정 확인 뒤에 이전에 통과한 입력을 이어서 다시 실행해요.'],
                  ('수정 확인과 회귀 테스트를 나누는 문제예요.', '10이 거절돼 수정이 끝난 것처럼 보여요.',
                   '기존 정상 입력도 함께 실행해요.', '1이 거절돼요. 기대는 허용이라 수정이 기존 동작을 깨뜨렸어요.',
                   '조심하세요. 고친 입력만 다시 보면 수정이 만든 새 결함을 놓쳐요.'),
                  edit('run = fixed_case', 'run = fixed_case + old_cases'), 'run = fixed_case + old_cases',
                  '이 스텝의 실제 실수(고친 입력만 다시 보기)와 그 결과를 정확히 말해요.',
                  first='for q in', last='print("다시',
                  cases=[{'low': 3, 'high': 8, 'fixed_case': [9], 'old_cases': [3, 8]}],
                  reject=[swap('run = fixed_case + old_cases\n', 'run = old_cases\n', 'Dropping the fix check')],
                  accept=[swap('run = fixed_case + old_cases\n', 'run = [*fixed_case, *old_cases]\n', 'Unpacking')]),
    code_step('stp_857c59d1-be37-44d1-87fb-1ff207e08415', '허용 범위의 양쪽 경계 밖 시험을 설계하세요',
              '양쪽 경계 밖 시험과 수정 뒤 회귀 테스트를 한 프로그램에서 고쳐요.',
              '처음 코드는 경계 밖 값으로 경계값 자체를 쓰고 회귀 테스트가 비어 있다. low - 1, high + 1과 이전 입력의 재실행으로 '
              '2와 9의 거절과 회귀로 깨진 3을 확인한다. 채점은 다른 허용 범위로 실행한다.',
              '양쪽 경계 밖 시험과 수정 뒤 회귀 테스트를 한 프로그램에서 고쳐요.\n\n'
              '수량은 정수 3~8만 허용해요. 3과 8의 성공 시험은 이미 있어요. 양쪽 경계 바로 밖의 실패 시험을 더하고, '
              '공통 검증 함수 check를 고친 뒤 이전에 통과한 입력(inputs_before)도 다시 검사해요.',
              '세 주석의 지시대로 고치세요. 채점은 다른 허용 범위로도 실행해요.',
              ['코드 실행을 눌러 수정 전 결과를 확인하세요.', 'low_out을 `low - 1`, high_out을 `high + 1`로 고치세요.',
               'regression을 `inputs_before`로 고치세요.', '다시 실행해 깨진 입력을 확인하세요.', '작성한 코드를 제출하세요.'],
              c9, c9_sol, x9, {x9.actions[-1]['text']: '새 경계 시험만 돌리면 회귀 결함을 놓치는 실제 실수를 말해요.'},
              cases=[{'low': 1, 'high': 9, 'inputs_before': [1, 5, 9]}, {'low': 10, 'high': 20, 'inputs_before': [10, 15, 20]},
                     {'low': 0, 'high': 4, 'inputs_before': [2, 4]}],
              reject=[([[L_NEW, 'low_out = 2\n'], [H_NEW, 'high_out = 9\n']], 'Typing the values'),
                      ([[G_NEW, 'regression = [low_out, high_out]\n']], 'Rerunning only the new tests')],
              accept=[([[G_NEW, 'regression = list(inputs_before)\n']], 'Copy of the earlier inputs')]),
]
