"""N2 Node 역압과 대기 상한(이슈 #33 수업 B): write() 반환값 → drain 기다리기 → 세마포어로 동시 실행 제한 → 실패해도 자리 돌려주기 → 대기열 상한 초과 거절.

기존 `javascript` 런타임(앱이 찾은 Node, main.js 하나, CommonJS)으로 채점하므로 앱 릴리스가 필요 없어요.
느린 소비자는 조각마다 이벤트 루프를 한 바퀴(setImmediate) 도는 Writable이고, 작업의 「차례」도 setImmediate예요.
그래서 판정은 시간 측정이 아니라 바이트 수·동시 실행 수·거절 수예요.
"""
from common import START_NEW, TODO_RUN_BEFORE, TODO_RUN_AFTER, TODO_SUBMIT
from n1_node_event_loop import (ADDED_ON, NODE_GRADING, NODE_NARRATION, NODE_RESET, NODE_VERIFY, STRATEGY, step)

APPROVAL = dict(
    status='approved', mode='delegated_scope', by='오너의 위임 결정(2026-12-06, 이슈 #10 분할 계획 6절)',
    evidence='2026-12-06 오너 결정: #10을 하위 이슈 #21~#34로 나누고 「사람 검토 없이 위임 진행. 검증은 실제 실행 근거로 보고」. '
             '#33 수업 B 범위(느린 소비자에게 write() 반환값 무시 → 메모리에 쌓임 → drain 기다리기 → 세마포어와 대기열 상한 초과 거절)로 만든 수업이에요. '
             '이 PRD와 문제 내용을 사람이 개별 검토했다고 주장하지 않아요.')

INPUT2 = "const [count, size] = require('fs').readFileSync(0, 'utf8').trim().split(/\\s+/).map(Number);\n"
CONSUMER = r"""const { Writable } = require('stream');
let received = 0;

// 받는 쪽(느린 소비자): 조각 하나를 받을 때마다 이벤트 루프를 한 바퀴 돈 뒤에야 다음 조각을 받아요.
const out = new Writable({
  highWaterMark: 16, // 16바이트 이상 쌓이면 「그만 보내 주세요」(false)라고 알려요.
  write(chunk, encoding, done) {
    received += chunk.length;
    setImmediate(done);
  },
});
"""

# ---------------------------------------------------------------- 1. write의 반환값
S1_START = "// 입력: 보낼 조각 수와 조각 크기(바이트)\n" + INPUT2 + CONSUMER + r"""
for (let i = 1; i <= count; i++) {
  // 고칠 곳: write가 돌려주는 값을 버리고 있어요. 받아서 출력에 넣어요.
  out.write('x'.repeat(size));
  console.log('조각 ' + i + ' · 대기 ' + out.writableLength + '바이트');
}
out.end(() => console.log('받은 바이트 ' + received));
"""
FIX1 = ("""  // 고칠 곳: write가 돌려주는 값을 버리고 있어요. 받아서 출력에 넣어요.
  out.write('x'.repeat(size));
  console.log('조각 ' + i + ' · 대기 ' + out.writableLength + '바이트');
""", """  // write는 쌓인 양이 highWaterMark보다 작으면 true, 같거나 크면 false예요. false여도 조각은 버퍼에 들어가요.
  const ok = out.write('x'.repeat(size));
  console.log('조각 ' + i + ' · write → ' + ok + ' · 대기 ' + out.writableLength + '바이트');
""")
S1_SOLUTION = S1_START.replace(*FIX1)

# ---------------------------------------------------------------- 2. drain 기다리기
S2_START = "const { once } = require('events');\n// 입력: 보낼 조각 수와 조각 크기(바이트)\n" + INPUT2 + CONSUMER + r"""let peak = 0;

async function produce() {
  for (let i = 1; i <= count; i++) {
    const ok = out.write('x'.repeat(size));
    peak = Math.max(peak, out.writableLength);
    // 고칠 곳: false를 받으면 버퍼가 비워졌다는 알림(drain)을 기다린 뒤에 다음 조각을 보내요.
  }
  out.end();
}

out.on('finish', () => console.log('보낸 조각 ' + count + '개 · 받은 바이트 ' + received + ' · 최대 대기 ' + peak + '바이트'));
produce();
"""
FIX2 = ("""    // 고칠 곳: false를 받으면 버퍼가 비워졌다는 알림(drain)을 기다린 뒤에 다음 조각을 보내요.
""", """    // false면 받는 쪽이 버퍼를 다 비웠다는 drain 이벤트까지 기다려요. once는 그 이벤트에 끝나는 Promise예요.
    if (!ok) await once(out, 'drain');
""")
S2_SOLUTION = S2_START.replace(*FIX2)

# ---------------------------------------------------------------- 3~5. 세마포어
SEM_CLASS = r"""// 세마포어: 동시에 max개까지만 자리를 내주고, 나머지는 줄을 세워요.
class Semaphore {
  constructor(max) {
    this.max = max;
    this.active = 0;
    this.waiters = [];
  }

  acquire() {
    if (this.active < this.max) {
      this.active++;
      return Promise.resolve();
    }
    return new Promise(resolve => this.waiters.push(resolve));
  }

  release() {
    const next = this.waiters.shift();
    if (next) next(); // 자리를 줄의 맨 앞 대기자에게 그대로 넘겨요.
    else this.active--;
  }
}

// 이벤트 루프를 한 바퀴 도는 「차례」예요. 작업은 차례를 몇 번 기다려야 끝나요.
const turn = () => new Promise(resolve => setImmediate(resolve));
"""

S3_START = "// 입력: 작업마다 걸리는 차례 수\nconst costs = require('fs').readFileSync(0, 'utf8').trim().split(/\\s+/).map(Number);\n\n" + SEM_CLASS + r"""
const sem = new Semaphore(2);
let running = 0;
let maxRunning = 0;

async function job(id, cost) {
  // 고칠 곳(1): 자리를 얻을 때까지 기다린 뒤에 시작해요.
  running++;
  maxRunning = Math.max(maxRunning, running);
  console.log('작업 ' + id + ' 시작 · 실행 중 ' + running);
  for (let t = 0; t < cost; t++) await turn();
  running--;
  console.log('작업 ' + id + ' 끝');
  // 고칠 곳(2): 다 쓴 자리를 돌려줘요.
}

Promise.all(costs.map((cost, i) => job(i + 1, cost)))
  .then(() => console.log('최대 동시 실행 ' + maxRunning));
"""
FIX3A = ("""  // 고칠 곳(1): 자리를 얻을 때까지 기다린 뒤에 시작해요.
""", """  // 자리가 날 때까지 기다려요. 자리가 없으면 acquire의 Promise가 줄에 서 있다가 release 때 끝나요.
  await sem.acquire();
""")
FIX3B = ("""  // 고칠 곳(2): 다 쓴 자리를 돌려줘요.
""", """  // 다 쓴 자리를 돌려줘요. 줄에 대기자가 있으면 그 작업이 이어서 시작돼요.
  sem.release();
""")
S3_SOLUTION = S3_START.replace(*FIX3A).replace(*FIX3B)

S4_START = "// 입력: 작업마다 걸리는 차례 수. x는 도중에 실패하는 작업이에요.\nconst tasks = require('fs').readFileSync(0, 'utf8').trim().split(/\\s+/);\n\n" + SEM_CLASS + r"""
const sem = new Semaphore(2);
let started = 0;
let finished = 0;
let failed = 0;

async function work(id, cost) {
  started++;
  console.log('작업 ' + id + ' 시작');
  await turn();
  if (cost === 'x') throw new Error('업로드 실패');
  for (let t = 1; t < Number(cost); t++) await turn();
  finished++;
  console.log('작업 ' + id + ' 끝');
}

async function job(id, cost) {
  await sem.acquire();
  // 고칠 곳: work가 오류를 던지면 아래 줄까지 오지 못해요. 실패해도 자리를 돌려줘야 해요.
  await work(id, cost);
  sem.release();
}

tasks.forEach((cost, i) => job(i + 1, cost).catch(error => {
  failed++;
  console.log('작업 ' + (i + 1) + ' 실패: ' + error.message);
}));

// 더 실행할 콜백이 없어 프로그램이 끝날 때 요약을 출력해요.
process.on('exit', () => console.log('끝 ' + finished + ' · 실패 ' + failed + ' · 시작 못 함 ' + (tasks.length - started)));
"""
FIX4 = ("""  // 고칠 곳: work가 오류를 던지면 아래 줄까지 오지 못해요. 실패해도 자리를 돌려줘야 해요.
  await work(id, cost);
  sem.release();
""", """  // finally는 work가 끝나든 오류를 던지든 실행돼요. 오류는 그대로 job 밖으로 전해져 실패로 세요.
  try {
    await work(id, cost);
  } finally {
    sem.release();
  }
""")
S4_SOLUTION = S4_START.replace(*FIX4)

SEM_QUEUE_CLASS = r"""// 세마포어: 동시에 max개까지만 자리를 내주고, 나머지는 maxQueue개까지 줄을 세우려고 해요.
class Semaphore {
  constructor(max, maxQueue) {
    this.max = max;
    this.maxQueue = maxQueue;
    this.active = 0;
    this.waiters = [];
    this.longest = 0;
  }

  acquire() {
    if (this.active < this.max) {
      this.active++;
      return Promise.resolve();
    }
    // 고칠 곳: 줄이 이미 maxQueue개면 세우지 말고 바로 거절해요.
    const waiting = new Promise(resolve => this.waiters.push(resolve));
    this.longest = Math.max(this.longest, this.waiters.length);
    return waiting;
  }

  release() {
    const next = this.waiters.shift();
    if (next) next(); // 자리를 줄의 맨 앞 대기자에게 그대로 넘겨요.
    else this.active--;
  }
}

// 이벤트 루프를 한 바퀴 도는 「차례」예요.
const turn = () => new Promise(resolve => setImmediate(resolve));
"""
FIX5 = ("""    // 고칠 곳: 줄이 이미 maxQueue개면 세우지 말고 바로 거절해요.
""", """    // 줄이 이미 가득하면 기다리게 하지 않고 바로 실패한 Promise를 돌려줘요(빨리 거절하기).
    if (this.waiters.length >= this.maxQueue) return Promise.reject(new Error('대기열 가득 참'));
""")

S5_START = "// 입력: 한꺼번에 들어온 요청 수\nconst count = Number(require('fs').readFileSync(0, 'utf8').trim());\n\n" + SEM_QUEUE_CLASS + r"""
const sem = new Semaphore(2, 2); // 동시에 2개 처리, 줄은 2개까지
let done = 0;
let rejected = 0;

async function handle(id) {
  try {
    await sem.acquire();
  } catch (error) {
    rejected++;
    console.log('요청 ' + id + ' 거절: ' + error.message);
    return;
  }
  try {
    await turn();
    await turn();
    done++;
    console.log('요청 ' + id + ' 처리');
  } finally {
    sem.release();
  }
}

const requests = [];
for (let id = 1; id <= count; id++) requests.push(handle(id));
Promise.all(requests).then(() => console.log('처리 ' + done + ' · 거절 ' + rejected + ' · 가장 긴 줄 ' + sem.longest));
"""
S5_SOLUTION = S5_START.replace(*FIX5)

# ---------------------------------------------------------------- 6. 도전
S6_START = r"""const { Writable } = require('stream');
const { once } = require('events');
// 입력: 한꺼번에 들어온 업로드 요청 수와 요청마다 쓸 4바이트 조각 수
const [count, chunks] = require('fs').readFileSync(0, 'utf8').trim().split(/\s+/).map(Number);
let received = 0;

// 모든 요청이 함께 쓰는 느린 로그예요. 16바이트 이상 쌓이면 false를 돌려줘요.
const log = new Writable({
  highWaterMark: 16,
  write(chunk, encoding, done) {
    received += chunk.length;
    setImmediate(done);
  },
});

""" + SEM_QUEUE_CLASS.replace('    // 고칠 곳: 줄이 이미 maxQueue개면 세우지 말고 바로 거절해요.\n', '    // 고칠 곳(3): 줄이 이미 maxQueue개면 세우지 말고 바로 거절해요.\n').replace(
    "\n// 이벤트 루프를 한 바퀴 도는 「차례」예요.\nconst turn = () => new Promise(resolve => setImmediate(resolve));\n", '') + r"""
const sem = new Semaphore(2, 2); // 동시에 2개 업로드, 줄은 2개까지
let running = 0;
let maxRunning = 0;
let peak = 0;
let saved = 0;
let rejected = 0;

async function upload(id) {
  running++;
  maxRunning = Math.max(maxRunning, running);
  for (let c = 0; c < chunks; c++) {
    const ok = log.write('#' + id + '--');
    peak = Math.max(peak, log.writableLength);
    // 고칠 곳(1): 로그가 false를 돌려주면 drain까지 기다려요.
  }
  running--;
}

async function handle(id) {
  try {
    // 고칠 곳(2): 자리를 얻을 때까지 기다려요.
    sem.acquire();
  } catch (error) {
    rejected++;
    console.log('요청 ' + id + ' 거절: ' + error.message);
    return;
  }
  try {
    await upload(id);
    saved++;
    console.log('요청 ' + id + ' 저장');
  } finally {
    sem.release();
  }
}

const requests = [];
for (let id = 1; id <= count; id++) requests.push(handle(id));
Promise.all(requests).then(() => log.end());
log.on('finish', () => console.log('저장 ' + saved + ' · 거절 ' + rejected + ' · 최대 동시 ' + maxRunning
  + ' · 최대 대기 ' + peak + '바이트 · 받은 바이트 ' + received));
"""
FIX6A = ("""    // 고칠 곳(1): 로그가 false를 돌려주면 drain까지 기다려요.
""", """    // 로그가 가득 찼다고(false) 하면 비워질 때까지 기다려요.
    if (!ok) await once(log, 'drain');
""")
FIX6B = ("""    // 고칠 곳(2): 자리를 얻을 때까지 기다려요.
    sem.acquire();
""", """    // 자리를 얻을 때까지 기다려요. 거절되면 catch로 가요.
    await sem.acquire();
""")
FIX6C = ("""    // 고칠 곳(3): 줄이 이미 maxQueue개면 세우지 말고 바로 거절해요.
""", """    // 줄이 이미 가득하면 바로 거절해요.
    if (this.waiters.length >= this.maxQueue) return Promise.reject(new Error('대기열 가득 참'));
""")
S6_SOLUTION = S6_START.replace(*FIX6A).replace(*FIX6B).replace(*FIX6C)


LESSON = dict(
    key='node-backpressure', folder='node_backpressure', pilot='압', revision=2,
    category='network', category_title='네트워크', track=None,
    category_evidence='받는 쪽이 느릴 때 보내는 쪽이 멈추는 역압(TCP 흐름 제어와 같은 원리)과 서버의 동시 처리·대기열 상한을 다루는 서버 실행 심화 수업이에요.',
    track_evidence='트랙 없음: 새 수업의 트랙(필수·고급)은 사용자 승인 없이 정하지 않아요.',
    added_on=ADDED_ON, approval=APPROVAL,
    origin='이슈 #33 수업 B(#10 분할, 2026-12-06 오너 위임 결정)로 새로 만든 Node 심화 선택 수업.',
    decided_by='오너 위임: 2026-12-06 #10 분할 계획 결정(분류는 작성자 판단)',
    grading=NODE_GRADING, reset=NODE_RESET, narration_policy=NODE_NARRATION, verification=NODE_VERIFY,
    learning_strategy=STRATEGY,
    title='역압과 대기 상한 · 받는 쪽이 느릴 때',
    audience='이벤트 루프 수업에서 await·Promise·setImmediate의 실행 순서를 본 학습자. 네트워크 수업으로 TCP가 바이트 흐름이라는 것을 아는 사람',
    prerequisites=['await로 Promise가 끝날 때까지 기다리고, 콜백이 이벤트 루프의 차례를 얻어야 실행된다는 것을 알아요(이벤트 루프 · 먼저 적은 코드가 먼저 실행되지 않아요).',
                   'TCP 연결은 보내는 쪽과 받는 쪽 사이의 바이트 흐름이라는 것을 알아요(네트워크 · TCP 바이트 흐름과 메시지 경계).'],
    objectives=['Writable의 write()가 쌓인 양이 highWaterMark 이상이면 false를 돌려주지만 조각은 버리지 않는다는 것을 보고, false를 무시하면 보낸 만큼 메모리에 쌓인다는 것을 바이트 수로 확인해요.',
                'false를 받으면 drain 이벤트까지 기다려, 받는 쪽이 느려도 쌓이는 양을 highWaterMark 근처로 묶어요.',
                '세마포어로 동시 실행 수를 제한하고, 실패해도 자리를 돌려주고, 대기열이 가득 차면 기다리게 하지 않고 바로 거절해 기다리는 양에 상한을 둬요.'],
    scope=['Node 한 파일(CommonJS)에서 highWaterMark 16바이트인 느린 Writable(조각마다 setImmediate), write()의 반환값과 writableLength, '
           'events.once로 drain 기다리기, Promise로 만든 작은 세마포어(acquire·release, 줄의 맨 앞에 자리 넘기기), try-finally로 자리 돌려주기, '
           '대기열 상한을 넘는 요청을 실패한 Promise로 바로 거절하기'],
    out_of_scope=['pipe·pipeline이 역압을 대신 처리하는 방법', '실제 TCP 소켓의 커널 버퍼와 흐름 제어 창(window) 크기', 'Readable의 pause·resume과 읽기 쪽 highWaterMark',
                  '시간 제한(timeout)으로 기다림 끊기와 재시도', 'worker_threads로 CPU 작업 옮기기(삭제된 #11 수업은 복구하지 않아요)'],
    sources=[
        ('https://nodejs.org/api/stream.html#writablewritechunk-encoding-callback',
         'write()는 내부 버퍼가 highWaterMark보다 작으면 true, 그렇지 않으면 false를 돌려줘요. false여도 조각은 버퍼에 들어가요. false를 받으면 drain이 올 때까지 쓰기를 멈추라고 권해요.',
         'Node 공식 API 문서예요. 16바이트 버퍼에 4바이트 조각을 쓰면 넷째부터 false이고, 그래도 받은 바이트는 보낸 바이트와 같은 것을 실행으로 확인해요.'),
        ('https://nodejs.org/en/learn/modules/backpressuring-in-streams',
         '반환값을 무시하고 계속 쓰면 받는 쪽이 처리하지 못한 데이터가 메모리에 쌓여요. 이것을 막는 것이 역압(backpressure)이에요.',
         'Node 공식 안내예요. 반환값을 무시하면 최대 대기 바이트가 보낸 바이트 전체가 되고, drain을 기다리면 16바이트에 머무는 것을 실행으로 확인해요.'),
        ('https://nodejs.org/api/events.html#eventsonceemitter-name-options',
         'events.once(emitter, name)은 그 이벤트가 한 번 일어나면 끝나는 Promise를 돌려줘요.',
         'Node 공식 API 문서예요. await once(out, \'drain\')으로 drain까지 기다려요.'),
        ('https://nodejs.org/en/learn/asynchronous-work/dont-block-the-event-loop',
         '서버는 이벤트 루프 하나로 많은 요청을 번갈아 처리해요. 한꺼번에 받아들인 일이 많으면 모두가 늦어져요.',
         'Node 공식 안내예요. 이 수업은 동시 실행 수와 대기열 길이를 세마포어로 직접 세서 출력해요.'),
        ('https://www.rfc-editor.org/rfc/rfc9293#section-3.8.6',
         'TCP는 받는 쪽이 알려 준 창(window)만큼만 보내게 해서, 받는 쪽이 느리면 보내는 쪽이 멈춰요.',
         'RFC 9293이에요. Writable의 false·drain은 같은 원리(받는 쪽이 속도를 정함)를 프로그램 안에서 보여 주는 모형이고, 실제 소켓 창 크기는 이 수업에서 재지 않아요.'),
    ],
    description='느린 받는 쪽에 조각을 보내는 프로그램과, 동시에 몰려든 요청을 처리하는 프로그램을 고쳐요. 쌓인 바이트, 동시 실행 수, 거절 수를 출력으로 세요.',
    brief=('받는 쪽이 느릴 때 쓰기를 멈추는 역압(write의 false와 drain)과, 동시 실행 수 제한·대기열 상한으로 기다림의 양을 묶는 방법을 다뤄요.',
           '보내는 쪽이 받는 쪽 속도를 무시하면 메모리에 쌓이고, 요청을 모두 받아들이면 줄이 끝없이 길어지는 것을 숫자로 보고 고쳐요.',
           ['write가 false면 drain까지 기다려요.', '동시 실행은 세마포어로 2개까지만.', '줄이 가득 차면 바로 거절해요.'],
           '실제 Node로 JavaScript 파일 하나를 실행해요. 느린 받는 쪽은 조각마다 이벤트 루프를 한 바퀴 도는 모형이라 결과가 늘 같아요.',
           '받는 쪽이 느린데 보내는 쪽이 계속 보내면 그 데이터는 어디에 있을까요?'),
    representative=dict(slug='bounded-upload-challenge',
                        expected_action='drain을 기다리고, 자리를 await로 얻고, 줄이 가득 차면 바로 거절하도록 세 곳을 고쳐요.',
                        acceptance='동시 업로드는 2개, 줄은 2개까지이고 나머지는 거절되며, 로그에 쌓인 양은 highWaterMark 근처에 머물고 받은 바이트는 저장한 요청의 바이트와 같아야 해요.',
                        reset='준비 코드와 입력으로 돌아가요.',
                        narration='고칠 곳을 하나씩 고치고 매번 실행해 최대 대기 바이트·최대 동시·거절 수가 어떻게 바뀌는지 읽어요.'),
    chapters=[
        dict(title='받는 쪽이 느리면 보내기를 멈춰요',
             objectives=['write()의 false가 「그만 보내 주세요」라는 신호이고, 무시하면 보낸 만큼 메모리에 쌓인다는 것을 보고 drain까지 기다려요.'],
             units=[
                 dict(title='write의 false와 drain',
                      objectives=['write()가 쌓인 양이 highWaterMark 이상이면 false를 돌려주지만 조각은 받아 둔다는 것을 확인해요.',
                                  'false를 받으면 drain까지 기다려 쌓이는 양을 highWaterMark 근처로 묶어요.'],
                      premise='받는 쪽은 highWaterMark가 16바이트인 Writable이에요. 조각 하나를 받을 때마다 이벤트 루프를 한 바퀴 돈 뒤에야 다음 조각을 받아서, 보내는 쪽보다 느려요. writableLength는 아직 처리하지 못하고 쌓인 바이트예요.',
                      steps=[
                          step(slug='write-returns-false', title='write가 돌려주는 값을 출력하세요',
                               objectives=['write()는 쌓인 양이 highWaterMark보다 작으면 true, 같거나 크면 false를 돌려주고, false여도 조각을 버리지 않는다는 것을 출력으로 확인해요.'],
                               start=START_NEW,
                               intro=['입력은 보낼 조각 수와 조각 크기예요. 입력 `8 4`면 4바이트 조각 여덟 개를 보내요.',
                                      '지금은 조각마다 쌓인 바이트만 출력하고, `write`가 돌려주는 값은 버리고 있어요.'],
                               know='`write(조각)`은 조각을 버퍼에 넣고, 쌓인 양(`writableLength`)이 `highWaterMark`보다 작으면 `true`, 같거나 크면 `false`를 돌려줘요. `false`는 「그만 보내 주세요」라는 부탁이에요. 조각을 거절한다는 뜻이 아니에요.',
                               todo=[TODO_RUN_BEFORE + ' 조각마다 쌓인 바이트가 어떻게 늘어나는지 보세요.',
                                     '`고칠 곳` 아래 `write` 줄을 `const ok = `로 반환값을 받도록 고치세요.',
                                     '출력 줄을 `조각 번호 · write → ok · 대기 바이트` 모양으로 고치세요. 예: `조각 1 · write → true · 대기 4바이트`',
                                     TODO_RUN_AFTER, TODO_SUBMIT],
                               starter=S1_START, solution=S1_SOLUTION,
                               tests=[('8 4', '조각 1 · write → true · 대기 4바이트\n조각 2 · write → true · 대기 8바이트\n조각 3 · write → true · 대기 12바이트\n'
                                               '조각 4 · write → false · 대기 16바이트\n조각 5 · write → false · 대기 20바이트\n조각 6 · write → false · 대기 24바이트\n'
                                               '조각 7 · write → false · 대기 28바이트\n조각 8 · write → false · 대기 32바이트\n받은 바이트 32'),
                                      ('3 4', '조각 1 · write → true · 대기 4바이트\n조각 2 · write → true · 대기 8바이트\n조각 3 · write → true · 대기 12바이트\n받은 바이트 12'),
                                      ('2 20', '조각 1 · write → false · 대기 20바이트\n조각 2 · write → false · 대기 40바이트\n받은 바이트 40')],
                               success='쌓인 양이 16바이트에 닿는 조각부터 false가 나오고, 그래도 받은 바이트는 보낸 바이트 전체와 같아요.',
                               complexity=dict(prior='Promise와 setImmediate가 이벤트 루프의 차례를 기다린다는 것을 봤어요.', new='write()의 반환값과 highWaterMark',
                                               changed='write의 반환값을 받아 출력', evidence='조각마다의 true/false와 쌓인 바이트, 받은 바이트', lines=2),
                               narration=[
                                   ('say', '4바이트 조각 여덟 개를 느린 받는 쪽에 보내는 프로그램이에요.', 'text:입력 8 4면 4바이트 조각 여덟 개를 보내요.'),
                                   ('run',),
                                   ('say', '쌓인 바이트가 4, 8, 12, 그리고 32까지 계속 늘어요. 받은 바이트는 32예요.', 'output'),
                                   ('say', 'write가 돌려주는 값을 그냥 버리고 있어요.', "code:out.write('x'.repeat(size));"),
                                   ('patch', *FIX1, '반환값을 ok에 받아서 출력에 넣어요.'),
                                   ('run',),
                                   ('say', '조각 3까지는 true, 16바이트가 쌓인 조각 4부터는 false예요.', 'output'),
                                   ('say', '그런데도 대기는 32까지 늘고, 받은 바이트도 32예요. false여도 조각은 버리지 않았어요.', 'text:false는 「그만 보내 주세요」라는 부탁이에요.'),
                                   ('say', '조심하세요. 보내기 전에 writableLength가 16보다 작은지 보고 ok라고 하기 쉬워요. 그건 이번 조각을 넣기 전의 값이라 조각 4가 true로 나와요.', 'code:const ok'),
                                   ('submit',)],
                               review={'그런데도 대기는 32까지 늘고, 받은 바이트도 32예요. false여도 조각은 버리지 않았어요.':
                                       '「false여도」 뒤에 「버리지 않았다」는, false가 거절이라는 예상과 반대되는 사실이 와요. 실제 출력의 대기 32바이트와 받은 바이트 32로 확인해요.',
                                       '조심하세요. 보내기 전에 writableLength가 16보다 작은지 보고 ok라고 하기 쉬워요. 그건 이번 조각을 넣기 전의 값이라 조각 4가 true로 나와요.':
                                       '반환값 대신 쓰기 전의 남은 자리를 직접 계산하는 것이 이 스텝의 실제 실수예요. 기록된 오답이 조각 4에서 true를 출력해 거절되는 것을 실행으로 확인해요.'},
                               accepts=[([("  const ok = out.write('x'.repeat(size));\n", "  out.write('x'.repeat(size));\n  const ok = out.writableLength < out.writableHighWaterMark;\n")],
                                         '쓴 뒤에 쌓인 양과 highWaterMark를 비교하면 write가 돌려준 값과 같아요.')],
                               rejects=[([("  const ok = out.write('x'.repeat(size));\n", "  const ok = out.writableLength < 16;\n  out.write('x'.repeat(size));\n")],
                                         '쓰기 전의 쌓인 양을 보면 이번 조각이 빠져 있어서 16바이트에 닿는 조각을 true로 잘못 알려요.'),
                                        ([("  const ok = out.write('x'.repeat(size));\n", "  out.write('x'.repeat(size));\n  const ok = out.writable;\n")],
                                         'writable은 아직 쓸 수 있는 스트림인지(닫히지 않았는지)라서 늘 true예요. 쌓인 양을 알려 주지 않아요.')]),
                          step(slug='await-drain', title='false를 받으면 drain까지 기다리세요',
                               # 준비 코드는 Writable 버퍼에 조각 100개를 쌓아서, 매 단계 스트림 내부 객체 수백 개를 읽느라
                               # 코드 흐름 기록이 20초 제한을 넘어요(38초). 그릴 수 없는 흐름은 보여 주지 않아요(레벨링 원칙 10).
                               code_flow=False,
                               objectives=['false를 무시하면 쌓인 양이 보낸 바이트 전체가 된다는 것을 보고, drain까지 기다려 쌓이는 양을 highWaterMark 근처로 묶어요.'],
                               start=START_NEW,
                               intro=['입력은 보낼 조각 수와 조각 크기예요. 앞 스텝과 같은 느린 받는 쪽에 보내요.',
                                      '입력 `100 4`로 실행하면 최대 대기가 400바이트예요. 받는 쪽이 처리하지 못한 400바이트가 메모리에 다 쌓였어요.'],
                               know='받는 쪽이 쌓인 조각을 다 처리하면 `drain` 이벤트가 일어나요. `false`를 받았을 때만 `await once(out, \'drain\')`으로 기다리면, 받는 쪽이 따라잡은 뒤에 다시 보내요. 이렇게 받는 쪽 속도에 맞춰 보내는 쪽을 멈추는 것을 역압(backpressure)이라고 해요.',
                               todo=[TODO_RUN_BEFORE + ' 마지막 줄의 최대 대기 바이트를 보세요.',
                                     '`고칠 곳` 아래에 `ok`가 false일 때만 `once(out, \'drain\')`을 기다리는 줄을 쓰세요.',
                                     TODO_RUN_AFTER, TODO_SUBMIT],
                               starter=S2_START, solution=S2_SOLUTION,
                               tests=[('100 4', '보낸 조각 100개 · 받은 바이트 400 · 최대 대기 16바이트'),
                                      ('10 4', '보낸 조각 10개 · 받은 바이트 40 · 최대 대기 16바이트'),
                                      ('3 20', '보낸 조각 3개 · 받은 바이트 60 · 최대 대기 20바이트'),
                                      ('3 4', '보낸 조각 3개 · 받은 바이트 12 · 최대 대기 12바이트')],
                               success='받은 바이트는 보낸 바이트와 같고, 최대 대기는 16바이트(조각 하나가 16보다 크면 그 조각 크기)예요.',
                               complexity=dict(prior='write가 16바이트부터 false를 돌려주는 것을 봤어요.', new='drain까지 기다리는 역압',
                                               changed='false일 때만 drain을 기다림', evidence='최대 대기 바이트와 받은 바이트', lines=1),
                               narration=[
                                   ('say', '4바이트 조각 100개를 보내고, 가장 많이 쌓였던 양을 마지막에 보여 주는 프로그램이에요.', 'text:입력 100 4로 실행하면 최대 대기가 400바이트예요.'),
                                   ('run',),
                                   ('say', '최대 대기 400바이트예요. 보낸 것 전부가 한꺼번에 쌓였어요.', 'output'),
                                   ('say', 'ok를 받아 놓고 아무것도 안 해요. false여도 다음 조각을 바로 보내죠.', "code:const ok = out.write('x'.repeat(size));"),
                                   ('patch', *FIX2, 'false면 drain까지 기다리게 해요.'),
                                   ('run',),
                                   ('say', '이제 최대 대기가 16바이트예요. 받은 바이트는 그대로 400이고요.', 'output'),
                                   ('say', '받는 쪽이 다 처리했다고 알릴 때까지 보내는 쪽이 멈춘 거예요.', 'text:받는 쪽이 쌓인 조각을 다 처리하면 drain 이벤트가 일어나요.'),
                                   ('say', '조심하세요. if 없이 조각마다 drain을 기다리기 쉬워요. true일 때는 drain이 오지 않아서 프로그램이 첫 조각에서 멈춘 채 끝나요.', "code:if (!ok) await once(out, 'drain');"),
                                   ('submit',)],
                               review={'조심하세요. if 없이 조각마다 drain을 기다리기 쉬워요. true일 때는 drain이 오지 않아서 프로그램이 첫 조각에서 멈춘 채 끝나요.':
                                       '항상 drain을 기다리는 것이 이 스텝의 실제 실수예요. drain은 false를 돌려준 뒤에만 와요. 기록된 오답이 요약 줄 없이 끝나 거절되는 것을 실행으로 확인해요.'},
                               accepts=[([("    if (!ok) await once(out, 'drain');\n", "    if (!ok) await new Promise(resolve => out.once('drain', resolve));\n")],
                                         'drain 리스너가 끝내는 Promise를 직접 만들어 기다려도 같아요.')],
                               rejects=[([("    if (!ok) await once(out, 'drain');\n", "    await once(out, 'drain');\n")],
                                         'true를 받은 뒤에는 drain이 오지 않아요. 기다림이 끝나지 않아 요약 없이 프로그램이 끝나요.'),
                                        ([("    if (!ok) await once(out, 'drain');\n", "    if (!ok) once(out, 'drain');\n")],
                                         'await 없이 once만 부르면 기다리지 않고 다음 조각을 보내요. 쌓이는 양이 그대로예요.')]),
                      ]),
             ]),
        dict(title='동시에 하는 일과 기다리는 줄에 상한을 둬요',
             objectives=['세마포어로 동시에 실행하는 작업 수를 제한하고, 실패해도 자리를 돌려주고, 줄이 가득 차면 바로 거절해 기다림의 양을 묶어요.'],
             units=[
                 dict(title='세마포어',
                      objectives=['세마포어의 acquire를 기다린 뒤 시작하고 끝나면 release해 동시 실행 수를 2개로 묶어요.',
                                  '작업이 실패해도 try-finally로 자리를 돌려주지 않으면 줄에 선 작업이 영영 시작하지 못한다는 것을 확인해요.'],
                      premise='여러 작업이 한꺼번에 시작하려고 해요. 세마포어는 자리 2개를 가지고, 자리가 없으면 acquire가 돌려준 Promise가 줄에 서 있다가 누군가 release할 때 끝나요. 작업은 「차례」(이벤트 루프 한 바퀴)를 정해진 수만큼 기다려야 끝나요.',
                      steps=[
                          step(slug='limit-concurrency', title='동시에 두 작업까지만 실행하세요',
                               objectives=['acquire를 await한 뒤 시작하고 끝나면 release해, 동시 실행 수가 세마포어의 자리 수를 넘지 않게 해요.'],
                               start=START_NEW,
                               intro=['입력은 작업마다 걸리는 차례 수예요. 입력 `3 1 2 1 2`면 작업 다섯 개예요.',
                                      '세마포어 `sem`은 자리 2개로 만들어 뒀지만, 지금 작업은 자리를 얻지 않고 모두 한꺼번에 시작해요.'],
                               know='`await sem.acquire()`는 자리가 있으면 바로, 없으면 다른 작업이 `sem.release()`로 자리를 넘겨줄 때까지 기다려요. 시작 전에 얻고, 끝나면 꼭 돌려줘야 해요.',
                               todo=[TODO_RUN_BEFORE + ' 실행 중 숫자와 마지막 줄의 최대 동시 실행 수를 보세요.',
                                     '`고칠 곳(1)`에 자리를 얻을 때까지 기다리는 줄을 쓰세요.',
                                     '`고칠 곳(2)`에 자리를 돌려주는 줄을 쓰세요.',
                                     TODO_RUN_AFTER, TODO_SUBMIT],
                               starter=S3_START, solution=S3_SOLUTION,
                               tests=[('3 1 2 1 2', '작업 1 시작 · 실행 중 1\n작업 2 시작 · 실행 중 2\n작업 2 끝\n작업 3 시작 · 실행 중 2\n작업 1 끝\n작업 4 시작 · 실행 중 2\n작업 3 끝\n작업 5 시작 · 실행 중 2\n작업 4 끝\n작업 5 끝\n최대 동시 실행 2'), ('1 1 1', '작업 1 시작 · 실행 중 1\n작업 2 시작 · 실행 중 2\n작업 1 끝\n작업 3 시작 · 실행 중 2\n작업 2 끝\n작업 3 끝\n최대 동시 실행 2'), ('2 2 2 2', '작업 1 시작 · 실행 중 1\n작업 2 시작 · 실행 중 2\n작업 1 끝\n작업 3 시작 · 실행 중 2\n작업 2 끝\n작업 4 시작 · 실행 중 2\n작업 3 끝\n작업 4 끝\n최대 동시 실행 2')],
                               success='실행 중 숫자가 2를 넘지 않고, 최대 동시 실행이 2예요. 모든 작업이 끝까지 실행돼요.',
                               complexity=dict(prior='await가 Promise가 끝날 때까지 함수를 멈춘다는 것을 봤어요.', new='세마포어의 acquire·release로 동시 실행 수 제한',
                                               changed='시작 전에 자리를 얻고 끝나면 돌려줌', evidence='작업마다의 실행 중 숫자와 최대 동시 실행 수', lines=2),
                               narration=[
                                   ('say', '작업 다섯 개가 한꺼번에 시작하려는 프로그램이에요. 자리 2개짜리 세마포어가 있어요.', 'text:입력 3 1 2 1 2면 작업 다섯 개예요.'),
                                   ('run',),
                                   ('say', '작업 1부터 5까지 바로 시작해서 실행 중이 5까지 올라가요. 최대 동시 실행도 5예요.', 'output'),
                                   ('say', '작업이 자리를 얻지 않고 바로 시작하고 있어요.', 'code:running++;'),
                                   ('patch', *FIX3A, '시작하기 전에 자리를 기다려요.'),
                                   ('patch', *FIX3B, '끝나면 자리를 돌려줘요.'),
                                   ('run',),
                                   ('say', '이제 실행 중이 2를 넘지 않아요. 작업 2가 끝나자 작업 3이 시작돼요.', 'output'),
                                   ('say', '자리를 돌려주면 줄의 맨 앞 작업이 그 자리를 받아 시작해요.', 'code:if (next) next();'),
                                   ('say', '조심하세요. await 없이 sem.acquire()만 부르기 쉬워요. 그러면 기다리지 않고 바로 시작해서 다섯 개가 다 같이 돌아요.', 'code:await sem.acquire();'),
                                   ('submit',)],
                               review={'조심하세요. await 없이 sem.acquire()만 부르기 쉬워요. 그러면 기다리지 않고 바로 시작해서 다섯 개가 다 같이 돌아요.':
                                       'Promise를 돌려주는 함수를 부르기만 하고 기다리지 않는 것이 이 스텝의 실제 실수예요. 기록된 오답이 최대 동시 실행 5를 출력해 거절되는 것을 실행으로 확인해요.'},
                               accepts=[([("  await sem.acquire();\n", "  await sem.acquire();\n  try {\n"),
                                          ("  sem.release();\n", "  } finally {\n    sem.release();\n  }\n")],
                                         '시작 뒤의 코드를 try로 감싸고 finally에서 돌려줘도 같아요. 다음 스텝에서 이 모양이 필요한 이유를 봐요.')],
                               rejects=[([("  await sem.acquire();\n", "  sem.acquire();\n")],
                                         'await 없이 부르면 자리를 기다리지 않아요. 모든 작업이 한꺼번에 시작해요.'),
                                        ([("  // 다 쓴 자리를 돌려줘요. 줄에 대기자가 있으면 그 작업이 이어서 시작돼요.\n  sem.release();\n", '')],
                                         '자리를 돌려주지 않으면 처음 두 작업 뒤의 작업은 영영 시작하지 못하고 요약도 나오지 않아요.')]),
                          step(slug='release-in-finally', title='작업이 실패해도 자리를 돌려주세요',
                               objectives=['오류가 나면 release 줄까지 오지 못해 자리가 사라진다는 것을 보고, try-finally로 성공·실패와 상관없이 자리를 돌려줘요.'],
                               start=START_NEW,
                               intro=['입력은 작업마다 걸리는 차례 수이고, `x`는 첫 차례 뒤에 오류를 던지는 작업이에요. 세마포어는 자리 2개예요.',
                                      '입력 `1 x x 1 1`로 실행하면 작업 4와 5가 시작하지 못한 채 프로그램이 끝나요.'],
                               know='`await work(...)`에서 오류가 나면 함수는 그 자리에서 빠져나가요. 그래서 다음 줄의 `release`가 실행되지 않아요. `try { ... } finally { ... }`의 `finally`는 성공해도 오류가 나도 실행돼요. 오류는 그대로 바깥으로 전해져요.',
                               todo=[TODO_RUN_BEFORE + ' 마지막 줄의 시작 못 함 수를 보세요.',
                                     '`고칠 곳` 아래 두 줄을 `try`로 `work`를 감싸고 `finally`에서 `sem.release()`를 부르도록 고치세요.',
                                     TODO_RUN_AFTER, TODO_SUBMIT],
                               starter=S4_START, solution=S4_SOLUTION,
                               tests=[('1 x x 1 1', '작업 1 시작\n작업 2 시작\n작업 1 끝\n작업 3 시작\n작업 4 시작\n작업 2 실패: 업로드 실패\n작업 5 시작\n작업 3 실패: 업로드 실패\n작업 4 끝\n작업 5 끝\n끝 3 · 실패 2 · 시작 못 함 0'), ('x x 1', '작업 1 시작\n작업 2 시작\n작업 3 시작\n작업 1 실패: 업로드 실패\n작업 2 실패: 업로드 실패\n작업 3 끝\n끝 1 · 실패 2 · 시작 못 함 0'), ('2 1 x 1', '작업 1 시작\n작업 2 시작\n작업 2 끝\n작업 3 시작\n작업 1 끝\n작업 4 시작\n작업 3 실패: 업로드 실패\n작업 4 끝\n끝 3 · 실패 1 · 시작 못 함 0')],
                               success='실패한 작업은 실패로 세고, 나머지 작업은 모두 시작해서 끝나요. 시작 못 함은 0이에요.',
                               complexity=dict(prior='세마포어로 동시 실행 수를 2개로 묶어 봤어요.', new='오류가 나도 실행되는 finally로 자리 돌려주기',
                                               changed='work를 try로 감싸고 finally에서 release', evidence='끝·실패·시작 못 함 수', lines=3),
                               narration=[
                                   ('say', '작업 다섯 개 중 둘이 도중에 실패하는 경우예요.', 'text:입력 1 x x 1 1로 실행하면 작업 4와 5가 시작하지 못한 채 프로그램이 끝나요.'),
                                   ('run',),
                                   ('say', '작업 2와 3이 실패하고, 작업 4와 5는 시작하지 못했어요. 시작 못 함이 2예요.', 'output'),
                                   ('say', 'work가 오류를 던지면 이 release 줄까지 오지 못해요. 자리 2개가 그렇게 사라졌어요.', 'code:sem.release();'),
                                   ('patch', *FIX4, 'try로 감싸고 finally에서 자리를 돌려줘요.'),
                                   ('run',),
                                   ('say', '이제 실패 2는 그대로이고, 작업 4와 5도 시작해서 끝나요. 시작 못 함은 0이에요.', 'output'),
                                   ('say', '실패를 세는 건 바깥의 catch가 그대로 해요. finally는 자리만 돌려줘요.', 'text:오류는 그대로 바깥으로 전해져요.'),
                                   ('say', '조심하세요. try 안의 오류를 catch로 잡고 아무것도 안 하기 쉬워요. 그러면 자리는 돌아오지만 실패가 0으로 사라져요.', 'code:} finally {'),
                                   ('submit',)],
                               review={'조심하세요. try 안의 오류를 catch로 잡고 아무것도 안 하기 쉬워요. 그러면 자리는 돌아오지만 실패가 0으로 사라져요.':
                                       '자리를 돌려주려고 오류를 삼키는 것이 이 스텝의 실제 실수예요. 기록된 오답(빈 catch 뒤 release)이 실패 0을 출력해 거절되는 것을 실행으로 확인해요.'},
                               accepts=[([("  try {\n    await work(id, cost);\n  } finally {\n    sem.release();\n  }\n", "  await work(id, cost).finally(() => sem.release());\n")],
                                         'Promise의 finally로 돌려줘도 성공·실패와 상관없이 실행되고, 오류는 그대로 전해져요.')],
                               rejects=[([("  try {\n    await work(id, cost);\n  } finally {\n    sem.release();\n  }\n", "  try {\n    await work(id, cost);\n  } catch (error) {}\n  sem.release();\n")],
                                         '오류를 빈 catch로 삼키면 자리는 돌아오지만 실패가 사라져요.'),
                                        ([("  try {\n    await work(id, cost);\n  } finally {\n    sem.release();\n  }\n", "  try {\n    await work(id, cost);\n  } catch (error) {\n    sem.release();\n    throw error;\n  }\n")],
                                         '실패할 때만 돌려주면 성공한 작업의 자리가 사라져서 줄에 선 작업이 시작하지 못해요.')]),
                      ]),
                 dict(title='대기열 상한',
                      objectives=['줄이 가득 차면 기다리게 하지 않고 바로 거절해, 기다리는 요청의 수에 상한을 둬요.'],
                      premise='요청이 한꺼번에 몰려와요. 동시에 2개만 처리하고 나머지는 줄을 서는데, 줄이 끝없이 길어지면 늦게 온 요청은 오래 기다린 끝에야 처리되고 그동안 메모리도 차지해요.',
                      steps=[
                          step(slug='bounded-queue', title='줄이 가득 차면 바로 거절하세요',
                               objectives=['acquire에서 줄의 길이가 maxQueue에 닿으면 실패한 Promise를 돌려줘, 처리 2개·줄 2개를 넘는 요청은 바로 거절해요.'],
                               start=START_NEW,
                               intro=['입력은 한꺼번에 들어온 요청 수예요. 세마포어는 동시에 2개, 줄은 2개까지(`maxQueue`)로 만들어요.',
                                      '입력 `6`으로 실행하면 거절이 0이고 가장 긴 줄이 4예요. 줄의 상한을 지키지 않아요.'],
                               know='줄이 가득 찼을 때 바로 실패를 알리면(빨리 거절하기), 요청을 보낸 쪽은 오래 기다리지 않고 다른 서버로 가거나 나중에 다시 시도할 수 있어요. `Promise.reject(new Error(...))`는 이미 실패한 Promise예요. `await`하면 `catch`로 가요.',
                               todo=[TODO_RUN_BEFORE + ' 거절 수와 가장 긴 줄을 보세요.',
                                     '`고칠 곳` 아래에 줄의 길이(`this.waiters.length`)가 `this.maxQueue` 이상이면 `대기열 가득 참` 오류로 실패한 Promise를 돌려주는 줄을 쓰세요.',
                                     TODO_RUN_AFTER, TODO_SUBMIT],
                               starter=S5_START, solution=S5_SOLUTION,
                               tests=[('6', '요청 5 거절: 대기열 가득 참\n요청 6 거절: 대기열 가득 참\n요청 1 처리\n요청 2 처리\n요청 3 처리\n요청 4 처리\n처리 4 · 거절 2 · 가장 긴 줄 2'), ('3', '요청 1 처리\n요청 2 처리\n요청 3 처리\n처리 3 · 거절 0 · 가장 긴 줄 1'), ('10', '요청 5 거절: 대기열 가득 참\n요청 6 거절: 대기열 가득 참\n요청 7 거절: 대기열 가득 참\n요청 8 거절: 대기열 가득 참\n요청 9 거절: 대기열 가득 참\n요청 10 거절: 대기열 가득 참\n요청 1 처리\n요청 2 처리\n요청 3 처리\n요청 4 처리\n처리 4 · 거절 6 · 가장 긴 줄 2')],
                               success='처리는 최대 4개(동시 2개 + 줄 2개)이고, 나머지는 바로 거절돼요. 가장 긴 줄은 2를 넘지 않아요.',
                               complexity=dict(prior='세마포어의 acquire가 자리가 없으면 줄을 세운다는 것을 봤어요.', new='대기열 상한과 빨리 거절하기',
                                               changed='줄이 가득하면 실패한 Promise를 돌려줌', evidence='처리·거절 수와 가장 긴 줄', lines=1),
                               narration=[
                                   ('say', '요청 여섯 개가 한꺼번에 들어오는 경우예요. 동시에 2개, 줄은 2개까지 받으려고 해요.', 'text:세마포어는 동시에 2개, 줄은 2개까지(maxQueue)로 만들어요.'),
                                   ('run',),
                                   ('say', '여섯 개를 모두 처리했지만 가장 긴 줄이 4예요. 거절은 0이고요.', 'output'),
                                   ('say', '자리가 없으면 줄 길이를 보지 않고 무조건 줄을 세워요.', 'code:const waiting = new Promise(resolve => this.waiters.push(resolve));'),
                                   ('patch', *FIX5, '줄이 가득하면 실패한 Promise를 바로 돌려줘요.'),
                                   ('run',),
                                   ('say', '요청 5와 6이 바로 거절됐어요. 처리 4, 거절 2, 가장 긴 줄은 2예요.', 'output'),
                                   ('say', '거절된 요청은 기다리지 않고 곧바로 결과를 받았어요. 출력에서도 맨 앞이죠.', 'text:줄이 가득 찼을 때 바로 실패를 알리면(빨리 거절하기)'),
                                   ('say', '조심하세요. 크다(>)로 비교하기 쉬워요. 그러면 줄이 3개까지 서서 상한을 하나 넘겨요.', 'code:this.waiters.length >= this.maxQueue'),
                                   ('submit',)],
                               review={'조심하세요. 크다(>)로 비교하기 쉬워요. 그러면 줄이 3개까지 서서 상한을 하나 넘겨요.':
                                       '경계를 하나 넘기는 비교가 이 스텝의 실제 실수예요. 기록된 오답(>)이 가장 긴 줄 3을 출력해 거절되는 것을 실행으로 확인해요.'},
                               accepts=[([("    if (this.waiters.length >= this.maxQueue) return Promise.reject(new Error('대기열 가득 참'));\n",
                                           "    if (this.waiters.length === this.maxQueue) throw new Error('대기열 가득 참');\n")],
                                         'acquire에서 바로 throw해도, 부른 쪽의 try 안에서 일어나 같은 catch로 가요. 줄은 maxQueue를 넘지 않으니 ===도 같아요.')],
                               rejects=[([("this.waiters.length >= this.maxQueue", "this.waiters.length > this.maxQueue")],
                                         '크다로 비교하면 줄이 maxQueue보다 하나 더 길어져요.'),
                                        ([("this.waiters.length >= this.maxQueue", "this.active + this.waiters.length >= this.maxQueue")],
                                         '실행 중인 작업까지 줄로 세면 줄이 비어 있어도 거절해요. 잠깐 기다리면 될 요청까지 놓쳐요.')]),
                      ]),
                 dict(title='도전: 느린 로그에 올리는 업로드',
                      objectives=['drain 기다리기, 자리 기다리기, 대기열 상한을 한 업로드 서버에 함께 써요.'],
                      premise='업로드 요청이 한꺼번에 몰려와요. 요청마다 4바이트 조각 여러 개를 모두가 함께 쓰는 느린 로그에 써요. 동시에 2개만 올리고 줄은 2개까지예요.',
                      steps=[
                          step(slug='bounded-upload-challenge', title='느린 로그에 쓰는 업로드를 동시 2개·줄 2개로 묶으세요',
                               objectives=['drain을 기다리고, 자리를 await로 얻고, 줄이 가득 차면 거절해, 최대 동시·최대 대기 바이트·거절 수를 모두 상한 안에 둬요.'],
                               start=START_NEW,
                               intro=['입력은 한꺼번에 들어온 업로드 요청 수와 요청마다 쓸 4바이트 조각 수예요.',
                                      '입력 `6 8`로 실행하면 여섯 요청을 모두 저장하고, 로그에는 192바이트가 한꺼번에 쌓여요.',
                                      '고칠 곳이 세 군데예요. 하나씩 고치고 매번 실행해 마지막 줄이 어떻게 바뀌는지 보세요.'],
                               know='받는 쪽이 느리면 `false`에서 멈추고(drain), 동시에 하는 일은 자리 수로 묶고(`await sem.acquire()`), 줄이 가득 차면 바로 거절해요. 셋 중 하나라도 빠지면 어딘가에 끝없이 쌓여요.',
                               todo=[TODO_RUN_BEFORE + ' 마지막 줄의 저장·거절·최대 동시·최대 대기를 보세요.',
                                     '`고칠 곳(1)`에 `ok`가 false일 때만 `once(log, \'drain\')`을 기다리는 줄을 쓰세요.',
                                     '`고칠 곳(2)`의 `sem.acquire();`가 자리를 기다리도록 고치세요.',
                                     '`고칠 곳(3)`에 줄이 `maxQueue` 이상이면 `대기열 가득 참` 오류로 실패한 Promise를 돌려주는 줄을 쓰세요.',
                                     TODO_RUN_AFTER, TODO_SUBMIT],
                               starter=S6_START, solution=S6_SOLUTION,
                               tests=[('6 8', '요청 5 거절: 대기열 가득 참\n요청 6 거절: 대기열 가득 참\n요청 1 저장\n요청 2 저장\n요청 3 저장\n요청 4 저장\n저장 4 · 거절 2 · 최대 동시 2 · 최대 대기 20바이트 · 받은 바이트 128'), ('3 2', '요청 1 저장\n요청 2 저장\n요청 3 저장\n저장 3 · 거절 0 · 최대 동시 2 · 최대 대기 20바이트 · 받은 바이트 24'), ('5 1', '요청 5 거절: 대기열 가득 참\n요청 1 저장\n요청 2 저장\n요청 3 저장\n요청 4 저장\n저장 4 · 거절 1 · 최대 동시 1 · 최대 대기 16바이트 · 받은 바이트 16')],
                               success='동시 업로드는 2개, 줄은 2개까지이고 나머지는 거절돼요. 최대 대기는 highWaterMark 근처에 머물고 받은 바이트는 저장한 요청의 바이트와 같아요.',
                               complexity=dict(prior='drain 기다리기, 세마포어, 대기열 상한을 따로 고쳐 봤어요.', new='역압·동시 실행 제한·대기열 상한을 한 서버에서 함께',
                                               changed='drain 기다리기, acquire에 await, 줄이 가득하면 거절', evidence='저장·거절 수, 최대 동시, 최대 대기 바이트, 받은 바이트', lines=3),
                               narration=[
                                   ('say', '업로드 여섯 개가 한꺼번에 오고, 요청마다 조각 여덟 개를 느린 로그에 쓰는 경우예요.', 'text:입력은 한꺼번에 들어온 업로드 요청 수와 요청마다 쓸 4바이트 조각 수예요.'),
                                   ('run',),
                                   ('say', '여섯 요청을 다 저장했지만 최대 대기가 192바이트예요. 보낸 조각이 로그에 한꺼번에 쌓였어요.', 'output'),
                                   ('say', '로그가 false를 돌려줘도 계속 쓰고 있어요. 먼저 이것부터 고칠게요.', "code:const ok = log.write('#' + id + '--');"),
                                   ('patch', *FIX6A, 'false면 drain까지 기다려요.'),
                                   ('run',),
                                   ('say', '최대 대기는 36바이트로 줄었어요. 대신 최대 동시가 6이에요. 여섯 업로드가 함께 쓰고 있어요.', 'output'),
                                   ('say', '자리를 얻는 줄에 await가 없어서 기다리지 않아요.', 'code:sem.acquire();'),
                                   ('patch', *FIX6B, 'await로 자리를 기다려요.'),
                                   ('run',),
                                   ('say', '최대 동시 2, 최대 대기 20바이트예요. 하지만 여섯 요청을 모두 받아 줄을 세웠어요.', 'output'),
                                   ('say', '줄이 가득해도 계속 세우고 있어요.', 'code:const waiting = new Promise(resolve => this.waiters.push(resolve));'),
                                   ('patch', *FIX6C, '줄이 가득하면 바로 거절해요.'),
                                   ('run',),
                                   ('say', '요청 5와 6이 바로 거절됐어요. 저장 4, 최대 동시 2, 최대 대기 20바이트, 받은 바이트 128이에요.', 'output'),
                                   ('say', '조심하세요. 거절을 고친 뒤에도 acquire 앞에 await가 없으면 실패한 Promise를 아무도 받지 못해 프로그램이 오류로 끝나요.', 'code:await sem.acquire();'),
                                   ('submit',)],
                               review={'줄이 가득해도 계속 세우고 있어요.':
                                       '「가득해도」 뒤에 상한을 지키지 않고 줄을 세운다는, 가득 찼다는 조건이 예상시키는 거절과 반대되는 동작이 와요. 그 시점 출력에서 여섯 요청을 모두 저장(거절 0)한 것으로 확인해요.',
                                       '조심하세요. 거절을 고친 뒤에도 acquire 앞에 await가 없으면 실패한 Promise를 아무도 받지 못해 프로그램이 오류로 끝나요.':
                                       '거절을 넣으면서 await를 빠뜨리는 것이 이 도전의 실제 실수예요. 「-아도/-어도」 뒤에 「고쳐도 안 된다」는 결과가 와요. 기록된 오답(await 없는 acquire + 거절)이 처리되지 않은 거절 오류로 끝나 거절되는 것을 실행으로 확인해요.'},
                               accepts=[([("    if (!ok) await once(log, 'drain');\n", "    if (!ok) await new Promise(resolve => log.once('drain', resolve));\n")],
                                         'drain 리스너가 끝내는 Promise를 직접 만들어 기다려도 같아요.')],
                               rejects=[([("    await sem.acquire();\n", "    sem.acquire();\n")],
                                         'await 없이 부르면 자리를 기다리지 않고, 거절된 Promise를 아무도 받지 못해 프로그램이 오류로 끝나요.'),
                                        ([("    if (!ok) await once(log, 'drain');\n", '')],
                                         'drain을 기다리지 않으면 동시 업로드가 2개여도 로그에 보낸 조각이 한꺼번에 쌓여요.'),
                                        ([("this.waiters.length >= this.maxQueue", "this.waiters.length > this.maxQueue")],
                                         '크다로 비교하면 줄이 하나 더 길어져 거절해야 할 요청을 하나 더 받아요.')]),
                      ]),
             ]),
    ],
)
LESSON.update(
    after='node-event-loop', sequence_prerequisites=['node-event-loop', 'network-tcp'],
    openings=['이 수업에서는 받는 쪽이 느릴 때 보내는 쪽이 멈추는 법과, 기다리는 일에 상한을 두는 법을 배워요.',
              '먼저 write가 돌려주는 false를 보고 drain까지 기다려요. 그다음 세마포어로 동시 실행 수를 묶고, 줄이 가득 차면 바로 거절해요.'],
    challenge_reason='drain 기다리기, 자리 기다리기, 대기열 상한을 한 업로드 서버에 묶는 마지막 문제를 실제 Node 실행의 저장·거절 수, 최대 동시, 최대 대기 바이트로 채점해요.',
)
