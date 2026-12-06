"""Nginx 운영 설정 · 느린 앱 앞에서 무엇이 기다리나요 (issue #30 lesson A, #10 하위).

The front NGINX (web) is the only service published on the PC. Small busybox apps answer behind it
through CGI: each app's cgi-bin/index.cgi writes an `X-App` header with its own name, so the fixed
access log records which app answered (`app=`), what every tried app returned (`up=`, e.g.
`up=504, 200` when nginx gave up on one app and asked the next) and how long the request took.
The learner edits site.conf (and health.conf in step 5) and types docker compose and curl in the
real terminal. Grading reads the real nginx access log (`docker logs`), files of the terminal
folder and the running containers. No new player feature: the checks are the ones the issue #29
web-server lessons already use.

Timing is never graded by a stopwatch. A slow app sleeps 3~10 s before it answers and nginx's own
limits are 1~2 s, so the answers differ by status (504 vs 200) or by which app answered, never by a
close time. Buffering is graded by the file plus a real request; the first-byte time is what the
learner reads (`curl -w`), 4 s vs a few ms in the recorded runs.
"""
from compose_terminal import TERMINAL, bash, compose_step, file_text, logs, patch, running, type_command
from d0_cli_intro import NGINX_PIN
from d1_image_container import BUSYBOX
from sql_lab import sql_lesson

NGINX = NGINX_PIN
IMAGES = [NGINX, BUSYBOX]
ADDED_ON = '2026-12-07'
APPROVAL = dict(
    status='approved', mode='delegated_scope', by='오너의 위임 결정(2026-12-06, 이슈 #10 계획 6절)',
    evidence='2026-12-06 오너 결정: 「사람 검토 없이 위임 진행. 검증은 실제 실행 근거로 보고」(이슈 #10 계획 문서 6절, 하위 이슈 #30). '
             '이 PRD와 문제를 사람이 개별 검토했다고 주장하지 않아요.')
DECIDED_BY = '오너 위임: 2026-12-06 #10 분할 계획 결정, 이슈 #30 인프라 심화(분류는 작성자 판단)'
ORIGIN = '이슈 #30 수업 A(#10 분할, 2026-12-06 오너 위임 결정)로 새로 만든 nginx 운영 설정 선택 수업. 웹서버 세 수업의 다음 단계예요.'

# The prepared main configuration: never edited (same_files), read with cat. Like the issue #29
# lessons, site.conf comes through the mounted practice folder and nginx runs as root, because the
# player saves practice files as new 0600 files (see web_common.py).
NGINX_CONF = '''# 준비된 기본 설정이에요. 고치지 않아요.
# 실습 폴더의 파일을 읽을 수 있게 root로 실행해요.
user root;
# 앱을 고르는 순서가 잘 보이게 작업 프로세스는 하나만 둬요.
worker_processes 1;
events {}
http {
    charset utf-8;
    # 요청마다 한 줄: 요청, 받은 상태, 답한 앱, 시도한 앱마다의 상태, 걸린 초
    log_format mq '"$request" status=$status app=$upstream_http_x_app up=$upstream_status time=$request_time';
    access_log /dev/stdout mq;
    # 뒤 앱에 연결이 안 되면 2초 안에 포기해요.
    proxy_connect_timeout 2s;
    # 실습 폴더(/lab)의 site.conf를 읽어요.
    include /lab/site.conf;
}
'''

# Every app copies its prepared CGI files into its own folder and makes them runnable, because the
# player writes practice files without the execute bit.
APP_COMMAND = '["sh", "-c", "cp -r /src/. /srv && chmod -R 755 /srv && exec httpd -f -v -p 8080 -h /srv"]'


def compose(apps):
    text = f'''services:
  web:
    image: {NGINX}
    ports: ["127.0.0.1::80"]
    environment: [NGINX_ENTRYPOINT_QUIET_LOGS=1]
    volumes:
      - ./nginx.conf:/etc/nginx/nginx.conf:ro
      - .:/lab:ro
    healthcheck:
      test: ["CMD", "test", "-s", "/var/run/nginx.pid"]
      interval: 1s
      timeout: 1s
      retries: 20
'''
    for app in apps:
        text += f'''  {app}:
    image: {BUSYBOX}
    # 준비된 작은 앱이에요. 요청마다 cgi-bin/index.cgi가 답해요.
    command: {APP_COMMAND}
    volumes:
      - ./{app}:/src:ro
'''
    return text


def cgi(name, body, wait_before=0):
    """An app page: optional wait before the answer, then the X-App header and the body lines."""
    lines = ['#!/bin/sh']
    if wait_before:
        lines.append(f'# 답을 만드는 데 {wait_before}초 걸려요. 그동안 아무것도 보내지 않아요.')
        lines.append(f'sleep {wait_before}')
    lines += ['# 머리글: 내용 종류와 답한 앱의 이름', 'echo "Content-Type: text/plain; charset=utf-8"', f'echo "X-App: {name}"', 'echo ""']
    lines += body
    return '\n'.join(lines) + '\n'


def hello(name):
    return cgi(name, [f'echo "응답한 앱: {name}"'])


def report(name, seconds):
    return cgi(name, ['echo "보고서 완료: 이번 달 주문 42건"'], wait_before=seconds)


PROGRESS = cgi('progress', ['# 머리글을 보낸 뒤 진행 상황을 2초마다 한 줄씩 보내요.',
                            'echo "1/3 주문 읽는 중"', 'sleep 2', 'echo "2/3 합계 내는 중"', 'sleep 2', 'echo "3/3 완료"'])


def files(site, apps, extra=None):
    return {'compose.yaml': compose(list(apps)), 'nginx.conf': NGINX_CONF, 'site.conf': site,
            **{f'{app}/cgi-bin/index.cgi': page for app, page in apps.items()}, **(extra or {})}


UP = 'docker compose up -d --wait'
TEST = 'docker compose exec web nginx -t'
RELOAD = 'docker compose exec web nginx -s reload'
WEB_LOGS = 'docker compose logs --no-log-prefix --tail 4 web'
STOP2, START2 = 'docker compose stop app2', 'docker compose start app2'
ADDRESS = '$(docker compose port web 80)'


def curl(path='/', head=False):
    flags = '-sSi' if head else '-sS'
    return f'curl {flags} "http://{ADDRESS}{path}"'


TIMED = f'curl -sS -N -w "first=%{{time_starttransfer}}s total=%{{time_total}}s\\n" "http://{ADDRESS}/"'
BACKGROUND = f'curl -sS "http://{ADDRESS}/" > report.txt &'


def line(path='/', status=200, app='app1', up='200'):
    return f'"GET {path} HTTP/1.1" status={status} app={app} up={up} time='


def step(*, editable=('site.conf',), same=('site.conf', 'nginx.conf', 'compose.yaml'), **kw):
    return compose_step(images=IMAGES, editable=list(editable), same_files=list(same), **kw)


# ---------------------------------------------------------------- 1. 앱 두 개에 나누기
SITE1 = '''# 뒤 앱 묶음이에요. nginx가 이 안의 서버를 차례로 골라요.
upstream apps {
    server app1:8080;
}
server {
    listen 80;
    location / {
        proxy_pass http://apps;
    }
}
'''
FIX1 = ('    server app1:8080;\n', '    server app1:8080;\n    server app2:8080;\n')
SITE2 = SITE1.replace(*FIX1)
APPS2 = {'app1': hello('app1'), 'app2': hello('app2')}
S1 = step(
    slug='second-app', title='요청이 app1과 app2에 번갈아 가게 하세요',
    objectives=['upstream 묶음에 서버를 하나 더 적으면 nginx가 요청마다 차례로 다른 앱을 골라요(라운드 로빈).'],
    start=('새 파일로 시작해요. compose.yaml에는 앞 서버 web(nginx)과 같은 앱 두 대 app1·app2가 있어요. PC에 공개된 것은 web의 80번뿐이에요. '
           '두 앱 모두 컨테이너 안의 8080번에서 기다리고, 답할 때 자기 이름을 적어요. 이 문제의 컨테이너는 아직 없어요.'),
    intro=['주문이 늘어 app2를 한 대 더 띄웠어요. 그런데 손님의 요청은 모두 app1만 받아요.',
           'site.conf의 upstream 묶음을 고쳐 두 앱이 요청을 나눠 받게 하세요.'],
    know=('`upstream apps { … }`는 뒤 앱 주소를 모은 묶음이에요. `proxy_pass http://apps;`는 요청을 이 묶음에 보내요. '
          '묶음에 서버가 여럿이면 nginx는 요청마다 다음 서버를 차례로 골라요. 이 방식을 라운드 로빈(round robin)이라고 해요. '
          'web의 기록 한 줄에서 `app=`은 답한 앱의 이름, `up=`은 시도한 앱이 준 상태, `time=`은 걸린 초예요.'),
    files=files(SITE1, APPS2), solution_files={'site.conf': SITE2},
    setup=[UP], commands=[TEST, RELOAD, curl('/?n=1'), curl('/?n=2'), WEB_LOGS],
    todo=[type_command(UP, 'web·app1·app2가 준비될 때까지 기다리세요.'),
          type_command(curl('/?n=1'), '어느 앱이 답했는지 읽으세요.'),
          type_command(curl('/?n=2'), '이번에도 같은 앱인지 읽으세요.'),
          '편집기의 site.conf에서 upstream 묶음의 app1 줄 아래에 app2:8080 서버 줄을 더하세요.',
          type_command(TEST, '문법 검사 결과를 읽으세요.'),
          type_command(RELOAD, '설정을 다시 읽게 하세요.'),
          type_command(curl('/?n=1'), '어느 앱이 답했는지 읽으세요.'),
          type_command(curl('/?n=2'), '이번에는 어느 앱인지 읽으세요.'),
          type_command(WEB_LOGS, '기록의 app= 값을 비교하세요.')],
    checks=[running('web'), running('app1'), running('app2'), logs('web', 'status=200 app=app1', 'status=200 app=app2')],
    success='지금 site.conf로 web이 요청을 app1과 app2에 번갈아 보냈고, 기록에 두 앱의 이름이 모두 남았어요.',
    complexity=dict(prior='리버스 프록시로 앞 서버가 뒤 앱 하나에 요청을 보냈어요.',
                    new='upstream 묶음과 라운드 로빈: 요청마다 다음 앱을 골라요.',
                    changed='upstream 묶음의 서버 줄', evidence='응답 본문과 web 기록의 app= 값', lines=1, services=0),
    narration=[
        ('say', '두 번째 앱을 띄웠는데 요청이 app1에만 가는 문제예요.', 'text:그런데 손님의 요청은 모두 app1만 받아요.'),
        bash(UP, 'web과 두 앱을 실행하고 준비를 기다려요.', wait=300),
        ('say', 'web과 두 앱이 준비됐어요.', TERMINAL),
        bash(curl('/?n=1'), '첫 요청을 보내요.'),
        ('say', 'app1이 답했어요.', TERMINAL),
        bash(curl('/?n=2'), '두 번째 요청을 보내요.'),
        ('say', '이번에도 app1이에요. app2는 놀고 있어요.', TERMINAL),
        ('say', '묶음 안에 서버가 app1 하나뿐이에요.', 'code:server app1:8080;'),
        patch('site.conf', *FIX1, 'app1 줄 아래에 app2 줄을 더해요.'),
        bash(TEST, 'app2를 더한 설정을 검사해요.'),
        ('say', '문법이 맞아요.', TERMINAL),
        bash(RELOAD, 'nginx가 새 묶음을 읽게 해요.'),
        ('say', '신호를 보냈어요.', TERMINAL),
        bash(curl('/?n=1'), '다시 첫 요청을 보내요.'),
        ('say', 'app1이 답했어요.', TERMINAL),
        bash(curl('/?n=2'), '두 번째 요청을 보내요.'),
        ('say', '이번에는 app2가 답했어요.', TERMINAL),
        bash(WEB_LOGS, 'web의 기록을 읽어요.'),
        ('say', '마지막 두 줄의 app=이 app1, app2로 번갈아 나와요.', TERMINAL),
        ('say', '조심하세요. server 줄을 upstream 밖에 쓰면 안 돼요. 묶음 괄호 안에 둬야 해요.', 'code:upstream apps {')],
    review={'조심하세요. server 줄을 upstream 밖에 쓰면 안 돼요. 묶음 괄호 안에 둬야 해요.':
            'server라는 같은 이름이 앱 주소 줄과 사이트 블록에 함께 쓰여 헷갈리기 쉬워요. 괄호 밖에 두면 nginx -t가 거절해요.'},
    accepts=[([('    server app2:8080;\n', '    server app2:8080 weight=1;\n')], '가중치 1을 적어도 같은 차례예요.')],
    rejects=[([('    server app2:8080;\n', '    server app1:8080;\n')], 'app1을 두 번 적으면 요청은 여전히 app1만 받아요.')])

# ---------------------------------------------------------------- 2. 한쪽을 내릴 때
FIX2 = ('    server app2:8080;\n', '    server app2:8080 down;\n')
SITE2_DOWN = SITE2.replace(*FIX2)
S2 = step(
    slug='planned-down', title='점검할 app2로는 요청을 보내지 않게 하세요',
    objectives=['멈춘 앱으로 간 요청은 연결을 기다리다 다른 앱으로 다시 가요. 내릴 앱을 down으로 표시하면 아무도 기다리지 않아요.'],
    start=('새 파일로 시작해요. site.conf는 앞 문제의 정답과 같아서 app1·app2가 번갈아 받아요. '
           '이 문제의 컨테이너는 아직 없어요.'),
    intro=['app2를 점검하려고 잠시 멈출 거예요. 멈춰도 손님은 계속 답을 받을까요? 받는다면 얼마나 기다릴까요?',
           '멈추기 전에 app2를 묶음에서 빼 두어 손님이 기다리지 않게 하세요.'],
    know=('준비된 nginx.conf는 앱 연결을 2초까지 기다려요. 그 안에 연결되지 않은 요청은 묶음의 다음 앱에 다시 보내요. '
          '기록의 `up=504, 200`은 처음 고른 앱이 504(시간 초과), 다시 보낸 앱이 200이라는 뜻이에요. '
          '`server app2:8080 down;`의 down은 「이 서버는 내렸어요」라는 표시예요. '
          'nginx는 down이어도 시작·reload 때 app2라는 이름을 IP로 바꿔 둬요. 그래서 app2가 켜져 있을 때 reload해요.'),
    files=files(SITE2, APPS2), solution_files={'site.conf': SITE2_DOWN},
    setup=[UP], commands=[TEST, RELOAD, STOP2, curl('/?n=3'), curl('/?n=4'), WEB_LOGS],
    todo=[type_command(UP, '세 서비스가 준비될 때까지 기다리세요.'),
          type_command(STOP2, 'app2를 멈추세요.'),
          type_command(curl('/?n=1'), '답한 앱을 읽으세요.'),
          type_command(curl('/?n=2'), '이번 요청이 얼마나 걸리는지 느껴 보세요.'),
          type_command(WEB_LOGS, '마지막 줄의 up=과 time= 값을 읽으세요.'),
          type_command(START2, 'app2를 다시 켜세요.'),
          '편집기의 site.conf에서 app2 서버 줄 끝의 세미콜론 앞에 ` down`을 더하세요.',
          type_command(TEST, '문법 검사 결과를 읽으세요.'),
          type_command(RELOAD, '설정을 다시 읽게 하세요.'),
          type_command(STOP2, 'app2를 다시 멈추세요.'),
          type_command(curl('/?n=3'), '답한 앱을 읽으세요.'),
          type_command(curl('/?n=4'), '이번에는 바로 오는지 보세요.'),
          type_command(WEB_LOGS, '?n=4 줄의 up=과 time= 값을 읽으세요.')],
    checks=[running('web'), running('app1'), logs('web', line('/?n=4'))],
    success='지금 site.conf로 app2를 내린 채 보낸 요청이 다시 보내기 없이 app1에서 바로 200을 받았어요.',
    complexity=dict(prior='upstream 묶음이 요청을 app1·app2에 번갈아 보냈어요.',
                    new='멈춘 앱으로 간 요청의 재시도(up=504, 200)와 down 표시',
                    changed='app2 서버 줄의 down 표시', evidence='기록의 up= 값과 time= 값', lines=1, services=0),
    narration=[
        ('say', 'app2를 멈출 때 손님이 기다리지 않게 하는 문제예요.', 'text:멈추기 전에 app2를 묶음에서 빼 두어'),
        bash(UP, '세 서비스를 실행해요.', wait=300),
        ('say', '세 서비스가 준비됐어요.', TERMINAL),
        bash(STOP2, '먼저 아무것도 고치지 않고 app2를 멈춰요.'),
        ('say', 'app2가 멈췄어요.', TERMINAL),
        bash(curl('/?n=1'), '첫 요청을 보내요.'),
        ('say', 'app1이 바로 답했어요.', TERMINAL),
        bash(curl('/?n=2'), '두 번째 요청을 보내요. 차례는 app2예요.'),
        ('say', '2초쯤 걸려 app1의 답이 왔어요.', TERMINAL),
        bash(WEB_LOGS, '기록을 읽어요.'),
        ('say', '?n=2 줄이 up=504, 200이고 time=2초예요.', TERMINAL),
        ('say', 'app2를 2초 기다리다 포기하고 app1에 다시 보냈어요.', TERMINAL),
        bash(START2, '설정을 바꾸기 전에 app2를 다시 켜요.'),
        ('say', 'app2가 다시 켜졌어요.', TERMINAL),
        ('say', '이 줄에 내렸다는 표시를 붙여요.', 'code:server app2:8080;'),
        patch('site.conf', *FIX2, 'app2 줄에 down을 더해요.'),
        bash(TEST, 'down을 붙인 설정을 검사해요.'),
        ('say', '문법이 맞아요.', TERMINAL),
        bash(RELOAD, 'app2가 켜져 있을 때 반영해요.'),
        ('say', '신호를 보냈어요.', TERMINAL),
        bash(STOP2, '이제 app2를 멈춰요.'),
        ('say', 'app2가 멈췄어요.', TERMINAL),
        bash(curl('/?n=3'), '요청을 보내요.'),
        ('say', 'app1이 답했어요.', TERMINAL),
        bash(curl('/?n=4'), '한 번 더 보내요.'),
        ('say', '이번에는 바로 app1이 답했어요.', TERMINAL),
        bash(WEB_LOGS, '기록을 읽어요.'),
        ('say', '?n=4 줄이 up=200 하나뿐이고 바로 끝났어요.', TERMINAL),
        ('say', '조심하세요. 연결 대기 시간만 줄여도 첫 시도는 남아요. 내릴 앱은 묶음에서 빼요.', 'text:그 안에 연결되지 않은 요청은 묶음의 다음 앱에 다시 보내요.')],
    review={'조심하세요. 연결 대기 시간만 줄여도 첫 시도는 남아요. 내릴 앱은 묶음에서 빼요.':
            'proxy_connect_timeout을 1초로 줄이는 답은 기다림을 줄일 뿐 멈춘 app2를 여전히 먼저 시도해요. 기록된 오답과 같아요.'},
    accepts=[([(' down;', ' backup;')], '예비(backup)로 두어도 app1이 살아 있는 동안 app2를 시도하지 않아요.'),
             ([('    server app2:8080 down;\n', '')], 'app2 줄을 지워도 묶음에서 빠져요.')],
    rejects=[([('    server app2:8080 down;\n', '    server app2:8080;\n'),
               ('        proxy_pass http://apps;\n', '        proxy_pass http://apps;\n        proxy_connect_timeout 1s;\n')],
              '연결 대기를 1초로 줄여도 멈춘 app2를 먼저 시도해 up=504, 200이 남아요.')])

# ---------------------------------------------------------------- 3. 느린 앱과 읽기 시간 제한
SITE3 = '''server {
    listen 80;
    location / {
        proxy_pass http://report:8080;
        # 앱이 답을 보내 주기를 기다리는 최대 시간이에요.
        proxy_read_timeout 1s;
    }
}
'''
FIX3 = ('proxy_read_timeout 1s;', 'proxy_read_timeout 10s;')
APPS3 = {'report': report('report', 3)}
S3 = step(
    slug='read-timeout', title='3초 걸리는 보고서가 504 대신 완성본을 받게 하세요',
    objectives=['nginx는 앱이 답을 보내기를 proxy_read_timeout까지만 기다려요. 넘으면 앱이 아직 일하는 중이어도 손님에게 504를 보내요.'],
    start=('새 파일로 시작해요. 뒤에는 보고서 앱 report 한 대가 있어요. report는 답을 만드는 데 3초 걸려요. '
           'site.conf에는 누군가 읽기 대기 시간을 1초로 적어 두었어요. 이 문제의 컨테이너는 아직 없어요.'),
    intro=['보고서를 요청하면 504 Gateway Time-out이 와요. report 앱은 고장 나지 않았어요.',
           '앱이 일을 마칠 때까지 nginx가 기다리게 하세요. 10초면 충분해요.'],
    know=('`proxy_read_timeout`은 앱에 요청을 보낸 뒤 답을 받기까지 기다리는 최대 시간이에요. 기본값은 60초예요. '
          '`proxy_connect_timeout`은 앱과 연결을 맺기까지 기다리는 시간이라 서로 달라요. '
          '504는 앞 서버가 뒤 앱을 기다리다 포기했다는 상태 코드예요.'),
    files=files(SITE3, APPS3), solution_files={'site.conf': SITE3.replace(*FIX3)},
    setup=[UP], commands=[TEST, RELOAD, curl(head=True), WEB_LOGS],
    todo=[type_command(UP, 'web과 report가 준비될 때까지 기다리세요.'),
          type_command(curl(head=True), '상태 줄을 읽으세요.'),
          type_command(WEB_LOGS, '기록의 status=와 time= 값을 읽으세요.'),
          '편집기의 site.conf에서 proxy_read_timeout 값을 10초(`10s`)로 바꾸세요.',
          type_command(TEST, '문법 검사 결과를 읽으세요.'),
          type_command(RELOAD, '설정을 다시 읽게 하세요.'),
          type_command(curl(head=True), '3초쯤 뒤 온 상태 줄과 본문을 읽으세요.'),
          type_command(WEB_LOGS, '기록의 time= 값을 읽으세요.')],
    checks=[running('web'), running('report'), logs('web', line(app='report'))],
    success='지금 site.conf로 web이 3초 걸리는 report의 답을 기다렸고, 손님은 200과 보고서를 받았어요.',
    complexity=dict(prior='멈춘 앱으로 간 요청이 연결 시간 초과(504) 뒤 다른 앱으로 갔어요.',
                    new='읽기 시간 제한(proxy_read_timeout): 연결된 앱의 답을 얼마나 기다릴지',
                    changed='proxy_read_timeout 값', evidence='상태 줄과 기록의 status=·time=', lines=1, services=0),
    narration=[
        ('say', '고장 나지 않은 보고서 앱인데 504가 오는 문제예요.', 'text:report 앱은 고장 나지 않았어요.'),
        bash(UP, 'web과 report를 실행해요.', wait=300),
        ('say', 'web과 report가 준비됐어요.', TERMINAL),
        bash(curl(head=True), '보고서를 요청해요.'),
        ('say', '504 Gateway Time-out이 왔어요.', TERMINAL),
        bash(WEB_LOGS, '기록을 읽어요.'),
        ('say', 'status=504이고 time=1초예요. 1초 만에 포기했어요.', TERMINAL),
        ('say', 'report는 3초가 필요한데 1초만 기다렸어요.', 'code:proxy_read_timeout 1s;'),
        patch('site.conf', *FIX3, '기다리는 시간을 10초로 늘려요.'),
        bash(TEST, '늘린 대기 시간을 검사해요.'),
        ('say', '문법이 맞아요.', TERMINAL),
        bash(RELOAD, '새 설정을 반영해요.'),
        ('say', '신호를 보냈어요.', TERMINAL),
        bash(curl(head=True), '같은 요청을 다시 보내요.'),
        ('say', '200 OK와 보고서 완료가 왔어요.', TERMINAL),
        bash(WEB_LOGS, '기록을 다시 읽어요.'),
        ('say', '마지막 줄이 status=200, time=3초예요.', TERMINAL),
        ('say', '조심하세요. 504라고 연결 대기 시간을 늘리면 안 돼요. 연결은 이미 됐고 답을 기다린 거예요.', 'text:서로 달라요.')],
    review={'조심하세요. 504라고 연결 대기 시간을 늘리면 안 돼요. 연결은 이미 됐고 답을 기다린 거예요.':
            '앞 문제의 504는 연결 시간 초과였어요. 같은 504라 proxy_connect_timeout을 늘리기 쉬운데, 그 답은 기록된 오답으로 거절돼요.'},
    accepts=[([('        # 앱이 답을 보내 주기를 기다리는 최대 시간이에요.\n        proxy_read_timeout 10s;\n', '')],
              '줄을 지우면 기본값 60초를 기다려요. 3초짜리 보고서는 받아요.'),
             ([('proxy_read_timeout 10s;', 'proxy_read_timeout 5s;')], '5초도 3초보다 길어요.')],
    rejects=[([('proxy_read_timeout 10s;', 'proxy_read_timeout 1s;\n        proxy_connect_timeout 10s;')],
              '연결 대기 시간을 늘려도 답을 1초만 기다려 504예요.'),
             ([('proxy_read_timeout 10s;', 'proxy_read_timeout 2s;')], '2초는 3초보다 짧아 여전히 504예요.')])

# ---------------------------------------------------------------- 4. 버퍼링: 다 받고 보낼지, 받는 대로 보낼지
SITE4 = '''server {
    listen 80;
    location / {
        proxy_pass http://progress:8080;
    }
}
'''
FIX4 = ('        proxy_pass http://progress:8080;\n',
        '        proxy_pass http://progress:8080;\n        proxy_buffering off;\n')
APPS4 = {'progress': PROGRESS}
S4 = step(
    slug='progress-buffering', title='진행 상황 줄이 만들어지는 대로 도착하게 하세요',
    objectives=['nginx는 기본으로 앱의 답을 버퍼에 모아 보내요(버퍼링). 끄면 앱이 보낸 조각을 받는 대로 손님에게 넘겨요.'],
    start=('새 파일로 시작해요. 뒤에는 진행 상황 앱 progress가 있어요. progress는 머리글을 바로 보내고, 진행 줄을 2초마다 하나씩 보내요. '
           '모두 보내는 데 4초 걸려요. 이 문제의 컨테이너는 아직 없어요.'),
    intro=['진행 상황 화면인데 손님은 4초 동안 아무것도 못 보다가 세 줄을 한꺼번에 받아요.',
           '앱이 보낸 줄이 바로 도착하게 하세요. 모든 줄이 오는 데 걸리는 시간은 그대로여도 돼요.'],
    know=('nginx의 `proxy_buffering`은 기본으로 켜져 있어요. 켜져 있으면 앱의 답을 버퍼(임시 저장 공간)에 받아 모은 뒤 손님에게 보내요. '
          '`proxy_buffering off;`는 이 location에서 받는 대로 바로 보내라는 뜻이에요. '
          'curl의 `-N`은 curl 자신도 모으지 말고 바로 보여 달라는 옵션이에요. '
          '`-w`는 끝난 뒤 시간을 적어요. `first=`는 첫 바이트가 도착한 초, `total=`은 다 받은 초예요.'),
    files=files(SITE4, APPS4), solution_files={'site.conf': SITE4.replace(*FIX4)},
    setup=[UP], commands=[TEST, RELOAD, TIMED, WEB_LOGS],
    todo=[type_command(UP, 'web과 progress가 준비될 때까지 기다리세요.'),
          type_command(TIMED, '줄이 나타나는 모습과 first=·total= 값을 읽으세요.'),
          '편집기의 site.conf에서 proxy_pass 줄 아래에 버퍼링을 끄는 `proxy_buffering off;` 줄을 더하세요.',
          type_command(TEST, '문법 검사 결과를 읽으세요.'),
          type_command(RELOAD, '설정을 다시 읽게 하세요.'),
          type_command(TIMED, '이번에는 줄이 나타나는 모습과 first=·total= 값을 비교하세요.'),
          type_command(WEB_LOGS, '기록의 time= 값을 읽으세요.')],
    checks=[running('web'), running('progress'),
            file_text('site.conf', has=['proxy_buffering off;'], lacks=['# proxy_buffering', '#proxy_buffering']),
            logs('web', line(app='progress'))],
    success='지금 site.conf로 progress 위치의 버퍼링을 껐고, 같은 요청이 실제로 200으로 끝났어요.',
    complexity=dict(prior='nginx가 느린 앱의 답을 proxy_read_timeout까지 기다렸어요.',
                    new='프록시 버퍼링: 다 모아 보내기와 받는 대로 보내기',
                    changed='location의 proxy_buffering', evidence='curl의 first=·total=와 줄이 나타나는 모습', lines=1, services=0),
    narration=[
        ('say', '진행 줄이 한꺼번에 늦게 도착하는 문제예요.', 'text:세 줄을 한꺼번에 받아요.'),
        bash(UP, 'web과 progress를 실행해요.', wait=300),
        ('say', 'web과 progress가 준비됐어요.', TERMINAL),
        bash(TIMED, '첫 바이트와 끝의 시간을 재며 요청해요.'),
        ('say', '세 줄이 한꺼번에 나왔어요.', TERMINAL),
        ('say', 'first=와 total=이 둘 다 4초쯤이에요.', TERMINAL),
        ('say', 'nginx가 버퍼에 다 모은 뒤 보냈어요.', 'code:proxy_pass http://progress:8080;'),
        patch('site.conf', *FIX4, '이 location의 버퍼링을 꺼요.'),
        bash(TEST, '버퍼링을 끈 설정을 검사해요.'),
        ('say', '문법이 맞아요.', TERMINAL),
        bash(RELOAD, '새 설정을 반영해요.'),
        ('say', '신호를 보냈어요.', TERMINAL),
        bash(TIMED, '같은 요청을 다시 보내요.'),
        ('say', '이번에는 줄이 2초 간격으로 하나씩 나왔어요.', TERMINAL),
        ('say', 'first=는 0초대, total=은 여전히 4초쯤이에요.', TERMINAL),
        bash(WEB_LOGS, '기록을 읽어요.'),
        ('say', '두 요청 모두 status=200, time=4초예요.', TERMINAL),
        ('say', '조심하세요. 버퍼링을 끈다고 앱이 빨라지지 않아요. 도착하는 때만 달라져요.', 'text:모든 줄이 오는 데 걸리는 시간은 그대로여도 돼요.')],
    review={'조심하세요. 버퍼링을 끈다고 앱이 빨라지지 않아요. 도착하는 때만 달라져요.':
            'first=만 줄고 total=은 같다는 실제 출력과 연결해요. 읽기 대기 시간을 줄이면 빨라진다고 오해한 답(1초)은 줄 사이 2초를 못 기다려 거절돼요.'},
    accepts=[([('    listen 80;\n', '    listen 80;\n    proxy_buffering off;\n'),
               ('        proxy_buffering off;\n', '')], 'server 블록 전체에서 꺼도 이 location에 적용돼요.')],
    rejects=[([('        proxy_buffering off;\n', '        proxy_read_timeout 1s;\n')],
              '읽기 대기를 1초로 줄이면 줄 사이 2초를 못 기다려 답이 잘려요. 버퍼링도 그대로예요.'),
             ([('        proxy_buffering off;\n', '        proxy_buffer_size 1k;\n')],
              '버퍼 크기를 줄여도 버퍼링은 켜져 있어요.')])

# ---------------------------------------------------------------- 5. 검사하고 반영하기, 진행 중인 요청
SITE5 = '''server {
    listen 80;
    location / {
        proxy_pass http://report:8080;
        proxy_read_timeout 30s;
    }
    # 고칠 곳: 동료가 만든 health.conf를 여기에 넣을 거예요.
}
'''
FIX5A = ('    # 고칠 곳: 동료가 만든 health.conf를 여기에 넣을 거예요.\n', '    include /lab/health.conf;\n')
HEALTH5 = '''# 동료가 만든 상태 확인 주소예요. 앱에 묻지 않고 web이 직접 답해요.
location = /health {
    retrun 200 "web ok\\n";
}
'''
FIX5B = ('    retrun 200', '    return 200')
APPS5 = {'report': report('report', 10)}
S5 = step(
    slug='test-then-reload', title='긴 보고서를 받는 중에 상태 확인 주소를 반영하세요',
    objectives=['nginx -t로 틀린 설정을 반영 전에 막아요. reload는 새 설정으로 바꾸면서 이미 받던 요청은 끝까지 보내요.'],
    start=('새 파일로 시작해요. 뒤의 report는 보고서를 만드는 데 10초 걸려요. 편집기에는 site.conf와 동료가 만든 health.conf가 있어요. '
           'health.conf는 아직 site.conf에 들어가지 않았어요. 이 문제의 컨테이너는 아직 없어요.'),
    intro=['손님이 10초짜리 보고서를 받는 중에 /health 주소를 새로 열어야 해요.',
           '동료의 health.conf를 site.conf에 넣고, 검사를 통과한 뒤 반영하세요. 받던 보고서가 끊기면 안 돼요.'],
    know=('`include /lab/health.conf;`는 그 자리에 다른 파일의 내용을 넣으라는 뜻이에요. '
          '`location = /health`는 주소가 정확히 /health일 때만 맞아요. `return 200 "…";`는 앱에 묻지 않고 바로 답해요. '
          '`nginx -s reload`는 새 설정을 읽은 새 작업 프로세스를 띄우고, 옛 작업 프로세스는 받던 요청을 끝낸 뒤 멈춰요. '
          'Bash에서 명령 끝의 `&`는 그 명령을 뒤에서 실행하라는 뜻이고, `wait`는 뒤의 명령이 끝날 때까지 기다려요.'),
    editable=['site.conf', 'health.conf'], same=['site.conf', 'health.conf', 'nginx.conf', 'compose.yaml'],
    files=files(SITE5, APPS5, {'health.conf': HEALTH5}),
    solution_files={'site.conf': SITE5.replace(*FIX5A), 'health.conf': HEALTH5.replace(*FIX5B)},
    setup=[UP], commands=[TEST, BACKGROUND, RELOAD, curl('/health'), 'wait', 'cat report.txt', WEB_LOGS],
    todo=[type_command(UP, 'web과 report가 준비될 때까지 기다리세요.'),
          '편집기의 site.conf에서 「고칠 곳」 주석 줄을 `include /lab/health.conf;` 줄로 바꾸세요.',
          type_command(TEST, '검사가 가리키는 파일과 줄을 읽으세요.'),
          '편집기의 health.conf에서 검사가 가리킨 지시어의 철자를 고치세요.',
          type_command(TEST, '이번에는 검사가 통과하는지 읽으세요.'),
          type_command(BACKGROUND, '보고서 요청을 뒤에서 시작해요. 10초 안에 다음 명령을 입력하세요.'),
          type_command(RELOAD, '보고서를 받는 중에 새 설정을 반영하세요.'),
          type_command(curl('/health'), '새 주소의 답을 읽으세요.'),
          type_command('wait', '뒤의 보고서 요청이 끝날 때까지 기다리세요.'),
          type_command('cat report.txt', '받은 보고서가 완성본인지 읽으세요.'),
          type_command(WEB_LOGS, '보고서 줄의 status=와 time= 값을 읽으세요.')],
    checks=[running('web'), file_text('report.txt', has=['보고서 완료']),
            logs('web', line('/health', app='-', up='-'), line(app='report'))],
    success='검사를 통과한 설정을 반영했고, /health가 web의 답을 받았으며, 반영 중에 받던 10초짜리 보고서도 200으로 끝까지 왔어요.',
    complexity=dict(prior='nginx -t로 문법을 검사하고 reload로 반영했어요(웹서버 수업).',
                    new='reload 중에도 이미 받던 요청은 끝까지 가요. include한 파일의 오류도 nginx -t가 찾아요.',
                    changed='site.conf의 include 줄과 health.conf의 철자', evidence='nginx -t의 오류 줄, report.txt, 기록의 time=', lines=2, services=0),
    narration=[
        ('say', '긴 요청을 끊지 않고 새 설정을 반영하는 문제예요.', 'text:받던 보고서가 끊기면 안 돼요.'),
        bash(UP, 'web과 report를 실행해요.', wait=300),
        ('say', '두 서비스가 준비됐어요.', TERMINAL),
        ('say', '이 주석 자리에 동료의 파일을 넣어요.', 'code:# 고칠 곳: 동료가 만든 health.conf를 여기에 넣을 거예요.'),
        patch('site.conf', *FIX5A, 'include 줄로 바꿔요.'),
        bash(TEST, '반영하기 전에 검사해요.', fails=True),
        ('say', 'health.conf 3번째 줄의 retrun을 모른다고 해요.', TERMINAL),
        ('say', 'return의 철자가 틀렸어요.', TERMINAL),
        patch('health.conf', *FIX5B, '철자를 return으로 고쳐요.'),
        bash(TEST, '다시 검사해요.'),
        ('say', '이번에는 test is successful이에요.', TERMINAL),
        bash(BACKGROUND, '10초짜리 보고서 요청을 뒤에서 시작해요.'),
        ('say', '작업 번호가 나왔어요. 보고서는 아직 오는 중이에요.', TERMINAL),
        bash(RELOAD, '받는 중에 새 설정을 반영해요.'),
        ('say', '신호를 보냈어요.', TERMINAL),
        bash(curl('/health'), '새 주소에 요청해요.'),
        ('say', 'web ok가 바로 왔어요. 새 설정이 쓰이고 있어요.', TERMINAL),
        bash('wait', '뒤의 보고서 요청이 끝날 때까지 기다려요.', wait=60),
        ('say', '뒤의 작업이 끝났어요.', TERMINAL),
        bash('cat report.txt', '받은 보고서를 읽어요.'),
        ('say', '보고서 완료까지 다 받았어요.', TERMINAL),
        bash(WEB_LOGS, '기록을 읽어요.'),
        ('say', '보고서 줄이 status=200, time=10초예요. 끊기지 않았어요.', TERMINAL),
        ('say', '조심하세요. 동료 파일이라고 검사를 건너뛰면 안 돼요. 넣은 파일도 nginx -t가 함께 읽어요.', 'text:검사를 통과한 뒤 반영하세요.')],
    review={'조심하세요. 동료 파일이라고 검사를 건너뛰면 안 돼요. 넣은 파일도 nginx -t가 함께 읽어요.':
            '실제 nginx -t 출력이 health.conf:3의 retrun을 짚어요. 넣은 파일도 검사 대상이라는 말과 맞아요. 철자를 고치지 않은 답은 기록된 오답으로 거절돼요.'},
    accepts=[([('    return 200 "web ok\\n";', '    default_type text/plain;\n    return 200 "web ok\\n";')], '내용 종류를 함께 적어도 web이 직접 답해요.')],
    rejects=[([FIX5B[::-1]], '철자를 고치지 않으면 nginx -t가 실패해 반영할 수 없어요.'),
             ([('location = /health {\n    return 200 "web ok\\n";\n}\n', '')],
              'health 블록을 지우면 /health도 report로 가서 10초 뒤 보고서가 와요.')])

# ---------------------------------------------------------------- 6. 최종 도전
SITE6 = '''upstream apps {
    server app1:8080;
    server app2:8080;
}
server {
    listen 80;
    location / {
        proxy_pass http://apps;
        proxy_read_timeout 1s;
    }
}
'''
FIX6A = ('    server app2:8080;\n', '    server app2:8080 down;\n')
FIX6B = ('proxy_read_timeout 1s;', 'proxy_read_timeout 10s;')
APPS6 = {'app1': report('app1', 3), 'app2': report('app2', 3)}
S6 = step(
    slug='final-slow-reports', title='점검 중에도 보고서가 제대로 오게 두 곳을 고치세요',
    objectives=['기록의 status=·up=·time=으로 기다린 쪽(연결인지 답인지)을 구별해, 점검할 앱 표시와 읽기 대기 시간을 함께 맞춰요.'],
    start=('새 파일로 시작해요. 보고서 앱 app1·app2가 묶음에 있고, 둘 다 보고서를 만드는 데 3초 걸려요. '
           'app2는 곧 점검으로 멈출 거예요. site.conf에는 고칠 곳 두 군데가 있어요. 이 문제의 컨테이너는 아직 없어요.'),
    intro=['app2를 멈춘 동안 보낸 두 번째 보고서 요청이 바로 app1에서 200으로 와야 해요.',
           '지금은 504가 오거나 멈춘 app2를 먼저 기다려요. 기록을 읽고 두 원인을 모두 고치세요.'],
    know=('기록의 `up=`에 값이 둘이면 nginx가 앞의 앱을 포기하고 다음 앱에 다시 보냈다는 뜻이에요. '
          '연결 대기는 2초로 고정돼 있어요. 답을 기다리는 시간은 site.conf의 proxy_read_timeout이에요.'),
    files=files(SITE6, APPS6), solution_files={'site.conf': SITE6.replace(*FIX6A).replace(*FIX6B)},
    setup=[UP], commands=[TEST, RELOAD, STOP2, curl('/?n=1'), curl('/?n=2'), WEB_LOGS],
    todo=[type_command(UP, '세 서비스가 준비될 때까지 기다리세요.'),
          type_command(STOP2, 'app2를 멈추세요.'),
          type_command(curl('/?n=1', head=True), '상태 줄을 읽으세요.'),
          type_command(WEB_LOGS, '기록의 status=·up=·time= 값을 읽으세요.'),
          type_command(START2, 'app2를 다시 켜세요.'),
          '편집기의 site.conf에서 두 원인을 찾아 고치세요.',
          type_command(TEST, '문법 검사 결과를 읽으세요.'),
          type_command(RELOAD, 'app2가 켜져 있을 때 설정을 반영하세요.'),
          type_command(STOP2, 'app2를 멈추세요.'),
          type_command(curl('/?n=1'), '받은 보고서를 읽으세요.'),
          type_command(curl('/?n=2'), '두 번째 보고서를 읽으세요.'),
          type_command(WEB_LOGS, '?n=2 줄의 status=·app=·up= 값을 읽으세요.')],
    checks=[running('web'), running('app1'), logs('web', line('/?n=2'))],
    success='app2를 멈춘 동안 보낸 두 번째 보고서가 다시 보내기 없이 app1에서 3초 만에 200으로 왔어요.',
    complexity=dict(prior='down 표시, 읽기 대기 시간, 기록의 up= 값을 각각 다뤘어요.',
                    new='',
                    changed='app2 서버 줄과 proxy_read_timeout', evidence='기록의 status=·up=·time=', lines=2, services=0),
    narration=[
        ('say', '점검 중에 보고서가 제대로 오게 두 곳을 고치는 문제예요.', 'text:기록을 읽고 두 원인을 모두 고치세요.'),
        bash(UP, '세 서비스를 실행해요.', wait=300),
        ('say', 'web과 보고서 앱 둘이 준비됐어요.', TERMINAL),
        bash(STOP2, 'app2를 멈춰요.'),
        ('say', 'app2가 멈췄어요.', TERMINAL),
        bash(curl('/?n=1', head=True), '보고서를 요청해요.'),
        ('say', '504 Gateway Time-out이 왔어요.', TERMINAL),
        bash(WEB_LOGS, '기록을 읽어요.'),
        ('say', 'up=에 504가 둘이에요. 두 앱 모두 실패했어요.', TERMINAL),
        ('say', 'app1은 답을 1초만 기다려서, app2는 멈춰서예요.', TERMINAL),
        bash(START2, '설정을 바꾸기 전에 app2를 다시 켜요.'),
        ('say', 'app2가 다시 켜졌어요.', TERMINAL),
        ('say', '먼저 점검할 app2를 내린다고 표시해요.', 'code:server app2:8080;'),
        patch('site.conf', *FIX6A, 'app2 줄에 down을 더해요.'),
        ('say', '다음은 3초 걸리는 보고서를 기다리게 해요.', 'code:proxy_read_timeout 1s;'),
        patch('site.conf', *FIX6B, '읽기 대기를 10초로 늘려요.'),
        bash(TEST, '바꾼 설정을 검사해요.'),
        ('say', '문법이 맞아요.', TERMINAL),
        bash(RELOAD, 'app2가 켜져 있을 때 반영해요.'),
        ('say', '신호를 보냈어요.', TERMINAL),
        bash(STOP2, '이제 app2를 멈춰요.'),
        ('say', 'app2가 멈췄어요.', TERMINAL),
        bash(curl('/?n=1'), '보고서를 요청해요.'),
        ('say', '3초 뒤 보고서 완료가 왔어요.', TERMINAL),
        bash(curl('/?n=2'), '두 번째 보고서를 요청해요.'),
        ('say', '이번에도 3초 뒤 보고서가 왔어요.', TERMINAL),
        bash(WEB_LOGS, '기록을 읽어요.'),
        ('say', '?n=2 줄이 app=app1, up=200, time=3초예요.', TERMINAL),
        ('say', '조심하세요. 한 곳만 고치면 504가 남거나 app2를 2초 더 기다려요. 두 값을 모두 읽어요.', 'text:지금은 504가 오거나 멈춘 app2를 먼저 기다려요.')],
    review={'조심하세요. 한 곳만 고치면 504가 남거나 app2를 2초 더 기다려요. 두 값을 모두 읽어요.':
            '한 원인을 고친 뒤 다른 원인을 놓치기 쉬워요. 각 원인만 고친 두 답이 기록된 오답으로 거절돼요.'},
    accepts=[([(' down;', ' backup;')], '예비(backup)로 두어도 app1이 살아 있는 동안 app2를 시도하지 않아요.'),
             ([('proxy_read_timeout 10s;', 'proxy_read_timeout 5s;')], '5초도 3초짜리 보고서를 기다려요.')],
    rejects=[([FIX6B[::-1]], '읽기 대기가 1초면 app1의 3초짜리 보고서도 504예요.'),
             ([FIX6A[::-1]], 'app2를 내리지 않으면 두 번째 요청이 멈춘 app2를 2초 기다린 뒤 app1으로 가요(up=504, 200).')])

SOURCES = [
    ('https://nginx.org/en/docs/http/ngx_http_upstream_module.html',
     'upstream 묶음의 서버는 기본으로 차례(가중치 라운드 로빈)로 골라요. down은 그 서버를 쓰지 않는다는 표시, backup은 다른 서버가 모두 안 될 때만 쓰는 예비예요.',
     '공식 문서와 nginx 1.28 실제 기록의 app= 값을 대조해요.'),
    ('https://nginx.org/en/docs/http/ngx_http_proxy_module.html#proxy_next_upstream',
     '앱과 연결·전송 중 오류나 시간 초과가 나면 기본으로 묶음의 다음 서버에 요청을 다시 보내요(GET 같은 멱등 요청).',
     '멈춘 app2로 간 요청이 기록에 up=504, 200으로 남는 것을 실행으로 확인해요.'),
    ('https://nginx.org/en/docs/http/ngx_http_proxy_module.html#proxy_read_timeout',
     'proxy_read_timeout은 앱에서 두 번 읽는 사이를 기다리는 시간이에요. 그동안 아무것도 오지 않으면 연결을 닫아요. 기본 60초예요.',
     '답 전에 3초 쉬는 앱이 1초 제한에서 504, 10초 제한에서 200인 것을 실행으로 확인해요.'),
    ('https://nginx.org/en/docs/http/ngx_http_proxy_module.html#proxy_buffering',
     'proxy_buffering이 켜져 있으면 앱의 답을 버퍼에 받아 모아 보내고, 꺼져 있으면 받는 대로 손님에게 바로 보내요.',
     '같은 앱에서 curl의 첫 바이트 시간이 4초대와 0초대로 갈리는 것을 실행으로 확인해요.'),
    ('https://nginx.org/en/docs/control.html',
     'reload(HUP)는 설정을 검사해 새 작업 프로세스를 띄우고, 옛 작업 프로세스는 받던 요청을 마친 뒤 끝나요. 설정에 오류가 있으면 옛 설정으로 계속 일해요.',
     '10초짜리 요청 중에 reload해도 그 요청이 200으로 끝나는 것을 실행으로 확인해요.'),
]

LESSON = sql_lesson(key='web-proxy-operations', folder='web_proxy_operations', pilot='운',
                    title='Nginx 운영 설정 · 느린 앱 앞에서 무엇이 기다리나요',
                    objectives=['upstream 묶음에 앱을 더하고, 점검할 앱을 down으로 내려 손님이 멈춘 앱을 기다리지 않게 해요.',
                                '느린 앱 앞에서 nginx가 답을 얼마나 기다리는지(proxy_read_timeout)와 언제 손님에게 넘기는지(버퍼링)를 실제 기록과 시간으로 구별해요.',
                                'nginx -t로 틀린 설정을 반영 전에 막고, reload가 받던 요청을 끊지 않는다는 것을 확인해요.'],
                    units=[], final_slug='final-slow-reports', sources=SOURCES)
LESSON.update(
    category='network', category_title='네트워크', track=None,
    category_evidence='앞 서버 nginx가 뒤 앱을 고르고 기다리고 전달하는 방식을 실제 요청 기록으로 확인하는 웹서버 심화 수업이에요.',
    track_evidence='트랙 없음: 새 수업의 트랙(필수·고급)은 사용자 승인 없이 정하지 않아요.',
    added_on=ADDED_ON, approval=APPROVAL, decided_by=DECIDED_BY, origin=ORIGIN,
    audience='웹서버 세 수업(파일 제공·리버스 프록시·이름으로 나누기)을 마치고, 운영 중인 nginx가 느리거나 멈춘 앱 앞에서 어떻게 동작하는지 알고 싶은 학습자',
    prerequisites=['nginx의 listen·location·proxy_pass와 nginx -t·reload를 써 봤어요(웹서버 · 리버스 프록시 수업).',
                   '멈춘 앱 앞에서 504를 받아 봤어요(이름으로 나누기 수업).',
                   'Docker Compose로 서비스를 띄우고 docker compose logs를 읽을 수 있어요.'],
    scope=['upstream 묶음과 라운드 로빈, 멈춘 앱으로 간 요청의 재시도(up=504, 200), down·backup 표시',
           'proxy_read_timeout과 504, proxy_buffering과 첫 바이트 도착 시간(curl -w)',
           'include한 파일까지 검사하는 nginx -t, 받던 요청을 끝까지 보내는 reload'],
    out_of_scope=['HTTPS·인증서', '부하 분산 알고리즘 비교(least_conn·ip_hash)와 상태 검사 모듈', 'proxy_cache 같은 응답 캐시',
                  '운영 서버의 성능 측정·튜닝 수치', '80·8080 같은 고정 호스트 포트'],
    description='앞 서버 nginx와 뒤의 작은 앱들로, 앱을 나누고 내리고 기다리고 전달하는 운영 설정을 실제 기록으로 확인해요.',
    grading=['터미널에서 성공한 명령과 실제 Docker·nginx의 상태로 판정해요. 앱이 정답 명령을 대신 실행하지 않아요.',
             '지금 편집기의 site.conf(와 health.conf)로 입력한 명령만 세요. nginx 요청 기록, 터미널 폴더의 파일, 실행 중인 컨테이너를 읽기만 해요.',
             '시간은 초시계로 채점하지 않아요. 앱이 3~10초 쉬고 nginx 제한이 1~2초라서 결과가 상태 코드와 답한 앱으로 갈려요.',
             '시작 파일과 흔한 오해에 맞춘 파일은 같은 명령 뒤 실패하고, 다른 올바른 설정은 통과하는지 실제 터미널로 확인해요.'],
    reset=['각 문제는 본문에서 알린 준비 파일로 시작해요. 초기화는 그 문제의 파일과 그 문제가 만든 Docker 자원만 되돌려요.',
           '호스트 포트는 127.0.0.1의 빈 포트만 써요. 80·8080 같은 고정 포트를 차지하지 않아요.',
           '수업을 나가면 이 수업이 만든 것만 정리해요. 내 컴퓨터의 다른 컨테이너·이미지와 학습 진도는 지우지 않아요.'],
    narration_policy=['수정 전 요청 → 실제 응답과 nginx 기록 읽기 → 고칠 한 곳 → 검사·반영 → 같은 요청으로 다시 비교해요.',
                      '「조심하세요」는 그 스텝에서 실제로 하기 쉬운 실수에만 써요.'],
    verification=['실제 PTY 터미널과 실제 Docker·nginx로 정답 통과·시작 파일 실패·기록된 오답 거절·다른 정답 허용을 확인해요(tests/lesson-cases, examples/validate_redesigned_lesson).',
                  '해설의 출력은 해설용 터미널의 실제 출력과 기록된 패턴으로 비교해요. Windows(Docker Desktop)와 Linux(CI 실제 Docker)에서 확인해요.'],
    learning_strategy='먼저 요청을 보내 실제 응답과 nginx 기록(status=·app=·up=·time=)을 읽어요. 원인을 찾은 뒤 site.conf 한 곳만 고치고, 검사·반영한 다음 같은 요청으로 다시 비교해요.',
    brief=('upstream 묶음, 점검할 앱 내리기, 읽기 대기 시간, 버퍼링, 검사 후 반영을 다뤄요.',
           '마지막 도전에서 점검 중에도 보고서가 제대로 오게 두 곳을 고치세요.',
           ['앱 두 개에 나누고 한쪽 내리기', '느린 앱의 답을 기다리고 전달하기', '받던 요청을 끊지 않고 반영하기'],
           '실제 Docker Desktop과 nginx 1.28, busybox 앱을 사용해요. 앱은 PC에 공개하지 않고 앞 서버만 127.0.0.1의 빈 포트에 연결해요.',
           '뒤 앱이 느리거나 멈추면 앞 서버와 손님은 각각 무엇을 기다릴까요?'),
    chapters=[
        dict(title='앱 두 개와 한쪽 중단', objectives=['upstream 묶음이 요청을 나누는 차례와, 멈춘 앱으로 간 요청이 겪는 일을 기록으로 확인해요.'],
             units=[dict(title='나누고 내리기', objectives=['서버를 더해 요청을 나누고, 점검할 앱을 down으로 빼요.'],
                         premise='앞 서버 web 뒤에 같은 앱 app1·app2가 있어요. 두 앱은 답할 때 자기 이름을 X-App 머리글로 알려 주고, web의 기록에 app=으로 남아요.',
                         steps=[S1, S2])]),
        dict(title='느린 앱 앞에서', objectives=['nginx가 앱의 답을 얼마나 기다리는지와 받은 답을 언제 손님에게 넘기는지 구별해요.'],
             units=[dict(title='기다리기와 넘기기', objectives=['읽기 대기 시간 제한과 버퍼링을 각각 한 줄로 바꿔 결과를 비교해요.'],
                         premise='뒤 앱은 일부러 느려요. 보고서 앱은 답하기 전에 몇 초 쉬고, 진행 상황 앱은 줄 사이에 2초씩 쉬어요.',
                         steps=[S3, S4])]),
        dict(title='안전하게 반영하기', objectives=['검사로 틀린 설정을 막고, 반영 중에도 받던 요청이 끝까지 가는 것을 확인해요.'],
             units=[dict(title='검사 후 반영', objectives=['include한 파일의 오류를 nginx -t로 찾고, 긴 요청 중에 reload해요.'],
                         premise='10초 걸리는 보고서 앱 앞에서 새 주소를 여는 설정을 반영해요.', steps=[S5])]),
        dict(title='최종 도전: 점검 중의 느린 보고서', objectives=['기록의 status=·up=·time=으로 두 원인을 구별해 함께 고쳐요.'],
             units=[dict(title='두 곳 고치기', objectives=['점검할 앱 표시와 읽기 대기 시간을 함께 맞춰요.'],
                         premise='보고서 앱 app1·app2가 묶음에 있고, 둘 다 3초 걸려요. app2는 점검으로 멈춰요.', steps=[S6])]),
    ],
    representative=dict(slug='final-slow-reports',
                        expected_action='app2 서버 줄에 down을 붙이고 proxy_read_timeout을 3초보다 길게 바꾼 뒤 검사·반영하고 app2를 멈춘 채 두 번 요청해요.',
                        acceptance='두 번째 요청의 기록이 status=200 app=app1 up=200이에요.',
                        reset='이 문제의 시작 파일로 돌아가고 이 문제가 만든 Docker 자원만 지워요.',
                        narration='504와 up= 값을 읽고 두 원인을 차례로 고친 뒤 같은 요청으로 다시 비교해요.'),
    after='web-name-routing', sequence_prerequisites=['web-reverse-proxy', 'web-name-routing'],
    sequence_rationale=('infra_deep_rationale',
                        '인프라 심화 수업 A(web-proxy-operations)는 웹서버 세 수업 바로 뒤(web-name-routing 다음)에 둔다. '
                        '수업 B(docker-resource-limits)는 Compose·DB(docker-compose-db) 바로 뒤에 둔다. '
                        '선수는 웹서버 리버스 프록시·이름으로 나누기와 Docker 이미지·Compose 수업이다. '
                        '기존 수업의 상대 순서와 선수 관계는 유지한다(2026-12-07 #30).'),
    release={'at': '2026-12-07T12:00:00Z', 'summary': 'Nginx 운영 설정 수업과 컨테이너 자원 한도 수업을 추가했어요.',
             'reason': '이슈 #30(#10 분할)으로 웹서버·Docker 수업 다음 단계의 인프라 심화 선택 수업 두 개를 만들었어요.',
             'details': ['Nginx 운영 설정: upstream 묶음과 down, proxy_read_timeout과 504, 버퍼링과 첫 바이트 시간, nginx -t 뒤 reload가 받던 요청을 끊지 않는 것을 6단계로 다뤄요.',
                         '컨테이너 자원: 메모리 한도 초과(종료 코드 137, 커널의 oom_kill 기록), CPU 한도와 처리 시간, 같은 베이스와 레이어 순서로 이미지 레이어를 함께 쓰는 것을 6단계로 다뤄요.',
                         '모두 실제 Docker·nginx의 기록·종료 코드·이미지 레이어로 채점해요. 새 플레이어가 필요하지 않아요.',
                         '기존 수업의 순서·문제·학습 기록은 그대로예요.']},
    openings=['이 수업에서는 앞 서버 nginx가 느리거나 멈춘 앱 앞에서 무엇을 기다리는지 배워요.',
              '앱을 나누고 내린 다음, 답을 기다리는 시간과 넘기는 때를 바꿔 보고, 마지막엔 받던 요청을 끊지 않고 설정을 반영해요.'],
    challenge_reason='점검할 앱 표시와 읽기 대기 시간이라는 두 원인을 한 설정에서 찾아 고치는 마지막 문제를 실제 nginx 기록의 status=·app=·up= 값으로 채점해요.',
)
