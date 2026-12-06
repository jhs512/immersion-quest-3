"""engineer-design: every step is a coding step (issue #12, 2026-12-06).

The 27 model and pattern choices and term fills (class, sequence and state models, composition, and the
GoF patterns from Factory Method to Visitor) become one-line edits in small Python programs that use the
model or the pattern for real: annotations make the class model, recorded calls make the sequence, and
each pattern changes what the program prints. The pattern name is in the task, the code comment and the
narration. The final challenge (three typed answers: 전략, 어댑터, 옵서버) now plugs a pricing strategy,
adapts an old courier call and notifies registered listeners in one program."""
from _kit import Script, code_step, one_line_step

PRD_SCOPE = ['4챕터·4단원·27스텝으로 같은 재고·보고서·창구 상황을 점진적으로 바꿔요.',
             'UML의 클래스·시퀀스·상태 모델과 합성, GoF 생성·구조·행위 패턴을 작은 Python 프로그램의 한 줄을 고쳐 실제로 써 봐요.']
PRD_GRADING = ['모든 스텝: 시작 코드는 실패하고 정답은 통과해요. 실제 Python으로 실행하고, 준비 값이 있는 스텝은 값을 바꾼 사례로 다시 실행해 결과를 적은 답과 흔한 실수를 거절해요.',
               '마지막 도전: 다른 무게·주문·상태로도 배송료 전략, 오래된 택배 호출의 어댑터, 상태 변경 알림(옵서버)을 함께 확인해요.']


def edit(before, after):
    return f'`{before.strip()}`를 `{after.strip()}`로 고치세요.'


def swap(after, wrong, label):
    return ([[after, wrong]], label)


def step(old, title, objective, intro, instruction, starter, before, after, comment, says, target, review, first, last,
         reject, accept, cases=None, todo=None):
    return one_line_step(old, title, objective, intro, instruction, starter, before, after, comment, says,
                         todo or edit(before, after), target, review, cases=cases, reject=reject, accept=accept,
                         first=first, last=last)


m1 = ('class Product:\n    name: str\n\n\nclass Stock:\n    # 이 줄을 고쳐 재고가 어떤 상품의 재고인지 Product 타입으로 연결하세요.\n    product: str\n    qty: int\n\n\n'
      '# 클래스 모델: 클래스마다 속성과 타입을 모아 관계를 봐요.\nclasses = [Product, Stock]\nnames = {c.__name__ for c in classes}\n'
      'for c in classes:\n    for attr, kind in c.__annotations__.items():\n'
      '        print(c.__name__, attr, ":", kind.__name__ + (" ← 관계" if kind.__name__ in names else ""))\n')
m2 = ('messages = []\n\n\ndef warehouse_take(item):\n    messages.append(["서비스", "창고", "take " + item])\n    return "출고"\n\n\n'
      'def service_correct(item):\n    messages.append(["점원", "서비스", "correct " + item])\n'
      '    # 이 줄을 고쳐 서비스가 창고의 warehouse_take를 호출하게 하세요.\n    return "정정"\n\n\n'
      'item = "P1"\nservice_correct(item)\nprint("시퀀스 모델(메시지 순서):")\nfor number, (sender, receiver, message) in enumerate(messages, 1):\n'
      '    print(number, sender, "→", receiver, message)\n')
m3 = ('# 상태 머신이 허용하는 전이예요.\nallowed = {("대기", "승인됨"), ("승인됨", "반영됨"), ("대기", "거절됨")}\n'
      'history = ["대기", "반영됨"]\n# 이 줄을 고쳐 이어진 두 상태가 모두 허용된 전이인지 확인하세요.\nvalid = len(history) > 1\n'
      'print("상태 전이:", " → ".join(history))\nprint("상태 머신에 맞음:", valid)\n')
m4 = ('class Order:\n    def __init__(self, lines):\n        # 이 줄을 고쳐 받은 주문 줄을 복사해 이 주문만 소유하게 하세요(합성).\n        self.lines = lines\n\n\n'
      'shared = [["P1", 2]]\na = Order(shared)\nb = Order(shared)\na.lines.append(["P2", 1])\n'
      'print("주문 a의 줄:", a.lines)\nprint("주문 b의 줄:", b.lines)\nprint("부분을 함께 소유:", a.lines is b.lines)\n')
p5 = ('class Counter:\n    # 발급 흐름은 같아요. 표 만들기만 create_ticket에 맡겨요.\n    def issue(self):\n        return type(self).__name__ + ": " + self.create_ticket()\n\n'
      '    def create_ticket(self):\n        return "일반표"\n\n\nclass ExpressCounter(Counter):\n'
      '    # 이 줄을 고쳐 하위 창구가 만들 표 종류("급행표")를 정하게 하세요(팩터리 메서드).\n    pass\n\n\n'
      'for counter in [Counter(), ExpressCounter()]:\n    print(counter.issue())\n')
p6 = ('class WebFactory:\n    def screen(self):\n        return "웹 화면"\n\n    def validator(self):\n        return "웹 검증기"\n\n\n'
      'class KioskFactory:\n    def screen(self):\n        return "키오스크 화면"\n\n    def validator(self):\n        return "키오스크 검증기"\n\n\n'
      'def build(factory):\n    # 이 줄을 고쳐 화면과 검증기를 같은 팩터리(factory)에서 만들어 제품군을 맞추세요.\n'
      '    return factory.screen(), WebFactory().validator()\n\n\nfor factory in [WebFactory(), KioskFactory()]:\n'
      '    print(type(factory).__name__, "→", build(factory))\n')
p7 = ('class Config:\n    _instance = None\n\n    @classmethod\n    def get(cls):\n'
      '        # 이 줄을 고쳐 처음 한 번만 만들고, 그 뒤에는 이미 만든 인스턴스를 쓰세요.\n        cls._instance = cls()\n        return cls._instance\n\n\n'
      'a = Config.get()\na.tax = 10\nb = Config.get()\nprint("같은 인스턴스:", a is b)\nprint("b에서 본 세율:", getattr(b, "tax", "없음"))\n')
p8 = ('class TextBuilder:\n    def __init__(self):\n        self.parts = []\n\n    def title(self, text):\n        self.parts.append("# " + text)\n\n'
      '    def row(self, key, value):\n        self.parts.append(f"{key}: {value}")\n\n    def result(self):\n        return " / ".join(self.parts)\n\n\n'
      'class DictBuilder:\n    def __init__(self):\n        self.data = {}\n\n    def title(self, text):\n        self.data["title"] = text\n\n'
      '    def row(self, key, value):\n        self.data[key] = value\n\n    def result(self):\n        return self.data\n\n\n'
      'rows = {"P1": 3, "P2": 0}\n\n\ndef build_report(builder):\n    # 같은 구성 단계예요.\n    builder.title("재고 보고서")\n    for key, value in rows.items():\n        builder.row(key, value)\n    return builder.result()\n\n\n'
      '# 이 줄을 고쳐 같은 구성 단계(build_report)로 DictBuilder의 결과도 만드세요.\n'
      'reports = [build_report(TextBuilder()), DictBuilder().result()]\nfor report in reports:\n    print(report)\n')
p9 = ('import copy\n\ntemplate = {"columns": ["상품", "수량"], "filters": {"창고": "A"}}\n'
      '# 이 줄을 고쳐 원형을 깊게 복제(copy.deepcopy)해 새 표를 만드세요.\nreport = template\nreport["filters"]["창고"] = "B"\n'
      'print("원형:", template)\nprint("복제본:", report)\n')
p10 = ('class OldWarehouse:\n    def sendParcel(self, code, count):\n        return f"{code} {count}개 발송"\n\n\n'
       'class WarehouseAdapter:\n    # 새 서비스가 기대하는 약속은 ship(item, qty)예요.\n    def __init__(self, old):\n        self.old = old\n\n'
       '    def ship(self, item, qty):\n        # 이 줄을 고쳐 ship 호출을 오래된 sendParcel(code, count) 호출로 바꿔 전달하세요.\n        return None\n\n\n'
       'item = "P1"\nqty = 3\nservice = WarehouseAdapter(OldWarehouse())\nprint("ship →", service.ship(item, qty))\n')
p11 = ('class Screen:\n    def output(self, text):\n        return "[화면] " + text\n\n\nclass Printer:\n    def output(self, text):\n        return "[인쇄] " + text\n\n\n'
       'class Report:\n    def __init__(self, device):\n        self.device = device\n\n    def render(self):\n        return self.device.output(self.body())\n\n\n'
       'class StockReport(Report):\n    def body(self):\n        return "재고 3"\n\n\nclass SalesReport(Report):\n    def body(self):\n        return "매출 9"\n\n\n'
       '# 보고서 종류(추상화)와 출력 장치(구현)는 따로 늘어나요.\n# 이 줄을 고쳐 두 보고서 × 두 장치의 모든 조합을 만드세요.\n'
       'reports = [StockReport(Screen()), SalesReport(Screen())]\nfor report in reports:\n    print(report.render())\n')
p12 = ('class Item:\n    def __init__(self, name, price):\n        self.name, self.price = name, price\n\n    def total(self):\n        return self.price\n\n\n'
       'class Bundle:\n    def __init__(self, name, children):\n        self.name, self.children = name, children\n\n    def total(self):\n'
       '        # 이 줄을 고쳐 안의 낱개와 묶음을 같은 total()로 더하세요.\n        return len(self.children)\n\n\n'
       'gift = Bundle("선물", [Item("펜", 300), Bundle("문구", [Item("노트", 1200), Item("자", 500)])])\n'
       'for node in [Item("펜", 300), gift]:\n    print(node.name, node.total())\n')
p13 = ('class Report:\n    def data(self):\n        return "재고3"\n\n\nclass Compressed:\n    def __init__(self, inner):\n        self.inner = inner\n\n'
       '    def data(self):\n        return "zip(" + self.inner.data() + ")"\n\n\nclass Encrypted:\n    def __init__(self, inner):\n        self.inner = inner\n\n'
       '    def data(self):\n        return "enc(" + self.inner.data() + ")"\n\n\n'
       '# 이 줄을 고쳐 보고서를 압축(Compressed)한 뒤 암호화(Encrypted)로 감싸세요.\nreport = Encrypted(Report())\nprint(report.data())\n')
p14 = ('class Stock:\n    def load(self):\n        return {"P1": 3, "P2": 0}\n\n\nclass Formatter:\n    def format(self, rows):\n'
       '        return ", ".join(f"{k}={v}" for k, v in rows.items())\n\n\nclass Archive:\n    def save(self, text):\n        self.saved = text\n        return text\n\n\n'
       'class ReportFacade:\n    def __init__(self):\n        self.stock, self.formatter, self.archive = Stock(), Formatter(), Archive()\n\n'
       '    def make(self):\n        # 이 줄을 고쳐 읽기(load) → 가공(format) → 보관(save)을 이 입구에서 차례로 하세요.\n        return self.formatter.format({})\n\n\n'
       'facade = ReportFacade()\nprint("보고서:", facade.make())\nprint("보관:", getattr(facade.archive, "saved", None))\n')
p15 = ('created = []\n\n\ndef load_icon(kind):\n    created.append(kind)\n    return {"kind": kind, "pixels": kind * 100}\n\n\ncache = {}\n\n\n'
       'def get_icon(kind):\n    # 이 줄을 고쳐 같은 종류의 아이콘은 cache에 한 번만 만들어 두고 함께 쓰세요.\n    return load_icon(kind)\n\n\n'
       'items = [["펜", "문구", 1], ["노트", "문구", 2], ["컵", "주방", 3]]\nshown = [(name, get_icon(kind), pos) for name, kind, pos in items]\n'
       'print("만든 아이콘:", created)\nprint("펜과 노트가 같은 아이콘 공유:", shown[0][1] is shown[1][1])\n')
p16 = ('created = []\n\n\nclass Preview:\n    def __init__(self, name):\n        created.append(name)\n        self.name = name\n\n'
       '    def show(self):\n        return self.name + " 미리보기"\n\n\nclass PreviewProxy:\n    def __init__(self, name):\n        self.name = name\n'
       '        # 이 줄을 고쳐 실제 미리보기를 지금 만들지 말고 None으로 두세요.\n        self.real = Preview(name)\n\n'
       '    def show(self):\n        if self.real is None:\n            self.real = Preview(self.name)\n        return self.real.show()\n\n\n'
       'proxies = [PreviewProxy(name) for name in ["펜", "노트", "컵"]]\nprint("목록만 보였을 때 만든 미리보기:", created)\n'
       'print(proxies[1].show())\nprint("하나를 연 뒤:", created)\n')
p17 = ('class Handler:\n    def __init__(self, name, limit, next_handler=None):\n        self.name, self.limit, self.next_handler = name, limit, next_handler\n\n'
       '    def handle(self, qty):\n        if qty <= self.limit:\n            return self.name + " 처리"\n'
       '        # 이 줄을 고쳐 처리할 수 없으면 다음 담당자에게 넘기세요.\n        return "처리자 없음"\n\n\n'
       'chain = Handler("점원", 5, Handler("팀장", 50, Handler("관리자", 500)))\nfor qty in [3, 30, 300, 3000]:\n    print(qty, "→", chain.handle(qty))\n')
p18 = ('stock = {"P1": 3}\n\n\nclass Correct:\n    def __init__(self, item, qty):\n        self.item, self.qty = item, qty\n\n'
       '    def execute(self):\n        stock[self.item] = self.qty\n\n\nqueue = []\n'
       '# 이 줄을 고쳐 정정을 바로 실행하지 말고 커맨드 객체 Correct("P1", 7)로 만들어 queue에 저장하세요.\nstock["P1"] = 7\n'
       'print("저장한 뒤 재고:", stock, "대기 요청:", len(queue))\nfor command in queue:\n    command.execute()\nprint("실행한 뒤 재고:", stock)\n')
p19 = ('rows = [{"name": "펜", "qty": 3}, {"name": "노트", "qty": 0}, {"name": "컵", "qty": 12}]\nquery = "qty > 0 and qty < 10"\n'
       'ops = {">": lambda a, b: a > b, "<": lambda a, b: a < b, "=": lambda a, b: a == b}\n\n\n'
       'def term(text):\n    # 「필드 연산자 값」 한 조각을 검사 함수로 해석해요.\n    field, op, value = text.split()\n    return lambda row: ops[op](row[field], int(value))\n\n\n'
       'def parse(text):\n    terms = [term(part) for part in text.split(" and ")]\n'
       '    # 이 줄을 고쳐 and로 이은 모든 조건이 참인 행만 맞게 하세요.\n    return lambda row: terms[0](row)\n\n\n'
       'match = parse(query)\nprint("문장:", query)\nprint("결과:", [row["name"] for row in rows if match(row)])\n')
p20 = ('class Shelf:\n    def __init__(self):\n        # 내부 저장 모양이에요. 밖에서는 몰라도 돼요.\n        self._slots = {"A1": "펜", "A2": None, "B1": "노트"}\n\n'
       '    def __iter__(self):\n        # 이 줄을 고쳐 칸 이름 없이, 빈 칸을 뺀 상품만 차례로 내주세요.\n        return iter(self._slots.items())\n\n\n'
       'for product in Shelf():\n    print(product)\n')
p21 = ('log = []\n\n\nclass Mediator:\n    def __init__(self):\n        self.counters = {}\n\n    def register(self, counter):\n'
       '        self.counters[counter.name] = counter\n        counter.mediator = self\n\n    def send(self, sender, to, message):\n'
       '        # 이 줄을 고쳐 받는 창구(to)에게 조정자가 전달하세요.\n        log.append(sender + " → ? : " + message)\n\n\n'
       'class Counter:\n    def __init__(self, name):\n        self.name = name\n\n    def send(self, to, message):\n        self.mediator.send(self.name, to, message)\n\n'
       '    def receive(self, sender, message):\n        log.append(self.name + " ← " + sender + ": " + message)\n\n\n'
       'hub = Mediator()\nfront, back = Counter("앞창구"), Counter("뒷창구")\nhub.register(front)\nhub.register(back)\n'
       'front.send("뒷창구", "P1 재고 확인")\nprint(log)\n')
p22 = ('class Sheet:\n    def __init__(self):\n        self._cells = {"A1": 3}\n\n    def edit(self, cell, value):\n        self._cells[cell] = value\n\n'
       '    def save(self):\n        # 이 줄을 고쳐 지금 내부 상태의 복사본을 메멘토로 돌려주세요.\n        return self._cells\n\n'
       '    def restore(self, memento):\n        self._cells = dict(memento)\n\n    def show(self):\n        return dict(sorted(self._cells.items()))\n\n\n'
       'sheet = Sheet()\nmemento = sheet.save()\nsheet.edit("A1", 99)\nsheet.edit("B1", 5)\nprint("편집 뒤:", sheet.show())\n'
       'sheet.restore(memento)\nprint("복원 뒤:", sheet.show())\n')
p23 = ('class Stock:\n    def __init__(self):\n        self.qty = 3\n        self.observers = []\n\n    def subscribe(self, notify):\n'
       '        self.observers.append(notify)\n\n    def set(self, qty):\n        self.qty = qty\n'
       '        # 이 줄을 고쳐 등록된 모든 수신자에게 새 수량을 알리세요.\n        pass\n\n\n'
       'received = []\nstock = Stock()\nstock.subscribe(lambda q: received.append(("화면", q)))\nstock.subscribe(lambda q: received.append(("알림", q)))\n'
       'stock.set(0)\nprint("받은 알림:", received)\n')
p24 = ('class Waiting:\n    name = "대기"\n\n    def approve(self, request):\n        request.state = Approved()\n\n'
       '    def apply(self, request):\n        return "승인 전이라 반영할 수 없어요"\n\n\nclass Approved:\n    name = "승인됨"\n\n'
       '    def approve(self, request):\n        return None\n\n    def apply(self, request):\n        return "재고에 반영했어요"\n\n\n'
       'class Request:\n    def __init__(self):\n        self.state = Waiting()\n\n    def apply(self):\n'
       '        # 이 줄을 고쳐 허용 동작을 현재 상태 객체(self.state)의 apply에 맡기세요.\n        return "반영했어요"\n\n\n'
       'request = Request()\nprint("처음", request.state.name, "→", request.apply())\nrequest.state.approve(request)\nprint("승인 뒤", request.state.name, "→", request.apply())\n')
p25 = ('class Fixed:\n    def discount(self, price):\n        return max(price - 500, 0)\n\n\nclass Rate:\n    def discount(self, price):\n        return price * 9 // 10\n\n\n'
       'class Checkout:\n    def __init__(self, strategy):\n        self.strategy = strategy\n\n    def pay(self, price):\n'
       '        # 이 줄을 고쳐 할인 계산을 받은 전략(self.strategy)의 discount에 맡기세요.\n        return price - 500\n\n\n'
       'price = 10000\nfor strategy in [Fixed(), Rate()]:\n    print(type(strategy).__name__, Checkout(strategy).pay(price))\n')
p26 = ('class Job:\n    def run(self):\n        # 이 줄을 고쳐 조회(fetch) → 가공(transform) → 저장(save)의 골격 순서로 부르세요.\n'
       '        return self.save(self.fetch())\n\n    def fetch(self):\n        return [3, 0, 12]\n\n    def save(self, rows):\n        return "저장 " + str(rows)\n\n\n'
       'class PositiveJob(Job):\n    def transform(self, rows):\n        return [r for r in rows if r > 0]\n\n\n'
       'class DoubleJob(Job):\n    def transform(self, rows):\n        return [r * 2 for r in rows]\n\n\n'
       'for job in [PositiveJob(), DoubleJob()]:\n    print(type(job).__name__, job.run())\n')
p27 = ('class Pen:\n    price = 300\n\n\nclass Book:\n    price = 12000\n\n\nclass TaxVisitor:\n    # 새 연산(세금)을 항목 클래스 밖에 모아요.\n'
       '    def visit_Pen(self, item):\n        return item.price * 10 // 100\n\n    def visit_Book(self, item):\n        return 0\n\n\n'
       'def accept(item, visitor):\n    # 이 줄을 고쳐 항목 종류에 맞는 visit_종류 메서드를 부르세요.\n    return visitor.visit_Pen(item)\n\n\n'
       'items = [Pen(), Book()]\nprint("세금:", [accept(item, TaxVisitor()) for item in items])\n')

c28 = '''class Normal:
    def calculate(self, weight):
        return 2500


class Dawn:
    def calculate(self, weight):
        return 5000


class Abroad:
    def calculate(self, weight):
        return 20000 + weight * 1000


class OldCourier:
    def sendParcel(self, code, address):
        return code + "→" + address


class CourierAdapter:
    def __init__(self, old):
        self.old = old

    def ship(self, order):
        # 2) 이 줄을 고쳐 내부 약속 ship(order)을 오래된 sendParcel(code, address) 호출로 바꿔 전달하세요.
        return None


class Delivery:
    def __init__(self, pricing, courier):
        self.pricing, self.courier, self.listeners = pricing, courier, []

    def fee(self, weight):
        # 1) 이 줄을 고쳐 배송료 계산을 받은 전략(self.pricing)의 calculate에 맡기세요.
        return 3000

    def change(self, status):
        # 3) 이 줄을 고쳐 등록한 모든 수신자(listeners)에게 새 상태를 알리세요.
        pass


weight = 2
order = {"code": "A7", "address": "부산"}
status = "출발"
seen = []
delivery = Delivery(Abroad(), CourierAdapter(OldCourier()))
delivery.listeners += [lambda s: seen.append(("화면", s)), lambda s: seen.append(("알림", s))]
print("배송료:", delivery.fee(weight))
print("발송:", delivery.courier.ship(order))
delivery.change(status)
print("알림:", seen)
'''
F_OLD, F_NEW = '        return 3000\n', '        return self.pricing.calculate(weight)\n'
A_OLD, A_NEW = '        return None\n', '        return self.old.sendParcel(order["code"], order["address"])\n'
N_OLD, N_NEW = '        pass\n', '        for notify in self.listeners:\n            notify(status)\n'
c28_sol = (c28.replace('        # 1) 이 줄을 고쳐 배송료 계산을 받은 전략(self.pricing)의 calculate에 맡기세요.\n' + F_OLD,
                       '        # 1) 이 줄을 고쳐 배송료 계산을 받은 전략(self.pricing)의 calculate에 맡기세요.\n'
                       '        # 전략: 같은 calculate 약속으로 일반·새벽·해외 방식을 바꿔 끼워요.\n' + F_NEW)
           .replace(A_OLD, '        # 어댑터: 내부 약속의 모양을 오래된 호출 모양으로 바꿔 줘요.\n' + A_NEW)
           .replace(N_OLD, '        # 옵서버: 상태가 바뀌면 등록한 수신자 모두에게 알려요.\n' + N_NEW))
x28 = (Script(c28)
       .say('마지막 도전이에요. 배송 서비스의 세 변경 지점에 전략, 어댑터, 옵서버를 적용해요.',
            'text:배송 서비스의 세 변경 지점에 전략, 어댑터, 옵서버를 적용해요.')
       .run('print("배송료', 'print("알림')
       .say('해외 배송인데 3000원이고, 발송은 None, 알림은 비어 있어요.', 'output')
       .patch(F_OLD, F_NEW, '배송료를 전략 객체의 calculate에 맡겨요.')
       .run('print("배송료', 'print("배송료')
       .say('해외 전략이 계산해 22000원이에요.', 'output')
       .patch(A_OLD, A_NEW, '주문에서 code와 address를 꺼내 sendParcel로 전달해요.')
       .run('print("발송', 'print("발송')
       .say('오래된 택배사 호출로 A7→부산이 발송됐어요.', 'output')
       .patch(N_OLD, N_NEW, '등록한 수신자마다 새 상태를 알려요.')
       .run('print("알림', 'print("알림')
       .say('화면과 알림 모듈이 둘 다 출발을 받았어요.', 'output')
       .say('조심하세요. 어댑터 대신 오래된 택배 코드를 새 모양으로 고쳐 쓰면 그 코드를 쓰는 다른 곳이 깨져요.',
            'code:self.old.sendParcel(order["code"], order["address"])'))

SPECS = [
    step('stp_bb38eb52-6990-47ff-93c2-3f5a8bd903f9', '클래스 모델로 상품과 재고를 연결하세요',
         '클래스 모델은 타입과 관계의 구조를 보여 줌을 속성 타입으로 확인해요.',
         '상품과 재고가 어떤 관계인지 보여 주려 해요.\n\n'
         '클래스 모델(클래스 다이어그램)은 클래스와 속성의 타입, 클래스 사이 관계의 구조를 보여 줘요. 메시지 순서를 보는 시퀀스 모델과 관점이 달라요. '
         '`속성: 타입`은 속성의 타입을 적는 표기이고, `__annotations__`로 읽을 수 있어요.',
         'product 줄을 고쳐 재고가 어떤 상품의 재고인지 Product 타입으로 연결하세요.',
         m1, '    product: str\n', '    product: Product\n', ['속성의 타입을 Product로 두면 Stock → Product 관계가 생겨요.'],
         ('클래스 모델로 관계를 보는 문제예요.', 'Stock의 product가 str이라 관계가 없어요.',
          'product의 타입을 Product로 바꿔요.', 'Stock product : Product에 관계 표시가 생겼어요.',
          '조심하세요. 관계를 이름 문자열로만 두면 모델에서 두 클래스가 이어지지 않아요.'),
         'product: Product', '이 스텝의 실제 실수(문자열로만 연결하기)를 정확히 말해요.', 'for c in', '        print(c',
         [swap('    product: Product\n', '    product: Stock\n', 'Wrong target class')],
         [swap('    product: Product\n', '    product: Product  # 이 재고의 상품\n', 'With comment')]),
    step('stp_5af7c2ad-073e-4ba4-aa9e-1a7e9103cd42', '시퀀스 모델로 호출 순서를 기록하세요',
         '시퀀스 모델은 참여자 사이 메시지의 순서를 보여 줌을 실제 호출 기록으로 확인해요.',
         '점원 → 서비스 → 창고의 호출 순서를 확인해요.\n\n'
         '시퀀스 모델(시퀀스 다이어그램)은 참여자 사이에 오가는 메시지를 시간 순서로 보여 줘요. '
         '여기서는 함수가 불릴 때마다 messages에 (보낸 쪽, 받는 쪽, 메시지)를 기록해요.',
         'return 줄을 고쳐 서비스가 창고의 warehouse_take를 호출하게 하세요. 채점은 다른 상품으로도 실행해요.',
         m2, '    return "정정"\n', '    return warehouse_take(item)\n', ['서비스가 창고를 불러야 두 번째 메시지가 생겨요.'],
         ('호출 순서를 시퀀스 모델로 보는 문제예요.', '메시지가 점원 → 서비스 하나뿐이에요.',
          '서비스가 warehouse_take를 부르게 해요.', '1번 점원 → 서비스, 2번 서비스 → 창고 순서예요.',
          '조심하세요. 클래스 이름만 나열하면 호출 순서는 보이지 않아요. 순서는 시퀀스 모델이 보여 줘요.'),
         'return warehouse_take(item)', '이 스텝의 실제 실수(구조 모델로 순서를 보기)를 정확히 말해요.', 'print("시퀀스', '    print(number',
         [swap('    return warehouse_take(item)\n', '    return warehouse_take("P1")\n', 'Fixed item')],
         [swap('    return warehouse_take(item)\n', '    result = warehouse_take(item)\n    return result\n', 'Named result')],
         cases=[{'item': 'P9'}]),
    step('stp_5ce43e5a-25e1-431b-a2b1-3e5df459dc61', '상태 머신으로 전이 기록을 검사하세요',
         '상태 머신은 상태와 사건에 따른 허용 전이를 정의함을 기록 검사로 확인해요.',
         '정정 요청의 상태 기록이 대기 → 반영됨이에요. 승인을 건너뛰었어요.\n\n'
         '상태 머신 모델은 한 대상의 상태와 허용된 전이에 초점을 둬요. allowed는 허용 전이의 집합이에요. '
         '`zip(history, history[1:])`은 이어진 두 상태를 짝지어요.',
         'valid 줄을 고쳐 이어진 두 상태가 모두 허용된 전이인지 확인하세요. 채점은 다른 기록으로도 실행해요.',
         m3, 'valid = len(history) > 1\n', 'valid = all((a, b) in allowed for a, b in zip(history, history[1:]))\n',
         ['이어진 두 상태가 모두 허용 전이여야 상태 머신에 맞아요.'],
         ('한 요청의 상태 전이를 검사하는 문제예요.', '대기 → 반영됨인데 맞다고 나왔어요.',
          '이어진 두 상태를 allowed에서 찾아요.', '대기 → 반영됨은 허용 전이가 아니라 False예요.',
          '조심하세요. 마지막 상태만 보면 반영됨이라 정상처럼 보여요. 지나온 전이를 모두 봐야 해요.'),
         'zip(history, history[1:])', '이 스텝의 실제 실수(마지막 상태만 보기)를 정확히 말해요.', 'print("상태 전이', 'print("상태 머신',
         [swap('valid = all((a, b) in allowed for a, b in zip(history, history[1:]))\n', 'valid = history[-1] == "반영됨"\n', 'Last state only')],
         [swap('valid = all((a, b) in allowed for a, b in zip(history, history[1:]))\n',
               'valid = all((history[i], history[i + 1]) in allowed for i in range(len(history) - 1))\n', 'Index loop')],
         cases=[{'history': ['대기', '승인됨', '반영됨']}, {'history': ['대기', '거절됨', '반영됨']}]),
    step('stp_47dd7547-9aae-4fca-a631-ca0efb834ae7', '합성으로 주문 줄을 소유하게 하세요',
         'UML 합성은 전체가 부분을 소유하고 부분이 두 전체에 동시에 속하지 않음을 코드로 확인해요.',
         '두 주문이 같은 줄 목록을 받았어요. 한 주문에 줄을 더하면 다른 주문도 바뀌어요.\n\n'
         '합성(composition)은 전체가 부분을 소유하고 부분의 수명이 전체에 묶인 관계예요. 부분은 두 전체에 동시에 속하지 않아요. '
         '참조만 하는 것은 일반 연관이에요. `list(x)`는 목록을 복사해요.',
         'self.lines 줄을 고쳐 받은 주문 줄을 복사해 이 주문만 소유하게 하세요.',
         m4, '        self.lines = lines\n', '        self.lines = [list(line) for line in lines]\n',
         ['줄과 그 안의 목록까지 복사하면 이 주문만 소유해요.'],
         ('합성과 일반 연관을 나누는 문제예요.', '주문 b에도 P2가 생겼어요. 두 주문이 같은 줄을 함께 가졌거든요.',
          '받은 줄을 복사해 소유해요.', 'b는 P1만 있고, 함께 소유도 False예요.',
          '조심하세요. 다른 객체를 참조하기만 하면 합성이 아니에요. 소유와 수명이 함께여야 해요.'),
         '[list(line) for line in lines]', '이 스텝의 실제 실수(참조만으로 합성이라 보기)를 정확히 말해요.', 'print("주문 a', 'print("부분',
         [swap('        self.lines = [list(line) for line in lines]\n', '        self.lines = []\n', 'Dropping the parts')],
         [swap('        self.lines = [list(line) for line in lines]\n', '        self.lines = [line[:] for line in lines]\n', 'Slice copy')]),
    step('stp_f82037c6-e77e-4601-834e-3359fc4a7a0f', '팩터리 메서드로 표 종류를 하위 창구에 맡기세요',
         '팩터리 메서드는 같은 흐름에서 만들 객체의 종류를 하위 클래스가 정하게 함을 코드로 써요.',
         '발급 흐름은 같고, 만들 표 종류만 하위 창구가 정해요.\n\n'
         '팩터리 메서드(Factory Method) 패턴은 객체를 만드는 메서드(create_ticket)를 하위 클래스가 재정의하게 해요. '
         '상위의 issue 흐름은 그대로예요. 흐름 전체를 복사하지 않아요.',
         'pass 줄을 고쳐 하위 창구가 만들 표 종류("급행표")를 정하게 하세요.',
         p5, '    pass\n', '    def create_ticket(self):\n        return "급행표"\n',
         ['issue는 상위 그대로 두고, 만드는 메서드만 재정의해요.'],
         ('팩터리 메서드로 생성 결정을 맡기는 문제예요.', '급행 창구도 일반표를 발급했어요.',
          'create_ticket을 재정의해 급행표를 만들어요.', 'ExpressCounter는 급행표를 발급해요. 흐름은 같아요.',
          '조심하세요. 하위 창구마다 issue 흐름 전체를 복사하면 흐름이 바뀔 때 모두 고쳐야 해요.'),
         'return "급행표"', '이 스텝의 실제 실수(흐름 전체를 복사하기)를 정확히 말해요.', 'for counter', '    print(counter',
         [swap('    def create_ticket(self):\n        return "급행표"\n', '    def create_ticket(self):\n        return "일반표"\n', 'Same product')],
         [swap('    def create_ticket(self):\n        return "급행표"\n', '    create_ticket = lambda self: "급행표"\n', 'lambda')],
         todo='`pass`를 `create_ticket` 메서드로 바꿔 `"급행표"`를 돌려주세요.'),
    step('stp_276fc136-9092-4273-b4e4-38da1b5d1e9d', '추상 팩터리로 제품군을 맞추세요',
         '추상 팩터리는 서로 맞는 제품군을 한 팩터리에서 만들게 함을 코드로 써요.',
         '창구 종류마다 서로 맞는 화면과 검증기가 있어요.\n\n'
         '추상 팩터리(Abstract Factory) 패턴은 관련된 제품군(화면·검증기)을 만드는 약속을 팩터리 하나에 모아요. '
         '구체 클래스를 섞어 만들지 않아요. 빌더는 한 객체를 단계별로 만드는 패턴이라 달라요.',
         'build의 return 줄을 고쳐 화면과 검증기를 같은 팩터리(factory)에서 만들어 제품군을 맞추세요.',
         p6, '    return factory.screen(), WebFactory().validator()\n', '    return factory.screen(), factory.validator()\n',
         ['같은 팩터리에서 만들어야 화면과 검증기가 같은 제품군이에요.'],
         ('추상 팩터리로 제품군을 맞추는 문제예요.', '키오스크 화면에 웹 검증기가 섞였어요.',
          '검증기도 받은 factory에서 만들어요.', '키오스크는 키오스크 화면과 키오스크 검증기예요.',
          '조심하세요. 구체 클래스를 직접 부르면 제품군이 섞여요. 팩터리의 약속으로만 만들어요.'),
         'factory.validator()', '이 스텝의 실제 실수(구체 클래스를 섞기)를 정확히 말해요.', 'for factory', '    print(type',
         [swap('    return factory.screen(), factory.validator()\n', '    return WebFactory().screen(), WebFactory().validator()\n', 'Always web')],
         [swap('    return factory.screen(), factory.validator()\n', '    return (factory.screen(), factory.validator())\n', 'Parenthesized')]),
    step('stp_a7c46cf9-0bd6-4231-817b-757610203591', '싱글턴으로 설정 인스턴스를 하나로 하세요',
         '싱글턴은 인스턴스를 하나로 제한하고 전역 접근점을 둠을 코드로 써요.',
         '설정 객체는 하나만 있어야 해요. 어디서 가져와도 같은 세율을 봐야 해요.\n\n'
         '싱글턴(Singleton) 패턴은 인스턴스를 하나로 제한하고 접근점(get)을 둬요. 처음 한 번만 만들고 그 뒤에는 같은 것을 돌려줘요. '
         '`a or b`는 a가 None이면 b예요. 플라이웨이트는 많은 객체가 공통 자료를 나누는 패턴이라 달라요.',
         'cls._instance 줄을 고쳐 처음 한 번만 만들고, 그 뒤에는 이미 만든 인스턴스를 쓰세요.',
         p7, '        cls._instance = cls()\n', '        cls._instance = cls._instance or cls()\n',
         ['이미 있으면 그대로 두고, 없을 때만 만들어요.'],
         ('싱글턴으로 인스턴스를 하나로 제한하는 문제예요.', 'get마다 새로 만들어 b에는 세율이 없어요.',
          '이미 만든 인스턴스가 있으면 그것을 써요.', 'a와 b가 같은 인스턴스라 b에서도 세율 10이 보여요.',
          '조심하세요. get마다 새로 만들면 접근점이 있어도 설정이 여러 개로 갈라져요.'),
         'cls._instance or cls()', '이 스텝의 실제 실수(매번 새로 만들기)를 정확히 말해요.', 'print("같은', 'print("b에서',
         [swap('        cls._instance = cls._instance or cls()\n', '        cls._instance = Config.__new__(Config)\n', 'New object each time')],
         [swap('        cls._instance = cls._instance or cls()\n', '        if cls._instance is None:\n            cls._instance = cls()\n', 'if None')]),
    step('stp_ac55d980-ff16-4aa8-a213-02821713d170', '빌더로 같은 구성 단계를 다른 결과에 쓰세요',
         '빌더는 같은 구성 단계를 서로 다른 최종 표현에 쓰게 함을 코드로 써요.',
         '재고 보고서를 만드는 단계(제목 → 재고 행들)는 같아요. 결과는 글과 사전 두 형태가 필요해요.\n\n'
         '빌더(Builder) 패턴은 구성 단계(build_report)와 최종 표현(TextBuilder·DictBuilder)을 나눠요. '
         '같은 단계에 다른 빌더를 넣으면 다른 결과가 나와요.',
         'reports 줄을 고쳐 같은 구성 단계(build_report)로 DictBuilder의 결과도 만드세요.',
         p8, 'reports = [build_report(TextBuilder()), DictBuilder().result()]\n', 'reports = [build_report(TextBuilder()), build_report(DictBuilder())]\n',
         ['같은 build_report에 다른 빌더를 넣어요.'],
         ('빌더로 구성 단계와 표현을 나누는 문제예요.', 'DictBuilder 결과가 빈 사전이에요. 단계를 거치지 않았거든요.',
          'DictBuilder도 build_report로 만들어요.', '같은 단계로 글 보고서와 사전 보고서가 나왔어요.',
          '조심하세요. 결과 형태마다 구성 단계를 따로 쓰면 단계가 바뀔 때 둘이 어긋나요.'),
         'build_report(DictBuilder())', '이 스텝의 실제 실수(형태마다 단계를 따로 쓰기)를 정확히 말해요.', 'for report', '    print(report',
         [swap('reports = [build_report(TextBuilder()), build_report(DictBuilder())]\n',
               'reports = [build_report(TextBuilder()), {"title": "재고 보고서", "P1": 3, "P2": 0}]\n', 'Typing the dict')],
         [swap('reports = [build_report(TextBuilder()), build_report(DictBuilder())]\n',
               'reports = [build_report(builder) for builder in (TextBuilder(), DictBuilder())]\n', 'Comprehension')],
         cases=[{'rows': {'펜': 5}}]),
    step('stp_fec452c1-eb2a-4fd5-b218-b2dd58485d0b', '프로토타입을 깊게 복제하세요',
         '프로토타입은 준비된 원형을 복제해 같은 상태의 객체를 만듦을 코드로 써요.',
         '설정이 끝난 표를 원형으로 삼아 창고 B의 표를 만들어요.\n\n'
         '프로토타입(Prototype) 패턴은 준비된 원형 객체를 복제해 새 객체를 만들어요. 원형은 그대로 남아야 해요. '
         '`copy.deepcopy`는 안쪽 사전까지 복제하고, `copy.copy`는 바깥만 복제해요.',
         'report 줄을 고쳐 원형을 깊게 복제(copy.deepcopy)해 새 표를 만드세요.',
         p9, 'report = template\n', 'report = copy.deepcopy(template)\n', ['안쪽 filters까지 복제해야 원형이 그대로 남아요.'],
         ('프로토타입을 복제하는 문제예요.', '원형의 창고도 B로 바뀌었어요. 같은 객체를 가리켰거든요.',
          'copy.deepcopy로 복제해요.', '원형은 A, 복제본만 B예요.',
          '조심하세요. copy.copy는 바깥만 복제해서 안쪽 filters를 고치면 원형도 바뀌어요.'),
         'copy.deepcopy(template)', '이 스텝의 실제 실수(얕은 복제)를 정확히 말해요.', 'print("원형', 'print("복제본',
         [swap('report = copy.deepcopy(template)\n', 'report = copy.copy(template)\n', 'Shallow copy')],
         [swap('report = copy.deepcopy(template)\n', 'report = {"columns": list(template["columns"]), "filters": dict(template["filters"])}\n', 'Manual deep copy')],
         cases=[{'template': {'columns': ['상품'], 'filters': {'창고': 'C', '분류': '문구'}}}]),
    step('stp_8b4d7138-1842-4b5d-9b68-55633b018174', '어댑터로 오래된 호출 모양을 맞추세요',
         '어댑터는 기존 객체의 호출 모양을 기대하는 인터페이스로 바꿔 줌을 코드로 써요.',
         '새 서비스는 ship(item, qty)를 불러요. 오래된 창고는 sendParcel(code, count)만 알아요.\n\n'
         '어댑터(Adapter) 패턴은 기존 코드를 고치지 않고, 기대하는 인터페이스에 맞게 호출을 바꿔 전달해요.',
         'ship의 return 줄을 고쳐 ship 호출을 오래된 sendParcel(code, count) 호출로 바꿔 전달하세요.',
         p10, '        return None\n', '        return self.old.sendParcel(item, qty)\n', ['ship의 인수를 sendParcel의 인수로 그대로 넘겨요.'],
         ('어댑터로 호출 모양을 맞추는 문제예요.', 'ship 결과가 None이에요. 아직 아무것도 전달하지 않았어요.',
          'sendParcel로 바꿔 전달해요.', 'P1 3개 발송이에요. 오래된 창고 코드는 그대로예요.',
          '조심하세요. 오래된 창고 코드를 새 모양으로 다시 쓰면 그 코드를 쓰던 다른 곳이 깨져요.'),
         'self.old.sendParcel(item, qty)', '이 스텝의 실제 실수(기존 코드를 다시 쓰기)를 정확히 말해요.', 'print("ship', 'print("ship',
         [swap('        return self.old.sendParcel(item, qty)\n', '        return "P1 3개 발송"\n', 'Typing the result')],
         [swap('        return self.old.sendParcel(item, qty)\n', '        return self.old.sendParcel(code=item, count=qty)\n', 'Keywords')],
         cases=[{'item': 'P8', 'qty': 12}]),
    step('stp_a0535681-492d-40b7-82e4-9e7d840f269b', '브리지로 보고서와 장치를 따로 조합하세요',
         '브리지는 추상화(보고서 종류)와 구현(출력 장치)을 독립적으로 바꾸게 함을 코드로 써요.',
         '보고서 종류와 출력 장치가 각각 늘어요.\n\n'
         '브리지(Bridge) 패턴은 추상화(Report)가 구현(device)을 참조로 가져요. 그래서 보고서 종류와 장치를 따로 늘리고 자유롭게 조합해요. '
         '종류 × 장치마다 클래스를 만들지 않아요.',
         'reports 줄을 고쳐 두 보고서 × 두 장치의 모든 조합을 만드세요.',
         p11, 'reports = [StockReport(Screen()), SalesReport(Screen())]\n',
         'reports = [kind(device) for kind in (StockReport, SalesReport) for device in (Screen(), Printer())]\n',
         ['보고서 종류마다 두 장치를 짝지어요. 새 클래스는 필요 없어요.'],
         ('브리지로 두 변화 축을 나누는 문제예요.', '화면 출력만 두 개예요. 인쇄 장치와 조합하지 않았어요.',
          '종류와 장치의 모든 조합을 만들어요.', '재고·매출이 화면과 인쇄로 네 가지 나왔어요.',
          '조심하세요. 종류와 장치마다 StockScreenReport 같은 클래스를 만들면 조합 수만큼 클래스가 늘어요.'),
         'for device in (Screen(), Printer())', '이 스텝의 실제 실수(조합마다 클래스 만들기)를 정확히 말해요.', 'for report', '    print(report',
         [swap('reports = [kind(device) for kind in (StockReport, SalesReport) for device in (Screen(), Printer())]\n',
               'reports = [StockReport(Screen()), SalesReport(Printer())]\n', 'Two combinations only')],
         [swap('reports = [kind(device) for kind in (StockReport, SalesReport) for device in (Screen(), Printer())]\n',
               'reports = [StockReport(Screen()), StockReport(Printer()), SalesReport(Screen()), SalesReport(Printer())]\n', 'Listed out')]),
    step('stp_d82bc114-2c7c-4d4f-9481-7bc23a034ac6', '컴포지트로 낱개와 묶음을 같이 더하세요',
         '컴포지트는 낱개와 묶음을 같은 연산으로 다루는 트리 구조임을 코드로 써요.',
         '상품 하나와 상품 묶음의 가격을 같은 방법으로 구해요. 묶음 안에 묶음이 들어갈 수도 있어요.\n\n'
         '컴포지트(Composite) 패턴은 낱개(Item)와 묶음(Bundle)이 같은 연산(total)을 가져요. 묶음은 안의 요소에게 같은 연산을 맡겨 더해요.',
         'Bundle.total의 return 줄을 고쳐 안의 낱개와 묶음을 같은 total()로 더하세요.',
         p12, '        return len(self.children)\n', '        return sum(child.total() for child in self.children)\n',
         ['요소가 낱개든 묶음이든 total()을 불러 더해요.'],
         ('컴포지트로 낱개와 묶음을 같게 다루는 문제예요.', '선물 묶음의 값이 2예요. 요소 수를 셌거든요.',
          '요소마다 total()을 불러 더해요.', '선물은 300 + 1200 + 500 = 2000이에요.',
          '조심하세요. child.price로 더하면 안쪽 묶음에는 price가 없어 멈춰요. 같은 연산 total을 불러야 해요.'),
         'child.total() for child', '이 스텝의 실제 실수(price로 바로 더하기)를 정확히 말해요.', 'for node', '    print(node',
         [swap('        return sum(child.total() for child in self.children)\n', '        return sum(child.price for child in self.children if hasattr(child, "price"))\n', 'Skipping nested bundles')],
         [swap('        return sum(child.total() for child in self.children)\n', '        return sum(map(lambda child: child.total(), self.children))\n', 'map')]),
    step('stp_c1d4cc15-97cc-4e7a-820e-f16725a02377', '데코레이터로 압축과 암호화를 덧씌우세요',
         '데코레이터는 같은 인터페이스로 객체를 감싸 책임을 선택적으로 덧붙임을 코드로 써요.',
         '보고서에 필요할 때만 압축·암호화를 붙여요.\n\n'
         '데코레이터(Decorator) 패턴은 같은 인터페이스(data)를 가진 객체로 원래 객체를 감싸 기능을 덧붙여요. '
         '감싸는 순서대로 기능이 쌓여요. 컴포지트는 낱개와 묶음을 같게 다루는 패턴이라 달라요.',
         'report 줄을 고쳐 보고서를 압축(Compressed)한 뒤 암호화(Encrypted)로 감싸세요.',
         p13, 'report = Encrypted(Report())\n', 'report = Encrypted(Compressed(Report()))\n', ['안쪽부터 압축, 바깥에 암호화를 감싸요.'],
         ('데코레이터로 책임을 덧붙이는 문제예요.', '암호화만 됐어요. 압축이 빠졌어요.',
          '압축으로 감싼 뒤 암호화로 다시 감싸요.', 'enc(zip(재고3))이에요. 원래 보고서는 그대로예요.',
          '조심하세요. 감싸는 순서를 바꾸면 암호화한 뒤 압축해 결과가 달라져요.'),
         'Encrypted(Compressed(Report()))', '이 스텝의 실제 실수(감싸는 순서 바꾸기)를 정확히 말해요.', 'print(report', 'print(report',
         [swap('report = Encrypted(Compressed(Report()))\n', 'report = Compressed(Encrypted(Report()))\n', 'Wrong order')],
         [swap('report = Encrypted(Compressed(Report()))\n', 'report = Report()\nreport = Compressed(report)\nreport = Encrypted(report)\n', 'Step by step')]),
    step('stp_201204a8-1af9-414e-b3fe-69d93a147494', '퍼사드로 보고서 생성 입구를 하나로 하세요',
         '퍼사드는 여러 하위 기능을 묶어 단순한 입구 하나를 제공함을 코드로 써요.',
         '보고서를 만들려면 재고 읽기, 서식, 보관을 차례로 불러야 해요.\n\n'
         '퍼사드(Facade) 패턴은 여러 하위 기능을 묶은 단순한 입구(make)를 제공해요. 쓰는 쪽은 하위 순서를 몰라도 돼요. '
         '어댑터는 호출 모양을 맞추는 패턴이라 달라요.',
         'make의 return 줄을 고쳐 읽기(load) → 가공(format) → 보관(save)을 이 입구에서 차례로 하세요.',
         p14, '        return self.formatter.format({})\n', '        return self.archive.save(self.formatter.format(self.stock.load()))\n',
         ['load의 결과를 format하고, 그 결과를 save해요.'],
         ('퍼사드로 입구를 단순하게 하는 문제예요.', '보고서가 비고, 보관도 None이에요.',
          '읽기 → 가공 → 보관을 이어 불러요.', '보고서 P1=3, P2=0이 만들어지고 보관도 됐어요.',
          '조심하세요. 쓰는 쪽이 하위 기능을 직접 차례로 부르면 순서가 바뀔 때 모든 호출을 고쳐야 해요.'),
         'self.archive.save(self.formatter.format(self.stock.load()))', '이 스텝의 실제 실수(하위 기능을 직접 부르기)를 정확히 말해요.', 'print("보고서', 'print("보관',
         [swap('        return self.archive.save(self.formatter.format(self.stock.load()))\n', '        return self.formatter.format(self.stock.load())\n', 'No archive')],
         [swap('        return self.archive.save(self.formatter.format(self.stock.load()))\n',
               '        rows = self.stock.load()\n        return self.archive.save(self.formatter.format(rows))\n', 'Named rows')]),
    step('stp_167a91b3-8b71-4ddf-afaa-07cca2c0726f', '플라이웨이트로 아이콘 자료를 공유하세요',
         '플라이웨이트는 많은 객체가 공통 자료를 공유하고 개별 값만 따로 가짐을 코드로 써요.',
         '많은 상품 표시가 같은 종류의 아이콘 자료를 써요. 위치만 따로예요.\n\n'
         '플라이웨이트(Flyweight) 패턴은 공통 자료(아이콘)를 한 번만 만들어 공유하고, 개별 값(위치)은 따로 둬요. '
         '`dict.setdefault(키, 값)`은 값 식을 매번 먼저 계산하니 조심해요.',
         'get_icon의 return 줄을 고쳐 같은 종류의 아이콘은 cache에 한 번만 만들어 두고 함께 쓰세요.',
         p15, '    return load_icon(kind)\n', '    return cache[kind] if kind in cache else cache.setdefault(kind, load_icon(kind))\n',
         ['cache에 있으면 꺼내 쓰고, 없을 때만 만들어 넣어요.'],
         ('플라이웨이트로 공통 자료를 공유하는 문제예요.', '문구 아이콘을 두 번 만들었고 공유도 False예요.',
          'cache에 없을 때만 만들어요.', '문구와 주방을 한 번씩만 만들고, 펜과 노트가 같은 아이콘을 공유해요.',
          '조심하세요. cache.setdefault(kind, load_icon(kind))만 쓰면 load_icon이 매번 먼저 불려 아이콘을 또 만들어요.'),
         'if kind in cache', '이 스텝의 실제 실수(setdefault의 값 식)를 정확히 말해요.', 'print("만든', 'print("펜과',
         [swap('    return cache[kind] if kind in cache else cache.setdefault(kind, load_icon(kind))\n',
               '    return cache.setdefault(kind, load_icon(kind))\n', 'setdefault evaluates every time')],
         [swap('    return cache[kind] if kind in cache else cache.setdefault(kind, load_icon(kind))\n',
               '    if kind not in cache:\n        cache[kind] = load_icon(kind)\n    return cache[kind]\n', 'if not in')],
         cases=[{'items': [['컵', '주방', 1], ['접시', '주방', 2], ['펜', '문구', 3], ['자', '문구', 4]]}]),
    step('stp_9b84fa14-1bc3-4041-9623-d5491e3cc9d5', '프록시로 미리보기를 필요할 때 만드세요',
         '프록시는 대리 객체가 실제 객체의 생성·접근을 대신 관리함을 코드로 써요.',
         '미리보기 객체는 만들기 비싸요. 목록에는 이름만 보이고, 연 것만 만들고 싶어요.\n\n'
         '프록시(Proxy) 패턴은 같은 인터페이스(show)를 가진 대리 객체가 실제 객체의 생성과 접근을 대신 관리해요. '
         '여기서는 show가 처음 불릴 때 실제 미리보기를 만들어요.',
         'self.real 줄을 고쳐 실제 미리보기를 지금 만들지 말고 None으로 두세요.',
         p16, '        self.real = Preview(name)\n', '        self.real = None\n', ['실제 객체는 show가 처음 불릴 때 만들어요.'],
         ('프록시로 비싼 객체의 생성을 미루는 문제예요.', '목록만 보였는데 세 미리보기를 다 만들었어요.',
          'self.real을 None으로 둬요.', '처음엔 아무것도 안 만들고, 연 노트만 만들었어요.',
          '조심하세요. 데코레이터는 기능을 덧붙이는 패턴이에요. 접근을 대신 관리하는 것은 프록시예요.'),
         'self.real = None', '이 스텝의 실제 실수(데코레이터와 혼동)를 정확히 말해요.', 'print("목록', 'print("하나',
         [swap('        self.real = None\n', '        self.real = Preview("미리보기")\n', 'Still creating')],
         [swap('        self.real = None\n', '        self.real = None  # 처음 show에서 만들어요\n', 'With comment')]),
    step('stp_bc765cb7-10d7-4a51-a1be-445cae02dbe7', '책임 연쇄로 처리자를 찾으세요',
         '책임 연쇄는 처리 후보를 연결해 처리할 수 있는 담당자까지 요청을 넘김을 코드로 써요.',
         '정정 수량에 따라 점원, 팀장, 관리자가 처리해요.\n\n'
         '책임 연쇄(Chain of Responsibility) 패턴은 처리자를 사슬로 이어요. 처리할 수 없으면 다음 처리자에게 넘겨요. '
         'next_handler가 다음 처리자예요. 마지막 뒤에는 없어요(None).',
         'handle의 마지막 return 줄을 고쳐 처리할 수 없으면 다음 담당자에게 넘기세요.',
         p17, '        return "처리자 없음"\n', '        return self.next_handler.handle(qty) if self.next_handler else "처리자 없음"\n',
         ['다음 처리자가 있으면 넘기고, 없으면 처리자 없음이에요.'],
         ('책임 연쇄로 처리자를 찾는 문제예요.', '30부터는 모두 처리자 없음이에요. 넘기지 않았거든요.',
          '다음 담당자에게 넘겨요.', '30은 팀장, 300은 관리자가 처리하고 3000만 처리자 없음이에요.',
          '조심하세요. 다음 처리자가 없는지 확인하지 않으면 마지막 관리자 뒤에서 멈춰요.'),
         'if self.next_handler else', '이 스텝의 실제 실수(마지막 처리자 확인 누락)를 정확히 말해요.', 'for qty', '    print(qty',
         [swap('        return self.next_handler.handle(qty) if self.next_handler else "처리자 없음"\n', '        return "관리자 처리"\n', 'Everything to the admin')],
         [swap('        return self.next_handler.handle(qty) if self.next_handler else "처리자 없음"\n',
               '        if self.next_handler is None:\n            return "처리자 없음"\n        return self.next_handler.handle(qty)\n', 'if None')]),
    step('stp_1b36f280-4a8b-4b63-b766-8d35461f32dd', '커맨드로 정정 요청을 저장했다 실행하세요',
         '커맨드는 실행 요청을 객체로 만들어 저장·전달·나중 실행을 가능하게 함을 코드로 써요.',
         '정정 요청을 바로 반영하지 않고 모았다가 나중에 실행하려 해요.\n\n'
         '커맨드(Command) 패턴은 실행 요청을 객체(Correct)로 만들어요. 객체라서 목록에 저장하고, 나중에 execute로 실행할 수 있어요.',
         'stock["P1"] = 7 줄을 고쳐 정정을 바로 실행하지 말고 커맨드 객체 Correct("P1", 7)로 만들어 queue에 저장하세요.',
         p18, 'stock["P1"] = 7\n', 'queue.append(Correct("P1", 7))\n', ['요청을 객체로 저장해 두고 나중에 execute해요.'],
         ('실행 요청을 커맨드 객체로 다루는 문제예요.', '저장한 뒤인데 재고가 벌써 7이고 대기 요청은 0이에요.',
          '커맨드 객체를 queue에 넣어요.', '저장 뒤엔 3과 대기 1, 실행한 뒤에야 7이에요.',
          '조심하세요. 요청을 바로 실행하면 저장·취소·나중 실행을 할 수 없어요.'),
         'queue.append(Correct("P1", 7))', '이 스텝의 실제 실수(바로 실행하기)를 정확히 말해요.', 'print("저장', 'print("실행',
         [swap('queue.append(Correct("P1", 7))\n', 'queue.append(Correct("P1", 7))\nqueue[0].execute()\n', 'Executing at once')],
         [swap('queue.append(Correct("P1", 7))\n', 'queue += [Correct("P1", 7)]\n', '+=')]),
    step('stp_e0594d9a-f6a8-4b66-b75d-2f24131bf0aa', '인터프리터로 검색 문장을 해석하세요',
         '인터프리터는 작은 문법의 문장을 해석 구조로 바꿔 평가함을 코드로 써요.',
         '재고 검색에 「qty > 0 and qty < 10」 같은 작은 문법을 써요.\n\n'
         '인터프리터(Interpreter) 패턴은 작은 언어의 문법 규칙마다 해석 구조를 두고 문장을 평가해요. '
         'term은 조각 하나를 검사 함수로 바꾸고, parse는 and로 이은 조각을 묶어요.',
         'parse의 return 줄을 고쳐 and로 이은 모든 조건이 참인 행만 맞게 하세요. 채점은 다른 문장으로도 실행해요.',
         p19, '    return lambda row: terms[0](row)\n', '    return lambda row: all(t(row) for t in terms)\n',
         ['and는 모든 조각이 참이어야 해요.'],
         ('인터프리터로 작은 문법을 해석하는 문제예요.', '첫 조건만 봐서 펜과 컵이 나왔어요.',
          '모든 조각이 참인지 봐요.', 'qty < 10도 지켜 펜만 남았어요.',
          '조심하세요. any를 쓰면 and가 or처럼 해석돼 노트를 빼고 모두 맞아요.'),
         'all(t(row) for t in terms)', '이 스텝의 실제 실수(and를 or처럼 해석하기)를 정확히 말해요.', 'print("문장', 'print("결과',
         [swap('    return lambda row: all(t(row) for t in terms)\n', '    return lambda row: any(t(row) for t in terms)\n', 'any instead of all')],
         [swap('    return lambda row: all(t(row) for t in terms)\n', '    return lambda row: not any(not t(row) for t in terms)\n', 'not any')],
         cases=[{'query': 'qty = 0'}, {'query': 'qty > 1 and qty > 5'}]),
    step('stp_1b047911-b889-44bc-b1bc-ce35b4429685', '이터레이터로 내부 모양 없이 순회하세요',
         '이터레이터는 내부 저장 방식을 드러내지 않고 요소를 차례로 접근하게 함을 코드로 써요.',
         '선반은 칸 이름 → 상품으로 저장돼요. 쓰는 쪽은 상품만 차례로 읽으면 돼요.\n\n'
         '이터레이터(Iterator) 패턴은 내부 저장 방식을 숨기고 요소를 차례로 내줘요. 파이썬은 `__iter__`가 이터레이터를 돌려주면 for로 돌 수 있어요. '
         '`(식 for ... if ...)`는 차례로 값을 내주는 생성기예요.',
         '__iter__의 return 줄을 고쳐 칸 이름 없이, 빈 칸을 뺀 상품만 차례로 내주세요.',
         p20, '        return iter(self._slots.items())\n', '        return (product for product in self._slots.values() if product is not None)\n',
         ['칸 이름(키)은 숨기고 상품(값)만, 빈 칸은 빼고 내줘요.'],
         ('이터레이터로 내부 모양을 숨기는 문제예요.', '칸 이름과 빈 칸 None까지 그대로 나왔어요.',
          '빈 칸을 뺀 상품만 내줘요.', '펜과 노트만 차례로 나왔어요.',
          '조심하세요. 내부 _slots를 그대로 돌려주면 저장 모양이 바뀔 때 쓰는 쪽도 깨져요.'),
         'self._slots.values()', '이 스텝의 실제 실수(내부 구조를 그대로 내주기)를 정확히 말해요.', 'for product', '    print(product',
         [swap('        return (product for product in self._slots.values() if product is not None)\n', '        return iter(self._slots.values())\n', 'Keeping empty slots')],
         [swap('        return (product for product in self._slots.values() if product is not None)\n',
               '        return iter([product for product in self._slots.values() if product])\n', 'List iterator')]),
    step('stp_1ec2d413-f25a-47c7-9702-76f5b4135ceb', '미디에이터가 창구 사이 전달을 맡게 하세요',
         '미디에이터는 참여자들이 서로 직접 알지 않고 조정자를 통해 통신하게 함을 코드로 써요.',
         '앞창구가 뒷창구에 재고 확인을 부탁해요. 창구끼리는 서로를 직접 몰라요.\n\n'
         '미디에이터(Mediator) 패턴은 조정자(Mediator)가 참여자 사이 통신을 맡아요. 창구는 조정자에게만 보내요. '
         '옵서버는 한 대상이 여러 수신자에게 알리는 패턴이라 달라요.',
         'Mediator.send의 줄을 고쳐 받는 창구(to)에게 조정자가 전달하세요.',
         p21, '        log.append(sender + " → ? : " + message)\n', '        self.counters[to].receive(sender, message)\n',
         ['조정자가 등록된 창구를 찾아 receive를 불러요.'],
         ('미디에이터로 통신을 조정하는 문제예요.', '받는 쪽이 ?예요. 전달되지 않았어요.',
          '조정자가 등록된 창구에 전달해요.', '뒷창구가 앞창구에게서 P1 재고 확인을 받았어요.',
          '조심하세요. 창구가 서로를 직접 참조하면 창구가 늘 때마다 연결이 모두 늘어요.'),
         'self.counters[to].receive(sender, message)', '이 스텝의 실제 실수(창구끼리 직접 참조)를 정확히 말해요.', 'print(log', 'print(log',
         [swap('        self.counters[to].receive(sender, message)\n', '        self.counters[sender].receive(sender, message)\n', 'Back to the sender')],
         [swap('        self.counters[to].receive(sender, message)\n', '        receiver = self.counters[to]\n        receiver.receive(sender, message)\n', 'Named receiver')]),
    step('stp_d338bf24-5623-4b35-b12a-3572ac853f39', '메멘토로 편집 전 상태를 보관하세요',
         '메멘토는 캡슐화를 지키며 내부 상태를 보관했다가 복원함을 코드로 써요.',
         '표를 편집하기 전 상태로 되돌릴 수 있어야 해요.\n\n'
         '메멘토(Memento) 패턴은 객체가 자기 내부 상태의 스냅숏을 만들어 주고, 나중에 그 스냅숏으로 복원해요. '
         '바깥은 스냅숏 안을 몰라도 돼요. 스냅숏은 복사본이어야 해요.',
         'save의 return 줄을 고쳐 지금 내부 상태의 복사본을 메멘토로 돌려주세요.',
         p22, '        return self._cells\n', '        return dict(self._cells)\n', ['복사본이라야 편집이 메멘토를 바꾸지 않아요.'],
         ('메멘토로 상태를 보관·복원하는 문제예요.', '복원 뒤에도 99와 B1이 남았어요. 메멘토가 같은 사전이었거든요.',
          '내부 상태의 복사본을 돌려줘요.', '복원 뒤 A1은 3이고 B1은 없어요.',
          '조심하세요. 커맨드는 실행 요청을 객체로 만드는 패턴이에요. 상태 스냅숏 보관은 메멘토예요.'),
         'return dict(self._cells)', '이 스텝의 실제 실수(같은 객체를 보관하기)를 정확히 말해요.', 'print("편집', 'print("복원',
         [swap('        return dict(self._cells)\n', '        return {}\n', 'Empty memento')],
         [swap('        return dict(self._cells)\n', '        return self._cells.copy()\n', 'copy()')]),
    step('stp_303d798a-280b-4685-8832-6f02aa585436', '옵서버로 재고 변경을 알리세요',
         '옵서버는 대상이 바뀌면 등록된 수신자 모두에게 알림을 코드로 써요.',
         '재고가 바뀌면 화면과 알림 모듈이 알아야 해요.\n\n'
         '옵서버(Observer) 패턴은 수신자가 대상에 등록(subscribe)하고, 대상이 바뀌면 등록된 수신자 모두에게 알려요. '
         '대상은 수신자가 무엇인지 몰라도 돼요.',
         'set의 pass 줄을 고쳐 등록된 모든 수신자에게 새 수량을 알리세요.',
         p23, '        pass\n', '        for notify in self.observers:\n            notify(qty)\n', ['등록한 순서대로 모두에게 알려요.'],
         ('옵서버로 변경을 알리는 문제예요.', '재고는 0이 됐는데 받은 알림이 비어 있어요.',
          '등록된 수신자마다 알려요.', '화면과 알림이 모두 0을 받았어요.',
          '조심하세요. 첫 수신자에게만 알리면 나중에 등록한 알림 모듈은 변경을 몰라요.'),
         'notify(qty)', '이 스텝의 실제 실수(첫 수신자에게만 알리기)를 정확히 말해요.', 'print("받은', 'print("받은',
         [swap('        for notify in self.observers:\n            notify(qty)\n', '        self.observers[0](qty)\n', 'First observer only')],
         [swap('        for notify in self.observers:\n            notify(qty)\n', '        [notify(qty) for notify in self.observers]\n', 'Comprehension')],
         todo='`pass`를 `for notify in self.observers:` 반복으로 바꿔 각 수신자에게 `notify(qty)`를 부르세요.'),
    step('stp_d12ee9b7-35ee-4c91-8dbd-2d1bb6cce7e4', '상태 패턴으로 상태별 행동을 나누세요',
         '상태 패턴은 상태마다 허용 동작을 상태 객체에 맡김을 코드로 써요.',
         '정정 요청은 대기일 때 반영할 수 없고, 승인된 뒤에만 반영해요.\n\n'
         '상태(State) 패턴은 상태마다 클래스를 두고, 요청 객체가 동작을 현재 상태 객체에 맡겨요. '
         'if로 상태를 나누는 대신 상태 객체가 바뀌면 행동도 바뀌어요.',
         'Request.apply의 return 줄을 고쳐 허용 동작을 현재 상태 객체(self.state)의 apply에 맡기세요.',
         p24, '        return "반영했어요"\n', '        return self.state.apply(self)\n', ['현재 상태 객체가 이 동작을 허용하는지 정해요.'],
         ('상태 패턴으로 행동을 나누는 문제예요.', '대기 상태에서도 반영했다고 나왔어요.',
          '현재 상태 객체에 맡겨요.', '대기에서는 반영할 수 없고, 승인된 뒤에야 재고에 반영했어요.',
          '조심하세요. 상태를 확인하지 않고 반영하면 승인 전 요청도 재고를 바꿔요.'),
         'self.state.apply(self)', '이 스텝의 실제 실수(상태 확인 없이 반영)를 정확히 말해요.', 'print("처음', 'print("승인 뒤',
         [swap('        return self.state.apply(self)\n', '        return Approved().apply(self)\n', 'Always approved')],
         [swap('        return self.state.apply(self)\n', '        return type(self.state).apply(self.state, self)\n', 'Unbound call')]),
    step('stp_5922ed18-7c0e-41c5-9591-0ace1195c56d', '전략 패턴으로 할인 계산을 바꿔 끼우세요',
         '전략 패턴은 같은 약속의 알고리즘을 객체로 바꿔 끼움을 코드로 써요.',
         '같은 결제 흐름에 정액(500원)·정률(10%) 할인을 바꿔 끼워요.\n\n'
         '전략(Strategy) 패턴은 알고리즘을 같은 약속(discount)의 객체로 만들어 실행 중에 바꿔 끼워요. '
         'Checkout은 받은 전략이 무엇인지 몰라도 돼요.',
         'pay의 return 줄을 고쳐 할인 계산을 받은 전략(self.strategy)의 discount에 맡기세요. 채점은 다른 가격으로도 실행해요.',
         p25, '        return price - 500\n', '        return self.strategy.discount(price)\n', ['받은 전략 객체가 할인 방식을 정해요.'],
         ('전략으로 계산 방식을 바꾸는 문제예요.', '정률 전략인데도 9500이에요. 정액만 계산했어요.',
          '받은 전략에 맡겨요.', 'Fixed는 9500, Rate는 9000이에요.',
          '조심하세요. pay 안에 if로 방식을 나누면 새 할인을 더할 때마다 Checkout을 고쳐야 해요.'),
         'self.strategy.discount(price)', '이 스텝의 실제 실수(if로 방식 나누기)를 정확히 말해요.', 'for strategy', '    print(type',
         [swap('        return self.strategy.discount(price)\n', '        return price * 9 // 10\n', 'Rate only')],
         [swap('        return self.strategy.discount(price)\n', '        discount = self.strategy.discount\n        return discount(price)\n', 'Bound method')],
         cases=[{'price': 3000}]),
    step('stp_4cbf2066-0406-44f7-8e4e-e690d6acf7f5', '템플릿 메서드로 처리 골격을 남기세요',
         '템플릿 메서드는 상위가 처리 골격을 정하고 일부 단계만 하위에서 바꿈을 코드로 써요.',
         '조회 → 가공 → 저장의 골격은 같고, 가공 단계만 작업마다 달라요.\n\n'
         '템플릿 메서드(Template Method) 패턴은 상위 클래스의 메서드(run)가 단계 순서를 정하고, 바뀌는 단계(transform)만 하위 클래스가 재정의해요. '
         '전략은 알고리즘 전체를 객체로 바꿔 끼우는 패턴이라 달라요.',
         'run의 return 줄을 고쳐 조회(fetch) → 가공(transform) → 저장(save)의 골격 순서로 부르세요.',
         p26, '        return self.save(self.fetch())\n', '        return self.save(self.transform(self.fetch()))\n',
         ['골격은 상위에 두고, transform만 하위가 정해요.'],
         ('템플릿 메서드로 골격을 남기는 문제예요.', '두 작업 결과가 같아요. 가공 단계를 건너뛰었거든요.',
          'fetch와 save 사이에 transform을 넣어요.', 'PositiveJob은 [3, 12], DoubleJob은 [6, 0, 24]를 저장해요.',
          '조심하세요. 하위 클래스가 run 전체를 다시 쓰면 골격 순서가 작업마다 갈라져요.'),
         'self.transform(self.fetch())', '이 스텝의 실제 실수(골격을 하위에서 다시 쓰기)를 정확히 말해요.', 'for job', '    print(type',
         [swap('        return self.save(self.transform(self.fetch()))\n', '        return self.transform(self.save(self.fetch()))\n', 'Wrong order')],
         [swap('        return self.save(self.transform(self.fetch()))\n',
               '        rows = self.fetch()\n        rows = self.transform(rows)\n        return self.save(rows)\n', 'Step by step')]),
    step('stp_ff078dd6-e8bf-44d4-9aac-19ecfb3b8fac', '비지터로 새 연산을 밖에 두세요',
         '비지터는 구조는 그대로 두고 새 연산을 외부 객체로 분리함을 코드로 써요.',
         '상품 클래스는 그대로 두고, 세금 계산이라는 새 연산을 더해요.\n\n'
         '비지터(Visitor) 패턴은 연산을 방문자 객체(TaxVisitor)에 모아요. 항목 종류마다 visit_종류 메서드가 있고, '
         'accept가 항목 종류에 맞는 메서드를 불러요. `getattr(객체, 이름)`은 이름으로 메서드를 찾아요.',
         'accept의 return 줄을 고쳐 항목 종류에 맞는 visit_종류 메서드를 부르세요.',
         p27, '    return visitor.visit_Pen(item)\n', '    return getattr(visitor, "visit_" + type(item).__name__)(item)\n',
         ['항목의 클래스 이름으로 방문 메서드를 골라요.'],
         ('비지터로 새 연산을 분리하는 문제예요.', '도서에도 펜의 세금 계산을 써 1200이에요.',
          '항목 종류에 맞는 visit 메서드를 골라요.', '펜은 30, 도서는 면세라 0이에요.',
          '조심하세요. 상품 클래스마다 세금 메서드를 넣으면 새 연산을 더할 때마다 모든 상품 클래스를 고쳐야 해요.'),
         'type(item).__name__', '이 스텝의 실제 실수(구조 클래스에 연산 넣기)를 정확히 말해요.', 'print("세금', 'print("세금',
         [swap('    return getattr(visitor, "visit_" + type(item).__name__)(item)\n', '    return item.price * 10 // 100\n', 'Same tax for all')],
         [swap('    return getattr(visitor, "visit_" + type(item).__name__)(item)\n',
               '    return visitor.visit_Pen(item) if isinstance(item, Pen) else visitor.visit_Book(item)\n', 'isinstance')]),
    code_step('stp_154f7326-498e-4759-8140-67bb19c69a35', '배송 서비스의 세 변경 지점에 패턴을 고르세요',
              '배송 서비스의 세 변경 지점에 전략, 어댑터, 옵서버를 적용해요.',
              '처음 코드는 배송료를 3000원으로 고정하고, 발송은 None, 상태 알림은 비어 있다. 전략의 calculate, 어댑터의 sendParcel 호출, '
              '등록한 수신자 알림으로 고쳐 22000원·A7→부산·두 알림을 확인한다. 채점은 다른 무게·주문·상태로 실행한다.',
              '배송 서비스의 세 변경 지점에 전략, 어댑터, 옵서버를 적용해요.\n\n'
              '배송료 계산은 같은 calculate 약속으로 일반·새벽·해외 방식을 바꿔 끼워요. 외부 택배사의 오래된 sendParcel(code, address) 호출을 '
              '내부 ship(order) 약속에 맞춰야 해요. 배송 상태가 바뀌면 등록한 화면과 알림 모듈에 알려야 해요.',
              '세 주석의 지시대로 고치세요. 채점은 다른 무게·주문·상태로도 실행해요.',
              ['코드 실행을 눌러 수정 전 결과를 확인하세요.', 'fee에서 `self.pricing.calculate(weight)`를 돌려주세요(전략).',
               'ship에서 `self.old.sendParcel(order["code"], order["address"])`를 돌려주세요(어댑터).',
               'change에서 `self.listeners`의 수신자마다 `notify(status)`를 부르세요(옵서버).', '다시 실행해 결과를 확인하고 제출하세요.'],
              c28, c28_sol, x28, {x28.actions[-1]['text']: '어댑터 대신 기존 코드를 고쳐 쓰는 실제 실수를 말해요.'},
              cases=[{'weight': 5, 'order': {'code': 'B2', 'address': '대구'}, 'status': '도착'}, {'weight': 0, 'status': '지연'}],
              reject=[([[F_NEW, '        return 22000\n']], 'Typing the fee'),
                      ([[N_NEW, '        self.listeners[0](status)\n']], 'First listener only')],
              accept=[([[N_NEW, '        [notify(status) for notify in self.listeners]\n']], 'Comprehension')]),
]
