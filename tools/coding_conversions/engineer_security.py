"""engineer-security: every step is a coding step (issue #12, 2026-12-06).

The fourteen security choices become one-line edits in small Python programs that really run the
check: authentication and authorization as two separate tests, a server that checks a request the
screen hid, least privilege, default deny, real sqlite3 parameter binding, html.escape for XSS, a
range check after the format check, a safe error with a redacted log, PBKDF2 with a salt and a cost,
a toy RSA key pair next to a shared XOR key, a SHA-256 integrity check, a signature verified with the
signer's public key, a negative security test and re-checking after a fix. The final challenge
(three typed answers: 인증, 인가, SQL 인젝션) now authenticates the token, authorizes the order owner
and binds the search word, checked with other tokens, orders and words."""
from _kit import Script, code_step, one_line_step

PRD_SCOPE = ['3챕터·3단원·14스텝으로 같은 재고 서비스의 접근 통제, 입력·출력 방어, 암호와 검증을 점진적으로 고쳐요.',
             '인증과 인가, 서버 쪽 권한 검사, 최소 권한, 거절 기본값, SQL 매개변수 바인딩, HTML 이스케이프, 범위 검사, 안전한 오류와 기록, '
             '솔트와 비용이 있는 해시, 대칭·비대칭 키, 무결성 해시, 서명 검증, 거절 사례 검사, 수정 뒤 확인을 실제로 실행하며 한 줄씩 고쳐요.']
PRD_GRADING = ['모든 스텝: 시작 코드는 실패하고 정답은 통과해요. 실제 Python(sqlite3·hashlib·html 포함)으로 실행하고, 준비 값이 있는 스텝은 다른 값으로도 다시 실행해 결과를 적은 답과 흔한 실수를 거절해요.',
               '마지막 도전: 다른 토큰·주문·검색어로도 인증, 인가, SQL 인젝션 방어를 함께 확인해요.']


def edit(before, after):
    return f'`{before.strip()}`를 `{after.strip()}`로 고치세요.'


def swap(after, wrong, label):
    return ([[after, wrong]], label)


def step(old, title, objective, intro, instruction, starter, before, after, comment, says, target, review, first, last,
         reject, accept, cases=None, todo=None):
    return one_line_step(old, title, objective, intro, instruction, starter, before, after, comment, says,
                         todo or edit(before, after), target, review, cases=cases, reject=reject, accept=accept,
                         first=first, last=last)


k1 = ('users = {"kim": {"password": "pw1", "role": "clerk"}}\nperms = {"clerk": ["조회"], "admin": ["조회", "관리"]}\n\n\n'
      'def can_use(user, password, feature):\n    if users[user]["password"] != password:\n        return "인증 실패"\n'
      '    # 이 줄을 고쳐 인증 뒤에 그 역할이 기능을 쓸 수 있는지(인가) 따로 검사하세요.\n    return "허용"\n\n\n'
      'feature = "관리"\nprint("비밀번호 확인:", users["kim"]["password"] == "pw1")\nprint(feature, "기능:", can_use("kim", "pw1", feature))\n')
K1_NEW = '    return "허용" if feature in perms[users[user]["role"]] else "권한 없음"\n'

k2 = ('perms = {"clerk": ["조회"], "admin": ["조회", "정정"]}\n# 화면은 역할에 따라 정정 버튼을 숨겨요.\n'
      'buttons = {"clerk": ["조회"], "admin": ["조회", "정정"]}\n\n\ndef server_correct(role, qty):\n'
      '    # 이 줄을 고쳐 서버도 직접 온 정정 요청의 권한을 검사하세요.\n    allowed = True\n    return "정정함" if allowed else "거절"\n\n\n'
      'role = "clerk"\nprint("화면 버튼:", buttons[role])\nprint("직접 보낸 정정 요청:", server_correct(role, 5))\n')
K2_NEW = '    allowed = "정정" in perms[role]\n'

k3 = ('needed = ["조회"]\n# 이 줄을 고쳐 조회 담당 계정에 업무에 필요한 권한만 주세요.\ngrant = ["조회", "정정", "삭제"]\n'
      'print("부여한 권한:", grant)\nprint("필요 없는 권한:", [p for p in grant if p not in needed])\nprint("업무를 할 수 있나요:", all(p in grant for p in needed))\n')
K3_NEW = 'grant = list(needed)\n'

k4 = ('policy = {"clerk": ["조회"], "admin": ["조회", "정정"]}\n\n\ndef allowed(role, action):\n'
      '    # 이 줄을 고쳐 정책에 없는 역할은 빈 권한으로 다뤄 거절하세요.\n    return action in policy.get(role, policy["clerk"])\n\n\n'
      'role = "intern"\nfor action in ["조회", "정정"]:\n    print(role, action, "→", "허용" if allowed(role, action) else "거절")\n')
K4_NEW = '    return action in policy.get(role, [])\n'

k5 = ('import sqlite3\n\ndb = sqlite3.connect(":memory:")\ndb.execute("CREATE TABLE items (name TEXT, qty INTEGER)")\n'
      'db.executemany("INSERT INTO items VALUES (?, ?)", [("펜", 3), ("공책", 0), ("O\'Neil 펜", 2)])\n'
      'word = "x\' OR \'1\'=\'1"\n# 이 줄을 고쳐 SQL 구조는 고정하고 검색어는 ? 자리에 값으로 전달하세요.\n'
      'rows = db.execute("SELECT name, qty FROM items WHERE name = \'" + word + "\'").fetchall()\n'
      'print("검색어:", word)\nprint("찾은 행:", rows)\n')
K5_OLD = 'rows = db.execute("SELECT name, qty FROM items WHERE name = \'" + word + "\'").fetchall()\n'
K5_NEW = 'rows = db.execute("SELECT name, qty FROM items WHERE name = ?", (word,)).fetchall()\n'

k6 = ('import html\n\nmemo = "<script>alert(1)</script>"\n# 이 줄을 고쳐 메모를 HTML 문맥에 맞게 이스케이프해 넣으세요.\n'
      'page = "<p>" + memo + "</p>"\nprint(page)\nprint("스크립트 태그가 살아 있나요:", "<script>" in page)\n')
K6_NEW = 'page = "<p>" + html.escape(memo) + "</p>"\n'

k7 = ('inputs = ["5", "abc", "120"]\n\n\ndef accept(text):\n    if not text.isdigit():\n        return "형식 오류"\n    qty = int(text)\n'
      '    # 이 줄을 고쳐 형식뿐 아니라 업무 범위 0~99도 검사하세요.\n    return f"통과 {qty}"\n\n\n'
      'for text in inputs:\n    print(repr(text), "→", accept(text))\n')
K7_NEW = '    return f"통과 {qty}" if 0 <= qty <= 99 else "범위 오류"\n'

k8 = ('import re\n\nerror = "connect failed: password=s3cret host=db"\nlog = []\n\n\ndef respond(error):\n'
      '    # 아래 두 줄을 고쳐 내부 기록은 비밀을 가려 남기고, 화면에는 안전한 안내만 돌려주세요.\n'
      '    log.append(error)\n    return error\n\n\nprint("화면:", respond(error))\nprint("내부 기록:", log)\n')
K8_OLD = '    log.append(error)\n    return error\n'
K8_NEW = '    log.append(re.sub(r"password=\\S+", "password=***", error))\n    return "잠시 후 다시 시도하세요."\n'

k9 = ('import hashlib\n\nsalts = {"kim": b"salt-kim-01", "lee": b"salt-lee-02"}\npassword = "1234"\n\n\ndef store(password, salt):\n'
      '    # 이 줄을 고쳐 고유 솔트와 반복 횟수(비용) 100000을 쓰는 PBKDF2로 해시하세요.\n'
      '    return hashlib.sha256(password.encode()).hexdigest()\n\n\n'
      'saved = {user: store(password, salt) for user, salt in salts.items()}\nfor user in saved:\n    print(user, saved[user][:16])\n'
      'print("같은 비밀번호인데 저장값이 같나요:", saved["kim"] == saved["lee"])\n')
K9_OLD = '    return hashlib.sha256(password.encode()).hexdigest()\n'
K9_NEW = '    return hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 100000).hex()\n'

k10 = ('# 대칭: 같은 비밀키 하나로 잠그고 풀어요.\nshared = 7\n\n\ndef xor(data, key):\n    return [b ^ key for b in data]\n\n\n'
       '# 비대칭: 공개키(e, n)로 잠그고, 짝이 되는 개인키(d, n)로 풀어요. 작은 수로 만든 연습용 RSA예요.\n'
       'n, e, d = 3233, 17, 2753\npublic = (e, n)\n# 이 줄을 고쳐 개인키를 공개키와 짝인 (d, n)으로 두세요.\nprivate = (e, n)\n'
       'msg = 65\nlocked = pow(msg, public[0], public[1])\nprint("대칭으로 잠그고 푼 값:", xor(xor([72, 105], shared), shared))\n'
       'print("비대칭으로 푼 값:", pow(locked, private[0], private[1]), "원래:", msg)\nprint("두 키가 다른가요:", public != private)\n')
K10_NEW = 'private = (d, n)\n'

k11 = ('import hashlib\n\n# 공식 사이트에 게시된 기준 해시예요.\nexpected = hashlib.sha256("installer v1.0".encode()).hexdigest()\n'
       'downloaded = "installer v1.0 + malware"\n# 이 줄을 고쳐 받은 파일의 SHA-256 해시를 기준 해시와 비교하세요.\nsame = len(downloaded) > 0\n'
       'print("받은 파일 해시:", hashlib.sha256(downloaded.encode()).hexdigest()[:16])\nprint("기준 해시:", expected[:16])\n'
       'print("판단:", "내용이 같아요" if same else "내용이 달라요. 다시 받아요")\n')
K11_NEW = 'same = hashlib.sha256(downloaded.encode()).hexdigest() == expected\n'

k12 = ('n, e, d = 3233, 17, 2753\n\n\ndef digest(text):\n    # 연습용 요약값이에요.\n    return sum(text.encode()) % n\n\n\n'
       '# 배포자가 개인키 d로 서명했어요.\nsignature = pow(digest("update v2"), d, n)\n# 개인키는 배포자만 가져요. 검증하는 쪽에는 없어요.\nd = None\n\n\n'
       'def verify(text, signature):\n    # 이 줄을 고쳐 서명자의 공개키 (e, n)로 서명을 풀어 파일 요약과 비교하세요.\n    return False\n\n\n'
       'for text in ["update v2", "update v2 (변조)"]:\n    print(text, "→", "서명 확인" if verify(text, signature) else "검증 실패")\n')
K12_NEW = '    return pow(signature, e, n) == digest(text)\n'

k13 = ('def correct(role, qty):\n    # 권한 검사를 빠뜨린 구현이에요.\n    return "정정함"\n\n\ntests = [["admin", 3, "정정함"]]\n'
       '# 이 줄을 고쳐 점원의 직접 정정 요청이 거절되는 사례를 검사 자료에 더하세요.\npass\n'
       'for role, qty, want in tests:\n    got = correct(role, qty)\n    print(role, qty, "기대", want, "실제", got, "→", "통과" if got == want else "실패")\n'
       'print("발견한 결함:", sum(correct(r, q) != w for r, q, w in tests))\n')
K13_NEW = 'tests.append(["clerk", 3, "거절"])\n'

k14 = ('def correct(role, qty):\n    # 권한 누락을 고친 코드예요.\n    if role != "admin":\n        return "거절"\n    return "정정함"\n\n\n'
       'repro = [["clerk", 3, "거절"]]\nexisting = [["admin", 3, "정정함"]]\n# 이 줄을 고쳐 재현 사례와 기존 허용 동작을 모두 다시 검사하세요.\nchecks = []\n'
       'for role, qty, want in checks:\n    print(role, "→", correct(role, qty), "기대", want)\n'
       'print("검사한 사례:", len(checks))\nprint("수정 확인 완료:", bool(checks) and all(correct(r, q) == w for r, q, w in checks))\n')
K14_NEW = 'checks = repro + existing\n'

c15 = '''import sqlite3

tokens = {"tok-a": "A", "tok-b": "B"}
db = sqlite3.connect(":memory:")
db.execute("CREATE TABLE orders (id INTEGER, owner TEXT, item TEXT)")
db.executemany("INSERT INTO orders VALUES (?, ?, ?)", [(1, "A", "펜"), (2, "B", "공책"), (3, "B", "가방"), (4, "A", "O'Neil 펜")])
token = "tok-a"
order_id = 2
word = "x' OR '1'='1"


def authenticate(token):
    # 1) 이 줄을 고쳐 토큰으로 요청자가 누구인지 확인하세요(인증). 모르는 토큰은 None이에요.
    return "A"


def read_order(user, order_id):
    owner, item = db.execute("SELECT owner, item FROM orders WHERE id = ?", (order_id,)).fetchone()
    # 2) 이 줄을 고쳐 확인된 사용자가 그 주문의 주인일 때만 돌려주세요(인가).
    return item


def search(user, word):
    # 3) 이 줄을 고쳐 user와 word를 ? 자리에 값으로 바인딩하세요(SQL 인젝션 방어).
    return db.execute("SELECT id, item FROM orders WHERE owner = '" + str(user) + "' AND item = '" + word + "'").fetchall()


user = authenticate(token)
print("인증된 사용자:", user)
print("주문", order_id, "조회:", read_order(user, order_id))
print("검색 결과:", search(user, word))
'''
A_OLD, A_NEW = '    return "A"\n', '    return tokens.get(token)\n'
R_OLD, R_NEW = '    return item\n', '    return item if owner == user else "권한 없음"\n'
S_OLD = '    return db.execute("SELECT id, item FROM orders WHERE owner = \'" + str(user) + "\' AND item = \'" + word + "\'").fetchall()\n'
S_NEW = '    return db.execute("SELECT id, item FROM orders WHERE owner = ? AND item = ?", (user, word)).fetchall()\n'
c15_sol = (c15.replace(A_OLD, '    # 인증: 토큰이 가리키는 사용자를 확인해요. 모르는 토큰이면 None이에요.\n' + A_NEW)
           .replace(R_OLD, '    # 인가: 인증된 사용자라도 자기 주문만 읽을 수 있어요.\n' + R_NEW)
           .replace(S_OLD, '    # SQL 구조는 고정하고 값은 ? 자리에 바인딩해요. 검색어가 SQL 문법으로 해석되지 않아요.\n' + S_NEW))
x15 = (Script(c15)
       .say('마지막 도전이에요. 신원 확인, 권한 검사, 입력 바인딩을 서로 다른 보안 경계에 적용해요.',
            'text:신원 확인, 권한 검사, 입력 바인딩을 서로 다른 보안 경계에 적용해요.')
       .run('print("인증', 'print("검색')
       .say('A가 B의 주문 2를 읽었고, 검색어 하나로 다른 사람 것까지 모든 주문이 나왔어요.', 'output')
       .patch(A_OLD, A_NEW, '토큰 표에서 사용자를 찾아요.')
       .run('print("인증', 'print("인증')
       .say('tok-a는 A로 확인돼요. 이것이 인증이에요.', 'output')
       .patch(R_OLD, R_NEW, '주문의 주인일 때만 돌려줘요.')
       .run('print("주문', 'print("주문')
       .say('A는 B의 주문 2를 읽지 못해요. 이것이 인가예요.', 'output')
       .patch(S_OLD, S_NEW, '값을 ? 자리에 바인딩해요.')
       .run('print("검색', 'print("검색')
       .say('공격 문자열이 그냥 값이라 찾은 행이 없어요. SQL 인젝션을 막았어요.', 'output')
       .say('조심하세요. 로그인(인증)에 성공했다고 모든 주문을 읽을 권리(인가)가 생기지는 않아요.',
            'code:owner == user'))

SPECS = [
    step('stp_a00ba017-06a9-4be8-aef0-c18df7ffa40c', '인증 뒤에 기능 권한을 따로 검사하세요',
         '신원을 확인하는 인증과 기능 사용 권리를 확인하는 인가를 따로 검사함을 코드로 확인해요.',
         '비밀번호 확인은 통과했어요. 그런데 점원 kim이 관리 기능까지 쓰게 돼요.\n\n'
         '인증(authentication)은 요청자가 누구인지 확인하고, 인가(authorization)는 그 사람이 기능을 쓸 권리가 있는지 확인해요. '
         '인증 성공이 모든 권한을 뜻하지는 않아요.',
         'can_use의 return "허용" 줄을 고쳐 인증 뒤에 그 역할이 기능을 쓸 수 있는지(인가) 따로 검사하세요. 채점은 다른 기능으로도 실행해요.',
         k1, '    return "허용"\n', K1_NEW, ['인증을 통과해도 역할의 권한 목록에 있는 기능만 허용해요.'],
         ('신원과 권한을 구별하는 문제예요.', '비밀번호가 맞으니 관리 기능도 허용됐어요.',
          '역할의 권한 목록으로 인가를 검사해요.', '점원은 관리 기능에서 권한 없음이에요.',
          '조심하세요. 인증 성공을 모든 권한의 획득으로 보지 않아요.'),
         'perms[users[user]["role"]]', '이 스텝의 실제 실수(인증을 모든 권한으로 보기)를 정확히 말해요.', 'print("비밀번호', 'print(feature',
         [swap(K1_NEW, '    return "권한 없음"\n', 'Deny everything')],
         [swap(K1_NEW, '    return "허용" if feature in perms.get(users[user]["role"], []) else "권한 없음"\n', 'get()')],
         cases=[{'feature': '조회'}, {'feature': '관리'}]),
    step('stp_28d184b9-25d9-4ee7-89a6-fa0f363628b0', '서버에서도 직접 온 요청의 권한을 검사하세요',
         '화면에서 버튼을 숨겨도 서버가 직접 온 요청의 권한을 검사해야 함을 코드로 확인해요.',
         '점원 화면에서 정정 버튼을 숨겼어요. 그래도 점원이 정정 요청을 서버에 직접 보낼 수 있어요.\n\n'
         '화면은 사용자가 바꿀 수 있어요. 권한 검사는 요청을 처리하는 서버에서 해야 해요.',
         'allowed 줄을 고쳐 서버도 직접 온 정정 요청의 권한을 검사하세요. 채점은 다른 역할로도 실행해요.',
         k2, '    allowed = True\n', K2_NEW, ['서버는 화면과 관계없이 역할의 권한으로 판단해요.'],
         ('화면 밖의 요청도 검사하는 문제예요.', '화면에 정정 버튼이 없는데 직접 보낸 요청은 정정됐어요.',
          '서버에서 권한을 검사해요.', '점원의 직접 요청은 거절돼요.',
          '조심하세요. 화면에서 버튼을 숨긴 것은 편의일 뿐이에요. 요청은 화면을 거치지 않고도 서버에 와요.'),
         '"정정" in perms[role]', '이 스텝의 실제 실수(화면만 숨기기)를 정확히 말해요.', 'print("화면', 'print("직접',
         [swap(K2_NEW, '    allowed = False\n', 'Deny everyone')],
         [swap(K2_NEW, '    allowed = perms[role].count("정정") > 0\n', 'count()')], cases=[{'role': 'admin'}, {'role': 'clerk'}]),
    step('stp_afcffaa4-fa2f-43d0-9ae6-d2c034b48988', '업무에 필요한 권한만 주세요',
         '업무에 필요한 권한만 주는 최소 권한 원칙을 코드로 확인해요.',
         '조회 담당 계정에 나중을 위해 정정·삭제 권한까지 줬어요.\n\n'
         '최소 권한(least privilege)은 업무에 필요한 권한만 주는 원칙이에요. 계정이 탈취되면 가진 권한만큼 피해가 커져요.',
         'grant 줄을 고쳐 조회 담당 계정에 업무에 필요한 권한(needed)만 주세요. 채점은 다른 업무로도 실행해요.',
         k3, 'grant = ["조회", "정정", "삭제"]\n', K3_NEW, ['필요한 권한 목록을 그대로 복사해 줘요.'],
         ('업무에 필요한 권한만 주는 문제예요.', '필요 없는 정정·삭제 권한이 붙어 있어요.',
          '필요한 권한만 줘요.', '필요 없는 권한이 없고 업무는 할 수 있어요.',
          '조심하세요. 최소 권한은 필요한 권한까지 없애 업무를 막는 뜻이 아니에요.'),
         'grant = list(needed)', '이 스텝의 실제 실수(필요한 권한까지 없애기)를 정확히 말해요.', 'print("부여', 'print("업무',
         [swap(K3_NEW, 'grant = []\n', 'No permission at all'), swap(K3_NEW, 'grant = ["조회"]\n', 'Typing the list')],
         [swap(K3_NEW, 'grant = needed[:]\n', 'Slice copy')], cases=[{'needed': ['조회', '보고서']}]),
    step('stp_acd76ae9-edc9-407e-bf8f-f92ebd6bba84', '정책에 없는 역할은 거절하세요',
         '명시적으로 허용되기 전에는 거절하는 기본값을 코드로 확인해요.',
         '새 역할 intern이 등록됐지만 정책에는 없어요. 지금은 정책에 없으면 점원 권한을 줘요.\n\n'
         '거절 기본값(default deny)은 명시적으로 허용된 것만 허용하고 나머지는 거절해요. `사전.get(키, 기본값)`의 기본값이 정책 밖의 역할이 받는 권한이에요.',
         'allowed의 return 줄을 고쳐 정책에 없는 역할은 빈 권한으로 다뤄 거절하세요. 채점은 다른 역할로도 실행해요.',
         k4, '    return action in policy.get(role, policy["clerk"])\n', K4_NEW, ['정책에 없으면 빈 권한이라 모두 거절돼요.'],
         ('거절 기본값을 정하는 문제예요.', '정책에 없는 intern이 조회를 허용받았어요.',
          '기본값을 빈 권한으로 바꿔요.', 'intern은 조회와 정정 모두 거절돼요.',
          '조심하세요. 정책에 없는 역할에 기본 권한을 주면, 아무도 검토하지 않은 역할이 업무를 할 수 있게 돼요.'),
         'policy.get(role, [])', '이 스텝의 실제 실수(정책 밖 역할에 기본 권한 주기)를 정확히 말해요.', 'for action', '    print(role',
         [swap(K4_NEW, '    return False\n', 'Deny every role')],
         [swap(K4_NEW, '    return role in policy and action in policy[role]\n', 'Membership first')],
         cases=[{'role': 'clerk'}, {'role': 'guest'}, {'role': 'admin'}]),
    step('stp_e7a31714-fe5e-45d3-9c8a-fa401ab8e042', '검색어를 SQL 매개변수로 바인딩하세요',
         'SQL 구조를 고정하고 입력값을 매개변수로 전달해 SQL 인젝션을 막음을 실제 sqlite3로 확인해요.',
         'SQL 인젝션은 입력값이 SQL 문장의 일부로 해석되게 만드는 공격이에요. 지금은 검색어를 SQL 문자열에 그대로 이어 붙여요.\n\n'
         '`execute("... WHERE name = ?", (word,))`처럼 SQL 구조는 고정하고 값은 ? 자리에 따로 전달하면, 검색어가 아무리 이상해도 값으로만 비교돼요.',
         'rows 줄을 고쳐 SQL 구조는 고정하고 검색어는 ? 자리에 값으로 전달하세요. 채점은 다른 검색어로도 실행해요.',
         k5, K5_OLD, K5_NEW, ['검색어는 SQL 문법이 아니라 비교할 값으로만 쓰여요.'],
         ('SQL과 입력값을 분리하는 문제예요.', '공격 문자열 하나로 모든 행이 나왔어요.',
          '? 자리에 값으로 바인딩해요.', '그런 이름의 상품이 없어 찾은 행이 없어요.',
          '조심하세요. 따옴표만 지우고 이어 붙이면 O\'Neil 같은 정상 이름도 못 찾고, 다른 우회도 남아요.'),
         'WHERE name = ?", (word,)', '이 스텝의 실제 실수(따옴표만 지우기)를 정확히 말해요.', 'print("검색어', 'print("찾은',
         [swap(K5_NEW, 'rows = db.execute("SELECT name, qty FROM items WHERE name = \'" + word.replace("\'", "") + "\'").fetchall()\n', 'Strip quotes'),
          swap(K5_NEW, 'rows = []\n', 'Typing the result')],
         [swap(K5_NEW, 'rows = db.execute("SELECT name, qty FROM items WHERE name = :w", {"w": word}).fetchall()\n', 'Named parameter')],
         cases=[{'word': "O'Neil 펜"}, {'word': '펜'}]),
    step('stp_90283772-941f-4f67-b82e-820a72ae0428', '메모를 HTML 문맥에 맞게 이스케이프하세요',
         '사용자 글을 HTML에 넣을 때 이스케이프해 XSS를 막음을 코드로 확인해요.',
         'XSS(크로스 사이트 스크립팅)는 저장된 글이 다른 사용자 브라우저에서 스크립트로 실행되게 만드는 공격이에요. '
         '메모를 HTML에 그대로 넣고 있어요.\n\n'
         '`html.escape`는 <, >, &, 따옴표를 &lt; 같은 글자 표현으로 바꿔서 브라우저가 태그로 읽지 않게 해요.',
         'page 줄을 고쳐 메모를 HTML 문맥에 맞게 이스케이프해 넣으세요. 채점은 다른 메모로도 실행해요.',
         k6, 'page = "<p>" + memo + "</p>"\n', K6_NEW, ['이스케이프한 글자는 화면에 글자로만 보여요.'],
         ('브라우저 출력의 문맥을 읽는 문제예요.', 'script 태그가 그대로 살아 있어요.',
          'html.escape로 넣어요.', '&lt;script&gt;로 바뀌어 태그가 살아 있지 않아요.',
          '조심하세요. script라는 글자만 지우면 다른 태그와 속성으로 우회돼요. HTML·속성·URL 문맥의 규칙도 서로 달라요.'),
         'html.escape(memo)', '이 스텝의 실제 실수(script 글자만 지우기)를 정확히 말해요.', 'print(page', 'print("스크립트',
         [swap(K6_NEW, 'page = "<p>" + memo.replace("<script>", "") + "</p>"\n', 'Remove the word')],
         [swap(K6_NEW, 'page = f"<p>{html.escape(memo)}</p>"\n', 'f-string')], cases=[{'memo': '<b>굵게</b> & "인용"'}]),
    step('stp_814630a4-bc7f-4b4e-a6c0-25449e1155c3', '형식 검사 뒤에 허용 범위도 검사하세요',
         '입력의 형식 검사와 업무 범위 검사를 함께 해야 함을 코드로 확인해요.',
         '수량에 숫자가 들어오면 그대로 통과시켜요. 업무 범위는 0~99예요.\n\n'
         '형식(숫자인지)만 맞아도 업무에서 허용하지 않는 값일 수 있어요. 형식 검사 뒤에 허용 범위도 검사해요.',
         'accept의 return 줄을 고쳐 형식뿐 아니라 업무 범위 0~99도 검사하세요. 채점은 다른 입력으로도 실행해요.',
         k7, '    return f"통과 {qty}"\n', K7_NEW, ['숫자 형식을 통과한 값도 범위 밖이면 거절해요.'],
         ('입력 경계와 업무 조건을 나누는 문제예요.', '120도 숫자라서 통과했어요.',
          '범위 검사를 더해요.', '120은 범위 오류, 5는 통과예요.',
          '조심하세요. 입력 검증 하나로 모든 보안 문제가 해결되지는 않아요. 권한과 출력 처리도 따로 해요.'),
         '0 <= qty <= 99', '이 스텝의 실제 실수(입력 검증만 믿기)를 정확히 말해요.', 'for text', '    print(repr',
         [swap(K7_NEW, '    return f"통과 {qty}" if qty < 1000 else "범위 오류"\n', 'Wrong upper bound')],
         [swap(K7_NEW, '    return f"통과 {qty}" if qty in range(100) else "범위 오류"\n', 'range()')], cases=[{'inputs': ['99', '100', '0']}]),
    step('stp_f08765f9-749c-43f6-bbf4-d71fc2d2c4a9', '오류 화면과 내부 기록에서 비밀을 지키세요',
         '사용자에게는 안전한 안내를, 내부 기록에는 비밀을 가린 원인을 남김을 코드로 확인해요.',
         'DB 연결 오류 메시지에 비밀번호가 들어 있어요. 지금은 그 메시지를 그대로 화면에 보여 주고 기록해요.\n\n'
         '화면에는 사용자가 할 일만 짧게 알려 주고, 원인은 내부 기록에 남기되 비밀은 가려요. '
         '`re.sub(r"password=\\S+", "password=***", 글)`은 password= 뒤의 값을 ***로 바꿔요.',
         'respond의 두 줄을 고쳐 내부 기록은 비밀을 가려 남기고, 화면에는 「잠시 후 다시 시도하세요.」만 돌려주세요. 채점은 다른 오류로도 실행해요.',
         k8, K8_OLD, K8_NEW, ['원인은 기록에 남기되 비밀번호는 가려요.', '화면에는 안전한 안내만 보여요.'],
         ('오류 응답과 내부 기록을 나누는 문제예요.', '화면과 기록 모두에 비밀번호 s3cret이 보여요.',
          '기록은 가리고 화면은 안내만 돌려줘요.', '화면은 안내만, 기록은 password=***로 남았어요.',
          '조심하세요. 기록을 완전히 없애는 것이 목표는 아니에요. 원인을 찾을 기록은 비밀을 가려 남겨요.'),
         'password=***', '이 스텝의 실제 실수(기록 없애기)를 정확히 말해요.', 'print("화면', 'print("내부',
         [swap(K8_NEW, '    return "잠시 후 다시 시도하세요."\n', 'No log at all')],
         [swap(K8_NEW, '    log.append(re.sub("password=[^ ]+", "password=***", error))\n    return "잠시 후 다시 시도하세요."\n', 'Character class')],
         cases=[{'error': 'timeout password=abc9 user=app'}],
         todo='`log.append(error)`를 `log.append(re.sub(r"password=\\S+", "password=***", error))`로, '
              '`return error`를 `return "잠시 후 다시 시도하세요."`로 고치세요.'),
    step('stp_20537934-8262-4968-a912-738ba948e7d7', '솔트와 비용이 있는 해시로 비밀번호를 저장하세요',
         '고유 솔트와 반복 비용을 쓰는 비밀번호 전용 해시(PBKDF2)를 코드로 써요.',
         '비밀번호를 SHA-256 한 번으로 저장해요. 같은 비밀번호를 쓴 두 사람의 저장값이 똑같아요.\n\n'
         '비밀번호 저장에는 사용자마다 다른 솔트(salt)와 계산을 일부러 느리게 하는 반복 비용을 쓰는 전용 해시를 써요. '
         '`hashlib.pbkdf2_hmac("sha256", 비밀번호 바이트, 솔트, 반복 횟수)`가 그런 함수예요.',
         'store의 return 줄을 고쳐 고유 솔트와 반복 횟수(비용) 100000을 쓰는 PBKDF2로 해시하세요.',
         k9, K9_OLD, K9_NEW, ['솔트가 달라 같은 비밀번호도 저장값이 달라요.'],
         ('비밀번호 저장 방법을 정하는 문제예요.', '같은 비밀번호라 두 저장값이 똑같아요.',
          'PBKDF2에 솔트와 반복 횟수를 줘요.', '두 저장값이 달라졌어요.',
          '조심하세요. 솔트는 비밀번호를 복호화하는 열쇠가 아니에요. 같은 비밀번호도 다른 저장값이 되게 할 뿐이에요.'),
         'pbkdf2_hmac', '이 스텝의 실제 실수(솔트를 열쇠로 보기)를 정확히 말해요.', 'for user', 'print("같은',
         [swap(K9_NEW, '    return hashlib.sha256(salt + password.encode()).hexdigest()\n', 'Fast salted hash')],
         [swap(K9_NEW, '    return hashlib.pbkdf2_hmac(hash_name="sha256", password=password.encode(), salt=salt, iterations=100000).hex()\n', 'Keywords')]),
    step('stp_42fbea0e-2625-492e-8e4b-0c7d3618d03f', '공개키와 짝인 개인키로 푸세요',
         '대칭키는 같은 비밀키 하나, 비대칭키는 관련된 공개키·개인키 쌍임을 코드로 확인해요.',
         '대칭 방식은 같은 비밀키 하나(shared)로 잠그고 풀어요. 비대칭 방식은 공개키로 잠그고 짝인 개인키로 풀어요.\n\n'
         '이 프로그램은 작은 수로 만든 연습용 RSA예요. `pow(값, 지수, n)`으로 잠그고 풀어요. 지금은 개인키 자리에 공개키를 그대로 넣었어요.',
         'private 줄을 고쳐 개인키를 공개키와 짝인 (d, n)으로 두세요. 채점은 다른 메시지로도 실행해요.',
         k10, 'private = (e, n)\n', K10_NEW, ['공개키와 개인키는 서로 다르지만 짝이라 함께 동작해요.'],
         ('같은 키와 키 쌍을 나누는 문제예요.', '공개키로 다시 풀려 하니 원래 값 65가 나오지 않아요.',
          '짝인 개인키 (d, n)을 둬요.', '개인키로 풀어 65가 나오고, 두 키는 서로 달라요.',
          '조심하세요. 모든 공개키 알고리즘이 암호화와 서명을 모두 지원하지는 않아요. 쓰임에 맞는 알고리즘을 골라요.'),
         'private = (d, n)', '이 스텝의 실제 실수(모든 공개키 방식이 같다고 보기)를 정확히 말해요.', 'print("대칭', 'print("두',
         [swap(K10_NEW, 'private = (shared, n)\n', 'Shared key')],
         [swap(K10_NEW, 'private = tuple([d, n])\n', 'tuple()')], cases=[{'msg': 100}]),
    step('stp_33463c54-a5a5-4d37-aa80-b32f58d12b9b', '받은 파일의 해시를 기준 해시와 비교하세요',
         '해시 비교로 파일 내용이 기준과 같은지 확인함을 코드로 써요. 해시는 복호화하는 것이 아니에요.',
         '릴리즈 파일을 받았어요. 공식 사이트에는 원본의 SHA-256 기준 해시가 있어요.\n\n'
         '해시는 내용의 지문이에요. 내용이 한 글자만 달라도 해시가 달라져요. 해시는 되돌려 원문을 얻는 암호화가 아니에요.',
         'same 줄을 고쳐 받은 파일의 SHA-256 해시를 기준 해시와 비교하세요. 채점은 다른 파일로도 실행해요.',
         k11, 'same = len(downloaded) > 0\n', K11_NEW, ['해시가 같으면 내용이 같아요.'],
         ('해시와 암호화를 구별하는 문제예요.', '파일이 있기만 하면 같다고 판단했어요.',
          '두 해시를 비교해요.', '해시가 달라 내용이 다르다고 판단해요.',
          '조심하세요. 기준 해시도 공격자가 함께 바꿀 수 있는 곳에 있으면 믿을 수 없어요.'),
         'hexdigest() == expected', '이 스텝의 실제 실수(기준 해시를 무조건 믿기)를 정확히 말해요.', 'print("받은', 'print("판단',
         [swap(K11_NEW, 'same = False\n', 'Typing the result')],
         [swap(K11_NEW, 'same = expected == hashlib.sha256(downloaded.encode()).hexdigest()\n', 'Reversed')],
         cases=[{'downloaded': 'installer v1.0'}, {'downloaded': 'installer v1.1'}]),
    step('stp_787a6a88-a207-4e83-b9ba-9888586a046b', '서명자의 공개키로 서명을 검증하세요',
         '서명은 개인키로 만들고 검증은 신뢰할 수 있는 서명자의 공개키로 함을 코드로 확인해요.',
         '배포자가 개인키로 서명한 업데이트를 받았어요. 검증하는 쪽은 개인키를 갖고 있지 않아요(d = None).\n\n'
         '서명 검증은 서명자의 공개키 (e, n)로 서명을 풀어 파일의 요약값과 비교해요. 같으면 그 개인키로 서명했고 내용도 그대로예요.',
         'verify의 return 줄을 고쳐 서명자의 공개키 (e, n)로 서명을 풀어 파일 요약과 비교하세요.',
         k12, '    return False\n', K12_NEW, ['공개키로 푼 값이 요약값과 같아야 서명이 맞아요.'],
         ('서명 검증의 기준을 읽는 문제예요.', '두 파일 모두 검증 실패예요. 아직 검증하지 않았거든요.',
          '공개키로 풀어 비교해요.', '원본은 서명 확인, 변조본은 검증 실패예요.',
          '조심하세요. 서명은 파일 내용을 숨기지 않아요. 누가 만들었고 바뀌지 않았는지를 확인할 뿐이에요.'),
         'pow(signature, e, n)', '이 스텝의 실제 실수(서명을 암호화로 보기)를 정확히 말해요.', 'for text', '    print(text',
         [swap(K12_NEW, '    return True\n', 'Always valid'), swap(K12_NEW, '    return pow(digest(text), d, n) == signature\n', 'Private key')],
         [swap(K12_NEW, '    return digest(text) == pow(signature, e, n)\n', 'Reversed')]),
    step('stp_bc08812d-66e7-4e37-b96d-c0a74933fddc', '거절되어야 하는 사례를 검사에 넣으세요',
         '보안 요구는 허용 사례뿐 아니라 거절되어야 하는 사례로 검사함을 코드로 확인해요.',
         '요구는 「점원의 정정은 거절」이에요. 그런데 검사 자료에는 관리자 정정 성공 사례만 있어요. 구현은 권한 검사를 빠뜨렸어요.\n\n'
         '허용 사례만 검사하면 권한 누락을 찾지 못해요. 요구가 막아야 하는 사례를 검사 자료에 넣어요.',
         'pass 줄을 고쳐 점원의 직접 정정 요청(clerk, 3)이 거절되는 사례를 검사 자료에 더하세요.',
         k13, 'pass\n', K13_NEW, ['거절 사례가 있어야 권한 누락이 드러나요.'],
         ('보안 요구를 검사에 연결하는 문제예요.', '관리자 사례만 있어 결함이 0개예요.',
          '점원 거절 사례를 더해요.', '점원 사례가 실패해 결함 1개를 찾았어요.',
          '조심하세요. 검사 몇 개가 통과했다고 모든 취약점이 없다는 증명은 아니에요.'),
         'tests.append(["clerk", 3, "거절"])', '이 스텝의 실제 실수(통과를 증명으로 보기)를 정확히 말해요.', 'for role', 'print("발견',
         [swap(K13_NEW, 'tests.append(["admin", 5, "정정함"])\n', 'Another success case')],
         [swap(K13_NEW, 'tests += [["clerk", 3, "거절"]]\n', '+=')]),
    step('stp_7b1ba9ef-2dbc-4c91-b9fb-92b55765ef07', '수정 뒤 재현 사례와 기존 동작을 다시 확인하세요',
         '취약점 수정 뒤 재현 사례와 기존 허용 동작을 다시 검사해 검증을 마침을 코드로 확인해요.',
         '권한 누락을 고쳤어요. 코드가 실행된다는 것만으로는 고쳐졌는지, 기존 기능이 깨지지 않았는지 몰라요.\n\n'
         '재현 사례(점원 거절)로 취약점이 막혔는지, 기존 허용 동작(관리자 정정)으로 정상 기능이 그대로인지 함께 확인해요.',
         'checks 줄을 고쳐 재현 사례와 기존 허용 동작을 모두 다시 검사하세요.',
         k14, 'checks = []\n', K14_NEW, ['막아야 할 것과 계속 되어야 할 것을 함께 확인해요.'],
         ('취약점 수정 뒤 영향을 확인하는 문제예요.', '검사한 사례가 0개라 확인이 끝나지 않았어요.',
          '두 묶음을 모두 검사해요.', '점원은 거절, 관리자는 정정함으로 둘 다 기대대로예요.',
          '조심하세요. 코드를 고친 사실과 검증을 마친 사실은 서로 다른 기록이에요.'),
         'checks = repro + existing', '이 스텝의 실제 실수(수정을 검증으로 보기)를 정확히 말해요.', 'for role', 'print("수정',
         [swap(K14_NEW, 'checks = repro\n', 'Only the reproduction')],
         [swap(K14_NEW, 'checks = [*repro, *existing]\n', 'Unpacking')]),
    code_step('stp_f46227a0-03c2-45de-a669-e8cc41328e4b', '주문 조회 경계에서 보안 검사를 구별하세요',
              '신원 확인, 권한 검사, 입력 바인딩을 서로 다른 보안 경계에 적용해요.',
              '처음 코드는 토큰과 관계없이 A로 인증하고, 남의 주문도 돌려주고, 검색어를 SQL에 이어 붙인다. '
              '토큰 표 조회(인증)·주인 검사(인가)·? 바인딩(SQL 인젝션 방어)으로 고쳐 결과를 확인한다. 채점은 다른 토큰·주문·검색어로 실행한다.',
              '신원 확인, 권한 검사, 입력 바인딩을 서로 다른 보안 경계에 적용해요.\n\n'
              'A가 로그인 토큰 tok-a로 B의 주문 2를 조회하고, 공격 문자열로 검색해요. '
              '토큰으로 요청자가 누구인지 확인하는 절차가 인증, 그 사용자가 해당 주문을 읽을 권리가 있는지 검사하는 절차가 인가예요. '
              '검색어를 SQL 문법과 분리해 값으로 바인딩하면 SQL 인젝션을 막아요.',
              '세 주석의 지시대로 고치세요. 채점은 다른 토큰·주문·검색어로도 실행해요.',
              ['코드 실행을 눌러 수정 전 결과를 확인하세요.', 'authenticate가 `tokens.get(token)`을 돌려주게 하세요.',
               'read_order가 주인일 때만 item을, 아니면 「권한 없음」을 돌려주게 하세요.', 'search의 SQL을 `owner = ? AND item = ?`와 `(user, word)`로 바꾸세요.',
               '다시 실행해 결과를 확인하고 제출하세요.'],
              c15, c15_sol, x15, {x15.actions[-1]['text']: '인증을 인가로 보는 실제 실수를 말해요.'},
              cases=[{'token': 'tok-b', 'word': '공책'}, {'token': 'tok-a', 'order_id': 1, 'word': "펜' --"}, {'token': 'tok-a', 'word': "O'Neil 펜"},
                     {'token': 'bad', 'order_id': 3}],
              reject=[([[R_NEW, '    return "권한 없음"\n']], 'Deny every order'),
                      ([[S_NEW, '    return db.execute("SELECT id, item FROM orders WHERE owner = \'" + str(user) + "\' AND item = \'" + word.replace("\'", "") + "\'").fetchall()\n']], 'Strip quotes')],
              accept=[([[A_NEW, '    return tokens[token] if token in tokens else None\n']], 'Membership')]),
]
