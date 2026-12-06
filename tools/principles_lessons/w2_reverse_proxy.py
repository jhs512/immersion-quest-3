"""리버스 프록시 · 앞 서버가 뒤 앱에 다시 요청해요 (issue #29 W4·W5).

The front NGINX (web) is the only service published on the PC. Two small apps (busybox httpd on 8080,
not published) answer behind it. The learner turns a static location into proxy_pass, matches the
app's own port, and routes two front ports to two apps. Grading reads the real answers on the
published loopback ports and both sides' logs: web writes `to=app1:8080`, the app writes its own
`response:200` line.
"""
from web_common import (RELOAD, TERMINAL, TEST, UP, WEB_LOGS, bash, curl, files, http, lesson, line, logs, patch,
                        running, type_command, unit, web_step)

APP1, APP2 = '앱1: 주문 목록 3건', '앱2: 예약 목록 2건'
APPS = {'app1/index.html': APP1 + '\n', 'app2/index.html': APP2 + '\n'}
DESK = {'www/index.html': '안내 데스크: 주문은 앱1이 받아요\n'}


def app_logs(app):
    return f'docker compose logs --no-log-prefix --tail 3 {app}'


DIRECT1 = 'docker compose exec app1 wget -qO- http://127.0.0.1:8080/'

# ---------------------------------------------------------------- 1. 직접 요청과 프록시
SITE1 = '''server {
    listen 80;
    location / {
        root /www;
    }
}
'''
FIX1 = ('root /www;', 'proxy_pass http://app1:8080;')
S1 = web_step(
    slug='first-proxy', title='앞 서버가 받은 요청을 앱1에 보내게 하세요',
    objectives=['리버스 프록시는 받은 요청을 뒤의 앱에 다시 보내고, 앱의 응답을 대신 돌려줘요.'],
    start=('새 파일로 시작해요. compose.yaml에는 앞 서버 web(nginx)과 주문 앱 app1이 있어요. PC에 공개된 것은 web의 80번뿐이에요. '
           'app1은 컨테이너 안의 8080번에서 기다려요. 이 문제의 컨테이너는 아직 없어요.'),
    intro=['지금 web은 www 폴더의 안내 데스크 파일만 보내요. 주문 목록은 app1이 알고 있어요.',
           'PC에서는 app1에 바로 요청할 수 없어요. web이 대신 app1에 요청하게 해야 해요.'],
    know=('`proxy_pass http://app1:8080;`은 이 location으로 온 요청을 app1 서비스의 8080번에 다시 보내라는 뜻이에요. '
          'app1은 Compose 서비스 이름이라 같은 네트워크의 web에서 찾을 수 있어요. '
          '`docker compose exec app1 wget …`은 app1 컨테이너 안에서 자기 자신에게 요청해요. '
          'app1의 로그 한 줄은 요청한 쪽의 주소와 응답 상태예요.'),
    files=files(SITE1, {**DESK, 'app1/index.html': APP1 + '\n'}, apps=('app1',)),
    solution_files={'site.conf': SITE1.replace(*FIX1)},
    setup=[UP, DIRECT1], commands=[TEST, RELOAD, curl(), WEB_LOGS, app_logs('app1')],
    todo=[type_command(UP, '세 서비스가 아니라 web과 app1 두 서비스가 준비되는지 읽으세요.'),
          type_command(DIRECT1, 'app1이 자기 안에서 보낸 응답을 읽으세요.'),
          type_command(curl(), 'PC에서 web이 보낸 응답을 읽으세요.'),
          '편집기의 site.conf에서 location 안의 root 줄을 app1:8080으로 보내는 proxy_pass 줄로 바꾸세요.',
          type_command(TEST, '문법 검사 결과를 읽으세요.'),
          type_command(RELOAD, '설정을 다시 읽게 하세요.'),
          type_command(curl(), 'PC에서 받은 응답을 읽으세요.'),
          type_command(WEB_LOGS, 'web의 기록에서 to= 뒤의 값을 읽으세요.'),
          type_command(app_logs('app1'), 'app1의 기록에서 요청한 쪽의 주소를 읽으세요.')],
    checks=[running('web'), running('app1'), http('web', 80, APP1), logs('web', line(to='app1:8080')), logs('app1', 'response:200')],
    success='지금 site.conf로 web이 PC의 요청을 app1:8080에 보냈고, 앞 서버와 앱1의 기록에 같은 요청이 남았어요.',
    complexity=dict(prior='nginx가 root 폴더의 파일로 응답했어요. Compose 서비스 이름으로 다른 컨테이너를 찾았어요.',
                    new='리버스 프록시: 앞 서버가 받은 요청을 뒤 앱에 다시 보내요.',
                    changed='location의 root를 proxy_pass로', evidence='PC의 응답과 web·app1 양쪽 기록', lines=1, services=1),
    narration=[
        ('say', '앞 서버 web이 받은 요청을 뒤의 app1에 다시 보내게 하는 문제예요.', 'text:web이 대신 app1에 요청하게 해야 해요.'),
        bash(UP, 'web과 app1을 실행하고 준비를 기다려요.', wait=300),
        ('say', 'web과 app1이 준비됐어요.', TERMINAL),
        bash(DIRECT1, 'app1 안에서 app1에게 직접 요청해요.'),
        ('say', '앱1: 주문 목록 3건이 와요. 앱은 자기 8080번에서 답해요.', TERMINAL),
        bash(curl(), '이번에는 PC에서 web에 요청해요.'),
        ('say', '안내 데스크 파일이 와요. web은 아직 파일만 보내요.', TERMINAL),
        ('say', '이 root 줄 때문에 web이 파일로 답해요.', 'code:root /www;'),
        patch('site.conf', *FIX1, 'root 줄을 app1:8080으로 보내는 proxy_pass로 바꿔요.'),
        bash(TEST, '바꾼 설정을 검사해요.'),
        ('say', '문법이 맞아요. app1이라는 이름도 찾았어요.', TERMINAL),
        bash(RELOAD, 'web이 프록시 설정을 읽게 해요.'),
        ('say', '신호를 보냈어요.', TERMINAL),
        bash(curl(), 'PC에서 같은 주소로 다시 요청해요.'),
        ('say', '앱1: 주문 목록 3건이 왔어요. PC는 여전히 web에만 요청했어요.', TERMINAL),
        bash(WEB_LOGS, '앞 서버 web의 기록을 읽어요.'),
        ('say', '마지막 줄의 to=app1:8080이 web이 다시 보낸 곳이에요.', TERMINAL),
        bash(app_logs('app1'), 'app1의 기록도 읽어요.'),
        ('say', '앞 줄은 127.0.0.1, 마지막 줄은 web 컨테이너의 주소예요. 앱1은 web을 손님으로 봤어요.', TERMINAL),
        ('say', '조심하세요. proxy_pass에 localhost를 쓰면 web 자기 자신을 가리켜요. 앱은 서비스 이름으로 찾아요.', 'text:같은 네트워크의 web에서 찾을 수 있어요.')],
    review={'조심하세요. proxy_pass에 localhost를 쓰면 web 자기 자신을 가리켜요. 앱은 서비스 이름으로 찾아요.':
            'Docker 네트워크 수업에서 본 localhost 혼동이 프록시 설정에서 다시 나오기 쉬워요. 채점이 거절하는 오답과 같아요.'},
    rejects=[([('proxy_pass http://app1:8080;', 'proxy_pass http://localhost:8080;')], 'web 안의 localhost:8080에는 앱이 없어 502가 돼요.')],
    accepts=[([('proxy_pass http://app1:8080;', 'proxy_pass http://app1:8080/;')], '끝의 /를 붙여도 경로 /는 같은 경로로 전달돼요.')])

# ---------------------------------------------------------------- 2. 앞 포트와 앱 포트
SITE2 = '''server {
    listen 80;
    location / {
        proxy_pass http://app1:80;
    }
}
'''
FIX2 = ('proxy_pass http://app1:80;', 'proxy_pass http://app1:8080;')
HEAD = curl(head=True)
S2 = web_step(
    slug='app-port', title='앞 서버가 앱1이 기다리는 포트로 보내게 하세요',
    objectives=['앞 서버가 받는 포트와 뒤 앱이 기다리는 포트는 서로 다른 값이에요.'],
    start=('새 파일로 시작해요. web과 app1은 앞 문제와 같아요. site.conf의 proxy_pass는 app1의 80번으로 보내요. '
           '이 문제의 컨테이너는 아직 없어요.'),
    intro=['web은 80번에서 받아요. 그래서 app1도 80번이라고 생각하고 설정했어요.'],
    know=('502 Bad Gateway는 앞 서버가 요청은 받았지만 뒤 앱에게서 올바른 응답을 받지 못했다는 뜻이에요. '
          'nginx의 error 기록은 그 이유를 한 줄로 남겨요. app1은 컨테이너 안의 8080번에서 기다려요.'),
    files=files(SITE2, {**DESK, 'app1/index.html': APP1 + '\n'}, apps=('app1',)),
    solution_files={'site.conf': SITE2.replace(*FIX2)},
    setup=[UP], commands=[TEST, RELOAD, HEAD, WEB_LOGS],
    todo=[type_command(UP, '서비스가 준비될 때까지 기다리세요.'),
          type_command(HEAD, '첫 줄의 상태 코드를 읽으세요.'),
          type_command(WEB_LOGS, 'error 줄에서 연결하려던 주소를 읽으세요.'),
          '편집기의 site.conf에서 proxy_pass가 app1이 기다리는 포트로 보내게 고치세요.',
          type_command(TEST, '문법 검사 결과를 읽으세요.'),
          type_command(RELOAD, '설정을 다시 읽게 하세요.'),
          type_command(HEAD, '상태 코드와 본문을 읽으세요.'),
          type_command(WEB_LOGS, 'web의 기록에서 to= 뒤의 값을 읽으세요.')],
    checks=[running('web'), running('app1'), http('web', 80, APP1), logs('web', line(to='app1:8080'))],
    success='지금 site.conf로 web이 app1:8080에 보냈고, PC가 200과 앱1의 응답을 받았어요.',
    complexity=dict(prior='proxy_pass로 앱1에 요청을 보냈어요.',
                    new='앞 서버의 수신 포트와 앱의 수신 포트는 따로 정해요.',
                    changed='proxy_pass의 앱 포트', evidence='502와 error 기록, 고친 뒤의 200', lines=1, services=0),
    narration=[
        ('say', '앞 서버의 포트와 앱의 포트를 같은 값으로 착각한 문제예요.', 'text:app1도 80번이라고 생각하고 설정했어요.'),
        bash(UP, '이 설정으로 web과 app1을 실행해요.', wait=300),
        ('say', '두 서비스가 준비됐어요.', TERMINAL),
        bash(HEAD, 'PC에서 web에 요청하고 상태 코드를 봐요.'),
        ('say', '502 Bad Gateway예요. web은 받았지만 app1에게서 답을 못 받았어요.', TERMINAL),
        bash(WEB_LOGS, '실패한 요청의 web 기록을 읽어요.'),
        ('say', 'Connection refused와 app1의 80번 주소가 보여요. 그 포트에서 기다리는 앱이 없어요.', TERMINAL),
        ('say', '여기 적힌 80은 web의 포트를 옮겨 적은 값이에요.', 'code:proxy_pass http://app1:80;'),
        patch('site.conf', *FIX2, 'app1이 실제로 기다리는 8080으로 바꿔요.'),
        bash(TEST, '설정을 검사해요.'),
        ('say', '문법이 맞아요.', TERMINAL),
        bash(RELOAD, '고친 포트를 web이 읽게 해요.'),
        ('say', '신호를 보냈어요.', TERMINAL),
        bash(HEAD, '같은 요청을 보내요.'),
        ('say', '200 OK와 앱1의 주문 목록이 왔어요.', TERMINAL),
        bash(WEB_LOGS, 'web의 기록을 다시 읽어요.'),
        ('say', '마지막 줄이 status=200, to=app1:8080이에요. PC 쪽 주소와 web의 80번은 그대로예요.', TERMINAL),
        ('say', '조심하세요. 앱에 맞춘다고 web의 listen까지 8080으로 바꾸면 PC에 연결된 80번이 비어요.', 'text:web은 80번에서 받아요.')],
    review={'조심하세요. 앱에 맞춘다고 web의 listen까지 8080으로 바꾸면 PC에 연결된 80번이 비어요.':
            '두 포트를 하나로 맞추려다 앞 서버의 포트까지 바꾸기 쉬워요. 채점이 거절하는 오답과 같아요.'},
    rejects=[([('listen 80;', 'listen 8080;')], 'web이 8080에서 받으면 PC에 연결된 80번 요청이 응답을 받지 못해요.')])

# ---------------------------------------------------------------- 3. 앞 포트별로 앱 나누기
SITE3 = '''server {
    listen 80;
    location / {
        proxy_pass http://app1:8080;
    }
}
server {
    listen 81;
    location / {
        proxy_pass http://app1:8080;
    }
}
'''
FIX3 = ('listen 81;\n    location / {\n        proxy_pass http://app1:8080;', 'listen 81;\n    location / {\n        proxy_pass http://app2:8080;')
P80, P81 = curl(), curl(port=81)
S3 = web_step(
    slug='port-routing', title='81번으로 온 요청을 앱2에 보내세요',
    objectives=['앞 서버는 받은 포트에 따라 요청을 서로 다른 앱으로 보낼 수 있어요.'],
    start=('새 파일로 시작해요. web은 80과 81 두 포트를 PC의 빈 포트에 연결하고, 뒤에는 app1(주문)과 app2(예약)가 있어요. '
           '두 앱 모두 컨테이너 안의 8080번에서 기다려요. 이 문제의 컨테이너는 아직 없어요.'),
    intro=['81번 사이트를 복사해 만들면서 보낼 앱을 바꾸지 않았어요. 81번으로 온 예약 요청이 주문 앱으로 가요.'],
    know=('server 블록마다 받는 포트(listen)와 보낼 앱(proxy_pass)이 있어요. '
          '두 앱의 포트가 둘 다 8080이어도 서비스 이름이 다르면 서로 다른 컨테이너예요.'),
    files=files(SITE3, APPS, ports=('80', '81'), apps=('app1', 'app2')),
    solution_files={'site.conf': SITE3.replace(*FIX3)},
    setup=[UP], commands=[TEST, RELOAD, P80, P81, app_logs('app2')],
    todo=[type_command(UP, '서비스가 준비될 때까지 기다리세요.'),
          type_command(P80, '80번의 응답을 읽으세요.'),
          type_command(P81, '81번의 응답을 읽으세요.'),
          '편집기의 site.conf에서 81번 사이트의 proxy_pass가 app2로 보내게 고치세요.',
          type_command(TEST, '문법 검사 결과를 읽으세요.'),
          type_command(RELOAD, '설정을 다시 읽게 하세요.'),
          type_command(P80, '80번의 응답이 그대로인지 읽으세요.'),
          type_command(P81, '81번의 응답을 읽으세요.'),
          type_command(app_logs('app2'), 'app2가 받은 요청의 기록을 읽으세요.')],
    checks=[running('web'), running('app2'), http('web', 80, APP1), http('web', 81, APP2),
            logs('web', line(port=81, to='app2:8080')), logs('app2', 'response:200')],
    success='지금 site.conf로 80번은 app1, 81번은 app2의 응답을 받고, app2의 기록에 web이 보낸 요청이 남았어요.',
    complexity=dict(prior='proxy_pass의 앱 포트를 맞췄어요. 포트로 사이트를 나눴어요.',
                    new='앞 포트별로 다른 앱에 보내는 포트 기반 프록시',
                    changed='81번 사이트의 proxy_pass 앱 이름', evidence='두 포트의 응답과 app2의 기록', lines=1, services=1),
    narration=[
        ('say', '앞 포트 두 개를 서로 다른 앱에 연결하는 문제예요.', 'text:81번으로 온 예약 요청이 주문 앱으로 가요.'),
        bash(UP, 'web과 두 앱을 실행해요.', wait=300),
        ('say', '세 서비스가 준비됐어요.', TERMINAL),
        bash(P80, '80번에 요청해요.'),
        ('say', '앱1: 주문 목록이에요.', TERMINAL),
        bash(P81, '81번에도 요청해요.'),
        ('say', '81번도 주문 목록이에요. 예약 목록이 와야 해요.', TERMINAL),
        ('say', '81번 사이트도 app1로 보내고 있어요.', 'code:proxy_pass http://app1:8080;#2'),
        patch('site.conf', *FIX3, '81번 사이트가 app2로 보내게 바꿔요.'),
        bash(TEST, '설정을 검사해요.'),
        ('say', '문법이 맞아요. app2라는 이름도 찾았어요.', TERMINAL),
        bash(RELOAD, '두 사이트의 새 설정을 반영해요.'),
        ('say', '신호를 보냈어요.', TERMINAL),
        bash(P80, '80번을 다시 요청해요.'),
        ('say', '그대로 주문 목록이에요.', TERMINAL),
        bash(P81, '81번을 다시 요청해요.'),
        ('say', '앱2: 예약 목록 2건이 왔어요.', TERMINAL),
        bash(app_logs('app2'), 'app2의 기록을 읽어요.'),
        ('say', 'web 컨테이너 주소에서 온 요청에 200으로 답했어요. 앞 포트가 앱을 골랐어요.', TERMINAL),
        ('say', '조심하세요. 81번이니 앱도 8081일 거라고 짐작하면 안 돼요. 앱 포트는 앱이 기다리는 값이에요.', 'text:두 앱 모두 컨테이너 안의 8080번에서 기다려요.')],
    review={'조심하세요. 81번이니 앱도 8081일 거라고 짐작하면 안 돼요. 앱 포트는 앱이 기다리는 값이에요.':
            '앞 포트 번호를 앱 포트에 그대로 옮기는 실수가 흔해요. 채점이 거절하는 오답과 같아요.'},
    rejects=[([('proxy_pass http://app2:8080;', 'proxy_pass http://app2:8081;')], '앱2는 8081에서 기다리지 않아 502가 돼요.'),
             ([('listen 80;', 'listen 82;'), ('listen 81;', 'listen 80;'), ('listen 82;', 'listen 81;')], '포트를 서로 바꾸면 80번이 예약, 81번이 주문으로 뒤바뀌어요.')])

# ---------------------------------------------------------------- 4. 최종 도전
SITE4 = '''server {
    listen 80;
    location / {
        proxy_pass http://app1:80;
    }
}
server {
    listen 80;
    location / {
        proxy_pass http://app2:8080;
    }
}
'''
FIX4A = ('proxy_pass http://app1:80;', 'proxy_pass http://app1:8080;')
FIX4B = ('listen 80;\n    location / {\n        proxy_pass http://app2:8080;', 'listen 81;\n    location / {\n        proxy_pass http://app2:8080;')
SOLUTION4 = SITE4.replace(*FIX4A).replace(*FIX4B)
S4 = web_step(
    slug='final-port-proxy', title='앞 포트 두 개를 각자의 앱에 연결하세요',
    objectives=['앞 서버의 받는 포트와 뒤 앱의 포트를 각각 확인해 두 경로를 함께 맞춰요.'],
    start=('새 파일로 시작해요. web은 80과 81을 PC의 빈 포트에 연결하고, app1과 app2는 컨테이너 안의 8080번에서 기다려요. '
           '이 문제의 컨테이너는 아직 없어요.'),
    intro=['80번은 주문 앱(app1), 81번은 예약 앱(app2)의 응답을 보내야 해요. 설정에 잘못된 곳이 두 군데 있어요.'],
    know='먼저 두 포트에 요청해 어느 쪽이 어떻게 실패하는지 보세요. 상태 코드와 web의 기록이 각각 다른 원인을 가리켜요.',
    files=files(SITE4, APPS, ports=('80', '81'), apps=('app1', 'app2')), solution_files={'site.conf': SOLUTION4},
    setup=[UP], commands=[TEST, RELOAD, curl(head=True), P81, WEB_LOGS],
    todo=[type_command(UP, '서비스가 준비될 때까지 기다리세요.'),
          type_command(curl(head=True), '80번의 상태 코드를 읽으세요.'),
          type_command(P81, '81번의 결과를 읽으세요.'),
          '편집기의 site.conf에서 80번 사이트가 app1이 기다리는 포트로 보내게 고치세요.',
          '같은 파일에서 app2로 보내는 사이트가 81번에서 받게 고치세요.',
          type_command(TEST, '문법 검사 결과를 읽으세요.'),
          type_command(RELOAD, '설정을 다시 읽게 하세요.'),
          type_command(curl(head=True), '80번의 상태 코드와 본문을 읽으세요.'),
          type_command(P81, '81번의 응답을 읽으세요.'),
          type_command(WEB_LOGS, 'web의 기록에서 port=와 to= 값을 읽으세요.')],
    checks=[running('web'), running('app1'), running('app2'), http('web', 80, APP1), http('web', 81, APP2),
            logs('web', line(port=80, to='app1:8080'), line(port=81, to='app2:8080'))],
    success='지금 site.conf로 80번은 app1:8080, 81번은 app2:8080에 보내고, 두 포트가 각자의 앱 응답을 받았어요.',
    complexity=dict(prior='앱 포트를 맞추고, 앞 포트별로 앱을 나눴어요.',
                    new='두 원인을 증상으로 구별해 함께 고쳐요.',
                    changed='80번 사이트의 앱 포트와 두 번째 사이트의 listen', evidence='두 포트의 응답과 web의 기록', lines=2, services=0),
    narration=[
        ('say', '두 앞 포트가 각자의 앱에 가도록 두 곳을 고치는 마지막 문제예요.', 'text:설정에 잘못된 곳이 두 군데 있어요.'),
        bash(UP, '마지막 문제의 세 서비스를 실행해요.', wait=300),
        ('say', '세 서비스가 준비됐어요.', TERMINAL),
        bash(curl(head=True), '80번에 요청해요.'),
        ('say', '502예요. 80번 사이트가 app1의 엉뚱한 포트로 보내요.', TERMINAL),
        bash(P81, '81번에도 요청해요.', fails=True),
        ('say', '81번은 빈 응답(Empty reply)이에요. 81번에서 받는 사이트가 없어요.', TERMINAL),
        patch('site.conf', *FIX4A, 'app1이 기다리는 8080으로 바꿔요.'),
        ('say', '두 번째 사이트는 app2로 보내지만 80번에서 받아요.', 'code:listen 80;#2'),
        patch('site.conf', *FIX4B, '두 번째 사이트가 81번에서 받게 해요.'),
        bash(TEST, '설정을 검사해요.'),
        ('say', '문법이 맞아요.', TERMINAL),
        bash(RELOAD, '두 곳을 고친 설정을 반영해요.'),
        ('say', '신호를 보냈어요.', TERMINAL),
        bash(curl(head=True), '80번에 다시 요청해요.'),
        ('say', '200 OK와 주문 목록이에요.', TERMINAL),
        bash(P81, '81번에 요청해요.'),
        ('say', '예약 목록이 왔어요.', TERMINAL),
        bash(WEB_LOGS, '두 요청이 남긴 web의 기록을 읽어요.'),
        ('say', 'port=80은 app1:8080, port=81은 app2:8080으로 갔어요.', TERMINAL)],
    review={},
    rejects=[([FIX4B[::-1]], '두 번째 사이트가 80번에 남으면 81번은 연결되지 않아요.'),
             ([FIX4A[::-1]], '80번 사이트가 app1:80으로 보내면 502가 남아요.')])

LESSON = lesson(key='web-reverse-proxy', folder='web_reverse_proxy', pilot='프',
    title='리버스 프록시 · 앞 서버가 뒤 앱에 다시 요청해요',
    objectives=['앞 서버가 받은 요청을 뒤 앱에 다시 보내는 과정을 양쪽 기록으로 확인해요.',
                '앞 서버의 포트와 앱의 포트를 구별해요.', '앞 포트마다 다른 앱으로 요청을 나눠요.'],
    units=[unit('한 앱 앞에 서기', '앞 서버와 뒤 앱의 요청을 구별해요.',
                '주문 앱 app1은 PC에 공개되지 않고, 앞 서버 web만 PC의 빈 포트에 연결돼요. web의 site.conf를 한 줄씩 고치고 양쪽 기록을 읽어요.', [S1, S2]),
           unit('포트별로 앱 나누기', '앞 포트와 뒤 앱의 짝을 맞춰요.',
                'web이 80과 81 두 포트로 받고, 뒤에는 주문 앱 app1과 예약 앱 app2가 있어요. 두 앱 모두 8080번에서 기다려요.', [S3, S4])],
    final_slug='final-port-proxy',
    description='앞 서버 nginx가 받은 요청을 뒤의 작은 앱 두 개에 다시 보내는 과정을, 양쪽 기록과 실제 응답으로 확인해요.',
    prerequisites=['nginx의 root·listen·nginx -t·reload를 써 봤어요.', 'Compose 서비스 이름으로 다른 컨테이너를 찾을 수 있어요.', 'Docker Desktop을 실행할 수 있어요.'],
    brief=('앞 서버가 받은 요청을 뒤 앱에 다시 보내는 과정을 양쪽 기록으로 확인해요.', '마지막 도전에서 앞 포트 두 개를 각자의 앱에 연결하세요.',
           ['한 앱 앞에 서기', '포트별로 앱 나누기'], '실제 Docker Desktop과 nginx 1.28, busybox 앱을 사용해요. 앱은 PC에 공개하지 않고 앞 서버만 127.0.0.1의 빈 포트에 연결해요.',
           'PC는 web에만 요청했는데, 앱의 기록에는 누가 손님으로 남을까요?'))
LESSON['revision'] = 1
