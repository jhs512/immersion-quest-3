"""N1 Node 이벤트 루프(이슈 #33 수업 A): 동기 코드 → setTimeout → await·Promise(마이크로태스크) → process.nextTick → 긴 동기 작업 나누기.

기존 `javascript` 런타임(앱이 찾은 Node, main.js 하나, CommonJS)으로 채점하므로 앱 릴리스가 필요 없어요.
판정은 시간 측정이 아니라 출력 순서예요. 정답과 대안 정답은 같은 지연(0ms)의 타이머끼리 예약 순서대로
실행되는 것, 마이크로태스크가 타이머보다 먼저 비워지는 것처럼 Node가 보장하는 순서만 써요.
"""
from common import START_NEW, TODO_RUN_BEFORE, TODO_RUN_AFTER, TODO_SUBMIT

ADDED_ON = '2026-12-07'
APPROVAL = dict(
    status='approved', mode='delegated_scope', by='오너의 위임 결정(2026-12-06, 이슈 #10 분할 계획 6절)',
    evidence='2026-12-06 오너 결정: #10을 하위 이슈 #21~#34로 나누고 「사람 검토 없이 위임 진행. 검증은 실제 실행 근거로 보고」. '
             '#33 수업 A 범위(동기 코드·setTimeout·Promise 마이크로태스크·process.nextTick 순서, 긴 동기 작업이 타이머를 막음)로 만든 수업이에요. '
             '이 PRD와 문제 내용을 사람이 개별 검토했다고 주장하지 않아요.')

NODE_GRADING = [
    '제출한 코드를 실제 Node로 실행해 정답 출력과 비교해요. 시간을 재지 않고 출력의 순서와 값만 봐요.',
    '여러 입력으로 다시 실행해요. 한 입력의 출력만 맞춘 코드는 통과하지 못해요.',
    '시작 코드는 실패하고, 흔한 오해에 맞춘 답도 실패하는지 기록된 오답으로 확인해요.',
]
NODE_RESET = ['스텝마다 제공된 준비 코드와 입력으로 돌아가요.', '해설은 내 코드를 따로 보관하고, 끝나면 되돌려요.']
NODE_NARRATION = ['수정 전 실행 → 출력 순서 읽기 → 고칠 한 곳 → 다시 실행해 비교해요.',
                  '「조심하세요」는 그 스텝에서 실제로 하기 쉬운 실수에만 써요.']
NODE_VERIFY = ['실제 MQ 채점기로 정답 통과·시작 코드 실패·기록된 오답 거절·다른 정답 허용을 확인해요(tests/lesson-cases).',
               '같은 정답을 여러 번 실행해 출력이 바뀌지 않는지 기록해요. 해설의 실행 결과는 실제 실행 기록과 비교해요.']
STRATEGY = '각 스텝은 먼저 실행해 출력 순서가 기대와 다른 것을 봐요. 원인을 찾은 뒤 표시한 한 곳만 고치고 다시 실행해요. 해설은 내 코드를 보존한 채 따로 진행해요.'


def step(**fields):
    fields.setdefault('language', 'javascript')
    return fields


# ---------------------------------------------------------------- 1. 0ms 타이머
S1_START = r"""// 입력: 주문 번호들(공백으로 구분). 접수는 바로 하고, 저장은 타이머로 미뤄요.
const orders = require('fs').readFileSync(0, 'utf8').trim().split(/\s+/);
const saved = [];

for (const order of orders) {
  console.log('접수 ' + order);
  // setTimeout(콜백, 0)은 콜백을 예약만 하고 바로 다음 줄로 넘어가요.
  setTimeout(() => {
    saved.push(order);
    console.log('저장 ' + order);
  }, 0);
}

// 고칠 곳: 저장이 모두 끝난 뒤에 요약을 출력해야 해요.
console.log('저장된 주문 ' + saved.length + '건');
"""
FIX1 = ("""// 고칠 곳: 저장이 모두 끝난 뒤에 요약을 출력해야 해요.
console.log('저장된 주문 ' + saved.length + '건');
""", """// 요약도 0ms 타이머로 예약해요. 지연이 같은 타이머는 예약한 순서대로 실행되니 저장 타이머들 다음 차례예요.
setTimeout(() => console.log('저장된 주문 ' + saved.length + '건'), 0);
""")
S1_SOLUTION = S1_START.replace(*FIX1)

# ---------------------------------------------------------------- 2. await 뒤는 나중에
S2_START = r"""// 입력: 설정을 어디서 읽을지(캐시 또는 디스크)
const source = require('fs').readFileSync(0, 'utf8').trim();
let config = null;

// 캐시는 이미 끝난 Promise, 디스크는 5ms 뒤에 끝나는 Promise로 흉내 내요.
function read(from) {
  if (from === '캐시') return Promise.resolve('캐시 설정');
  return new Promise(resolve => setTimeout(() => resolve('디스크 설정'), 5));
}

async function load() {
  console.log('설정 읽기 시작');
  // await를 만나면 load는 여기서 멈추고, 부른 쪽 코드가 먼저 이어서 실행돼요.
  config = await read(source);
  console.log('설정 읽기 끝');
}

load();
// 고칠 곳: 설정을 다 읽은 뒤에 서버를 시작해야 해요.
console.log('서버 시작: ' + config);
"""
FIX2 = ("""load();
// 고칠 곳: 설정을 다 읽은 뒤에 서버를 시작해야 해요.
console.log('서버 시작: ' + config);
""", """// async 함수는 Promise를 돌려줘요. then 콜백은 load가 await 뒷부분까지 마친 다음에 실행돼요.
load().then(() => console.log('서버 시작: ' + config));
""")
S2_SOLUTION = S2_START.replace(*FIX2)

# ---------------------------------------------------------------- 3. 마이크로태스크가 타이머를 굶김
S3_START = r"""// 입력: 응답을 최대 몇 번 확인할지
const limit = Number(require('fs').readFileSync(0, 'utf8').trim());
let answered = false;
let checks = 0;

// 응답은 타이머 콜백에서 도착해요.
setTimeout(() => {
  answered = true;
  console.log('응답 도착');
}, 0);

function check() {
  checks++;
  if (answered) {
    console.log(checks + '번째 확인에서 응답을 봤어요');
    return;
  }
  if (checks === limit) {
    console.log(limit + '번 확인했지만 응답이 없어요');
    return;
  }
  // 고칠 곳: 다음 확인을 예약해요. Promise 콜백(마이크로태스크)은 타이머보다 먼저 실행돼요.
  Promise.resolve().then(check);
}

check();
"""
FIX3 = ("""  // 고칠 곳: 다음 확인을 예약해요. Promise 콜백(마이크로태스크)은 타이머보다 먼저 실행돼요.
  Promise.resolve().then(check);
""", """  // 다음 확인을 타이머로 예약해요. 그사이에 먼저 예약된 응답 타이머가 실행될 틈이 생겨요.
  setTimeout(check, 0);
""")
S3_SOLUTION = S3_START.replace(*FIX3)

# ---------------------------------------------------------------- 4. process.nextTick
S4_START = r"""const { EventEmitter } = require('events');
// 입력: 연결 이름
const name = require('fs').readFileSync(0, 'utf8').trim();

class Connection extends EventEmitter {
  constructor(label) {
    super();
    this.label = label;
    this.ready = false;
    // 고칠 곳: 지금 바로 알리면 아직 'ready'를 듣는 코드가 없어요.
    this.announce();
  }

  announce() {
    this.ready = true;
    this.emit('ready');
  }

  send(text) {
    if (this.ready) console.log(this.label + ': ' + text + ' 보냄');
    else console.log(this.label + ': 준비 전이라 ' + text + ' 못 보냄');
  }
}

// 다른 모듈이 미리 걸어 둔 Promise 작업이에요. 지금 실행 중인 코드가 끝나면 실행돼요.
Promise.resolve().then(() => conn.send('인사'));

const conn = new Connection(name);
conn.on('ready', () => console.log(conn.label + ': 준비 알림 받음'));
console.log('연결 객체 만듦');
"""
FIX4 = ("""    // 고칠 곳: 지금 바로 알리면 아직 'ready'를 듣는 코드가 없어요.
    this.announce();
""", """    // nextTick 콜백은 지금 코드가 끝나자마자, 이미 걸린 Promise 작업보다도 먼저 실행돼요.
    // 화살표 함수로 감싸야 announce 안의 this가 이 연결 객체예요.
    process.nextTick(() => this.announce());
""")
S4_SOLUTION = S4_START.replace(*FIX4)

# ---------------------------------------------------------------- 5. 긴 동기 작업 나누기
S5_START = r"""// 입력: 작업 조각 수와 조각마다 계산할 횟수
const [parts, size] = require('fs').readFileSync(0, 'utf8').trim().split(/\s+/).map(Number);
let done = 0;
let total = 0;

// 헬스 체크 요청이에요. 0ms 타이머라 곧바로 답하고 싶어요.
setTimeout(() => console.log('헬스 체크 응답: 작업 ' + done + '/' + parts + ' 끝난 때'), 0);

// 무거운 계산 한 조각이에요. 도는 동안 다른 콜백은 하나도 실행되지 못해요.
function work(part) {
  let sum = 0;
  for (let i = 0; i < size; i++) sum = (sum + i * part) % 1000003;
  total = (total + sum) % 1000003;
  done = part;
  console.log('작업 ' + part + ' 끝');
}

function run(part) {
  work(part);
  if (part < parts) {
    // 고칠 곳: 다음 조각을 바로 부르면 조각 사이에 끼어들 틈이 없어요.
    run(part + 1);
  } else {
    console.log('모든 작업 끝');
  }
}

run(1);
"""
FIX5 = ("""    // 고칠 곳: 다음 조각을 바로 부르면 조각 사이에 끼어들 틈이 없어요.
    run(part + 1);
""", """    // 다음 조각은 타이머로 예약해요. 먼저 예약된 헬스 체크 타이머가 그 앞에서 실행돼요.
    setTimeout(() => run(part + 1), 0);
""")
S5_SOLUTION = S5_START.replace(*FIX5)

# ---------------------------------------------------------------- 6. 도전
S6_START = r"""const { EventEmitter } = require('events');
// 입력: 경로를 어디서 읽을지(캐시 또는 디스크)와 색인 조각 수
const [source, text] = require('fs').readFileSync(0, 'utf8').trim().split(/\s+/);
const parts = Number(text);
let routes = null;
let indexed = 0;
let checksum = 0;

// 캐시는 이미 끝난 Promise, 디스크는 5ms 뒤에 끝나는 Promise로 흉내 내요.
function readRoutes() {
  if (source === '캐시') return Promise.resolve(['/health', '/orders']);
  return new Promise(resolve => setTimeout(() => resolve(['/health', '/orders']), 5));
}

async function loadRoutes() {
  routes = await readRoutes();
  console.log('경로 ' + routes.length + '개 읽음');
}

class Server extends EventEmitter {
  constructor() {
    super();
    // 고칠 곳(2): 'listening'을 듣는 코드가 생긴 뒤에 알려야 해요.
    this.emit('listening');
  }
}

// 무거운 색인 한 조각이에요.
function index(part) {
  let sum = 0;
  for (let i = 0; i < 2000000; i++) sum = (sum + i * part) % 1000003;
  indexed = part;
  checksum = (checksum + sum) % 1000003;
  console.log('색인 ' + part + '/' + parts);
  if (part < parts) {
    // 고칠 곳(3): 조각 사이에 헬스 체크가 끼어들 틈을 만들어요.
    index(part + 1);
  }
}

function startServer() {
  const server = new Server();
  server.on('listening', () => {
    console.log('듣기 시작: ' + routes.join(' '));
    setTimeout(() => console.log('헬스 체크 응답: 색인 ' + indexed + '/' + parts), 0);
    index(1);
  });
}

loadRoutes();
// 고칠 곳(1): 경로를 다 읽은 뒤에 서버를 시작해야 해요.
startServer();
"""
FIX6A = ("""loadRoutes();
// 고칠 곳(1): 경로를 다 읽은 뒤에 서버를 시작해야 해요.
startServer();
""", """// 경로를 다 읽은 뒤(Promise가 끝난 뒤)에 서버를 시작해요.
loadRoutes().then(startServer);
""")
FIX6B = ("""    // 고칠 곳(2): 'listening'을 듣는 코드가 생긴 뒤에 알려야 해요.
    this.emit('listening');
""", """    // 생성자를 부른 코드가 on으로 듣기 시작한 다음, 곧바로 알려요.
    process.nextTick(() => this.emit('listening'));
""")
FIX6C = ("""    // 고칠 곳(3): 조각 사이에 헬스 체크가 끼어들 틈을 만들어요.
    index(part + 1);
""", """    // 다음 조각을 타이머로 예약해요. 먼저 예약된 헬스 체크가 그 앞에서 실행돼요.
    setTimeout(() => index(part + 1), 0);
""")
S6_SOLUTION = S6_START.replace(*FIX6A).replace(*FIX6B).replace(*FIX6C)

ORDERS3 = '접수 A1\n접수 A2\n접수 A3\n저장 A1\n저장 A2\n저장 A3\n저장된 주문 3건'


LESSON = dict(
    key='node-event-loop', folder='node_event_loop', pilot='룹', revision=1,
    category='network', category_title='네트워크', track=None,
    category_evidence='서버 하나가 여러 요청과 응답을 기다리며 처리하는 순서(Node 이벤트 루프)를 다루는 서버 실행 심화 수업이에요. 같은 이슈의 역압 수업과 함께 네트워크 분류에 둬요.',
    track_evidence='트랙 없음: 새 수업의 트랙(필수·고급)은 사용자 승인 없이 정하지 않아요.',
    added_on=ADDED_ON, approval=APPROVAL,
    origin='이슈 #33 수업 A(#10 분할, 2026-12-06 오너 위임 결정)로 새로 만든 Node 심화 선택 수업.',
    decided_by='오너 위임: 2026-12-06 #10 분할 계획 결정(분류는 작성자 판단)',
    grading=NODE_GRADING, reset=NODE_RESET, narration_policy=NODE_NARRATION, verification=NODE_VERIFY,
    learning_strategy=STRATEGY,
    title='이벤트 루프 · 먼저 적은 코드가 먼저 실행되지 않아요',
    audience='웹 화면 수업에서 JavaScript 함수·화살표 함수·console.log를 써 본 학습자. 네트워크 수업으로 서버가 여러 요청을 받는다는 것을 아는 사람',
    prerequisites=['JavaScript 변수·함수·화살표 함수·반복문을 읽고 console.log로 값을 확인해요(웹 화면 · HTML·CSS·JavaScript로 할 일 목록).',
                   '서버는 연결과 요청을 받아 차례로 응답한다는 것을 알아요(네트워크 · TCP 바이트 흐름과 메시지 경계).'],
    objectives=['setTimeout 콜백은 0ms여도 지금 실행 중인 코드가 끝난 뒤에, 같은 지연의 타이머끼리는 예약한 순서대로 실행된다는 것을 출력 순서로 확인해요.',
                'await 뒷부분과 Promise 콜백(마이크로태스크), process.nextTick 콜백이 타이머보다 먼저 실행되고, nextTick이 Promise보다도 먼저라는 것을 이용해 기다릴 곳을 고쳐요.',
                '긴 동기 작업은 그동안 모든 콜백을 막는다는 것을 보고, 타이머로 조각을 나눠 다른 콜백이 끼어들게 해요. Promise로 나누면 끼어들지 못하는 이유를 설명해요.'],
    scope=['Node 한 파일(CommonJS)에서 동기 코드, setTimeout(0), async/await와 Promise.then, process.nextTick의 실행 순서를 출력으로 비교, '
           'EventEmitter의 이벤트를 듣기 전에 보내면 사라지는 것, 마이크로태스크만으로 반복하면 타이머가 실행되지 못하는 것, '
           '긴 동기 계산을 타이머로 조각내 다른 콜백이 끼어들게 하는 것'],
    out_of_scope=['이벤트 루프 단계(poll·check·close)의 세부 구현과 libuv 스레드 풀', 'setTimeout과 setImmediate의 상대 순서(메인 코드에서는 정해지지 않아요)',
                  'worker_threads로 CPU 작업 옮기기(삭제된 #11 수업은 복구하지 않아요)', 'ES 모듈(import)에서 nextTick과 Promise의 순서',
                  '브라우저의 이벤트 루프와 렌더링'],
    sources=[
        ('https://nodejs.org/en/learn/asynchronous-work/event-loop-timers-and-nexttick',
         '타이머 콜백은 지금 실행 중인 코드가 끝난 뒤 이벤트 루프의 타이머 단계에서 실행돼요. process.nextTick 콜백은 지금 작업이 끝나자마자, 이벤트 루프가 다음으로 넘어가기 전에 실행돼요.',
         'Node 공식 안내예요. 0ms 타이머가 동기 코드 뒤에 실행되고 nextTick이 타이머보다 먼저인 것을 실행으로 확인해요.'),
        ('https://nodejs.org/api/process.html#when-to-use-queuemicrotask-vs-processnexttick',
         'CommonJS 모듈에서는 process.nextTick 큐가 Promise 마이크로태스크 큐보다 먼저 비워져요. ES 모듈에서는 순서가 달라요.',
         'Node 공식 API 문서예요. 이 수업의 파일은 require를 쓰는 CommonJS라서 nextTick이 먼저예요. 미리 걸린 Promise 작업보다 nextTick이 먼저인 것을 실행으로 확인해요.'),
        ('https://nodejs.org/api/timers.html#settimeoutcallback-delay-args',
         'setTimeout의 delay가 1보다 작으면 1ms로 바뀌어요. 콜백이 정확히 그 시간에 실행된다는 보장은 없고, 그보다 늦을 수 있어요.',
         'Node 공식 API 문서예요. 그래서 이 수업은 시간을 재지 않고, 같은 지연의 타이머끼리의 예약 순서와 마이크로태스크와의 순서만 판정에 써요.'),
        ('https://nodejs.org/en/learn/asynchronous-work/dont-block-the-event-loop',
         '이벤트 루프는 스레드 하나에서 돌아요. 콜백 하나가 오래 계산하면 그동안 다른 모든 요청이 기다려요. 긴 계산은 조각으로 나눠 조각 사이에 다른 콜백이 실행되게 할 수 있어요.',
         'Node 공식 안내예요. 헬스 체크 타이머가 모든 조각 뒤로 밀리고, 타이머로 나누면 첫 조각 뒤에 끼어드는 것을 실행으로 확인해요.'),
        ('https://tc39.es/ecma262/#sec-await',
         'await는 기다리는 값이 이미 끝난 Promise여도 함수의 나머지를 마이크로태스크로 미뤄요. 부른 쪽 코드가 먼저 이어서 실행돼요.',
         'ECMAScript 명세예요. 캐시(이미 끝난 Promise)에서도 「서버 시작: null」이 먼저 나오는 것을 실행으로 확인해요.'),
    ],
    description='주문 접수, 설정 읽기, 연결 준비, 긴 계산을 하는 작은 Node 프로그램을 고쳐요. 각 콜백이 언제 실행되는지를 출력 순서로 확인해요.',
    brief=('Node 이벤트 루프에서 동기 코드·setTimeout·await와 Promise·process.nextTick이 실행되는 순서와 긴 동기 작업이 막는 것을 다뤄요.',
           '먼저 적은 코드가 먼저 실행된다고 믿었다가 틀리는 지점을 출력 순서로 찾아 한 곳씩 고쳐요.',
           ['0ms 타이머도 지금 코드가 끝난 뒤에 실행돼요.', 'await 뒤, Promise, nextTick이 타이머보다 먼저예요.', '긴 계산은 나눠야 다른 콜백이 끼어들어요.'],
           '실제 Node로 JavaScript 파일 하나를 실행해요. 시간을 재지 않고 출력 순서만 비교해요.',
           '0ms 타이머로 예약한 일은 정말 곧바로 실행될까요?'),
    representative=dict(slug='event-loop-challenge',
                        expected_action='경로를 읽은 Promise 뒤에 서버를 시작하고, listening 알림을 nextTick으로 미루고, 색인 조각을 타이머로 나눠요.',
                        acceptance='캐시와 디스크 모두 경로를 읽은 뒤 듣기 시작하고, 헬스 체크 응답이 첫 색인 조각 바로 뒤에 나와야 해요.',
                        reset='준비 코드와 입력으로 돌아가요.',
                        narration='고칠 곳 세 군데를 하나씩 고치고 매번 실행해 출력 순서가 어떻게 바뀌는지 읽어요.'),
    chapters=[
        dict(title='예약한 콜백은 나중에 실행돼요',
             objectives=['setTimeout과 await가 「지금 코드가 끝난 뒤」에 실행된다는 것을 출력 순서로 확인하고, 기다려야 할 일은 그 일이 끝났다는 신호에 이어 붙여요.'],
             units=[
                 dict(title='타이머와 await',
                      objectives=['0ms 타이머 콜백이 지금 실행 중인 코드 뒤에, 같은 지연의 타이머끼리는 예약한 순서대로 실행된다는 것을 확인해요.',
                                  'async 함수의 await 뒷부분이 부른 쪽 코드보다 나중에 실행되므로, 끝난 뒤의 일은 그 함수가 돌려준 Promise에 이어 붙여요.'],
                      premise='Node는 파일을 위에서 아래로 끝까지 실행한 뒤에야 예약된 콜백을 하나씩 꺼내 실행해요. 이 단원의 프로그램은 입력을 받아 접수·저장·설정 읽기를 하고, 각 일이 끝날 때 한 줄씩 출력해요.',
                      steps=[
                          step(slug='timer-after-sync', title='저장이 끝난 뒤에 요약을 출력하세요',
                               objectives=['setTimeout(콜백, 0)은 콜백을 예약만 하고, 콜백은 지금 실행 중인 코드가 끝난 뒤 예약한 순서대로 실행된다는 것을 확인해요.'],
                               start=START_NEW,
                               intro=['입력은 공백으로 나눈 주문 번호예요. 입력 `A1 A2 A3`으로 실행하면 요약이 저장보다 먼저 나와요.',
                                      '접수는 바로 출력하고, 저장은 `setTimeout`으로 예약해요. 요약은 저장이 모두 끝난 뒤에 나와야 해요.'],
                               know='`setTimeout(콜백, 0)`은 콜백을 타이머에 예약만 하고 다음 줄로 넘어가요. 예약된 콜백은 지금 실행 중인 코드(파일 전체)가 끝난 뒤에 실행되고, 지연이 같은 타이머끼리는 예약한 순서대로 실행돼요.',
                               todo=[TODO_RUN_BEFORE + ' 요약 줄이 저장 줄보다 앞인지 뒤인지 보세요.',
                                     '`고칠 곳` 아래 요약 출력 줄을 0ms 타이머로 예약하도록 고치세요.',
                                     TODO_RUN_AFTER, TODO_SUBMIT],
                               starter=S1_START, solution=S1_SOLUTION,
                               tests=[('A1 A2 A3', ORDERS3),
                                      ('B7', '접수 B7\n저장 B7\n저장된 주문 1건'),
                                      ('C1 C2', '접수 C1\n접수 C2\n저장 C1\n저장 C2\n저장된 주문 2건')],
                               success='접수 줄이 모두 나온 뒤 저장 줄이 예약 순서대로 나오고, 마지막에 저장된 주문 수가 입력한 주문 수와 같아요.',
                               complexity=dict(prior='JavaScript 함수와 반복문, console.log를 써 봤어요.', new='setTimeout 콜백은 지금 코드가 끝난 뒤, 예약한 순서대로 실행돼요',
                                               changed='요약 출력을 0ms 타이머로 예약', evidence='접수·저장·요약 줄의 순서와 저장된 주문 수', lines=1),
                               narration=[
                                   ('say', '주문 세 건을 접수하고, 저장은 타이머로 미루는 프로그램이에요.', 'text:입력 A1 A2 A3으로 실행하면 요약이 저장보다 먼저 나와요.'),
                                   ('run',),
                                   ('say', '접수 세 줄 다음에 저장된 주문 0건이 나왔어요. 저장 세 줄은 그 뒤에야 나왔고요.', 'output'),
                                   ('say', '이 요약 줄은 반복문 바로 아래라 지금 실행돼요. 그때 저장 콜백은 아직 하나도 안 돌았죠.', "code:console.log('저장된 주문 ' + saved.length + '건');"),
                                   ('patch', *FIX1, '요약도 0ms 타이머로 예약해요.'),
                                   ('run',),
                                   ('say', '이제 저장 A1, A2, A3 다음에 저장된 주문 3건이 나와요.', 'output'),
                                   ('say', '타이머 콜백은 파일 전체가 끝난 뒤, 예약한 순서대로 실행됐어요.', 'text:지연이 같은 타이머끼리는 예약한 순서대로 실행돼요.'),
                                   ('say', '조심하세요. saved.length를 타이머 밖에서 미리 읽어 두기 쉬워요. 그 값은 예약할 때의 0이라 요약이 계속 0건이에요.', 'code:saved.length'),
                                   ('submit',)],
                               review={'조심하세요. saved.length를 타이머 밖에서 미리 읽어 두기 쉬워요. 그 값은 예약할 때의 0이라 요약이 계속 0건이에요.':
                                       '개수를 변수에 먼저 담고 출력만 타이머로 미루는 것이 이 스텝의 실제 실수예요. 기록된 오답(const count = saved.length)이 0건을 출력해 거절되는 것을 실행으로 확인해요.'},
                               accepts=[([("// 요약도 0ms 타이머로 예약해요. 지연이 같은 타이머는 예약한 순서대로 실행되니 저장 타이머들 다음 차례예요.\nsetTimeout(() => console.log('저장된 주문 ' + saved.length + '건'), 0);\n", ''),
                                          ("    console.log('저장 ' + order);\n", "    console.log('저장 ' + order);\n    if (saved.length === orders.length) console.log('저장된 주문 ' + saved.length + '건');\n")],
                                         '마지막 저장 콜백에서 저장한 수가 주문 수와 같아질 때 요약을 출력해도 저장이 모두 끝난 뒤예요.')],
                               rejects=[([("setTimeout(() => console.log('저장된 주문 ' + saved.length + '건'), 0);\n",
                                           "const count = saved.length;\nsetTimeout(() => console.log('저장된 주문 ' + count + '건'), 0);\n")],
                                         '개수를 지금 읽어 두면 예약할 때의 0이에요. 출력만 늦어지고 값은 그대로예요.'),
                                        ([("// 요약도 0ms 타이머로 예약해요. 지연이 같은 타이머는 예약한 순서대로 실행되니 저장 타이머들 다음 차례예요.\nsetTimeout(() => console.log('저장된 주문 ' + saved.length + '건'), 0);\n", ''),
                                          ('const saved = [];\n', "const saved = [];\nsetTimeout(() => console.log('저장된 주문 ' + saved.length + '건'), 0);\n")],
                                         '요약 타이머를 반복문보다 먼저 예약하면 저장 타이머들보다 먼저 실행돼 0건이에요.')]),
                          step(slug='await-then-start', title='설정을 다 읽은 뒤에 서버를 시작하세요',
                               objectives=['await를 만나면 async 함수가 멈추고 부른 쪽 코드가 먼저 이어서 실행된다는 것을 보고, 끝난 뒤의 일을 그 함수가 돌려준 Promise에 then으로 이어 붙여요.'],
                               start=START_NEW,
                               intro=['입력은 설정을 읽을 곳이에요. `캐시`는 이미 끝난 Promise이고, `디스크`는 5ms 뒤에 끝나는 Promise예요.',
                                      '입력 `캐시`로 실행하면 이미 끝난 Promise인데도 `서버 시작: null`이 먼저 나와요.'],
                               know='`await`를 만나면 async 함수는 그 자리에서 멈추고 Promise를 돌려줘요. 기다리던 값이 이미 있어도 함수의 나머지는 지금 코드가 끝난 뒤에 이어서 실행돼요. 끝난 뒤의 일은 돌려받은 Promise에 `.then(콜백)`으로 이어 붙여요.',
                               todo=[TODO_RUN_BEFORE + ' 입력 `캐시`에서 `서버 시작` 줄이 `설정 읽기 끝`보다 앞인지 보세요.',
                                     '`load();`와 `고칠 곳` 아래 출력 줄을, `load()`가 돌려준 Promise의 `then`에서 서버 시작을 출력하는 한 줄로 바꾸세요.',
                                     TODO_RUN_AFTER, '입력을 `디스크`로 바꿔 실행하고 같은 순서인지 확인하세요.', TODO_SUBMIT],
                               starter=S2_START, solution=S2_SOLUTION,
                               tests=[('캐시', '설정 읽기 시작\n설정 읽기 끝\n서버 시작: 캐시 설정'),
                                      ('디스크', '설정 읽기 시작\n설정 읽기 끝\n서버 시작: 디스크 설정')],
                               success='캐시와 디스크 모두 설정 읽기 끝 다음에 읽은 설정으로 서버를 시작해요.',
                               complexity=dict(prior='0ms 타이머 콜백이 지금 코드 뒤에 실행되는 것을 봤어요.', new='await 뒷부분은 나중에 실행되고, async 함수는 Promise를 돌려줘요',
                                               changed='서버 시작을 load()가 돌려준 Promise의 then으로', evidence='설정 읽기 끝과 서버 시작 줄의 순서, 서버 시작에 찍힌 설정', lines=2),
                               narration=[
                                   ('say', '설정을 읽고 나서 서버를 시작해야 하는 프로그램이에요. 먼저 캐시에서 읽어 볼게요.', 'text:입력 캐시로 실행하면 이미 끝난 Promise인데도 서버 시작: null이 먼저 나와요.'),
                                   ('run',),
                                   ('say', '서버 시작: null이 설정 읽기 끝보다 먼저 나왔어요.', 'output'),
                                   ('say', 'await에서 load가 멈추자, 부른 쪽의 다음 줄이 먼저 실행된 거예요.', 'code:config = await read(source);'),
                                   ('say', 'load는 Promise를 돌려줘요. 그 Promise가 끝난 뒤에 서버를 시작하면 돼요.', 'text:끝난 뒤의 일은 돌려받은 Promise에 .then(콜백)으로 이어 붙여요.'),
                                   ('patch', *FIX2, 'load()가 돌려준 Promise에 then으로 서버 시작을 이어 붙여요.'),
                                   ('run',),
                                   ('say', '이번엔 설정 읽기 끝 다음에 서버 시작: 캐시 설정이 나와요.', 'output'),
                                   ('say', '조심하세요. 서버 시작을 0ms 타이머로 미뤄도 캐시에서는 맞아 보여요. 디스크처럼 5ms 걸리면 다시 null이 나와요.', "text:디스크는 5ms 뒤에 끝나는 Promise예요."),
                                   ('submit',)],
                               review={'조심하세요. 서버 시작을 0ms 타이머로 미뤄도 캐시에서는 맞아 보여요. 디스크처럼 5ms 걸리면 다시 null이 나와요.':
                                       '앞 스텝에서 배운 0ms 타이머로 「나중에」를 흉내 내는 것이 이 스텝의 실제 실수예요. 「-아도」 뒤에 캐시에서만 맞는다는 대조가 이어지고, 디스크에서 null이 나와 거절되는 것을 기록된 오답으로 확인해요.'},
                               accepts=[([("// async 함수는 Promise를 돌려줘요. then 콜백은 load가 await 뒷부분까지 마친 다음에 실행돼요.\nload().then(() => console.log('서버 시작: ' + config));\n",
                                           "// main 안에서 load를 기다린 뒤 서버를 시작해요.\nasync function main() {\n  await load();\n  console.log('서버 시작: ' + config);\n}\nmain();\n")],
                                         'async 함수 main 안에서 await load()로 기다린 뒤 출력해도 load가 끝난 다음이에요.')],
                               rejects=[([("load().then(() => console.log('서버 시작: ' + config));\n",
                                           "load();\nsetTimeout(() => console.log('서버 시작: ' + config), 0);\n")],
                                         '0ms 타이머는 설정 읽기를 기다리지 않아요. 캐시에서는 맞아 보여도 5ms 걸리는 디스크에서는 null로 시작해요.'),
                                        ([("load().then(() => console.log('서버 시작: ' + config));\n",
                                           "await load();\nconsole.log('서버 시작: ' + config);\n")],
                                         'require를 쓰는 이 파일의 맨 위에서는 await를 쓸 수 없어 실행이 오류로 끝나요.')]),
                      ]),
             ]),
        dict(title='타이머보다 먼저 끼어드는 콜백',
             objectives=['Promise 콜백(마이크로태스크)과 process.nextTick 콜백이 타이머보다 먼저 실행된다는 것을 보고, 끼어들어야 할 곳과 양보해야 할 곳을 구별해요.'],
             units=[
                 dict(title='마이크로태스크와 nextTick',
                      objectives=['Promise 콜백만으로 반복하면 그 사이에 타이머가 하나도 실행되지 못한다는 것을 확인해요.',
                                  'process.nextTick 콜백은 이미 걸린 Promise 작업보다도 먼저 실행된다는 것을 이용해, 듣는 코드가 붙은 직후에 이벤트를 보내요.'],
                      premise='지금 코드가 끝나면 Node는 먼저 process.nextTick 콜백을, 그다음 Promise 콜백(마이크로태스크)을 모두 비우고 나서야 타이머로 넘어가요. 이 단원의 프로그램은 응답을 기다리거나 연결 준비를 알리는 순서를 출력해요.',
                      steps=[
                          step(slug='microtask-starves-timer', title='응답 타이머가 실행될 틈을 주며 확인하세요',
                               objectives=['Promise 콜백(마이크로태스크)으로 계속 다시 예약하면 타이머가 실행되지 못한다는 것을 보고, 타이머로 예약해 먼저 예약된 타이머에 차례를 넘겨요.'],
                               start=START_NEW,
                               intro=['입력은 응답을 최대 몇 번 확인할지예요. 응답은 0ms 타이머 콜백에서 도착해요.',
                                      '입력 `1000`으로 실행하면 1000번을 확인해도 응답을 못 봐요. 응답 도착 줄은 그다음에야 나와요.'],
                               know='Promise의 `then` 콜백은 마이크로태스크예요. Node는 마이크로태스크 큐가 빌 때까지 계속 실행한 뒤에야 타이머로 넘어가요. 마이크로태스크가 다음 마이크로태스크를 계속 예약하면 그동안 타이머는 차례를 얻지 못해요.',
                               todo=[TODO_RUN_BEFORE + ' `응답 도착` 줄이 확인 결과보다 앞인지 뒤인지 보세요.',
                                     '`고칠 곳` 아래 `Promise.resolve().then(check);`를 `check`를 0ms 타이머로 예약하는 줄로 바꾸세요.',
                                     TODO_RUN_AFTER, TODO_SUBMIT],
                               starter=S3_START, solution=S3_SOLUTION,
                               tests=[('1000', '응답 도착\n2번째 확인에서 응답을 봤어요'),
                                      ('3', '응답 도착\n2번째 확인에서 응답을 봤어요'),
                                      ('50', '응답 도착\n2번째 확인에서 응답을 봤어요')],
                               success='응답 도착이 먼저 나오고, 두 번째 확인에서 응답을 봐요.',
                               complexity=dict(prior='0ms 타이머와 await의 실행 순서를 봤어요.', new='마이크로태스크는 큐가 빌 때까지 실행돼 타이머를 막아요',
                                               changed='다음 확인을 Promise 대신 0ms 타이머로 예약', evidence='응답 도착 줄의 위치와 몇 번째 확인에서 응답을 봤는지', lines=1),
                               narration=[
                                   ('say', '응답이 왔는지 계속 확인하는 프로그램이에요. 응답은 0ms 타이머에서 도착해요.', 'text:입력은 응답을 최대 몇 번 확인할지예요.'),
                                   ('run',),
                                   ('say', '1000번 확인했지만 응답이 없다고 나왔어요. 응답 도착은 그다음 줄이에요.', 'output'),
                                   ('say', '다음 확인을 Promise 콜백으로 예약하고 있어요. 이건 마이크로태스크예요.', 'code:Promise.resolve().then(check);'),
                                   ('say', '마이크로태스크가 끝없이 이어지니 응답 타이머는 차례를 못 얻었어요.', 'text:마이크로태스크가 다음 마이크로태스크를 계속 예약하면 그동안 타이머는 차례를 얻지 못해요.'),
                                   ('patch', *FIX3, '다음 확인을 0ms 타이머로 예약해요.'),
                                   ('run',),
                                   ('say', '이제 응답 도착이 먼저 나오고, 2번째 확인에서 응답을 봤어요.', 'output'),
                                   ('say', '응답 타이머가 먼저 예약돼 있어서 두 번째 확인보다 앞서 실행됐어요.', 'code:setTimeout(check, 0);'),
                                   ('say', '조심하세요. process.nextTick으로 바꿔도 마찬가지예요. nextTick 콜백도 타이머보다 먼저 계속 실행돼서 응답을 못 봐요.', 'code:setTimeout(check, 0);'),
                                   ('submit',)],
                               review={'조심하세요. process.nextTick으로 바꿔도 마찬가지예요. nextTick 콜백도 타이머보다 먼저 계속 실행돼서 응답을 못 봐요.':
                                       '「Promise가 아니면 된다」며 nextTick으로 바꾸는 것이 이 스텝의 실제 실수예요. 「-아도」 뒤에 결과가 같다는 내용이 이어져요. 기록된 오답(process.nextTick(check))이 「1000번 확인했지만 응답이 없어요」를 출력해 거절되는 것을 실행으로 확인해요.'},
                               accepts=[([('  setTimeout(check, 0);\n', '  setTimeout(() => check(), 0);\n')],
                                         '화살표 함수로 감싸 예약해도 같은 0ms 타이머예요.')],
                               rejects=[([('  setTimeout(check, 0);\n', '  process.nextTick(check);\n')],
                                         'nextTick 콜백도 타이머보다 먼저 실행돼요. 계속 다시 예약하면 응답 타이머가 차례를 못 얻어요.'),
                                        ([('  setTimeout(check, 0);\n', '  queueMicrotask(check);\n')],
                                         'queueMicrotask도 마이크로태스크예요. Promise.then과 똑같이 타이머를 막아요.')]),
                          step(slug='nexttick-ready', title='준비 알림을 듣는 코드가 붙은 직후에 보내세요',
                               objectives=['이벤트는 보낼 때 듣고 있는 리스너에게만 전달된다는 것을 보고, process.nextTick으로 이미 걸린 Promise 작업보다 먼저 준비 알림을 보내요.'],
                               start=START_NEW,
                               intro=['입력은 연결 이름이에요. 다른 모듈이 미리 걸어 둔 Promise 작업이 연결로 `인사`를 보내요.',
                                      '입력 `db`로 실행하면 `준비 알림 받음` 줄이 없어요. 준비 알림은 인사보다 먼저 받아야 해요.'],
                               know='`emit`은 그 순간 듣고 있는 리스너만 불러요. 생성자 안에서 바로 보내면 `on`으로 듣기 전이라 알림이 사라져요. `process.nextTick(콜백)`은 지금 코드가 끝나자마자 실행되고, CommonJS 파일에서는 이미 걸린 Promise 작업보다도 먼저예요.',
                               todo=[TODO_RUN_BEFORE + ' `준비 알림 받음` 줄이 있는지 보세요.',
                                     '`고칠 곳` 아래 `this.announce();`를 `process.nextTick`과 화살표 함수로 예약하도록 고치세요.',
                                     TODO_RUN_AFTER, TODO_SUBMIT],
                               starter=S4_START, solution=S4_SOLUTION,
                               tests=[('db', '연결 객체 만듦\ndb: 준비 알림 받음\ndb: 인사 보냄'),
                                      ('cache', '연결 객체 만듦\ncache: 준비 알림 받음\ncache: 인사 보냄')],
                               success='연결 객체를 만든 뒤 준비 알림을 받고, 그다음 인사를 보내요.',
                               complexity=dict(prior='Promise 콜백이 타이머보다 먼저 실행되는 것을 봤어요.', new='process.nextTick은 Promise 작업보다도 먼저 실행돼요',
                                               changed='생성자의 준비 알림을 nextTick으로 예약', evidence='준비 알림 받음 줄이 있는지, 인사보다 먼저인지', lines=1),
                               narration=[
                                   ('say', '연결 객체가 준비되면 알리는 프로그램이에요. 인사는 다른 모듈의 Promise 작업이 보내요.', 'text:다른 모듈이 미리 걸어 둔 Promise 작업이 연결로 인사를 보내요.'),
                                   ('run',),
                                   ('say', '연결 객체 만듦과 인사 보냄만 있어요. 준비 알림 받음 줄이 없죠.', 'output'),
                                   ('say', '생성자 안에서 바로 알렸어요. 그때는 아직 on으로 듣기 전이에요.', 'code:this.announce();'),
                                   ('patch', *FIX4, 'nextTick으로 미뤄서, 지금 코드가 끝나자마자 알리게 해요.'),
                                   ('run',),
                                   ('say', '이제 준비 알림 받음이 나오고, 그다음에 인사 보냄이 나와요.', 'output'),
                                   ('say', 'Promise 작업이 먼저 걸려 있었는데도 nextTick 콜백이 앞섰어요.', 'text:CommonJS 파일에서는 이미 걸린 Promise 작업보다도 먼저예요.'),
                                   ('say', '조심하세요. Promise.resolve().then으로 미루면 미리 걸린 인사 작업 뒤가 돼요. 그러면 준비 전이라 인사를 못 보내요.', 'code:process.nextTick(() => this.announce());'),
                                   ('submit',)],
                               review={'Promise 작업이 먼저 걸려 있었는데도 nextTick 콜백이 앞섰어요.':
                                       '「먼저 걸려 있었는데도」 뒤에 예상과 반대 결과(nextTick이 앞섬)가 와요. 실제 출력에서 준비 알림이 인사보다 먼저인 것을 확인해요.',
                                       '조심하세요. Promise.resolve().then으로 미루면 미리 걸린 인사 작업 뒤가 돼요. 그러면 준비 전이라 인사를 못 보내요.':
                                       '「나중에 보내면 된다」며 Promise로 미루는 것이 이 스텝의 실제 실수예요. 기록된 오답이 「준비 전이라 인사 못 보냄」을 출력해 거절되는 것을 실행으로 확인해요.'},
                               accepts=[([('    process.nextTick(() => this.announce());\n', '    process.nextTick(this.announce.bind(this));\n')],
                                         'bind로 this를 연결 객체에 묶어 넘겨도 같은 nextTick 예약이에요.')],
                               rejects=[([('    process.nextTick(() => this.announce());\n', '    Promise.resolve().then(() => this.announce());\n')],
                                         'Promise 작업은 먼저 걸린 인사 작업 뒤에 실행돼요. 준비 전이라 인사를 못 보내요.'),
                                        ([('    process.nextTick(() => this.announce());\n', '    setTimeout(() => this.announce(), 0);\n')],
                                         '타이머는 Promise 작업보다 늦어요. 인사를 먼저 보내려다 준비 전이라 실패해요.'),
                                        ([('    process.nextTick(() => this.announce());\n', '    process.nextTick(this.announce);\n')],
                                         '메서드만 넘기면 announce 안의 this가 연결 객체가 아니라 실행이 오류로 끝나요.')]),
                      ]),
             ]),
        dict(title='긴 동기 작업은 모두를 기다리게 해요',
             objectives=['콜백 하나가 오래 계산하면 그동안 다른 콜백이 실행되지 못한다는 것을 보고, 계산을 타이머로 조각내 다른 콜백에 차례를 넘겨요.'],
             units=[
                 dict(title='조각으로 나누기',
                      objectives=['긴 동기 계산이 끝날 때까지 0ms 타이머도 기다린다는 것을 확인하고, 다음 조각을 타이머로 예약해 그 사이에 다른 콜백이 끼어들게 해요.'],
                      premise='이벤트 루프는 스레드 하나에서 콜백을 하나씩 실행해요. 한 콜백이 계산하는 동안에는 헬스 체크 같은 짧은 요청도 기다려요. 이 단원의 프로그램은 계산 조각이 끝날 때와 헬스 체크에 답할 때 한 줄씩 출력해요.',
                      steps=[
                          step(slug='split-long-work', title='계산 조각 사이에 헬스 체크가 끼어들게 하세요',
                               objectives=['긴 동기 계산은 그동안 0ms 타이머도 막는다는 것을 보고, 다음 조각을 타이머로 예약해 헬스 체크가 첫 조각 뒤에 답하게 해요.'],
                               start=START_NEW,
                               intro=['입력은 조각 수와 조각마다 계산할 횟수예요. 헬스 체크는 0ms 타이머로 예약돼 있어요.',
                                      '입력 `3 2000000`으로 실행하면 헬스 체크가 세 조각이 모두 끝난 뒤에야 답해요.'],
                               know='콜백 하나가 계산하는 동안 이벤트 루프는 다른 콜백을 실행하지 못해요. 다음 조각을 바로 부르지 않고 `setTimeout`으로 예약하면, 조각 사이에 먼저 예약된 타이머가 실행돼요. 함수에 `async`를 붙이거나 Promise로 예약하는 것만으로는 조각 사이에 타이머가 끼어들지 못해요.',
                               todo=[TODO_RUN_BEFORE + ' `헬스 체크 응답` 줄이 몇 번째 조각 뒤에 나오는지 보세요.',
                                     '`고칠 곳` 아래 `run(part + 1);`를 0ms 타이머로 예약하도록 고치세요.',
                                     TODO_RUN_AFTER, TODO_SUBMIT],
                               starter=S5_START, solution=S5_SOLUTION,
                               tests=[('3 2000000', '작업 1 끝\n헬스 체크 응답: 작업 1/3 끝난 때\n작업 2 끝\n작업 3 끝\n모든 작업 끝'),
                                      ('2 2000000', '작업 1 끝\n헬스 체크 응답: 작업 1/2 끝난 때\n작업 2 끝\n모든 작업 끝'),
                                      ('4 1000000', '작업 1 끝\n헬스 체크 응답: 작업 1/4 끝난 때\n작업 2 끝\n작업 3 끝\n작업 4 끝\n모든 작업 끝')],
                               success='헬스 체크 응답이 첫 조각 바로 뒤에 나오고, 모든 조각이 끝까지 계산돼요.',
                               complexity=dict(prior='마이크로태스크가 타이머를 막는 것과 0ms 타이머의 예약 순서를 봤어요.', new='긴 동기 작업은 이벤트 루프 전체를 막아요. 조각으로 나눠 차례를 넘겨요',
                                               changed='다음 조각을 직접 부르던 것을 0ms 타이머로 예약', evidence='헬스 체크 응답 줄의 위치와 그때의 작업 진행 수', lines=1),
                               narration=[
                                   ('say', '무거운 계산을 세 조각으로 하는 프로그램이에요. 헬스 체크는 0ms 타이머로 예약돼 있어요.', 'text:입력 3 2000000으로 실행하면 헬스 체크가 세 조각이 모두 끝난 뒤에야 답해요.'),
                                   ('run',),
                                   ('say', '작업 1, 2, 3이 모두 끝난 다음에야 헬스 체크가 답했어요.', 'output'),
                                   ('say', '한 조각이 끝나면 다음 조각을 바로 불러요. 세 조각이 한 콜백 안에서 이어서 돌아요.', 'code:run(part + 1);'),
                                   ('patch', *FIX5, '다음 조각을 0ms 타이머로 예약해요.'),
                                   ('run',),
                                   ('say', '이제 작업 1 끝 바로 다음에 헬스 체크가 답했어요.', 'output'),
                                   ('say', '헬스 체크 타이머가 먼저 예약돼 있어서 두 번째 조각 앞에서 실행됐어요.', 'text:조각 사이에 먼저 예약된 타이머가 실행돼요.'),
                                   ('say', '조심하세요. run에 async를 붙이면 나눈 것처럼 보여요. 하지만 await가 없으면 그대로 한 번에 돌아서 헬스 체크는 맨 뒤예요.', 'code:function run(part) {'),
                                   ('submit',)],
                               review={'조심하세요. run에 async를 붙이면 나눈 것처럼 보여요. 하지만 await가 없으면 그대로 한 번에 돌아서 헬스 체크는 맨 뒤예요.':
                                       '「async를 붙이면 비동기가 된다」는 것이 이 주제의 대표적인 오해예요. 기록된 오답(async function run)이 헬스 체크를 3/3 뒤에 출력해 거절되는 것을 실행으로 확인해요.'},
                               accepts=[([('    setTimeout(() => run(part + 1), 0);\n', '    setTimeout(run, 0, part + 1);\n')],
                                         'setTimeout의 셋째 인자로 다음 조각 번호를 넘겨도 같은 0ms 타이머 예약이에요.'),
                                        ([('    setTimeout(() => run(part + 1), 0);\n', '    setImmediate(() => run(part + 1));\n')],
                                         'setImmediate도 이벤트 루프를 한 바퀴 돌게 해요. 조각 계산이 1ms보다 오래 걸려 헬스 체크 타이머가 그 앞에서 실행돼요.')],
                               rejects=[([('    setTimeout(() => run(part + 1), 0);\n', '    Promise.resolve().then(() => run(part + 1));\n')],
                                         'Promise 콜백은 마이크로태스크라 타이머보다 먼저 실행돼요. 헬스 체크는 여전히 모든 조각 뒤예요.'),
                                        ([('    setTimeout(() => run(part + 1), 0);\n', '    run(part + 1);\n'), ('function run(part) {', 'async function run(part) {')],
                                         'async를 붙여도 await가 없으면 함수는 끝까지 한 번에 실행돼요. 조각 사이에 끼어들 틈이 없어요.'),
                                        ([('    setTimeout(() => run(part + 1), 0);\n', '    process.nextTick(() => run(part + 1));\n')],
                                         'nextTick 콜백은 타이머보다 먼저 실행돼요. 조각이 계속 앞서서 헬스 체크가 맨 뒤예요.')]),
                      ]),
                 dict(title='도전: 서버 시작 순서',
                      objectives=['await 뒤에 이어 붙이기, nextTick으로 알리기, 타이머로 조각 나누기를 한 프로그램에서 함께 써요.'],
                      premise='작은 서버가 경로 목록을 읽고(캐시 또는 디스크), 서버 객체가 listening을 알리면 듣기 시작해요. 그다음 무거운 색인을 조각으로 하며, 그사이 헬스 체크에 답해야 해요.',
                      steps=[
                          step(slug='event-loop-challenge', title='경로를 읽고, 듣기 시작하고, 색인 중에도 헬스 체크에 답하세요',
                               objectives=['경로를 읽은 Promise 뒤에 서버를 시작하고, listening을 nextTick으로 알리고, 색인 조각을 타이머로 나눠 출력 순서를 맞춰요.'],
                               start=START_NEW,
                               intro=['입력은 경로를 읽을 곳(`캐시` 또는 `디스크`)과 색인 조각 수예요.',
                                      '입력 `디스크 3`으로 실행하면 `경로 2개 읽음` 한 줄만 나와요. 서버가 듣기 시작하지 못했어요.',
                                      '고칠 곳이 세 군데예요. 하나씩 고치고 매번 실행해 출력 순서가 어떻게 바뀌는지 보세요.'],
                               know='끝난 뒤의 일은 그 Promise의 `then`에, 듣는 코드가 붙은 직후의 알림은 `process.nextTick`에, 다른 콜백에 차례를 넘길 조각은 `setTimeout`에 맡겨요.',
                               todo=[TODO_RUN_BEFORE + ' 어떤 줄이 나오고 어떤 줄이 빠졌는지 보세요.',
                                     '`고칠 곳(1)`의 두 줄을 `loadRoutes()`가 돌려준 Promise의 `then`으로 `startServer`를 부르는 한 줄로 바꾸세요.',
                                     '`고칠 곳(2)`의 `this.emit(\'listening\');`을 `process.nextTick`으로 예약하세요.',
                                     '`고칠 곳(3)`의 `index(part + 1);`을 0ms 타이머로 예약하세요.',
                                     TODO_RUN_AFTER, TODO_SUBMIT],
                               starter=S6_START, solution=S6_SOLUTION,
                               tests=[('디스크 3', '경로 2개 읽음\n듣기 시작: /health /orders\n색인 1/3\n헬스 체크 응답: 색인 1/3\n색인 2/3\n색인 3/3'),
                                      ('캐시 2', '경로 2개 읽음\n듣기 시작: /health /orders\n색인 1/2\n헬스 체크 응답: 색인 1/2\n색인 2/2'),
                                      ('디스크 1', '경로 2개 읽음\n듣기 시작: /health /orders\n색인 1/1\n헬스 체크 응답: 색인 1/1')],
                               success='캐시와 디스크 모두 경로를 읽은 뒤 듣기 시작하고, 헬스 체크 응답이 첫 색인 조각 바로 뒤에 나와요.',
                               complexity=dict(prior='await 뒤 이어 붙이기, nextTick, 타이머로 조각 나누기를 따로 고쳐 봤어요.', new='세 가지 실행 순서를 한 프로그램에서 함께 맞추기',
                                               changed='서버 시작을 then으로, listening 알림을 nextTick으로, 다음 색인 조각을 타이머로', evidence='경로 읽음·듣기 시작·색인·헬스 체크 줄의 순서', lines=3),
                               narration=[
                                   ('say', '경로를 디스크에서 읽고 서버를 시작하는 경우예요.', 'text:입력은 경로를 읽을 곳(캐시 또는 디스크)과 색인 조각 수예요.'),
                                   ('run',),
                                   ('say', '경로 2개 읽음 한 줄뿐이에요. 듣기 시작도, 색인도 없어요.', 'output'),
                                   ('say', '경로를 읽기도 전에 서버를 만들고 있어요. 먼저 이것부터 고칠게요.', 'code:startServer();'),
                                   ('patch', *FIX6A, 'loadRoutes가 돌려준 Promise 뒤에 서버를 시작해요.'),
                                   ('run',),
                                   ('say', '여전히 경로 2개 읽음뿐이에요. 서버가 알린 listening을 아무도 못 들었어요.', 'output'),
                                   ('say', '생성자에서 바로 알리고 있어요. on으로 듣는 건 그다음 줄이죠.', "code:this.emit('listening');"),
                                   ('patch', *FIX6B, '알림을 nextTick으로 미뤄요.'),
                                   ('run',),
                                   ('say', '듣기 시작과 색인이 나왔어요. 그런데 헬스 체크는 색인이 다 끝난 뒤에야 답해요.', 'output'),
                                   ('say', '색인 조각이 다음 조각을 바로 불러서 틈이 없어요.', 'code:index(part + 1);'),
                                   ('patch', *FIX6C, '다음 조각을 0ms 타이머로 예약해요.'),
                                   ('run',),
                                   ('say', '이제 첫 색인 조각 바로 다음에 헬스 체크가 답해요.', 'output'),
                                   ('say', '조심하세요. 서버 시작을 0ms 타이머로 미루면 캐시에서는 맞아 보여요. 디스크에서는 경로를 읽기 전에 서버가 시작돼 실행이 오류로 끝나요.', 'code:loadRoutes().then(startServer);'),
                                   ('submit',)],
                               review={'조심하세요. 서버 시작을 0ms 타이머로 미루면 캐시에서는 맞아 보여요. 디스크에서는 경로를 읽기 전에 서버가 시작돼 실행이 오류로 끝나요.':
                                       '경로 읽기를 기다리는 대신 0ms 타이머로 미루는 것이 이 도전의 실제 실수예요. 기록된 오답이 디스크 입력에서 routes가 null이라 오류로 끝나 거절되는 것을 실행으로 확인해요.'},
                               accepts=[([('loadRoutes().then(startServer);\n', 'loadRoutes().then(() => startServer());\n'),
                                          ('    setTimeout(() => index(part + 1), 0);\n', '    setTimeout(index, 0, part + 1);\n')],
                                         '화살표 함수로 감싸 then에 넘기고 셋째 인자로 조각 번호를 넘겨도 순서는 같아요.')],
                               rejects=[([('loadRoutes().then(startServer);\n', 'loadRoutes();\nsetTimeout(startServer, 0);\n')],
                                         '0ms 타이머는 경로 읽기를 기다리지 않아요. 디스크에서는 경로가 null인 채로 서버가 시작돼 routes.join에서 오류가 나요.'),
                                        ([("    process.nextTick(() => this.emit('listening'));\n", "    Promise.resolve().then(() => this.emit('listening'));\n"),
                                          ('    setTimeout(() => index(part + 1), 0);\n', '    Promise.resolve().then(() => index(part + 1));\n')],
                                         '조각을 Promise 콜백으로 이어 붙이면 마이크로태스크라 헬스 체크 타이머가 끼어들지 못해요.')]),
                      ]),
             ]),
    ],
)
LESSON.update(
    after='java-react', sequence_prerequisites=['network-tcp'],
    sequence_rationale=('node_deep_rationale',
                        'Node 심화 수업 A(node-event-loop)와 B(node-backpressure)는 과정 맨 끝(java-react 뒤)에 둔다. '
                        '공개 과정에서 JavaScript 기초(web-todo-dom)가 화면 묶음에 있고, 서버 쪽 지식은 네트워크 · TCP(network-tcp)에서 온다. '
                        'web-todo-dom은 저장소 카탈로그에 없는 운영 수업이라 과정 참조의 선수는 network-tcp만 두고, JavaScript 기초는 PRD의 선수 지식에 적는다. '
                        '선수는 진도 잠금이 아니다. 기존 수업의 상대 순서와 선수 관계는 유지한다(2026-12-07 #33).'),
    release={'at': '2026-12-07T00:00:00Z', 'summary': 'Node 이벤트 루프와 역압 수업 2개를 추가했어요.',
             'reason': '이슈 #33(#10 분할)으로 기존 Node 실행만 쓰는 서버 실행 심화 선택 수업을 만들었어요.',
             'details': ['이벤트 루프: 동기 코드·setTimeout·await와 Promise·process.nextTick의 실행 순서와 긴 동기 작업 나누기를 6단계로 다뤄요.',
                         '역압과 대기 상한: write() 반환값, drain 기다리기, 동시 실행 수 제한, 실패해도 자리 돌려주기, 대기열 상한 초과 거절을 6단계로 다뤄요.',
                         '모두 기존 Node 한 파일 실행으로 채점해요. 시간을 재지 않고 출력 순서·바이트 수·거절 수로 판정해요. 새 플레이어가 필요하지 않아요.',
                         '기존 수업의 순서·문제·학습 기록은 그대로예요. 새 수업은 과정 맨 끝에 붙여요.']},
    openings=['이 수업에서는 Node가 콜백을 어떤 순서로 실행하는지 배워요.',
              '먼저 0ms 타이머와 await가 언제 실행되는지 보고, Promise와 nextTick이 타이머보다 먼저 끼어드는 것을 확인해요. 마지막엔 긴 계산을 조각내 다른 요청이 끼어들게 해요.'],
    challenge_reason='Promise 뒤에 이어 붙이기, nextTick 알림, 타이머로 조각 나누기를 한 서버 시작 프로그램에 묶는 마지막 문제를 실제 Node 실행의 출력 순서로 채점해요.',
)
