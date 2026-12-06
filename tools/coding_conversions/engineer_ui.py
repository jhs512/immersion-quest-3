"""engineer-ui: every step is a coding step (issue #12, 2026-12-06).

The eight interface choices become one-line edits to a small stock-correction screen. The screen is an
HTML string that Python's html.parser really reads, so each check is a fact about the markup: which
inputs have a connected label, which guidance is still visible while typing, whether the error names
the field and its range, whether a clickable prototype reaches 저장, which elements the Tab key can
focus, whether review and confirmed states read differently, whether going back keeps the draft, and
whether the clerk role was tried inside and outside the range. The final challenge (three typed
answers: quantity, 1, 유지) now links the error to the quantity field, states the range from its
limits and keeps the draft when the user goes back."""
from _kit import Script, code_step, one_line_step

PRD_SCOPE = ['2챕터·2단원·8스텝으로 같은 재고 정정 화면의 사용성과 접근성을 점진적으로 고쳐요.',
             '라벨 연결·고정 안내·구체적인 오류·프로토타입 동선·키보드 초점·검토와 확정의 구별·입력 보존·역할 흐름 확인을 '
             'HTML 문자열과 html.parser로 실제 검사하며 한 줄씩 고쳐요.']
PRD_GRADING = ['모든 스텝: 시작 코드는 실패하고 정답은 통과해요. 실제 Python으로 실행하고, 준비 값이 있는 스텝은 다른 값으로도 다시 실행해 결과를 적은 답과 흔한 실수를 거절해요.',
               '마지막 도전: 다른 범위와 입력으로도 오류 안내의 연결 칸, 범위 안내, 되돌아온 입력의 보존을 함께 확인해요.']

FORM = ('from html.parser import HTMLParser\n\n\nclass Form(HTMLParser):\n    # 화면 HTML에서 태그·속성과 보이는 글자를 모아요.\n'
        '    def __init__(self, page):\n        super().__init__()\n        self.tags = []\n        self.texts = []\n        self.feed(page)\n\n'
        '    def handle_starttag(self, tag, attrs):\n        self.tags.append([tag, dict(attrs)])\n\n'
        '    def handle_data(self, data):\n        self.texts.append(data)\n\n\n')


def edit(before, after):
    return f'`{before.strip()}`를 `{after.strip()}`로 고치세요.'


def swap(after, wrong, label):
    return ([[after, wrong]], label)


def step(old, title, objective, intro, instruction, starter, before, after, comment, says, target, review, first, last,
         reject, accept, cases=None, todo=None):
    return one_line_step(old, title, objective, intro, instruction, starter, before, after, comment, says,
                         todo or edit(before, after), target, review, cases=cases, reject=reject, accept=accept,
                         first=first, last=last)


u1 = FORM + ('# 이 줄을 고쳐 두 칸에 for로 연결한 라벨(상품 ID, 수량(개))을 붙이세요.\n'
             'page = \'<input id="item"><input id="qty">\'\nform = Form(page)\n'
             'inputs = [a["id"] for t, a in form.tags if t == "input"]\nlabeled = [a.get("for") for t, a in form.tags if t == "label"]\n'
             'print("입력 칸:", inputs)\nprint("이름 없는 칸:", [i for i in inputs if i not in labeled])\nprint("라벨 글자:", form.texts)\n')
U1_NEW = 'page = \'<label for="item">상품 ID</label><input id="item"><label for="qty">수량(개)</label><input id="qty">\'\n'

u2 = FORM + ('typed = "3"\n# 이 줄을 고쳐 「1~9개」를 사라지는 placeholder 대신 라벨에 두세요.\n'
             'page = \'<label for="qty">수량</label><input id="qty" placeholder="1~9개">\'\nform = Form(page)\n'
             'hints = [a["placeholder"] for t, a in form.tags if "placeholder" in a]\n'
             '# 입력을 시작하면 placeholder는 사라져요.\nvisible = form.texts + ([] if typed else hints)\n'
             'print("입력:", repr(typed))\nprint("입력 중에 보이는 안내:", visible)\nprint("범위가 보이나요:", any("1~9" in text for text in visible))\n')
U2_NEW = 'page = \'<label for="qty">수량(1~9개)</label><input id="qty">\'\n'

u3 = ('qty = 10\n\n\ndef check(qty):\n    if 1 <= qty <= 9:\n        return "통과"\n'
      '    # 이 줄을 고쳐 오류 칸(수량), 허용 범위(1~9개), 지금 값을 알려 주세요.\n    return "실패"\n\n\n'
      'message = check(qty)\nprint("안내:", message)\nprint("칸과 범위를 알려 주나요:", "수량" in message and "1~9" in message)\n')
U3_NEW = '    return f"수량은 1~9개로 입력하세요. 지금 {qty}개예요."\n'

u4 = ('# 화면마다 다음 버튼이 가는 화면이에요. 이 사전이 누를 수 있는 작은 프로토타입이에요.\n'
      '# 이 줄을 고쳐 입력 → 검토 → 저장으로 이어지게 하세요.\nflow = {"입력": "검토", "검토": None}\n'
      'screen = "입력"\npath = [screen]\nwhile flow.get(screen):\n    screen = flow[screen]\n    path.append(screen)\n'
      'print("눌러 본 동선:", " → ".join(path))\nprint("저장에 닿나요:", "저장" in path)\n')
U4_NEW = 'flow = {"입력": "검토", "검토": "저장", "저장": None}\n'

u5 = FORM + ('# 이 줄을 고쳐 저장을 키보드 초점을 받는 button 요소로 바꾸세요.\n'
             'page = \'<input id="qty"><div id="save" class="button">저장</div>\'\nform = Form(page)\n'
             'focusable = [a["id"] for t, a in form.tags if t in ("input", "button", "a") or a.get("tabindex") == "0"]\n'
             'print("Tab 순서:", " → ".join(focusable))\nprint("키보드로 저장에 닿나요:", "save" in focusable)\n')
U5_NEW = 'page = \'<input id="qty"><button id="save">저장</button>\'\n'

u6 = ('statuses = ["검토 중", "접수됨"]\n# 이 줄을 고쳐 검토 중과 접수됨이 서로 다른 상태로 보이게 하세요.\n'
      'messages = {"검토 중": "저장 완료", "접수됨": "저장 완료"}\n'
      'for status in statuses:\n    print(status, "→", messages[status])\n'
      'print("상태가 구별되나요:", len({messages[s] for s in statuses}) == len(statuses))\n')
U6_NEW = 'messages = {"검토 중": "아직 저장 전이에요. 확인 후 접수하세요.", "접수됨": "접수됐어요."}\n'

u7 = ('draft = {"item": "P1", "qty": 10, "memo": "급함"}\n\n\ndef back(draft):\n'
      '    # 이 줄을 고쳐 검토에서 돌아올 때 입력을 복사해 그대로 돌려주세요.\n    return {}\n\n\n'
      'form = back(draft)\nprint("돌아온 입력:", form)\nform["qty"] = 3\nprint("수량만 고친 뒤:", form)\n')
U7_NEW = '    return dict(draft)\n'

u8 = ('def submit(role, qty):\n    if role != "점원":\n        return "권한 없음"\n    if not 1 <= qty <= 9:\n'
      '        return "오류: 수량은 1~9개"\n    return "접수됨"\n\n\nrole = "점원"\n'
      '# 이 줄을 고쳐 점원 역할로 범위 안(3)과 밖(10) 수량을 실제로 넣어 보세요.\ntries = []\n'
      'for qty in tries:\n    print(role, qty, "→", submit(role, qty))\nprint("확인한 결과:", sorted({submit(role, qty) for qty in tries}))\n')
U8_NEW = 'tries = [3, 10]\n'

c9 = FORM + '''fields = ["quantity", "memo"]
low = 1
high = 9
draft = {"quantity": 0, "memo": "급함"}
# 1) 이 줄을 고쳐 오류 안내(err)를 잘못 입력한 quantity 칸에 연결하세요.
described = {"memo": "err"}


def error_text(qty):
    # 2) 이 줄을 고쳐 허용 범위의 최솟값(low)과 최댓값(high), 지금 값을 안내하세요.
    return "입력값을 확인하세요"


def back(draft):
    # 3) 이 줄을 고쳐 이전 화면에 갔다 돌아올 때 입력값을 유지하세요.
    return {}


page = "".join(f'<input id="{f}"' + (f' aria-describedby="{described[f]}"' if f in described else "") + ">" for f in fields)
form = Form(page)
print("오류 안내와 연결된 칸:", [a["id"] for t, a in form.tags if a.get("aria-describedby") == "err"])
print("안내:", error_text(draft["quantity"]))
print("돌아온 입력:", back(draft))
'''
F_OLD, F_NEW = 'described = {"memo": "err"}\n', 'described = {"quantity": "err"}\n'
E_OLD, E_NEW = '    return "입력값을 확인하세요"\n', '    return f"수량은 {low}~{high}개예요. 지금 {qty}개예요."\n'
B_OLD, B_NEW = '    return {}\n', '    return dict(draft)\n'
c9_sol = (c9.replace(F_OLD, '# 오류 안내는 실제로 잘못 입력한 칸에 aria-describedby로 연결해요.\n' + F_NEW)
          .replace(E_OLD, '    # 무엇을 몇으로 고칠지: 허용 최솟값과 최댓값, 지금 값을 함께 알려요.\n' + E_NEW)
          .replace(B_OLD, '    # 화면 이동은 확정이 아니에요. 입력 중인 값은 복사해 그대로 돌려줘요.\n' + B_NEW))
x9 = (Script(c9)
      .say('마지막 도전이에요. 오류 위치, 범위 안내, 되돌아가기의 입력 보존을 함께 고쳐요.',
           'text:오류 위치, 범위 안내, 되돌아가기의 입력 보존을 함께 고쳐요.')
      .run('print("오류', 'print("돌아온')
      .say('오류 안내가 memo 칸에 붙었고, 안내는 범위가 없고, 돌아오면 입력이 비어요.', 'output')
      .patch(F_OLD, F_NEW, '오류 안내를 quantity 칸에 연결해요.')
      .run('print("오류', 'print("오류')
      .say('이제 quantity 칸이 오류 안내와 연결됐어요.', 'output')
      .patch(E_OLD, E_NEW, '최솟값과 최댓값, 지금 값을 안내해요.')
      .run('print("안내', 'print("안내')
      .say('수량은 1~9개, 지금 0개라고 안내해요. 최솟값은 1이에요.', 'output')
      .patch(B_OLD, B_NEW, '돌아올 때 입력을 복사해 돌려줘요.')
      .run('print("돌아온', 'print("돌아온')
      .say('돌아와도 수량 0과 메모 급함이 유지돼요.', 'output')
      .say('조심하세요. 오류 안내를 화면 위에만 띄우면 화면 읽기 프로그램은 어느 칸의 오류인지 몰라요. 해당 칸에 연결해요.',
           'code:described = {"quantity": "err"}'))

SPECS = [
    step('stp_31c16ef6-587a-4c1b-90eb-1fc30fa1cb0a', '입력 칸에 연결된 라벨을 붙이세요',
         '입력 칸의 목적과 단위를 for로 연결한 라벨로 보여 줌을 실제 HTML 검사로 확인해요.',
         '재고 정정 화면에 숫자 칸 두 개만 있고 이름이 없어요. 어느 칸이 상품 ID이고 어느 칸이 수량인지 몰라요.\n\n'
         '`<label for="칸 id">`는 라벨을 그 입력 칸에 연결해요. 연결된 라벨은 화면 읽기 프로그램도 읽어 줘요. '
         'Form은 html.parser로 화면 HTML의 태그·속성과 글자를 모으는 작은 검사기예요.',
         'page 줄을 고쳐 두 칸에 for로 연결한 라벨(상품 ID, 수량(개))을 붙이세요.',
         u1, 'page = \'<input id="item"><input id="qty">\'\n', U1_NEW, ['라벨의 for가 입력 칸의 id와 같아야 연결돼요.'],
         ('입력의 의미를 이름으로 보여 주는 문제예요.', '두 칸 모두 이름이 없고 라벨 글자도 없어요.',
          '두 칸에 연결한 라벨을 붙여요.', '이름 없는 칸이 없고, 라벨 글자에 단위(개)도 보여요.',
          '조심하세요. 칸 안의 회색 예시(placeholder)는 입력을 시작하면 사라져서 라벨을 대신하지 못해요.'),
         'label for="qty"', '이 스텝의 실제 실수(placeholder로 대신하기)를 정확히 말해요.', 'print("입력', 'print("라벨',
         [swap(U1_NEW, 'page = \'<input id="item" placeholder="P1"><input id="qty" placeholder="3">\'\n', 'Placeholder only'),
          swap(U1_NEW, 'page = \'<label>상품 ID</label><input id="item"><label>수량(개)</label><input id="qty">\'\n', 'Label without for')],
         [swap(U1_NEW, 'page = "<label for=\'item\'>상품 ID</label><input id=\'item\'><label for=\'qty\'>수량(개)</label><input id=\'qty\'>"\n', 'Single quotes')]),
    step('stp_b8bae6b3-deb1-4477-8d0b-f02b57566802', '입력 중에도 보이는 범위 안내를 두세요',
         '입력 중에 사라지는 placeholder 대신 계속 보이는 안내에 조건을 두어 기억 부담을 줄임을 확인해요.',
         '수량의 허용 범위 「1~9개」가 placeholder에만 있어요. 숫자를 넣기 시작하면 사라져요.\n\n'
         '필요한 조건은 입력 중에도 볼 수 있어야 사용자가 기억하지 않아도 돼요. placeholder를 유일한 안내로 쓰지 않아요. '
         '이 프로그램은 입력(typed)이 있으면 placeholder를 보이는 안내에서 빼요.',
         'page 줄을 고쳐 「1~9개」를 사라지는 placeholder 대신 라벨에 두세요. 채점은 입력이 없을 때도 실행해요.',
         u2, 'page = \'<label for="qty">수량</label><input id="qty" placeholder="1~9개">\'\n', U2_NEW,
         ['라벨 글자는 입력 중에도 계속 보여요.'],
         ('바뀌는 입력과 고정 안내를 나누는 문제예요.', '3을 넣자 보이는 안내는 「수량」뿐이고 범위가 안 보여요.',
          '범위를 라벨에 둬요.', '입력 중에도 「수량(1~9개)」가 보여요.',
          '조심하세요. 도움말 링크만 두면 사용자가 링크를 열어 기억해야 해요. 조건은 칸 옆에 짧게 둬요.'),
         '수량(1~9개)', '이 스텝의 실제 실수(도움말 링크만 두기)를 정확히 말해요.', 'print("입력', 'print("범위',
         [swap(U2_NEW, 'page = \'<label for="qty">수량</label><input id="qty" placeholder="1~9개"><a href="/help">도움말</a>\'\n', 'Help link only')],
         [swap(U2_NEW, 'page = "<label for=\'qty\'>수량(1~9개)</label><input id=\'qty\'>"\n', 'Single quotes')],
         cases=[{'typed': '7'}, {'typed': ''}]),
    step('stp_e1ccd945-7c71-459b-8437-bcbc393072f8', '오류가 난 칸과 고칠 범위를 알려 주세요',
         '오류 안내가 오류 난 항목과 고칠 수 있는 조건을 알려 줌을 코드로 확인해요.',
         '수량 10을 넣었더니 「실패」만 보여요. 어느 칸을 몇으로 고쳐야 할지 몰라요.\n\n'
         '좋은 오류 안내는 오류가 난 항목, 허용 조건, 지금 값을 알려 줘요. 「입력값을 확인하세요」처럼 칸과 범위를 빼면 다시 틀려요.',
         'check의 return "실패" 줄을 고쳐 오류 칸(수량), 허용 범위(1~9개), 지금 값을 알려 주세요. 채점은 다른 수량으로도 실행해요.',
         u3, '    return "실패"\n', U3_NEW, ['칸 이름, 허용 범위, 지금 값을 함께 알려요.'],
         ('오류가 난 입력을 짚어 주는 문제예요.', '「실패」만 나와 칸도 범위도 모르겠어요.',
          '칸·범위·지금 값을 알려요.', '수량은 1~9개, 지금 10개라고 알려 줘요.',
          '조심하세요. 「입력값을 확인하세요」처럼 칸과 범위를 빼면 점원은 어느 칸을 몇으로 고칠지 몰라요.'),
         '지금 {qty}개예요', '이 스텝의 실제 실수(칸과 범위 빼기)를 정확히 말해요.', 'print("안내', 'print("칸과',
         [swap(U3_NEW, '    return "입력값을 확인하세요"\n', 'Generic message'),
          swap(U3_NEW, '    return "수량은 1~9개로 입력하세요. 지금 10개예요."\n', 'Typing the value')],
         [swap(U3_NEW, '    return "수량은 1~9개로 입력하세요. 지금 " + str(qty) + "개예요."\n', 'Concatenation')],
         cases=[{'qty': 0}, {'qty': 15}]),
    step('stp_8587f12a-4bb0-4c8f-9514-4d9977616bb7', '눌러 보는 프로토타입으로 동선을 확인하세요',
         '구현 전에 작은 프로토타입으로 화면 동선을 눌러 보며 확인함을 코드로 해 봐요.',
         '점원이 저장 버튼을 찾지 못한다는 의견이 왔어요. 완성 화면을 다 만들기 전에 동선부터 확인해요.\n\n'
         '프로토타입(prototype)은 실제 행동과 화면 이동을 확인하는 작은 모형이에요. '
         '여기서는 화면마다 다음 버튼이 가는 화면을 적은 사전(flow)이 프로토타입이고, 다음 버튼을 끝까지 눌러 봐요.',
         'flow 줄을 고쳐 입력 → 검토 → 저장으로 이어지게 하세요.',
         u4, 'flow = {"입력": "검토", "검토": None}\n', U4_NEW, ['검토 다음에 저장 화면이 있어야 동선이 끝까지 이어져요.'],
         ('동작 전에 작은 모형으로 확인하는 문제예요.', '동선이 입력 → 검토에서 멈춰 저장에 닿지 못해요.',
          '검토 다음에 저장을 이어요.', '입력 → 검토 → 저장까지 눌러 갈 수 있어요.',
          '조심하세요. 프로토타입에서 동선이 이어져도 운영 기능과 검증이 모두 완성됐다는 뜻은 아니에요.'),
         '"검토": "저장"', '이 스텝의 실제 실수(프로토타입을 완성품으로 보기)를 정확히 말해요.', 'print("눌러', 'print("저장',
         [swap(U4_NEW, 'flow = {"입력": "저장", "저장": None}\n', 'Skipping review')],
         [swap(U4_NEW, 'flow = dict(입력="검토", 검토="저장", 저장=None)\n', 'dict()')]),
    step('stp_f001a354-bee9-4ef3-a9aa-f35cbc9a970c', '저장을 키보드로 닿는 버튼으로 바꾸세요',
         '키보드만으로 필요한 기능에 닿을 수 있는지 Tab 초점 순서로 확인해요.',
         'Tab 키로 저장에 닿지 못해요. 저장은 버튼처럼 꾸민 div라서 키보드 초점을 받지 못해요.\n\n'
         'input, button, a 요소와 tabindex="0"을 준 요소가 Tab 키 초점을 받아요. 키보드만 쓰는 사용자도 필요한 기능을 모두 수행할 수 있어야 해요.',
         'page 줄을 고쳐 저장을 키보드 초점을 받는 button 요소로 바꾸세요.',
         u5, 'page = \'<input id="qty"><div id="save" class="button">저장</div>\'\n', U5_NEW, ['button은 기본으로 키보드 초점과 Enter 동작을 가져요.'],
         ('키보드의 이동 대상을 확인하는 문제예요.', 'Tab 순서에 qty만 있고 저장에 닿지 못해요.',
          '저장을 button으로 바꿔요.', 'Tab 순서가 qty → save예요.',
          '조심하세요. 버튼 색을 진하게 바꿔도 div는 여전히 키보드 초점 대상이 아니에요.'),
         '<button id="save">', '이 스텝의 실제 실수(색만 바꾸기)를 정확히 말해요.', 'print("Tab', 'print("키보드',
         [swap(U5_NEW, 'page = \'<input id="qty"><div id="save" class="button dark">저장</div>\'\n', 'Darker color')],
         [swap(U5_NEW, 'page = \'<input id="qty"><div id="save" class="button" tabindex="0" role="button">저장</div>\'\n', 'tabindex')]),
    step('stp_a3e7ab54-0233-4945-b1f9-e3c1edcafdba', '검토 중과 접수됨을 다른 상태로 보여 주세요',
         '화면 이동과 업무의 확정 상태를 구별해 보여 줌을 코드로 확인해요.',
         '검토 화면으로 이동했는데 점원이 저장 완료라고 생각해요. 두 상태가 같은 문구를 보여 주거든요.\n\n'
         '검토 중은 아직 확정 전이고, 접수됨은 실제로 반영된 상태예요. 지금 할 행동과 이미 일어난 결과를 다르게 보여 줘요.',
         'messages 줄을 고쳐 검토 중과 접수됨이 서로 다른 상태로 보이게 하세요.',
         u6, 'messages = {"검토 중": "저장 완료", "접수됨": "저장 완료"}\n', U6_NEW, ['검토 중은 다음 행동을, 접수됨은 일어난 결과를 알려요.'],
         ('검토와 확정을 구별하는 문제예요.', '검토 중과 접수됨이 모두 「저장 완료」예요.',
          '상태마다 다른 문구를 둬요.', '검토 중은 저장 전, 접수됨은 접수됐다고 구별돼요.',
          '조심하세요. 검토 화면이 떴다고 저장됐다고 안내하면 점원은 확정 버튼을 누르지 않고 떠나요.'),
         '아직 저장 전이에요', '이 스텝의 실제 실수(검토를 저장으로 안내)를 정확히 말해요.', 'for status', 'print("상태',
         [swap(U6_NEW, 'messages = {"검토 중": "저장 완료", "접수됨": "접수됐어요."}\n', 'Review still says saved')],
         [swap(U6_NEW, 'messages = dict(zip(["검토 중", "접수됨"], ["아직 저장 전이에요. 확인 후 접수하세요.", "접수됐어요."]))\n', 'zip')]),
    step('stp_dfcfca34-c99c-4c8c-8121-7f63464ab9a7', '뒤로 이동할 때 입력을 지키세요',
         '검토에서 돌아올 때 기존 입력을 보존해 필요한 항목만 고치게 함을 코드로 확인해요.',
         '검토 뒤 수량만 다시 고치려고 해요. 그런데 돌아오면 입력이 모두 비어요.\n\n'
         '확정 전의 입력은 보존해야 사용자가 필요한 항목만 고쳐요. 원본이 바뀌지 않게 복사본을 돌려줘요.',
         'back의 return 줄을 고쳐 검토에서 돌아올 때 입력을 복사해 그대로 돌려주세요. 채점은 다른 입력으로도 실행해요.',
         u7, '    return {}\n', U7_NEW, ['복사본이라 수량을 고쳐도 원래 입력(draft)은 그대로예요.'],
         ('뒤로 이동할 때 입력을 지키는 문제예요.', '돌아온 입력이 비어 수량만 남았어요.',
          '입력을 복사해 돌려줘요.', '상품과 메모는 그대로고 수량만 3으로 고쳤어요.',
          '조심하세요. 이미 확정된 업무 결과를 뒤로 가기만으로 취소했다고 표시하지 않아요. 보존하는 것은 확정 전 입력이에요.'),
         'return dict(draft)', '이 스텝의 실제 실수(확정과 입력 보존 혼동)를 정확히 말해요.', 'print("돌아온', 'print("수량',
         [swap(U7_NEW, '    return {"qty": draft["qty"]}\n', 'Only the quantity')],
         [swap(U7_NEW, '    return draft.copy()\n', 'copy()')], cases=[{'draft': {'item': 'P2', 'qty': 0}}]),
    step('stp_e3cf9407-19cc-44dd-b02d-f9da6a214c17', '점원 역할로 경계 안팎을 실제로 넣어 보세요',
         '요구한 역할이 입력·오류·접수 흐름을 실제로 수행하는지 동작으로 확인해요.',
         '요구는 「점원이 1~9개 정정을 요청」이에요. 마지막 확인은 시안과 비교하는 대신 실제 흐름을 돌려 봐요.\n\n'
         '요구의 역할(점원)로 범위 안 수량과 범위 밖 수량을 넣어, 접수와 오류가 모두 실제로 일어나는지 봐요.',
         'tries 줄을 고쳐 점원 역할로 범위 안(3)과 밖(10) 수량을 실제로 넣어 보세요.',
         u8, 'tries = []\n', U8_NEW, ['범위 안은 접수, 범위 밖은 오류가 나야 요구대로예요.'],
         ('요구와 실제 화면을 연결하는 문제예요.', '아무것도 넣어 보지 않아 확인한 결과가 비었어요.',
          '범위 안과 밖 수량을 넣어요.', '3은 접수됨, 10은 오류 안내가 나왔어요.',
          '조심하세요. 한 역할의 흐름을 확인한 것이 모든 사용자와 접근성 기준을 확인했다는 뜻은 아니에요.'),
         'tries = [3, 10]', '이 스텝의 실제 실수(한 흐름으로 전부 확인했다고 보기)를 정확히 말해요.', 'for qty', 'print("확인',
         [swap(U8_NEW, 'tries = [3]\n', 'Only the success path')],
         [swap(U8_NEW, 'tries = list((3, 10))\n', 'list()')], cases=[{'role': '관리자'}]),
    code_step('stp_1dae794b-7426-4280-8001-5a135fb88242', '수량 입력 오류에서 다음 행동을 찾게 하세요',
              '오류 위치, 범위 안내, 되돌아가기의 입력 보존을 함께 고쳐요.',
              '처음 코드는 오류 안내가 memo 칸에 연결되고, 안내에 범위가 없고, 돌아오면 입력이 빈다. '
              'quantity 칸 연결·최솟값과 최댓값 안내·입력 복사로 고쳐 연결 칸·범위·유지를 확인한다. 채점은 다른 범위와 입력으로 실행한다.',
              '오류 위치, 범위 안내, 되돌아가기의 입력 보존을 함께 고쳐요.\n\n'
              '주문 화면의 quantity는 low~high 정수예요. 사용자가 0을 넣고 다음으로 갔어요. '
              'aria-describedby는 입력 칸을 그 칸의 오류 안내(err)와 연결해요. 화면 읽기 프로그램은 칸에 들어가면 연결된 안내를 읽어 줘요.',
              '세 주석의 지시대로 고치세요. 채점은 다른 범위와 입력으로도 실행해요.',
              ['코드 실행을 눌러 수정 전 결과를 확인하세요.', 'described를 `{"quantity": "err"}`로 고치세요.',
               'error_text가 low, high, 지금 값을 안내하게 하세요.', 'back이 `dict(draft)`를 돌려주게 하세요.',
               '다시 실행해 결과를 확인하고 제출하세요.'],
              c9, c9_sol, x9, {x9.actions[-1]['text']: '화면 위에만 띄우는 실제 실수를 말해요.'},
              cases=[{'low': 2, 'high': 5, 'draft': {'quantity': 7, 'memo': ''}}, {'draft': {'quantity': -1, 'memo': '확인'}}],
              reject=[([[E_NEW, '    return "수량은 1~9개예요. 지금 0개예요."\n']], 'Typing the message'),
                      ([[B_NEW, '    return {"quantity": draft["quantity"]}\n']], 'Only the quantity')],
              accept=[([[B_NEW, '    return draft.copy()\n']], 'copy()')]),
]
