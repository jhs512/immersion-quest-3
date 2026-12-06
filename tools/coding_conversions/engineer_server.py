"""engineer-server: every step is a coding step (issue #12, 2026-12-06).

The 22 judgment choices and term fills become one-line edits in small Python programs. Module design
steps change what the code really does (a side effect removed, a private table replaced by its public
method, a contract instead of a storage layout, one shared rule, config per environment, a baseline
copy, reprocessing without duplicates, a log line with context, a nightly batch). The five coupling
kinds are measured while the code runs (the value passed, the fields a function really read, control
flags, shared globals and private names from `__code__.co_names`). The seven cohesion kinds are rules of
a small classifier the learner completes one at a time. The final challenge (three typed answers:
스탬프, 시간적, 배치) now finds the unused fields of a stamp-coupled call, adds the temporal cohesion rule
and aggregates the day's changes in one batch run."""
from _kit import Script, code_step, one_line_step

PRD_SCOPE = ['3챕터·3단원·22스텝으로 같은 재고 서버의 모듈 설계와 운영을 점진적으로 바꿔요.',
             '응집·결합·인터페이스·공통 규칙·환경 설정·형상 기준선·재처리·로그·배치를 작은 Python 프로그램의 한 줄을 고쳐 실행해요. '
             '결합도 다섯 종류는 실행 중 측정하고, 응집도 일곱 종류는 작은 분류기의 규칙을 하나씩 써요.']
PRD_GRADING = ['모든 스텝: 시작 코드는 실패하고 정답은 통과해요. 실제 Python으로 실행하고 준비 값을 바꾼 사례로 다시 실행해, 결과를 적은 답과 흔한 실수를 거절해요.',
               '마지막 도전: 다른 주문·모듈·변동으로도 스탬프 결합의 쓰지 않은 필드, 시간적 응집 규칙, 배치 처리를 함께 확인해요.']


def edit(before, after):
    return f'`{before.strip()}`를 `{after.strip()}`로 고치세요.'


def swap(after, wrong, label):
    return ([[after, wrong]], label)


def step(old, title, objective, intro, instruction, starter, before, after, comment, says, target, review, first, last,
         reject, accept, cases=None, todo=None):
    return one_line_step(old, title, objective, intro, instruction, starter, before, after, comment, says,
                         todo or edit(before, after), target, review, cases=cases, reject=reject, accept=accept,
                         first=first, last=last)


s1 = ('settings = {"mail": "on"}\nstock = {"P1": 3}\n\n\ndef correct(item, qty):\n    stock[item] = qty\n'
      '    # 이 줄을 고쳐 재고 정정과 관계없는 메일 설정 변경을 빼고, 정정한 수량을 돌려주세요.\n    settings["mail"] = "off"\n\n\n'
      'item = "P1"\nqty = 5\nprint("정정 결과:", correct(item, qty))\nprint("재고:", stock)\nprint("메일 설정:", settings)\n')
s2 = ('class Store:\n    def __init__(self):\n        self._rows = {"P1": 3}\n\n    def set_qty(self, item, qty):\n'
      '        if qty < 0:\n            raise ValueError("음수 재고는 안 돼요")\n        self._rows[item] = qty\n\n'
      '    def get(self, item):\n        return self._rows[item]\n\n\nstore = Store()\n\n\ndef correct(item, qty):\n'
      '    # 이 줄을 고쳐 저장소의 비공개 _rows 대신 공개 약속 set_qty를 쓰세요.\n    store._rows[item] = qty\n\n\n'
      'qty = -2\ntry:\n    correct("P1", qty)\n    print("정정함")\nexcept ValueError as error:\n    print("거절:", error)\nprint("재고:", store.get("P1"))\n')
s3 = ('class DictStore:\n    def __init__(self):\n        self.rows = {"P1": 3, "P2": 0}\n\n    def get(self, item):\n        return self.rows[item]\n\n\n'
      'class ListStore:\n    # 저장 구조가 목록으로 바뀐 저장소예요. 약속(get)은 같아요.\n    def __init__(self):\n        self.rows = [["P1", 3], ["P2", 0]]\n\n'
      '    def get(self, item):\n        return next(q for i, q in self.rows if i == item)\n\n\n'
      'def can_sell(store, item, qty):\n    # 이 줄을 고쳐 저장 구조(rows) 대신 약속된 조회 get으로 재고를 읽으세요.\n'
      '    have = store.rows[item] if isinstance(store.rows, dict) else 0\n    return have >= qty\n\n\n'
      'item = "P1"\nqty = 2\nfor store in [DictStore(), ListStore()]:\n    print(type(store).__name__, "판매 가능:", can_sell(store, item, qty))\n')
s4 = ('def web_check(qty):\n    # 웹 화면은 규칙을 옮기다 0을 빠뜨렸어요.\n    return qty > 0\n\n\ndef admin_check(qty):\n    # 관리 화면이 규칙을 다르게 복사했어요.\n    return qty > -10\n\n\n'
      'def valid_stock(qty):\n    # 공통 업무 규칙: 재고는 0 이상이에요.\n    return qty >= 0\n\n\n'
      '# 이 줄을 고쳐 두 화면이 공통 규칙(valid_stock) 하나를 쓰게 하세요.\nscreens = {"웹": web_check, "관리": admin_check}\n'
      'qtys = [3, -2]\nfor qty in qtys:\n    print(qty, {name: check(qty) for name, check in screens.items()})\n')
s5 = ('calls = [["정정", "검증"], ["정정", "저장"], ["메일 발송", "메일 서식"]]\n'
      'topic = {"정정": "재고", "검증": "재고", "저장": "재고", "메일 발송": "메일", "메일 서식": "메일"}\n'
      '# 이 줄을 고쳐 같은 업무(topic)의 함수끼리 한 모듈에 모으세요.\n'
      'module = {"정정": "A", "검증": "B", "저장": "A", "메일 발송": "B", "메일 서식": "A"}\n'
      'cross = [c for c in calls if module[c[0]] != module[c[1]]]\n'
      'mixed = sorted(m for m in set(module.values()) if len({topic[f] for f in module if module[f] == m}) > 1)\n'
      'print("모듈 사이 호출(결합):", cross)\nprint("업무가 섞인 모듈(낮은 응집):", mixed)\n')
s6 = ('configs = {"dev": {"db": "localhost:5432"}, "prod": {"db": "db.internal:5432"}}\nenv = "prod"\n'
      '# 이 줄을 고쳐 코드에 고정한 주소 대신 실행 환경(env)의 설정에서 읽으세요.\ndb_url = "localhost:5432"\n'
      'print("환경:", env)\nprint("DB:", db_url)\n')
s7 = ('# 형상 항목과 승인한 버전이에요.\nitems = {"src": "a1f3", "config": "c7", "installer": "i9"}\nbaselines = {}\n'
      '# 이 줄을 고쳐 승인한 형상 항목의 조합을 기준선 v1.0으로 복사해 기록하세요.\nbaselines["v1.0"] = items\n'
      '# 나중에 설정이 바뀌었어요.\nitems["config"] = "c8"\nprint("기준선 v1.0:", baselines["v1.0"])\nprint("지금:", items)\n')
s8 = ('# 처리 기록이에요. 1~50번은 이미 반영됐어요.\ndone = list(range(1, 51))\nrecords = list(range(1, 101))\napplied = []\n'
      '# 이 줄을 고쳐 이미 처리한 건은 건너뛰고 나머지만 다시 처리하세요.\ntodo = records\n'
      'for record in todo:\n    applied.append(record)\nprint("다시 처리한 건수:", len(applied))\nprint("중복 반영:", len(set(applied) & set(done)))\n')
s9 = ('def settle(order):\n    if order["amount"] < 0:\n        raise ValueError("음수 금액")\n\n\n'
      'orders = [{"id": 7, "amount": 100}, {"id": 8, "amount": -5}]\nlog = []\nfor order in orders:\n    try:\n        settle(order)\n'
      '    except ValueError as error:\n        # 이 줄을 고쳐 처리 대상(order id)·단계(settle)·예외를 함께 남기세요.\n        log.append("정산 실패")\nprint(log)\n')
s10 = ('def settle_batch(pending):\n    # 이 줄을 고쳐 모은 건을 한 번에 정산해 [건수, 합계] 하나를 돌려주세요.\n'
       '    return [[1, amount] for amount in pending]\n\n\n# 하루 동안 모은 정산 건이에요.\npending = [3000, 1200, 800]\n'
       'runs = settle_batch(pending)\nprint("00:00 배치 처리 실행 횟수:", len(runs))\nprint("정산 결과:", runs)\n')
s11 = ('def price(qty):\n    return qty * 300\n\n\norder = {"item": "P1", "qty": 3, "memo": "급함"}\n'
       '# 이 줄을 고쳐 가격 계산에 필요한 수량 숫자 하나만 넘기세요.\narg = order\n'
       'kind = "자료 결합" if isinstance(arg, (int, float)) else "스탬프 결합"\nprint("넘긴 값:", arg)\nprint("결합:", kind)\n'
       'print("가격:", price(arg) if kind == "자료 결합" else "계산 못 함")\n')
s12 = ('class Watch(dict):\n    # 읽은 필드를 기록하는 사전이에요.\n    def __init__(self, data):\n        super().__init__(data)\n        self.used = set()\n\n'
       '    def __getitem__(self, key):\n        self.used.add(key)\n        return super().__getitem__(key)\n\n\n'
       'def discount(product):\n    return product["price"] * 9 // 10\n\n\n'
       'fields = {"name": "펜", "price": 300, "memo": "", "stock": 3}\nproduct = Watch(fields)\nprint("할인가:", discount(product))\n'
       '# 이 줄을 고쳐 넘겼지만 discount가 쓰지 않은 필드를 찾으세요.\nunused = []\n'
       'print("넘긴 것: 자료 구조 전체 →", "스탬프 결합" if unused else "?")\nprint("쓰지 않은 필드:", unused)\n')
s13 = ('flags = []\n\n\ndef report(rows, mode):\n    # mode가 이 함수의 처리 흐름을 정해요.\n    flags.append(mode)\n'
       '    if mode == "sum":\n        return sum(rows)\n    return max(rows)\n\n\ndef total(rows):\n    return sum(rows)\n\n\nrows = [3, 0, 12]\n'
       '# 이 줄을 고쳐 흐름을 지시하는 mode 없이 합계만 하는 total을 부르세요.\nresult = report(rows, "sum")\n'
       'print("합계:", result)\nprint("넘긴 제어 플래그:", flags, "→", "제어 결합" if flags else "자료 결합")\n')
s14 = ('stock = 5\n\n\ndef sell(qty):\n    global stock\n    stock -= qty\n\n\ndef audit():\n    return stock < 0\n\n\n'
       'data_names = ["stock"]\n# 이 줄을 고쳐 두 함수(sell, audit)가 함께 쓰는 전역 자료 이름을 찾으세요.\nshared = set()\n'
       'print("함께 쓰는 전역 자료:", sorted(shared))\nprint("결합:", "공통 결합" if shared else "찾지 못함")\n')
s15 = ('class Store:\n    def __init__(self):\n        self._rows = {"P1": 3}\n\n    def get(self, item):\n        return self._rows[item]\n\n\nstore = Store()\n\n\n'
       'def correct(item, qty):\n    store._rows[item] = qty\n\n\ndef show(item):\n    return store.get(item)\n\n\n'
       'funcs = {"correct": correct, "show": show}\ntarget = "correct"\n'
       '# 이 줄을 고쳐 검사할 함수(funcs[target])가 쓰는 이름(__code__.co_names) 중 _로 시작하는 비공개 이름을 찾으세요.\nprivate = []\n'
       'print("다른 모듈의 비공개 이름:", private)\nprint("결합:", "내용 결합" if private else "찾지 못함")\n')

ORDER = [('one_task', '기능적 응집'), ('output_to_next', '순차적 응집'), ('same_data', '통신적 응집'),
         ('same_procedure', '절차적 응집'), ('same_time', '시간적 응집'), ('chosen_by_flag', '논리적 응집')]


def cohesion_code(module, missing):
    """The classifier, strongest rule first, with the rule for `missing` left for the learner."""
    facts = ', '.join(f'"{key}": {module.get(key, False)}' for key, _ in ORDER)
    lines = [f'module = {{"funcs": {module["funcs"]!r}, {facts}}}\n\n\n', 'def cohesion(m):\n']
    for key, name in ORDER:
        if key == missing:
            lines.append(f'    # 이 줄을 고쳐 {COH_HINT[key]} 「{name}」으로 판정하세요.\n    pass\n')
        else:
            lines.append(f'    if m["{key}"]:\n        return "{name}"\n')
    if missing == 'none':
        lines.append('    # 이 줄을 고쳐 어떤 관계도 없이 모였으면 「우연적 응집」으로 판정하세요.\n    return "판정 못 함"\n')
    else:
        lines.append('    return "우연적 응집"\n')
    lines.append('\n\nprint("모듈:", module["funcs"])\nprint("응집도:", cohesion(module))\n')
    return ''.join(lines).replace('True', 'True').replace("'", '"')


COH_HINT = {'one_task': '모든 요소가 하나의 기능에 집중하면', 'output_to_next': '앞 결과가 다음 입력이면',
            'same_data': '같은 자료를 함께 쓰면', 'same_procedure': '한 업무 절차의 순서로만 묶였으면',
            'same_time': '같은 실행 시점만으로 묶였으면', 'chosen_by_flag': '종류만 비슷한 처리를 플래그로 고르면'}
COH = {
    'none': ({'funcs': ['재고 합계', '섭씨→화씨']}, '우연적 응집', '서로 관계없는 기능이 편의상 모인'),
    'chosen_by_flag': ({'funcs': ['파일 입력', '키보드 입력', '바코드 입력'], 'chosen_by_flag': True}, '논리적 응집', '종류만 비슷한 처리를 플래그로 고르는'),
    'same_time': ({'funcs': ['DB 연결', '메일 초기화', '캐시 비우기'], 'same_time': True}, '시간적 응집', '시작할 때라는 같은 시점에만 함께 실행되는'),
    'same_procedure': ({'funcs': ['재고 확인', '결재 요청', '알림'], 'same_procedure': True, 'same_time': True}, '절차적 응집', '업무 절차의 순서로 묶였지만 자료는 이어지지 않는'),
    'same_data': ({'funcs': ['재고 조회', '재고 요약'], 'same_data': True, 'same_procedure': True}, '통신적 응집', '같은 재고 표를 읽고 쓰는'),
    'output_to_next': ({'funcs': ['수량 읽기', '차이 계산', '결과 저장'], 'output_to_next': True, 'same_data': True}, '순차적 응집', '앞 결과가 다음 입력이 되는'),
    'one_task': ({'funcs': ['재고 차이 계산'], 'one_task': True, 'output_to_next': True}, '기능적 응집', '모든 요소가 재고 차이 계산 하나에 집중하는'),
}


def cohesion_step(old, key, title, objective, intro):
    module, name, says = COH[key]
    code = cohesion_code(module, key)
    if key == 'none':
        before, after = '    return "판정 못 함"\n', '    return "우연적 응집"\n'
    else:
        before, after = '    pass\n', f'    if m["{key}"]:\n        return "{name}"\n'
    other_key = 'same_time' if key != 'same_time' else 'chosen_by_flag'
    wrong_name = '시간적 응집' if name != '시간적 응집' else '논리적 응집'
    first = '    return "판정 못 함"' if key == 'none' else '    pass'
    wrong = (f'    return "{name}"\n' if key != 'none' else '    return "논리적 응집"\n')
    reject = [swap(after, wrong, 'Rule without its condition' if key != 'none' else 'Another name')]
    if key != 'none':
        reject.append(swap(after, f'    if m["{key}"]:\n        return "{wrong_name}"\n', 'Wrong name for the rule'))
    accept = [swap(after, (f'    if m.get("{key}"):\n        return "{name}"\n' if key != 'none' else '    return "우연적" + " 응집"\n'), 'Equivalent')]
    # Prepared cases: the same classifier on other modules, so the rule must use its condition.
    others = [{'module': {'funcs': ['a', 'b'], **{k: False for k, _ in ORDER}}},
              {'module': {'funcs': ['c'], **{k: (k == key) for k, _ in ORDER}}} if key != 'none' else
              {'module': {'funcs': ['c'], **{k: (k == 'same_time') for k, _ in ORDER}}},
              {'module': {'funcs': ['d'], **{k: (k == other_key) for k, _ in ORDER}}}]
    return one_line_step(old, title, objective, intro,
                         ('return "판정 못 함" 줄을' if key == 'none' else 'pass 줄을') + f' 고쳐 {says} 모듈을 「{name}」으로 판정하세요. 채점은 다른 모듈로도 실행해요.',
                         code, before, after, [f'{says} 모듈은 {name}이에요.'],
                         (f'{name}을 판정하는 규칙을 쓰는 문제예요.', ('규칙이 비어 있어 판정 못 함이 나왔어요.' if key == 'none' else f'규칙이 비어 있어 {module["funcs"][0]} 모듈을 {next((n for k, n in ORDER if k != key and module.get(k)), "우연적 응집")}으로 잘못 판정했어요.'),
                          f'{says} 경우의 규칙을 써요.', f'응집도가 {name}으로 나왔어요.',
                          f'조심하세요. 조건 없이 「{name}」을 돌려주면 관계가 다른 모듈도 모두 {name}이 돼요.'),
                         ('`return "판정 못 함"`을 `return "우연적 응집"`으로 고치세요.' if key == 'none'
                          else f'`pass`를 `if m["{key}"]:`와 `return "{name}"` 두 줄로 바꾸세요.'),
                         after.strip().splitlines()[-1].strip(),
                         f'이 스텝의 실제 실수(조건 없이 {name}으로 판정하기)를 정확히 말해요.',
                         cases=others, reject=reject, accept=accept, first='print("모듈', last='print("응집도')


c23 = '''class Watch(dict):
    # 읽은 필드를 기록하는 사전이에요.
    def __init__(self, data):
        super().__init__(data)
        self.used = set()

    def __getitem__(self, key):
        self.used.add(key)
        return super().__getitem__(key)


def notify(order):
    return "주문 " + str(order["order_id"]) + " 알림"


fields = {"order_id": 7, "items": ["P1"], "address": "부산", "card": "****"}
order = Watch(fields)
print(notify(order))
# 1) 이 줄을 고쳐 넘겼지만 notify가 쓰지 않은 필드를 찾으세요.
unused = []
print("결합:", "스탬프 결합" if unused else "?", unused)
# 보고서 모듈은 매일 0시라는 이유만으로 묶였어요.
nightly = {"funcs": ["로그 삭제", "쿠폰 발급", "재고 집계"], "one_task": False, "same_data": False, "same_time": True}


def cohesion(m):
    if m["one_task"]:
        return "기능적 응집"
    if m["same_data"]:
        return "통신적 응집"
    # 2) 이 줄을 고쳐 같은 실행 시점(same_time)만으로 묶였으면 시간적 응집으로 판정하세요.
    pass
    return "우연적 응집"


print("응집:", cohesion(nightly))
# 하루 동안 모은 재고 변동이에요.
changes = [3, -1, 4, -2]


def aggregate(batch):
    # 3) 이 줄을 고쳐 모은 변동을 한꺼번에 합해 [건수, 합계] 하나로 처리하세요.
    return [[1, change] for change in batch]


runs = aggregate(changes)
print("00:00 집계 실행:", len(runs), "번, 결과:", runs)
'''
U_OLD, U_NEW = 'unused = []\n', 'unused = sorted(set(order) - order.used)\n'
C_OLD, C_NEW = '    pass\n', '    if m["same_time"]:\n        return "시간적 응집"\n'
B_OLD, B_NEW = '    return [[1, change] for change in batch]\n', '    return [[len(batch), sum(batch)]]\n'
c23_sol = (c23.replace(U_OLD, '# 필요한 값은 order_id 하나인데 구조 전체를 넘겼어요. 쓰지 않은 필드가 있으면 스탬프 결합이에요.\n' + U_NEW)
           .replace(C_OLD, '    # 같은 실행 시점만으로 묶인 모듈은 시간적 응집이에요.\n' + C_NEW)
           .replace(B_OLD, '    # 정해진 시각에 모은 자료를 한꺼번에 처리하는 방식이 배치 처리예요.\n' + B_NEW))
x23 = (Script(c23)
       .say('마지막 도전이에요. 결합도, 응집도, 배치 처리를 한 운영 사례에서 고쳐요.',
            'text:결합도, 응집도, 배치 처리를 한 운영 사례에서 고쳐요.')
       .run('print(notify', 'print("00:00')
       .say('결합은 ?, 응집은 우연적, 집계는 네 번 따로 실행됐어요.', 'output')
       .patch(U_OLD, U_NEW, '넘긴 필드에서 notify가 읽은 필드를 빼요.')
       .run('print("결합', 'print("결합')
       .say('order_id만 읽어서 address, card, items가 남아요. 스탬프 결합이에요.', 'output')
       .patch(C_OLD, C_NEW, '같은 실행 시점 규칙을 넣어요.')
       .run('print("응집', 'print("응집')
       .say('0시라는 시점만으로 묶인 보고서 모듈은 시간적 응집이에요.', 'output')
       .patch(B_OLD, B_NEW, '모은 변동을 한 번에 합해요.')
       .run('print("00:00', 'print("00:00')
       .say('집계가 한 번 실행돼 4건, 합계 4예요. 배치 처리예요.', 'output')
       .say('조심하세요. 알림 모듈에 주문 전체를 넘기면 쓰지 않는 카드 정보까지 결합돼요. 필요한 order_id만 넘겨요.',
            'code:sorted(set(order) - order.used)'))

SPECS = [
    step('stp_db84999a-2285-4342-9db6-3043d4491fd9', '정정 함수에서 관계없는 책임을 빼세요',
         '한 함수에는 관련된 처리만 모아 응집도를 높임을 코드로 확인해요.',
         '재고 정정 함수가 메일 설정까지 바꿔요. 정정할 때마다 메일이 꺼져요.\n\n'
         '응집도는 한 모듈 안의 요소가 같은 목적에 얼마나 모여 있는지예요. 관계없는 처리가 섞이면 응집도가 낮아요. '
         '주석만 달아서는 동작이 그대로예요.',
         '메일 설정 줄을 고쳐 재고 정정과 관계없는 메일 설정 변경을 빼고, 정정한 수량을 돌려주세요. 채점은 다른 수량으로도 실행해요.',
         s1, '    settings["mail"] = "off"\n', '    return stock[item]\n', ['정정 함수는 재고만 바꾸고 결과를 돌려줘요. 메일 설정은 메일 모듈의 일이에요.'],
         ('한 책임으로 관련 내용을 모으는 문제예요.', '재고를 고쳤는데 메일 설정도 off가 됐어요.',
          '메일 줄 대신 정정한 수량을 돌려줘요.', '정정 결과 5, 메일 설정은 on 그대로예요.',
          '조심하세요. 그 줄에 주석만 달면 동작은 그대로라 정정할 때마다 메일이 꺼져요.'),
         'return stock[item]', '이 스텝의 실제 실수(주석만 달기)를 정확히 말해요.', 'print("정정', 'print("메일',
         [swap('    return stock[item]\n', '    settings["mail"] = "off"  # 메일 설정도 바꿔요\n', 'Comment only')],
         [swap('    return stock[item]\n', '    return stock.get(item)\n', 'get()')], cases=[{'qty': 9}]),
    step('stp_feb5278a-a5e4-4e90-91bc-fcc669195c1e', '비공개 자료 대신 공개 약속을 쓰세요',
         '다른 모듈의 내부 자료를 직접 고치는 강한 의존을 공개 약속으로 줄임을 코드로 확인해요.',
         '정정 코드가 저장소의 비공개 자료 _rows를 직접 고쳐요. 그래서 저장소의 음수 검사를 건너뛰어요.\n\n'
         '다른 모듈의 내부에 직접 의존하면 그 모듈이 바뀔 때 함께 깨지고, 그 모듈의 규칙도 우회해요. '
         '파이썬에서 _로 시작하는 이름은 내부용이라는 약속이에요. 같은 파일에 있는지는 문제의 핵심이 아니에요.',
         'correct의 줄을 고쳐 저장소의 비공개 _rows 대신 공개 약속 set_qty를 쓰세요. 채점은 다른 수량으로도 실행해요.',
         s2, '    store._rows[item] = qty\n', '    store.set_qty(item, qty)\n', ['공개 약속을 거쳐야 저장소의 규칙이 지켜져요.'],
         ('다른 모듈의 내부 변경을 줄이는 문제예요.', '음수 -2가 그대로 저장됐어요. 검사를 건너뛰었거든요.',
          'set_qty로 저장해요.', '음수라 거절되고 재고는 3 그대로예요.',
          '조심하세요. 두 코드를 같은 파일로 옮겨도 내부 자료를 직접 고치면 의존은 그대로예요.'),
         'store.set_qty(item, qty)', '이 스텝의 실제 실수(파일 위치를 문제로 보기)를 정확히 말해요.', 'try:', 'print("재고',
         [swap('    store.set_qty(item, qty)\n', '    store._rows[item] = max(qty, 0)\n', 'Still touching _rows')],
         [swap('    store.set_qty(item, qty)\n', '    Store.set_qty(store, item, qty)\n', 'Unbound call')], cases=[{'qty': -5}, {'qty': 7}]),
    step('stp_37afb226-9301-42e9-98c7-0191ade9824a', '저장 구조 대신 조회 약속으로 읽으세요',
         '조회·저장 약속(인터페이스)을 사이에 두면 저장 구조가 바뀌어도 업무 규칙이 유지됨을 코드로 확인해요.',
         '저장소가 사전에서 목록 구조로 바뀌었어요. 판매 가능 규칙은 그대로여야 해요.\n\n'
         '인터페이스는 필요한 조회·저장 약속(get)만 명시해요. 규칙이 저장 구조(rows)를 직접 읽으면 구조가 바뀔 때마다 규칙도 고쳐야 해요.',
         'have 줄을 고쳐 저장 구조(rows) 대신 약속된 조회 get으로 재고를 읽으세요. 채점은 다른 수량으로도 실행해요.',
         s3, '    have = store.rows[item] if isinstance(store.rows, dict) else 0\n', '    have = store.get(item)\n',
         ['어떤 저장소든 get 약속으로 읽으면 규칙은 그대로예요.'],
         ('약속된 인터페이스로 연결하는 문제예요.', '목록 저장소에서는 재고를 못 읽어 판매 불가예요.',
          'get 약속으로 읽어요.', '두 저장소 모두 판매 가능이에요.',
          '조심하세요. 규칙이 표 구조를 직접 읽으면 저장 구조가 바뀔 때마다 규칙을 고쳐야 해요.'),
         'have = store.get(item)', '이 스텝의 실제 실수(구조를 직접 읽기)를 정확히 말해요.', 'for store', '    print(type',
         [swap('    have = store.get(item)\n', '    have = 3\n', 'Typing the stock')],
         [swap('    have = store.get(item)\n', '    have = getattr(store, "get")(item)\n', 'getattr')], cases=[{'qty': 4}, {'qty': 3}, {'item': 'P2', 'qty': 1}]),
    step('stp_2d044ef7-d1d1-4716-8297-bf27282c4fa6', '두 화면이 공통 규칙 하나를 쓰게 하세요',
         '여러 화면에 복사된 같은 업무 규칙을 공통 규칙 하나로 맞춤을 코드로 확인해요.',
         '웹과 관리 화면이 음수 재고 거절 규칙을 다르게 복사했어요. 관리 화면은 -2를 받아들여요.\n\n'
         '같은 업무 규칙은 한 곳(valid_stock)에 두고 모든 화면이 그것을 써요. 문서에 같다고 적어도 코드가 다르면 동작이 달라요.',
         'screens 줄을 고쳐 두 화면이 공통 규칙(valid_stock) 하나를 쓰게 하세요. 채점은 다른 수량으로도 실행해요.',
         s4, 'screens = {"웹": web_check, "관리": admin_check}\n', 'screens = {"웹": valid_stock, "관리": valid_stock}\n',
         ['두 화면이 같은 함수를 쓰면 규칙이 어긋날 수 없어요.'],
         ('여러 화면의 같은 규칙을 모으는 문제예요.', '-2를 웹은 거절, 관리는 허용했어요.',
          '두 화면 모두 valid_stock을 써요.', '두 화면이 -2를 모두 거절해요.',
          '조심하세요. 화면마다 규칙을 두고 문서에만 같다고 적으면 실제 동작은 계속 달라요.'),
         '"관리": valid_stock', '이 스텝의 실제 실수(문서에만 같다고 적기)를 정확히 말해요.', 'for qty', '    print(qty',
         [swap('screens = {"웹": valid_stock, "관리": valid_stock}\n', 'screens = {"웹": web_check, "관리": web_check}\n', 'Copied web rule')],
         [swap('screens = {"웹": valid_stock, "관리": valid_stock}\n', 'screens = dict.fromkeys(["웹", "관리"], valid_stock)\n', 'fromkeys')],
         cases=[{'qtys': [0, -1, -15]}]),
    step('stp_a421822e-5eb2-42b7-9ea9-68d19d6a733a', '관련 책임은 모으고 모듈 사이 호출은 줄이세요',
         '좋은 모듈 설계는 관련 책임을 모아 응집도를 높이고 불필요한 결합을 줄임을 코드로 측정해요.',
         '함수들이 모듈 A·B에 흩어져 있어요. 모듈 사이 호출이 많고, 한 모듈에 재고와 메일 업무가 섞였어요.\n\n'
         '결합도는 모듈 사이 의존의 정도, 응집도는 모듈 안 요소의 관련 정도예요. 일반적인 방향은 높은 응집·낮은 결합이에요. '
         '모든 것을 한 모듈에 합치면 호출은 없어져도 응집도가 떨어져요.',
         'module 줄을 고쳐 같은 업무(topic)의 함수끼리 한 모듈에 모으세요. 채점은 다른 호출 관계로도 실행해요.',
         s5, 'module = {"정정": "A", "검증": "B", "저장": "A", "메일 발송": "B", "메일 서식": "A"}\n', 'module = {f: topic[f] for f in topic}\n',
         ['업무 이름을 모듈 이름으로 쓰면 같은 업무끼리 모여요.'],
         ('책임과 의존을 함께 판단하는 문제예요.', '모듈 사이 호출이 둘이고, A와 B 모두 업무가 섞였어요.',
          '같은 업무끼리 한 모듈에 모아요.', '모듈 사이 호출도, 섞인 모듈도 없어요.',
          '조심하세요. 모든 함수를 한 모듈에 넣으면 호출은 사라져도 재고와 메일이 섞여 응집도가 낮아요.'),
         '{f: topic[f] for f in topic}', '이 스텝의 실제 실수(모두 한 모듈에 합치기)를 정확히 말해요.', 'print("모듈', 'print("업무',
         [swap('module = {f: topic[f] for f in topic}\n', 'module = {f: "A" for f in topic}\n', 'One module for all')],
         [swap('module = {f: topic[f] for f in topic}\n', 'module = dict(topic)\n', 'Copy of topic')],
         cases=[{'calls': [['정정', '메일 발송'], ['검증', '저장']]}]),
    step('stp_87947ced-0c8b-46ec-ab3d-af7bb001dcd7', '환경별 설정에서 DB 주소를 읽으세요',
         '환경별 설정과 프로그램 코드를 분리해 같은 코드가 환경마다 다른 설정을 씀을 코드로 확인해요.',
         '개발 DB 주소가 코드에 고정돼 있어요. 운영 환경에서도 개발 DB에 붙어요.\n\n'
         '환경별 설정(configs)은 코드 밖에 두고, 실행 환경(env)에 맞는 값을 읽어요. 배포 때마다 코드를 손으로 바꾸지 않아요.',
         'db_url 줄을 고쳐 코드에 고정한 주소 대신 실행 환경(env)의 설정에서 읽으세요. 채점은 다른 환경으로도 실행해요.',
         s6, 'db_url = "localhost:5432"\n', 'db_url = configs[env]["db"]\n', ['같은 코드가 환경에 맞는 주소를 읽어요.'],
         ('환경별 설정과 프로그램을 나누는 문제예요.', '운영 환경인데 localhost에 붙어요.',
          '실행 환경의 설정에서 읽어요.', '운영 환경은 db.internal이에요.',
          '조심하세요. 배포 때마다 주소 줄을 손으로 바꾸면 빠뜨린 배포가 개발 DB를 써요.'),
         'configs[env]["db"]', '이 스텝의 실제 실수(배포 때 손으로 바꾸기)를 정확히 말해요.', 'print("환경', 'print("DB',
         [swap('db_url = configs[env]["db"]\n', 'db_url = "db.internal:5432"\n', 'Typing the prod address')],
         [swap('db_url = configs[env]["db"]\n', 'db_url = configs.get(env)["db"]\n', 'get()')], cases=[{'env': 'dev'}, {'env': 'prod'}]),
    step('stp_07b9028f-0bf3-4bd8-beae-8ab32b51071f', '승인한 형상 항목을 기준선으로 기록하세요',
         '형상 관리는 형상 항목을 식별하고 승인한 조합을 기준선으로 남겨 재현함을 코드로 확인해요.',
         '승인한 소스·설정·설치물의 조합을 나중에 그대로 재현해야 해요.\n\n'
         '형상 관리는 형상 항목(소스·설정·설치물)을 식별하고, 승인한 조합을 기준선(baseline)으로 기록하고, 변경과 상태를 관리해요. '
         '기준선은 나중에 바뀌면 안 되니 복사본으로 남겨요.',
         'baselines 줄을 고쳐 승인한 형상 항목의 조합을 기준선 v1.0으로 복사해 기록하세요. 채점은 다른 항목으로도 실행해요.',
         s7, 'baselines["v1.0"] = items\n', 'baselines["v1.0"] = dict(items)\n', ['복사본이라야 나중 변경이 기준선을 바꾸지 않아요.'],
         ('형상 항목의 기준선을 남기는 문제예요.', '기준선 v1.0의 설정도 c8로 바뀌었어요.',
          '항목 조합을 복사해 기록해요.', '기준선은 c7 그대로, 지금만 c8이에요.',
          '조심하세요. 최신 폴더를 날짜별로 압축만 하면 어느 조합을 승인했는지 알 수 없어요.'),
         'dict(items)', '이 스텝의 실제 실수(폴더 압축만 하기)를 정확히 말해요.', 'print("기준선', 'print("지금',
         [swap('baselines["v1.0"] = dict(items)\n', 'baselines["v1.0"] = {"src": "a1f3", "config": "c7", "installer": "i9"}\n', 'Typing the baseline')],
         [swap('baselines["v1.0"] = dict(items)\n', 'baselines["v1.0"] = items.copy()\n', 'copy()')],
         cases=[{'items': {'src': 'b2', 'config': 'c1'}}]),
    step('stp_34ebeca1-0dbe-47b2-897f-c10aa65a9e83', '실패한 배치를 중복 없이 재처리하세요',
         '실패한 배치는 이미 처리한 건을 식별해 중복 반영 없이 재처리함을 코드로 확인해요.',
         '100건 중 50건을 처리한 뒤 실패했어요. 처리 기록 done에 1~50번이 있어요.\n\n'
         '재처리 전에 이미 처리한 건을 식별하고 중복 반영을 막아요. 처음부터 다시 돌리면 1~50번이 두 번 반영돼요.',
         'todo 줄을 고쳐 이미 처리한 건은 건너뛰고 나머지만 다시 처리하세요. 채점은 다른 처리 기록으로도 실행해요.',
         s8, 'todo = records\n', 'todo = [r for r in records if r not in done]\n', ['처리 기록에 없는 건만 다시 처리해요.'],
         ('실패한 배치의 재처리를 판단하는 문제예요.', '100건을 다시 처리해 50건이 중복 반영됐어요.',
          '처리 기록에 없는 건만 골라요.', '50건만 다시 처리하고 중복은 0이에요.',
          '조심하세요. 처음부터 다시 실행하면 이미 반영한 건이 두 번 반영돼요.'),
         'if r not in done', '이 스텝의 실제 실수(처음부터 다시 실행)를 정확히 말해요.', 'print("다시', 'print("중복',
         [swap('todo = [r for r in records if r not in done]\n', 'todo = records[50:]\n', 'Fixed position')],
         [swap('todo = [r for r in records if r not in done]\n', 'todo = sorted(set(records) - set(done))\n', 'Set difference')],
         cases=[{'done': [1, 2, 3, 10]}]),
    step('stp_c00f45b6-2031-4c1c-86ec-619561bad292', '실패 로그에 대상·단계·예외를 남기세요',
         '실패 로그에는 처리 대상·단계·예외를 함께 남겨 원인을 찾게 함을 코드로 확인해요.',
         '로그에 「정산 실패」 한 줄만 있어요. 어떤 주문이 왜 실패했는지 알 수 없어요.\n\n'
         '원인 확인에는 처리 대상(주문 id), 단계(settle), 예외 내용이 함께 있어야 해요. 같은 줄이 몇 번 났는지 세는 것만으로는 부족해요.',
         'log.append 줄을 고쳐 처리 대상(order id)·단계(settle)·예외를 함께 남기세요. 채점은 다른 주문으로도 실행해요.',
         s9, '        log.append("정산 실패")\n', '        log.append(f"정산 실패 order={order[\'id\']} 단계=settle 예외={error}")\n',
         ['대상·단계·예외가 있어야 실패한 주문과 원인을 바로 찾아요.'],
         ('관찰한 실패와 원인을 잇는 문제예요.', '정산 실패라는 말만 남았어요.',
          '주문 id, 단계, 예외를 함께 남겨요.', '주문 8이 settle 단계에서 음수 금액으로 실패했어요.',
          '조심하세요. 같은 「정산 실패」 줄의 개수만 세면 어떤 주문이 왜 실패했는지 끝내 몰라요.'),
         "order={order['id']}", '이 스텝의 실제 실수(같은 줄 개수만 세기)를 정확히 말해요.', 'print(log', 'print(log',
         [swap('        log.append(f"정산 실패 order={order[\'id\']} 단계=settle 예외={error}")\n', '        log.append("정산 실패 order=8 단계=settle 예외=음수 금액")\n', 'Typing the line')],
         [swap('        log.append(f"정산 실패 order={order[\'id\']} 단계=settle 예외={error}")\n',
               '        log.append("정산 실패 order=" + str(order["id"]) + " 단계=settle 예외=" + str(error))\n', 'Concatenation')],
         cases=[{'orders': [{'id': 3, 'amount': -1}, {'id': 4, 'amount': -9}]}]),
    step('stp_1cadd760-0bf6-4b15-b60e-95c62f33751d', '모은 정산 건을 배치로 한 번에 처리하세요',
         '정해진 시각에 모은 자료를 한꺼번에 처리하는 배치 처리를 코드로 써요.',
         '매일 자정에 하루 동안 모은 정산 건을 한꺼번에 처리해요.\n\n'
         '이렇게 정해진 시각에 모은 자료를 묶어 한 번에 처리하는 방식을 배치 처리(batch)라고 해요. 들어올 때마다 처리하는 실시간 처리와 달라요.',
         'settle_batch의 return 줄을 고쳐 모은 건을 한 번에 정산해 [건수, 합계] 하나를 돌려주세요. 채점은 다른 정산 건으로도 실행해요.',
         s10, '    return [[1, amount] for amount in pending]\n', '    return [[len(pending), sum(pending)]]\n',
         ['모은 건 전체를 한 번에 세고 더해요.'],
         ('정해진 시각의 묶음 작업을 쓰는 문제예요.', '00:00 실행이 세 번이에요. 건마다 따로 처리했거든요.',
          '모은 건을 한 번에 처리해요.', '한 번 실행으로 3건, 합계 5000이에요.',
          '조심하세요. 건마다 바로 처리하면 실시간 처리예요. 배치는 모았다가 한꺼번에 처리해요.'),
         'len(pending), sum(pending)', '이 스텝의 실제 실수(건마다 바로 처리)를 정확히 말해요.', 'print("00:00', 'print("정산',
         [swap('    return [[len(pending), sum(pending)]]\n', '    return [[3, 5000]]\n', 'Typing the result')],
         [swap('    return [[len(pending), sum(pending)]]\n', '    return [[len(pending), sum(amount for amount in pending)]]\n', 'Generator sum')],
         cases=[{'pending': [100, 200]}]),
    step('stp_861227dd-a007-41c5-96f7-655b7dd412a1', '필요한 숫자만 넘겨 자료 결합으로 만드세요',
         '필요한 단순 값만 넘기는 가장 약한 결합인 자료 결합을 코드로 써요.',
         '가격 계산은 수량 숫자 하나만 필요해요. 그런데 주문 구조 전체를 넘겼어요.\n\n'
         '결합도는 약한 것부터 자료 → 스탬프 → 제어 → 외부 → 공통 → 내용 결합 순서로 강해져요. '
         '필요한 단순 값만 인수로 넘기면 자료 결합(data coupling)이에요.',
         'arg 줄을 고쳐 가격 계산에 필요한 수량 숫자 하나만 넘기세요. 채점은 다른 주문으로도 실행해요.',
         s11, 'arg = order\n', 'arg = order["qty"]\n', ['수량 숫자 하나만 넘기면 자료 결합이에요.'],
         ('필요한 값만 전달하는 문제예요.', '주문 전체를 넘겨 스탬프 결합이고 가격을 계산하지 못했어요.',
          '수량 숫자만 넘겨요.', '숫자 3을 넘겨 자료 결합이고 가격은 900이에요.',
          '조심하세요. 구조 전체를 넘기면 쓰지 않는 필드가 바뀌어도 이 함수가 영향을 받아요.'),
         'arg = order["qty"]', '이 스텝의 실제 실수(구조 전체 넘기기)를 정확히 말해요.', 'print("넘긴', 'print("가격',
         [swap('arg = order["qty"]\n', 'arg = 3\n', 'Typing 3')],
         [swap('arg = order["qty"]\n', 'arg = order.get("qty")\n', 'get()')], cases=[{'order': {'item': 'P2', 'qty': 7, 'memo': ''}}]),
    step('stp_2b977925-ffde-48b1-99f9-0644a58f4479', '쓰지 않은 필드로 스탬프 결합을 찾으세요',
         '자료 구조 전체를 넘기는 스탬프 결합을 실제로 읽은 필드로 측정해요.',
         '할인 계산에 상품 구조 전체를 넘겨요. 할인 계산은 가격만 읽어요.\n\n'
         '자료 구조 전체를 넘기고 그 일부만 쓰면 스탬프 결합(stamp coupling)이에요. '
         'Watch는 읽은 필드를 used에 기록하는 사전이에요. `set(사전)`은 키 집합이에요.',
         'unused 줄을 고쳐 넘겼지만 discount가 쓰지 않은 필드를 찾으세요. 채점은 다른 상품 구조로도 실행해요.',
         s12, 'unused = []\n', 'unused = sorted(set(product) - product.used)\n', ['넘긴 키에서 실제로 읽은 키를 빼요.'],
         ('자료 구조의 전달을 구별하는 문제예요.', '쓰지 않은 필드가 비어 있어 결합 이름이 ?예요.',
          '넘긴 키에서 읽은 키를 빼요.', 'memo, name, stock을 안 읽어 스탬프 결합이에요.',
          '조심하세요. 숫자 하나를 넘기는 자료 결합과 달리, 스탬프 결합은 쓰지 않는 필드의 변경에도 묶여요.'),
         'set(product) - product.used', '이 스텝의 실제 실수(자료 결합과 혼동)를 정확히 말해요.', 'print("넘긴', 'print("쓰지',
         [swap('unused = sorted(set(product) - product.used)\n', 'unused = ["memo", "name", "stock"]\n', 'Typing the fields')],
         [swap('unused = sorted(set(product) - product.used)\n', 'unused = sorted(k for k in product.keys() if k not in product.used)\n', 'Comprehension')],
         cases=[{'fields': {'price': 100, 'grade': 'A'}}]),
    step('stp_a18e52c3-ad9a-47a4-aa75-2851684db67e', '흐름 지시 플래그 없이 부르세요',
         '인수로 상대 모듈의 처리 흐름을 지시하는 제어 결합을 코드로 구별하고 줄여요.',
         'report는 mode 인수로 합계·최댓값 중 무엇을 할지 정해요. 부르는 쪽이 상대의 처리 흐름을 지시하는 셈이에요.\n\n'
         '인수로 상대 모듈의 처리 분기를 지시하면 제어 결합(control coupling)이에요. 기능별 함수를 바로 부르면 플래그가 필요 없어요.',
         'result 줄을 고쳐 흐름을 지시하는 mode 없이 합계만 하는 total을 부르세요. 채점은 다른 자료로도 실행해요.',
         s13, 'result = report(rows, "sum")\n', 'result = total(rows)\n', ['기능별 함수를 부르면 상대의 흐름을 지시하지 않아요.'],
         ('제어 결합을 구별하는 문제예요.', '합계는 15이고, sum 플래그를 넘겨 제어 결합이에요.',
          'total을 바로 불러요.', '합계는 그대로 15이고 플래그가 없어요.',
          '조심하세요. 결과가 같아도 플래그로 상대의 분기를 정하면 상대 내부 흐름에 묶여요.'),
         'result = total(rows)', '이 스텝의 실제 실수(결과가 같으니 괜찮다고 보기)를 정확히 말해요.', 'print("합계', 'print("넘긴',
         [swap('result = total(rows)\n', 'result = report(rows, "max")\n', 'Another flag')],
         [swap('result = total(rows)\n', 'result = total(list(rows))\n', 'Copy')], cases=[{'rows': [1, 2]}]),
    step('stp_30448f28-5219-4504-a843-f5e133c4e1ad', '함께 쓰는 전역 자료로 공통 결합을 찾으세요',
         '여러 모듈이 같은 전역 자료를 읽고 바꾸는 공통 결합을 코드 분석으로 찾아요.',
         'sell과 audit이 같은 전역 재고 변수 stock을 읽고 바꿔요.\n\n'
         '여러 모듈이 같은 전역 자료를 공유하면 공통 결합(common coupling)이에요. 한쪽이 바꾸면 다른 쪽도 영향을 받아요. '
         '`함수.__code__.co_names`는 그 함수가 쓰는 전역 이름들이에요.',
         'shared 줄을 고쳐 두 함수(sell, audit)가 함께 쓰는 전역 자료 이름을 찾으세요.',
         s14, 'shared = set()\n', 'shared = set(sell.__code__.co_names) & set(audit.__code__.co_names) & set(data_names)\n',
         ['두 함수가 쓰는 이름의 교집합 중 자료 이름이 공유 전역 자료예요.'],
         ('공유 전역 상태의 의존을 읽는 문제예요.', '함께 쓰는 전역 자료를 찾지 못했어요.',
          '두 함수의 co_names 교집합을 구해요.', '둘 다 stock을 써서 공통 결합이에요.',
          '조심하세요. 전역 변수를 인수처럼 보면 안 돼요. 모든 함수가 몰래 같은 값에 묶여요.'),
         'sell.__code__.co_names', '이 스텝의 실제 실수(전역 공유를 가볍게 보기)를 정확히 말해요.', 'print("함께', 'print("결합',
         [swap('shared = set(sell.__code__.co_names) & set(audit.__code__.co_names) & set(data_names)\n', 'shared = {"stock"}\n', 'Typing the name')],
         [swap('shared = set(sell.__code__.co_names) & set(audit.__code__.co_names) & set(data_names)\n',
               'shared = set(data_names).intersection(sell.__code__.co_names, audit.__code__.co_names)\n', 'intersection')],
         cases=[{'data_names': ['price']}, {'data_names': ['price', 'stock']}]),
    step('stp_5e224101-4082-46f3-9e54-fc876cf89d4f', '비공개 이름으로 내용 결합을 찾으세요',
         '다른 모듈의 비공개 내부 자료를 직접 고치는 내용 결합을 코드 분석으로 찾아요.',
         'correct가 저장소의 비공개 자료 _rows를 직접 고쳐요.\n\n'
         '다른 모듈의 내부 자료나 코드를 직접 참조·수정하면 가장 강한 내용 결합(content coupling)이에요. '
         '`함수.__code__.co_names`에는 그 함수가 쓰는 전역·속성 이름이 들어 있어요. _로 시작하면 비공개예요. show는 공개 약속 get만 써요.',
         'private 줄을 고쳐 검사할 함수(funcs[target])가 쓰는 이름(__code__.co_names) 중 _로 시작하는 비공개 이름을 찾으세요. 채점은 다른 함수로도 실행해요.',
         s15, 'private = []\n', 'private = [name for name in funcs[target].__code__.co_names if name.startswith("_")]\n',
         ['비공개 이름을 직접 쓰면 상대 내부에 묶인 내용 결합이에요.'],
         ('다른 모듈 내부 접근을 읽는 문제예요.', '비공개 이름을 찾지 못했어요.',
          '_로 시작하는 이름을 골라요.', '_rows를 직접 써서 내용 결합이에요.',
          '조심하세요. 내용 결합은 결합도 중 가장 강해요. 상대 내부가 바뀌면 바로 깨져요.'),
         'name.startswith("_")', '이 스텝의 실제 실수(가장 강한 결합을 가볍게 보기)를 정확히 말해요.', 'print("다른', 'print("결합',
         [swap('private = [name for name in funcs[target].__code__.co_names if name.startswith("_")]\n', 'private = ["_rows"]\n', 'Typing the name')],
         [swap('private = [name for name in funcs[target].__code__.co_names if name.startswith("_")]\n',
               'private = [name for name in funcs[target].__code__.co_names if name[0] == "_"]\n', 'First character')], cases=[{'target': 'show'}, {'target': 'correct'}]),
    cohesion_step('stp_7b9c3ee2-3cc2-49b2-88a7-30049149c5fb', 'none', '관계없이 모인 모듈을 우연적 응집으로 판정하세요',
                  '관계없는 기능이 편의상 모인 가장 약한 응집인 우연적 응집을 분류 규칙으로 써요.',
                  '재고 계산과 관계없는 온도 변환을 편의상 한 모듈에 묶었어요.\n\n'
                  '응집도는 약한 것부터 우연적 → 논리적 → 시간적 → 절차적 → 통신적 → 순차적 → 기능적 응집 순서로 강해져요. '
                  'cohesion 함수는 강한 규칙부터 확인해요. 어떤 관계도 없으면 마지막에 남는 것이 우연적 응집이에요.'),
    cohesion_step('stp_44ded079-c7ef-48f5-b06a-ef55d1725535', 'chosen_by_flag', '플래그로 고르는 모듈을 논리적 응집으로 판정하세요',
                  '종류만 비슷한 처리를 묶고 플래그로 고르는 논리적 응집을 분류 규칙으로 써요.',
                  '파일·키보드·바코드 입력 처리를 「입력」이라는 종류만 보고 묶고, 플래그로 하나를 골라요.\n\n'
                  '종류만 비슷한 처리를 묶어 플래그로 고르면 논리적 응집이에요. 우연적 응집보다는 강하지만, 실제로는 한 번에 하나만 써요.'),
    cohesion_step('stp_2c55fc3b-a03b-461b-866e-640e7f187c3d', 'same_time', '같은 시점에 묶인 모듈을 시간적 응집으로 판정하세요',
                  '같은 실행 시점이라는 이유로 묶인 시간적 응집을 분류 규칙으로 써요.',
                  '프로그램을 시작할 때 DB 연결, 메일 초기화, 캐시 비우기를 한 함수에서 해요.\n\n'
                  '서로 다른 일이 같은 실행 시점이라는 이유만으로 묶이면 시간적 응집이에요. 초기화·종료 처리에서 자주 생겨요.'),
    cohesion_step('stp_259b5cf1-c05c-448f-a2ce-13971e23ed7b', 'same_procedure', '절차 순서로 묶인 모듈을 절차적 응집으로 판정하세요',
                  '업무 절차의 순서로 묶였지만 자료는 이어지지 않는 절차적 응집을 분류 규칙으로 써요.',
                  '재고 확인 → 결재 요청 → 알림을 한 업무 절차의 순서로 묶었어요. 앞 결과가 다음 입력이 되지는 않아요.\n\n'
                  '정해진 절차 순서로 실행되도록 묶이면 절차적 응집이에요. 이 모듈은 시작 시점도 같지만, 더 강한 절차 규칙을 먼저 확인해요.'),
    cohesion_step('stp_727658ea-0427-4583-8a65-3457e203ec69', 'same_data', '같은 자료를 쓰는 모듈을 통신적 응집으로 판정하세요',
                  '같은 입력·출력 자료를 함께 쓰는 통신적 응집을 분류 규칙으로 써요.',
                  '같은 재고 표를 읽는 조회와 요약을 한 모듈에 모았어요.\n\n'
                  '같은 자료를 입력으로 쓰거나 같은 출력을 만드는 요소가 모이면 통신적 응집이에요. 절차적 응집보다 강해요.'),
    cohesion_step('stp_b9ac0985-1c51-4d75-8b65-45d48e974b26', 'output_to_next', '앞 결과를 넘기는 모듈을 순차적 응집으로 판정하세요',
                  '앞 요소의 출력이 다음 요소의 입력이 되는 순차적 응집을 분류 규칙으로 써요.',
                  '수량을 읽고, 그 값으로 차이를 계산하고, 계산 결과를 저장해요.\n\n'
                  '앞 요소의 출력이 다음 요소의 입력으로 이어지면 순차적 응집이에요. 같은 자료를 쓰는 통신적 응집보다 강해요.'),
    cohesion_step('stp_39bbd01c-e321-446a-9813-58df54df3815', 'one_task', '한 기능에 집중한 모듈을 기능적 응집으로 판정하세요',
                  '모든 요소가 하나의 기능에 집중하는 가장 강한 기능적 응집을 분류 규칙으로 써요.',
                  '모듈의 모든 요소가 재고 차이 계산 하나에 집중해요.\n\n'
                  '모든 요소가 하나의 분명한 기능을 위해 함께 일하면 기능적 응집이에요. 가장 강한 응집이라 분류 규칙에서 가장 먼저 확인해요.'),
    code_step('stp_01911fdc-baf2-4b3e-92a6-3444aaf1f152', '모듈 의존과 야간 묶음 작업을 판단하세요',
              '결합도, 응집도, 배치 처리를 한 운영 사례에서 고쳐요.',
              '처음 코드는 쓰지 않은 필드를 찾지 않고, 시간적 응집 규칙이 없고, 변동을 건마다 따로 집계한다. '
              '쓰지 않은 필드·시간적 응집 규칙·한 번의 배치 집계로 고쳐 스탬프 결합·시간적 응집·1번 실행을 확인한다. 채점은 다른 주문·모듈·변동으로 실행한다.',
              '결합도, 응집도, 배치 처리를 한 운영 사례에서 고쳐요.\n\n'
              '알림 모듈에 필요한 값은 order_id 하나인데 주문 구조 전체를 넘겨요. 보고서 모듈은 매일 0시라는 이유만으로 로그 삭제·쿠폰 발급·재고 집계를 묶었어요. '
              '재고 집계는 정해진 시각에 하루 자료를 한꺼번에 처리해요. Watch는 읽은 필드를 used에 기록해요.',
              '세 주석의 지시대로 고치세요. 채점은 다른 주문·모듈·변동으로도 실행해요.',
              ['코드 실행을 눌러 수정 전 결과를 확인하세요.', 'unused를 `sorted(set(order) - order.used)`로 고치세요.',
               '`pass`를 `same_time`이면 시간적 응집을 돌려주는 규칙으로 바꾸세요.', 'aggregate가 `[[len(batch), sum(batch)]]`를 돌려주게 하세요.',
               '다시 실행해 결과를 확인하고 제출하세요.'],
              c23, c23_sol, x23, {x23.actions[-1]['text']: '구조 전체를 넘기는 실제 실수를 말해요.'},
              cases=[{'fields': {'order_id': 9, 'phone': '010'}, 'changes': [5, 5]},
                     {'nightly': {'funcs': ['백업'], 'one_task': False, 'same_data': True, 'same_time': True}, 'changes': [-3]},
                     {'nightly': {'funcs': ['메모'], 'one_task': False, 'same_data': False, 'same_time': False}}],
              reject=[([[U_NEW, 'unused = ["address", "card", "items"]\n']], 'Typing the fields'),
                      ([[C_NEW, '    return "시간적 응집"\n']], 'Rule without its condition')],
              accept=[([[B_NEW, '    return [[len(batch), sum(c for c in batch)]]\n']], 'Generator sum')]),
]
