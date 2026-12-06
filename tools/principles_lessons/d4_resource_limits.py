"""컨테이너 자원 · 한도를 넘으면 무슨 일이 (issue #30 lesson B, #10 하위).

Small busybox jobs in the real Compose terminal. The learner edits compose.yaml or a Dockerfile and
types docker compose and docker history. Grading reads the job container's own log,
the compose configuration and the layers of the images Compose built (src/docker_practice.rs).

Memory: the job doubles a string up to CHUNK_MB MiB inside awk (default 64). With mem_limit 16m the
kernel kills it even with Docker Desktop's swap (16m + 16m < 64 MiB): exit code 137. The job then
prints the kernel's own count from its cgroup (memory.events oom_kill). docker inspect's OOMKilled
is not used: the Linux CI once reported `false 137` for the same kill (the flag comes from an
asynchronous OOM event), while memory.events is read inside the container and is always there.
256m (or 128m, or 4~8 MiB chunks under 16m) always finishes, with or without swap (recorded runs).
CPU: the same 3,000,000-step awk loop takes about 0.7 s on one full core and about 13 s under
cpus 0.05 (20x). The job measures itself with /proc/uptime and prints whether it finished within
5 s, so the verdict line differs by a wide margin, never by a close time. Repeated runs are recorded
in the issue's evidence. Layers: the History check reads `docker history` of the image Compose built.
"""
from compose_terminal import TERMINAL, bash, compose_step, config, history, logs, patch, type_command
from d0_cli_intro import NGINX_PIN
from d1_image_container import BUSYBOX
from sql_lab import sql_lesson
from w4_proxy_operations import ADDED_ON, APPROVAL, DECIDED_BY

ORIGIN = '이슈 #30 수업 B(#10 분할, 2026-12-06 오너 위임 결정)로 새로 만든 컨테이너 자원 한도 선택 수업. 이미지와 컨테이너·Compose 수업의 다음 단계예요.'

JOB = '''# 사진 64MB를 CHUNK_MB만큼씩 메모리에 올려 처리해요(기본은 한 번에 64MB).
chunk="${CHUNK_MB:-64}"
echo "작업 시작: 사진 64MB를 ${chunk}MB씩 메모리에 올려요"
awk -v chunk="$chunk" 'BEGIN {
    done = 0
    while (done < 64) {
        # 1KB 글자를 두 배씩 늘려 chunk MB짜리 조각을 메모리에 만들어요.
        s = sprintf("%1024s", "")
        while (length(s) < chunk * 1048576) s = s s
        done += chunk
        s = ""
    }
    print "작업 완료: 64MB를 처리했어요"
}'
rc=$?
if [ "$rc" -ne 0 ]; then
    # 끝나지 못했으면 이 컨테이너의 커널 메모리 기록(OOM으로 끝낸 횟수)을 보여 줘요.
    echo "커널 기록: $(grep '^oom_kill ' /sys/fs/cgroup/memory.events)"
fi
exit "$rc"
'''

COUNT = '''# 주문 300만 건을 세는 집계 작업이에요. 5초 안에 끝나야 해요.
echo "집계 시작"
start=$(cut -d" " -f1 /proc/uptime)
awk 'BEGIN { for (i = 0; i < 3000000; i++) s += i % 7; print "합계 " s }'
end=$(cut -d" " -f1 /proc/uptime)
# 시작과 끝의 시각 차이로 걸린 시간을 재요.
awk -v a="$start" -v b="$end" 'BEGIN {
    t = b - a
    printf "걸린 시간 %.1f초\\n", t
    if (t <= 5) print "결과: 5초 안에 끝났어요"
    else print "결과: 5초를 넘겼어요"
}'
'''

UP_JOB = 'docker compose up job'
PS = 'docker compose ps -a'


def job_compose(limit_lines, comment='사진 64MB를 메모리에 올려 처리하는 작업이에요.', script='job.sh'):
    return f'''services:
  job:
    image: {BUSYBOX}
    # {comment}
    command: ["sh", "/lab/{script}"]
    volumes:
      - .:/lab:ro
{limit_lines}'''


def step(*, editable=('compose.yaml',), same=None, images=(BUSYBOX,), **kw):
    return compose_step(images=list(images), editable=list(editable),
                        same_files=list(same if same is not None else editable), **kw)


# ---------------------------------------------------------------- 1. 메모리 한도와 137
LIMIT1 = '''    # 이 작업이 쓸 수 있는 메모리 한도예요.
    mem_limit: 16m
'''
C1 = job_compose(LIMIT1)
FIX1 = ('    mem_limit: 16m\n', '    mem_limit: 256m\n')
MEM_EXISTS = config('job의 메모리 한도(mem_limit)가 남아 있어요', {'services': {'job': {'mem_limit': None}}})
S1 = step(
    slug='oom-137', title='사진 작업이 끝까지 돌게 메모리 한도를 고치세요',
    objectives=['메모리 한도를 넘은 컨테이너는 커널이 바로 끝내요. 종료 코드는 137이고 커널 기록에 oom_kill이 남아요.'],
    start=('새 파일로 시작해요. compose.yaml에는 사진 작업 job 하나가 있어요. job은 job.sh를 실행해 사진 64MB를 한 번에 메모리에 올려요. '
           '이 문제의 컨테이너는 아직 없어요.'),
    intro=['job을 실행하면 「작업 완료」 줄 없이 끝나요. 코드에는 오류가 없어요.',
           '한도는 지우지 말고, 이 작업이 끝까지 돌 만큼으로 고치세요. 256MB면 충분해요.'],
    know=('`mem_limit: 16m`은 이 컨테이너가 쓸 수 있는 메모리를 16MB로 묶어요. 넘으면 리눅스 커널이 프로세스를 바로 끝내요(OOM, 메모리 부족). '
          '종료 코드 137은 128에 신호 번호 9(KILL)를 더한 값이에요. '
          '`docker compose up job`은 job을 실행하고 끝날 때까지 출력을 보여 줘요. '
          'job.sh는 끝나지 못하면 커널이 남긴 이 컨테이너의 메모리 기록(`oom_kill` 횟수)을 찍어요.'),
    files={'compose.yaml': C1, 'job.sh': JOB}, solution_files={'compose.yaml': C1.replace(*FIX1)},
    commands=[UP_JOB, PS],
    todo=[type_command(UP_JOB, '커널 기록 줄과 마지막 줄의 종료 코드를 읽으세요.'),
          type_command(PS, 'job의 STATUS를 읽으세요.'),
          '편집기의 compose.yaml에서 mem_limit 값을 `256m`으로 바꾸세요.',
          type_command(UP_JOB, '이번에는 작업 완료 줄과 종료 코드를 읽으세요.'),
          type_command(PS, 'job의 STATUS를 다시 읽으세요.')],
    checks=[logs('job', '작업 완료'), MEM_EXISTS],
    success='지금 compose.yaml의 메모리 한도 안에서 job이 작업 완료를 찍고 종료 코드 0으로 끝났어요.',
    complexity=dict(prior='Compose로 컨테이너를 실행하고 종료 상태(Exited)를 읽어 봤어요.',
                    new='메모리 한도(mem_limit)와 OOM 종료: 종료 코드 137, 커널의 oom_kill 기록',
                    changed='mem_limit 값', evidence='종료 코드, ps의 STATUS, 커널 기록의 oom_kill', lines=1, services=0),
    narration=[
        ('say', '코드는 맞는데 사진 작업이 끝나지 못하는 문제예요.', 'text:코드에는 오류가 없어요.'),
        bash(UP_JOB, '먼저 지금 파일 그대로 job을 실행해요.', wait=300),
        ('say', '작업 시작 다음에 Killed가 찍혔어요.', TERMINAL),
        ('say', '커널 기록은 oom_kill 1이에요. 메모리 부족으로 커널이 끝냈어요.', TERMINAL),
        ('say', 'job이 code 137로 끝났어요.', TERMINAL),
        bash(PS, '컨테이너 상태를 봐요.'),
        ('say', 'STATUS가 Exited (137)이에요.', TERMINAL),
        ('say', '이 줄이 메모리를 16MB로 묶어요.', 'code:mem_limit: 16m'),
        patch('compose.yaml', *FIX1, '한도를 256MB로 늘려요.'),
        bash(UP_JOB, '같은 명령으로 다시 실행해요.', wait=300),
        ('say', '작업 완료가 찍혔고 code 0이에요.', TERMINAL),
        bash(PS, '상태를 다시 봐요.'),
        ('say', 'STATUS가 Exited (0)이에요. 스스로 끝까지 마쳤어요.', TERMINAL),
        ('say', '조심하세요. 137을 코드 오류로 보면 안 돼요. 코드는 그대로인데 한도만 바꿔 끝났어요.', 'text:코드에는 오류가 없어요.')],
    review={'조심하세요. 137을 코드 오류로 보면 안 돼요. 코드는 그대로인데 한도만 바꿔 끝났어요.':
            '종료 코드가 0이 아니면 프로그램 버그부터 찾기 쉬워요. 137과 커널의 oom_kill 기록은 바깥의 한도가 끝냈다는 신호예요.'},
    accepts=[([('mem_limit: 256m', 'mem_limit: 128m')], '128MB도 이 작업이 쓰는 양보다 커요.'),
             ([('mem_limit: 256m', 'mem_limit: 1g')], '1GB도 한도를 남긴 채 충분해요.')],
    rejects=[([('    mem_limit: 256m\n', '    mem_limit: 16m\n    cpus: 2\n')], 'CPU를 늘려도 메모리 한도는 16MB라 다시 137이에요.'),
             ([('    # 이 작업이 쓸 수 있는 메모리 한도예요.\n    mem_limit: 256m\n', '')], '한도를 지우면 끝나지만 다른 작업을 지킬 한도가 사라져요.')])

# ---------------------------------------------------------------- 2. 한도 안에서 일하기
LIMIT2 = '''    environment:
      # 한 번에 메모리에 올릴 조각 크기(MB)예요.
      CHUNK_MB: "64"
    # 이 서버는 이 작업에 16MB만 줄 수 있어요. 고치지 마세요.
    mem_limit: 16m
'''
C2 = job_compose(LIMIT2)
FIX2 = ('CHUNK_MB: "64"', 'CHUNK_MB: "4"')
S2 = step(
    slug='fit-in-limit', title='한도 16MB 안에서 끝나게 작업 조각을 줄이세요',
    objectives=['한도를 늘릴 수 없으면 한 번에 메모리에 올리는 양을 줄여요. 같은 일을 작은 조각으로 나누면 한도 안에서 끝나요.'],
    start=('새 파일로 시작해요. 앞 문제와 같은 사진 작업인데, 이번에는 한 번에 올릴 조각 크기를 CHUNK_MB로 정해요. '
           '이 서버는 job에 메모리 16MB만 줄 수 있어요. 이 문제의 컨테이너는 아직 없어요.'),
    intro=['조각이 64MB라 이번에도 137로 끝나요. 한도는 16MB 그대로 둬야 해요.',
           '같은 64MB를 더 작은 조각으로 나눠 올리게 하세요. 4MB 조각이면 충분해요.'],
    know=('compose.yaml의 `environment`는 컨테이너 안의 환경 변수예요. job.sh는 `CHUNK_MB`만큼씩 메모리에 올렸다가 비우기를 64MB가 될 때까지 되풀이해요. '
          '그래서 한 번에 차지하는 메모리는 조각 크기에 따라 정해져요.'),
    files={'compose.yaml': C2, 'job.sh': JOB}, solution_files={'compose.yaml': C2.replace(*FIX2)},
    commands=[UP_JOB, PS],
    todo=[type_command(UP_JOB, '종료 코드를 읽으세요.'),
          '편집기의 compose.yaml에서 CHUNK_MB 값을 `"4"`로 바꾸세요. mem_limit은 그대로 두세요.',
          type_command(UP_JOB, '작업 시작 줄의 조각 크기와 종료 코드를 읽으세요.'),
          type_command(PS, 'job의 STATUS를 읽으세요.')],
    checks=[logs('job', '작업 시작: 사진 64MB를', '작업 완료'),
            config('job의 메모리 한도가 16MB 그대로예요', {'services': {'job': {'mem_limit': '16777216'}}})],
    success='메모리 한도 16MB는 그대로 두고, 작은 조각으로 나눠 같은 64MB 작업을 끝까지 마쳤어요.',
    complexity=dict(prior='메모리 한도를 넘으면 137로 끝나는 것을 봤어요.',
                    new='한도 안에서 일하기: 한 번에 쓰는 메모리를 줄여요.',
                    changed='CHUNK_MB 값', evidence='작업 시작 줄의 조각 크기, 종료 코드, ps의 STATUS', lines=1, services=0),
    narration=[
        ('say', '한도는 그대로 두고 작업이 끝나게 하는 문제예요.', 'text:한도는 16MB 그대로 둬야 해요.'),
        bash(UP_JOB, '지금 파일로 job을 실행해요.', wait=300),
        ('say', '64MB씩 올리다 Killed, code 137이에요.', TERMINAL),
        ('say', '한 번에 64MB를 올리라고 적혀 있어요.', 'code:CHUNK_MB: "64"'),
        patch('compose.yaml', *FIX2, '조각을 4MB로 줄여요.'),
        bash(UP_JOB, '다시 실행해요.', wait=300),
        ('say', '4MB씩 올려 작업 완료, code 0이에요.', TERMINAL),
        bash(PS, '상태를 봐요.'),
        ('say', 'STATUS가 Exited (0)이에요. 한도는 16MB 그대로예요.', TERMINAL),
        ('say', '조심하세요. 64를 조금만 줄이면 안 돼요. 조각이 16MB를 넘으면 또 137이에요.', 'code:mem_limit: 16m')],
    review={'조심하세요. 64를 조금만 줄이면 안 돼요. 조각이 16MB를 넘으면 또 137이에요.':
            '조금 줄이면 될 거라고 32로 바꾸기 쉬워요. 32MB 조각은 16MB 한도를 넘어 기록된 오답으로 거절돼요.'},
    accepts=[([('CHUNK_MB: "4"', 'CHUNK_MB: "8"')], '8MB 조각도 16MB 한도 안에서 끝나요.')],
    rejects=[([('CHUNK_MB: "4"', 'CHUNK_MB: "32"')], '32MB 조각은 한도 16MB를 넘어 137이에요.'),
             ([('CHUNK_MB: "4"', 'CHUNK_MB: "64"'), ('mem_limit: 16m', 'mem_limit: 256m')], '한도를 늘리면 끝나지만 이 서버가 줄 수 있는 16MB를 어겨요.')])

# ---------------------------------------------------------------- 3. CPU 한도와 처리 시간
LIMIT3 = '''    # 이 작업이 쓸 수 있는 CPU 한도예요. 1이면 코어 하나만큼이에요.
    cpus: 0.05
'''
C3 = job_compose(LIMIT3, comment='주문 300만 건을 세는 집계 작업이에요. 5초 안에 끝나야 해요.', script='count.sh')
FIX3 = ('cpus: 0.05', 'cpus: 1')
S3 = step(
    slug='cpu-limit', title='느려진 집계 작업이 5초 안에 끝나게 CPU 한도를 고치세요',
    objectives=['CPU 한도는 컨테이너를 끝내지 않고 느리게 해요. 같은 일이 한도에 비례해 오래 걸려요.'],
    start=('새 파일로 시작해요. compose.yaml에는 집계 작업 job 하나가 있어요. job은 count.sh를 실행해 걸린 시간을 재고, 5초 안에 끝났는지 찍어요. '
           '이 문제의 컨테이너는 아직 없어요.'),
    intro=['집계가 5초를 한참 넘겨 끝나요. 그래도 종료 코드는 0이에요.',
           'CPU 한도를 코어 하나(1)로 고쳐 5초 안에 끝나게 하세요.'],
    know=('`cpus: 0.05`는 이 컨테이너가 CPU 코어 하나의 5%만큼만 쓰게 해요. 한도를 넘을 만큼 일하면 리눅스가 잠깐씩 멈춰 세워요. '
          '그래서 일은 끝까지 하지만 오래 걸려요. 메모리 한도처럼 컨테이너를 끝내지는 않아요.'),
    files={'compose.yaml': C3, 'count.sh': COUNT}, solution_files={'compose.yaml': C3.replace(*FIX3)},
    commands=[UP_JOB, PS],
    todo=[type_command(UP_JOB, '걸린 시간과 결과 줄, 종료 코드를 읽으세요. 10초 넘게 걸려요.'),
          '편집기의 compose.yaml에서 cpus 값을 `1`로 바꾸세요.',
          type_command(UP_JOB, '걸린 시간과 결과 줄을 비교하세요.'),
          type_command(PS, 'job의 STATUS를 읽으세요.')],
    checks=[logs('job', '결과: 5초 안에 끝났어요')],
    success='지금 compose.yaml의 CPU 한도로 같은 집계가 5초 안에 끝났어요.',
    complexity=dict(prior='메모리 한도를 넘으면 컨테이너가 137로 끝나는 것을 봤어요.',
                    new='CPU 한도(cpus): 끝내지 않고 느리게 해요.',
                    changed='cpus 값', evidence='걸린 시간, 결과 줄, 종료 코드 0', lines=1, services=0),
    narration=[
        ('say', '집계가 끝나긴 하는데 너무 오래 걸리는 문제예요.', 'text:집계가 5초를 한참 넘겨 끝나요.'),
        bash(UP_JOB, '지금 파일로 job을 실행해요. 10초 넘게 기다려요.', wait=300),
        ('say', '걸린 시간이 10초를 넘었어요.', TERMINAL),
        ('say', '결과는 5초를 넘겼다고 해요. 그래도 code 0이에요.', TERMINAL),
        ('say', '코어 하나의 5%만 쓰라는 한도예요.', 'code:cpus: 0.05'),
        patch('compose.yaml', *FIX3, '한도를 코어 하나로 올려요.'),
        bash(UP_JOB, '같은 명령으로 다시 실행해요.', wait=300),
        ('say', '이번에는 1초 안팎이에요.', TERMINAL),
        ('say', '결과가 5초 안에 끝났다고 해요.', TERMINAL),
        bash(PS, '상태를 봐요.'),
        ('say', 'STATUS가 Exited (0)이에요. 두 번 다 끝까지 일했어요.', TERMINAL),
        ('say', '조심하세요. 느리다고 메모리를 늘리면 안 돼요. 이 작업을 묶은 것은 CPU 한도예요.', 'code:cpus: 1')],
    review={'조심하세요. 느리다고 메모리를 늘리면 안 돼요. 이 작업을 묶은 것은 CPU 한도예요.':
            '앞 두 문제가 메모리 한도라 느린 것도 메모리 탓으로 보기 쉬워요. mem_limit만 늘린 답은 기록된 오답으로 거절돼요.'},
    accepts=[([('cpus: 1', 'cpus: 2')], '코어 둘만큼이어도 5초 안에 끝나요.'),
             ([('    # 이 작업이 쓸 수 있는 CPU 한도예요. 1이면 코어 하나만큼이에요.\n    cpus: 1\n', '')], '한도를 지우면 제한 없이 돌아요.')],
    rejects=[([('    cpus: 1\n', '    cpus: 0.05\n    mem_limit: 512m\n')], '메모리를 늘려도 CPU 한도가 5%라 여전히 5초를 넘겨요.')])

# ---------------------------------------------------------------- 4~6. 이미지 레이어 함께 쓰기
TOOLS = '# 두 작업이 함께 쓰는 도구예요.\nlog() { echo "[$(date +%H:%M:%S)] $*"; }\n'
REPORT_SH = '. /app/tools.sh\nlog "보고서 작업을 시작해요"\n'
RESIZE_SH = '. /app/tools.sh\nlog "사진 축소 작업을 시작해요"\n'
REPORT_DOCKERFILE = f'''FROM {BUSYBOX}
# 두 작업이 함께 쓰는 도구를 먼저 넣어요.
COPY tools.sh /app/tools.sh
COPY report.sh /app/report.sh
CMD ["sh", "/app/report.sh"]
'''


def resize_dockerfile(base, order=('tools', 'resize')):
    lines = {'tools': 'COPY tools.sh /app/tools.sh', 'resize': 'COPY resize.sh /app/resize.sh'}
    return f'FROM {base}\n' + '\n'.join(lines[o] for o in order) + '\nCMD ["sh", "/app/resize.sh"]\n'


BUILD_COMPOSE = '''services:
  # 보고서 작업: report 폴더의 Dockerfile로 만들어요.
  report:
    build: ./report
  # 사진 축소 작업: resize 폴더의 Dockerfile로 만들어요.
  resize:
    build: ./resize
'''


def layer_files(resize_df, compose=BUILD_COMPOSE, extra=None):
    return {'compose.yaml': compose, 'report/Dockerfile': REPORT_DOCKERFILE, 'report/tools.sh': TOOLS, 'report/report.sh': REPORT_SH,
            'resize/Dockerfile': resize_df, 'resize/tools.sh': TOOLS, 'resize/resize.sh': RESIZE_SH, **(extra or {})}


BUILD = 'docker compose build'
BUILD_REPORT, BUILD_RESIZE = 'docker compose build report', 'docker compose build resize'
HISTORY = 'docker history "$MQ3_PROJECT-resize"'
HISTORY_REPORT = 'docker history "$MQ3_PROJECT-report"'

S4_DF = resize_dockerfile(NGINX_PIN)
FIX4 = (f'FROM {NGINX_PIN}', f'FROM {BUSYBOX}')
S4 = step(
    slug='same-base', title='사진 축소 이미지도 보고서 이미지와 같은 베이스에서 시작하게 하세요',
    objectives=['FROM이 같은 이미지는 베이스 레이어를 따로 받거나 저장하지 않고 함께 써요.'],
    start=('새 파일로 시작해요. compose.yaml에는 직접 빌드하는 작업 두 개 report와 resize가 있어요. report는 busybox에서 시작해요. '
           'resize는 누군가 nginx 이미지에서 시작하게 적었어요. 두 작업은 셸 스크립트만 실행해요.'),
    intro=['resize는 셸 스크립트만 쓰는데 nginx 이미지의 레이어를 통째로 가져와요.',
           'resize/Dockerfile의 FROM을 report와 같은 busybox로 바꾸세요. report/Dockerfile의 FROM 줄과 똑같이 적으면 돼요.'],
    know=('이미지는 레이어를 아래부터 쌓은 것이에요. `FROM`은 맨 아래 베이스 레이어를 정해요. '
          '같은 베이스를 쓰는 이미지는 그 레이어를 한 번만 받고 한 번만 저장해요. '
          '`docker history 이미지`는 그 이미지의 레이어를 위(나중)부터 아래(베이스)까지 보여 줘요. '
          'Compose가 만든 이미지 이름은 「프로젝트 이름-서비스 이름」이고, 이 터미널의 프로젝트 이름은 `$MQ3_PROJECT`에 들어 있어요.'),
    editable=['resize/Dockerfile'], same=['resize/Dockerfile', 'compose.yaml', 'report/Dockerfile'],
    images=(BUSYBOX, NGINX_PIN),
    files=layer_files(S4_DF), solution_files={'resize/Dockerfile': S4_DF.replace(*FIX4)},
    commands=[BUILD, HISTORY_REPORT, HISTORY],
    todo=[type_command(BUILD, '두 이미지를 빌드하세요.'),
          type_command(HISTORY_REPORT, 'report 이미지 맨 아래 줄(베이스)을 읽으세요.'),
          type_command(HISTORY, 'resize 이미지의 줄 수와 맨 아래 줄을 읽으세요.'),
          '편집기의 resize/Dockerfile에서 FROM 줄을 report/Dockerfile과 같은 busybox 줄로 바꾸세요.',
          type_command(BUILD, '다시 빌드하세요.'),
          type_command(HISTORY_REPORT, 'report 이미지 맨 아래 줄을 다시 읽으세요.'),
          type_command(HISTORY, 'resize 이미지 맨 아래 줄이 report와 같은지 비교하세요.')],
    checks=[history('resize', 'BusyBox 1.36.1', 'COPY tools.sh', 'COPY resize.sh'),
            history('report', 'BusyBox 1.36.1', 'COPY tools.sh', 'COPY report.sh')],
    success='지금 Dockerfile로 빌드한 resize 이미지가 report와 같은 busybox 베이스 레이어 위에 쌓였어요.',
    complexity=dict(prior='Dockerfile의 COPY·RUN이 레이어를 쌓고, 같은 단계는 캐시를 쓰는 것을 봤어요(이미지와 컨테이너 수업).',
                    new='베이스 레이어 공유: FROM이 같으면 맨 아래 레이어를 함께 써요.',
                    changed='resize/Dockerfile의 FROM', evidence='docker history의 줄 수와 맨 아래 줄', lines=1, services=0),
    narration=[
        ('say', '셸만 쓰는 작업이 nginx 이미지 위에 쌓인 문제예요.', 'text:nginx 이미지의 레이어를 통째로 가져와요.'),
        bash(BUILD, '지금 파일로 두 이미지를 빌드해요.', wait=300),
        ('say', '두 이미지가 만들어졌어요.', TERMINAL),
        bash(HISTORY_REPORT, 'report 이미지의 레이어를 봐요.'),
        ('say', '맨 아래가 BusyBox 베이스예요. 그 위에 COPY 두 줄이 있어요.', TERMINAL),
        bash(HISTORY, 'resize 이미지의 레이어를 봐요.'),
        ('say', '줄이 훨씬 많아요. 아래쪽은 nginx를 만든 레이어예요.', TERMINAL),
        ('say', 'resize만 nginx에서 시작해요.', 'code:FROM nginx'),
        patch('resize/Dockerfile', *FIX4, 'report와 같은 busybox로 바꿔요.'),
        bash(BUILD, '다시 빌드해요.', wait=300),
        ('say', '빌드가 끝났어요.', TERMINAL),
        bash(HISTORY_REPORT, 'report 이미지를 다시 봐요.'),
        ('say', 'report는 그대로 BusyBox 위에 있어요.', TERMINAL),
        bash(HISTORY, 'resize 이미지를 다시 봐요.'),
        ('say', '이제 맨 아래가 report와 같은 BusyBox 베이스예요.', TERMINAL),
        ('say', '두 이미지가 이 베이스 레이어 하나를 함께 써요.', TERMINAL),
        ('say', '조심하세요. FROM에 busybox만 적으면 다른 판이 올 수 있어요. 고정된 줄을 그대로 옮겨요.', 'text:report/Dockerfile의 FROM 줄과 똑같이 적으면 돼요.')],
    review={'조심하세요. FROM에 busybox만 적으면 다른 판이 올 수 있어요. 고정된 줄을 그대로 옮겨요.':
            '태그와 digest를 빼고 busybox만 적기 쉬워요. 그러면 다른 판이라 같은 레이어가 아니고, 앱도 준비된 이미지만 허용해 실행을 막아요.'},
    rejects=[([(f'FROM {BUSYBOX}', f'FROM {NGINX_PIN}\nRUN echo busybox')], 'nginx 위에 줄을 더해도 베이스는 nginx 그대로예요.')])

S5_DF = resize_dockerfile(BUSYBOX, ('resize', 'tools'))
FIX5 = ('COPY resize.sh /app/resize.sh\nCOPY tools.sh /app/tools.sh\n', 'COPY tools.sh /app/tools.sh\nCOPY resize.sh /app/resize.sh\n')
S5 = step(
    slug='shared-layer-order', title='공통 도구 레이어도 두 이미지가 함께 쓰게 하세요',
    objectives=['베이스가 같고 그 위의 단계와 파일까지 같으면, 다른 이미지도 그 레이어를 다시 만들지 않고 함께 써요. 다른 단계가 먼저 오면 그 뒤는 모두 따로예요.'],
    start=('새 파일로 시작해요. report와 resize는 이제 같은 busybox에서 시작해요. 두 폴더의 tools.sh는 내용이 똑같아요. '
           'report는 tools.sh를 먼저 넣지만, resize는 자기 스크립트를 먼저 넣어요.'),
    intro=['report를 빌드한 뒤 resize를 빌드하면 같은 tools.sh인데도 resize가 그 레이어를 새로 만들어요.',
           'resize/Dockerfile의 COPY 두 줄 순서를 report와 같게 바꿔 tools.sh 레이어를 함께 쓰게 하세요.'],
    know=('빌드는 단계마다 「바로 아래 레이어 + 이 단계 + 복사할 파일 내용」이 같은지 봐요. 같으면 이미 있는 레이어를 그대로 쓰고 CACHED라고 찍어요. '
          '이 판단은 이미지 이름과 상관없어요. 그래서 다른 이미지의 레이어도 함께 쓸 수 있어요. '
          '`docker compose build report`처럼 서비스 이름을 붙이면 그 이미지만 빌드해요.'),
    editable=['resize/Dockerfile'], same=['resize/Dockerfile', 'compose.yaml', 'report/Dockerfile'],
    files=layer_files(S5_DF), solution_files={'resize/Dockerfile': S5_DF.replace(*FIX5)},
    commands=[BUILD_REPORT, BUILD_RESIZE, HISTORY],
    todo=[type_command(BUILD_REPORT, 'report 이미지를 빌드하세요.'),
          type_command(BUILD_RESIZE, 'resize의 COPY tools.sh 단계에 CACHED가 붙는지 읽으세요.'),
          '편집기의 resize/Dockerfile에서 COPY 두 줄의 순서를 바꿔 tools.sh가 먼저 오게 하세요.',
          type_command(BUILD_REPORT, 'report를 다시 빌드하세요.'),
          type_command(BUILD_RESIZE, '이번에는 COPY tools.sh 단계에 CACHED가 붙는지 읽으세요.'),
          type_command(HISTORY, 'resize 이미지의 레이어 순서를 읽으세요.')],
    checks=[history('resize', 'BusyBox 1.36.1', 'COPY tools.sh', 'COPY resize.sh'),
            history('report', 'BusyBox 1.36.1', 'COPY tools.sh', 'COPY report.sh')],
    success='지금 Dockerfile로 빌드한 resize 이미지가 report와 같은 순서(베이스 → tools.sh → 자기 스크립트)로 쌓여 tools.sh 레이어를 함께 써요.',
    complexity=dict(prior='같은 베이스를 쓰면 베이스 레이어를 함께 쓰는 것을 봤어요.',
                    new='베이스 위 레이어 공유: 바로 아래 레이어와 단계·파일이 같아야 해요.',
                    changed='resize/Dockerfile의 COPY 순서', evidence='resize 빌드의 CACHED와 docker history의 순서', lines=2, services=0),
    narration=[
        ('say', '같은 tools.sh인데 resize가 레이어를 따로 만드는 문제예요.', 'text:같은 tools.sh인데도 resize가 그 레이어를 새로 만들어요.'),
        bash(BUILD_REPORT, 'report 이미지를 먼저 빌드해요.', wait=300),
        ('say', 'report의 COPY tools.sh 단계가 끝났어요.', TERMINAL),
        bash(BUILD_RESIZE, '이어서 resize를 빌드해요.', wait=300),
        ('say', 'resize는 COPY resize.sh부터 해요. tools.sh는 그 위에 따로 쌓여요.', TERMINAL),
        ('say', '자기 스크립트가 먼저라 바로 아래 레이어가 달라요.', 'code:COPY resize.sh /app/resize.sh'),
        patch('resize/Dockerfile', *FIX5, 'tools.sh를 먼저 넣게 순서를 바꿔요.'),
        bash(BUILD_REPORT, 'report를 다시 빌드해요.', wait=300),
        ('say', 'report는 바뀐 것이 없어 모두 CACHED예요.', TERMINAL),
        bash(BUILD_RESIZE, 'resize를 빌드해요.', wait=300),
        ('say', '이번에는 COPY tools.sh 단계에 CACHED가 붙었어요.', TERMINAL),
        ('say', 'report가 만든 레이어를 그대로 썼어요.', TERMINAL),
        bash(HISTORY, 'resize의 레이어를 봐요.'),
        ('say', '아래부터 BusyBox, tools.sh, resize.sh 순서예요.', TERMINAL),
        ('say', '조심하세요. 두 COPY를 한 줄로 합치면 tools.sh만의 레이어가 사라져 함께 쓰지 못해요.', 'text:COPY 두 줄 순서를 report와 같게 바꿔')],
    review={'조심하세요. 두 COPY를 한 줄로 합치면 tools.sh만의 레이어가 사라져 함께 쓰지 못해요.':
            '레이어 수를 줄이려고 COPY를 합치기 쉬워요. 합친 레이어는 resize.sh 내용까지 입력이라 report와 같아질 수 없어요. 기록된 오답과 같아요.'},
    rejects=[([(FIX5[1], 'COPY tools.sh resize.sh /app/\n')], '한 줄로 합치면 tools.sh만의 레이어가 없어 report와 함께 쓰지 못해요.')])

# ---------------------------------------------------------------- 6. 최종 도전
FINAL_COMPOSE = f'''services:
  # 보고서 작업: report 폴더의 Dockerfile로 만들어요.
  report:
    build: ./report
  # 사진 작업: resize 폴더의 Dockerfile로 만들고, 사진 64MB를 한 번에 올려요.
  resize:
    build: ./resize
    volumes:
      - .:/lab:ro
    command: ["sh", "-c", ". /app/tools.sh && log 사진 작업 && sh /lab/job.sh"]
    # 이 작업이 쓸 수 있는 메모리 한도예요.
    mem_limit: 16m
'''
S6_DF = resize_dockerfile(BUSYBOX, ('resize', 'tools'))
FIX6A = FIX5
FIX6B = ('    mem_limit: 16m\n', '    mem_limit: 256m\n')
UP_RESIZE = 'docker compose up resize'
S6 = step(
    slug='final-night-jobs', title='사진 작업이 끝까지 돌고 도구 레이어를 함께 쓰게 두 곳을 고치세요',
    objectives=['종료 코드·oom_kill 기록과 빌드의 CACHED·레이어 순서를 각각 읽어 메모리 한도와 레이어 순서를 함께 고쳐요.'],
    start=('새 파일로 시작해요. report와 resize가 같은 busybox에서 시작해요. resize는 사진 64MB를 한 번에 메모리에 올려요. '
           '편집기에는 compose.yaml과 resize/Dockerfile이 있어요. 고칠 곳은 두 파일에 하나씩이에요.'),
    intro=['resize는 137로 끝나고, 빌드할 때마다 tools.sh 레이어를 report와 따로 만들어요.',
           'resize가 작업 완료까지 가고, tools.sh 레이어를 report와 함께 쓰게 하세요. 메모리 한도는 지우지 말고 256MB로 고쳐요.'],
    know=('종료 코드 137과 커널 기록의 oom_kill은 메모리 한도, 빌드 출력의 CACHED와 docker history의 순서는 레이어 공유를 알려 줘요. '
          '두 증상은 서로 다른 파일에서 와요.'),
    editable=['compose.yaml', 'resize/Dockerfile'], same=['compose.yaml', 'resize/Dockerfile', 'report/Dockerfile'],
    files=layer_files(S6_DF, FINAL_COMPOSE, {'job.sh': JOB}),
    solution_files={'compose.yaml': FINAL_COMPOSE.replace(*FIX6B), 'resize/Dockerfile': S6_DF.replace(*FIX6A)},
    commands=[BUILD_REPORT, BUILD_RESIZE, UP_RESIZE, HISTORY],
    todo=[type_command(BUILD_REPORT, 'report 이미지를 빌드하세요.'),
          type_command(BUILD_RESIZE, 'COPY tools.sh 단계에 CACHED가 붙는지 읽으세요.'),
          type_command(UP_RESIZE, '마지막 줄의 종료 코드를 읽으세요.'),
          '편집기에서 두 원인을 찾아 고치세요.',
          type_command(BUILD_REPORT, 'report를 다시 빌드하세요.'),
          type_command(BUILD_RESIZE, 'COPY tools.sh 단계에 CACHED가 붙는지 읽으세요.'),
          type_command(UP_RESIZE, '작업 완료 줄과 종료 코드를 읽으세요.'),
          type_command(HISTORY, 'resize 이미지의 레이어 순서를 읽으세요.')],
    checks=[logs('resize', '작업 완료'),
            config('resize의 메모리 한도(mem_limit)가 남아 있어요', {'services': {'resize': {'mem_limit': None}}}),
            history('resize', 'BusyBox 1.36.1', 'COPY tools.sh', 'COPY resize.sh')],
    success='resize가 메모리 한도 안에서 작업 완료까지 갔고, report와 같은 순서로 쌓여 tools.sh 레이어를 함께 써요.',
    complexity=dict(prior='메모리 한도와 137, 레이어 순서와 CACHED를 각각 다뤘어요.',
                    new='',
                    changed='mem_limit 값과 resize/Dockerfile의 COPY 순서', evidence='종료 코드, 빌드의 CACHED, docker history의 순서', lines=3, services=0),
    narration=[
        ('say', '사진 작업의 두 고장을 함께 고치는 문제예요.', 'text:resize는 137로 끝나고'),
        bash(BUILD_REPORT, 'report 이미지를 빌드해요.', wait=300),
        ('say', 'report가 만들어졌어요.', TERMINAL),
        bash(BUILD_RESIZE, 'resize를 빌드해요.', wait=300),
        ('say', 'resize는 FROM 바로 다음이 COPY resize.sh예요.', TERMINAL),
        bash(UP_RESIZE, 'resize를 실행해요.', wait=300),
        ('say', '작업 시작 뒤 Killed, code 137이에요.', TERMINAL),
        ('say', '먼저 메모리 한도를 256MB로 고쳐요.', 'code:mem_limit: 16m'),
        patch('compose.yaml', *FIX6B, '한도를 256MB로 늘려요.'),
        ('say', '다음은 tools.sh를 먼저 넣게 순서를 바꿔요.', 'text:빌드할 때마다 tools.sh 레이어를 report와 따로 만들어요.'),
        patch('resize/Dockerfile', *FIX6A, 'COPY 두 줄의 순서를 바꿔요.'),
        bash(BUILD_REPORT, 'report를 다시 빌드해요.', wait=300),
        ('say', 'report는 모두 CACHED예요.', TERMINAL),
        bash(BUILD_RESIZE, 'resize를 빌드해요.', wait=300),
        ('say', 'COPY tools.sh 단계에 CACHED가 붙었어요.', TERMINAL),
        bash(UP_RESIZE, 'resize를 다시 실행해요.', wait=300),
        ('say', '작업 완료가 찍혔고 code 0이에요.', TERMINAL),
        bash(HISTORY, 'resize의 레이어를 봐요.'),
        ('say', '아래부터 BusyBox, tools.sh, resize.sh 순서예요.', TERMINAL),
        ('say', '조심하세요. 한도를 고쳐 137이 사라져도 레이어 문제는 그대로예요. 빌드 출력도 확인해요.', 'text:tools.sh 레이어를 report와 함께 쓰게 하세요.')],
    review={'조심하세요. 한도를 고쳐 137이 사라져도 레이어 문제는 그대로예요. 빌드 출력도 확인해요.':
            '눈에 띄는 137만 고치고 끝내기 쉬워요. 각 원인만 고친 두 답이 기록된 오답으로 거절돼요.'},
    accepts=[([('mem_limit: 256m', 'mem_limit: 128m')], '128MB도 이 작업이 쓰는 양보다 커요.')],
    rejects=[([FIX6B[::-1]], '한도가 16MB면 레이어를 고쳐도 resize가 137로 끝나요.'),
             ([FIX6A[::-1]], '순서를 그대로 두면 작업은 끝나도 tools.sh 레이어를 따로 만들어요.')])

SOURCES = [
    ('https://docs.docker.com/engine/containers/resource_constraints/',
     '메모리 한도(--memory)를 넘으면 커널이 컨테이너의 프로세스를 끝내요(OOM). --cpus는 CPU를 쓸 수 있는 몫을 정하고, 넘으면 실행을 늦춰요.',
     'Docker 공식 문서와 실제 Docker Desktop·Linux에서 종료 코드 137, 커널 기록의 oom_kill, 걸린 시간을 대조해요.'),
    ('https://docs.docker.com/reference/compose-file/services/#mem_limit',
     'Compose의 mem_limit·cpus는 docker run의 --memory·--cpus와 같은 한도예요.',
     'docker compose config의 값(mem_limit 16777216, cpus 0.05)으로 확인해요.'),
    ('https://docs.docker.com/build/cache/',
     '빌드는 단계마다 바로 아래 레이어와 그 단계(복사할 파일 내용 포함)가 같으면 캐시를 써요. 한 단계가 바뀌면 그 뒤 단계는 모두 다시 만들어요.',
     '다른 이미지의 빌드에서도 같은 단계에 CACHED가 붙고 레이어 ID가 같은 것을 실행으로 확인해요.'),
    ('https://docs.docker.com/reference/cli/docker/image/history/',
     'docker history는 이미지의 레이어를 나중 것부터 보여 줘요. 각 줄에 그 레이어를 만든 단계와 크기가 있어요.',
     'busybox 베이스 줄(BusyBox 1.36.1)과 nginx 베이스의 줄 수를 실제 출력으로 비교해요.'),
]

LESSON = sql_lesson(key='docker-resource-limits', folder='docker_resource_limits', pilot='한',
                    title='컨테이너 자원 · 한도를 넘으면 무슨 일이',
                    objectives=['메모리 한도를 넘은 컨테이너가 종료 코드 137과 커널의 oom_kill 기록으로 끝나는 것을 보고, 한도를 고치거나 한 번에 쓰는 양을 줄여 끝까지 돌게 해요.',
                                'CPU 한도는 컨테이너를 끝내지 않고 같은 일을 느리게 한다는 것을 걸린 시간으로 비교해요.',
                                '같은 베이스와 같은 순서의 단계로 이미지 레이어를 함께 쓰게 하고, docker history와 빌드의 CACHED로 확인해요.'],
                    units=[], final_slug='final-night-jobs', sources=SOURCES)
LESSON.update(
    category='docker', category_title='Docker', track=None,
    category_evidence='컨테이너의 메모리·CPU 한도와 이미지 레이어를 실제 Docker의 종료 코드·상태·레이어로 확인하는 Docker 심화 수업이에요.',
    track_evidence='트랙 없음: 새 수업의 트랙(필수·고급)은 사용자 승인 없이 정하지 않아요.',
    added_on=ADDED_ON, approval=APPROVAL, decided_by=DECIDED_BY, origin=ORIGIN,
    audience='이미지와 컨테이너, Compose·DB 수업을 마치고 컨테이너가 쓰는 자원과 이미지 크기를 다루고 싶은 학습자',
    prerequisites=['Compose로 서비스를 실행하고 종료 상태(Exited)를 읽을 수 있어요(Compose·DB 수업).',
                   'Dockerfile의 COPY·RUN이 레이어를 만들고 빌드 출력의 CACHED가 캐시를 뜻한다는 것을 알아요(이미지와 컨테이너 수업).'],
    scope=['mem_limit와 OOM 종료(종료 코드 137, 커널의 oom_kill 기록), 한도 안에서 일하도록 한 번에 쓰는 메모리 줄이기',
           'cpus 한도와 걸린 시간', '같은 FROM의 베이스 레이어 공유, 같은 순서의 단계로 위 레이어까지 공유하기(docker history, CACHED)'],
    out_of_scope=['cgroup 파일·docker stats 수치의 정밀 측정', '스왑 설정(memswap_limit)과 커널 OOM 점수', 'CPU 예약·우선순위(cpu_shares)',
                  '멀티 스테이지 빌드와 이미지 크기 최적화 전체', '레지스트리 push·pull'],
    description='작은 busybox 작업으로 메모리·CPU 한도를 넘거나 걸었을 때의 결과와, 두 이미지가 레이어를 함께 쓰는 조건을 실제 Docker로 확인해요.',
    grading=['터미널에서 성공한 명령과 실제 Docker 엔진의 상태로 판정해요. 앱이 정답 명령을 대신 실행하지 않아요.',
             '지금 편집기의 파일로 입력한 명령만 세요. 작업 컨테이너의 로그, docker compose config의 한도, Compose가 빌드한 이미지의 레이어를 읽기만 해요.',
             '시간은 작업이 스스로 잰 결과 줄로 판정해요. 한도가 있을 때와 없을 때 20배쯤 차이 나도록 일의 양을 정했어요.',
             '시작 파일과 흔한 오해에 맞춘 파일은 같은 명령 뒤 실패하고, 다른 올바른 설정은 통과하는지 실제 터미널로 확인해요.'],
    reset=['각 문제는 본문에서 알린 준비 파일로 시작해요. 초기화는 그 문제의 파일과 그 문제가 만든 Docker 자원만 되돌려요.',
           '컨테이너와 빌드한 이미지는 이 문제의 프로젝트 이름으로만 만들어요. 내 컴퓨터의 다른 컨테이너·이미지는 건드리지 않아요.',
           '수업을 나가면 이 수업이 만든 것만 정리해요. 학습 진도는 지우지 않아요.'],
    narration_policy=['수정 전 실행 → 종료 코드·상태·빌드 출력 읽기 → 고칠 한 곳 → 같은 명령으로 다시 비교해요.',
                      '「조심하세요」는 그 스텝에서 실제로 하기 쉬운 실수에만 써요.'],
    verification=['실제 PTY 터미널과 실제 Docker 엔진으로 정답 통과·시작 파일 실패·기록된 오답 거절·다른 정답 허용을 확인해요(tests/lesson-cases, examples/validate_redesigned_lesson).',
                  '메모리·CPU 결과는 스왑이 있을 때와 없을 때, 여러 번 실행해 같은 판정이 나오는지 기록해요.',
                  '해설의 출력은 해설용 터미널의 실제 출력과 기록된 패턴으로 비교해요. Windows(Docker Desktop)와 Linux(CI 실제 Docker)에서 확인해요.'],
    learning_strategy='먼저 작업을 실행해 종료 코드·상태·걸린 시간·빌드 출력을 읽어요. 원인이 메모리인지 CPU인지 레이어인지 구별한 뒤 한 곳만 고치고 같은 명령으로 다시 비교해요.',
    brief=('메모리 한도와 OOM(137), CPU 한도와 처리 시간, 이미지 레이어 공유를 다뤄요.',
           '마지막 도전에서 사진 작업이 끝까지 돌고 도구 레이어를 함께 쓰게 두 곳을 고치세요.',
           ['메모리 한도를 넘으면', 'CPU 한도는 느리게 해요', '레이어를 함께 쓰는 조건'],
           '실제 Docker Desktop과 busybox 작업을 사용해요. 포트를 열지 않고, 이 문제의 프로젝트 이름으로만 컨테이너와 이미지를 만들어요.',
           '같은 컨테이너인데 메모리 한도와 CPU 한도를 넘으면 왜 결과가 다를까요?'),
    chapters=[
        dict(title='메모리 한도', objectives=['메모리 한도를 넘은 컨테이너가 끝나는 모습을 종료 코드와 상태로 확인하고, 한도와 일의 크기를 맞춰요.'],
             units=[dict(title='한도를 넘으면 끝나요', objectives=['137과 oom_kill 기록을 읽고, 한도를 고치거나 한 번에 쓰는 양을 줄여요.'],
                         premise='사진 작업 job은 사진 64MB를 메모리에 올려 처리해요. compose.yaml의 mem_limit가 이 작업이 쓸 수 있는 메모리예요.',
                         steps=[S1, S2])]),
        dict(title='CPU 한도', objectives=['CPU 한도가 컨테이너를 끝내지 않고 느리게 한다는 것을 걸린 시간으로 확인해요.'],
             units=[dict(title='한도는 속도를 묶어요', objectives=['같은 일의 걸린 시간을 한도별로 비교해요.'],
                         premise='집계 작업 job은 같은 양의 계산을 하고 걸린 시간을 스스로 재요.', steps=[S3])]),
        dict(title='이미지 레이어 함께 쓰기', objectives=['두 이미지가 레이어를 함께 쓰는 조건(같은 베이스, 같은 순서의 같은 단계)을 확인해요.'],
             units=[dict(title='같은 아래층, 같은 순서', objectives=['FROM과 COPY 순서를 맞춰 docker history와 CACHED로 확인해요.'],
                         premise='report와 resize는 각자의 폴더에서 빌드하는 작업 이미지예요. 두 폴더의 tools.sh는 내용이 똑같아요.',
                         steps=[S4, S5])]),
        dict(title='최종 도전: 밤사이 작업 두 개', objectives=['종료 코드와 빌드 출력을 함께 읽어 서로 다른 두 원인을 고쳐요.'],
             units=[dict(title='두 곳 고치기', objectives=['메모리 한도와 레이어 순서를 함께 맞춰요.'],
                         premise='resize는 사진 64MB를 한 번에 올리는 작업이고, report와 tools.sh 레이어를 함께 써야 해요.', steps=[S6])]),
    ],
    representative=dict(slug='final-night-jobs',
                        expected_action='compose.yaml의 mem_limit를 256m으로, resize/Dockerfile의 COPY 순서를 tools.sh 먼저로 바꾼 뒤 빌드하고 실행해요.',
                        acceptance='resize 로그에 작업 완료가 있고, 한도가 남아 있으며, resize 이미지가 BusyBox → tools.sh → resize.sh 순서예요.',
                        reset='이 문제의 시작 파일로 돌아가고 이 문제가 만든 Docker 자원만 지워요.',
                        narration='137과 CACHED가 없는 빌드 출력을 읽고 두 파일을 하나씩 고친 뒤 같은 명령으로 다시 비교해요.'),
    after='docker-compose-db', sequence_prerequisites=['docker-image-container', 'docker-compose-db'],
    openings=['이 수업에서는 컨테이너가 쓰는 메모리·CPU에 한도를 걸면 무슨 일이 생기는지 배워요.',
              '메모리 한도를 넘겨 137로 끝나는 모습을 보고, CPU 한도와 비교한 뒤, 이미지 레이어를 함께 쓰는 조건을 확인해요.'],
    challenge_reason='메모리 한도와 레이어 순서라는 서로 다른 두 원인을 종료 코드와 빌드 출력으로 구별해 고치는 마지막 문제를 실제 로그·설정·이미지 레이어로 채점해요.',
)
