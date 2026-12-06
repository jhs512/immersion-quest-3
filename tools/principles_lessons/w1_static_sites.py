"""웹서버 · 파일 하나가 응답이 되기까지 (issue #29 W1·W2·W3).

One NGINX container serves files from the www folder. The learner changes a page, then the server's
configuration (site.conf) one line at a time: reload, a broken line that `nginx -t` catches, the rule
that turns a request path into a file (200 vs 404), and a second site on a second listening port.
Grading reads the real answer on the published loopback port and nginx's own access log.
"""
from web_common import (FOLDER, RELOAD, TERMINAL, TEST, UP, WEB_LOGS, bash, curl, files, http, lesson, line,
                        logs, patch, running, type_command, unit, web_step)

SITE = '''server {
    listen 80;
    root /www;
}
'''

# ---------------------------------------------------------------- 1. 파일이 응답이 돼요
OLD1, NEW1, DRAFT1 = '안내 준비 중', '3층 회의실에서 만나요', '2층 로비에서 만나요'
START1 = files(SITE, {'www/index.html': OLD1 + '\n', 'index.html': DRAFT1 + '\n'})
SOLUTION1 = {'www/index.html': NEW1 + '\n', 'index.html': DRAFT1 + '\n'}
S1 = web_step(
    slug='first-page', title='웹서버가 보여 주는 안내 문구를 바꾸세요',
    objectives=['웹서버는 요청을 받을 때 정해진 폴더의 파일을 읽어 응답 본문으로 보내요.'],
    start=('편집기에는 www/index.html과 폴더 맨 위의 index.html(지난 회의 초안)이 있어요. '
           'compose.yaml은 nginx 컨테이너 web을 실행하고 www 폴더를 웹서버의 /www에 연결해 둔 준비 파일이에요. ' + FOLDER +
           ' 아직 이 문제의 컨테이너는 없어요.'),
    intro=['팀 안내 사이트의 첫 화면이 아직 「안내 준비 중」이에요. 오늘 모임 장소로 바꿔야 해요.',
           '웹서버는 브라우저가 보낸 요청을 받아 파일을 찾아 응답해요. 요청을 보낼 때마다 파일을 새로 읽어요.'],
    know=('site.conf의 `root /www;`는 「요청 경로를 /www 폴더 안에서 찾아라」는 뜻이에요. 경로 `/`는 그 폴더의 index.html이에요. '
          '`docker compose port web 80`은 Docker가 고른 PC 쪽 주소(127.0.0.1:빈 포트)를 알려 주고, curl은 그 주소로 요청해 받은 본문을 보여 줘요.'),
    editable=['www/index.html', 'index.html'], same=['www/index.html', 'index.html', 'site.conf', 'nginx.conf', 'compose.yaml'],
    files=START1, solution_files=SOLUTION1, setup=[UP], commands=[curl()],
    todo=[type_command(UP, '웹서버가 준비될 때까지 기다리세요.'),
          type_command(curl(), '지금 받은 안내 문구를 읽으세요.'),
          f'편집기에서 웹서버가 보내는 파일의 문구를 “{NEW1}”로 바꾸세요. 따옴표는 입력하지 않아요.',
          type_command(curl(), '바뀐 문구가 오는지 읽으세요.')],
    checks=[running('web'), http('web', 80, NEW1), logs('web', line())],
    success=f'지금 www/index.html의 문구가 「{NEW1}」이고, PC에서 보낸 요청이 그 문구를 받았어요.',
    complexity=dict(prior='Docker Compose로 컨테이너를 실행하고 HTTP 요청·응답을 배웠어요.',
                    new='웹서버는 요청마다 정해진 폴더의 파일을 읽어 응답 본문으로 보내요.',
                    changed='www/index.html의 문구', evidence='curl이 받은 응답 본문', lines=1, services=0),
    narration=[
        ('say', '팀 안내 사이트의 첫 화면을 오늘 모임 장소로 바꾸는 문제예요.', 'text:첫 화면이 아직 「안내 준비 중」이에요.'),
        bash(UP, '웹서버 web을 실행하고 준비될 때까지 기다려요.', wait=300),
        ('say', 'web 컨테이너가 준비됐어요. 이제 PC에서 요청을 보내 볼게요.', TERMINAL),
        bash(curl(), 'Docker가 고른 주소로 첫 화면을 요청해요.'),
        ('say', '안내 준비 중이 왔어요. www 폴더의 index.html 내용이에요.', TERMINAL),
        ('say', 'root /www가 요청 경로를 찾을 폴더예요. 경로 /는 그 폴더의 index.html이에요.', 'text:root /www;'),
        ('say', '편집기의 www/index.html이 바로 그 파일이에요.', 'code:안내 준비 중'),
        patch('www/index.html', OLD1, NEW1, 'www/index.html의 문구를 바꿔요.'),
        bash(curl(), '웹서버를 다시 시작하지 않고 같은 요청을 보내요.'),
        ('say', f'{NEW1}가 왔어요. 요청마다 파일을 새로 읽거든요.', TERMINAL),
        ('say', '조심하세요. 맨 위 index.html을 고치면 응답이 그대로예요. 웹서버는 www 폴더만 읽어요.', 'text:폴더 맨 위의 index.html(지난 회의 초안)')],
    review={'조심하세요. 맨 위 index.html을 고치면 응답이 그대로예요. 웹서버는 www 폴더만 읽어요.':
            '이름이 같은 파일이 두 개라 아무 index.html이나 고치기 쉬워요. root가 정한 폴더만 응답이 된다는 점을 짚어요.'},
    rejects=[([(NEW1, OLD1), (DRAFT1, NEW1)], '웹서버의 root 밖에 있는 초안 index.html을 고치면 응답은 바뀌지 않아요.')])

# ---------------------------------------------------------------- 2. 설정은 다시 읽어야 바뀌어요
SITE2 = '''server {
    listen 80;
    root /www/last-week;
}
'''
FIX2 = ('root /www/last-week;', 'root /www/this-week;')
PAGES2 = {'www/last-week/index.html': '지난주 안내: 2층 로비\n', 'www/this-week/index.html': '이번 주 안내: 3층 회의실\n'}
S2 = web_step(
    slug='reload-config', title='설정을 바꾼 뒤 nginx가 다시 읽게 하세요',
    objectives=['nginx는 시작할 때 읽은 설정으로 일해요. 설정을 바꾸면 검사한 뒤 다시 읽게 해야 해요.'],
    start=('새 파일로 시작해요. www 폴더에 last-week와 this-week 폴더가 있고, site.conf의 root는 last-week예요. '
           '이 문제의 컨테이너는 아직 없어요.'),
    intro=['이번 주부터는 this-week 폴더의 안내를 보여 줘야 해요. 페이지가 아니라 설정을 바꾸는 문제예요.'],
    know=('nginx는 설정 파일을 시작할 때 한 번 읽어요. `nginx -t`는 지금 파일의 문법을 검사만 하고, `nginx -s reload`는 실행 중인 nginx에게 설정을 다시 읽으라고 알려요. '
          '`docker compose exec web …`은 실행 중인 web 컨테이너 안에서 그 명령을 실행해요.'),
    files=files(SITE2, PAGES2), solution_files={'site.conf': SITE2.replace(*FIX2)}, setup=[UP], commands=[curl(), TEST, RELOAD, curl()],
    todo=[type_command(UP, '웹서버가 준비될 때까지 기다리세요.'),
          type_command(curl(), '지금 안내를 읽으세요.'),
          '편집기의 site.conf에서 root를 this-week 폴더로 바꾸세요.',
          type_command(curl(), '설정을 바꾼 직후의 안내를 읽으세요.'),
          type_command(TEST, '문법 검사 결과를 읽으세요.'),
          type_command(RELOAD, '실행 중인 nginx가 설정을 다시 읽게 하세요.'),
          type_command(curl(), '이번 응답을 읽으세요.')],
    checks=[running('web'), http('web', 80, '이번 주 안내: 3층 회의실')],
    success='지금 site.conf의 root가 this-week이고, reload 뒤의 요청이 이번 주 안내를 받았어요.',
    complexity=dict(prior='페이지 파일을 바꾸면 다음 요청에 바로 보였어요.',
                    new='설정은 nginx가 다시 읽어야 반영돼요.',
                    changed='site.conf의 root', evidence='reload 전후의 응답 본문', lines=1, services=0),
    narration=[
        ('say', '이번에는 페이지가 아니라 설정의 root를 바꿔요.', 'text:페이지가 아니라 설정을 바꾸는 문제예요.'),
        bash(UP, 'last-week 설정으로 web을 실행해요.', wait=300),
        ('say', 'web이 준비됐어요.', TERMINAL),
        bash(curl(), '지금 안내를 요청해요.'),
        ('say', '지난주 안내가 와요. root가 last-week 폴더거든요.', TERMINAL),
        ('say', 'site.conf의 이 줄이 응답할 폴더를 정해요.', 'code:root /www/last-week;'),
        patch('site.conf', *FIX2, 'root를 this-week 폴더로 바꿔요.'),
        bash(curl(), '파일을 저장한 직후 같은 요청을 보내요.'),
        ('say', '아직 지난주 안내예요. nginx는 시작할 때 읽은 설정을 그대로 써요.', TERMINAL),
        bash(TEST, '바꾼 설정의 문법을 먼저 검사해요.'),
        ('say', 'syntax is ok와 test is successful이 나왔어요.', TERMINAL),
        bash(RELOAD, '이제 nginx에게 설정을 다시 읽게 해요.'),
        ('say', 'signal process started는 신호를 보냈다는 뜻이에요.', TERMINAL),
        bash(curl(), '같은 요청을 다시 보내요.'),
        ('say', '이번 주 안내가 왔어요. 컨테이너를 다시 만들지 않았어요.', TERMINAL),
        ('say', '조심하세요. 파일만 저장하고 요청하면 옛 설정의 응답을 보고 고친 게 틀렸다고 오해하기 쉬워요.', 'text:nginx는 설정 파일을 시작할 때 한 번 읽어요.')],
    review={'조심하세요. 파일만 저장하고 요청하면 옛 설정의 응답을 보고 고친 게 틀렸다고 오해하기 쉬워요.':
            '앞 스텝에서는 페이지가 바로 바뀌어서 설정도 그럴 거라 예상하기 쉬워요. 실제로 저장 직후 요청이 옛 안내를 받은 결과와 연결해요.'},
    rejects=[([('root /www/this-week;', 'root /www/this-week/index.html;')], 'root는 폴더예요. 파일 경로를 적으면 /는 그 아래 index.html을 찾다가 404가 돼요.')])

# ---------------------------------------------------------------- 3. 틀린 설정은 검사가 잡아요
SITE3 = '''server {
    listen 80;
    root /www
}
'''
FIX3 = ('root /www\n', 'root /www;\n')
S3 = web_step(
    slug='config-test', title='nginx가 시작하지 못하는 설정을 찾아 고치세요',
    objectives=['설정 문법이 틀리면 nginx는 시작하지 못해요. 검사와 로그가 틀린 줄을 알려 줘요.'],
    start=('새 파일로 시작해요. www/index.html은 「1층 안내 데스크」예요. 누군가 site.conf를 고치다 한 곳을 틀렸어요. '
           '이 문제의 컨테이너는 아직 없어요.'),
    intro=['이번에는 웹서버가 아예 준비되지 않아요. 원인은 site.conf 안에 있어요.'],
    know=('nginx 설정의 지시어 한 줄은 세미콜론(;)으로 끝나요. 실행이 실패하면 `docker compose logs`로 컨테이너가 남긴 오류를 읽을 수 있어요. '
          '오류 줄의 `site.conf:4`는 site.conf의 4번째 줄에서 문제를 발견했다는 뜻이에요.'),
    files=files(SITE3, {'www/index.html': '1층 안내 데스크\n'}), solution_files={'site.conf': SITE3.replace(*FIX3)},
    commands=[UP, TEST, curl()],
    todo=[type_command(UP, '어떤 결과가 나오는지 읽으세요.'),
          type_command(WEB_LOGS, 'nginx가 남긴 오류 줄을 읽으세요.'),
          '편집기의 site.conf에서 오류가 가리키는 지시어를 고치세요.',
          type_command(UP, '이번에는 준비되는지 읽으세요.'),
          type_command(TEST, '문법 검사 결과를 읽으세요.'),
          type_command(curl(), '안내 문구를 읽으세요.')],
    checks=[running('web'), http('web', 80, '1층 안내 데스크')],
    success='지금 site.conf의 문법이 맞고, web이 실행 중이며, 요청이 안내 문구를 받았어요.',
    complexity=dict(prior='nginx -t로 설정을 검사하고 reload했어요.',
                    new='문법이 틀린 설정으로는 nginx가 시작하지 못해요.',
                    changed='site.conf의 root 줄 끝', evidence='up의 실패, 로그의 emerg 줄, 고친 뒤의 응답', lines=1, services=0),
    narration=[
        ('say', '웹서버가 아예 준비되지 않는 문제예요. 먼저 실행해 볼게요.', 'text:이번에는 웹서버가 아예 준비되지 않아요.'),
        bash(UP, '이 설정 그대로 web을 실행해 볼게요.', fails=True, wait=300),
        ('say', 'web이 준비되지 못하고 실패했어요. 이유는 로그에 있어요.', TERMINAL),
        bash(WEB_LOGS, 'web이 남긴 마지막 로그를 읽어요.', fails=False),
        ('say', 'emerg 줄이 site.conf 4번째 줄에서 문제를 찾았다고 해요.', TERMINAL),
        ('say', '바로 앞 줄 root /www 끝에 세미콜론이 없어요.', 'code:root /www'),
        patch('site.conf', *FIX3, '지시어 끝에 세미콜론을 붙여요.'),
        bash(UP, '고친 파일로 다시 실행해요.', wait=300),
        ('say', '이번에는 web이 준비됐어요.', TERMINAL),
        bash(TEST, '지금 설정을 검사해요.'),
        ('say', 'test is successful이에요.', TERMINAL),
        bash(curl(), '안내를 요청해요.'),
        ('say', '1층 안내 데스크가 왔어요.', TERMINAL),
        ('say', '조심하세요. 오류가 가리킨 4번째 줄만 보면 닫는 괄호를 지우기 쉬워요. 빠진 것은 바로 앞 줄 끝의 세미콜론이에요.', 'text:세미콜론(;)으로 끝나요.')],
    review={'조심하세요. 오류가 가리킨 4번째 줄만 보면 닫는 괄호를 지우기 쉬워요. 빠진 것은 바로 앞 줄 끝의 세미콜론이에요.':
            'nginx는 세미콜론이 없으면 다음 줄의 }를 만나서야 오류를 알려요. 표시된 줄과 실제 원인이 한 줄 어긋난다는 실제 실수를 짚어요.'})

# ---------------------------------------------------------------- 4. 경로가 파일이 되는 규칙
SITE4 = '''server {
    listen 80;
    root /www;
    try_files $uri $uri/ =404;
}
'''
FIX4 = ('try_files $uri $uri/ =404;', 'try_files $uri $uri/ $uri.html =404;')
PAGES4 = {'www/index.html': '안내 사이트\n', 'www/guide.html': '길 안내: 엘리베이터 옆 계단으로 오세요\n'}
GUIDE, MISSING = curl('/guide', head=True), curl('/nope', head=True)
S4 = web_step(
    slug='path-status', title='/guide 경로가 길 안내 파일을 받게 하세요',
    objectives=['웹서버는 요청 경로를 규칙에 따라 파일로 바꿔 찾아요. 찾지 못하면 404를 보내요.'],
    start=('새 파일로 시작해요. www 폴더에 index.html과 guide.html이 있어요. '
           '이 문제의 컨테이너는 아직 없어요.'),
    intro=['안내문에 적힌 주소는 /guide예요. 그런데 파일 이름은 guide.html이에요.'],
    know=('`try_files $uri $uri/ =404;`는 요청 경로 그대로의 파일 → 같은 이름의 폴더 → 둘 다 없으면 404 순서로 찾아요. '
          '`$uri`는 요청 경로(/guide)예요. 이 목록에 `$uri.html`을 더하면 /guide.html도 찾아봐요. '
          '`curl -sSi`의 i는 첫 줄의 상태 코드와 헤더도 보여 줘요.'),
    files=files(SITE4, PAGES4), solution_files={'site.conf': SITE4.replace(*FIX4)},
    setup=[UP], commands=[TEST, RELOAD, GUIDE, MISSING],
    todo=[type_command(UP, '웹서버가 준비될 때까지 기다리세요.'),
          type_command(GUIDE, '첫 줄의 상태 코드를 읽으세요.'),
          '편집기의 site.conf에서 try_files가 `$uri.html`도 찾아보게 고치세요.',
          type_command(TEST, '문법 검사 결과를 읽으세요.'),
          type_command(RELOAD, '설정을 다시 읽게 하세요.'),
          type_command(GUIDE, '상태 코드와 본문을 읽으세요.'),
          type_command(MISSING, '정말 없는 경로의 상태 코드를 읽으세요.')],
    checks=[running('web'), logs('web', line(path='/guide'), line(path='/nope', status=404))],
    success='지금 site.conf로 /guide는 200과 길 안내를, 없는 /nope은 404를 받았어요.',
    complexity=dict(prior='root 폴더의 파일이 응답이 되는 것을 봤어요.',
                    new='요청 경로를 파일로 바꾸는 규칙(try_files)과 404의 의미',
                    changed='try_files의 찾을 목록', evidence='경로별 상태 코드와 nginx 기록', lines=1, services=0),
    narration=[
        ('say', '주소는 /guide인데 파일 이름은 guide.html인 문제예요.', 'text:안내문에 적힌 주소는 /guide예요.'),
        bash(UP, 'web을 실행하고 준비를 기다려요.', wait=300),
        ('say', 'web이 준비됐어요.', TERMINAL),
        bash(GUIDE, '/guide를 요청하고 상태 코드를 봐요.'),
        ('say', '첫 줄이 404 Not Found예요. 서버는 받았지만 파일을 못 찾았어요.', TERMINAL),
        ('say', '지금 규칙은 /guide 파일과 /guide 폴더만 찾아요.', 'code:try_files $uri $uri/ =404;'),
        patch('site.conf', *FIX4, '찾을 목록에 $uri.html을 더해요.'),
        bash(TEST, '바꾼 설정을 검사해요.'),
        ('say', '문법이 맞아요.', TERMINAL),
        bash(RELOAD, '설정을 다시 읽게 해요.'),
        ('say', '신호를 보냈어요.', TERMINAL),
        bash(GUIDE, '/guide를 다시 요청해요.'),
        ('say', '200 OK와 길 안내 본문이 왔어요. /guide.html을 찾았어요.', TERMINAL),
        bash(MISSING, '정말 없는 /nope도 요청해요.'),
        ('say', '여전히 404예요. 세 후보가 모두 없으면 404를 보내요.', TERMINAL),
        ('say', '조심하세요. 마지막을 =404 대신 /guide.html로 두면 모든 오타 주소가 길 안내를 받아요.', 'text:둘 다 없으면 404 순서로 찾아요.')],
    review={'조심하세요. 마지막을 =404 대신 /guide.html로 두면 모든 오타 주소가 길 안내를 받아요.':
            '404를 없애려고 마지막 후보를 페이지로 바꾸기 쉬워요. 채점이 /nope의 404를 함께 보는 이유와 연결해요.'},
    rejects=[([('$uri.html =404;', '/guide.html;')], '없는 경로까지 길 안내가 200으로 응답하면 404가 사라져요.')],
    accepts=[([('try_files $uri $uri/ $uri.html =404;', 'try_files $uri $uri.html $uri/ =404;')], '후보 순서를 바꿔도 이 폴더에서는 같은 파일을 찾아요.')])

# ---------------------------------------------------------------- 5. 포트로 사이트 나누기
SITE5 = '''server {
    listen 80;
    root /www/hall1;
}
server {
    listen 80;
    root /www/hall2;
}
'''
FIX5 = ('listen 80;\n    root /www/hall2;', 'listen 81;\n    root /www/hall2;')
PAGES5 = {'www/hall1/index.html': '1관 안내\n', 'www/hall2/index.html': '2관 안내\n'}
P80, P81 = curl(), curl(port=81)
S5 = web_step(
    slug='two-ports', title='2관 안내 사이트를 81번 포트로 여세요',
    objectives=['한 웹서버가 여러 사이트를 맡을 수 있어요. 받는 포트가 다르면 사이트를 포트로 골라요.'],
    start=('새 파일로 시작해요. compose.yaml은 web의 80과 81 두 포트를 각각 127.0.0.1의 빈 포트에 연결해 둬요. '
           'www 폴더에 hall1과 hall2 사이트가 있어요. 이 문제의 컨테이너는 아직 없어요.'),
    intro=['같은 웹서버에 2관 안내 사이트를 더했어요. 2관은 81번 포트로 받아야 해요.'],
    know=('server 블록 하나가 사이트 하나예요. `listen`은 그 사이트가 요청을 받을 컨테이너 안의 포트예요. '
          '`docker compose port web 81`은 컨테이너의 81번이 연결된 PC 쪽 주소를 알려 줘요.'),
    files=files(SITE5, PAGES5, ports=('80', '81')), solution_files={'site.conf': SITE5.replace(*FIX5)},
    setup=[UP], commands=[TEST, RELOAD, P80, P81],
    todo=[type_command(UP, '웹서버가 준비될 때까지 기다리세요.'),
          type_command(P80, '80번 포트의 안내를 읽으세요.'),
          type_command(P81, '81번 포트의 결과를 읽으세요.'),
          '편집기의 site.conf에서 2관 사이트가 81번 포트로 받게 고치세요.',
          type_command(TEST, '문법 검사 결과를 읽으세요.'),
          type_command(RELOAD, '설정을 다시 읽게 하세요.'),
          type_command(P80, '80번 포트의 안내가 그대로인지 읽으세요.'),
          type_command(P81, '81번 포트의 안내를 읽으세요.')],
    checks=[running('web'), http('web', 80, '1관 안내'), http('web', 81, '2관 안내')],
    success='지금 site.conf로 80번은 1관, 81번은 2관 안내를 보내요.',
    complexity=dict(prior='server 블록 하나로 파일을 제공했어요.',
                    new='받는 포트가 다른 server 블록으로 사이트를 나눠요.',
                    changed='2관 server의 listen 포트', evidence='두 포트의 실제 응답', lines=1, services=0),
    narration=[
        ('say', '한 웹서버에 사이트 두 개를 두고 포트로 나누는 문제예요.', 'text:2관은 81번 포트로 받아야 해요.'),
        bash(UP, '두 포트를 연결한 web을 실행해요.', wait=300),
        ('say', 'web이 준비됐어요.', TERMINAL),
        bash(P80, '80번 포트로 요청해요.'),
        ('say', '1관 안내예요.', TERMINAL),
        bash(P81, '81번 포트로도 요청해요.', fails=True),
        ('say', 'curl 오류예요. 81번에서 받는 nginx 사이트가 없어 응답이 오지 않았어요.', TERMINAL),
        ('say', '2관 사이트도 80번을 받고 있어요.', 'code:listen 80;#2'),
        patch('site.conf', *FIX5, '2관 사이트의 listen을 81로 바꿔요.'),
        bash(TEST, '설정을 검사해요.'),
        ('say', '문법이 맞아요.', TERMINAL),
        bash(RELOAD, 'nginx가 새 설정을 읽게 해요.'),
        ('say', '신호를 보냈어요.', TERMINAL),
        bash(P80, '80번을 다시 요청해요.'),
        ('say', '그대로 1관 안내예요.', TERMINAL),
        bash(P81, '81번을 요청해요.'),
        ('say', '2관 안내가 왔어요. 같은 웹서버가 받은 포트로 사이트를 골랐어요.', TERMINAL),
        ('say', '조심하세요. listen을 8081처럼 아무 포트로 바꾸면 안 돼요. compose.yaml이 PC에 연결한 포트는 80과 81뿐이에요.', 'text:web의 80과 81 두 포트')],
    review={'조심하세요. listen을 8081처럼 아무 포트로 바꾸면 안 돼요. compose.yaml이 PC에 연결한 포트는 80과 81뿐이에요.':
            '앞 수업에서 배운 공개 포트와 nginx가 받는 포트가 맞아야 해요. 포트만 다르게 하면 된다고 오해하기 쉬워요.'},
    rejects=[([('listen 81;', 'listen 8081;')], 'PC에 연결되지 않은 포트에서 받으면 81번 요청이 연결되지 않아요.'),
             ([('root /www/hall1;', 'root /www/hall2;'), ('listen 81;\n    root /www/hall2;', 'listen 81;\n    root /www/hall1;')], '사이트 폴더를 서로 바꾸면 포트별 안내가 뒤바뀌어요.')])

# ---------------------------------------------------------------- 6. 최종 도전
SITE6 = '''server {
    listen 80;
    root /www/hall1;
    try_files $uri $uri/ =404;
}
server {
    listen 80;
    root /www/hall2;
    try_files $uri $uri/ =404;
}
'''
FIX6A = ('listen 80;\n    root /www/hall2;', 'listen 81;\n    root /www/hall2;')
FIX6B = ('root /www/hall2;\n    try_files $uri $uri/ =404;', 'root /www/hall2;\n    try_files $uri $uri/ $uri.html =404;')
PAGES6 = {'www/hall1/index.html': '1관 안내\n', 'www/hall2/index.html': '2관 안내\n', 'www/hall2/map.html': '2관 지도: 입구는 동쪽이에요\n'}
MAP81 = curl('/map', port=81, head=True)
SOLUTION6 = SITE6.replace(*FIX6A).replace(*FIX6B)
S6 = web_step(
    slug='final-two-sites', title='두 관 안내 사이트를 각자의 포트와 주소로 완성하세요',
    objectives=['포트로 사이트를 고르고, 고른 사이트 안에서 경로를 파일로 찾는 두 단계를 함께 맞춰요.'],
    start=('새 파일로 시작해요. web은 80과 81 두 포트를 PC의 빈 포트에 연결해요. hall2 폴더에는 map.html도 있어요. '
           '이 문제의 컨테이너는 아직 없어요.'),
    intro=['80번은 1관, 81번은 2관 안내를 보내야 해요. 2관에서는 /map 주소로 지도를 보여 줘야 해요.'],
    know='두 문제가 섞여 있어요. 포트로 사이트를 고르는 listen과, 고른 사이트 안에서 경로를 파일로 찾는 try_files를 각각 확인하세요.',
    files=files(SITE6, PAGES6, ports=('80', '81')), solution_files={'site.conf': SOLUTION6},
    setup=[UP], commands=[TEST, RELOAD, P80, P81, MAP81],
    todo=[type_command(UP, '웹서버가 준비될 때까지 기다리세요.'),
          type_command(P81, '81번 포트의 결과를 읽으세요.'),
          '편집기의 site.conf에서 2관 사이트가 81번 포트로 받게 고치세요.',
          '같은 2관 사이트의 try_files가 /map 주소로 map.html을 찾게 고치세요.',
          type_command(TEST, '문법 검사 결과를 읽으세요.'),
          type_command(RELOAD, '설정을 다시 읽게 하세요.'),
          type_command(P80, '1관 안내를 읽으세요.'),
          type_command(P81, '2관 안내를 읽으세요.'),
          type_command(MAP81, '2관 지도의 상태 코드와 본문을 읽으세요.')],
    checks=[running('web'), http('web', 80, '1관 안내'), http('web', 81, '2관 안내'),
            logs('web', line(port=81, path='/map'))],
    success='지금 site.conf로 80번은 1관, 81번은 2관 안내를 보내고, 81번의 /map은 200과 지도를 보내요.',
    complexity=dict(prior='포트로 사이트를 나누고 try_files로 경로를 파일로 찾았어요.',
                    new='포트 선택과 경로 찾기를 한 설정에서 함께 맞춰요.',
                    changed='2관 server의 listen과 try_files', evidence='두 포트의 응답과 /map의 nginx 기록', lines=2, services=0),
    narration=[
        ('say', '포트와 경로, 두 규칙을 함께 맞추는 마지막 문제예요.', 'text:2관에서는 /map 주소로 지도를 보여 줘야 해요.'),
        bash(UP, '마지막 문제의 web을 실행해요.', wait=300),
        ('say', 'web이 준비됐어요.', TERMINAL),
        bash(P81, '81번 포트로 요청해요.', fails=True),
        ('say', '81번은 응답 없이 끊겨요. 2관도 80번을 받고 있어요.', TERMINAL),
        patch('site.conf', *FIX6A, '2관 사이트의 listen을 81로 바꿔요.'),
        ('say', '2관의 try_files는 아직 $uri.html을 찾지 않아요.', 'code:try_files $uri $uri/ =404;#2'),
        patch('site.conf', *FIX6B, '2관에서도 $uri.html을 찾게 해요.'),
        bash(TEST, '설정을 검사해요.'),
        ('say', '문법이 맞아요.', TERMINAL),
        bash(RELOAD, '바꾼 설정을 반영해요.'),
        ('say', '신호를 보냈어요.', TERMINAL),
        bash(P80, '80번을 요청해요.'),
        ('say', '1관 안내예요.', TERMINAL),
        bash(P81, '81번을 요청해요.'),
        ('say', '2관 안내예요.', TERMINAL),
        bash(MAP81, '81번의 /map을 요청해요.'),
        ('say', '200 OK와 2관 지도가 왔어요. 포트로 사이트를, 경로로 파일을 골랐어요.', TERMINAL)],
    review={},
    rejects=[([FIX6B[::-1]], '2관의 try_files를 그대로 두면 /map은 404예요.'),
             ([('root /www/hall1;\n    try_files $uri $uri/ =404;', 'root /www/hall1;\n    try_files $uri $uri/ $uri.html =404;'),
               ('root /www/hall2;\n    try_files $uri $uri/ $uri.html =404;', 'root /www/hall2;\n    try_files $uri $uri/ =404;')],
              '1관 사이트를 고치면 81번의 /map은 여전히 404예요.')])

LESSON = lesson(key='web-static-sites', folder='web_static_sites', pilot='웹',
    title='웹서버 · 파일 하나가 응답이 되기까지',
    objectives=['웹서버가 요청 경로를 파일로 바꿔 응답하는 과정을 실제 요청으로 확인해요.',
                '설정을 검사하고 다시 읽게 해서 반영해요.', '받는 포트로 한 웹서버의 사이트 두 개를 나눠요.'],
    units=[unit('파일과 응답', '파일·설정이 응답이 되는 순간을 구별해요.',
                'nginx 컨테이너 web 하나가 www 폴더의 파일을 PC의 빈 포트로 보내요. 문제마다 새 파일로 시작하고, 터미널에서 curl로 요청해 결과를 읽어요.', [S1, S2, S3]),
           unit('경로와 포트', '경로는 파일을, 포트는 사이트를 골라요.',
                '같은 web이 경로로 파일을 찾고, 받는 포트로 사이트를 골라요. 설정 한 줄을 바꾼 뒤 검사·반영하고 같은 요청으로 비교해요.', [S4, S5, S6])],
    final_slug='final-two-sites',
    description='nginx 컨테이너 하나가 파일을 응답으로 보내는 과정을, 설정 한 줄씩 바꿔 실제 요청으로 확인해요.',
    prerequisites=['HTTP 요청·응답과 상태 코드를 알아요.', 'Docker Compose로 컨테이너를 실행하고 127.0.0.1의 공개 포트로 접속해 봤어요.', 'Docker Desktop을 실행할 수 있어요.'],
    brief=('웹서버가 요청 경로를 파일로 바꿔 응답하는 과정을 실제 요청으로 확인해요.', '마지막 도전에서 포트와 경로 규칙을 함께 맞추세요.',
           ['파일과 응답', '경로와 포트'], '실제 Docker Desktop과 nginx 1.28을 사용해요. 명령은 터미널에서 직접 입력해요. 호스트 포트는 127.0.0.1의 빈 포트만 자동 배정해요.',
           '파일을 고쳤을 때와 설정을 고쳤을 때, 웹서버의 응답은 언제 바뀔까요?'))
LESSON['revision'] = 1
