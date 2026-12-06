"""이름으로 나누기 · 같은 IP·같은 포트에서 다른 앱 (issue #29 W6·W7·W8·W9).

Two nip.io names point at the same loopback IP. The learner sends both to the same published port
and sees that only the HTTP Host decides the site: server_name picks a block, an unknown name lands on
the port's default server, and each named block proxies to its own app. The last unit breaks one
thing at a time (a name, an app port, a missing folder, a stopped app) and tells the failures apart.

Grading never depends on public DNS: the requests carry the name in the Host header, as a browser
does after DNS answered. The narration shows a real DNS failure (a mistyped domain) only as an
observation that fails before reaching nginx.
"""
from web_common import (RELOAD, TERMINAL, TEST, UP, WEB_LOGS, bash, curl, files, http, lesson, line, logs, patch,
                        running, type_command, unit, web_step)
from compose_terminal import file_text

N1, N2, N3 = 'app1-127-0-0-1.nip.io', 'app2-127-0-0-1.nip.io', 'shop-127-0-0-1.nip.io'
APP1, APP2 = '앱1: 주문 목록 3건', '앱2: 예약 목록 2건'
UNKNOWN = '등록되지 않은 이름이에요'
PAGES = {'www/one/index.html': '안내1: 주문 창구\n', 'www/two/index.html': '안내2: 예약 창구\n', 'www/unknown/index.html': UNKNOWN + '\n'}
APPS = {'app1/index.html': APP1 + '\n', 'app2/index.html': APP2 + '\n'}


def ask(host, head=False):
    return curl(host=host, head=head)


def app_logs(app):
    return f'docker compose logs --no-log-prefix --tail 3 {app}'


NIPIO = ('nip.io는 이름 안에 적힌 IP를 돌려주는 공개 DNS예요. app1-127-0-0-1.nip.io와 app2-127-0-0-1.nip.io는 둘 다 127.0.0.1이에요. '
         '브라우저는 DNS로 IP를 찾아 접속한 뒤, 요청의 Host 헤더에 이름을 그대로 담아 보내요. '
         '이 실습의 curl은 `-H "Host: 이름"`으로 그 Host만 직접 담아요. 그래서 인터넷 DNS가 없어도 결과가 같아요. '
         '인터넷이 되면 `nslookup app1-127-0-0-1.nip.io`로 실제 해석을 볼 수 있어요(선택, 채점하지 않아요). '
         '일부 공유기·DNS는 공개 이름이 127.0.0.1로 풀리는 것을 막아요. 그 보안 설정은 끄지 않아요.')

# ---------------------------------------------------------------- 1. 같은 IP·같은 포트, 두 이름
SITE1 = '''server {
    listen 80;
    root /www/one;
}
server {
    listen 80;
    server_name app2.example;
    root /www/two;
}
'''
FIX1 = ('server_name app2.example;', f'server_name {N2};')
S1 = web_step(
    slug='second-name', title='app2 이름으로 온 요청이 안내2를 받게 하세요',
    objectives=['DNS는 이름을 IP로 바꿀 뿐이에요. 같은 IP·같은 포트로 온 요청은 nginx가 Host를 server_name과 비교해 사이트를 골라요.'],
    start=('새 파일로 시작해요. web은 80번을 PC의 빈 포트에 연결하고, www에 안내1(one)과 안내2(two)가 있어요. '
           '두 번째 사이트는 예전 이름 app2.example로 만들어 둔 설정이에요. 이 문제의 컨테이너는 아직 없어요.'),
    intro=[f'주문 창구는 {N1}, 예약 창구는 {N2} 이름으로 열 거예요. 두 이름은 같은 IP·같은 포트로 와요.'],
    know=NIPIO + ' `server_name`은 이 사이트가 맡을 Host 이름이에요. 맞는 이름이 없으면 그 포트의 첫 사이트(기본 서버)가 받아요.',
    files=files(SITE1, {k: v for k, v in PAGES.items() if 'unknown' not in k}), solution_files={'site.conf': SITE1.replace(*FIX1)},
    setup=[UP], commands=[TEST, RELOAD, ask(N1), ask(N2), WEB_LOGS],
    todo=[type_command(UP, '웹서버가 준비될 때까지 기다리세요.'),
          type_command(ask(N1), 'app1 이름으로 받은 안내를 읽으세요.'),
          type_command(ask(N2), 'app2 이름으로 받은 안내를 읽으세요.'),
          type_command(WEB_LOGS, '두 요청의 host=와 server= 값을 비교하세요.'),
          f'편집기의 site.conf에서 두 번째 사이트의 server_name을 `{N2}`로 바꾸세요.',
          type_command(TEST, '문법 검사 결과를 읽으세요.'),
          type_command(RELOAD, '설정을 다시 읽게 하세요.'),
          type_command(ask(N1), 'app1 이름의 안내를 읽으세요.'),
          type_command(ask(N2), 'app2 이름의 안내를 읽으세요.'),
          type_command(WEB_LOGS, '이번 두 요청의 server= 값을 읽으세요.')],
    checks=[running('web'), logs('web', line(host=N1), line(host=N2, server=N2))],
    success='지금 site.conf로 같은 IP·같은 포트에 온 app2 이름은 두 번째 사이트가, app1 이름은 첫 사이트가 받았어요.',
    complexity=dict(prior='DNS가 이름을 IP로 바꾸는 것을 배웠어요. 포트로 사이트를 나눴어요.',
                    new='같은 IP·포트에서 Host와 server_name으로 사이트를 골라요.',
                    changed='두 번째 사이트의 server_name', evidence='이름별 응답과 nginx 기록의 server 값', lines=1, services=0),
    narration=[
        ('say', '같은 IP·같은 포트로 온 두 이름을 서로 다른 사이트로 나누는 문제예요.', 'text:두 이름은 같은 IP·같은 포트로 와요.'),
        bash(UP, '안내 사이트 두 개를 가진 web을 실행해요.', wait=300),
        ('say', 'web이 준비됐어요.', TERMINAL),
        bash(ask(N1), 'Host에 app1 이름을 담아 요청해요.'),
        ('say', '안내1이 왔어요.', TERMINAL),
        bash(ask(N2), '같은 주소에 Host만 app2 이름으로 바꿔요.'),
        ('say', 'app2 이름인데도 안내1이 왔어요.', TERMINAL),
        bash(WEB_LOGS, '두 요청의 web 기록을 읽어요.'),
        ('say', '두 줄 모두 server= 뒤가 비어 있어요. 이름 없는 첫 사이트가 둘 다 받았어요.', TERMINAL),
        ('say', '두 번째 사이트는 app2.example만 맡아요. 지금 Host와 맞지 않아요.', 'code:server_name app2.example;'),
        patch('site.conf', *FIX1, 'server_name을 app2 이름으로 바꿔요.'),
        bash(TEST, '설정을 검사해요.'),
        ('say', '문법이 맞아요.', TERMINAL),
        bash(RELOAD, '새 이름 설정을 반영해요.'),
        ('say', '신호를 보냈어요.', TERMINAL),
        bash(ask(N1), 'app1 이름으로 다시 요청해요.'),
        ('say', '그대로 안내1이에요.', TERMINAL),
        bash(ask(N2), 'app2 이름으로 다시 요청해요.'),
        ('say', '안내2가 왔어요. IP도 포트도 같은데 이름이 사이트를 골랐어요.', TERMINAL),
        bash(WEB_LOGS, '이번 기록을 읽어요.'),
        ('say', f'마지막 줄의 server={N2}가 고른 사이트예요.', TERMINAL),
        ('say', '조심하세요. server_name에 http://나 :80을 붙이면 Host와 맞지 않아요. 이름만 적어요.', 'text:`server_name`은 이 사이트가 맡을 Host 이름이에요.')],
    review={'조심하세요. server_name에 http://나 :80을 붙이면 Host와 맞지 않아요. 이름만 적어요.':
            '주소 전체를 복사해 넣는 실수가 흔해요. 채점이 거절하는 두 오답과 같아요.'},
    rejects=[([(f'server_name {N2};', f'server_name http://{N2};')], '주소 형식을 적으면 Host 이름과 맞지 않아 첫 사이트가 받아요.'),
             ([(f'server_name {N2};', f'server_name {N2}:80;')], '포트는 listen이 정해요. 이름에 붙이면 Host와 맞지 않아요.')],
    accepts=[([(f'server_name {N2};', f'server_name {N2} app2.example;')], '이름을 여러 개 적으면 그중 하나만 맞아도 그 사이트가 받아요.')])

# ---------------------------------------------------------------- 2. 기본 서버
SITE2 = f'''server {{
    listen 80;
    server_name {N1};
    root /www/one;
}}
server {{
    listen 80;
    server_name {N2};
    root /www/two;
}}
server {{
    listen 80;
    root /www/unknown;
}}
'''
FIX2 = ('listen 80;\n    root /www/unknown;', 'listen 80 default_server;\n    root /www/unknown;')
SOLUTION2 = SITE2.replace(*FIX2)
S2 = web_step(
    slug='default-server', title='등록하지 않은 이름은 안내 페이지를 받게 하세요',
    objectives=['맞는 server_name이 없는 요청은 그 포트의 기본 서버가 받아요. 기본 서버는 default_server로 정해요.'],
    start=('새 파일로 시작해요. 앞 문제처럼 app1·app2 이름의 사이트가 있고, 맨 아래에 「등록되지 않은 이름」 안내 사이트(unknown)를 더했어요. '
           '이 문제의 컨테이너는 아직 없어요.'),
    intro=[f'누군가 {N3} 같은 이름으로 접속하면 주문 창구가 아니라 안내 페이지를 보여 줘야 해요.'],
    know=('nginx는 받은 포트의 사이트 중 Host와 맞는 server_name을 찾아요. 맞는 것이 없으면 그 포트의 기본 서버가 받아요. '
          '따로 정하지 않으면 파일에서 처음 나온 사이트가 기본 서버예요. `listen 80 default_server;`는 이 사이트를 80번의 기본 서버로 정해요. '
          '채점은 Host가 127.0.0.1인 요청도 보내요. 그것도 등록되지 않은 이름이에요.'),
    files=files(SITE2, PAGES), solution_files={'site.conf': SOLUTION2},
    setup=[UP], commands=[TEST, RELOAD, ask(N3), ask(N1), WEB_LOGS],
    todo=[type_command(UP, '웹서버가 준비될 때까지 기다리세요.'),
          type_command(ask(N3), '등록하지 않은 이름으로 받은 안내를 읽으세요.'),
          '편집기의 site.conf에서 맨 아래 unknown 사이트를 80번의 기본 서버로 정하세요.',
          type_command(TEST, '문법 검사 결과를 읽으세요.'),
          type_command(RELOAD, '설정을 다시 읽게 하세요.'),
          type_command(ask(N3), '등록하지 않은 이름의 응답을 읽으세요.'),
          type_command(ask(N1), 'app1 이름은 그대로인지 읽으세요.'),
          type_command(WEB_LOGS, '세 줄의 server= 값을 비교하세요.')],
    checks=[running('web'), http('web', 80, UNKNOWN), logs('web', f'host={N3} server=', line(host=N1, server=N1))],
    success='지금 site.conf로 등록하지 않은 이름은 unknown 사이트가, app1 이름은 app1 사이트가 받았어요.',
    complexity=dict(prior='server_name으로 같은 포트의 사이트를 나눴어요.',
                    new='맞는 이름이 없을 때 받는 기본 서버(default_server)',
                    changed='unknown 사이트의 listen', evidence='등록하지 않은 이름의 응답과 nginx 기록', lines=1, services=0),
    narration=[
        ('say', '등록하지 않은 이름이 어느 사이트로 가는지 정하는 문제예요.', 'text:주문 창구가 아니라 안내 페이지를 보여 줘야 해요.'),
        bash(UP, '사이트 세 개를 가진 web을 실행해요.', wait=300),
        ('say', 'web이 준비됐어요.', TERMINAL),
        bash(ask(N3), 'shop 이름으로 요청해요.'),
        ('say', '안내1 주문 창구가 왔어요. 맞는 이름이 없어서 첫 사이트가 받았어요.', TERMINAL),
        ('say', 'unknown 사이트는 맨 아래라 기본 서버가 아니에요.', 'code:root /www/unknown;'),
        patch('site.conf', *FIX2, 'unknown 사이트의 listen에 default_server를 붙여요.'),
        bash(TEST, '설정을 검사해요.'),
        ('say', '문법이 맞아요.', TERMINAL),
        bash(RELOAD, '기본 서버 설정을 반영해요.'),
        ('say', '신호를 보냈어요.', TERMINAL),
        bash(ask(N3), 'shop 이름으로 다시 요청해요.'),
        ('say', f'「{UNKNOWN}」가 왔어요.', TERMINAL),
        bash(ask(N1), 'app1 이름도 요청해요.'),
        ('say', '그대로 안내1이에요. 이름이 맞으면 기본 서버와 상관없어요.', TERMINAL),
        bash(WEB_LOGS, 'web 기록에서 shop 줄을 찾아요.'),
        ('say', 'shop 줄은 server=가 비어 있어요. 이름 없는 기본 서버가 받았어요.', TERMINAL),
        ('say', '조심하세요. server_name _는 「모든 이름」이라는 뜻이 아니에요. 기본 서버는 default_server가 정해요.', 'text:`listen 80 default_server;`는 이 사이트를 80번의 기본 서버로 정해요.')],
    review={'조심하세요. server_name _는 「모든 이름」이라는 뜻이 아니에요. 기본 서버는 default_server가 정해요.':
            '예제 설정에서 자주 보는 _를 모든 이름으로 오해하기 쉬워요. nginx 문서도 _가 그냥 맞지 않는 이름이라고 해요. 채점이 거절하는 오답과 같아요.'},
    rejects=[([('listen 80 default_server;\n    root /www/unknown;', 'listen 80;\n    server_name _;\n    root /www/unknown;')], 'server_name _만 적으면 등록하지 않은 이름은 여전히 첫 사이트가 받아요.'),
             ([('listen 80 default_server;\n    root /www/unknown;', 'listen 80;\n    root /www/unknown;'),
               (f'listen 80;\n    server_name {N1};', f'listen 80 default_server;\n    server_name {N1};')], 'app1 사이트를 기본 서버로 정하면 모르는 이름이 주문 창구를 받아요.')],
    accepts=[([('listen 80 default_server;\n    root /www/unknown;', 'listen 80 default_server;\n    server_name _;\n    root /www/unknown;')], 'default_server가 있으면 server_name _를 함께 적어도 같아요.')])

# ---------------------------------------------------------------- 3·4. 이름별로 앱에 보내기
def proxy_site(one='root /www/one;', two='root /www/two;', name2=N2, unknown='/www/unknown'):
    return f'''server {{
    listen 80;
    server_name {N1};
    location / {{
        {one}
    }}
}}
server {{
    listen 80;
    server_name {name2};
    location / {{
        {two}
    }}
}}
server {{
    listen 80 default_server;
    root {unknown};
}}
'''


P1, P2 = 'proxy_pass http://app1:8080;', 'proxy_pass http://app2:8080;'
SITE3 = proxy_site()
FIX3 = ('root /www/one;', P1)
SOLUTION3 = SITE3.replace(*FIX3)
BOTH = {**PAGES, **APPS}
S3 = web_step(
    slug='name-proxy-app1', title='app1 이름으로 온 요청을 주문 앱에 보내세요',
    objectives=['server_name으로 고른 사이트 안에서 proxy_pass가 그 이름의 앱을 정해요.'],
    start=('새 파일로 시작해요. 이름별 사이트와 기본 서버는 앞 문제의 정답과 같고, 각 사이트의 내용이 location 안에 있어요. '
           '뒤에는 주문 앱 app1과 예약 앱 app2가 컨테이너 안의 8080번에서 기다려요. 이 문제의 컨테이너는 아직 없어요.'),
    intro=['지금 두 이름은 정적 안내 파일만 받아요. 이제 이름마다 실제 앱의 응답을 받게 해요. 먼저 app1 이름만 바꿔요.'],
    know='리버스 프록시 수업의 proxy_pass를 이름별 사이트 안에 쓰는 거예요. app2 이름의 사이트는 이번에는 그대로 둬요.',
    files=files(SITE3, BOTH, apps=('app1', 'app2')), solution_files={'site.conf': SOLUTION3},
    setup=[UP], commands=[TEST, RELOAD, ask(N1), ask(N2), app_logs('app1')],
    todo=[type_command(UP, '세 서비스가 준비될 때까지 기다리세요.'),
          type_command(ask(N1), 'app1 이름으로 받은 응답을 읽으세요.'),
          '편집기의 site.conf에서 app1 이름 사이트의 root 줄을 app1:8080으로 보내는 proxy_pass 줄로 바꾸세요.',
          type_command(TEST, '문법 검사 결과를 읽으세요.'),
          type_command(RELOAD, '설정을 다시 읽게 하세요.'),
          type_command(ask(N1), 'app1 이름의 응답을 읽으세요.'),
          type_command(ask(N2), 'app2 이름은 아직 안내 파일인지 읽으세요.'),
          type_command(app_logs('app1'), '주문 앱이 받은 요청의 기록을 읽으세요.')],
    checks=[running('web'), running('app1'), logs('web', line(host=N1, server=N1, to='app1:8080'), line(host=N2, server=N2)),
            logs('app1', 'response:200')],
    success='지금 site.conf로 app1 이름의 요청은 주문 앱이 답하고, app2 이름은 아직 안내2 파일을 받았어요.',
    complexity=dict(prior='server_name으로 사이트를 고르고, proxy_pass로 앱에 보냈어요.',
                    new='이름별 사이트가 각자의 앱으로 보내는 이름 기반 프록시',
                    changed='app1 이름 사이트의 root를 proxy_pass로', evidence='이름별 응답과 web·app1 기록', lines=1, services=1),
    narration=[
        ('say', '이름으로 고른 사이트가 정적 파일 대신 앱에 보내게 하는 문제예요. 먼저 app1 이름만요.', 'text:먼저 app1 이름만 바꿔요.'),
        bash(UP, 'web과 두 앱을 실행해요.', wait=300),
        ('say', 'web과 두 앱이 준비됐어요.', TERMINAL),
        bash(ask(N1), '정적 파일 상태로 app1 이름을 요청해요.'),
        ('say', '안내1 파일이 와요. 아직 앱에 보내지 않아요.', TERMINAL),
        ('say', 'app1 이름 사이트의 location이 파일 폴더를 가리켜요.', 'code:root /www/one;'),
        patch('site.conf', *FIX3, 'app1:8080으로 보내는 proxy_pass로 바꿔요.'),
        bash(TEST, '설정을 검사해요.'),
        ('say', '문법이 맞아요.', TERMINAL),
        bash(RELOAD, 'app1 이름의 새 설정을 반영해요.'),
        ('say', '신호를 보냈어요.', TERMINAL),
        bash(ask(N1), 'app1 이름으로 다시 요청해요.'),
        ('say', '앱1: 주문 목록 3건이 왔어요.', TERMINAL),
        bash(ask(N2), 'app2 이름도 요청해요.'),
        ('say', 'app2 이름은 아직 안내2 파일이에요. 사이트마다 따로 정해요.', TERMINAL),
        bash(app_logs('app1'), '주문 앱의 기록을 읽어요.'),
        ('say', 'web 컨테이너 주소에서 온 요청에 200으로 답했어요.', TERMINAL),
        ('say', '조심하세요. 앱 주소에 127.0.0.1을 쓰면 web 자기 자신이에요. nip.io 이름이 127.0.0.1이라도 앱은 서비스 이름으로 찾아요.', 'text:뒤에는 주문 앱 app1과 예약 앱 app2가 컨테이너 안의 8080번에서 기다려요.')],
    review={'조심하세요. 앱 주소에 127.0.0.1을 쓰면 web 자기 자신이에요. nip.io 이름이 127.0.0.1이라도 앱은 서비스 이름으로 찾아요.':
            '이름 안의 127.0.0.1을 앱 주소로 옮겨 쓰기 쉬워요. 컨테이너 안의 127.0.0.1은 web 자신이라 502가 되는 오답과 같아요.'},
    rejects=[([(P1, 'proxy_pass http://127.0.0.1:8080;')], 'web 안의 127.0.0.1:8080에는 앱이 없어 502가 돼요.')])

FIX4 = ('root /www/two;', P2)
SOLUTION4 = SOLUTION3.replace(*FIX4)
S4 = web_step(
    slug='name-proxy-app2', title='app2 이름으로 온 요청을 예약 앱에 보내세요',
    objectives=['같은 IP·같은 포트에서 이름만 바꿔 서로 다른 앱의 응답을 받아요.'],
    start='새 파일로 시작해요. 앞 문제의 정답처럼 app1 이름은 주문 앱으로 가요. app2 이름은 아직 안내2 파일을 받아요. 이 문제의 컨테이너는 아직 없어요.',
    intro=['이제 app2 이름도 예약 앱에 보내요. 두 이름은 여전히 같은 IP·같은 포트로 와요.'],
    know='고칠 곳은 app2 이름 사이트의 location 한 줄이에요. 두 요청을 보낸 뒤 web의 기록에서 이름마다 to= 값을 비교하세요.',
    files=files(SOLUTION3, BOTH, apps=('app1', 'app2')), solution_files={'site.conf': SOLUTION4},
    setup=[UP], commands=[TEST, RELOAD, ask(N1), ask(N2), WEB_LOGS],
    todo=[type_command(UP, '세 서비스가 준비될 때까지 기다리세요.'),
          type_command(ask(N2), 'app2 이름으로 받은 응답을 읽으세요.'),
          '편집기의 site.conf에서 app2 이름 사이트의 root 줄을 app2:8080으로 보내는 proxy_pass 줄로 바꾸세요.',
          type_command(TEST, '문법 검사 결과를 읽으세요.'),
          type_command(RELOAD, '설정을 다시 읽게 하세요.'),
          type_command(ask(N1), 'app1 이름의 응답을 읽으세요.'),
          type_command(ask(N2), 'app2 이름의 응답을 읽으세요.'),
          type_command(WEB_LOGS, '두 요청의 host=와 to= 값을 비교하세요.')],
    checks=[running('web'), running('app2'), logs('web', line(host=N1, server=N1, to='app1:8080'), line(host=N2, server=N2, to='app2:8080')),
            logs('app2', 'response:200')],
    success='지금 site.conf로 같은 IP·같은 포트에서 app1 이름은 주문 앱, app2 이름은 예약 앱이 답했어요.',
    complexity=dict(prior='app1 이름을 주문 앱에 보냈어요.',
                    new='같은 IP·포트에서 이름만으로 두 앱을 골라요.',
                    changed='app2 이름 사이트의 root를 proxy_pass로', evidence='두 이름의 응답과 web 기록의 to 값', lines=1, services=0),
    narration=[
        ('say', 'app2 이름도 예약 앱에 보내서, 이름만으로 두 앱을 고르는 문제예요.', 'text:이제 app2 이름도 예약 앱에 보내요.'),
        bash(UP, '앞 정답 설정으로 세 서비스를 실행해요.', wait=300),
        ('say', '세 컨테이너가 모두 준비됐어요.', TERMINAL),
        bash(ask(N2), '예약 쪽 app2 이름으로 요청해요.'),
        ('say', '아직 안내2 파일이에요.', TERMINAL),
        ('say', 'app2 이름 사이트에 남은 root 줄이에요.', 'code:root /www/two;'),
        patch('site.conf', *FIX4, 'app2:8080으로 보내는 proxy_pass로 바꿔요.'),
        bash(TEST, '설정을 검사해요.'),
        ('say', '문법이 맞아요.', TERMINAL),
        bash(RELOAD, '예약 앱 연결을 반영해요.'),
        ('say', '신호를 보냈어요.', TERMINAL),
        bash(ask(N1), 'app1 이름으로 먼저 요청해요.'),
        ('say', '주문 목록이에요.', TERMINAL),
        bash(ask(N2), 'app2 이름이 어디로 가는지 요청해요.'),
        ('say', '예약 목록이 왔어요.', TERMINAL),
        bash(WEB_LOGS, 'web 기록에서 to= 값을 비교해요.'),
        ('say', '두 줄 모두 port=80이에요. host가 다르니 to가 app1과 app2로 갈렸어요.', TERMINAL),
        ('say', '두 이름이 같은 IP인데 응답이 다른 이유예요. DNS가 아니라 nginx가 Host로 골랐어요.', 'text:두 이름은 여전히 같은 IP·같은 포트로 와요.'),
        ('say', '조심하세요. 위 사이트의 줄을 복사해 오면 app1이 그대로 남기 쉬워요. 앱 이름까지 바꿨는지 보세요.', 'text:고칠 곳은 app2 이름 사이트의 location 한 줄이에요.')],
    review={'조심하세요. 위 사이트의 줄을 복사해 오면 app1이 그대로 남기 쉬워요. 앱 이름까지 바꿨는지 보세요.':
            '바로 위 사이트의 proxy_pass를 복사해 고치다 앱 이름을 놓치는 실수가 흔해요. 채점이 거절하는 오답과 같아요.'},
    rejects=[([(P2, P1)], 'app2 이름이 주문 앱으로 가면 이름별 분배가 아니에요.')],
    accepts=[([(P2, 'proxy_pass http://app2:8080/;')], '끝의 /를 붙여도 경로 /는 같게 전달돼요.')])

# ---------------------------------------------------------------- 5~8. 어디서 멈췄나요
BASE = SOLUTION4
TYPO = 'ap2-127-0-0-1.nip.io'
SITE5 = proxy_site(P1, P2, name2=TYPO)
FIX5 = (f'server_name {TYPO};', f'server_name {N2};')
DNS_TYPO = 'curl -sS "http://app2-127-0-0-1.nip.oi:$(docker compose port web 80 | cut -d: -f2)/"'
S5 = web_step(
    slug='diag-name', title='app2 이름이 예약 앱에 다시 닿게 하세요',
    objectives=['nginx가 받았지만 이름이 등록되지 않으면 기본 서버가 받아요. 주소의 이름이 틀리면 nginx에 닿기도 전에 해석에서 실패해요.'],
    start=f'새 파일로 시작해요. 앞 문제의 정답에서 한 곳이 바뀌었어요. 이 문제의 컨테이너는 아직 없어요.',
    intro=['어제까지 되던 예약 창구가 오늘은 「등록되지 않은 이름이에요」를 보여 줘요.'],
    know=('nginx 기록에 그 요청 줄이 있으면 요청은 nginx까지 왔어요. server= 값이 비어 있으면 맞는 이름이 없어 기본 서버가 받은 거예요. '
          '주소의 도메인을 잘못 치면 DNS가 IP를 못 찾아 curl이 `Could not resolve host`로 끝나요. 이때는 nginx 기록에 아무 줄도 생기지 않아요. '
          '해석 실패를 보는 명령은 이름을 정말 DNS에 물어봐요. 인터넷이 없어도 같은 오류가 나요.'),
    files=files(SITE5, BOTH, apps=('app1', 'app2')), solution_files={'site.conf': BASE},
    setup=[UP], commands=[TEST, RELOAD, ask(N2), WEB_LOGS],
    todo=[type_command(UP, '세 서비스가 준비될 때까지 기다리세요.'),
          type_command(ask(N2), 'app2 이름으로 받은 응답을 읽으세요.'),
          type_command(WEB_LOGS, '마지막 줄의 server= 값을 읽으세요.'),
          type_command(DNS_TYPO, '도메인을 잘못 친 주소가 어디서 멈추는지 읽으세요.'),
          '편집기의 site.conf에서 예약 앱 사이트의 이름을 바로잡으세요.',
          type_command(TEST, '문법 검사 결과를 읽으세요.'),
          type_command(RELOAD, '설정을 다시 읽게 하세요.'),
          type_command(ask(N2), 'app2 이름의 응답을 읽으세요.'),
          type_command(WEB_LOGS, '마지막 줄의 server=와 to= 값을 읽으세요.')],
    checks=[running('web'), logs('web', line(host=N2, server=N2, to='app2:8080'))],
    success='지금 site.conf로 app2 이름이 예약 앱 사이트와 맞고, 요청이 app2:8080의 응답을 받았어요.',
    complexity=dict(prior='server_name과 기본 서버를 배웠어요.',
                    new='이름 오타가 어디서 실패하는지: DNS 해석 실패와 기본 서버를 구별해요.',
                    changed='예약 앱 사이트의 server_name', evidence='응답, nginx 기록의 server 값, 해석 실패 메시지', lines=1, services=0),
    narration=[
        ('say', '되던 이름이 갑자기 안내 페이지로 가는 문제예요. 어디서 갈렸는지 찾아요.', 'text:오늘은 「등록되지 않은 이름이에요」를 보여 줘요.'),
        bash(UP, '고장 난 설정으로 세 서비스를 실행해요.', wait=300),
        ('say', '고장 난 설정으로도 web은 떠요.', TERMINAL),
        bash(ask(N2), '고장 난 app2 이름으로 요청해요.'),
        ('say', f'「{UNKNOWN}」가 와요.', TERMINAL),
        bash(WEB_LOGS, 'web이 이 요청을 받았는지 기록을 봐요.'),
        ('say', '마지막 줄이 있어요. 요청은 nginx까지 왔고 server=가 비어 기본 서버가 받았어요.', TERMINAL),
        bash(DNS_TYPO, '비교해 볼게요. 도메인 끝을 nip.oi로 잘못 친 주소예요.', fails=True),
        ('say', 'Could not resolve host예요. 이름을 IP로 못 바꿔 nginx에 닿지도 못했어요.', TERMINAL),
        ('say', '이번 고장은 nginx 쪽 이름이에요. app2가 ap2로 적혀 있어요.', f'code:server_name {TYPO};'),
        patch('site.conf', *FIX5, '예약 앱 사이트의 이름을 바로잡아요.'),
        bash(TEST, '설정을 검사해요.'),
        ('say', '문법이 맞아요. 이름 오타는 문법 오류가 아니라서 검사는 원래도 통과해요.', TERMINAL),
        bash(RELOAD, '바로잡은 이름을 반영해요.'),
        ('say', '신호를 보냈어요.', TERMINAL),
        bash(ask(N2), 'app2 이름으로 다시 요청해요.'),
        ('say', '예약 목록이 왔어요.', TERMINAL),
        bash(WEB_LOGS, 'web의 기록을 다시 읽어요.'),
        ('say', f'server={N2}, to=app2:8080이에요.', TERMINAL),
        ('say', '조심하세요. 기본 서버 안내가 보이면 DNS부터 의심하기 쉬워요. 기록에 줄이 있으면 DNS는 이미 성공했어요.', 'text:nginx 기록에 그 요청 줄이 있으면 요청은 nginx까지 왔어요.')],
    review={'조심하세요. 기본 서버 안내가 보이면 DNS부터 의심하기 쉬워요. 기록에 줄이 있으면 DNS는 이미 성공했어요.':
            '「이름이 안 된다」를 곧바로 DNS 문제로 생각하기 쉬워요. 요청 기록 유무로 해석 실패와 이름 불일치를 나누는 근거를 짚어요.'},
    rejects=[([(f'server_name {N1};', f'server_name {N1} {N2};'), FIX5[::-1]], 'app2 이름을 주문 앱 사이트에 더하면 예약 요청이 주문 앱으로 가요.')])

SITE6 = proxy_site(P1, 'proxy_pass http://app2:8008;')
FIX6 = ('proxy_pass http://app2:8008;', P2)
WRONG_FRONT = f'curl -sS -H "Host: {N2}" "http://127.0.0.1:1/"'
S6 = web_step(
    slug='diag-app-port', title='502가 나는 예약 앱 연결을 고치세요',
    objectives=['nginx가 받았지만 뒤 앱에 연결하지 못하면 502예요. 접속할 앞 포트를 잘못 쓰면 nginx에 닿지 못해 연결부터 실패해요.'],
    start='새 파일로 시작해요. 앞 문제의 정답에서 한 곳이 바뀌었어요. 이 문제의 컨테이너는 아직 없어요.',
    intro=['이번에는 예약 창구가 502 Bad Gateway를 보여 줘요. 이름은 맞게 적혀 있어요.'],
    know=('502는 앞 서버가 받은 요청을 뒤 앱에 전달하다 실패했다는 뜻이에요. nginx의 error 줄이 이유와 연결하려던 주소를 알려 줘요. '
          'PC에서 접속할 포트를 잘못 쓰면 nginx까지 가지도 못해서 curl이 `Failed to connect`로 끝나요. 그때는 nginx 기록에 줄이 생기지 않아요.'),
    files=files(SITE6, BOTH, apps=('app1', 'app2')), solution_files={'site.conf': BASE},
    setup=[UP], commands=[TEST, RELOAD, ask(N2, head=True), WEB_LOGS],
    todo=[type_command(UP, '세 서비스가 준비될 때까지 기다리세요.'),
          type_command(ask(N2, head=True), '첫 줄의 상태 코드를 읽으세요.'),
          type_command(WEB_LOGS, 'error 줄의 이유와 to= 값을 읽으세요.'),
          type_command(WRONG_FRONT, '앞 포트를 잘못 쓴 요청이 어디서 멈추는지 읽으세요.'),
          '편집기의 site.conf에서 예약 앱으로 보내는 포트를 앱이 기다리는 포트로 고치세요.',
          type_command(TEST, '문법 검사 결과를 읽으세요.'),
          type_command(RELOAD, '설정을 다시 읽게 하세요.'),
          type_command(ask(N2, head=True), '상태 코드와 본문을 읽으세요.'),
          type_command(WEB_LOGS, '마지막 줄의 status=와 to= 값을 읽으세요.')],
    checks=[running('web'), running('app2'), logs('web', line(host=N2, server=N2, to='app2:8080'))],
    success='지금 site.conf로 app2 이름의 요청이 app2:8080에 전달돼 200을 받았어요.',
    complexity=dict(prior='앱 포트를 맞추는 리버스 프록시를 배웠어요.',
                    new='502(앱 연결 실패)와 앞 포트 연결 실패를 구별해요.',
                    changed='예약 앱 사이트의 proxy_pass 포트', evidence='상태 코드, error 기록, 연결 실패 메시지', lines=1, services=0),
    narration=[
        ('say', '이름은 맞는데 502가 나는 문제예요. 어느 연결이 끊겼는지 찾아요.', 'text:이번에는 예약 창구가 502 Bad Gateway를 보여 줘요.'),
        bash(UP, '이 설정으로 세 서비스를 실행해요.', wait=300),
        ('say', 'web도 앱도 준비는 끝났어요.', TERMINAL),
        bash(ask(N2, head=True), 'app2 이름으로 요청하고 상태 코드를 봐요.'),
        ('say', '502 Bad Gateway예요.', TERMINAL),
        bash(WEB_LOGS, '502가 난 요청의 web 기록을 읽어요.'),
        ('say', 'Connection refused와 to=app2:8008이 보여요. nginx는 받았고 앱 연결에서 실패했어요.', TERMINAL),
        bash(WRONG_FRONT, '비교해 볼게요. PC에서 엉뚱한 포트 1번으로 접속해요.', fails=True),
        ('say', 'Failed to connect예요. nginx에 닿지 못해서 502조차 받지 못했어요.', TERMINAL),
        ('say', '예약 앱은 8080에서 기다리는데 8008로 보내고 있어요.', 'code:proxy_pass http://app2:8008;'),
        patch('site.conf', *FIX6, '앱이 기다리는 8080으로 고쳐요.'),
        bash(TEST, '설정을 검사해요.'),
        ('say', '문법이 맞아요.', TERMINAL),
        bash(RELOAD, '고친 앱 포트를 반영해요.'),
        ('say', '신호를 보냈어요.', TERMINAL),
        bash(ask(N2, head=True), '같은 요청을 다시 보내요.'),
        ('say', '200 OK와 예약 목록이에요.', TERMINAL),
        bash(WEB_LOGS, 'web의 기록을 다시 읽어요.'),
        ('say', 'status=200, to=app2:8080이에요. 이름도 앞 포트도 그대로였어요.', TERMINAL)],
    review={},
    rejects=[([(P2, 'proxy_pass http://app2:80;')], '앞 서버의 80을 앱 포트로 옮기면 여전히 502예요.')])

SITE7 = proxy_site(P1, P2, unknown='/www/unkown')
FIX7 = ('root /www/unkown;', 'root /www/unknown;')
S7 = web_step(
    slug='diag-missing-file', title='404가 나는 안내 페이지 경로를 고치세요',
    objectives=['nginx가 사이트를 골랐지만 그 경로의 파일이 없으면 404예요. error 기록이 찾으려던 파일 경로를 알려 줘요.'],
    start='새 파일로 시작해요. 앞 문제의 정답에서 한 곳이 바뀌었어요. 이 문제의 컨테이너는 아직 없어요.',
    intro=[f'등록하지 않은 이름({N3})으로 접속하면 안내 페이지 대신 404가 와요.'],
    know=('404는 서버가 요청을 받았고 사이트도 골랐지만 그 경로에 해당하는 파일이 없다는 뜻이에요. '
          'nginx의 error 줄 `open() "…" failed`에 실제로 찾은 파일 경로가 나와요. www 폴더 안의 실제 폴더 이름과 비교하세요.'),
    files=files(SITE7, BOTH, apps=('app1', 'app2')), solution_files={'site.conf': BASE},
    setup=[UP], commands=[TEST, RELOAD, ask(N3, head=True), WEB_LOGS],
    todo=[type_command(UP, '세 서비스가 준비될 때까지 기다리세요.'),
          type_command(ask(N3, head=True), '첫 줄의 상태 코드를 읽으세요.'),
          type_command(WEB_LOGS, 'error 줄에서 nginx가 찾은 파일 경로를 읽으세요.'),
          type_command('ls www', '실제 폴더 이름을 읽으세요.'),
          '편집기의 site.conf에서 기본 서버의 root를 실제 폴더로 고치세요.',
          type_command(TEST, '문법 검사 결과를 읽으세요.'),
          type_command(RELOAD, '설정을 다시 읽게 하세요.'),
          type_command(ask(N3, head=True), '상태 코드와 본문을 읽으세요.'),
          type_command(WEB_LOGS, '마지막 줄의 status= 값을 읽으세요.')],
    checks=[running('web'), http('web', 80, UNKNOWN), logs('web', line(host=N3))],
    success='지금 site.conf로 기본 서버가 www/unknown의 안내 페이지를 찾아 200으로 보냈어요.',
    complexity=dict(prior='try_files와 404, 기본 서버를 배웠어요.',
                    new='404(파일 없음)를 502·기본 서버와 구별하고 error 기록으로 경로를 찾아요.',
                    changed='기본 서버의 root 폴더 이름', evidence='상태 코드와 error 기록의 파일 경로', lines=1, services=0),
    narration=[
        ('say', '모르는 이름의 안내 페이지가 404로 바뀐 문제예요.', 'text:안내 페이지 대신 404가 와요.'),
        bash(UP, '세 서비스를 실행해 볼게요.', wait=300),
        ('say', 'web이 이 설정으로 준비됐어요.', TERMINAL),
        bash(ask(N3, head=True), 'shop 이름으로 요청하고 상태 코드를 봐요.'),
        ('say', '404 Not Found예요. 서버도 사이트도 골랐지만 파일이 없어요.', TERMINAL),
        bash(WEB_LOGS, '404가 난 요청의 web 기록을 읽어요.'),
        ('say', 'nginx가 /www/unkown/index.html을 열지 못했어요.', TERMINAL),
        bash('ls www', '실제 폴더 이름을 볼게요.'),
        ('say', '실제 폴더는 unknown이에요. 설정에는 n 하나가 빠졌어요.', TERMINAL),
        ('say', '기본 서버의 root가 없는 폴더를 가리켜요.', 'code:root /www/unkown;'),
        patch('site.conf', *FIX7, '실제 폴더 이름으로 고쳐요.'),
        bash(TEST, '설정을 검사해요.'),
        ('say', '문법이 맞아요. 없는 폴더도 문법 검사는 통과해요.', TERMINAL),
        bash(RELOAD, '고친 폴더 경로를 반영해요.'),
        ('say', '신호를 보냈어요.', TERMINAL),
        bash(ask(N3, head=True), '같은 요청을 다시 보내요.'),
        ('say', f'200 OK와 「{UNKNOWN}」가 왔어요.', TERMINAL),
        bash(WEB_LOGS, '마지막 기록도 확인해요.'),
        ('say', '마지막 줄이 status=200이에요. 같은 기본 서버가 이번에는 파일을 찾았어요.', TERMINAL),
        ('say', '조심하세요. 404를 보고 이름이나 DNS를 고치면 안 돼요. 404는 사이트를 이미 고른 뒤의 결과예요.', 'text:서버가 요청을 받았고 사이트도 골랐지만')],
    review={'조심하세요. 404를 보고 이름이나 DNS를 고치면 안 돼요. 404는 사이트를 이미 고른 뒤의 결과예요.':
            '앞 문제에서 이름 문제를 다뤄 404도 이름 탓으로 보기 쉬워요. 상태 코드가 실패 위치를 알려 준다는 점을 짚어요.'},
    rejects=[([('root /www/unknown;', 'root /www/unknown/index.html;')], 'root에 파일 경로를 적으면 그 아래 index.html을 찾다가 404가 돼요.')])

ANSWER0 = '멈춘 앱에 요청했을 때 받은 상태 코드: \n'
STOP2, START2 = 'docker compose stop app2', 'docker compose start app2'
PS = 'docker compose ps -a'
S8 = web_step(
    slug='diag-stopped-app', title='예약 앱이 멈췄을 때 받는 응답을 기록하세요',
    objectives=['이름·포트 설정이 맞아도 뒤 앱이 멈추면 앞 서버는 기다리다 504를 보내요. 앱을 다시 켠 뒤에는 nginx가 앱 주소를 다시 찾게 해요.'],
    start=('새 파일로 시작해요. site.conf는 앞 문제들의 정답과 같아서 고칠 곳이 없어요. 편집기에는 관찰한 상태 코드를 적을 answer.txt가 있어요. '
           '이 문제의 컨테이너는 아직 없어요.'),
    intro=['예약 앱을 점검하려고 잠시 멈춰요. 그동안 손님이 무엇을 받는지 직접 확인해요.'],
    know=('준비된 nginx.conf는 뒤 앱 연결을 2초만 기다려요. 그 안에 연결되지 않으면 504 Gateway Timeout을 보내요. '
          '`docker compose stop app2`는 예약 앱 컨테이너만 멈추고, `start`는 다시 켜요. '
          'nginx는 app2 같은 이름을 시작이나 reload 때 IP로 바꿔 기억해요. 다시 켠 앱의 주소가 바뀔 수 있어서 reload로 다시 찾게 해요.'),
    editable=['answer.txt', 'site.conf'], same=['site.conf', 'nginx.conf', 'compose.yaml'],
    files=files(BASE, {**BOTH, 'answer.txt': ANSWER0}, apps=('app1', 'app2')),
    solution_files={'answer.txt': ANSWER0.replace(': ', ': 504'), 'site.conf': BASE},
    setup=[UP], commands=[ask(N2, head=True), STOP2, ask(N2, head=True), PS, START2, RELOAD, ask(N2)],
    todo=[type_command(UP, '세 서비스가 준비될 때까지 기다리세요.'),
          type_command(ask(N2, head=True), '예약 앱이 켜져 있을 때의 상태 코드를 읽으세요.'),
          type_command(STOP2, '예약 앱을 멈추세요.'),
          type_command(ask(N2, head=True), '약 2초 뒤 받은 상태 코드를 읽으세요.'),
          type_command(PS, 'app2의 상태를 읽으세요.'),
          '편집기의 answer.txt 끝에 방금 받은 상태 코드 세 자리를 적으세요.',
          type_command(START2, '예약 앱을 다시 켜세요.'),
          type_command(RELOAD, 'nginx가 앱 주소를 다시 찾게 하세요.'),
          type_command(ask(N2), '예약 목록이 다시 오는지 읽으세요.')],
    checks=[running('web'), running('app2'), file_text('answer.txt', has=['504']),
            logs('web', line(host=N2, server=N2, status=504, to='app2:8080'), line(host=N2, server=N2, to='app2:8080'))],
    success='예약 앱이 멈춘 동안 504를 받아 answer.txt에 적었고, 다시 켜고 reload한 뒤 예약 목록을 받았어요.',
    complexity=dict(prior='502(앱 포트 오류), 404(파일 없음), 기본 서버를 구별했어요.',
                    new='멈춘 앱: 앞 서버가 기다리다 504를 보내요.',
                    changed='app2 컨테이너의 실행 상태', evidence='멈춘 동안의 상태 코드, ps의 상태, nginx 기록', lines=1, services=0),
    narration=[
        ('say', '설정은 맞는데 예약 앱이 멈췄을 때 손님이 무엇을 받는지 보는 문제예요.', 'text:그동안 손님이 무엇을 받는지 직접 확인해요.'),
        bash(UP, '정상 설정으로 세 서비스를 실행해요.', wait=300),
        ('say', '예약 앱도 켜진 채 준비됐어요.', TERMINAL),
        bash(ask(N2, head=True), '예약 앱이 켜진 상태에서 요청해요.'),
        ('say', '200 OK와 예약 목록이에요.', TERMINAL),
        bash(STOP2, '예약 앱만 멈춰요.'),
        ('say', 'app2가 Stopped예요. web과 app1은 그대로예요.', TERMINAL),
        bash(ask(N2, head=True), '같은 요청을 보내요. 2초쯤 기다려요.'),
        ('say', '504 Gateway Time-out이에요. web이 앱 연결을 기다리다 포기했어요.', TERMINAL),
        bash(PS, '서비스 상태를 봐요.'),
        ('say', 'app2만 Exited예요. 이름도 포트도 맞았지만 받을 앱이 없었어요.', TERMINAL),
        ('say', 'answer.txt의 이 줄 끝에 방금 본 코드를 적어요.', 'code:멈춘 앱에 요청했을 때 받은 상태 코드:'),
        patch('answer.txt', ANSWER0, ANSWER0.replace(': ', ': 504'), '받은 상태 코드 504를 적어요.'),
        bash(START2, '예약 앱을 다시 켜요.'),
        ('say', 'app2가 Started예요.', TERMINAL),
        bash(RELOAD, 'nginx가 app2의 주소를 다시 찾게 해요.'),
        ('say', '신호를 보냈어요.', TERMINAL),
        bash(ask(N2), '다시 요청해요.'),
        ('say', '예약 목록이 왔어요.', TERMINAL),
        ('say', '조심하세요. 앱만 다시 켜고 reload를 빼면 nginx가 옛 주소로 연결하다 504가 계속될 수 있어요.', 'text:다시 켠 앱의 주소가 바뀔 수 있어서 reload로 다시 찾게 해요.')],
    review={'조심하세요. 앱만 다시 켜고 reload를 빼면 nginx가 옛 주소로 연결하다 504가 계속될 수 있어요.':
            'nginx는 proxy_pass의 이름을 시작·reload 때 한 번 IP로 바꿔 둬요. 앱을 켜는 것만으로 복구된다고 생각하기 쉬워요.'},
    rejects=[([(': 504', ': 502')], '멈춘 앱은 연결을 거절하지 않고 응답이 없어서 2초 뒤 504예요.')],
    accepts=[([(': 504', ': 504 Gateway Timeout')], '상태 문구를 함께 적어도 504를 기록했어요.')])

SITE9 = proxy_site('proxy_pass http://app1:80;', P2, name2=TYPO)
FIX9A = ('proxy_pass http://app1:80;', P1)
FIX9B = FIX5
S9 = web_step(
    slug='final-name-routing', title='이름별 분배의 두 고장을 찾아 고치세요',
    objectives=['증상(상태 코드·응답)과 nginx 기록으로 이름 불일치와 앱 연결 실패를 각각 찾아 고쳐요.'],
    start='새 파일로 시작해요. 이름별 사이트 세 개와 두 앱이 있어요. 설정에 고장이 두 군데 있어요. 이 문제의 컨테이너는 아직 없어요.',
    intro=[f'{N1}은 주문 앱, {N2}는 예약 앱, 그 밖의 이름은 안내 페이지를 받아야 해요.'],
    know='세 이름으로 각각 요청해 증상을 모으세요. 상태 코드와 web 기록의 server=·to= 값이 어느 단계에서 갈렸는지 알려 줘요.',
    files=files(SITE9, BOTH, apps=('app1', 'app2')), solution_files={'site.conf': BASE},
    setup=[UP], commands=[TEST, RELOAD, ask(N1), ask(N2), ask(N3), WEB_LOGS],
    todo=[type_command(UP, '세 서비스가 준비될 때까지 기다리세요.'),
          type_command(ask(N1, head=True), 'app1 이름의 상태 코드를 읽으세요.'),
          type_command(ask(N2), 'app2 이름의 응답을 읽으세요.'),
          type_command(WEB_LOGS, '두 요청의 server=와 to= 값을 읽으세요.'),
          '편집기의 site.conf에서 주문 앱으로 보내는 포트를 고치세요.',
          '같은 파일에서 예약 앱 사이트의 이름을 고치세요.',
          type_command(TEST, '문법 검사 결과를 읽으세요.'),
          type_command(RELOAD, '설정을 다시 읽게 하세요.'),
          type_command(ask(N1), 'app1 이름의 응답을 읽으세요.'),
          type_command(ask(N2), 'app2 이름의 응답을 읽으세요.'),
          type_command(ask(N3), '등록하지 않은 이름의 응답을 읽으세요.'),
          type_command(WEB_LOGS, '세 줄의 server=와 to= 값을 읽으세요.')],
    checks=[running('web'), running('app1'), running('app2'), http('web', 80, UNKNOWN),
            logs('web', line(host=N1, server=N1, to='app1:8080'), line(host=N2, server=N2, to='app2:8080'), line(host=N3))],
    success='지금 site.conf로 app1 이름은 주문 앱, app2 이름은 예약 앱, 그 밖의 이름은 안내 페이지가 200으로 답했어요.',
    complexity=dict(prior='이름 오타·앱 포트·파일 경로·멈춘 앱을 하나씩 진단했어요.',
                    new='여러 증상을 기록으로 나눠 각각 고쳐요.',
                    changed='주문 앱 포트와 예약 앱 사이트의 이름', evidence='세 이름의 응답과 web 기록', lines=2, services=0),
    narration=[
        ('say', '이름별 분배에 숨은 고장 두 개를 증상으로 찾아 고치는 마지막 문제예요.', 'text:설정에 고장이 두 군데 있어요.'),
        bash(UP, '마지막 문제의 서비스를 실행해요.', wait=300),
        ('say', '세 서비스가 떴어요.', TERMINAL),
        bash(ask(N1, head=True), 'app1 이름도 다시 확인해요.'),
        ('say', '502예요. 주문 앱 연결에서 실패했어요.', TERMINAL),
        bash(ask(N2), 'app2 이름도 요청해 봐요.'),
        ('say', f'「{UNKNOWN}」가 와요. 기본 서버가 받았어요.', TERMINAL),
        bash(WEB_LOGS, '고장 난 두 요청의 web 기록을 읽어요.'),
        ('say', 'app1 줄은 to=app1이고 오류 줄 끝은 :80이에요. app2 줄은 server=가 비어 있어요.', TERMINAL),
        patch('site.conf', *FIX9A, '주문 앱이 기다리는 8080으로 고쳐요.'),
        ('say', '예약 앱 사이트의 이름은 ap2로 적혀 있어요.', f'code:server_name {TYPO};'),
        patch('site.conf', *FIX9B, '예약 앱 사이트의 이름을 바로잡아요.'),
        bash(TEST, '설정을 검사해요.'),
        ('say', '문법이 맞아요.', TERMINAL),
        bash(RELOAD, '두 곳을 고친 설정을 반영해요.'),
        ('say', '신호를 보냈어요.', TERMINAL),
        bash(ask(N1), '고친 뒤 app1 이름부터 요청해요.'),
        ('say', '주문 목록이에요.', TERMINAL),
        bash(ask(N2), '이어서 app2 이름으로 요청해요.'),
        ('say', '예약 목록이에요.', TERMINAL),
        bash(ask(N3), 'shop 이름으로 요청해요.'),
        ('say', '기본 서버의 안내 그대로예요.', TERMINAL),
        bash(WEB_LOGS, '고친 뒤 세 요청의 기록을 읽어요.'),
        ('say', '세 줄의 server와 to가 이름마다 맞게 갈렸어요.', TERMINAL)],
    review={},
    rejects=[([FIX9A[::-1]], '주문 앱 포트를 그대로 두면 app1 이름은 502예요.'),
             ([FIX9B[::-1]], '예약 앱 사이트의 이름을 그대로 두면 app2 이름은 기본 서버가 받아요.')])

LESSON = lesson(key='web-name-routing', folder='web_name_routing', pilot='갈',
    title='이름으로 나누기 · 같은 IP·같은 포트에서 다른 앱',
    objectives=['같은 IP·같은 포트로 온 요청을 Host와 server_name으로 나누고, 기본 서버를 정해요.',
                '이름마다 다른 앱으로 요청을 보내요.', '해석 실패·연결 실패·404·502·504를 기록으로 구별해요.'],
    units=[unit('같은 문, 다른 이름', '이름 해석과 사이트 선택을 구별해요.',
                'nip.io 이름 두 개가 모두 127.0.0.1을 가리켜요. web 하나가 80번 한 포트로 받고, 이름에 따라 사이트를 골라요. 요청은 Host 헤더에 이름을 담아 보내요.', [S1, S2]),
           unit('이름으로 앱 고르기', '이름마다 다른 앱에 보내요.',
                '같은 web 뒤에 주문 앱 app1과 예약 앱 app2가 8080번에서 기다려요. 이름별 사이트의 location 한 줄씩을 앱으로 바꿔요.', [S3, S4]),
           unit('어디서 멈췄나요', '실패한 요청이 멈춘 단계를 구별해요.',
                '정상으로 동작하던 이름별 분배에서 한 번에 한 곳씩 고장을 내요. 상태 코드와 web의 기록으로 어디서 멈췄는지 찾아요.', [S5, S6, S7, S8, S9])],
    final_slug='final-name-routing',
    description='nip.io 이름 두 개가 같은 IP·같은 포트로 와도, nginx가 Host로 사이트와 앱을 고르는 과정을 실제 요청과 기록으로 확인해요.',
    prerequisites=['nginx 리버스 프록시와 포트별 분배를 해 봤어요.', 'DNS가 이름을 IP로 바꾸는 것을 알아요.', 'Docker Desktop을 실행할 수 있어요.'],
    brief=('같은 IP·같은 포트로 온 요청을 Host와 server_name으로 나눠요.', '마지막 도전에서 이름별 분배의 두 고장을 찾아 고치세요.',
           ['같은 문, 다른 이름', '이름으로 앱 고르기', '어디서 멈췄나요'],
           '실제 Docker Desktop과 nginx 1.28을 사용해요. 이름은 Host 헤더로 보내서 공개 DNS 없이도 채점해요. 호스트 포트는 127.0.0.1의 빈 포트만 써요.',
           '두 이름이 같은 IP·같은 포트인데 응답이 다른 이유는 무엇일까요?'))
LESSON['revision'] = 1
