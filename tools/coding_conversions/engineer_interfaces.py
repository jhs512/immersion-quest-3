"""engineer-interfaces: every step is a coding step (issue #12, 2026-12-06).

The 10 judgment choices (unit, data type, accepted vs done, required fields, compatibility of a new
field, timeout vs not processed, idempotent set, deduplicated increase, correlation ID, failure cases of
a contract) become one-line edits in a small Python model of the stock service and the warehouse API.
The output prints the term next to the result. The final challenge (three typed answers: 2.5, 접수,
유지) now converts delay_ms, tells 202 from 200 and keeps request_id on a retry so the warehouse applies
the increase once. Prepared cases rerun with other messages, codes and requests."""
from _kit import Script, code_step, one_line_step

PRD_SCOPE = ['2챕터·2단원·10스텝으로 같은 재고 서비스와 창고 API의 연동을 점진적으로 바꿔요.',
             '단위·자료형·접수와 완료·필수 필드·호환성·시간 초과·멱등성·중복 방지·상관 ID·실패 사례를 작은 Python 모델의 한 줄을 고쳐 실행해요.']
PRD_GRADING = ['모든 스텝: 시작 코드는 실패하고 정답은 통과해요. 실제 Python으로 실행하고 준비 값을 바꾼 사례로 다시 실행해, 결과를 적은 답과 흔한 실수를 거절해요.',
               '마지막 도전: 다른 지연 값·상태 코드로도 초 단위 변환, 접수와 처리 완료의 구별, 재시도 때 같은 request_id로 한 번만 반영됨을 함께 확인해요.']


def edit(before, after):
    return f'`{before.strip()}`를 `{after.strip()}`로 고치세요.'


def swap(after, wrong, label):
    return ([[after, wrong]], label)


i1 = ('# 창고 API가 보낸 값이에요. 우리 서비스의 재고는 낱개 단위예요.\nreceived = {"item": "P1", "qty": 3, "unit": "box"}\n'
      '# 한 상자(box)는 낱개(ea) 12개예요.\nper_box = 12\n'
      '# 이 줄을 고쳐 단위(unit)를 보고 낱개 수로 바꾸세요.\npieces = received["qty"]\n'
      'print("받은 값:", received)\nprint("낱개 재고:", pieces)\n')
i2 = ('import json\n\nbody = \'{"item": "P1", "qty": "3"}\'\ndata = json.loads(body)\n\n\n'
      'def reject(value):\n    raise ValueError(f"qty는 정수여야 해요: {value!r}")\n\n\n'
      'def read_qty(value):\n    # 이 줄을 고쳐 계약대로 정수(int)만 받고, 아니면 reject로 거절하세요.\n    return int(value)\n\n\n'
      'try:\n    print("수량:", repr(read_qty(data["qty"])))\nexcept ValueError as error:\n    print("거절:", error)\n')
i3 = ('# 창고 API의 응답이에요.\nresponse = {"status": 202, "job": "J1"}\n'
      '# 이 줄을 고쳐 200은 "반영 완료", 202는 "접수", 그 밖은 "실패"로 구별하세요.\n'
      'state = "반영 완료" if response["status"] in (200, 202) else "실패"\n'
      'print("HTTP", response["status"], "→", state)\n')
i4 = ('required = ["item", "qty"]\n# 메모는 선택 필드예요.\noptional = ["memo"]\nrequest = {"qty": 2, "memo": ""}\n'
      '# 이 줄을 고쳐 요청에 빠진 필수 필드를 찾으세요.\nmissing = []\n'
      'if missing:\n    print("거절: 필수 필드 누락", missing)\nelse:\n    print("처리: 상품", request.get("item", 0), "수량", request["qty"])\n')
i5 = ('# 기존 수신기가 아는 필드예요.\nknown = ["item", "qty"]\n# 새 버전이 보낼 메시지예요. batch가 새 필드예요.\nmessage = {"item": "P1", "qty": 2, "batch": "B7"}\n\n\n'
      'def old_receiver(msg, strict):\n    unknown = sorted(set(msg) - set(known))\n'
      '    if strict and unknown:\n        return "거절: 모르는 필드 " + ",".join(unknown)\n    return f"처리: {msg[\'item\']} {msg[\'qty\']}"\n\n\n'
      '# 이 줄을 고쳐 관대한 수신기(False)뿐 아니라 엄격한 기존 수신기(True)에서도 확인하세요.\nreceivers = [False]\n'
      'for strict in receivers:\n    print("엄격" if strict else "관대", "→", old_receiver(message, strict))\n'
      'print("버전 호환:", all(old_receiver(message, s).startswith("처리") for s in receivers))\n')
i6 = ('# 창고의 처리 기록이에요.\nwarehouse_log = {"R7": "처리됨"}\nrequest_id = "R7"\n# 응답이 오기 전에 연결이 끊겼어요(시간 초과).\nresponse = None\n'
      '# 이 줄을 고쳐 응답이 없으면 창고 기록을 조회해 상태를 확정하세요.\n'
      'state = "미처리" if response is None else response\nprint("응답:", response)\nprint("판정:", state)\n')
i7 = ('stock = {"P1": 3}\n\n\ndef set_stock(item, value):\n'
      '    # 이 줄을 고쳐 재고를 value로 「맞추는」 요청으로 만드세요.\n    stock[item] += value\n\n\n'
      'requests = [["P1", 7], ["P1", 7]]\nfor item, value in requests:\n    set_stock(item, value)\n    print(item, "맞춤", value, "→", stock[item])\n')
i8 = ('stock = {"P1": 3}\n# 요청 ID → 처음 처리한 결과예요.\ndone = {}\n\n\ndef increase(request_id, item, amount):\n'
      '    if request_id in done:\n        # 이 줄을 고쳐 이미 처리한 요청이면 반영하지 않고 처음 결과를 그대로 돌려주세요.\n        pass\n'
      '    stock[item] += amount\n    done[request_id] = stock[item]\n    return done[request_id]\n\n\n'
      'requests = [["A1", "P1", 1], ["A2", "P1", 1], ["A1", "P1", 1]]\nfor request_id, item, amount in requests:\n'
      '    print(request_id, "응답:", increase(request_id, item, amount))\nprint("최종 재고:", stock)\n')
i9 = ('# (시각, 상관 ID, 내용)이에요.\nservice_log = [["10:00:01", "C1", "창고 호출"], ["10:00:01", "C2", "창고 호출"], ["10:00:03", "C1", "응답 대기 초과"]]\n'
      'warehouse_log = [["10:00:01", "C2", "수량 형식 오류"], ["10:00:02", "C1", "처리 완료"]]\ntarget = "C1"\n'
      'first_time = next(t for t, c, _ in service_log if c == target)\n'
      '# 이 줄을 고쳐 시각이 아니라 같은 상관 ID(target)로 두 기록을 이으세요.\n'
      'trace = [entry for entry in service_log + warehouse_log if entry[0] == first_time]\n'
      'for entry in trace:\n    print(entry)\n')
i10 = ('# 창고 연동 함수예요. 단위 확인에 결함이 있을 수 있어요.\nunits = ["ea", "box"]\n\n\ndef handle(req):\n'
       '    if "item" not in req:\n        return "거절: 누락"\n    if req.get("unit") not in units:\n        return "거절: 단위"\n    return "처리"\n\n\n'
       '# 계약은 낱개(ea)만 받아요. (요청, 기대 결과)예요.\ncases = [[{"item": "P1", "qty": 1, "unit": "ea"}, "처리"]]\n'
       '# 이 줄을 고쳐 필수 필드 누락과 잘못된 단위(box)의 실패 사례도 기대 결과와 함께 더하세요.\ncases += []\n'
       'failed = [req for req, expected in cases if handle(req) != expected]\n'
       'print("시험 수:", len(cases))\nprint("계약 위반:", failed)\n')

c11 = '''stock = {"P1": 3}
done = {}


def warehouse(request_id, amount):
    # 창고는 처음 보는 request_id만 반영해요.
    if request_id not in done:
        stock["P1"] += amount
        done[request_id] = stock["P1"]
    return done[request_id]


data = {"delay_ms": 2500, "status": 202}
# 1) 이 줄을 고쳐 밀리초(delay_ms)를 초로 바꾸세요.
delay = data["delay_ms"]
print("다시 확인까지:", delay, "초")
# 2) 이 줄을 고쳐 200은 "처리 완료", 202는 "접수"로 구별하세요.
state = "처리 완료" if data["status"] in (200, 202) else "실패"
print("상태:", state)
counter = [0]


def new_id():
    counter[0] += 1
    return f"R{counter[0]}"


first = new_id()
warehouse(first, 1)
# 3) 이 줄을 고쳐 같은 업무 요청을 재시도할 때 request_id를 유지하세요.
retry = new_id()
warehouse(retry, 1)
print("재시도 뒤 재고:", stock["P1"])
'''
D_OLD, D_NEW = 'delay = data["delay_ms"]\n', 'delay = data["delay_ms"] / 1000\n'
S_OLD = 'state = "처리 완료" if data["status"] in (200, 202) else "실패"\n'
S_NEW = 'state = {200: "처리 완료", 202: "접수"}.get(data["status"], "실패")\n'
R_OLD, R_NEW = 'retry = new_id()\n', 'retry = first\n'
c11_sol = (c11.replace(D_OLD, '# 1초는 1000밀리초예요. 단위를 바꾸지 않으면 2500초를 기다려요.\n' + D_NEW)
           .replace(S_OLD, '# 202 Accepted는 접수만 했다는 계약이에요. 처리 완료는 200이에요.\n' + S_NEW)
           .replace(R_OLD, '# 같은 업무 요청은 같은 request_id로 재시도해야 창고가 한 번만 반영해요(멱등성).\n' + R_NEW))
x11 = (Script(c11)
       .say('마지막 도전이에요. 단위 변환, 접수와 완료, 재시도의 request_id를 한 프로그램에서 고쳐요.',
            'text:단위 변환, 접수와 완료, 재시도의 request_id를 한 프로그램에서 고쳐요.')
       .run('print("다시', 'print("재시도')
       .say('2500초를 기다리고, 접수를 처리 완료로 보고, 재고가 5로 두 번 늘었어요.', 'output')
       .patch(D_OLD, D_NEW, '밀리초를 1000으로 나눠 초로 바꿔요.')
       .run('print("다시', 'print("다시')
       .say('다시 확인까지 2.5초예요.', 'output')
       .patch(S_OLD, S_NEW, '200과 202를 따로 구별해요.')
       .run('print("상태', 'print("상태')
       .say('202라서 상태는 접수예요.', 'output')
       .patch(R_OLD, R_NEW, '재시도에도 처음 request_id를 그대로 써요.')
       .run('print("재시도', 'print("재시도')
       .say('재고가 4예요. 같은 요청은 한 번만 반영됐어요.', 'output')
       .say('조심하세요. 재시도마다 새 request_id를 만들면 창고는 다른 요청으로 보고 또 반영해요.',
            'code:retry = first'))

SPECS = [
    one_line_step('stp_921c8863-5e3c-4b42-ae6f-8367bf96c552', '받은 수량의 단위를 낱개로 바꾸세요',
                  '연동 전에 필드의 의미·단위를 맞추고 변환 규칙을 코드로 적용해요.',
                  '창고 API는 상자(box) 단위로, 우리 서비스는 낱개(ea) 단위로 재고를 다뤄요.\n\n'
                  '같은 이름의 qty라도 단위가 다르면 다른 값이에요. 인터페이스 명세에는 필드의 의미·단위·형식과 변환 규칙이 있어야 해요. '
                  '한 상자는 12개예요.',
                  'pieces 줄을 고쳐 단위(unit)를 보고 낱개 수로 바꾸세요. 채점은 다른 수량과 단위로도 실행해요.',
                  i1, 'pieces = received["qty"]\n',
                  'pieces = received["qty"] * per_box if received["unit"] == "box" else received["qty"]\n',
                  ['상자 단위면 12를 곱해 낱개로 바꾸고, 낱개 단위면 그대로 써요.'],
                  ('받은 값의 단위를 맞추는 문제예요.', '상자 3개가 낱개 3개로 들어왔어요. 단위를 보지 않았거든요.',
                   '단위가 box면 12를 곱해요.', '낱개 재고가 36이에요.',
                   '조심하세요. 언제나 12를 곱하면 낱개로 온 값까지 12배가 돼요. 단위를 확인해야 해요.'),
                  edit('pieces = received["qty"]', 'pieces = received["qty"] * per_box if received["unit"] == "box" else received["qty"]'),
                  'if received["unit"] == "box"',
                  '이 스텝의 실제 실수(단위 확인 없이 늘 곱하기)와 그 결과를 정확히 말해요.',
                  first='print("받은', last='print("낱개',
                  cases=[{'received': {'item': 'P2', 'qty': 5, 'unit': 'ea'}}, {'received': {'item': 'P3', 'qty': 2, 'unit': 'box'}, 'per_box': 10}],
                  reject=[swap('pieces = received["qty"] * per_box if received["unit"] == "box" else received["qty"]\n',
                               'pieces = received["qty"] * per_box\n', 'Always multiplying')],
                  accept=[swap('pieces = received["qty"] * per_box if received["unit"] == "box" else received["qty"]\n',
                               'pieces = received["qty"] * (per_box if received["unit"] == "box" else 1)\n', 'Factor')]),
    one_line_step('stp_d04f10a8-5495-488a-8b19-bab2f395f813', '문자열 수량을 계약대로 거절하세요',
                  '연동 계약에서 자료형과 잘못된 값의 거절 규칙을 정하고 코드로 적용해요.',
                  'JSON으로 "3"(문자열)과 3(숫자)이 오갈 수 있어요. 계약은 qty를 정수로 정했어요.\n\n'
                  '받는 쪽이 알아서 바꾸면 "3.5"나 "삼"이 올 때 동작이 제각각이 돼요. 자료형과 거절 규칙을 계약에 적고 그대로 지켜요. '
                  '`type(value) is int`는 값이 정수인지 확인해요. `repr`은 문자열이면 따옴표를 붙여 보여 줘요.',
                  'read_qty의 return 줄을 고쳐 계약대로 정수(int)만 받고, 아니면 reject로 거절하세요. 채점은 다른 본문으로도 실행해요.',
                  i2, '    return int(value)\n', '    return value if type(value) is int else reject(value)\n',
                  ['정수면 그대로 쓰고, 아니면 계약 위반으로 거절해요.'],
                  ('자료형 계약을 지키는 문제예요.', '문자열 "3"이 정수 3으로 바뀌어 처리됐어요.',
                   '정수만 받고 나머지는 reject로 거절해요.', '거절이에요. qty가 문자열 \'3\'이었거든요.',
                   '조심하세요. 값을 그대로 돌려주면 문자열 \'3\'이 계산에 들어가 나중에 오류가 나요.'),
                  edit('return int(value)', 'return value if type(value) is int else reject(value)'), 'type(value) is int',
                  '이 스텝의 실제 실수(검사 없이 그대로 쓰기)와 그 결과를 정확히 말해요.',
                  first='try:', last='    print("거절',
                  cases=[{'body': '{"item": "P1", "qty": 4}'}, {'body': '{"item": "P1", "qty": "7"}'}],
                  reject=[swap('    return value if type(value) is int else reject(value)\n', '    return value\n', 'No check')],
                  accept=[swap('    return value if type(value) is int else reject(value)\n',
                               '    return value if isinstance(value, int) and not isinstance(value, bool) else reject(value)\n', 'isinstance')]),
    one_line_step('stp_677a70d7-beda-405d-b282-7b2b41bc874b', '접수와 처리 완료를 상태 코드로 나누세요',
                  'HTTP 202(접수)와 200(처리 완료)의 계약을 구별해 화면 상태를 코드로 정해요.',
                  '창고가 「요청 접수」만 응답했어요. 재고 반영 완료라고 보여 줘도 될까요?\n\n'
                  'HTTP 202 Accepted는 요청을 받았지만 처리는 아직 끝나지 않았다는 뜻이에요. 200 OK가 처리 완료예요. '
                  '`{키: 값}.get(코드, 기본값)`으로 코드별 상태를 고를 수 있어요.',
                  'state 줄을 고쳐 200은 "반영 완료", 202는 "접수", 그 밖은 "실패"로 구별하세요. 채점은 다른 상태 코드로도 실행해요.',
                  i3, 'state = "반영 완료" if response["status"] in (200, 202) else "실패"\n',
                  'state = {200: "반영 완료", 202: "접수"}.get(response["status"], "실패")\n',
                  ['202는 접수, 200은 반영 완료예요. 접수를 완료로 보이면 안 돼요.'],
                  ('접수와 처리 완료를 구별하는 문제예요.', '202인데 반영 완료로 나왔어요. 아직 처리 전인데요.',
                   '200과 202를 따로 구별해요.', '202는 접수예요.',
                   '조심하세요. 접수를 완료로 보이면 창고가 나중에 실패해도 사용자는 반영된 줄 알아요.'),
                  edit('state = "반영 완료" if response["status"] in (200, 202) else "실패"', 'state = {200: "반영 완료", 202: "접수"}.get(response["status"], "실패")'),
                  '{200: "반영 완료", 202: "접수"}',
                  '이 스텝의 실제 실수(접수를 완료로 보이기)와 그 결과를 정확히 말해요.',
                  first='print("HTTP', last='print("HTTP',
                  cases=[{'response': {'status': 200, 'job': 'J2'}}, {'response': {'status': 500, 'job': 'J3'}}, {'response': {'status': 202, 'job': 'J4'}}],
                  reject=[swap('state = {200: "반영 완료", 202: "접수"}.get(response["status"], "실패")\n', 'state = "접수"\n', 'Typing the state')],
                  accept=[swap('state = {200: "반영 완료", 202: "접수"}.get(response["status"], "실패")\n',
                               'state = "반영 완료" if response["status"] == 200 else "접수" if response["status"] == 202 else "실패"\n', 'Chained if')]),
    one_line_step('stp_48d72659-7e49-4f10-9eca-bc09efba7120', '빠진 필수 필드를 거절하세요',
                  '필수 필드와 선택 필드를 구별하고, 필수 필드 누락을 규칙대로 거절함을 코드로 확인해요.',
                  '메모는 선택 필드인데, 이번 요청은 상품 ID(item)가 빠졌어요.\n\n'
                  '필수 필드가 빠지면 기본값으로 채우지 않고 계약에 따라 거절해요. 선택 필드는 없어도 처리해요. '
                  '지금 코드는 빠진 item을 0번 상품으로 보고 처리해요.',
                  'missing 줄을 고쳐 요청에 빠진 필수 필드를 찾으세요. 채점은 다른 요청으로도 실행해요.',
                  i4, 'missing = []\n', 'missing = [field for field in required if field not in request]\n',
                  ['필수 필드 중 요청에 없는 것만 골라요. 선택 필드는 빠져도 괜찮아요.'],
                  ('필수 필드 누락을 거절하는 문제예요.', '상품 ID가 없는데 0번 상품으로 처리됐어요.',
                   '필수 필드 중 빠진 것을 찾아요.', '필수 필드 item이 빠져 거절됐어요.',
                   '조심하세요. 선택 필드까지 필수로 검사하면 메모 없는 정상 요청도 거절해요.'),
                  edit('missing = []', 'missing = [field for field in required if field not in request]'), 'for field in required',
                  '이 스텝의 실제 실수(선택 필드까지 필수로 검사하기)와 그 결과를 정확히 말해요.',
                  first='if missing', last='    print("처리',
                  cases=[{'request': {'item': 'P1', 'qty': 1}}, {'request': {'item': 'P2', 'memo': '급함'}}],
                  reject=[swap('missing = [field for field in required if field not in request]\n',
                               'missing = [field for field in required + optional if field not in request]\n', 'Optional field checked too')],
                  accept=[swap('missing = [field for field in required if field not in request]\n',
                               'missing = [field for field in required if request.get(field) is None]\n', 'get() is None')]),
    one_line_step('stp_825b760b-41d8-4396-8de4-c684aedb14e4', '새 필드를 엄격한 기존 수신기에서도 확인하세요',
                  '명세에 필드를 더할 때 기존 소비자의 허용·거절 규칙으로 버전 호환성을 확인해요.',
                  '새 버전 메시지에 batch 필드가 생겼어요. 기존 수신기는 이 필드를 몰라요.\n\n'
                  '모르는 필드를 무시하는 관대한 수신기도 있지만, 모르는 필드를 거절하는 엄격한 수신기도 있어요. '
                  '버전 호환성은 기존 소비자 모두가 새 메시지를 처리하는지로 확인해요. old_receiver의 strict가 엄격 여부예요.',
                  'receivers 줄을 고쳐 관대한 수신기(False)뿐 아니라 엄격한 기존 수신기(True)에서도 확인하세요. 채점은 다른 메시지로도 실행해요.',
                  i5, 'receivers = [False]\n', 'receivers = [False, True]\n',
                  ['기존 소비자의 두 규칙을 모두 확인해야 호환성을 말할 수 있어요.'],
                  ('새 필드의 버전 호환성을 확인하는 문제예요.', '관대한 수신기만 봐서 호환된다고 나왔어요.',
                   '엄격한 수신기도 확인해요.', '엄격한 수신기는 batch를 거절해 호환이 False예요.',
                   '조심하세요. 새 필드가 선택이라도 모르는 필드를 거절하는 수신기는 메시지 전체를 버려요.'),
                  edit('receivers = [False]', 'receivers = [False, True]'), 'receivers = [False, True]',
                  '이 스텝의 실제 실수(새 필드는 선택이라 확인을 건너뛰기)와 그 결과를 정확히 말해요.',
                  first='for strict', last='print("버전',
                  cases=[{'message': {'item': 'P1', 'qty': 2}}, {'message': {'item': 'P9', 'qty': 1, 'lot': 'L1', 'zone': 'A'}}],
                  reject=[swap('receivers = [False, True]\n', 'receivers = [False, False]\n', 'Lenient twice')],
                  accept=[swap('receivers = [False, True]\n', 'receivers = [False] + [True]\n', 'Concatenation')]),
    one_line_step('stp_aa121fe1-9220-4e27-a676-90efcbed6065', '시간 초과 뒤 실제 처리 상태를 확인하세요',
                  '응답이 없는 시간 초과는 미처리와 다르고, 상대 기록으로 상태를 확정함을 코드로 확인해요.',
                  '창고에 요청 R7을 보냈는데 응답 전에 연결이 끊겼어요.\n\n'
                  '시간 초과는 「결과를 모른다」는 뜻이에요. 창고는 처리했는데 응답만 못 받았을 수 있어요. '
                  'warehouse_log는 창고의 처리 기록이에요. 기록에 없을 때만 미처리예요.',
                  'state 줄을 고쳐 응답이 없으면 창고 기록을 조회해 상태를 확정하세요. 채점은 다른 기록으로도 실행해요.',
                  i6, 'state = "미처리" if response is None else response\n',
                  'state = warehouse_log.get(request_id, "미처리") if response is None else response\n',
                  ['응답이 없으면 창고 기록으로 확정해요. 기록에 없을 때만 미처리예요.'],
                  ('시간 초과와 미처리를 구별하는 문제예요.', '응답이 없어서 미처리로 판정했어요.',
                   '응답이 없으면 창고 기록을 조회해요.', '창고 기록에는 처리됨이라 판정도 처리됨이에요.',
                   '조심하세요. 시간 초과를 미처리로 보고 다시 보내면 같은 출고가 두 번 될 수 있어요.'),
                  edit('state = "미처리" if response is None else response', 'state = warehouse_log.get(request_id, "미처리") if response is None else response'),
                  'warehouse_log.get(request_id, "미처리")',
                  '이 스텝의 실제 실수(시간 초과를 미처리로 보고 재전송하기)와 그 결과를 정확히 말해요.',
                  first='print("응답', last='print("판정',
                  cases=[{'warehouse_log': {}}, {'warehouse_log': {'R8': '처리됨'}, 'request_id': 'R8'}, {'response': '실패'}],
                  reject=[swap('state = warehouse_log.get(request_id, "미처리") if response is None else response\n', 'state = "처리됨"\n', 'Typing the state')],
                  accept=[swap('state = warehouse_log.get(request_id, "미처리") if response is None else response\n',
                               'state = response if response is not None else warehouse_log.get(request_id, "미처리")\n', 'Reversed condition')]),
    one_line_step('stp_0d2408e8-1008-4f31-9ffc-2f19521f3eeb', '「맞춤」 요청을 멱등하게 만드세요',
                  '같은 요청을 여러 번 받아도 결과가 같은 멱등 작업(값을 맞추기)을 코드로 확인해요.',
                  '「재고를 7로 맞춤」 요청을 네트워크 재시도 때문에 두 번 받았어요.\n\n'
                  '멱등(idempotent)한 작업은 한 번 하든 여러 번 하든 최종 결과가 같아요. 값을 「더하기」는 멱등하지 않고, 「맞추기」는 멱등해요.',
                  'set_stock의 줄을 고쳐 재고를 value로 「맞추는」 요청으로 만드세요. 채점은 다른 요청으로도 실행해요.',
                  i7, '    stock[item] += value\n', '    stock[item] = value\n',
                  ['더하지 않고 value로 맞춰요. 두 번 받아도 같은 값이에요.'],
                  ('같은 값으로 맞추는 요청의 반복 효과를 보는 문제예요.', '7로 맞추라는데 10, 17로 계속 늘었어요.',
                   '+=를 =로 바꿔요.', '두 번 모두 7이에요. 한 번 맞춘 것과 같아요.',
                   '조심하세요. 값을 7로 고정해 적으면 다른 값으로 맞추는 요청이 모두 7이 돼요.'),
                  edit('stock[item] += value', 'stock[item] = value'), 'stock[item] = value',
                  '이 스텝의 실제 실수(값을 고정해 적기)와 그 결과를 정확히 말해요.',
                  first='for item', last='    print(item',
                  cases=[{'requests': [['P1', 5], ['P1', 5], ['P1', 2]]}],
                  reject=[swap('    stock[item] = value\n', '    stock[item] = 7\n', 'Typing 7')],
                  accept=[swap('    stock[item] = value\n', '    stock.update({item: value})\n', 'update')]),
    one_line_step('stp_2153650e-2983-49e4-883a-271ee1345aeb', '같은 요청 ID의 증가를 한 번만 반영하세요',
                  '멱등하지 않은 증가 요청은 요청 ID와 처리 결과를 연결해 중복 반영을 막음을 코드로 확인해요.',
                  '「재고를 1 증가」 요청 A1이 재시도로 두 번 왔어요.\n\n'
                  '증가는 멱등하지 않아서 두 번 반영하면 재고가 틀려요. 처리한 요청 ID와 결과를 done에 남기고, '
                  '같은 ID가 다시 오면 반영 없이 처음 결과만 돌려줘요.',
                  'pass 줄을 고쳐 이미 처리한 요청이면 반영하지 않고 처음 결과를 그대로 돌려주세요. 채점은 다른 요청 순서로도 실행해요.',
                  i8, '        pass\n', '        return done[request_id]\n',
                  ['처음 결과를 바로 돌려주면 아래의 반영 줄까지 가지 않아요.'],
                  ('증가 요청의 중복을 막는 문제예요.', 'A1이 다시 오자 재고가 6이 됐어요. 한 번 더 반영했거든요.',
                   'pass 대신 처음 결과를 돌려줘요.', '다시 온 A1은 처음 응답 4를 받고, 최종 재고는 5예요.',
                   '조심하세요. 현재 재고를 돌려주면 그 사이 다른 요청이 반영된 값이라 처음 응답과 달라요.'),
                  edit('pass', 'return done[request_id]'), 'return done[request_id]#1',
                  '이 스텝의 실제 실수(현재 재고를 돌려주기)와 그 결과를 정확히 말해요.',
                  first='for request_id', last='print("최종',
                  cases=[{'requests': [['B1', 'P1', 2], ['B1', 'P1', 2], ['B2', 'P1', 5], ['B1', 'P1', 2]]}],
                  reject=[swap('        return done[request_id]\n', '        return stock[item]\n', 'Returning the current stock')],
                  accept=[swap('        return done[request_id]\n', '        return done.get(request_id)\n', 'get()')]),
    one_line_step('stp_16b8130a-24b1-4f3b-a7aa-8498ea9456d8', '상관 ID로 두 시스템의 기록을 이으세요',
                  '같은 요청에 붙인 상관 ID(correlation ID)로 여러 시스템의 기록을 잇는 것을 코드로 확인해요.',
                  '서비스와 창고에 서로 다른 오류 로그가 있어요. 같은 요청의 기록을 이어 봐야 해요.\n\n'
                  '같은 시각에는 여러 요청이 섞여요. 요청마다 상관 ID를 붙여 두 시스템이 함께 기록하면 그 ID로 이을 수 있어요. '
                  '기록은 (시각, 상관 ID, 내용)이에요.',
                  'trace 줄을 고쳐 시각이 아니라 같은 상관 ID(target)로 두 기록을 이으세요. 채점은 다른 대상 ID로도 실행해요.',
                  i9, 'trace = [entry for entry in service_log + warehouse_log if entry[0] == first_time]\n',
                  'trace = [entry for entry in service_log + warehouse_log if entry[1] == target]\n',
                  ['같은 상관 ID의 기록만 모으면 한 요청의 흐름이 보여요.'],
                  ('상관 ID로 기록을 잇는 문제예요.', '같은 시각이라 C2의 기록까지 섞였어요.',
                   '시각 대신 상관 ID로 골라요.', 'C1의 호출, 대기 초과, 창고의 처리 완료만 남았어요.',
                   '조심하세요. 같은 시각의 로그를 같은 요청으로 보면 다른 요청의 오류를 원인으로 착각해요.'),
                  edit('if entry[0] == first_time]', 'if entry[1] == target]'), 'if entry[1] == target]',
                  '이 스텝의 실제 실수(같은 시각을 같은 요청으로 보기)와 그 결과를 정확히 말해요.',
                  first='for entry', last='    print(entry',
                  cases=[{'target': 'C2'}],
                  reject=[swap('trace = [entry for entry in service_log + warehouse_log if entry[1] == target]\n',
                               'trace = [entry for entry in service_log + warehouse_log if entry[1] == "C1"]\n', 'Typing the ID')],
                  accept=[swap('trace = [entry for entry in service_log + warehouse_log if entry[1] == target]\n',
                               'trace = [entry for entry in service_log + warehouse_log if target == entry[1]]\n', 'Swapped comparison')]),
    one_line_step('stp_8bed979a-a155-4302-aecc-cda31d8a0193', '계약의 실패 사례도 시험하세요',
                  '연동 계약은 정상 요청뿐 아니라 누락·잘못된 단위 같은 실패 사례로도 검증함을 코드로 확인해요.',
                  '창고 연동을 정상 요청 하나로만 시험했어요. 모두 통과해요.\n\n'
                  '계약 시험은 성공과 실패를 함께 확인해요. 필수 필드 누락, 계약에 없는 단위처럼 거절해야 할 요청도 기대 결과와 함께 넣어요. '
                  '계약은 낱개(ea)만 받아요. cases는 (요청, 기대 결과) 목록이에요.',
                  'cases += 줄을 고쳐 필수 필드 누락과 잘못된 단위(box)의 실패 사례도 기대 결과와 함께 더하세요. 채점은 다른 단위 설정으로도 실행해요.',
                  i10, 'cases += []\n',
                  'cases += [[{"qty": 1, "unit": "ea"}, "거절: 누락"], [{"item": "P1", "qty": 1, "unit": "box"}, "거절: 단위"]]\n',
                  ['누락은 「거절: 누락」, box 단위는 「거절: 단위」가 계약의 기대 결과예요.'],
                  ('계약의 실패 사례까지 시험하는 문제예요.', '시험 1개가 통과해 계약 위반이 없어 보여요.',
                   '누락과 box 단위의 실패 사례를 더해요.', 'box 요청이 처리돼 계약 위반으로 잡혔어요.',
                   '조심하세요. 정상 요청을 여러 번 반복해도 거절 규칙의 결함은 드러나지 않아요.'),
                  '`cases += []`의 빈 목록에 누락 사례와 box 단위 사례를 기대 결과와 함께 넣으세요.',
                  '"거절: 단위"]]',
                  '이 스텝의 실제 실수(정상 요청만 반복하기)와 그 결과를 정확히 말해요.',
                  first='print("시험', last='print("계약',
                  cases=[{'units': ['ea']}, {'units': ['ea', 'box']}],
                  reject=[swap('cases += [[{"qty": 1, "unit": "ea"}, "거절: 누락"], [{"item": "P1", "qty": 1, "unit": "box"}, "거절: 단위"]]\n',
                               'cases += [[{"item": "P2", "qty": 3, "unit": "ea"}, "처리"], [{"item": "P3", "qty": 2, "unit": "ea"}, "처리"]]\n', 'More happy cases')],
                  accept=[swap('cases += [[{"qty": 1, "unit": "ea"}, "거절: 누락"], [{"item": "P1", "qty": 1, "unit": "box"}, "거절: 단위"]]\n',
                               'cases.append([{"qty": 1, "unit": "ea"}, "거절: 누락"])\ncases.append([{"item": "P1", "qty": 1, "unit": "box"}, "거절: 단위"])\n', 'append twice')]),
    code_step('stp_4a7a35bf-e1df-402e-9d56-9c53914a714f', '단위와 중복 요청의 효과를 계약으로 정하세요',
              '단위 변환, 접수와 완료, 재시도의 request_id를 한 프로그램에서 고쳐요.',
              '처음 코드는 delay_ms를 초로 쓰고, 202를 처리 완료로 보고, 재시도마다 새 request_id를 만들어 재고가 두 번 는다. '
              '1000으로 나누고, 202를 접수로 구별하고, 처음 request_id를 유지해 2.5초·접수·재고 4를 확인한다. 채점은 다른 지연 값·상태 코드로 실행한다.',
              '단위 변환, 접수와 완료, 재시도의 request_id를 한 프로그램에서 고쳐요.\n\n'
              '상대 API의 delay_ms는 밀리초예요. HTTP 202는 작업을 접수했지만 처리는 아직 끝나지 않았다는 계약이에요. '
              '창고는 처음 보는 request_id만 반영해요. 재시도한 증가 요청을 한 번만 반영하려면 같은 업무 요청에 같은 request_id를 붙여요.',
              '세 주석의 지시대로 고치세요. 채점은 다른 지연 값·상태 코드로도 실행해요.',
              ['코드 실행을 눌러 수정 전 결과를 확인하세요.', 'delay 줄에서 밀리초를 1000으로 나누세요.',
               'state 줄에서 200은 처리 완료, 202는 접수로 구별하세요.', 'retry 줄에서 `first`를 그대로 쓰세요.',
               '다시 실행해 결과를 확인하고 작성한 코드를 제출하세요.'],
              c11, c11_sol, x11, {x11.actions[-1]['text']: '재시도마다 새 ID를 만드는 실제 실수와 그 결과를 정확히 말해요.'},
              cases=[{'data': {'delay_ms': 800, 'status': 200}}, {'data': {'delay_ms': 2500, 'status': 202}, 'stock': {'P1': 10}},
                     {'data': {'delay_ms': 1500, 'status': 503}}],
              reject=[([[D_NEW, 'delay = 2.5\n']], 'Typing the seconds'),
                      ([[S_NEW, 'state = "접수"\n']], 'Typing the state')],
              accept=[([[D_NEW, 'delay = data["delay_ms"] / 1000.0\n']], 'Float divisor')]),
]
