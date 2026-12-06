"""engineer-db-storage: every step is a coding step (issue #12, 2026-12-06).

The 18 judgment choices and 2 term fills (functional dependency, candidate key, 1NF-5NF, lossless
decomposition, join dependency, logical vs physical design, index cost, query plans, denormalization,
views, functions vs procedures, triggers, failure scope) become one-line edits in small Python models or
real SQLite runs (`sqlite3`: index, EXPLAIN QUERY PLAN, view, user function, trigger, rollback). The
output prints the term next to the result. The final challenge (three typed answers: 2NF, product_id,
trigger) now finds the partial dependency, builds the product_id index and the qty trigger in one
program. Prepared cases rerun with other rows, keys and dependencies, so typed answers fail."""
from _kit import Script, code_step, one_line_step

PRD_SCOPE = ['5챕터·5단원·19스텝으로 같은 주문·재고 자료를 점진적으로 바꿔요.',
             '정규화(함수 종속·후보키·1NF~5NF·무손실 분해)는 작은 Python 모델로, 인덱스·실행 계획·뷰·함수·트리거·되돌리기는 실제 SQLite로 한 줄을 고쳐 실행해요.']
PRD_GRADING = ['모든 스텝: 시작 코드는 실패하고 정답은 통과해요. 실제 Python·SQLite로 실행하고 준비 값을 바꾼 사례로 다시 실행해, 결과를 적은 답과 흔한 실수를 거절해요.',
               '마지막 도전: 다른 주문 자료로도 부분 종속·product_id 선두 인덱스·수량 변경 트리거를 함께 확인해요.']


def edit(before, after):
    return f'`{before.strip()}`를 `{after.strip()}`로 고치세요.'


def swap(after, wrong, label):
    return ([[after, wrong]], label)


d1 = ('# 오늘 표에 있는 상품이에요.\ntoday = [{"상품": "P1", "이름": "펜"}, {"상품": "P2", "이름": "펜"}]\n'
      '# 업무 규칙이 허용하는 합법 자료예요. 새 상품은 다른 이름을 가질 수 있어요.\n'
      'legal = [{"상품": "P1", "이름": "펜"}, {"상품": "P2", "이름": "펜"}, {"상품": "P3", "이름": "노트"}]\n'
      '# 이 줄을 고쳐 오늘 표가 아니라 업무 규칙이 허용하는 모든 자료(legal)로 판단하세요.\nrows = today\n'
      'names = {row["이름"] for row in rows}\nprint("확인한 행 수:", len(rows))\nprint("모든 상품의 이름이 같다는 종속:", len(names) == 1)\n')
d2 = ('from itertools import combinations\n\n'
      'rows = [{"주문": 1, "상품": "P1", "수량": 2, "메모": "a"}, {"주문": 1, "상품": "P2", "수량": 1, "메모": "b"},\n'
      '        {"주문": 2, "상품": "P1", "수량": 5, "메모": "c"}]\n'
      'key = ("주문", "상품", "메모")\n\n\n'
      'def determines(cols):\n    # 이 열 묶음의 값이 행마다 다르면 묶음이 행 전체(모든 열)를 결정해요.\n'
      '    return len({tuple(row[c] for c in cols) for row in rows}) == len(rows)\n\n\n'
      'superkey = determines(key)\n'
      '# 이 줄을 고쳐 열을 하나 뺀 묶음 중 하나라도 모든 열을 결정하면 후보키가 아니라고 판단하세요.\ncandidate = superkey\n'
      'print("슈퍼키:", superkey)\nprint("후보키:", candidate)\n')
d3 = ('orders = [{"주문": 1, "상품": "펜,노트"}, {"주문": 2, "상품": "지우개"}]\norder_items = []\nfor order in orders:\n'
      '    # 이 줄을 고쳐 상품 칸을 쉼표로 나눠 상품 하나마다 한 행을 만드세요.\n    order_items.append((order["주문"], order["상품"]))\n'
      'print("1NF 주문상품 행:", order_items)\nprint("노트를 산 주문:", [o for o, item in order_items if item == "노트"])\n')
d4 = ('# (주문, 상품, 상품명, 수량)이에요. 키는 (주문, 상품)이에요.\n'
      'order_items = [(1, "P1", "펜", 2), (2, "P1", "펜", 5), (2, "P2", "노트", 1)]\n'
      '# 이 줄을 고쳐 상품명을 상품 키(product)만으로 찾는 상품 표를 만드세요.\n'
      'products = {order: name for order, product, name, qty in order_items}\n'
      'items = [(order, product, qty) for order, product, name, qty in order_items]\n'
      'print("2NF 상품 표:", products)\nprint("2NF 주문상품 표:", items)\n')
d5 = ('# (상품, 공급처, 공급처 전화)예요. 키는 상품이에요.\n'
      'rows = [("P1", "갑", "010-1"), ("P2", "갑", "010-1"), ("P3", "을", "010-2")]\n'
      'products = {product: supplier for product, supplier, phone in rows}\n'
      '# 이 줄을 고쳐 공급처 전화를 공급처 키로 모은 공급처 표를 만드세요.\n'
      'suppliers = {product: phone for product, supplier, phone in rows}\n'
      'print("3NF 상품 표:", products)\nprint("3NF 공급처 표:", suppliers)\n')
d6 = ('# 담당 규칙: P(상품)·R(지역) → M(담당자), M → R. 후보키는 PR과 PM이에요.\n'
      'fds = [("PR", "M"), ("M", "R")]\nkeys = ["PR", "PM"]\n\n\n'
      'def is_superkey(x):\n    return any(set(k) <= set(x) for k in keys)\n\n\n'
      'def is_prime(a):\n    return any(a in k for k in keys)\n\n\n'
      '# 3NF: 결정자가 슈퍼키이거나, 결정되는 열이 주요 속성이에요.\n'
      'third = all(is_superkey(x) or all(is_prime(a) for a in y) for x, y in fds)\n'
      '# 이 줄을 고쳐 BCNF는 모든 결정자가 슈퍼키일 때만 성립하게 하세요.\nbcnf = third\n'
      'print("3NF:", third)\nprint("BCNF:", bcnf)\nprint("최고 정규형:", "BCNF" if bcnf else "3NF" if third else "3NF 미만")\n')
d7 = ('# (상품 P, 공급처 S, 창고 W)예요. 공급처와 창고는 상품마다 독립으로 조합돼요.\n'
      'keys = ["PSW"]\n# 다치 종속 P↠S예요.\nmvds = [("P", "S")]\n'
      '# 함수 종속이 없어서 BCNF예요.\nbcnf = True\n'
      '# 이 줄을 고쳐 다치 종속의 결정자가 모두 슈퍼키일 때만 4NF로 판단하세요.\nfourth = True\n'
      'print("BCNF:", bcnf)\nprint("4NF:", fourth)\n')
d8 = ('# (공급처, 창고) 실제 납품이에요.\nrows = [("갑", "북"), ("을", "남")]\nreal = {tuple(row) for row in rows}\n'
      'suppliers = {s for s, w in real}\nwarehouses = {w for s, w in real}\n'
      '# 이 줄을 고쳐 공급처 표와 창고 표를 조인한 결과(모든 조합)를 만드세요.\njoined = set(real)\n'
      'print("가짜 조합:", sorted(joined - real))\nprint("무손실 분해:", joined == real)\n')
d9 = ('rows = [("a1", "b1", "c2"), ("a1", "b2", "c1"), ("a2", "b1", "c1"), ("a1", "b1", "c1")]\nreal = {tuple(row) for row in rows}\n'
      'ab = {(a, b) for a, b, c in real}\nbc = {(b, c) for a, b, c in real}\nac = {(a, c) for a, b, c in real}\n'
      '# 이 줄을 고쳐 세 투영 ab·bc·ac를 모두 자연 조인한 행을 만드세요.\n'
      'joined = {(a, b, c) for a, b in ab for b2, c in bc if b == b2}\n'
      'print("조인한 행 수:", len(joined))\nprint("조인 종속 *(AB, BC, AC) 성립:", joined == real)\n')
d10 = ('# 세 열 전체가 후보키예요.\nkeys = ["ABC"]\n# 조인 종속 *(AB, BC, AC)의 성분이에요.\njd = ["AB", "BC", "AC"]\n\n\n'
       'def superkey(cols):\n    return any(set(k) <= set(cols) for k in keys)\n\n\n'
       '# 이 줄을 고쳐 조인 종속의 모든 성분이 슈퍼키일 때만 후보키로 설명된다고 판단하세요.\nimplied = True\n'
       'print("성분별 슈퍼키:", [superkey(part) for part in jd])\nprint("5NF:", implied)\n')
DB = ('import sqlite3\n\ndb = sqlite3.connect(":memory:")\ndb.execute("CREATE TABLE products(id INTEGER PRIMARY KEY, name TEXT, price INTEGER)")\n'
      'rows = [(1, "펜", 300), (2, "노트", 1200), (3, "지우개", 300)]\ndb.executemany("INSERT INTO products VALUES(?, ?, ?)", rows)\n')
d11 = (DB + 'query = "SELECT name FROM products WHERE price = 300 ORDER BY id"\nbefore = db.execute(query).fetchall()\n'
       '# 이 줄을 고쳐 price 열에 인덱스 idx_price를 만드세요.\ndb.execute("SELECT 1")\n'
       'after = db.execute(query).fetchall()\nplan = db.execute("EXPLAIN QUERY PLAN " + query).fetchall()[0][-1]\n'
       'print("조회 결과 같음:", before == after)\nprint("인덱스로 찾음:", "USING INDEX idx_price" in plan)\n')
d12 = ('# 열마다 하루 조회 횟수예요.\nqueries = {"price": 120, "name": 3, "memo": 0}\n# 하루 변경 횟수예요. 인덱스마다 변경 100번에 1만큼 유지 비용이 든다고 봐요.\nwrites = 500\n'
       '# 이 줄을 고쳐 조회 횟수가 유지 비용(writes // 100)보다 큰 열만 고르세요.\nchosen = list(queries)\n'
       'print("유지 비용:", writes // 100)\nprint("인덱스를 만들 열:", chosen)\n')
d13 = (DB + 'db.execute("CREATE INDEX idx_name ON products(name)")\n# 결과는 맞지만 느린 조회예요.\n'
       'query = "SELECT id FROM products WHERE lower(name) = \'펜\'"\nprint("결과:", db.execute(query).fetchall())\n'
       '# 이 줄을 고쳐 EXPLAIN QUERY PLAN으로 같은 조회의 실행 계획을 읽으세요.\ndetail = ""\n'
       'print("전체 훑기(SCAN):", detail.startswith("SCAN"))\nprint("idx_name 인덱스 사용:", "idx_name" in detail)\n')
d14 = ('items = [{"order": "A", "qty": 2}, {"order": "A", "qty": 3}, {"order": "B", "qty": 1}]\n'
       '# 역정규화로 주문별 합계를 따로 저장했어요.\ntotals = {"A": 5, "B": 1}\n\n\n'
       'def change_qty(index, qty):\n    old = items[index]["qty"]\n    items[index]["qty"] = qty\n'
       '    # 이 줄을 고쳐 저장한 합계도 같은 변경만큼 고치세요.\n    pass\n\n\n'
       'change_qty(0, 4)\nfor order in totals:\n    real = sum(item["qty"] for item in items if item["order"] == order)\n'
       '    print(order, "저장한 합계:", totals[order], "다시 계산한 합계:", real)\n')
d15 = ('import sqlite3\n\ndb = sqlite3.connect(":memory:")\ndb.execute("CREATE TABLE stocks(name TEXT, qty INTEGER)")\n'
       'rows = [("펜", 5), ("노트", 2)]\ndb.executemany("INSERT INTO stocks VALUES(?, ?)", rows)\n'
       '# 이 줄을 고쳐 복사 표 대신 기본 표를 읽는 뷰(CREATE VIEW)로 만드세요.\n'
       'db.execute("CREATE TABLE stock_view AS SELECT name, qty FROM stocks")\n'
       'changed = "펜"\ndb.execute("UPDATE stocks SET qty = 0 WHERE name = ?", (changed,))\n'
       'print("기본 표:", db.execute("SELECT * FROM stocks").fetchall())\nprint("stock_view:", db.execute("SELECT * FROM stock_view").fetchall())\n')
d16 = ('import sqlite3\n\ndb = sqlite3.connect(":memory:")\ndb.execute("CREATE TABLE stocks(name TEXT, price INTEGER, qty INTEGER)")\n'
       'rows = [("펜", 300, 5), ("노트", 1200, 2)]\ndb.executemany("INSERT INTO stocks VALUES(?, ?, ?)", rows)\n'
       '# 함수: 값을 돌려줘서 SELECT 같은 식 안에서 불러요.\ndb.create_function("with_tax", 1, lambda price: price * 11 // 10)\n\n\n'
       'def restock(name, qty):\n    # 프로시저: 값을 돌려주지 않고 따로 호출해 작업을 해요. PostgreSQL에서는 CALL restock(...)이에요.\n'
       '    db.execute("UPDATE stocks SET qty = qty + ? WHERE name = ?", (qty, name))\n\n\n'
       'restock("펜", 3)\n# 이 줄을 고쳐 SELECT 식 안에서 with_tax(price)를 불러 세금 포함 가격을 구하세요.\n'
       'prices = db.execute("SELECT name, price FROM stocks").fetchall()\n'
       'print("세금 포함 가격:", prices)\nprint("재고:", db.execute("SELECT name, qty FROM stocks").fetchall())\n')
d17 = ('import sqlite3\n\ndb = sqlite3.connect(":memory:")\ndb.execute("CREATE TABLE stocks(name TEXT, qty INTEGER)")\n'
       'db.execute("CREATE TABLE logs(name TEXT)")\n'
       '# 이 줄을 고쳐 stocks에 행이 삽입될 때마다 logs에 이름을 남기는 트리거로 만드세요.\n'
       'db.execute("CREATE TRIGGER log_stock AFTER UPDATE ON stocks FOR EACH ROW BEGIN INSERT INTO logs VALUES(NEW.name); END")\n'
       'rows = [("펜", 5), ("노트", 2)]\ndb.executemany("INSERT INTO stocks VALUES(?, ?)", rows)\n'
       'print("삽입한 행:", len(rows))\nprint("변경 기록:", db.execute("SELECT name FROM logs").fetchall())\n')
d18 = ('import sqlite3\n\ndb = sqlite3.connect(":memory:")\ndb.execute("CREATE TABLE stocks(name TEXT, qty INTEGER)")\n'
       'db.execute("CREATE TABLE logs(name TEXT, qty INTEGER CHECK(qty >= 0))")\n'
       'db.execute("CREATE TRIGGER audit AFTER INSERT ON stocks FOR EACH ROW BEGIN INSERT INTO logs VALUES(NEW.name, NEW.qty); END")\n'
       'db.commit()\n# 한 번에 들어와야 하는 입고 묶음이에요. 하나라도 실패하면 묶음 전체를 넣지 않는 것이 업무 규칙이에요.\n'
       'batch = [("펜", 5), ("노트", -1)]\ntry:\n    for row in batch:\n        db.execute("INSERT INTO stocks VALUES(?, ?)", row)\n    db.commit()\n'
       'except sqlite3.IntegrityError as error:\n    print("기록 실패:", error)\n    # 이 줄을 고쳐 묶음 전체를 되돌리세요.\n    pass\n'
       'print("재고 행:", db.execute("SELECT * FROM stocks").fetchall())\nprint("기록 행:", db.execute("SELECT * FROM logs").fetchall())\n')

T17_OLD = 'db.execute("CREATE TRIGGER log_stock AFTER UPDATE ON stocks FOR EACH ROW BEGIN INSERT INTO logs VALUES(NEW.name); END")\n'
T17_NEW = T17_OLD.replace('AFTER UPDATE', 'AFTER INSERT')

c19 = '''import sqlite3

db = sqlite3.connect(":memory:")
db.execute("CREATE TABLE order_details(order_id INTEGER, product_id TEXT, product_name TEXT, qty INTEGER, PRIMARY KEY(order_id, product_id))")
db.execute("CREATE TABLE audit(order_id INTEGER, product_id TEXT, old_qty INTEGER, new_qty INTEGER)")
rows = [(1, "P1", "펜", 2), (2, "P1", "펜", 5), (2, "P2", "노트", 1)]
db.executemany("INSERT INTO order_details VALUES(?, ?, ?, ?)", rows)


def depends_on(cols):
    # cols 값이 같은 행끼리 product_name도 같은지 확인해요.
    seen = {}
    for order_id, product_id, name, qty in rows:
        value = {"order_id": order_id, "product_id": product_id}
        if seen.setdefault(tuple(value[c] for c in cols), name) != name:
            return False
    return True


# 1) 이 줄을 고쳐 키의 일부인 product_id만으로 product_name이 정해지는지 확인하세요.
partial = depends_on(["order_id"])
print("부분 종속:", partial, "→ 위반하는 정규형:", "2NF" if partial else "없음")
# 2) 이 줄을 고쳐 product_id를 선두 열로 둔 인덱스를 만드세요.
db.execute("CREATE INDEX idx_detail ON order_details(order_id, product_id)")
plan = db.execute("EXPLAIN QUERY PLAN SELECT qty FROM order_details WHERE product_id = 'P1'").fetchall()[0][-1]
print("product_id 검색에 인덱스 사용:", "USING INDEX idx_detail" in plan)
# 3) 이 줄을 고쳐 수량이 바뀐 행마다 감사 행을 남기는 트리거(AFTER UPDATE OF qty)로 만드세요.
db.execute("CREATE TRIGGER audit_qty AFTER INSERT ON order_details FOR EACH ROW BEGIN INSERT INTO audit VALUES(NEW.order_id, NEW.product_id, NULL, NEW.qty); END")
db.execute("UPDATE order_details SET qty = qty + 1 WHERE product_id = 'P1'")
print("감사 기록:", db.execute("SELECT * FROM audit ORDER BY order_id").fetchall())
'''
P_OLD, P_NEW = 'partial = depends_on(["order_id"])\n', 'partial = depends_on(["product_id"])\n'
I_OLD = 'db.execute("CREATE INDEX idx_detail ON order_details(order_id, product_id)")\n'
I_NEW = 'db.execute("CREATE INDEX idx_detail ON order_details(product_id)")\n'
T_OLD = ('db.execute("CREATE TRIGGER audit_qty AFTER INSERT ON order_details FOR EACH ROW BEGIN INSERT INTO audit '
         'VALUES(NEW.order_id, NEW.product_id, NULL, NEW.qty); END")\n')
T_NEW = ('db.execute("CREATE TRIGGER audit_qty AFTER UPDATE OF qty ON order_details FOR EACH ROW BEGIN INSERT INTO audit '
         'VALUES(NEW.order_id, NEW.product_id, OLD.qty, NEW.qty); END")\n')
c19_sol = (c19.replace(P_OLD, '# 키 (order_id, product_id)의 일부인 product_id만으로 정해지면 부분 종속이고, 2NF를 어겨요.\n' + P_NEW)
           .replace(I_OLD, '# WHERE product_id = ? 검색은 product_id가 맨 앞에 있는 인덱스를 써요.\n' + I_NEW)
           .replace(T_OLD, '# 트리거는 행 변경 사건(UPDATE OF qty)에 자동으로 반응해요. OLD는 바뀌기 전, NEW는 바뀐 뒤 값이에요.\n' + T_NEW))
x19 = (Script(c19)
       .say('마지막 도전이에요. 주문 표의 부분 종속, 검색 인덱스, 감사 트리거를 한 프로그램에서 고쳐요.',
            'text:주문 표의 부분 종속, 검색 인덱스, 감사 트리거를 한 프로그램에서 고쳐요.')
       .run('print("부분 종속', 'print("감사')
       .say('세 줄 모두 아직 틀렸어요. 부분 종속은 없음, 인덱스는 안 쓰고, 감사 기록도 비어 있어요.', 'output')
       .patch(P_OLD, P_NEW, 'order_id 대신 product_id로 상품명이 정해지는지 봐요.')
       .run('print("부분 종속', 'print("부분 종속')
       .say('부분 종속이 True예요. 키 일부인 product_id만으로 상품명이 정해져서 2NF를 어겨요.', 'output')
       .patch(I_OLD, I_NEW, '인덱스의 선두 열을 product_id로 바꿔요.')
       .run('print("product_id', 'print("product_id')
       .say('product_id 검색이 이제 인덱스를 써요.', 'output')
       .patch(T_OLD, T_NEW, '트리거 사건을 AFTER UPDATE OF qty로 바꾸고 이전 수량도 남겨요.')
       .run('print("감사', 'print("감사')
       .say('P1이 든 두 행이 바뀌었고, 감사 기록도 두 행이에요. 2에서 3, 5에서 6이죠.', 'output')
       .say('조심하세요. 복합 키 (order_id, product_id) 인덱스는 order_id가 맨 앞이라, product_id만으로 찾을 때는 쓰이지 않아요.',
            'code:order_details(product_id)'))

SPECS = [
    one_line_step('stp_c43f84ae-7add-4a3f-aa5f-aa759e228427', '함수 종속을 업무 규칙의 자료로 판단하세요',
                  '함수 종속은 오늘 표가 아니라 업무 규칙이 허용하는 모든 자료에서 성립해야 함을 코드로 확인해요.',
                  '자, 상품 표를 설계해요. 오늘 표에는 두 상품의 이름이 우연히 같아요.\n\n'
                  '함수 종속 X→Y는 "X 값이 같으면 Y 값도 같다"는 업무 규칙이에요. 지금 표에서 한 번 성립했다고 규칙이 되지는 않아요. '
                  'legal은 업무 규칙이 허용하는 자료예요.',
                  'rows 줄을 고쳐 오늘 표가 아니라 업무 규칙이 허용하는 모든 자료(legal)로 판단하세요. 채점은 다른 자료로도 실행해요.',
                  d1, 'rows = today\n', 'rows = legal\n',
                  ['종속은 합법인 모든 자료에서 성립해야 해요. 오늘 표의 우연한 일치는 근거가 아니에요.'],
                  ('함수 종속을 무엇으로 판단하는지 확인하는 문제예요.', '오늘 표 두 행만 보면 모든 이름이 같다는 종속이 True예요.',
                   'today 대신 legal로 판단해요.', '세 행을 보니 False예요. 노트라는 다른 이름이 합법이거든요.',
                   '조심하세요. 지금 표에서 값이 같다고 종속으로 정하면 새 상품을 넣을 때 규칙이 깨져요.'),
                  edit('rows = today', 'rows = legal'), 'rows = legal',
                  '이 스텝의 실제 실수(현재 표만 보고 종속을 정하기)와 그 결과를 정확히 말해요.',
                  cases=[{'today': [{'상품': 'P1', '이름': '컵'}], 'legal': [{'상품': 'P1', '이름': '컵'}, {'상품': 'P2', '이름': '컵'}]},
                         {'today': [{'상품': 'P1', '이름': '펜'}, {'상품': 'P2', '이름': '펜'}], 'legal': [{'상품': 'P1', '이름': '펜'}, {'상품': 'P2', '이름': '자'}]}],
                  reject=[swap('rows = legal\n', 'rows = []\n', 'Checking no rows')],
                  accept=[swap('rows = legal\n', 'rows = list(legal)\n', 'Copy of legal')]),
    one_line_step('stp_61b21eb9-90a3-4ea4-a415-0178caa68de6', '후보키의 최소성을 코드로 확인하세요',
                  '후보키는 모든 열을 결정하는 최소 묶음(최소 슈퍼키)임을 코드로 확인해요.',
                  '주문상품 표예요. (주문, 상품)이 모든 열을 결정해요.\n\n'
                  '슈퍼키는 모든 열을 결정하는 열 묶음이에요. 후보키는 그중 열을 하나라도 빼면 더는 결정하지 못하는 최소 묶음이에요. '
                  '`combinations(key, n)`은 key에서 n개를 고른 묶음을 차례로 만들어요.',
                  'candidate 줄을 고쳐 열을 하나 뺀 묶음 중 하나라도 모든 열을 결정하면 후보키가 아니라고 판단하세요. 채점은 다른 열 묶음으로도 실행해요.',
                  d2, 'candidate = superkey\n', 'candidate = superkey and not any(determines(sub) for sub in combinations(key, len(key) - 1))\n',
                  ['하나를 뺀 묶음이 여전히 결정하면, 뺀 열은 필요 없는 열이에요.'],
                  ('후보키의 최소성을 확인하는 문제예요.', '슈퍼키와 후보키가 둘 다 True예요. 최소인지 확인하지 않았거든요.',
                   '열을 하나 뺀 묶음들도 결정하는지 확인해요.', '후보키가 False예요. 메모를 빼도 (주문, 상품)이 결정하죠.',
                   '조심하세요. 첫 열 하나만 빼 보면 다른 열이 불필요한 경우를 놓쳐요. 모든 경우를 확인해야 해요.'),
                  edit('candidate = superkey', 'candidate = superkey and not any(determines(sub) for sub in combinations(key, len(key) - 1))'),
                  'combinations(key, len(key) - 1)',
                  '이 스텝의 실제 실수(첫 열만 빼서 확인하기)와 그 결과를 정확히 말해요.',
                  first='print("슈퍼키', last='print("후보키',
                  cases=[{'key': ['주문', '상품']}, {'key': ['주문', '상품', '수량']}],
                  reject=[swap('candidate = superkey and not any(determines(sub) for sub in combinations(key, len(key) - 1))\n',
                               'candidate = superkey and not determines(key[:1])\n', 'Dropping only the first column')],
                  accept=[swap('candidate = superkey and not any(determines(sub) for sub in combinations(key, len(key) - 1))\n',
                               'candidate = superkey and all(not determines([c for c in key if c != drop]) for drop in key)\n', 'Dropping each column')]),
    one_line_step('stp_74b23a81-a420-4f73-a549-fe4dce49d929', '한 칸의 상품 목록을 1NF 행으로 나누세요',
                  '한 칸에 값 하나만 두는 1NF로 반복 항목을 행으로 나눠요.',
                  '주문 표의 상품 칸에 여러 상품이 쉼표로 이어져 있어요. 상품을 하나씩 조회·참조해야 해요.\n\n'
                  '1NF는 한 칸에 더 나눌 수 없는 값 하나만 두는 상태예요. 목록은 주문상품 한 행에 상품 하나씩 나눠 담아요. '
                  '`extend`는 여러 항목을 목록에 한 번에 더해요.',
                  'order_items 줄을 고쳐 상품 칸을 쉼표로 나눠 상품 하나마다 한 행을 만드세요. 채점은 다른 주문으로도 실행해요.',
                  d3, '    order_items.append((order["주문"], order["상품"]))\n',
                  '    order_items.extend((order["주문"], item) for item in order["상품"].split(","))\n',
                  ['split(",")로 나눈 상품마다 (주문, 상품) 한 행을 더해요.'],
                  ('한 칸의 목록을 1NF 행으로 나누는 문제예요.', '노트를 산 주문이 비어 있어요. 노트가 "펜,노트" 칸 안에 숨어 있거든요.',
                   'split으로 나눠 상품마다 한 행을 더해요.', '이제 주문 1의 노트가 따로 한 행이라 바로 찾아요.',
                   '조심하세요. split한 목록을 한 칸에 그대로 넣으면 여전히 한 칸에 여러 값이에요.'),
                  edit('order_items.append((order["주문"], order["상품"]))', 'order_items.extend((order["주문"], item) for item in order["상품"].split(","))'),
                  'order["상품"].split(",")',
                  '이 스텝의 실제 실수(나눈 목록을 한 칸에 넣기)와 그 결과를 정확히 말해요.',
                  first='print("1NF', last='print("노트',
                  cases=[{'orders': [{'주문': 7, '상품': '노트'}, {'주문': 8, '상품': '자,노트,펜'}]}],
                  reject=[swap('    order_items.extend((order["주문"], item) for item in order["상품"].split(","))\n',
                               '    order_items.append((order["주문"], order["상품"].split(",")))\n', 'A list in one cell')],
                  accept=[swap('    order_items.extend((order["주문"], item) for item in order["상품"].split(","))\n',
                               '    for item in order["상품"].split(","):\n        order_items.append((order["주문"], item))\n', 'Inner loop')]),
    one_line_step('stp_bbff1957-e210-4476-8740-a892bad7630b', '부분 종속을 2NF 상품 표로 나누세요',
                  '복합 키 일부에만 종속된 상품명을 상품 표로 분리해 2NF를 만들어요.',
                  '주문상품 표의 키는 (주문, 상품)이에요. 상품명은 같은 상품마다 반복돼요.\n\n'
                  '후보키에 들어가는 열은 주요 속성, 그 밖은 비주요 속성이에요. 비주요 속성이 복합 키의 일부에만 결정되면 부분 종속이에요. '
                  '이를 없앤 상태가 2NF예요. 상품명은 상품만으로 정해져요.',
                  'products 줄을 고쳐 상품명을 상품 키(product)만으로 찾는 상품 표를 만드세요. 채점은 다른 주문상품으로도 실행해요.',
                  d4, 'products = {order: name for order, product, name, qty in order_items}\n',
                  'products = {product: name for order, product, name, qty in order_items}\n',
                  ['상품명을 결정하는 것은 상품 키예요. 주문 키로 묶으면 상품명이 덮어써져요.'],
                  ('부분 종속을 상품 표로 분리하는 문제예요.', '상품 표가 주문 번호로 묶여 2번 주문은 노트만 남았어요.',
                   '키를 order에서 product로 바꿔요.', 'P1은 펜, P2는 노트예요. 상품명이 상품마다 한 번만 있어요.',
                   '조심하세요. 상품명을 주문 표로 옮기면 한 주문의 여러 상품 이름이 서로 덮어써져요.'),
                  edit('{order: name', '{product: name'), '{product: name for',
                  '이 스텝의 실제 실수(상품명을 주문 키로 옮기기)와 그 결과를 정확히 말해요.',
                  first='print("2NF 상품', last='print("2NF 주문',
                  cases=[{'order_items': [[5, 'P7', '자', 1], [6, 'P8', '컵', 2], [6, 'P7', '자', 3]]}],
                  reject=[swap('products = {product: name for order, product, name, qty in order_items}\n',
                               'products = {"P1": "펜", "P2": "노트"}\n', 'Typing the table')],
                  accept=[swap('products = {product: name for order, product, name, qty in order_items}\n',
                               'products = dict((product, name) for order, product, name, qty in order_items)\n', 'dict()')]),
    one_line_step('stp_52ada6be-e387-42b4-9694-35deb902e0ff', '이행 종속을 3NF 공급처 표로 나누세요',
                  '키가 아닌 열을 거쳐 정해지는 이행 종속을 공급처 표로 분리해 3NF를 만들어요.',
                  '상품 표의 키는 상품이에요. 상품→공급처, 공급처→전화예요.\n\n'
                  '이행 종속은 키가 아닌 열(공급처)을 거쳐 정해지는 종속이에요. 3NF는 모든 비자명 종속 X→A에서 X가 슈퍼키이거나 A가 주요 속성인 상태예요. '
                  '전화는 공급처 표로 모아요.',
                  'suppliers 줄을 고쳐 공급처 전화를 공급처 키로 모은 공급처 표를 만드세요. 채점은 다른 상품으로도 실행해요.',
                  d5, 'suppliers = {product: phone for product, supplier, phone in rows}\n',
                  'suppliers = {supplier: phone for product, supplier, phone in rows}\n',
                  ['전화는 공급처가 정해요. 공급처 키로 모으면 같은 전화가 한 번만 남아요.'],
                  ('이행 종속을 공급처 표로 나누는 문제예요.', '공급처 표가 상품마다 전화를 복제해서 갑의 전화가 두 번 있어요.',
                   '키를 product에서 supplier로 바꿔요.', '갑과 을의 전화가 한 번씩만 남았어요.',
                   '조심하세요. 상품마다 전화를 복제하면 공급처 전화가 바뀔 때 일부 행만 고쳐지는 갱신 이상이 생겨요.'),
                  edit('{product: phone', '{supplier: phone'), '{supplier: phone for',
                  '이 스텝의 실제 실수(상품마다 전화를 복제하기)와 그 결과를 정확히 말해요.',
                  first='print("3NF 상품', last='print("3NF 공급처',
                  cases=[{'rows': [['P5', '병', '02-9'], ['P6', '병', '02-9']]}],
                  reject=[swap('suppliers = {supplier: phone for product, supplier, phone in rows}\n',
                               'suppliers = {"갑": "010-1", "을": "010-2"}\n', 'Typing the table')],
                  accept=[swap('suppliers = {supplier: phone for product, supplier, phone in rows}\n',
                               'suppliers = dict((supplier, phone) for product, supplier, phone in rows)\n', 'dict()')]),
    one_line_step('stp_80bb8d8d-62cc-4ac9-a3a4-548673872d25', 'BCNF가 3NF의 예외를 허용하지 않게 하세요',
                  'BCNF는 모든 결정자가 슈퍼키여야 하고, 3NF의 주요 속성 예외를 허용하지 않음을 코드로 확인해요.',
                  '담당 규칙은 PR→M, M→R이에요. 후보키는 PR과 PM이에요.\n\n'
                  'BCNF는 모든 비자명 함수 종속의 결정자 X가 슈퍼키인 상태예요. 3NF는 결정되는 열이 주요 속성이면 예외로 허용해요. BCNF는 허용하지 않아요.',
                  'bcnf 줄을 고쳐 BCNF는 모든 결정자가 슈퍼키일 때만 성립하게 하세요. 채점은 다른 종속으로도 실행해요.',
                  d6, 'bcnf = third\n', 'bcnf = all(is_superkey(x) for x, y in fds)\n',
                  ['BCNF는 결정자가 슈퍼키인지만 봐요. 주요 속성 예외가 없어요.'],
                  ('3NF와 BCNF를 구별하는 문제예요.', 'BCNF도 True라 최고 정규형이 BCNF로 나왔어요. 3NF 결과를 그대로 썼거든요.',
                   '모든 결정자가 슈퍼키인지 확인해요.', 'BCNF가 False라 최고 정규형은 3NF예요. M은 슈퍼키가 아니죠.',
                   '조심하세요. 첫 규칙만 보면 PR은 슈퍼키라 BCNF로 잘못 판단해요. 모든 종속을 확인해야 해요.'),
                  edit('bcnf = third', 'bcnf = all(is_superkey(x) for x, y in fds)'), 'all(is_superkey(x) for x, y in fds)',
                  '이 스텝의 실제 실수(첫 종속만 확인하기)와 그 결과를 정확히 말해요.',
                  first='print("3NF', last='print("최고',
                  cases=[{'fds': [['P', 'M']], 'keys': ['P']}, {'fds': [['AB', 'C'], ['C', 'B']], 'keys': ['AB', 'AC']}],
                  reject=[swap('bcnf = all(is_superkey(x) for x, y in fds)\n', 'bcnf = all(is_superkey(x) for x, y in fds[:1])\n', 'Checking only the first rule')],
                  accept=[swap('bcnf = all(is_superkey(x) for x, y in fds)\n', 'bcnf = not any(not is_superkey(x) for x, _ in fds)\n', 'not any')]),
    one_line_step('stp_e31bcad8-60e8-44b2-84cf-f129acd44f2e', '다치 종속으로 4NF를 판단하세요',
                  '4NF는 비자명 다치 종속의 결정자가 슈퍼키인 상태이고, BCNF여도 어길 수 있음을 코드로 확인해요.',
                  '상품 P마다 공급처 S와 창고 W가 독립으로 조합돼요. 세 열 전체가 후보키라 함수 종속은 없어요(BCNF).\n\n'
                  'P↠S는 P가 정해지면 S의 집합이 W와 상관없이 정해진다는 다치 종속이에요. 4NF는 모든 비자명 다치 종속의 결정자가 슈퍼키인 상태예요.',
                  'fourth 줄을 고쳐 다치 종속의 결정자가 모두 슈퍼키일 때만 4NF로 판단하세요. 채점은 다른 키로도 실행해요.',
                  d7, 'fourth = True\n', 'fourth = all(any(set(k) <= set(x) for k in keys) for x, y in mvds)\n',
                  ['결정자 P가 후보키 PSW를 품지 않으니 슈퍼키가 아니에요.'],
                  ('다치 종속으로 4NF를 판단하는 문제예요.', 'BCNF와 4NF가 둘 다 True예요. 4NF 조건을 보지 않았어요.',
                   '다치 종속의 결정자가 슈퍼키인지 확인해요.', '4NF가 False예요. BCNF여도 다치 종속 P↠S가 4NF를 어기죠.',
                   '조심하세요. BCNF면 4NF라고 bcnf 값을 그대로 쓰면 독립 조합의 중복을 놓쳐요.'),
                  edit('fourth = True', 'fourth = all(any(set(k) <= set(x) for k in keys) for x, y in mvds)'), 'for x, y in mvds)',
                  '이 스텝의 실제 실수(BCNF 결과를 4NF로 쓰기)와 그 결과를 정확히 말해요.',
                  first='print("BCNF', last='print("4NF',
                  cases=[{'keys': ['P'], 'mvds': [['P', 'S']]}, {'keys': ['PS'], 'mvds': [['P', 'W']]}],
                  reject=[swap('fourth = all(any(set(k) <= set(x) for k in keys) for x, y in mvds)\n', 'fourth = bcnf\n', 'BCNF implies 4NF')],
                  accept=[swap('fourth = all(any(set(k) <= set(x) for k in keys) for x, y in mvds)\n',
                               'fourth = not any(not any(set(k) <= set(x) for k in keys) for x, _ in mvds)\n', 'not any')]),
    one_line_step('stp_8988c332-4701-4090-966e-db888f9baaca', '분해한 표를 조인해 가짜 조합을 찾으세요',
                  '나눈 표를 다시 조인해 원래 행만 나오는지 확인하는 무손실 분해를 코드로 써요.',
                  '갑은 북 창고에만, 을은 남 창고에만 납품해요. 공급처 표와 창고 표로 따로 나눴어요.\n\n'
                  '무손실 분해는 나눈 표들을 다시 조인했을 때 원래 행이 정확히 나오는 분해예요. 없던 행(가짜 조합)이 생기면 무손실이 아니에요. '
                  '공통 열이 없는 두 표의 조인은 모든 조합이에요.',
                  'joined 줄을 고쳐 공급처 표와 창고 표를 조인한 결과(모든 조합)를 만드세요. 채점은 다른 납품 자료로도 실행해요.',
                  d8, 'joined = set(real)\n', 'joined = {(s, w) for s in suppliers for w in warehouses}\n',
                  ['공통 열이 없으니 공급처마다 모든 창고와 짝지어져요.'],
                  ('분해한 표를 다시 조인해 보는 문제예요.', '가짜 조합이 없고 무손실로 나왔어요. 조인하지 않고 원래 행을 그대로 썼거든요.',
                   '두 표의 모든 조합을 만들어요.', '갑·남과 을·북이라는 가짜 조합이 생겨 무손실이 아니에요.',
                   '조심하세요. 원래 행이 조인 결과에 들어 있기만 하면 된다고 보면 가짜 조합을 놓쳐요.'),
                  edit('joined = set(real)', 'joined = {(s, w) for s in suppliers for w in warehouses}'), 'for s in suppliers for w in warehouses',
                  '이 스텝의 실제 실수(원래 행 포함만 확인하기)와 그 결과를 정확히 말해요.',
                  first='print("가짜', last='print("무손실',
                  cases=[{'rows': [['갑', '북'], ['갑', '남']]}, {'rows': [['병', '동'], ['정', '서'], ['병', '서']]}],
                  reject=[swap('joined = {(s, w) for s in suppliers for w in warehouses}\n',
                               'joined = {("갑", "북"), ("갑", "남"), ("을", "북"), ("을", "남")}\n', 'Typing the combinations')],
                  accept=[swap('joined = {(s, w) for s in suppliers for w in warehouses}\n',
                               'import itertools\njoined = set(itertools.product(suppliers, warehouses))\n', 'itertools.product')]),
    one_line_step('stp_6ee16337-e33b-4253-95c3-8631f7efacf1', '세 투영을 조인해 조인 종속을 확인하세요',
                  '조인 종속(JD)은 여러 투영을 자연 조인하면 원래 자료가 복원된다는 제약임을 코드로 확인해요.',
                  'R(A,B,C)를 AB·BC·AC 세 투영으로 나눴어요.\n\n'
                  '조인 종속(join dependency, JD)은 관계를 몇 개로 투영한 뒤 자연 조인하면 모든 합법적 자료가 원래대로 복원된다는 제약이에요. '
                  '2개로 나누는 다치 종속을 3개 이상으로 넓힌 개념이에요. 표기는 *(AB, BC, AC)예요.',
                  'joined 줄을 고쳐 세 투영 ab·bc·ac를 모두 자연 조인한 행을 만드세요. 채점은 다른 자료로도 실행해요.',
                  d9, 'joined = {(a, b, c) for a, b in ab for b2, c in bc if b == b2}\n',
                  'joined = {(a, b, c) for a, b in ab for b2, c in bc if b == b2 and (a, c) in ac}\n',
                  ['AB와 BC를 B로 잇고, 그 결과의 (A, C)가 AC 투영에도 있어야 해요.'],
                  ('세 투영의 조인으로 조인 종속을 확인하는 문제예요.', '두 투영만 조인하니 5행이 나와 성립하지 않아요.',
                   'AC 투영과도 맞는 행만 남겨요.', '4행이 남아 원래 자료와 같아요. 조인 종속이 성립하죠.',
                   '조심하세요. 두 투영만 조인하면 셋으로 나눠야 복원되는 자료를 무손실이 아니라고 잘못 판단해요.'),
                  edit('if b == b2}', 'if b == b2 and (a, c) in ac}'), '(a, c) in ac',
                  '이 스텝의 실제 실수(두 투영만 조인하기)와 그 결과를 정확히 말해요.',
                  first='print("조인한', last='print("조인 종속',
                  cases=[{'rows': [['a1', 'b1', 'c2'], ['a1', 'b2', 'c1'], ['a2', 'b1', 'c1']]}, {'rows': [['x', 'y', 'z']]}],
                  reject=[swap('joined = {(a, b, c) for a, b in ab for b2, c in bc if b == b2 and (a, c) in ac}\n', 'joined = set(real)\n', 'Skipping the join')],
                  accept=[swap('joined = {(a, b, c) for a, b in ab for b2, c in bc if b == b2 and (a, c) in ac}\n',
                               'joined = {(a, b, c) for a, b in ab for b2, c in bc for a2, c2 in ac if b == b2 and a == a2 and c == c2}\n', 'Three-way loop')]),
    one_line_step('stp_5baf1eb2-adb1-4e74-b8d3-31744de49508', '조인 종속이 후보키로 설명되는지로 5NF를 판단하세요',
                  '5NF는 모든 비자명 조인 종속이 후보키로부터 따라오는 상태임을 코드로 확인해요.',
                  '앞의 관계 R(A,B,C)는 세 열 전체가 후보키이고, 조인 종속 *(AB, BC, AC)가 있어요.\n\n'
                  '5NF(제5정규형, PJNF)는 모든 비자명 조인 종속이 후보키로부터 따라오는 상태예요. '
                  '이 수업에서는 조인 종속의 성분마다 후보키를 품고 있는지(슈퍼키인지)로 확인해요.',
                  'implied 줄을 고쳐 조인 종속의 모든 성분이 슈퍼키일 때만 후보키로 설명된다고 판단하세요. 채점은 다른 키와 성분으로도 실행해요.',
                  d10, 'implied = True\n', 'implied = all(superkey(part) for part in jd)\n',
                  ['성분이 모두 후보키를 품어야 그 조인 종속이 키에서 따라와요.'],
                  ('5NF를 조인 종속과 후보키로 판단하는 문제예요.', '성분이 하나도 슈퍼키가 아닌데 5NF가 True예요.',
                   '모든 성분이 슈퍼키인지 확인해요.', '5NF가 False예요. 이 조인 종속은 후보키로 설명되지 않아요.',
                   '조심하세요. 성분 하나만 슈퍼키여도 된다고 any를 쓰면 키로 설명되지 않는 조인 종속을 놓쳐요.'),
                  edit('implied = True', 'implied = all(superkey(part) for part in jd)'), 'all(superkey(part) for part in jd)',
                  '이 스텝의 실제 실수(any로 성분 하나만 확인하기)와 그 결과를 정확히 말해요.',
                  first='print("성분', last='print("5NF',
                  cases=[{'keys': ['A'], 'jd': ['AB', 'AC']}, {'keys': ['A'], 'jd': ['AB', 'BC']}],
                  reject=[swap('implied = all(superkey(part) for part in jd)\n', 'implied = any(superkey(part) for part in jd)\n', 'Any component')],
                  accept=[swap('implied = all(superkey(part) for part in jd)\n', 'implied = not any(not superkey(part) for part in jd)\n', 'not any')]),
    one_line_step('stp_05ed9349-b343-4d45-b4e8-17183ae228b1', '인덱스로 물리 설계를 바꾸세요',
                  '인덱스 같은 물리 설계는 논리 구조와 조회 결과를 바꾸지 않고 접근 방법만 바꿈을 실제 SQLite로 확인해요.',
                  '상품·주문의 관계(논리 구조)는 이미 정했어요. 이제 저장·접근 방법을 정해요.\n\n'
                  '파일 배치와 인덱스 선택은 물리 설계예요. 같은 표와 같은 조회 결과를 두고, 행을 찾는 방법만 바꿔요. '
                  '`EXPLAIN QUERY PLAN`은 SQLite가 행을 찾는 방법(실행 계획)을 보여 줘요.',
                  '이 줄을 고쳐 price 열에 인덱스 idx_price를 만드세요. 채점은 다른 상품으로도 실행해요.',
                  d11, 'db.execute("SELECT 1")\n', 'db.execute("CREATE INDEX idx_price ON products(price)")\n',
                  ['인덱스는 물리 설계예요. 표와 결과는 그대로이고 찾는 방법만 바뀌어요.'],
                  ('인덱스로 물리 설계를 바꾸는 문제예요.', '결과는 같고 인덱스로 찾지 않았어요. 인덱스가 없거든요.',
                   'price에 인덱스를 만들어요.', '결과는 그대로 같고, 이제 인덱스로 찾아요.',
                   '조심하세요. 인덱스를 만들려고 상품 식별자나 표 구조를 바꾸면 물리 설계가 논리 설계를 건드려요.'),
                  edit('db.execute("SELECT 1")', 'db.execute("CREATE INDEX idx_price ON products(price)")'), 'CREATE INDEX idx_price ON products(price)',
                  '이 스텝의 실제 실수(물리 설계를 위해 논리 구조를 바꾸기)와 그 결과를 정확히 말해요.',
                  first='print("조회', last='print("인덱스',
                  cases=[{'rows': [[1, '자', 300], [2, '컵', 500]]}],
                  reject=[swap('db.execute("CREATE INDEX idx_price ON products(price)")\n', 'db.execute("CREATE INDEX idx_price ON products(name)")\n', 'Index on another column')],
                  accept=[swap('db.execute("CREATE INDEX idx_price ON products(price)")\n', 'db.execute("CREATE INDEX IF NOT EXISTS idx_price ON products (price)")\n', 'IF NOT EXISTS')]),
    one_line_step('stp_58d259b1-66ca-498b-989f-874d2df4fea9', '조회 이득과 유지 비용으로 인덱스를 고르세요',
                  '인덱스는 조회 이득과 변경 때의 유지 비용·공간을 비교해 고른다는 것을 코드로 확인해요.',
                  '모든 열에 인덱스를 만들자는 AI안이 왔어요.\n\n'
                  '인덱스는 특정 열로 행을 빨리 찾게 돕지만, 행이 바뀔 때마다 인덱스도 고쳐야 하고 공간도 들어요. '
                  'queries는 열마다 하루 조회 횟수, writes는 하루 변경 횟수예요. 이 수업에서는 변경 100번마다 유지 비용 1로 봐요.',
                  'chosen 줄을 고쳐 조회 횟수가 유지 비용(writes // 100)보다 큰 열만 고르세요. 채점은 다른 사용량으로도 실행해요.',
                  d12, 'chosen = list(queries)\n', 'chosen = [col for col, count in queries.items() if count > writes // 100]\n',
                  ['조회 이득이 유지 비용보다 큰 열에만 인덱스를 둬요.'],
                  ('인덱스를 만들 열을 비용과 비교해 고르는 문제예요.', '세 열을 모두 골랐어요. 조회가 0번인 memo까지요.',
                   '조회 횟수가 유지 비용보다 큰 열만 남겨요.', 'price만 남았어요. 하루 120번 조회해 비용 5보다 크죠.',
                   '조심하세요. 인덱스가 많을수록 빨라진다고 모두 만들면 변경할 때마다 모든 인덱스를 고쳐야 해요.'),
                  edit('chosen = list(queries)', 'chosen = [col for col, count in queries.items() if count > writes // 100]'),
                  'count > writes // 100',
                  '이 스텝의 실제 실수(모든 열에 인덱스 만들기)와 그 결과를 정확히 말해요.',
                  first='print("유지', last='print("인덱스',
                  cases=[{'queries': {'code': 9, 'price': 2}, 'writes': 300}, {'queries': {'a': 50, 'b': 40}, 'writes': 1000}],
                  reject=[swap('chosen = [col for col, count in queries.items() if count > writes // 100]\n', 'chosen = ["price"]\n', 'Typing the column')],
                  accept=[swap('chosen = [col for col, count in queries.items() if count > writes // 100]\n',
                               'chosen = [col for col in queries if queries[col] > writes // 100]\n', 'Index lookup')]),
    one_line_step('stp_6b13d01f-3e93-4490-bb89-751ba7b54ffc', '느린 조회의 실행 계획을 읽으세요',
                  '결과가 맞아도 느린 조회는 같은 자료로 실행 계획을 비교해 원인을 찾음을 실제 SQLite로 확인해요.',
                  'name 열에 인덱스가 있어요. 그런데 이 조회는 결과는 맞지만 느려요.\n\n'
                  '먼저 같은 자료·부하에서 실행 계획과 측정값을 비교해요. `EXPLAIN QUERY PLAN 조회`는 행을 찾는 방법을 돌려줘요. '
                  'SCAN은 표 전체를 훑는다는 뜻이에요. 결과 행의 마지막 칸이 그 설명이에요.',
                  'detail 줄을 고쳐 EXPLAIN QUERY PLAN으로 같은 조회의 실행 계획을 읽으세요. 채점은 다른 조회로도 실행해요.',
                  d13, 'detail = ""\n', 'detail = db.execute("EXPLAIN QUERY PLAN " + query).fetchall()[0][-1]\n',
                  ['같은 query 앞에 EXPLAIN QUERY PLAN을 붙여 계획을 읽어요.'],
                  ('느린 조회의 실행 계획을 읽는 문제예요.', '결과는 맞고, 계획을 읽지 않아 둘 다 False예요.',
                   'EXPLAIN QUERY PLAN으로 계획을 읽어요.', '전체 훑기가 True예요. lower(name) 때문에 name 인덱스를 못 쓰죠.',
                   '조심하세요. SQL 문장이 짧아 보이는지만 보면 함수로 감싼 열이 인덱스를 막는 원인을 놓쳐요.'),
                  edit('detail = ""', 'detail = db.execute("EXPLAIN QUERY PLAN " + query).fetchall()[0][-1]'), '"EXPLAIN QUERY PLAN " + query',
                  '이 스텝의 실제 실수(문장 모양으로 판단하기)와 그 결과를 정확히 말해요.',
                  first='print("결과', last='print("idx_name',
                  cases=[{'query': "SELECT id FROM products WHERE lower(name) = '펜'"},
                         {'query': "SELECT id FROM products WHERE name = '노트'"}],
                  reject=[swap('detail = db.execute("EXPLAIN QUERY PLAN " + query).fetchall()[0][-1]\n', 'detail = "SCAN products"\n', 'Typing the plan')],
                  accept=[swap('detail = db.execute("EXPLAIN QUERY PLAN " + query).fetchall()[0][-1]\n',
                               'detail = db.execute(f"EXPLAIN QUERY PLAN {query}").fetchone()[3]\n', 'fetchone')]),
    one_line_step('stp_268fb392-ab7e-4b50-a4a8-d686a03b968c', '역정규화한 합계를 변경과 함께 맞추세요',
                  '역정규화로 저장한 합계는 변경 때 함께 관리해야 어긋나지 않음을 코드로 확인해요.',
                  '검증된 병목 때문에 주문별 합계를 totals에 따로 저장했어요(역정규화).\n\n'
                  '정규화는 중복을 없애 일관성을 지키고, 역정규화는 조회 속도를 위해 중복을 일부 허용해요. '
                  '저장한 합계는 수량이 바뀔 때마다 함께 고쳐야 해요. change_qty는 수량을 바꾸는 함수예요.',
                  'pass 줄을 고쳐 저장한 합계도 같은 변경만큼 고치세요. 채점은 다른 주문으로도 실행해요.',
                  d14, '    pass\n', '    totals[items[index]["order"]] += qty - old\n',
                  ['바뀐 만큼(새 수량 - 이전 수량)을 그 주문의 합계에 더해요.'],
                  ('역정규화한 합계를 일관되게 관리하는 문제예요.', 'A의 저장한 합계는 5인데 다시 계산하면 7이에요. 어긋났어요.',
                   '변경량만큼 합계도 고쳐요.', '두 주문 모두 저장한 합계와 다시 계산한 합계가 같아요.',
                   '조심하세요. 병목이 확인됐다고 합계 열만 추가하면 변경할 때마다 합계가 어긋나요.'),
                  edit('pass', 'totals[items[index]["order"]] += qty - old'), 'qty - old',
                  '이 스텝의 실제 실수(관리 방법 없이 합계 열만 추가하기)와 그 결과를 정확히 말해요.',
                  first='    print(order', last='    print(order',
                  cases=[{'items': [{'order': 'X', 'qty': 1}, {'order': 'X', 'qty': 6}, {'order': 'Y', 'qty': 9}], 'totals': {'X': 7, 'Y': 9}},
                         {'items': [{'order': 'B', 'qty': 7}, {'order': 'A', 'qty': 2}], 'totals': {'A': 2, 'B': 7}}],
                  reject=[swap('    totals[items[index]["order"]] += qty - old\n', '    totals[items[index]["order"]] = qty\n', 'Overwriting with the new qty')],
                  accept=[swap('    totals[items[index]["order"]] += qty - old\n',
                               '    order = items[index]["order"]\n    totals[order] = sum(i["qty"] for i in items if i["order"] == order)\n', 'Recount the order')]),
    one_line_step('stp_fd5e9ab4-df7f-41a8-81b5-d4a5d2485d61', '복사 표 대신 뷰로 최신 재고를 읽으세요',
                  '일반 뷰는 기본 표를 읽는 질의 정의라 항상 최신 자료를 보여 줌을 실제 SQLite로 확인해요.',
                  '재고가 바뀐 뒤에도 최신 재고를 조회해야 해요.\n\n'
                  '`CREATE TABLE ... AS SELECT`는 그 순간의 행을 복사한 표를 만들어요. `CREATE VIEW ... AS SELECT`는 질의 정의만 저장해요. '
                  '그래서 뷰를 읽을 때마다 기본 표를 다시 읽어요.',
                  '이 줄을 고쳐 복사 표 대신 기본 표를 읽는 뷰(CREATE VIEW)로 만드세요. 채점은 다른 재고로도 실행해요.',
                  d15, 'db.execute("CREATE TABLE stock_view AS SELECT name, qty FROM stocks")\n',
                  'db.execute("CREATE VIEW stock_view AS SELECT name, qty FROM stocks")\n',
                  ['뷰는 행을 보관하지 않고 질의만 보관해요. 읽을 때마다 기본 표를 다시 읽어요.'],
                  ('복사 표와 뷰를 구별하는 문제예요.', '기본 표의 펜은 0인데 stock_view에는 5가 남았어요. 복사한 표거든요.',
                   'CREATE TABLE을 CREATE VIEW로 바꿔요.', 'stock_view도 펜이 0이에요. 기본 표를 다시 읽었죠.',
                   '조심하세요. AS SELECT로 만든 표는 뷰처럼 보여도 그 순간의 복사본이라 변경을 따라가지 않아요.'),
                  edit('CREATE TABLE stock_view', 'CREATE VIEW stock_view'), 'CREATE VIEW stock_view',
                  '이 스텝의 실제 실수(복사 표를 뷰로 여기기)와 그 결과를 정확히 말해요.',
                  first='print("기본', last='print("stock_view',
                  cases=[{'rows': [['컵', 3], ['자', 9]], 'changed': '자'}],
                  reject=[swap('db.execute("CREATE VIEW stock_view AS SELECT name, qty FROM stocks")\n',
                               'db.execute("CREATE TEMP TABLE stock_view AS SELECT name, qty FROM stocks")\n', 'Temporary copy table')],
                  accept=[swap('db.execute("CREATE VIEW stock_view AS SELECT name, qty FROM stocks")\n',
                               'db.execute("CREATE VIEW IF NOT EXISTS stock_view AS SELECT * FROM stocks")\n', 'IF NOT EXISTS')]),
    one_line_step('stp_a4547141-41dc-4438-9ccd-f467bd0a3d8f', '함수는 식 안에서, 프로시저는 따로 부르세요',
                  '함수는 SELECT 같은 식 안에서 값을 돌려주고, 프로시저는 CALL로 따로 호출함을 코드로 구별해요.',
                  'PostgreSQL 18 자료에 함수와 프로시저가 있어요. SQLite에는 프로시저가 없어서, 여기서는 파이썬 함수로 그 호출 방식을 흉내 내요.\n\n'
                  '함수는 값을 돌려줘서 `SELECT with_tax(price) FROM stocks`처럼 식 안에서 불러요. '
                  '프로시저는 값을 돌려주지 않고 `CALL restock(\'펜\', 3)`처럼 따로 호출해 작업해요. '
                  '`db.create_function`은 SQLite에 사용자 함수를 등록해요.',
                  'prices 줄을 고쳐 SELECT 식 안에서 with_tax(price)를 불러 세금 포함 가격을 구하세요. 채점은 다른 재고로도 실행해요.',
                  d16, 'prices = db.execute("SELECT name, price FROM stocks").fetchall()\n',
                  'prices = db.execute("SELECT name, with_tax(price) FROM stocks").fetchall()\n',
                  ['함수는 값을 돌려주니 SELECT 목록 안에서 불러요.'],
                  ('함수와 프로시저의 호출 방식을 구별하는 문제예요.', '세금 포함 가격이 원래 가격 그대로예요. 함수를 부르지 않았어요.',
                   'SELECT 식 안에서 with_tax(price)를 불러요.', '펜이 330, 노트가 1320이에요. 재고는 restock 호출로 펜이 8이 됐죠.',
                   '조심하세요. 프로시저 restock은 값을 돌려주지 않아요. SELECT 안이 아니라 CALL로 따로 불러요.'),
                  edit('SELECT name, price FROM', 'SELECT name, with_tax(price) FROM'), 'SELECT name, with_tax(price)',
                  '이 스텝의 실제 실수(프로시저를 식 안에서 부르기)와 그 결과를 정확히 말해요.',
                  first='print("세금', last='print("재고',
                  cases=[{'rows': [['컵', 1000, 1]]}],
                  reject=[swap('prices = db.execute("SELECT name, with_tax(price) FROM stocks").fetchall()\n',
                               'prices = [("펜", 330), ("노트", 1320)]\n', 'Typing the prices')],
                  accept=[swap('prices = db.execute("SELECT name, with_tax(price) FROM stocks").fetchall()\n',
                               'prices = db.execute("SELECT name, with_tax(price) AS price FROM stocks").fetchall()\n', 'Column alias')]),
    one_line_step('stp_f7b79cb8-d2d0-4f57-8d55-35f1ce5c4362', '삽입 사건에 트리거를 연결하세요',
                  'FOR EACH ROW 트리거는 지정한 사건이 일어난 행마다 자동으로 실행됨을 실제 SQLite로 확인해요.',
                  '새 재고 행마다 변경 기록을 남겨야 해요.\n\n'
                  '트리거는 표의 사건(INSERT·UPDATE·DELETE)에 연결돼 자동으로 실행되는 저장 로직이에요. 누가 따로 부르지 않아요. '
                  'SQLite의 `FOR EACH ROW` 트리거는 사건이 일어난 행마다 한 번씩 실행돼요. NEW는 새 행의 값이에요.',
                  '트리거 줄을 고쳐 stocks에 행이 삽입될 때마다 logs에 이름을 남기는 트리거로 만드세요. 채점은 다른 행으로도 실행해요.',
                  d17, T17_OLD, T17_NEW,
                  ['삽입 사건(AFTER INSERT)에 연결하면 삽입한 행마다 실행돼요.'],
                  ('트리거를 알맞은 사건에 연결하는 문제예요.', '두 행을 넣었는데 변경 기록이 비어 있어요. 트리거가 UPDATE에 걸려 있거든요.',
                   'AFTER UPDATE를 AFTER INSERT로 바꿔요.', '삽입한 두 행마다 기록이 남았어요. 펜과 노트예요.',
                   '조심하세요. 트리거 안에 이름을 고정해 적으면 어떤 행이 들어와도 같은 기록만 남아요. NEW 값을 써야 해요.'),
                  edit('AFTER UPDATE ON stocks', 'AFTER INSERT ON stocks'), 'AFTER INSERT ON stocks',
                  '이 스텝의 실제 실수(NEW 대신 고정 값 기록)와 그 결과를 정확히 말해요.',
                  first='print("삽입', last='print("변경',
                  cases=[{'rows': [['컵', 1], ['자', 2], ['풀', 3]]}],
                  reject=[swap(T17_NEW, T17_NEW.replace('VALUES(NEW.name)', "VALUES('펜')"), 'Fixed name in the trigger')],
                  accept=[swap(T17_NEW, T17_NEW.replace(' FOR EACH ROW', ''), 'Implicit FOR EACH ROW')]),
    one_line_step('stp_fc24c489-0c61-4d84-acbe-6e2cd9fd238b', '트리거 실패 때 묶음 전체를 되돌리세요',
                  '트리거 실패의 범위와 업무 원자성을 함께 보고, 묶음 전체를 되돌리는 규칙을 실제 SQLite로 확인해요.',
                  '입고 묶음을 넣으면 트리거가 logs에 기록해요. logs의 수량은 0 이상이어야 해요(CHECK).\n\n'
                  '트리거 기록이 실패하면 SQLite는 그 문장만 취소해요. 앞서 성공한 문장은 트랜잭션 안에 남아요. '
                  '업무 규칙은 "묶음 전체가 들어가거나 아무것도 안 들어가야" 해요(원자성). 그래서 실패하면 트랜잭션 전체를 되돌려요.',
                  'pass 줄을 고쳐 묶음 전체를 되돌리세요. 채점은 다른 묶음으로도 실행해요.',
                  d18, '    pass\n', '    db.rollback()\n',
                  ['트랜잭션을 되돌려 앞서 성공한 펜 행까지 취소해요.'],
                  ('트리거 실패 때 업무 원자성을 지키는 문제예요.', '노트 기록이 실패했는데 펜 행은 재고와 기록에 남았어요.',
                   'pass를 db.rollback()으로 바꿔요.', '재고 행과 기록 행이 모두 비었어요. 묶음 전체를 되돌렸죠.',
                   '조심하세요. 실패한 뒤 commit하면 성공한 일부만 확정돼 묶음이 반만 들어가요.'),
                  edit('pass', 'db.rollback()'), 'db.rollback()',
                  '이 스텝의 실제 실수(실패 뒤 일부를 확정하기)와 그 결과를 정확히 말해요.',
                  first='print("재고', last='print("기록 행',
                  cases=[{'batch': [['컵', 1], ['자', 2]]}, {'batch': [['컵', -3], ['자', 2]]}, {'batch': [['컵', 4], ['자', 2], ['풀', -1]]}],
                  reject=[swap('    db.rollback()\n', '    db.commit()\n', 'Committing the part that worked')],
                  accept=[swap('    db.rollback()\n', '    db.execute("ROLLBACK")\n', 'ROLLBACK statement')]),
    code_step('stp_9d105c9e-0967-4781-9898-a32f4a72ac59', '주문 표의 종속·조회·변경 사건을 판단하세요',
              '주문 표의 부분 종속, 검색 인덱스, 감사 트리거를 한 프로그램에서 고쳐요.',
              '처음 코드는 order_id로 종속을 확인하고, (order_id, product_id) 인덱스와 INSERT 트리거를 써서 세 결과가 모두 틀린다. '
              'product_id 종속, product_id 선두 인덱스, AFTER UPDATE OF qty 트리거로 고쳐 2NF 위반·인덱스 사용·감사 두 행을 확인한다. 채점은 다른 주문 자료로 실행한다.',
              '주문 표의 부분 종속, 검색 인덱스, 감사 트리거를 한 프로그램에서 고쳐요.\n\n'
              '주문상세의 키는 (order_id, product_id)예요. 검색은 `WHERE product_id = ?`가 많고, 수량이 바뀔 때마다 감사 행을 자동으로 남겨야 해요. '
              '키 일부에만 종속된 열은 2NF를 어겨요. 인덱스는 선두 열부터 써야 검색에 쓰여요. 행 변경 사건에 자동으로 반응하는 DB 기능은 트리거예요.',
              '세 주석의 지시대로 고치세요. 채점은 다른 주문 자료로도 실행해요.',
              ['코드 실행을 눌러 수정 전 결과를 확인하세요.', '`depends_on(["order_id"])`를 `depends_on(["product_id"])`로 고치세요.',
               '인덱스의 열을 `(product_id)`로 고치세요.', '트리거를 `AFTER UPDATE OF qty`로 바꾸고 `OLD.qty`를 기록하세요.',
               '다시 실행해 결과를 확인하고 작성한 코드를 제출하세요.'],
              c19, c19_sol, x19, {x19.actions[-1]['text']: '복합 인덱스의 선두 열이 다르면 쓰이지 않는 실제 실수를 말해요.'},
              cases=[{'rows': [[1, 'P1', '펜', 2], [2, 'P1', '펜', 5], [2, 'P2', '노트', 1]]},
                     {'rows': [[3, 'P1', '펜', 1], [4, 'P1', '볼펜', 2]]},
                     {'rows': [[5, 'P9', '컵', 4], [5, 'P1', '자', 1]]}],
              reject=[([[P_NEW, 'partial = depends_on(["order_id", "product_id"])\n']], 'Whole key instead of a part'),
                      ([[I_NEW, 'db.execute("CREATE INDEX idx_detail ON order_details(qty, product_id)")\n']], 'Another leading column')],
              accept=[([[I_NEW, 'db.execute("CREATE INDEX idx_detail ON order_details(product_id, order_id)")\n']], 'product_id first, order_id second')]),
]
