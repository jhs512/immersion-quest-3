"""X2 HTTP 심화(이슈 #31 수업 B): CORS · 서버는 응답했는데 브라우저가 막아요.

`web` 실행의 두 출처 방식(assets/web-runner.cjs, 과제의 `web_api`)으로 채점해요. 메모 화면은 루프백의
페이지 출처에서, 학습자가 고치는 server.cjs는 포트가 다른 API 출처에서도 응답해요. 실제 Chromium이
CORS를 적용하고, 실행기는 서버가 받은 요청(메서드·경로·Origin·상태)을 기록해요. 채점은 헤더 글자가
아니라 화면에 보인 결과, 서버 기록, 브라우저 밖 요청의 응답으로 해요.

이 수업은 과제 형식 5(web_api)를 써서 그 형식을 아는 앱 릴리스 전에는 게시할 수 없어요
(tools/library_sets/support.py의 require_publishable).
"""
from common import START_NEW, TODO_RUN_BEFORE, TODO_RUN_AFTER, TODO_SUBMIT, java_lesson

ADDED_ON = '2026-12-07'
APPROVAL = dict(
    status='approved', mode='delegated_scope', by='오너의 위임 결정(2026-12-06, 이슈 #10 분할 계획 6절)',
    evidence='2026-12-06 오너 결정: #10을 하위 이슈 #21~#34로 나누고 「사람 검토 없이 위임 진행. 검증은 실제 실행 근거로 보고」. '
             '#31 수업 B 범위(CORS를 실제 브라우저 거절로 판단)로 만든 수업이에요. 2026-12-07 코디네이터 결정으로 앱 지원 PR과 함께 '
             '로컬 검증까지만 하고 게시하지 않아요. 이 PRD와 문제 내용을 사람이 개별 검토했다고 주장하지 않아요.')

WEB_GRADING = [
    '제출한 코드를 실제 브라우저(Chromium)로 열어요. 메모 화면은 페이지 출처에서, server.cjs는 포트가 다른 API 출처에서 응답해요.',
    '브라우저가 응답을 막았는지는 화면에 보인 글자와 서버가 받은 요청 기록(메서드·경로·Origin·상태)으로 판단해요. 응답 헤더 글자만 비교하지 않아요.',
    '브라우저 밖 요청(Node의 fetch)으로 서버가 누구에게나 무엇을 내주는지도 확인해요.',
    '시작 코드는 실패하고, 흔한 오해에 맞춘 답도 실패하는지 기록된 오답으로 확인해요.',
]
WEB_RESET = ['스텝마다 제공된 준비 코드와 메모 화면으로 돌아가요. 서버의 메모는 실행할 때마다 처음 상태예요.',
             '해설은 내 코드를 따로 보관하고, 끝나면 되돌려요.']
WEB_NARRATION = ['수정 전 실행 → 서버 기록과 브라우저 콘솔 읽기 → 고칠 한 곳 → 다시 실행해 비교해요.',
                 '「조심하세요」는 그 스텝에서 실제로 하기 쉬운 실수에만 써요.']
TODO_READ_LOG = '실행 결과에서 서버가 받은 요청 줄과 브라우저 콘솔의 오류 줄을 비교하세요.'


def step(**fields):
    fields.setdefault('language', 'web')
    fields.setdefault('tests', [])
    return fields


def server_step(page, **fields):
    """The learner edits server.cjs; the memo page is a prepared file."""
    fields.update(entry_file='server.cjs', web_api='server.cjs', files={'index.html': page})
    return step(**fields)


# ---------------------------------------------------------------- the memo page
PAGE = """<!doctype html>
<html lang="ko">
<head><meta charset="utf-8"><title>메모</title></head>
<body>
  <h1>메모</h1>
  <ul id="notes"></ul>
  <input id="memo" aria-label="새 메모"> <button id="save">저장</button>
  <p id="status">불러오는 중</p>
  <script>
    // 메모 API는 다른 출처(API_ORIGIN)에 있어요. API_ORIGIN은 실행기가 넣어 줘요.
    let notes = [];
    const show = text => { document.getElementById('status').textContent = text; };
    async function load() {
      const response = await fetch(API_ORIGIN + '/api/notes');
      notes = await response.json();
      document.getElementById('notes').replaceChildren(
        ...notes.map(note => Object.assign(document.createElement('li'), { textContent: note })));
    }
    async function save() {
      // 메모 목록을 JSON 본문으로 PUT 해요.
      await fetch(API_ORIGIN + '/api/notes', {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify([...notes, document.getElementById('memo').value])
      });
      await load();
      show('저장했어요');
    }
    load().then(() => show('불러왔어요'), error => show('불러오지 못했어요: ' + error.message));
    document.getElementById('save').onclick = () => save().catch(error => show('저장하지 못했어요: ' + error.message));
  </script>
</body>
</html>
"""

# ---------------------------------------------------------------- step 1: allow the page's origin
S1_START = """// 메모 API 서버예요. 요청 하나마다 이 함수가 불려요.
// 메모 화면(index.html)은 페이지 출처에서, 이 API는 포트가 다른 API 출처에서 응답해요.
// process.env.PAGE_ORIGIN에는 페이지 출처가 들어 있어요. 예: http://127.0.0.1:포트
const notes = ['첫 메모', '장보기'];

module.exports = (request, response) => {
  if (request.method === 'GET' && request.url === '/api/notes') {
    // 고칠 곳: 이 응답을 읽어도 되는 출처를 브라우저에 알려요.
    response.setHeader('Content-Type', 'application/json; charset=utf-8');
    response.end(JSON.stringify(notes));
    return;
  }
  response.statusCode = 404;
  response.end();
};
"""
FIX1 = ("""    // 고칠 곳: 이 응답을 읽어도 되는 출처를 브라우저에 알려요.
""", """    // 페이지 출처의 화면이 이 응답을 읽어도 된다고 알려요.
    response.setHeader('Access-Control-Allow-Origin', process.env.PAGE_ORIGIN);
""")
S1_SOLUTION = S1_START.replace(*FIX1)

# ---------------------------------------------------------------- step 2: answer the preflight
SERVER_PUT = """  if (request.method === 'GET' && request.url === '/api/notes') {
    response.setHeader('Content-Type', 'application/json; charset=utf-8');
    response.end(JSON.stringify(notes));
    return;
  }
  if (request.method === 'PUT' && request.url === '/api/notes') {
    // 본문(JSON 배열)을 다 받으면 메모 목록을 바꿔요.
    let body = '';
    request.on('data', chunk => { body += chunk; });
    request.on('end', () => {
      notes.splice(0, notes.length, ...JSON.parse(body));
      response.statusCode = 204;
      response.end();
    });
    return;
  }
  response.statusCode = 404;
  response.end();
};
"""
S2_START = """// 메모 API 서버예요. 메모 화면은 목록을 읽고(GET), 새 메모를 더해 저장해요(PUT, JSON 본문).
const notes = ['첫 메모'];

module.exports = (request, response) => {
  // 모든 응답: 페이지 출처의 화면이 읽어도 돼요.
  response.setHeader('Access-Control-Allow-Origin', process.env.PAGE_ORIGIN);
  if (request.method === 'OPTIONS') {
    // 브라우저가 본 요청 전에 보내는 미리 묻는 요청(preflight)이에요.
    // 고칠 곳: 허락할 메서드와 요청 헤더를 알려요.
    response.statusCode = 204;
    response.end();
    return;
  }
""" + SERVER_PUT
FIX2A = ("""    // 고칠 곳: 허락할 메서드와 요청 헤더를 알려요.
""", """    response.setHeader('Access-Control-Allow-Methods', 'PUT');
""")
FIX2B = ("""    response.setHeader('Access-Control-Allow-Methods', 'PUT');
""", """    response.setHeader('Access-Control-Allow-Methods', 'PUT');
    response.setHeader('Access-Control-Allow-Headers', 'Content-Type');
""")
S2_SOLUTION = S2_START.replace(*FIX2A).replace(*FIX2B)

# ---------------------------------------------------------------- step 3: a GET that needs no preflight
S3_SERVER = """// 메모 API 서버예요. 목록 GET에만 답하고, 미리 묻는 요청(OPTIONS)은 처리하지 않아요.
const notes = ['첫 메모', '장보기'];

module.exports = (request, response) => {
  if (request.method === 'GET' && request.url === '/api/notes') {
    response.setHeader('Access-Control-Allow-Origin', process.env.PAGE_ORIGIN);
    response.setHeader('Content-Type', 'application/json; charset=utf-8');
    response.end(JSON.stringify(notes));
    return;
  }
  response.statusCode = 404;
  response.end();
};
"""
S3_START = """<!doctype html>
<html lang="ko">
<head><meta charset="utf-8"><title>메모</title></head>
<body>
  <h1>메모</h1>
  <ul id="notes"></ul>
  <p id="status">불러오는 중</p>
  <script>
    // 메모 API는 다른 출처(API_ORIGIN)에 있어요. API_ORIGIN은 실행기가 넣어 줘요.
    async function load() {
      // 고칠 곳: 이 GET이 보내는 헤더를 확인해요.
      const response = await fetch(API_ORIGIN + '/api/notes', { headers: { 'Content-Type': 'application/json' } });
      const notes = await response.json();
      document.getElementById('notes').replaceChildren(
        ...notes.map(note => Object.assign(document.createElement('li'), { textContent: note })));
    }
    load().then(() => { document.getElementById('status').textContent = '불러왔어요'; },
                error => { document.getElementById('status').textContent = '불러오지 못했어요: ' + error.message; });
  </script>
</body>
</html>
"""
FIX3 = ("""      // 고칠 곳: 이 GET이 보내는 헤더를 확인해요.
      const response = await fetch(API_ORIGIN + '/api/notes', { headers: { 'Content-Type': 'application/json' } });
""", """      // 본문이 없는 GET에는 본문 종류(Content-Type)를 붙이지 않아요. 그러면 브라우저가 미리 묻지 않아요.
      const response = await fetch(API_ORIGIN + '/api/notes');
""")
S3_SOLUTION = S3_START.replace(*FIX3)

# ---------------------------------------------------------------- step 4: CORS is not access control
S4_START = """// 메모 API 서버예요. 관리 화면용 주소(/api/admin/notes)는 지운 메모까지 보여 줘요.
const notes = ['첫 메모', '장보기'];
const deleted = ['비밀번호 힌트: 강아지 이름'];
// 관리 키예요. 실제 서비스는 로그인으로 확인하지만, 이 수업에서는 키 하나로 줄였어요.
const ADMIN_KEY = 'mq-admin-7';

module.exports = (request, response) => {
  if (request.method === 'GET' && request.url === '/api/notes') {
    // 메모 화면(페이지 출처)은 이 응답을 읽어도 돼요.
    response.setHeader('Access-Control-Allow-Origin', process.env.PAGE_ORIGIN);
    response.setHeader('Content-Type', 'application/json; charset=utf-8');
    response.end(JSON.stringify(notes));
    return;
  }
  if (request.method === 'GET' && request.url === '/api/admin/notes') {
    // Access-Control-Allow-Origin이 없어서 다른 출처의 화면은 이 응답을 읽지 못해요.
    // 고칠 곳: 관리 키(X-Admin-Key 요청 헤더)가 맞지 않으면 401로 거절해요.
    response.setHeader('Content-Type', 'application/json; charset=utf-8');
    response.end(JSON.stringify({ notes, deleted }));
    return;
  }
  response.statusCode = 404;
  response.end();
};
"""
KEY_CHECK = "    if (request.headers['x-admin-key'] !== ADMIN_KEY) { response.statusCode = 401; response.end(); return; }\n"
FIX4 = ("""    // 고칠 곳: 관리 키(X-Admin-Key 요청 헤더)가 맞지 않으면 401로 거절해요.
""", """    // 관리 키가 맞는 요청에만 답해요. 브라우저 밖에서는 Origin 헤더를 무엇으로든 보낼 수 있어요.
""" + KEY_CHECK)
S4_SOLUTION = S4_START.replace(*FIX4)
ORIGIN_CHECK = "    if (request.headers.origin !== process.env.PAGE_ORIGIN) { response.statusCode = 401; response.end(); return; }\n"

# ---------------------------------------------------------------- step 5: challenge
S5_START = """// 메모 API 서버예요. 메모 화면(페이지 출처)은 목록을 읽고(GET), 새 메모를 더해 저장해요(PUT, JSON 본문).
// 관리 주소(/api/admin/notes)는 관리 키가 맞는 요청에만 답해야 해요.
const notes = ['첫 메모'];
const deleted = ['비밀번호 힌트: 강아지 이름'];
const ADMIN_KEY = 'mq-admin-7';

module.exports = (request, response) => {
  if (request.url === '/api/admin/notes') {
    // 고칠 곳(3): 페이지 출처에서 온 요청에만 답하려고 Origin을 확인해요.
""" + ORIGIN_CHECK + """    response.setHeader('Content-Type', 'application/json; charset=utf-8');
    response.end(JSON.stringify({ notes, deleted }));
    return;
  }
  // 고칠 곳(1): 메모 화면이 이 API의 응답을 읽을 수 있게 해요.
  if (request.method === 'OPTIONS') {
    response.setHeader('Access-Control-Allow-Methods', 'PUT');
    // 고칠 곳(2): 본 요청이 보낼 헤더도 허락해요.
    response.statusCode = 204;
    response.end();
    return;
  }
""" + SERVER_PUT
FIX5A = ("""  // 고칠 곳(1): 메모 화면이 이 API의 응답을 읽을 수 있게 해요.
""", """  // 미리 묻는 요청의 응답도, 본 요청의 응답도 페이지 출처를 허락해야 해요.
  response.setHeader('Access-Control-Allow-Origin', process.env.PAGE_ORIGIN);
""")
FIX5B = ("""    // 고칠 곳(2): 본 요청이 보낼 헤더도 허락해요.
""", """    response.setHeader('Access-Control-Allow-Headers', 'Content-Type');
""")
FIX5C = ("""    // 고칠 곳(3): 페이지 출처에서 온 요청에만 답하려고 Origin을 확인해요.
""" + ORIGIN_CHECK, """    // Origin은 브라우저 밖에서 꾸밀 수 있어요. 관리 키로 확인해요.
""" + KEY_CHECK)
S5_SOLUTION = S5_START.replace(*FIX5A).replace(*FIX5B).replace(*FIX5C)

SAVE = [dict(kind='fill', selector='#memo', value='우유 사기'), dict(kind='click', selector='#save')]
SAVED = [dict(kind='text', selector='#status', pattern='^저장했어요$'),
         dict(kind='text', selector='#notes', pattern='우유 사기'),
         dict(kind='log', pattern='OPTIONS /api/notes · Origin: 페이지 출처 → 204\\n\\[API 출처 서버\\] PUT /api/notes · Origin: 페이지 출처 → 204')]
LOADED = dict(kind='text', selector='#status', pattern='^불러왔어요$')
ADMIN = '/api/admin/notes'


def direct(status, pattern=None, **headers):
    check = dict(kind='direct', path=ADMIN, status=status)
    if pattern:
        check['pattern'] = pattern
    if headers:
        check['headers'] = {name.replace('_', '-'): value for name, value in headers.items()}
    return check


S4_CHECKS = [LOADED,
             direct(401),
             direct(401, Origin='{{PAGE_ORIGIN}}'),
             direct(401, X_Admin_Key='guess'),
             direct(200, '비밀번호 힌트', X_Admin_Key='mq-admin-7')]
S5_CHECKS = [LOADED] + SAVE + SAVED + [direct(401, Origin='{{PAGE_ORIGIN}}'), direct(200, '비밀번호 힌트', X_Admin_Key='mq-admin-7')]


LESSON = java_lesson(
    key='cors-origins', folder='cors_origins', pilot='출', revision=1,
    category='network', category_title='네트워크', track=None,
    category_evidence='브라우저의 같은 출처 정책과 CORS(Access-Control-Allow-Origin·preflight)를 실제 브라우저와 두 루프백 출처로 다루는 네트워크 심화 수업이에요.',
    track_evidence='트랙 없음: 새 수업의 트랙(필수·고급)은 사용자 승인 없이 정하지 않아요.',
    added_on=ADDED_ON, approval=APPROVAL,
    grading=WEB_GRADING, reset=WEB_RESET, narration_policy=WEB_NARRATION,
    learning_strategy='각 스텝은 먼저 실행해 서버 기록과 브라우저 콘솔을 비교해요. 서버가 답했는데 화면이 실패한 원인을 찾은 뒤 표시한 한 곳만 고치고 다시 실행해요. 해설은 내 코드를 보존한 채 따로 진행해요.',
    origin='이슈 #31 수업 B(#10 분할, 2026-12-06 오너 위임 결정)로 새로 만든 HTTP 심화 선택 수업.',
    decided_by='오너 위임: 2026-12-06 #10 분할 계획 결정(분류는 작성자 판단)',
    title='CORS · 서버는 응답했는데 브라우저가 막아요',
    audience='연결 재사용과 캐시 검증 수업까지 마친 학습자. HTTP 요청·응답 헤더를 읽고, 자바스크립트 fetch로 요청을 보내 본 사람',
    prerequisites=['HTTP 요청 줄·상태 줄·헤더를 구별해요(네트워크 · HTTP 요청과 응답 읽기).',
                   '응답 헤더가 클라이언트의 동작을 바꾼다는 것을 봤어요(연결 재사용과 캐시 검증).',
                   '자바스크립트의 함수, 객체, async·await를 읽을 수 있어요. 서버 코드는 Node의 (request, response) 함수 하나예요.'],
    objectives=['서버가 200으로 답했는데도 다른 출처의 화면이 응답을 읽지 못하는 것을 서버 기록과 브라우저 콘솔로 확인하고, Access-Control-Allow-Origin으로 페이지 출처를 허락해요.',
                'JSON 본문의 PUT처럼 단순하지 않은 요청 앞에 브라우저가 보내는 미리 묻는 요청(OPTIONS)을 기록으로 보고, 허락할 메서드와 헤더로 답해요. 필요 없는 헤더가 미리 묻기를 부르는 것도 확인해요.',
                'CORS는 브라우저가 화면에 응답을 넘길지 정하는 규칙일 뿐 서버를 지키지 않는다는 것을 브라우저 밖 요청으로 확인하고, 서버에서 키로 접근을 막아요.'],
    scope=['실제 Chromium에서 루프백의 두 출처(같은 주소, 다른 포트): 페이지 출처의 화면과 API 출처의 Node 서버(server.cjs), '
           '요청의 Origin 헤더, Access-Control-Allow-Origin, 미리 묻는 요청(OPTIONS)과 Access-Control-Allow-Methods·Allow-Headers, '
           '미리 묻지 않는 단순 요청의 경계(본문 없는 GET과 Content-Type), 브라우저 밖 요청과 서버의 키 확인'],
    out_of_scope=['쿠키·자격 증명(credentials)과 Access-Control-Allow-Credentials', 'Access-Control-Max-Age(미리 묻기 결과 캐시)',
                  'Access-Control-Expose-Headers', 'CSRF 방어', '로그인·토큰 인증의 실제 구현', 'HTTPS', '스프링의 CORS 설정'],
    sources=[
        ('https://fetch.spec.whatwg.org/#http-cors-protocol',
         '브라우저는 다른 출처로 보낸 요청에 Origin 헤더를 붙여요. 응답의 Access-Control-Allow-Origin이 그 출처(또는 *)와 맞아야 응답을 화면의 코드에 넘겨요.',
         'Fetch 표준 3.2 CORS 프로토콜이에요. 시작 코드에서 서버 기록은 200인데 화면은 불러오지 못하는 것을 실제 Chromium으로 확인해요.'),
        ('https://fetch.spec.whatwg.org/#cors-preflight-fetch',
         '단순하지 않은 요청(PUT 같은 메서드, application/json 같은 본문 종류) 앞에는 OPTIONS로 미리 물어요. 그 응답이 2xx이고 메서드와 헤더를 허락해야 본 요청을 보내요.',
         'Fetch 표준 4.8 CORS-preflight fetch예요. Allow-Methods만 있을 때 Content-Type 헤더 때문에 막히는 것을 실행으로 확인해요.'),
        ('https://fetch.spec.whatwg.org/#cors-safelisted-request-header',
         'Accept 같은 헤더와 text/plain 등 세 가지 본문 종류의 Content-Type만 미리 묻지 않아도 되는 헤더예요. application/json은 아니에요.',
         'Fetch 표준의 CORS-safelisted request-header 정의예요. 본문 없는 GET에 Content-Type: application/json을 붙이면 OPTIONS가 먼저 가는 것을 서버 기록으로 확인해요.'),
        ('https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/CORS',
         'CORS는 서버가 동일 출처 정책을 풀어 주는 방법이에요. 요청이 서버에 닿는 것을 막지 않아요.',
         'MDN 안내예요. 브라우저 밖 요청이 같은 서버에서 지운 메모까지 읽는 것을 실행으로 확인하고, 서버의 키 확인으로 막아요.'),
    ],
    description='메모 화면(페이지 출처)과 메모 API(API 출처)를 실제 브라우저로 열어요. 서버가 받은 요청 기록, 브라우저 콘솔, 화면을 함께 읽으며 server.cjs를 고쳐요.',
    brief=('CORS(Access-Control-Allow-Origin, 미리 묻는 요청)와 그 한계를 다뤄요.',
           '다른 출처의 메모 API를 화면이 읽고 저장할 수 있게 하고, 관리 주소는 서버에서 지켜요.',
           ['서버가 답해도 브라우저가 막을 수 있어요.', '미리 묻는 요청에 허락할 메서드와 헤더로 답해요.', 'CORS는 서버를 지키지 않아요.'],
           '실제 Chromium으로 루프백의 두 출처를 열어요. 서버가 받은 요청은 메서드·경로·Origin·상태로 기록돼요.',
           '서버가 200으로 답했는데 왜 화면은 불러오지 못했을까요?'),
    representative=dict(slug='cors-challenge', expected_action='모든 응답에 페이지 출처를 허락하고, 미리 묻는 요청에 Content-Type 헤더를 허락하고, 관리 주소는 Origin 대신 관리 키로 확인해요.',
                        acceptance='화면이 목록을 읽고 저장하며 서버 기록에 OPTIONS 뒤 PUT이 있어야 해요. 꾸민 Origin의 브라우저 밖 요청은 401, 키가 맞는 요청만 200이어야 해요.',
                        reset='준비 코드와 메모 화면으로 돌아가요.', narration='시작 코드에서 화면이 불러오지 못하고 꾸민 Origin이 관리 목록을 읽는 것을 본 뒤 세 곳을 고쳐 다시 실행해요.'),
    chapters=[
        dict(title='서버는 답했는데 브라우저가 막아요', objectives=['서버 기록과 브라우저 콘솔을 비교해 CORS 거절을 구별하고, 서버의 응답 헤더로 페이지 출처를 허락해요.'],
             units=[
                 dict(title='다른 출처의 메모 API', objectives=['같은 주소라도 포트가 다르면 다른 출처라서, 서버가 답해도 브라우저가 응답을 화면에 넘기지 않는다는 것을 확인해요.',
                                                          'JSON 본문의 PUT 앞에 브라우저가 OPTIONS로 미리 묻고, 서버가 메서드와 헤더를 허락해야 본 요청을 보낸다는 것을 확인해요.',
                                                          '본문 없는 GET에 필요 없는 헤더를 붙이면 미리 묻기가 생긴다는 것을 서버 기록으로 확인해요.'],
                      premise='메모 화면(index.html)은 루프백의 페이지 출처에서 열리고, 메모 API(server.cjs)는 포트가 다른 API 출처에서 답해요. 실행 결과에는 서버가 받은 요청 줄, 브라우저 콘솔 줄, 마지막 화면 글자가 나와요. 포트 번호는 (페이지 출처)·(API 출처)로 바꿔 보여 줘요.',
                      steps=[
                          server_step(PAGE, slug='allow-page-origin', title='서버는 200인데 화면이 못 읽는 메모를 읽게 하세요',
                               objectives=['다른 출처의 응답은 Access-Control-Allow-Origin이 그 출처를 허락해야 화면의 코드가 읽는다는 것을 확인해요.'],
                               start=START_NEW,
                               intro=['메모 화면은 API 출처의 `/api/notes`에서 메모 목록을 불러와요. 지금은 화면에 「불러오지 못했어요」가 나와요.',
                                      '실행 결과의 `[API 출처 서버]` 줄은 서버가 받은 요청과 답한 상태예요. `[error]` 줄은 브라우저 콘솔이에요.'],
                               know='출처는 프로토콜, 주소, 포트를 합친 거예요. 두 출처는 주소가 같고 포트만 달라도 다른 출처예요. 브라우저는 다른 출처로 보내는 요청에 `Origin` 헤더로 페이지 출처를 적어요. 응답의 `Access-Control-Allow-Origin`이 그 출처와 같아야 응답을 화면의 코드에 넘겨요. 이 규칙이 CORS예요.',
                               todo=[TODO_RUN_BEFORE + ' ' + TODO_READ_LOG,
                                     '`고칠 곳` 자리에 응답 헤더 `Access-Control-Allow-Origin`을 `process.env.PAGE_ORIGIN`으로 붙이는 줄을 쓰세요.',
                                     TODO_RUN_AFTER, TODO_SUBMIT],
                               starter=S1_START, solution=S1_SOLUTION,
                               web_checks=[LOADED, dict(kind='text', selector='#notes', pattern='첫 메모\\s*장보기'),
                                           dict(kind='log', pattern='\\[API 출처 서버\\] GET /api/notes · Origin: 페이지 출처 → 200')],
                               success='화면이 「불러왔어요」와 두 메모를 보여 주고, 서버 기록에는 페이지 출처에서 온 GET이 200이에요.',
                               complexity=dict(prior='응답 헤더가 클라이언트의 동작을 바꾸는 것을 봤어요.', new='출처, Origin 헤더, Access-Control-Allow-Origin',
                                               changed='응답에 페이지 출처를 허락하는 헤더를 붙임', evidence='서버 기록의 상태, 브라우저 콘솔의 CORS 오류, 화면 글자', lines=1),
                               narration=[
                                   ('say', '메모 화면이 다른 출처의 API에서 메모를 불러오는 코드예요.', 'text:메모 화면은 API 출처의 /api/notes에서 메모 목록을 불러와요.'),
                                   ('run',),
                                   ('say', '서버 줄을 보면 페이지 출처에서 온 GET에 200으로 답했어요. 그런데 콘솔에는 CORS policy 오류가 있고, 화면은 불러오지 못했어요.', 'output'),
                                   ('say', '서버는 답했어요. 응답을 화면에 넘기지 않은 건 브라우저예요. 이 응답에는 읽어도 되는 출처가 없어요.', 'code:    // 고칠 곳: 이 응답을 읽어도 되는 출처를 브라우저에 알려요.'),
                                   ('patch', *FIX1, '응답에 Access-Control-Allow-Origin으로 페이지 출처를 적어요.'),
                                   ('run',),
                                   ('say', '이제 콘솔 오류가 없고 화면에 첫 메모와 장보기가 나와요.', 'output'),
                                   ('say', '조심하세요. 서버가 자기 출처를 적으면 된다고 생각하기 쉬워요. 이 헤더에는 응답을 읽을 화면의 출처를 적어야 해요.', 'text:응답의 Access-Control-Allow-Origin이 그 출처와 같아야 응답을 화면의 코드에 넘겨요.'),
                                   ('submit',)],
                               review={'조심하세요. 서버가 자기 출처를 적으면 된다고 생각하기 쉬워요. 이 헤더에는 응답을 읽을 화면의 출처를 적어야 해요.':
                                       '허락할 출처를 서버 자신의 출처로 적는 것이 흔한 혼동이에요. 기록된 오답(process.env.API_ORIGIN)이 실제 Chromium에서 다시 CORS 오류로 막혀 거절되는 것을 실행으로 확인해요.',
                                       '서버는 답했어요. 응답을 화면에 넘기지 않은 건 브라우저예요. 이 응답에는 읽어도 되는 출처가 없어요.':
                                       '바로 앞 실행 기록에서 서버 줄은 → 200이고 콘솔 줄은 CORS policy 오류예요. 막은 주체가 서버가 아니라 브라우저라는 이 수업의 핵심 구별을 기록된 출력 그대로 말해요. 시작 코드의 응답에 Access-Control-Allow-Origin이 없다는 것은 코드의 고칠 곳 줄과 같아요.'},
                               accepts=[([("    response.setHeader('Access-Control-Allow-Origin', process.env.PAGE_ORIGIN);", "    response.setHeader('Access-Control-Allow-Origin', '*');")],
                                         '쿠키를 보내지 않는 요청에는 모든 출처를 허락하는 *도 브라우저가 받아들여요.')],
                               rejects=[([("    response.setHeader('Access-Control-Allow-Origin', process.env.PAGE_ORIGIN);", "    response.setHeader('Access-Control-Allow-Origin', process.env.API_ORIGIN);")],
                                         '서버 자신의 출처를 허락해도 화면의 출처와 달라서 브라우저가 막아요.'),
                                        ([("    response.setHeader('Access-Control-Allow-Origin', process.env.PAGE_ORIGIN);", "    response.setHeader('Origin', process.env.PAGE_ORIGIN);")],
                                         'Origin은 요청 헤더예요. 응답에 붙여도 브라우저는 허락으로 읽지 않아요.')]),
                          server_step(PAGE, slug='answer-preflight', title='저장 전에 묻는 요청에 허락으로 답하세요',
                               objectives=['JSON 본문의 PUT 앞에 브라우저가 OPTIONS로 미리 묻고, 서버가 메서드와 요청 헤더를 허락해야 본 요청을 보낸다는 것을 확인해요.'],
                               start=START_NEW,
                               intro=['이번엔 메모를 저장해요. 실행하면 입력 칸에 `우유 사기`를 쓰고 저장 버튼을 눌러요. 저장은 메모 목록을 JSON 본문으로 PUT 해요.',
                                      '모든 응답에는 이미 `Access-Control-Allow-Origin`이 있어요. 그런데 서버 기록에 PUT이 없고, 화면에는 「저장하지 못했어요」가 나와요.'],
                               know='PUT 같은 메서드나 `Content-Type: application/json` 같은 헤더를 쓰는 요청은 단순하지 않은 요청이에요. 브라우저는 본 요청 전에 같은 주소로 `OPTIONS` 요청을 보내 미리 물어요(preflight). 그 응답의 `Access-Control-Allow-Methods`에 메서드가, `Access-Control-Allow-Headers`에 요청 헤더가 있어야 본 요청을 보내요.',
                               todo=[TODO_RUN_BEFORE + ' 서버 기록에서 OPTIONS 다음에 무엇이 오는지, 콘솔 오류가 무엇을 허락하지 않았다고 하는지 보세요.',
                                     '`고칠 곳` 자리에 `Access-Control-Allow-Methods`로 `PUT`을 허락하는 줄을 쓰고 실행해 오류가 어떻게 바뀌는지 보세요.',
                                     '그 아래에 `Access-Control-Allow-Headers`로 `Content-Type`을 허락하는 줄을 더 쓰세요.',
                                     TODO_RUN_AFTER, TODO_SUBMIT],
                               starter=S2_START, solution=S2_SOLUTION,
                               web_checks=[LOADED] + SAVE + SAVED,
                               success='서버 기록에 OPTIONS 204 다음 PUT 204가 있고, 화면은 「저장했어요」와 우유 사기를 보여 줘요.',
                               complexity=dict(prior='Access-Control-Allow-Origin으로 다른 출처의 응답을 읽게 했어요.', new='미리 묻는 요청(OPTIONS)과 Allow-Methods·Allow-Headers',
                                               changed='미리 묻는 요청의 응답에 허락할 메서드와 헤더를 붙임', evidence='서버 기록의 OPTIONS·PUT 줄과 콘솔 오류의 바뀐 이유', lines=2),
                               narration=[
                                   ('say', '메모를 하나 더해 PUT으로 저장하는 경우예요. 모든 응답에 페이지 출처는 이미 허락했어요.', 'text:모든 응답에는 이미 Access-Control-Allow-Origin이 있어요.'),
                                   ('run',),
                                   ('say', '저장 버튼을 누르자 서버가 받은 건 PUT이 아니라 OPTIONS예요. 콘솔은 PUT 메서드를 허락하지 않았다고 해요.', 'output'),
                                   ('say', '미리 묻는 요청에 204로만 답하고 무엇을 허락하는지는 알리지 않아요.', 'code:    // 고칠 곳: 허락할 메서드와 요청 헤더를 알려요.'),
                                   ('patch', *FIX2A, '먼저 PUT 메서드를 허락해요.'),
                                   ('run',),
                                   ('say', '이번엔 오류가 바뀌었어요. content-type 요청 헤더를 허락하지 않았대요. 여전히 PUT은 오지 않았어요.', 'output'),
                                   ('patch', *FIX2B, 'Content-Type 요청 헤더도 허락해요.'),
                                   ('run',),
                                   ('say', '이제 OPTIONS 다음에 PUT이 와서 204로 답했어요. 화면에는 저장했어요와 우유 사기가 나와요.', 'output'),
                                   ('say', '조심하세요. 허락 헤더를 PUT의 응답에 붙이기 쉬워요. 브라우저는 OPTIONS의 답을 보고 PUT을 보낼지 정해서, PUT은 아예 서버에 오지 않아요.', 'text:브라우저는 본 요청 전에 같은 주소로 OPTIONS 요청을 보내 미리 물어요(preflight).'),
                                   ('submit',)],
                               review={'조심하세요. 허락 헤더를 PUT의 응답에 붙이기 쉬워요. 브라우저는 OPTIONS의 답을 보고 PUT을 보낼지 정해서, PUT은 아예 서버에 오지 않아요.':
                                       '본 요청의 응답에 허락 헤더를 붙이는 것이 흔한 실수예요. 기록된 오답(두 줄을 PUT 처리로 옮김)이 서버 기록에 PUT 없이 거절되는 것을 실제 Chromium으로 확인해요.'},
                               accepts=[([("response.setHeader('Access-Control-Allow-Methods', 'PUT');", "response.setHeader('Access-Control-Allow-Methods', 'GET, PUT');"),
                                          ("response.setHeader('Access-Control-Allow-Headers', 'Content-Type');", "response.setHeader('Access-Control-Allow-Headers', 'content-type');")],
                                         '허락 목록에 메서드를 더 적어도 되고, 헤더 이름은 대소문자를 가리지 않아요.')],
                               rejects=[([("    response.setHeader('Access-Control-Allow-Headers', 'Content-Type');\n", '')],
                                         'Content-Type: application/json 헤더를 허락하지 않으면 PUT을 보내지 않아요.'),
                                        ([("    response.setHeader('Access-Control-Allow-Methods', 'PUT');\n    response.setHeader('Access-Control-Allow-Headers', 'Content-Type');\n", ''),
                                          ("    // 본문(JSON 배열)을 다 받으면 메모 목록을 바꿔요.\n",
                                           "    // 본문(JSON 배열)을 다 받으면 메모 목록을 바꿔요.\n    response.setHeader('Access-Control-Allow-Methods', 'PUT');\n    response.setHeader('Access-Control-Allow-Headers', 'Content-Type');\n")],
                                         '허락 헤더를 PUT의 응답에 붙이면 미리 묻는 요청이 거절돼 PUT이 서버에 오지 않아요.')]),
                          step(slug='simple-get', title='미리 묻지 않아도 되는 GET으로 고치세요',
                               objectives=['본문 없는 GET에 Content-Type: application/json을 붙이면 단순하지 않은 요청이 되어 OPTIONS가 먼저 간다는 것을 확인하고, 필요 없는 헤더를 빼요.'],
                               start=START_NEW,
                               entry_file='index.html', web_api='server.cjs', files={'server.cjs': S3_SERVER},
                               intro=['이번엔 메모 화면의 코드(index.html)를 고쳐요. 서버(server.cjs)는 목록 GET에만 답하고 OPTIONS는 처리하지 않아요.',
                                      '지금은 화면에 「불러오지 못했어요」가 나와요. 서버 기록에는 GET이 아니라 OPTIONS가 있어요.'],
                               know='메서드가 GET·HEAD·POST이고 요청 헤더가 `Accept`처럼 허락된 것뿐이면 단순한 요청이라 미리 묻지 않아요. `Content-Type`은 `text/plain` 같은 세 가지 값일 때만 허락돼요. `application/json`을 붙이면 GET이어도 미리 물어요.',
                               todo=[TODO_RUN_BEFORE + ' 서버 기록의 첫 줄이 어떤 메서드인지 보세요.',
                                     '`고칠 곳` 아래 `fetch` 줄에서 `headers` 옵션을 빼 헤더 없이 GET을 보내세요.',
                                     TODO_RUN_AFTER, TODO_SUBMIT],
                               starter=S3_START, solution=S3_SOLUTION,
                               web_checks=[LOADED, dict(kind='log', pattern='^(?![\\s\\S]*OPTIONS)[\\s\\S]*GET /api/notes · Origin: 페이지 출처 → 200')],
                               success='서버 기록에 OPTIONS 없이 GET 200만 있고, 화면은 「불러왔어요」예요.',
                               complexity=dict(prior='PUT 앞의 미리 묻는 요청을 봤어요.', new='미리 묻지 않는 단순 요청의 경계(허락된 헤더와 Content-Type 값)',
                                               changed='GET에서 필요 없는 Content-Type 헤더를 뺌', evidence='서버 기록에 OPTIONS가 있는지와 화면 글자', lines=1),
                               narration=[
                                   ('say', '이번엔 화면 쪽 코드예요. 목록만 읽는 GET이에요.', 'text:이번엔 메모 화면의 코드(index.html)를 고쳐요.'),
                                   ('run',),
                                   ('say', '서버가 받은 건 OPTIONS이고 404로 답했어요. GET은 아예 보내지 않았어요.', 'output'),
                                   ('say', '본문이 없는 GET인데 본문 종류를 JSON이라고 적었어요. 이 헤더 때문에 단순한 요청이 아니게 됐어요.', "code:      const response = await fetch(API_ORIGIN + '/api/notes', { headers: { 'Content-Type': 'application/json' } });"),
                                   ('patch', *FIX3, 'headers 옵션을 빼서 헤더 없이 GET을 보내요.'),
                                   ('run',),
                                   ('say', '이제 OPTIONS 없이 GET 한 번에 200이에요. 화면은 불러왔어요예요.', 'output'),
                                   ('say', '조심하세요. 직접 만든 헤더로 바꾸면 괜찮다고 생각하기 쉬워요. 허락 목록에 없는 헤더는 이름이 무엇이든 미리 묻기를 불러요.', 'text:요청 헤더가 Accept처럼 허락된 것뿐이면 단순한 요청이라 미리 묻지 않아요.'),
                                   ('submit',)],
                               review={'조심하세요. 직접 만든 헤더로 바꾸면 괜찮다고 생각하기 쉬워요. 허락 목록에 없는 헤더는 이름이 무엇이든 미리 묻기를 불러요.':
                                       'Content-Type만 문제라고 보고 다른 헤더로 바꾸는 실수예요. 기록된 오답(X-Requested-With)이 서버 기록에 OPTIONS를 남기고 화면이 불러오지 못해 거절되는 것을 실제 Chromium으로 확인해요.'},
                               accepts=[([("      const response = await fetch(API_ORIGIN + '/api/notes');", "      const response = await fetch(API_ORIGIN + '/api/notes', { headers: { 'Accept': 'application/json' } });")],
                                         'Accept는 허락된 헤더라 붙여도 미리 묻지 않아요.')],
                               rejects=[([("      const response = await fetch(API_ORIGIN + '/api/notes');", "      const response = await fetch(API_ORIGIN + '/api/notes', { headers: { 'X-Requested-With': 'fetch' } });")],
                                         '허락 목록에 없는 헤더는 이름과 상관없이 미리 묻기를 불러요.')]),
                      ]),
             ]),
        dict(title='CORS는 서버를 지키지 않아요', objectives=['브라우저 밖 요청은 CORS와 상관없이 서버의 응답을 읽는다는 것을 확인하고, 서버에서 접근을 막아요.'],
             units=[
                 dict(title='브라우저 밖 요청', objectives=['Access-Control-Allow-Origin이 없어도 브라우저 밖 요청은 응답을 그대로 읽고, Origin 헤더도 꾸밀 수 있다는 것을 확인해요. 서버가 키로 확인하게 해요.'],
                      premise='실행 결과의 `[브라우저 밖 요청]` 줄은 브라우저가 아닌 프로그램(Node의 fetch)이 API 출처로 보낸 요청과 받은 응답이에요. 서버 기록에도 같은 요청이 남아요.',
                      steps=[
                          server_step(PAGE, slug='cors-is-not-protection', title='브라우저 밖에서도 관리 목록을 못 읽게 하세요',
                               objectives=['CORS는 브라우저가 화면에 응답을 넘길지 정할 뿐, 요청이 서버에 닿고 답을 받는 것은 막지 않는다는 것을 확인하고 서버에서 키로 막아요.'],
                               start=START_NEW,
                               intro=['관리 주소 `/api/admin/notes`는 지운 메모까지 보여 줘요. 이 응답에는 Access-Control-Allow-Origin이 없어서 다른 출처의 화면은 읽지 못해요.',
                                      '실행하면 브라우저 밖에서 관리 주소로 네 번 요청해요. 헤더 없이, Origin을 페이지 출처로 꾸며서, 틀린 키로, 맞는 키 `mq-admin-7`로 보내요.'],
                               know='CORS는 브라우저가 지키는 규칙이에요. 브라우저 밖 프로그램은 CORS를 따르지 않고 응답을 그대로 읽어요. `Origin` 같은 요청 헤더도 원하는 값으로 보낼 수 있어요. 그래서 누가 읽어도 되는지는 서버가 요청에 담긴 증명(이 수업에서는 `X-Admin-Key` 헤더의 관리 키)으로 확인해야 해요. Node의 서버 코드에서는 요청 헤더 이름을 소문자(`x-admin-key`)로 써서 읽어요.',
                               todo=[TODO_RUN_BEFORE + ' `[브라우저 밖 요청]` 네 줄의 상태와 본문을 보세요.',
                                     '`고칠 곳` 자리에 `x-admin-key` 요청 헤더가 `ADMIN_KEY`와 다르면 401로 답하고 끝내는 줄을 쓰세요.',
                                     TODO_RUN_AFTER, TODO_SUBMIT],
                               starter=S4_START, solution=S4_SOLUTION,
                               web_checks=S4_CHECKS,
                               success='키가 없거나 틀리거나 Origin만 꾸민 요청은 401이고, 맞는 키의 요청만 지운 메모를 받아요. 화면은 여전히 메모를 불러와요.',
                               complexity=dict(prior='CORS로 다른 출처의 화면이 응답을 읽게 했어요.', new='CORS의 한계와 서버 쪽 접근 확인',
                                               changed='관리 주소에서 키가 맞지 않으면 401로 답함', evidence='브라우저 밖 요청 네 줄의 상태와 본문', lines=1),
                               narration=[
                                   ('say', '관리 주소에는 허락 헤더가 없어서 다른 출처의 화면은 읽지 못해요. 그럼 안전할까요?', 'text:이 응답에는 Access-Control-Allow-Origin이 없어서 다른 출처의 화면은 읽지 못해요.'),
                                   ('run',),
                                   ('say', '브라우저 밖 요청 네 개가 모두 200이고, 본문에 지운 메모 비밀번호 힌트까지 나왔어요.', 'output'),
                                   ('say', '관리 주소가 누가 보냈는지 확인하지 않고 답해요.', 'code:    // 고칠 곳: 관리 키(X-Admin-Key 요청 헤더)가 맞지 않으면 401로 거절해요.'),
                                   ('patch', *FIX4, '관리 키가 다르면 401로 답하고 끝내요.'),
                                   ('run',),
                                   ('say', '이제 헤더 없는 요청, Origin만 꾸민 요청, 틀린 키는 401이에요. 맞는 키만 200이에요.', 'output'),
                                   ('say', '조심하세요. Origin이 페이지 출처인지 확인하면 된다고 생각하기 쉬워요. 브라우저 밖에서는 Origin을 꾸밀 수 있어서 두 번째 요청이 그대로 읽어요.', 'text:Origin 같은 요청 헤더도 원하는 값으로 보낼 수 있어요.'),
                                   ('submit',)],
                               review={'조심하세요. Origin이 페이지 출처인지 확인하면 된다고 생각하기 쉬워요. 브라우저 밖에서는 Origin을 꾸밀 수 있어서 두 번째 요청이 그대로 읽어요.':
                                       'CORS를 보호 수단으로 오해해 Origin으로 접근을 막는 실수예요. 기록된 오답(Origin 비교)이 Origin을 꾸민 브라우저 밖 요청에 200을 줘 거절되는 것을 실행으로 확인해요.'},
                               accepts=[([(KEY_CHECK, "    if (ADMIN_KEY !== request.headers['x-admin-key']) { response.writeHead(401).end(); return; }\n")],
                                         '비교 순서를 바꾸고 writeHead로 상태를 정해도 같은 401이에요.')],
                               rejects=[([(KEY_CHECK, ORIGIN_CHECK)],
                                         'Origin은 브라우저 밖에서 꾸밀 수 있어 꾸민 요청이 관리 목록을 읽어요.'),
                                        ([(KEY_CHECK, "    if (!request.headers['x-admin-key']) { response.statusCode = 401; response.end(); return; }\n")],
                                         '키가 있기만 하면 통과시키면 아무 값이나 보낸 요청이 읽어요.')]),
                      ]),
                 dict(title='도전: 메모 API 정리', objectives=['페이지 출처 허락, 미리 묻는 요청의 허락, 관리 주소의 키 확인을 한 서버에 함께 지켜요.'],
                      premise='메모 화면은 목록을 읽고 우유 사기를 저장해요. 브라우저 밖에서는 Origin을 꾸민 요청과 맞는 키의 요청을 관리 주소로 보내요.',
                      steps=[
                          server_step(PAGE, slug='cors-challenge', title='화면은 읽고 저장하게, 관리 목록은 키로만 열리게 하세요',
                               objectives=['미리 묻는 요청과 본 요청 모두에 페이지 출처를 허락하고, 필요한 헤더를 허락하며, 접근 확인은 CORS가 아니라 서버의 키로 해요.'],
                               start=START_NEW,
                               intro=['실행하면 화면이 메모를 불러오지 못하고 저장도 실패해요. 브라우저 밖에서 Origin만 꾸민 요청은 관리 목록을 읽어요.',
                                      '고칠 곳은 세 군데예요. 각 자리를 고칠 때마다 실행해 서버 기록과 콘솔이 어떻게 바뀌는지 보세요.'],
                               know='미리 묻는 요청(OPTIONS)의 응답에도 `Access-Control-Allow-Origin`이 있어야 해요. 허락 헤더는 OPTIONS의 응답에, 출처 허락은 두 응답 모두에 붙여요. 접근 확인은 꾸밀 수 없는 증명(관리 키)으로 서버에서 해요.',
                               todo=[TODO_RUN_BEFORE + ' ' + TODO_READ_LOG,
                                     '`고칠 곳(1)`에 모든 응답에 페이지 출처를 허락하는 줄을 쓰세요.',
                                     '`고칠 곳(2)`에 `Content-Type` 요청 헤더를 허락하는 줄을 쓰세요.',
                                     '`고칠 곳(3)`의 Origin 비교를 관리 키 비교로 바꾸세요.',
                                     TODO_RUN_AFTER, TODO_SUBMIT],
                               starter=S5_START, solution=S5_SOLUTION,
                               web_checks=S5_CHECKS,
                               success='화면이 불러오고 저장하며 서버 기록에 OPTIONS 204 다음 PUT 204가 있어요. Origin만 꾸민 요청은 401, 맞는 키만 200이에요.',
                               complexity=dict(prior='출처 허락, 미리 묻는 요청, CORS의 한계를 따로 다뤘어요.', new='세 동작의 조합(미리 묻는 요청의 출처 허락 포함)',
                                               changed='출처 허락을 모든 응답에, Content-Type 허락, 키 확인', evidence='서버 기록, 콘솔 오류, 화면, 브라우저 밖 요청의 상태', lines=3),
                               narration=[
                                   ('say', '메모 API를 정리하는 마지막 문제예요. 먼저 그대로 실행해 볼게요.', 'text:고칠 곳은 세 군데예요.'),
                                   ('run',),
                                   ('say', '서버는 GET에 200으로 답했지만 콘솔에 CORS 오류가 있고 화면의 메모 목록은 비었어요. 저장도 미리 묻는 요청에서 막혔어요. Origin만 꾸민 브라우저 밖 요청은 관리 목록을 읽었고요.', 'output'),
                                   ('patch', *FIX5A, '먼저 모든 응답에 페이지 출처를 허락해요. 미리 묻는 요청의 응답도 포함이에요.'),
                                   ('run',),
                                   ('say', '목록은 불러왔어요. 저장은 OPTIONS만 오고 content-type 헤더를 허락하지 않았다는 오류가 나요.', 'output'),
                                   ('patch', *FIX5B, 'Content-Type 요청 헤더를 허락해요.'),
                                   ('run',),
                                   ('say', '이제 OPTIONS 다음 PUT이 오고 화면은 저장했어요예요. 그런데 Origin을 꾸민 요청은 아직 200이에요.', 'output'),
                                   ('say', 'Origin 비교는 브라우저 밖에서 꾸민 값에 속아요.', 'code:    // 고칠 곳(3): 페이지 출처에서 온 요청에만 답하려고 Origin을 확인해요.'),
                                   ('patch', *FIX5C, 'Origin 대신 관리 키로 확인해요.'),
                                   ('run',),
                                   ('say', 'Origin을 꾸민 요청은 401, 맞는 키의 요청만 200이에요.', 'output'),
                                   ('say', '조심하세요. 출처 허락을 GET의 응답에만 붙이기 쉬워요. 그러면 미리 묻는 요청의 답에 출처 허락이 없어서 저장이 막혀요.', 'text:미리 묻는 요청(OPTIONS)의 응답에도 Access-Control-Allow-Origin이 있어야 해요.'),
                                   ('submit',)],
                               review={'조심하세요. 출처 허락을 GET의 응답에만 붙이기 쉬워요. 그러면 미리 묻는 요청의 답에 출처 허락이 없어서 저장이 막혀요.':
                                       '출처 허락을 데이터 응답에만 붙이고 OPTIONS를 빼먹는 실수가 흔해요. 기록된 오답(GET 처리에만 허락)이 실제 Chromium에서 저장이 막혀 거절되는 것을 확인해요.'},
                               accepts=[([("  response.setHeader('Access-Control-Allow-Origin', process.env.PAGE_ORIGIN);\n  if (request.method === 'OPTIONS') {",
                                           "  response.setHeader('Access-Control-Allow-Origin', '*');\n  if (request.method === 'OPTIONS') {")],
                                         '쿠키를 보내지 않으니 모든 출처를 허락하는 *도 브라우저가 받아들여요. 관리 목록은 여전히 키로 지켜요.')],
                               rejects=[([("  response.setHeader('Access-Control-Allow-Origin', process.env.PAGE_ORIGIN);\n  if (request.method === 'OPTIONS') {", "  if (request.method === 'OPTIONS') {"),
                                          ("  if (request.method === 'GET' && request.url === '/api/notes') {\n",
                                           "  if (request.method === 'GET' && request.url === '/api/notes') {\n    response.setHeader('Access-Control-Allow-Origin', process.env.PAGE_ORIGIN);\n")],
                                         '미리 묻는 요청의 응답에 출처 허락이 없으면 저장이 막혀요.'),
                                        ([("    response.setHeader('Access-Control-Allow-Headers', 'Content-Type');\n", '')],
                                         'Content-Type 헤더를 허락하지 않으면 PUT을 보내지 않아요.'),
                                        ([(KEY_CHECK, ORIGIN_CHECK)],
                                         'Origin 비교는 브라우저 밖에서 꾸민 값에 속아 관리 목록을 내줘요.')]),
                      ]),
             ]),
    ],
)
LESSON.update(
    after='http-reuse-cache', sequence_prerequisites=['http-reuse-cache'],
    sequence_rationale=('http_cors_rationale',
                        'HTTP 심화 수업 B(cors-origins)는 연결 재사용과 캐시 검증(http-reuse-cache) 바로 뒤에 둔다. '
                        '응답 헤더가 클라이언트의 동작을 바꾸는 경험 위에서, 브라우저라는 클라이언트가 헤더로 응답을 막는 것을 본다. '
                        '기존 수업의 상대 순서와 선수 관계는 유지한다(2026-12-07 #31).'),
    release={'at': '2026-12-07T00:00:00Z', 'summary': 'CORS 수업을 추가했어요.',
             'reason': '이슈 #31(#10 분할)로 실제 브라우저와 두 루프백 출처로 채점하는 HTTP 심화 선택 수업을 만들었어요.',
             'details': ['다른 출처의 응답 허락, 미리 묻는 요청, 단순 요청의 경계, CORS의 한계를 5단계로 다뤄요.',
                         '실제 Chromium이 막았는지를 화면 글자와 서버가 받은 요청 기록으로 채점해요. 두 출처를 띄우는 새 실행 방식이라 그 방식을 아는 앱이 필요해요.',
                         '기존 수업의 순서·문제·학습 기록은 그대로예요. 새 수업은 연결 재사용과 캐시 검증 다음에 연결해요.']},
    openings=['이 수업에서는 서버가 답했는데도 브라우저가 화면에 응답을 넘기지 않는 이유를 배워요.',
              '먼저 다른 출처의 응답을 허락하고, 저장 전에 브라우저가 미리 묻는 요청에 답해요. 마지막엔 CORS가 서버를 지키지 않는다는 것을 브라우저 밖 요청으로 확인해요.'],
    challenge_reason='출처 허락, 미리 묻는 요청의 허락, 관리 주소의 키 확인을 한 서버에 묶는 마지막 문제를 실제 Chromium의 화면·서버 기록과 브라우저 밖 요청의 상태로 채점해요.',
)
