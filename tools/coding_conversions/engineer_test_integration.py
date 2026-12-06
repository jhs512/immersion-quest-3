"""engineer-test-integration: every step is a coding step (issue #12, 2026-12-06).

The 10 choice and fill steps (unit vs integration test, stub, driver, real integration conditions,
statement coverage, branch coverage, statement vs branch, cyclomatic complexity, controlled comparison,
measuring the bottleneck) become one-line edits in small Python programs: the doubles are real functions,
coverage is recorded while the code runs, and the graph metric is computed from the edge list. The
output prints the term next to the result. The final challenge (three typed answers: 100, 50, 스텁) now
computes branch coverage from the recorded outcomes and replaces the missing payment module with a stub.
Prepared cases rerun with other inputs, graphs and measurements."""
from _kit import Script, code_step, one_line_step

PRD_SCOPE = ['3챕터·3단원·10스텝으로 같은 주문 서비스와 창고 모듈의 시험을 점진적으로 바꿔요.',
             '통합 테스트·스텁·드라이버·실제 조건·문장과 분기 커버리지·순환 복잡도·같은 조건 비교·병목 측정을 작은 Python 프로그램의 한 줄을 고쳐 실행해요.']
PRD_GRADING = ['모든 스텝: 시작 코드는 실패하고 정답은 통과해요. 실제 Python으로 실행하고 준비 값을 바꾼 사례로 다시 실행해, 결과를 적은 답과 흔한 실수를 거절해요.',
               '마지막 도전: 다른 주문 입력으로도 실행 중 기록한 문장·분기 커버리지와 없는 하위 결제 모듈을 대신한 스텁의 결과를 함께 확인해요.']


def edit(before, after):
    return f'`{before.strip()}`를 `{after.strip()}`로 고치세요.'


def swap(after, wrong, label):
    return ([[after, wrong]], label)


g1 = ('def service_order(item, qty, warehouse):\n    # 서비스 모듈이 창고 모듈에 보내는 메시지예요.\n    return warehouse({"item": item, "qty": str(qty)})\n\n\n'
      'def real_warehouse(msg):\n    # 실제 창고 모듈은 수량을 정수로 받아요.\n    return "출고" if isinstance(msg["qty"], int) else "거절: 수량 형식"\n\n\n'
      'def fake_warehouse(msg):\n    # 서비스만 따로 검사할 때 쓰던 대역이에요.\n    return "출고"\n\n\n'
      'qty = 2\n# 이 줄을 고쳐 대역 대신 실제 창고 모듈과 연결해 검사하세요.\nwarehouse = fake_warehouse\n'
      'print("검사 종류:", "통합 테스트" if warehouse is real_warehouse else "단위 테스트(창고는 대역)")\n'
      'print("결과:", service_order("P1", qty, warehouse))\n')
g2 = ('def order_service(item, qty, warehouse):\n    left = warehouse(item)\n    return "주문 접수" if left >= qty else "재고 부족"\n\n\n'
      'stock_answer = 5\n\n\ndef stub_warehouse(item):\n'
      '    # 창고 모듈이 아직 없어 응답을 정하지 않았어요.\n    # 이 줄을 고쳐 창고 대신 고정 응답(stock_answer)을 돌려주세요.\n    return 0\n\n\n'
      'print("스텁 응답:", stub_warehouse("P1"))\nprint("수량 2:", order_service("P1", 2, stub_warehouse))\n'
      'print("수량 7:", order_service("P1", 7, stub_warehouse))\n')
g3 = ('def warehouse_take(stock, qty):\n    # 먼저 완성한 하위 창고 모듈이에요.\n    if qty > stock:\n        raise ValueError("재고 부족")\n    return stock - qty\n\n\n'
      'calls = [[5, 2], [5, 5], [1, 3]]\n\n\ndef driver():\n    # 상위 호출자 대신 하위 모듈을 불러 결과를 모으는 대역이에요.\n    collected = []\n'
      '    for stock, qty in calls:\n        try:\n            collected.append(warehouse_take(stock, qty))\n'
      '        except ValueError as error:\n            collected.append(str(error))\n    return collected\n\n\n'
      '# 이 줄을 고쳐 드라이버를 실행해 하위 모듈의 결과를 확인하세요.\nresults = []\nprint("드라이버 결과:", results)\n')
g4 = ('timeout = 2.0\n# 대역은 즉시 성공해요. 실제 창고는 느리고 오류도 낼 수 있어요.\nstub = {"delay": 0.0, "status": "출고"}\n'
      'real = {"delay": 3.2, "status": "출고"}\n\n\ndef call(warehouse):\n    if warehouse["delay"] > timeout:\n        return "시간 초과"\n'
      '    return warehouse["status"]\n\n\n# 이 줄을 고쳐 대역뿐 아니라 실제 창고 조건(real)으로도 확인하세요.\ntargets = {"스텁": stub}\n'
      'for name, warehouse in targets.items():\n    print(name, "→", call(warehouse))\n')
g5 = ('executed = set()\n\n\ndef check(qty):\n    executed.add("A")\n    if qty > 0:\n        executed.add("B")\n        return "허용"\n'
      '    executed.add("C")\n    return "거절"\n\n\nstatements = ["A", "B", "C"]\ninputs = [3]\nfor q in inputs:\n    check(q)\n'
      '# 이 줄을 고쳐 문장 커버리지를 「실행한 문장 수/전체 문장 수」로 적으세요.\ncoverage = f"{len(executed)}/{len(executed)}"\n'
      'print("실행한 문장:", sorted(executed))\nprint("문장 커버리지:", coverage)\n')
g6 = ('taken = set()\n\n\ndef check(qty):\n    if qty > 9:\n        taken.add("참")\n        return "거절"\n    taken.add("거짓")\n    return "허용"\n\n\n'
      'inputs = [12]\nfor q in inputs:\n    check(q)\n'
      '# 이 줄을 고쳐 지난 분기 결과 수 / 전체 분기 결과 2개를 퍼센트로 구하세요.\npercent = 100 if taken else 0\n'
      'print("지난 분기:", sorted(taken))\nprint("분기 커버리지:", percent, "%")\n')
g7 = ('lines = set()\nbranches = set()\n\n\ndef apply(qty):\n    discount = 0\n    if qty >= 10:\n        branches.add("참")\n'
      '        lines.add("discount = 1")\n        discount = 1\n    else:\n        # 원래 코드에는 거짓 쪽 문장이 없어요. 지난 분기만 기록해요.\n'
      '        branches.add("거짓")\n    return discount\n\n\n'
      '# 이 줄을 고쳐 거짓 분기도 지나는 입력을 하나 더하세요.\ninputs = [12]\nfor q in inputs:\n    apply(q)\n'
      'print("문장 커버리지:", len(lines) * 100 // 1, "%")\nprint("분기 커버리지:", len(branches) * 100 // 2, "%")\n')
g8 = ('# 흐름 그래프의 간선이에요.\nedges = [[1, 2], [2, 3], [2, 4], [3, 5], [4, 5], [5, 2]]\nnodes = {n for edge in edges for n in edge}\n'
      '# 연결 성분 수예요.\nparts = 1\n# 이 줄을 고쳐 V(G) = E - N + 2P로 순환 복잡도를 구하세요.\nv = len(edges) - len(nodes)\n'
      'print("E", len(edges), "N", len(nodes), "P", parts)\nprint("순환 복잡도 V(G):", v)\n')
g9 = ('runs = [{"code": "old", "rows": 10, "ms": 3}, {"code": "new", "rows": 10, "ms": 2},\n'
      '        {"code": "old", "rows": 1000000, "ms": 1500}, {"code": "new", "rows": 1000000, "ms": 900}]\nbaseline = runs[2]\n'
      '# 이 줄을 고쳐 baseline과 자료 행 수(rows)가 같은 새 코드 측정을 고르세요.\n'
      'candidate = next(r for r in runs if r["code"] == "new")\n'
      'print("같은 조건:", baseline["rows"] == candidate["rows"])\nprint("개선(ms):", baseline["ms"] - candidate["ms"])\n')
g10 = ('# 응답 한 번을 구간별로 나눠 잰 시간(ms)이에요.\ntimings = {"호출": 40, "DB": 820, "대기": 120}\n'
       '# 이 줄을 고쳐 측정한 구간 중 가장 오래 걸린 곳(병목)을 고르세요.\nbottleneck = "서버 사양"\n'
       'print("구간별 시간:", timings)\nprint("병목:", bottleneck)\n')

c11 = '''lines = set()
outcomes = set()


def order(qty, member, pay):
    lines.add("s1")
    total = qty * 1000
    big = qty >= 10
    outcomes.add(("대량", big))
    if big:
        lines.add("s2")
        total -= 1000
    vip = member == "vip"
    outcomes.add(("회원", vip))
    if vip:
        lines.add("s3")
        total -= 500
    lines.add("s4")
    return pay(total)


# 하위 결제 모듈은 아직 없어요.
def pay_stub(total):
    # 1) 이 줄을 고쳐 결제 모듈 대신 고정 응답 "승인"을 돌려주는 스텁으로 만드세요.
    return None


tests = [[10, "vip"]]
for qty, member in tests:
    print("주문", qty, member, "→", order(qty, member, pay_stub))
statement = len(lines) * 100 // 4
# 2) 이 줄을 고쳐 분기 커버리지를 지난 분기 결과 수 / 전체 분기 결과 4개로 구하세요.
branch = statement
print("문장 커버리지:", statement, "%")
print("분기 커버리지:", branch, "%")
'''
P_OLD = '    return None\n'
P_NEW = '    return "승인"\n'
B_OLD, B_NEW = 'branch = statement\n', 'branch = len(outcomes) * 100 // 4\n'
c11_sol = (c11.replace(P_OLD, '    # 상위부터 통합할 때 없는 하위 모듈을 대신해 고정 응답을 주는 대역이 스텁이에요.\n' + P_NEW)
           .replace(B_OLD, '# 독립된 if 2개의 참·거짓 결과 4개 중 지난 것만 세요. 모든 문장을 지나도 분기는 덜 지날 수 있어요.\n' + B_NEW))
x11 = (Script(c11)
       .say('마지막 도전이에요. 없는 결제 모듈을 스텁으로 대신하고 분기 커버리지를 따로 구해요.',
            'text:없는 결제 모듈을 스텁으로 대신하고 분기 커버리지를 따로 구해요.')
       .run('tests = ', 'print("분기')
       .say('결제 응답이 None이라 승인 여부를 알 수 없어요.', 'output')
       .patch(P_OLD, P_NEW, '스텁이 고정 응답 승인을 돌려주게 해요.')
       .run('tests = ', 'print("분기')
       .say('주문이 승인됐어요. 문장도 분기도 100%로 나와요.', 'output')
       .patch(B_OLD, B_NEW, '지난 분기 결과 수를 4로 나눠요.')
       .run('print("문장', 'print("분기')
       .say('문장은 100%인데 분기는 50%예요. 두 if의 거짓 쪽은 안 지났어요.', 'output')
       .say('조심하세요. 모든 문장을 실행했다고 분기 커버리지도 100%는 아니에요. 거짓 결과는 따로 지나야 해요.',
            'code:len(outcomes) * 100 // 4'))

SPECS = [
    one_line_step('stp_c3a4be7e-7ffc-48e1-a27a-99ac605cc900', '대역 대신 실제 창고와 연결해 검사하세요',
                  '한 모듈만 보는 단위 테스트와 모듈 사이의 연결을 보는 통합 테스트를 코드로 구별해요.',
                  '서비스는 대역 창고로 따로 검사했을 때 통과했어요. 이제 실제 창고 모듈과의 자료 전달을 확인해요.\n\n'
                  '단위 테스트는 모듈 하나를 따로 검사해요. 통합 테스트는 두 모듈을 연결해 인터페이스로 오가는 자료를 검사해요. '
                  '`a is b`는 두 이름이 같은 함수를 가리키는지 확인해요.',
                  'warehouse 줄을 고쳐 대역 대신 실제 창고 모듈과 연결해 검사하세요. 채점은 다른 수량으로도 실행해요.',
                  g1, 'warehouse = fake_warehouse\n', 'warehouse = real_warehouse\n',
                  ['실제 창고 모듈을 연결해야 두 모듈 사이의 자료 형식 문제가 드러나요.'],
                  ('단위 테스트와 통합 테스트를 구별하는 문제예요.', '대역과 검사해서 출고로 통과했어요. 단위 테스트였거든요.',
                   '실제 창고 모듈을 연결해요.', '통합 테스트에서 수량 형식 오류로 거절됐어요. 서비스가 수량을 문자열로 보냈어요.',
                   '조심하세요. 대역은 무엇이든 받아 줘서, 두 모듈 사이의 형식 결함은 통합 테스트에서만 보여요.'),
                  edit('warehouse = fake_warehouse', 'warehouse = real_warehouse'), 'warehouse = real_warehouse',
                  '이 스텝의 실제 실수(대역 통과를 연결 성공으로 보기)와 그 결과를 정확히 말해요.',
                  first='print("검사', last='print("결과',
                  cases=[{'qty': 7}],
                  reject=[swap('warehouse = real_warehouse\n', 'warehouse = lambda msg: "거절: 수량 형식"\n', 'Fake failure')],
                  accept=[swap('warehouse = real_warehouse\n', 'warehouse = globals()["real_warehouse"]\n', 'Lookup by name')]),
    one_line_step('stp_ed94e52a-d348-4d55-8c79-6fd9a84084bd', '없는 하위 창고를 스텁으로 대신하세요',
                  '상위부터 통합할 때 아직 없는 하위 모듈을 고정 응답의 스텁으로 대신함을 코드로 확인해요.',
                  '상위 주문 서비스부터 연결하는데 하위 창고 모듈이 아직 없어요.\n\n'
                  '하향식 통합에서 없는 하위 모듈을 대신해 정해진 응답을 주는 대역을 스텁(stub)이라고 해요. '
                  'stock_answer가 스텁이 돌려줄 고정 재고예요.',
                  'stub_warehouse의 줄을 고쳐 창고 대신 고정 응답(stock_answer)을 돌려주세요. 채점은 다른 고정 응답으로도 실행해요.',
                  g2, '    return 0\n', '    return stock_answer\n',
                  ['하위 모듈 대신 정해진 값을 돌려주면 상위 모듈을 먼저 검사할 수 있어요.'],
                  ('스텁으로 하위 모듈을 대신하는 문제예요.', '스텁 응답이 0이라 수량 2도 재고 부족이에요.',
                   '고정 응답 stock_answer를 돌려줘요.', '재고 5로 수량 2는 접수, 수량 7은 재고 부족이에요.',
                   '조심하세요. 스텁이 너무 큰 값만 주면 재고 부족 경로를 시험하지 못해요.'),
                  edit('return 0', 'return stock_answer'), 'return stock_answer',
                  '이 스텝의 실제 실수(한 경로만 지나는 고정 응답)와 그 결과를 정확히 말해요.',
                  first='print("스텁', last='print("수량 7',
                  cases=[{'stock_answer': 9}, {'stock_answer': 1}],
                  reject=[swap('    return stock_answer\n', '    return 100\n', 'Always enough stock')],
                  accept=[swap('    return stock_answer\n', '    return int(stock_answer)\n', 'int()')]),
    one_line_step('stp_6ee7a865-5357-490d-a462-44cb4593692b', '드라이버로 하위 창고 모듈을 실행하세요',
                  '상향식 통합에서 아직 없는 상위 호출자를 대신해 하위 모듈을 부르는 드라이버를 코드로 실행해요.',
                  '하위 창고 모듈부터 완성했어요. 그런데 이 모듈을 부를 상위 서비스가 아직 없어요.\n\n'
                  '상향식 통합에서 상위 호출을 흉내 내며 하위 모듈을 부르고 결과를 모으는 대역을 드라이버(driver)라고 해요. '
                  'driver 함수가 calls의 값으로 warehouse_take를 불러요.',
                  'results 줄을 고쳐 드라이버를 실행해 하위 모듈의 결과를 확인하세요. 채점은 다른 호출 값으로도 실행해요.',
                  g3, 'results = []\n', 'results = driver()\n',
                  ['드라이버가 상위 호출자처럼 하위 모듈을 불러 결과를 모아요.'],
                  ('드라이버로 하위 모듈을 검사하는 문제예요.', '결과가 비어 있어요. 하위 모듈을 부른 곳이 없거든요.',
                   '드라이버를 실행해요.', '3, 0, 재고 부족이 나왔어요. 하위 모듈을 혼자 검사했죠.',
                   '조심하세요. 스텁과 드라이버를 바꿔 부르면 안 돼요. 하위를 대신하면 스텁, 상위를 대신하면 드라이버예요.'),
                  edit('results = []', 'results = driver()'), 'results = driver()',
                  '이 스텝의 실제 실수(스텁과 드라이버를 바꿔 부르기)와 그 결과를 정확히 말해요.',
                  first='print("드라이버', last='print("드라이버',
                  cases=[{'calls': [[9, 4], [2, 5]]}],
                  reject=[swap('results = driver()\n', 'results = [3, 0, "재고 부족"]\n', 'Typing the results')],
                  accept=[swap('results = driver()\n', 'results = list(driver())\n', 'Copy')]),
    one_line_step('stp_7ba65835-546d-4e5c-9dab-4224d676787e', '실제 창고의 지연 조건도 확인하세요',
                  '대역의 성공은 실제 통합의 지연·오류를 보여 주지 못하므로 실제 조건으로 다시 확인함을 코드로 봐요.',
                  '대역은 즉시 성공하지만 실제 창고는 느릴 수 있어요.\n\n'
                  '통합 시험에서는 실제 모듈의 지연·오류·자료 형식·상태를 따로 확인해요. '
                  'timeout은 기다릴 최대 시간(초), delay는 응답까지 걸린 시간이에요.',
                  'targets 줄을 고쳐 대역뿐 아니라 실제 창고 조건(real)으로도 확인하세요. 채점은 다른 지연 값으로도 실행해요.',
                  g4, 'targets = {"스텁": stub}\n', 'targets = {"스텁": stub, "실제 창고": real}\n',
                  ['대역과 실제 모듈을 함께 확인해야 지연·오류가 드러나요.'],
                  ('실제 통합에서 달라질 조건을 보는 문제예요.', '스텁만 봐서 출고로 성공했어요.',
                   '실제 창고 조건도 넣어요.', '실제 창고는 3.2초라 시간 초과예요.',
                   '조심하세요. 대역으로 성공했다고 실제 창고도 같은 응답을 준다고 보면 지연을 놓쳐요.'),
                  edit('targets = {"스텁": stub}', 'targets = {"스텁": stub, "실제 창고": real}'), '"실제 창고": real',
                  '이 스텝의 실제 실수(대역 성공을 실제 성공으로 보기)와 그 결과를 정확히 말해요.',
                  first='for name', last='    print(name',
                  cases=[{'real': {'delay': 1.0, 'status': '출고'}}, {'real': {'delay': 0.5, 'status': '오류: 재고 표 잠김'}}],
                  reject=[swap('targets = {"스텁": stub, "실제 창고": real}\n', 'targets = {"스텁": stub, "실제 창고": stub}\n', 'Stub twice')],
                  accept=[swap('targets = {"스텁": stub, "실제 창고": real}\n', 'targets = dict(스텁=stub)\ntargets["실제 창고"] = real\n', 'Adding a key')]),
    one_line_step('stp_2bfdee50-2a3b-4252-9d9e-d4b7f565503f', '실행한 문장 비율을 구하세요',
                  '문장 커버리지는 실행한 문장 수를 전체 문장 수로 나눈 비율임을 실제 실행 기록으로 계산해요.',
                  'check 함수에는 문장 A·B·C가 있어요. 실행할 때마다 지난 문장을 executed에 기록해요.\n\n'
                  '문장 커버리지는 「실행한 문장 수 / 전체 문장 수」예요. 입력 3으로 실행하면 어느 문장을 지날까요?',
                  'coverage 줄을 고쳐 문장 커버리지를 「실행한 문장 수/전체 문장 수」로 적으세요. 채점은 다른 입력으로도 실행해요.',
                  g5, 'coverage = f"{len(executed)}/{len(executed)}"\n', 'coverage = f"{len(executed)}/{len(statements)}"\n',
                  ['분모는 실행한 문장이 아니라 전체 문장 수예요.'],
                  ('문장 커버리지를 계산하는 문제예요.', '2/2로 나왔어요. 분모도 실행한 문장 수를 썼거든요.',
                   '분모를 전체 문장 수로 바꿔요.', 'A와 B만 지나 2/3이에요. C는 실행하지 않았어요.',
                   '조심하세요. 실행한 문장만 세면 늘 100%예요. 분모에는 모든 문장이 들어가야 해요.'),
                  edit('{len(executed)}"', '{len(statements)}"'), '{len(statements)}',
                  '이 스텝의 실제 실수(실행한 문장으로 나누기)와 그 결과를 정확히 말해요.',
                  first='print("실행한', last='print("문장',
                  cases=[{'inputs': [-1]}, {'inputs': [2, 0]}],
                  reject=[swap('coverage = f"{len(executed)}/{len(statements)}"\n', 'coverage = "2/3"\n', 'Typing the ratio')],
                  accept=[swap('coverage = f"{len(executed)}/{len(statements)}"\n', 'coverage = str(len(executed)) + "/" + str(len(statements))\n', 'str()')]),
    one_line_step('stp_cad40e2d-2de7-46bd-960a-84d6d6c59ad9', '지난 분기 비율을 퍼센트로 구하세요',
                  '분기 커버리지는 지난 분기 결과 수를 전체 분기 결과 수로 나눈 비율임을 실행 기록으로 계산해요.',
                  'if 하나에는 참·거짓 두 분기 결과가 있어요. 실행할 때 지난 분기를 taken에 기록해요.\n\n'
                  '분기 커버리지는 「지난 분기 결과 수 / 전체 분기 결과 수」예요. 입력 12는 참 분기만 지나요. '
                  '`//`는 나눗셈의 몫이에요.',
                  'percent 줄을 고쳐 지난 분기 결과 수 / 전체 분기 결과 2개를 퍼센트로 구하세요. 채점은 다른 입력으로도 실행해요.',
                  g6, 'percent = 100 if taken else 0\n', 'percent = len(taken) * 100 // 2\n',
                  ['지난 분기 결과 수를 2로 나눠 퍼센트로 바꿔요.'],
                  ('분기 커버리지를 계산하는 문제예요.', '참 분기만 지났는데 100%로 나왔어요.',
                   '지난 분기 수를 2로 나눠요.', '참만 지나 분기 커버리지는 50%예요.',
                   '조심하세요. 한 분기라도 지났다고 100%로 보면 거짓 분기의 결함을 놓쳐요.'),
                  edit('percent = 100 if taken else 0', 'percent = len(taken) * 100 // 2'), 'len(taken) * 100 // 2',
                  '이 스텝의 실제 실수(한 분기만 지나도 100%로 보기)와 그 결과를 정확히 말해요.',
                  first='print("지난', last='print("분기',
                  cases=[{'inputs': [3, 15]}, {'inputs': [1]}],
                  reject=[swap('percent = len(taken) * 100 // 2\n', 'percent = 50\n', 'Typing 50')],
                  accept=[swap('percent = len(taken) * 100 // 2\n', 'percent = int(len(taken) / 2 * 100)\n', 'Division')]),
    one_line_step('stp_6fdd0a1a-8177-44cd-8fe0-b3b32168b888', '거짓 분기도 지나는 입력을 더하세요',
                  '문장을 모두 실행해도 분기를 모두 지난 것은 아니고, 거짓 분기를 지나는 입력이 따로 필요함을 코드로 확인해요.',
                  'apply 함수는 if의 참에서만 대입해요. 거짓 쪽에는 원래 문장이 없어요.\n\n'
                  '입력 12만 쓰면 대입문을 실행해 문장 커버리지는 100%예요. 하지만 거짓 분기는 안 지났어요. '
                  '분기 커버리지 100%에는 거짓 분기를 지나는 입력도 필요해요.',
                  'inputs 줄을 고쳐 거짓 분기도 지나는 입력을 하나 더하세요. 채점은 출력의 두 커버리지로 확인해요.',
                  g7, 'inputs = [12]\n', 'inputs = [12, 3]\n',
                  ['10보다 작은 입력이 거짓 분기를 지나요.'],
                  ('문장 커버리지와 분기 커버리지를 구별하는 문제예요.', '문장은 100%인데 분기는 50%예요.',
                   '10보다 작은 입력 3을 더해요.', '이제 분기도 100%예요.',
                   '조심하세요. 10 이상인 입력을 더하면 참 분기만 다시 지나 50% 그대로예요.'),
                  edit('inputs = [12]', 'inputs = [12, 3]'), 'inputs = [12, 3]',
                  '이 스텝의 실제 실수(참 분기 입력만 더하기)와 그 결과를 정확히 말해요.',
                  first='print("문장', last='print("분기',
                  reject=[swap('inputs = [12, 3]\n', 'inputs = [12, 15]\n', 'Another true input')],
                  accept=[swap('inputs = [12, 3]\n', 'inputs = [12, 0]\n', 'Another false input')]),
    one_line_step('stp_ba06d7a4-ac87-4980-8a30-648c026cfcb7', '흐름 그래프로 순환 복잡도를 구하세요',
                  '순환 복잡도 V(G) = E − N + 2P를 흐름 그래프의 간선·노드·연결 성분으로 계산해요.',
                  '흐름 그래프의 간선은 1→2, 2→3, 2→4, 3→5, 4→5, 5→2예요. 연결 성분은 1개예요.\n\n'
                  '순환 복잡도(McCabe)는 V(G) = E − N + 2P예요. E는 간선 수, N은 노드 수, P는 연결 성분 수예요. '
                  '독립 경로 수와 같아서 필요한 시험 경로 수의 기준이 돼요.',
                  'v 줄을 고쳐 V(G) = E - N + 2P로 순환 복잡도를 구하세요. 채점은 다른 그래프로도 실행해요.',
                  g8, 'v = len(edges) - len(nodes)\n', 'v = len(edges) - len(nodes) + 2 * parts\n',
                  ['간선 6, 노드 5, 성분 1이라 6 - 5 + 2 = 3이에요.'],
                  ('순환 복잡도를 계산하는 문제예요.', '1로 나왔어요. 2P를 더하지 않았거든요.',
                   '2 * parts를 더해요.', '순환 복잡도는 3이에요.',
                   '조심하세요. 2P 대신 P만 더하면 2가 나와요. 연결 성분 수에 2를 곱해야 해요.'),
                  edit('v = len(edges) - len(nodes)', 'v = len(edges) - len(nodes) + 2 * parts'), '+ 2 * parts',
                  '이 스텝의 실제 실수(P만 더하기)와 그 결과를 정확히 말해요.',
                  first='print("E', last='print("순환',
                  cases=[{'edges': [[1, 2], [2, 3], [3, 1], [3, 4]]}, {'edges': [[1, 2], [3, 4]], 'parts': 2}],
                  reject=[swap('v = len(edges) - len(nodes) + 2 * parts\n', 'v = len(edges) - len(nodes) + parts\n', 'Adding P once'),
                          swap('v = len(edges) - len(nodes) + 2 * parts\n', 'v = 3\n', 'Typing 3')],
                  accept=[swap('v = len(edges) - len(nodes) + 2 * parts\n', 'v = len(edges) - len(nodes) + parts * 2\n', 'Reordered')]),
    one_line_step('stp_7f1a5e1e-766c-4be6-8b5e-c15a88187739', '같은 조건의 측정끼리 비교하세요',
                  '성능 개선은 자료·부하·환경 조건을 맞춘 측정끼리 비교해야 함을 코드로 확인해요.',
                  '옛 코드와 새 코드를 10행과 100만 행 자료로 각각 쟀어요. baseline은 옛 코드의 100만 행 측정이에요.\n\n'
                  '조건이 다른 측정을 비교하면 차이가 코드 때문인지 자료 크기 때문인지 알 수 없어요. '
                  '같은 자료·부하·환경에서 잰 측정끼리 비교해요.',
                  'candidate 줄을 고쳐 baseline과 자료 행 수(rows)가 같은 새 코드 측정을 고르세요. 채점은 다른 측정 순서로도 실행해요.',
                  g9, 'candidate = next(r for r in runs if r["code"] == "new")\n',
                  'candidate = next(r for r in runs if r["code"] == "new" and r["rows"] == baseline["rows"])\n',
                  ['코드만 다르고 행 수는 같은 측정을 골라야 개선을 말할 수 있어요.'],
                  ('비교할 측정의 조건을 맞추는 문제예요.', '10행 측정과 비교해 개선이 1498ms로 나왔어요. 같은 조건이 False예요.',
                   '행 수가 같은 새 코드 측정을 골라요.', '같은 100만 행에서 개선은 600ms예요.',
                   '조심하세요. 처음 찾은 새 코드 측정을 쓰면 순서에 따라 10행 측정과 비교하게 돼요.'),
                  edit('if r["code"] == "new")', 'if r["code"] == "new" and r["rows"] == baseline["rows"])'), 'r["rows"] == baseline["rows"]',
                  '이 스텝의 실제 실수(조건이 다른 측정끼리 비교하기)와 그 결과를 정확히 말해요.',
                  first='print("같은', last='print("개선',
                  cases=[{'runs': [{'code': 'new', 'rows': 10, 'ms': 2}, {'code': 'old', 'rows': 10, 'ms': 3}, {'code': 'old', 'rows': 1000000, 'ms': 1500},
                                   {'code': 'new', 'rows': 1000000, 'ms': 700}]}],
                  reject=[swap('candidate = next(r for r in runs if r["code"] == "new" and r["rows"] == baseline["rows"])\n', 'candidate = runs[1]\n', 'Fixed position')],
                  accept=[swap('candidate = next(r for r in runs if r["code"] == "new" and r["rows"] == baseline["rows"])\n',
                               'candidate = [r for r in runs if r["code"] == "new" and r["rows"] == baseline["rows"]][0]\n', 'List index')]),
    one_line_step('stp_fc47f3db-7a64-435f-8613-9fd22df14c53', '측정한 구간에서 병목을 찾으세요',
                  '성능 문제는 구간을 나눠 측정한 뒤 가장 오래 걸린 곳(병목)부터 바꿈을 코드로 확인해요.',
                  '응답이 느린데 어디서 기다리는지 모르겠어요. 서버 사양부터 올리자는 의견이 있어요.\n\n'
                  '먼저 호출·DB·대기처럼 구간을 나눠 시간을 재고, 가장 오래 걸린 병목을 찾아요. '
                  '`max(dict, key=dict.get)`은 값이 가장 큰 키를 돌려줘요.',
                  'bottleneck 줄을 고쳐 측정한 구간 중 가장 오래 걸린 곳(병목)을 고르세요. 채점은 다른 측정값으로도 실행해요.',
                  g10, 'bottleneck = "서버 사양"\n', 'bottleneck = max(timings, key=timings.get)\n',
                  ['측정값이 가장 큰 구간이 병목이에요.'],
                  ('측정으로 병목을 찾는 문제예요.', '측정과 상관없이 병목을 서버 사양으로 정했어요.',
                   '측정값이 가장 큰 구간을 골라요.', '병목은 820ms인 DB예요.',
                   '조심하세요. 측정 없이 서버 사양을 올리면 DB 대기는 그대로라 느린 응답도 그대로예요.'),
                  edit('bottleneck = "서버 사양"', 'bottleneck = max(timings, key=timings.get)'), 'max(timings, key=timings.get)',
                  '이 스텝의 실제 실수(측정 없이 사양 올리기)와 그 결과를 정확히 말해요.',
                  first='print("구간', last='print("병목',
                  cases=[{'timings': {'호출': 30, 'DB': 90, '대기': 400}}],
                  reject=[swap('bottleneck = max(timings, key=timings.get)\n', 'bottleneck = "DB"\n', 'Typing the section')],
                  accept=[swap('bottleneck = max(timings, key=timings.get)\n', 'bottleneck = max(timings.items(), key=lambda kv: kv[1])[0]\n', 'items()')]),
    code_step('stp_2b70a79d-3d78-4fbb-b3d0-d4161348c5df', '분기 커버리지와 통합 대역을 판단하세요',
              '없는 결제 모듈을 스텁으로 대신하고 분기 커버리지를 따로 구해요.',
              '처음 코드는 결제 응답이 None이고, 분기 커버리지를 문장 커버리지로 적는다. '
              '고정 응답 스텁과 지난 분기 결과 수 / 4로 고쳐 문장 100%·분기 50%를 확인한다. 채점은 다른 주문 입력으로 실행한다.',
              '없는 결제 모듈을 스텁으로 대신하고 분기 커버리지를 따로 구해요.\n\n'
              'order에는 독립된 if가 2개 있어서 참·거짓 분기 결과가 모두 4개예요. 실행문 s1~s4는 지날 때 lines에, 분기 결과는 outcomes에 기록돼요. '
              '상위 주문 모듈부터 통합하는데 하위 결제 모듈은 아직 없어요.',
              '두 주석의 지시대로 고치세요. 채점은 다른 주문 입력으로도 실행해요.',
              ['코드 실행을 눌러 수정 전 결과를 확인하세요.', 'pay_stub이 `"승인"`을 돌려주게 고치세요.',
               'branch 줄을 `len(outcomes) * 100 // 4`로 고치세요.', '다시 실행해 결과를 확인하세요.', '작성한 코드를 제출하세요.'],
              c11, c11_sol, x11, {x11.actions[-1]['text']: '문장 커버리지를 분기 커버리지로 보는 실제 실수를 말해요.'},
              cases=[{'tests': [[3, 'basic']]}, {'tests': [[10, 'vip'], [1, 'basic']]}, {'tests': [[12, 'basic']]}],
              reject=[([[B_NEW, 'branch = 50\n']], 'Typing 50'),
                      ([[B_NEW, 'branch = len(outcomes) * 100 // 2\n']], 'Two outcomes instead of four')],
              accept=[([[B_NEW, 'branch = int(len(outcomes) / 4 * 100)\n']], 'Division')]),
]
