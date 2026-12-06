"""Shared parts of the three web-server lessons (issue #29, W1~W9): NGINX in the real Compose terminal.

The learner edits site.conf (the server blocks) or a page in the editor and types docker compose and
curl in the real terminal. The prepared nginx.conf is fixed (same_files): it writes one access-log
line per request with the Host, the chosen server block, the listening port, the status and the
proxied app, so grading reads the real routing decision from `docker logs` (ComposeCheck logs), the
real HTTP answer on the published loopback port (http) and the running containers (running). Nothing
here needs a new player feature: the checks are the ones Docker network lessons already use.

Host ports: only 127.0.0.1 with an engine-chosen free port. Names: grading never depends on public
DNS. Requests carry the nip.io name in the Host header (the browser does the same after DNS); real
nip.io resolution is an optional observation in the text only.
"""
from compose_terminal import TERMINAL, bash, compose_step, http, logs, patch, running, type_command
from d0_cli_intro import NGINX_PIN
from d1_image_container import BUSYBOX, FOLDER
from sql_lab import sql_lesson

NGINX = NGINX_PIN
ADDED_ON = '2026-12-06'
APPROVAL = dict(
    status='approved', mode='delegated_scope', by='오너의 위임 결정(2026-12-06, 이슈 #10 계획 6절)',
    evidence='2026-12-06 오너 결정: 「사람 검토 없이 위임 진행. 검증은 실제 실행 근거로 보고」(이슈 #10 계획 문서 6절, 하위 이슈 #29). '
             '이 PRD와 문제를 사람이 개별 검토했다고 주장하지 않아요.')
DECIDED_BY = '오너 위임: 2026-12-06 이슈 #29 웹서버 수업 제작 지시(분류는 작성자 판단)'
ORIGIN = '2026-12-06 이슈 #29(#10 하위)의 웹서버 W1~W9 계획으로 새로 만든 선택 수업. 공개 수업 Docker 이미지·컨테이너의 nip.io·Nginx 예고를 채워요.'

# The prepared main configuration: never edited by the learner (same_files), shown with cat.
# The player saves a practice file by writing a new 0600 file and renaming it over the old one
# (docker_practice.rs). On Linux a single-file bind mount keeps the old inode and the non-root
# worker cannot read 0600 files, so site.conf comes through the project folder mounted at /lab
# and the workers run as root. Docker Desktop on Windows hid both (issue #29 CI run 47628709066).
NGINX_CONF = '''# 준비된 기본 설정이에요. 고치지 않아요.
# 실습 폴더의 파일을 읽을 수 있게 root로 실행해요.
user root;
events {}
http {
    include /etc/nginx/mime.types;
    charset utf-8;
    # 요청마다 한 줄: 받은 이름, 고른 서버, 받은 포트, 요청, 상태, 전달한 앱
    log_format mq 'host=$host server=$server_name port=$server_port "$request" status=$status to=$proxy_host';
    access_log /dev/stdout mq;
    # 뒤 앱에 연결이 안 되면 2초 안에 포기해요.
    proxy_connect_timeout 2s;
    # 실습 폴더(/lab)의 site.conf를 읽어요.
    include /lab/site.conf;
}
'''


def compose(ports=('80',), apps=()):
    """The step's compose.yaml: web (NGINX) with site.conf and pages, and busybox apps on 8080."""
    published = ', '.join(f'"127.0.0.1::{p}"' for p in ports)
    text = f'''services:
  web:
    image: {NGINX}
    ports: [{published}]
    environment: [NGINX_ENTRYPOINT_QUIET_LOGS=1]
    volumes:
      - ./nginx.conf:/etc/nginx/nginx.conf:ro
      - .:/lab:ro
      - ./www:/www:ro
    healthcheck:
      test: ["CMD", "test", "-s", "/var/run/nginx.pid"]
      interval: 1s
      timeout: 1s
      retries: 20
'''
    for app in apps:
        text += f'''  {app}:
    image: {BUSYBOX}
    command: ["httpd", "-f", "-v", "-p", "8080", "-h", "/www"]
    volumes:
      - ./{app}:/www:ro
'''
    return text


def files(site, pages, ports=('80',), apps=()):
    """Every start file of a step: compose.yaml, nginx.conf, site.conf and the pages."""
    return {'compose.yaml': compose(ports, apps), 'nginx.conf': NGINX_CONF, 'site.conf': site, **pages}


IMAGES = [NGINX, BUSYBOX]
UP = 'docker compose up -d --wait'
TEST = 'docker compose exec web nginx -t'
RELOAD = 'docker compose exec web nginx -s reload'
WEB_LOGS = 'docker compose logs --no-log-prefix --tail 3 web'


def curl(path='/', port=80, host=None, head=False):
    """The learner's request from the PC to the published loopback port of web."""
    flags = '-sSi' if head else '-sS'
    header = f' -H "Host: {host}"' if host else ''
    return f'curl {flags}{header} "http://$(docker compose port web {port}){path}"'


def line(host='127.0.0.1', server='', port=80, path='/', status=200, to='-'):
    """One access-log line of the fixed format, as `docker logs` prints it."""
    return f'host={host} server={server} port={port} "GET {path} HTTP/1.1" status={status} to={to}'


def web_step(*, editable=('site.conf',), same=('site.conf', 'nginx.conf', 'compose.yaml'), **kw):
    """A Compose terminal step whose fixed files stay fixed: changing them invalidates the typed commands."""
    return compose_step(images=IMAGES, editable=list(editable), same_files=list(same), **kw)


def unit(title, objective, premise, steps):
    return dict(title=title, objectives=[objective], premise=premise, steps=steps)


SOURCES = [('https://nginx.org/en/docs/beginners_guide.html', '정적 파일 제공·설정 검사·reload·간단한 프록시 순서를 확인해요.', '공식 문서와 실제 nginx 1.28 출력을 대조해요.'),
           ('https://nginx.org/en/docs/http/request_processing.html', '수신 포트로 후보를 고른 뒤 Host를 server_name과 비교하고, 맞는 이름이 없으면 그 포트의 기본 서버가 받아요.', '실제 요청 기록의 server 값으로 확인해요.'),
           ('https://nginx.org/en/docs/http/ngx_http_proxy_module.html#proxy_pass', 'proxy_pass는 받은 요청을 지정한 주소의 앱에 다시 보내요.', '앞 서버와 앱의 기록을 함께 비교해요.'),
           ('https://nip.io/', 'nip.io는 이름 안에 적힌 IP를 돌려주는 DNS 서비스예요. 앱 실행이나 프록시 설정을 해 주지 않아요.', '채점은 공개 DNS에 의존하지 않고 Host 헤더로 해요.')]


def lesson(*, key, folder, pilot, title, objectives, units, final_slug, brief, description, prerequisites):
    value = sql_lesson(key=key, folder=folder, pilot=pilot, title=title, objectives=objectives,
                       units=units, final_slug=final_slug, sources=SOURCES)
    value.update(category='network', category_title='네트워크',
                 category_evidence='HTTP 요청이 웹서버·프록시에서 어떤 파일과 앱으로 가는지 실제 요청과 기록으로 확인해요.',
                 audience='HTTP 요청·응답과 Docker Compose를 배운 뒤, 웹서버가 요청을 나누는 원리를 알고 싶은 학습자',
                 prerequisites=list(prerequisites),
                 out_of_scope=['HTTPS·인증서·SNI', '공유기·방화벽·hosts 파일 변경', '운영 Nginx의 버퍼·타임아웃 조정', '80·8080 같은 고정 호스트 포트'],
                 description=description,
                 grading=['터미널에서 성공한 명령과 실제 Docker·nginx의 상태로 판정해요. 앱이 정답 명령을 대신 실행하지 않아요.',
                          '지금 편집기의 site.conf(와 페이지)로 입력한 명령만 세요. nginx 요청 기록, 127.0.0.1 공개 포트의 실제 응답, 실행 중인 컨테이너를 읽기만 해요.',
                          '시작 파일과 흔한 오해에 맞춘 파일은 같은 명령 뒤 실패하고, 다른 올바른 설정은 통과하는지 실제 터미널로 확인해요.'],
                 reset=['각 문제는 본문에서 알린 준비 파일로 시작해요. 초기화는 그 문제의 파일과 그 문제가 만든 Docker 자원만 되돌려요.',
                        '호스트 포트는 127.0.0.1의 빈 포트만 써요. 80·8080 같은 고정 포트를 차지하지 않아요.',
                        '수업을 나가면 이 수업이 만든 것만 정리해요. 내 컴퓨터의 다른 컨테이너·이미지와 학습 진도는 지우지 않아요.'],
                 narration_policy=['수정 전 요청 → 실제 응답과 nginx 기록 읽기 → 고칠 한 곳 → 검사·반영 → 같은 요청으로 다시 비교해요.',
                                   '「조심하세요」는 그 스텝에서 실제로 하기 쉬운 실수에만 써요.'],
                 verification=['실제 PTY 터미널과 실제 Docker·nginx로 정답 통과·시작 파일 실패·기록된 오답 거절·다른 정답 허용을 확인해요(tests/lesson-cases, examples/validate_redesigned_lesson).',
                               '해설의 출력은 해설용 터미널의 실제 출력과 기록된 패턴으로 비교해요. Windows(Docker Desktop)에서 확인했어요.'],
                 learning_strategy='먼저 터미널에서 요청을 보내 실제 응답과 nginx 기록을 봐요. 원인을 찾은 뒤 site.conf 한 곳만 고치고, 설정을 검사·반영한 다음 같은 요청으로 다시 확인해요.',
                 added_on=ADDED_ON, approval=APPROVAL, decided_by=DECIDED_BY, origin=ORIGIN)
    value['brief'] = brief
    value['representative'].update(expected_action='최종 도전의 site.conf를 편집기에서 고치고 터미널에서 nginx 검사·반영과 요청으로 확인해요.',
                                   acceptance='지금 파일로 입력한 명령과 실제 nginx 기록·응답이 모든 검사를 만족해요.',
                                   reset='이 문제의 시작 파일로 돌아가고 이 문제가 만든 Docker 자원만 지워요.',
                                   narration='실패한 요청과 nginx 기록을 읽고 설정 한 곳을 고친 뒤 같은 요청으로 다시 비교해요.')
    return value


__all__ = ['TERMINAL', 'bash', 'patch', 'type_command', 'http', 'logs', 'running', 'FOLDER', 'NGINX', 'BUSYBOX',
           'NGINX_CONF', 'compose', 'files', 'IMAGES', 'UP', 'TEST', 'RELOAD', 'WEB_LOGS', 'curl', 'line', 'web_step',
           'unit', 'lesson']
