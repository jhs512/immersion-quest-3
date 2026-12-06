"""engineer-os: every step is a coding step (2026-10-30 challenge; issue #12 steps 1-14, 2026-12-06).

The challenge asks for the SJF order and the FIFO eviction in one program. Steps 1-14 used to be hand
calculations and term choices; each is now a one-line edit in a small model of the concept (FCFS wait and
average, SJF choice, turnaround, RR queue, page number, physical address, page fault, FIFO, LRU, the
circular-wait test, resource ordering, the safe sequence of deadlock avoidance, the I/O wait state). The
output prints the exam term next to the result. Prepared cases rerun with other jobs, addresses, reference
strings and resource relations, so a typed answer and the named common mistakes fail."""
from _kit import Script, code_step, one_line_step

PRD_SCOPE = ['3챕터·3단원·14스텝으로 같은 상황을 점진적으로 바꿔요.',
             '대기·반환 시간, 페이지 교체, 교착 조건과 회피, 프로세스 상태를 작은 Python 모델의 한 줄을 고쳐 실행해요. 마지막 도전은 SJF 순서와 FIFO 페이지 교체를 Python 코드로 직접 써서 실행해요.']
PRD_GRADING = ['1~14스텝: 시작 코드는 실패하고 정답은 통과해요. 실제 Python으로 실행하고 준비 값을 바꾼 사례로 다시 실행해, 결과를 적은 답과 흔한 실수를 거절해요.',
               '마지막 도전: 시작 코드는 실패해야 해요. 실제 Python으로 실행하고 다른 작업·참조열·프레임 수로 다시 실행해, 도착 순서로 실행한 답·가장 최근 페이지를 뺀 답·결과를 적은 답을 거절해요.']

o15 = '''jobs = {"P1": 6, "P2": 2, "P3": 4}
refs = [1, 2, 3, 4, 1, 2]
frames = 3
# 1) 이 줄을 고쳐 실행시간이 짧은 작업부터 순서를 정하세요. 모두 시각 0에 도착하는 비선점 SJF예요.
order = list(jobs)
time = 0
waits = []
for name in order:
    waits.append(time)
    time += jobs[name]
print(" ".join(order))
print(round(sum(waits) / len(waits), 6))
memory = []
faults = 0
for page in refs:
    if page not in memory:
        faults += 1
        if len(memory) == frames:
            # 2) 이 줄을 고쳐 가장 먼저 들어온 페이지를 빼세요(FIFO).
            memory.pop()
        memory.append(page)
print(faults)
'''
o15_sol = (o15.replace('order = list(jobs)\n', '# 실행시간(jobs의 값)이 짧은 작업부터 정렬해요. 앞 작업의 실행시간이 뒤 작업의 대기가 돼요.\norder = sorted(jobs, key=jobs.get)\n')
           .replace('            memory.pop()\n', '            # 목록 앞이 가장 먼저 들어온 페이지예요. pop()은 맨 뒤, 가장 최근 페이지를 빼요.\n            memory.pop(0)\n'))
p15 = (Script(o15)
       .say('마지막 도전이에요. SJF 순서와 FIFO 교체를 코드로 직접 써서 대기시간과 페이지 부재를 구해요.', 'text:SJF 순서와 FIFO 페이지 교체를 코드로 직접 써서 대기시간과 페이지 부재를 구해요.')
       .run('print(" ".join(order))', 'print(faults)')
       .say('P1 P2 P3, 4.666667, 4예요. 도착 순서로 실행했고, 새 페이지가 올 때 가장 최근 페이지를 뺐어요.', 'output')
       .patch('order = list(jobs)\n', 'order = sorted(jobs, key=jobs.get)\n', 'jobs를 실행시간 기준으로 정렬해요.')
       .run('print(" ".join(order))', 'print(faults)')
       .say('P2 P3 P1과 2.666667이에요. 대기시간 0, 2, 6의 평균 8/3이에요.', 'output')
       .patch('            memory.pop()\n', '            memory.pop(0)\n', 'pop()을 pop(0)으로 바꿔 맨 앞 페이지를 빼요.')
       .run('print(" ".join(order))', 'print(faults)')
       .say('페이지 부재는 6이에요. 4가 1을, 1이 2를, 2가 3을 차례로 밀어내 참조마다 부재가 났어요.', 'output')
       .say('조심하세요. 들어온 순서는 목록 앞부터예요. pop()은 방금 넣은 페이지를 빼서 FIFO가 아니에요.', 'code:memory.pop(0)'))

SPECS = [
    code_step('stp_7890e0b4-4fbe-4227-8b8b-16a903154e97', 'SJF 순서와 FIFO 교체를 코드로 끝까지 추적하세요',
              'SJF 순서와 FIFO 페이지 교체를 코드로 직접 써서 대기시간과 페이지 부재를 구해요.',
              '처음 코드는 도착 순서와 최근 페이지 교체로 P1 P2 P3, 4.666667, 4다. sorted(jobs, key=jobs.get)와 memory.pop(0)으로 고쳐 P2 P3 P1, 2.666667, 6을 확인한다. 채점은 다른 작업·참조열·프레임 수로 실행한다.',
              'SJF 순서와 FIFO 페이지 교체를 코드로 직접 써서 대기시간과 페이지 부재를 구해요.\n\n'
              'P1·P2·P3은 모두 시각 0에 도착하고 실행시간은 jobs의 값이에요. 비선점 SJF는 실행시간이 짧은 작업부터 끝까지 실행해요. '
              '별도 메모리는 빈 프레임 frames개에서 참조열 refs를 처리해요. FIFO는 프레임이 가득 찼을 때 가장 먼저 들어온 페이지를 빼요. '
              '`sorted(jobs, key=jobs.get)`는 값이 작은 키부터 정렬하고, `memory.pop(0)`은 목록 맨 앞을 빼요.',
              '두 주석의 지시대로 고치세요. 채점은 다른 작업·참조열·프레임 수로도 실행해요.',
              ['코드 실행을 눌러 수정 전 결과를 확인하세요.', '`order = list(jobs)`를 `order = sorted(jobs, key=jobs.get)`로 고치세요.',
               '`memory.pop()`을 `memory.pop(0)`으로 고치세요.', '다시 실행해 결과를 확인하고 작성한 코드를 제출하세요.'],
              o15, o15_sol, p15, {p15.actions[-1]['text']: 'FIFO와 최근 페이지 교체의 실제 차이를 말해요.'},
              cases=[{'jobs': {'A': 3, 'B': 1, 'C': 2, 'D': 5}, 'refs': [7, 0, 1, 2, 0, 3, 0, 4], 'frames': 3},
                     {'jobs': {'X': 4, 'Y': 4}, 'refs': [1, 2, 1, 3, 1], 'frames': 2}],
              reject=[([['order = sorted(jobs, key=jobs.get)\n', 'order = list(jobs)\n']], 'Arrival order (FCFS)'),
                      ([['            memory.pop(0)\n', '            memory.pop()\n']], 'Evicting the newest page')],
              accept=[([['order = sorted(jobs, key=jobs.get)\n', 'order = sorted(jobs, key=lambda name: jobs[name])\n']], 'lambda key')]),
]


# Issue #12 (2026-12-06): steps 1-14 (hand calculations and term choices) become one-line coding steps.
# Each program models the concept on prepared values and prints the exam term (FCFS, SJF, 반환 시간, RR,
# 페이지 번호, 물리 주소, 페이지 폴트, FIFO, LRU, 순환 대기, 교착 회피, 대기 상태) next to its result.
FCFS = 'jobs = {"A": 4, "B": 2}\norder = ["A", "B"]\n'
os1 = (FCFS + '# FCFS는 먼저 도착한 순서대로 끝까지 실행해요. 둘 다 시각 0에 도착했어요.\ntime = 0\nwaits = {}\nfor name in order:\n'
       '    # 이 줄을 고쳐 작업이 시작하기 전까지 기다린 시간(지금 시각)을 담으세요.\n    waits[name] = jobs[name]\n    time += jobs[name]\n'
       'print("FCFS 대기 시간:", waits)\n')
os2 = (FCFS + 'time = 0\nwaits = []\nfor name in order:\n    waits.append(time)\n    time += jobs[name]\nprint("대기 시간:", waits)\n'
       '# 이 줄을 고쳐 대기 시간의 평균을 구하세요.\naverage = sum(waits)\nprint("FCFS 평균 대기 시간:", average)\n')
os3 = ('jobs = {"A": 4, "B": 2}\nremaining = dict(jobs)\ntime = 0\norder = []\nwaits = {}\nwhile remaining:\n'
       '    # 이 줄을 고쳐 남은 작업 중 실행시간이 가장 짧은 작업을 고르세요. 비선점 SJF예요.\n    name = next(iter(remaining))\n'
       '    order.append(name)\n    waits[name] = time\n    time += remaining.pop(name)\nprint("SJF 순서:", order)\nprint("SJF 대기 시간:", waits)\n')
os4 = ('jobs = {"A": 4, "B": 2}\narrival = {"A": 0, "B": 0}\norder = ["B", "A"]\ntime = 0\nturnaround = {}\nfor name in order:\n'
       '    start = max(time, arrival[name])\n    time = start + jobs[name]\n'
       '    # 이 줄을 고쳐 반환 시간(도착부터 끝날 때까지)을 담으세요.\n    turnaround[name] = start - arrival[name]\n'
       'print("반환 시간:", turnaround)\n')
os5 = ('jobs = {"A": 4, "B": 2}\nquantum = 2\nqueue = list(jobs)\nleft = dict(jobs)\ntime = 0\nfinish = {}\nwhile queue:\n'
       '    name = queue.pop(0)\n    run = min(quantum, left[name])\n    time += run\n    left[name] -= run\n    if left[name] == 0:\n'
       '        finish[name] = time\n    else:\n        # 이 줄을 고쳐 남은 작업을 준비 큐의 맨 뒤로 보내세요.\n        queue.insert(0, name)\n'
       'print("RR 종료 시각:", finish)\n')
os6 = ('page_size = 4\naddress = 9\n# 이 줄을 고쳐 페이지 번호(주소를 페이지 크기로 나눈 몫)를 구하세요.\npage = address % page_size\n'
       'offset = address % page_size\nprint("페이지 번호:", page, "오프셋:", offset)\n')
os7 = ('page_size = 4\naddress = 9\n# 페이지 번호 자리에 그 페이지가 실린 프레임 번호가 있어요.\npage_table = [3, 7, 5]\npage = address // page_size\noffset = address % page_size\n'
       'frame = page_table[page]\n# 이 줄을 고쳐 프레임 번호와 오프셋으로 물리 주소를 계산하세요.\nphysical = frame + offset\n'
       'print("페이지", page, "→ 프레임", frame, "물리 주소:", physical)\n')
os8 = ('# 메모리에 올라와 있는 페이지예요.\nmemory = [0, 2]\n# 이 프로세스가 쓸 수 있는 페이지예요.\nallowed = [0, 1, 2]\npage = 1\n'
       'if page not in allowed:\n    result = "보호 오류"\n# 이 줄을 고쳐 쓸 수 있는 페이지가 메모리에 없을 때 페이지 폴트로 판단하세요.\nelif page in memory:\n'
       '    result = "페이지 폴트"\nelse:\n    result = "메모리 접근 성공"\nprint("페이지", page, "→", result)\n')
os9 = ('frames = 2\nrefs = [1, 2, 1, 3]\nmemory = []\nloaded = {}\nfor t, page in enumerate(refs):\n    if page in memory:\n        continue\n'
       '    if len(memory) == frames:\n        # 이 줄을 고쳐 들어온 시각이 가장 이른 페이지를 고르세요. FIFO예요.\n        victim = max(memory, key=loaded.get)\n'
       '        memory.remove(victim)\n        print("FIFO 교체:", victim)\n    memory.append(page)\n    loaded[page] = t\nprint("남은 페이지:", memory)\n')
os10 = ('frames = 2\nrefs = [1, 2, 1, 3, 1]\n# 목록 맨 앞이 가장 오래 쓰지 않은 페이지예요.\nmemory = []\nfaults = 0\nfor page in refs:\n    if page in memory:\n'
        '        memory.remove(page)\n        # 이 줄을 고쳐 다시 쓴 페이지를 가장 최근에 쓴 자리(맨 뒤)에 넣으세요. LRU예요.\n        memory.insert(0, page)\n'
        '        continue\n    faults += 1\n    if len(memory) == frames:\n        memory.pop(0)\n    memory.append(page)\nprint("LRU 페이지 폴트:", faults, "남은 페이지:", memory)\n')
os11 = ('holds = {"A": "파일", "B": "프린터"}\nwants = {"A": "프린터", "B": "파일"}\n# 자원을 가진 작업을 찾아 누가 누구를 기다리는지 만들어요.\n'
        'owner = {res: job for job, res in holds.items()}\nwaits_for = {job: owner.get(res) for job, res in wants.items()}\n'
        'print("기다리는 상대:", waits_for)\nconditions = ["상호 배제", "점유 대기", "비선점"]\n'
        '# 이 줄을 고쳐 A가 B를, B가 A를 기다릴 때만 True가 되게 하세요.\ncycle = False\n'
        'if cycle:\n    conditions.append("순환 대기")\nprint("성립한 조건:", conditions)\nprint("교착 상태" if len(conditions) == 4 else "교착 아님")\n')
os12 = ('order = ["파일", "프린터"]\nrequests = {"A": ["파일", "프린터"], "B": ["프린터", "파일"]}\nfor job, wanted in requests.items():\n'
        '    # 이 줄을 고쳐 요청을 order의 자원 순서대로 정렬하세요.\n    granted = list(wanted)\n    print(job, "→".join(granted))\n'
        'print("모든 작업이 같은 순서로 얻으면 순환 대기가 생기지 않아요")\n')
os13 = ('available = 1\njobs = {"A": {"held": 1, "need": 2}, "B": {"held": 1, "need": 1}}\nwork = available\ndone = []\nprogress = True\nwhile progress:\n'
        '    progress = False\n    for name, job in jobs.items():\n        # 이 줄을 고쳐 더 필요한 수가 지금 남은 자원 이하일 때만 끝낼 수 있게 하세요.\n'
        '        if name not in done and job["need"] >= 0:\n            work += job["held"]\n            done.append(name)\n            progress = True\n'
        'print("안전 순서:", done)\nprint("교착 회피: 요청 허용" if len(done) == len(jobs) else "교착 회피: 요청 보류")\n')
os14 = ('state = "실행"\nevent = "디스크 읽기 요청"\n# 이 표의 한 값을 고쳐 I/O를 요청한 실행 중 작업이 대기 상태로 가게 하세요.\n'
        'transitions = {\n    ("실행", "디스크 읽기 요청"): "준비",\n    ("실행", "할당 시간 끝"): "준비",\n    ("대기", "디스크 읽기 완료"): "준비",\n'
        '    ("준비", "CPU 배정"): "실행",\n}\nprint(state, "→", transitions[(state, event)])\n')


def edit(before, after):
    return f'`{before.strip()}`를 `{after.strip()}`로 고치세요.'


SPECS += [
    one_line_step('stp_fcc59cb2-5f67-4aa5-9401-168368335301', 'FCFS의 대기 시간을 코드로 구하세요',
                  'FCFS(선입선처리)에서 각 작업의 대기 시간을 코드로 구해요.',
                  '자, 작업 A는 4, B는 2시간이 필요해요. 둘 다 시각 0에 도착했어요.\n\n'
                  'FCFS(선입선처리)는 먼저 온 작업부터 끝까지 실행해요. 대기 시간은 도착부터 처음 실행될 때까지 기다린 시간이에요. '
                  '반복문의 time은 지금 작업이 시작하는 시각이에요.',
                  'waits 줄을 고쳐 각 작업이 시작하기 전까지 기다린 시간을 담으세요. 채점은 다른 작업과 순서로도 실행해요.',
                  os1, '    waits[name] = jobs[name]\n', '    waits[name] = time\n',
                  ['모두 시각 0에 도착했으니 지금 시각이 곧 기다린 시간이에요.', 'jobs[name]은 이 작업이 실행될 시간이라 대기가 아니에요.'],
                  ('FCFS 순서로 실행할 때 작업마다 기다린 시간을 구하는 문제예요.', 'A는 4, B는 2예요. 기다린 시간이 아니라 각자의 실행시간이 들어갔어요.',
                   'jobs[name]을 지금 시각 time으로 바꿔요.', 'A는 0, B는 4예요. B는 A가 4시간 실행하는 동안 기다렸어요.',
                   '조심하세요. 실행시간을 대기로 적으면 먼저 온 작업이 오히려 오래 기다린 것처럼 보여요.'),
                  edit('waits[name] = jobs[name]', 'waits[name] = time'), 'waits[name] = time',
                  '이 스텝의 실제 실수(실행시간을 대기 시간으로 담기)와 그 결과를 정확히 말해요.',
                  cases=[{'jobs': {'P': 3, 'Q': 5, 'R': 1}, 'order': ['P', 'Q', 'R']}, {'jobs': {'X': 2, 'Y': 6}, 'order': ['Y', 'X']}],
                  reject=[([['    waits[name] = time\n', '    waits[name] = time + jobs[name]\n']], 'Finish time instead of wait'),
                          ([['    waits[name] = time\n', '    waits[name] = {"A": 0, "B": 4}[name]\n']], 'Typing the answer')],
                  accept=[([['    waits[name] = time\n', '    waits[name] = sum(jobs[n] for n in order[:order.index(name)])\n']], 'Sum of earlier jobs')]),
    one_line_step('stp_763d73fc-812a-4997-83fb-3fe16e82ba6a', 'FCFS의 평균 대기 시간을 코드로 구하세요',
                  'FCFS에서 작업들의 평균 대기 시간을 코드로 구해요.',
                  '같은 FCFS 실행이에요. waits에는 작업마다 기다린 시간이 차례로 들어 있어요.\n\n'
                  '평균 대기 시간은 대기 시간의 합을 작업 수로 나눈 값이에요. 시험에서는 이 값으로 스케줄링 방식을 비교해요.',
                  'average 줄을 고쳐 대기 시간의 평균을 구하세요. 채점은 작업 수가 다른 자료로도 실행해요.',
                  os2, 'average = sum(waits)\n', 'average = sum(waits) / len(waits)\n',
                  ['합을 작업 수로 나눠요. 작업 수를 2로 적으면 작업이 늘 때 틀려요.'],
                  ('FCFS 실행 결과로 평균 대기 시간을 구하는 문제예요.', '대기 시간은 0과 4인데 평균이 4로 나왔어요. 합만 구했거든요.',
                   '합을 len(waits)로 나눠요.', '평균 대기 시간은 2.0이에요. 0과 4의 평균이죠.',
                   '조심하세요. 모든 작업이 끝난 시각 6을 작업 수로 나누면 3이 나와요. 그건 평균 대기가 아니에요.'),
                  edit('average = sum(waits)', 'average = sum(waits) / len(waits)'), 'sum(waits) / len(waits)',
                  '이 스텝의 실제 실수(끝난 시각을 작업 수로 나누기)와 그 결과를 정확히 말해요.',
                  first='print("대기 시간:"', last='print("FCFS 평균',
                  cases=[{'jobs': {'A': 4, 'B': 2, 'C': 3}, 'order': ['A', 'B', 'C']}, {'jobs': {'A': 1, 'B': 5}, 'order': ['B', 'A']}],
                  reject=[([['average = sum(waits) / len(waits)\n', 'average = sum(waits) / 2\n']], 'Dividing by a fixed 2'),
                          ([['average = sum(waits) / len(waits)\n', 'average = time / len(waits)\n']], 'Dividing the finish time')],
                  accept=[([['average = sum(waits) / len(waits)\n', 'import statistics\naverage = statistics.fmean(waits)\n']], 'statistics.fmean')]),
    one_line_step('stp_afa07590-46fb-4b39-8515-e676adae6be2', 'SJF로 짧은 작업을 먼저 고르세요',
                  '비선점 SJF가 실행시간이 짧은 작업부터 고르는 규칙을 코드로 써요.',
                  '같은 A(4시간)와 B(2시간)가 시각 0에 도착했어요.\n\n'
                  'SJF(최단 작업 우선)는 남은 작업 중 실행시간이 가장 짧은 작업을 먼저 실행해요. '
                  '비선점이라 한 번 시작한 작업은 끝까지 실행해요. `min(remaining, key=remaining.get)`은 값이 가장 작은 키를 골라요.',
                  'name 줄을 고쳐 남은 작업 중 실행시간이 가장 짧은 작업을 고르세요. 채점은 다른 작업 묶음으로도 실행해요.',
                  os3, '    name = next(iter(remaining))\n', '    name = min(remaining, key=remaining.get)\n',
                  ['remaining의 값이 남은 실행시간이에요. 값이 가장 작은 작업을 먼저 실행해요.'],
                  ('비선점 SJF가 다음 작업을 고르는 규칙을 코드로 쓰는 문제예요.', '순서가 A, B예요. 도착 순서대로 골랐으니 FCFS와 같아요.',
                   'min과 key=remaining.get으로 가장 짧은 작업을 골라요.', '순서가 B, A로 바뀌었어요. A의 대기 시간은 2로 줄었죠.',
                   '조심하세요. max를 쓰면 긴 작업이 앞서서 짧은 작업들의 대기가 길어져요.'),
                  edit('name = next(iter(remaining))', 'name = min(remaining, key=remaining.get)'), 'min(remaining, key=remaining.get)',
                  '이 스텝의 실제 실수(max로 긴 작업 먼저 고르기)와 그 결과를 정확히 말해요.',
                  first='print("SJF 순서', last='print("SJF 대기',
                  cases=[{'jobs': {'P': 6, 'Q': 2, 'R': 4}}, {'jobs': {'A': 1, 'B': 3, 'C': 2}}],
                  reject=[([['    name = min(remaining, key=remaining.get)\n', '    name = max(remaining, key=remaining.get)\n']], 'Longest job first')],
                  accept=[([['    name = min(remaining, key=remaining.get)\n', '    name = min(remaining, key=lambda n: remaining[n])\n']], 'lambda key')]),
    one_line_step('stp_35747720-519b-4e3e-a0be-98306a8a4c6e', '반환 시간을 대기 시간과 나눠 구하세요',
                  '반환 시간이 도착부터 작업이 끝날 때까지의 시간임을 코드로 확인해요.',
                  'SJF 순서 B→A로 실행해요. arrival은 각 작업이 도착한 시각이에요.\n\n'
                  '반환 시간(turnaround time)은 도착부터 끝날 때까지 걸린 시간이에요. 대기 시간은 도착부터 시작까지예요. '
                  '반복문에서 start는 시작 시각, time은 이 작업이 끝난 시각이에요.',
                  'turnaround 줄을 고쳐 도착부터 끝날 때까지의 반환 시간을 담으세요. 채점은 도착 시각이 다른 자료로도 실행해요.',
                  os4, '    turnaround[name] = start - arrival[name]\n', '    turnaround[name] = time - arrival[name]\n',
                  ['time은 이 작업이 끝난 시각이에요. 끝난 시각에서 도착 시각을 빼요.', 'start에서 빼면 대기 시간이 돼요.'],
                  ('반환 시간을 대기 시간과 구별해 계산하는 문제예요.', 'B는 0, A는 2예요. 시작 시각에서 뺐으니 대기 시간이 나왔어요.',
                   'start를 끝난 시각 time으로 바꿔요.', 'B는 2, A는 6이에요. A는 시각 6에 끝나서 반환 시간이 6이죠.',
                   '조심하세요. 도착이 0이 아닌 작업은 끝난 시각만 적으면 반환 시간이 그만큼 커져요.'),
                  edit('turnaround[name] = start - arrival[name]', 'turnaround[name] = time - arrival[name]'), 'time - arrival[name]',
                  '이 스텝의 실제 실수(도착 시각을 빼지 않고 끝난 시각만 쓰기)와 그 결과를 정확히 말해요.',
                  cases=[{'jobs': {'A': 4, 'B': 2}, 'arrival': {'A': 0, 'B': 1}, 'order': ['A', 'B']},
                         {'jobs': {'A': 3, 'B': 1, 'C': 2}, 'arrival': {'A': 0, 'B': 0, 'C': 2}, 'order': ['B', 'A', 'C']}],
                  reject=[([['    turnaround[name] = time - arrival[name]\n', '    turnaround[name] = time\n']], 'Finish time without arrival'),
                          ([['    turnaround[name] = time - arrival[name]\n', '    turnaround[name] = jobs[name]\n']], 'Only the run time')],
                  accept=[([['    turnaround[name] = time - arrival[name]\n', '    turnaround[name] = start + jobs[name] - arrival[name]\n']], 'Start plus run time')]),
    one_line_step('stp_82248550-1e38-4e04-88fc-da2498b9ccba', 'RR의 준비 큐를 코드로 돌리세요',
                  'RR(라운드 로빈)이 할당량만큼 실행한 작업을 준비 큐 맨 뒤로 보내는 규칙을 코드로 써요.',
                  '같은 A(4시간)와 B(2시간)를 RR로 실행해요. 할당량(quantum)은 2예요.\n\n'
                  'RR(라운드 로빈)은 할당량만큼 실행한 뒤 남은 작업을 준비 큐의 맨 뒤로 보내요. '
                  '준비 큐는 CPU를 받을 차례를 기다리는 작업의 줄이에요. queue.pop(0)이 줄 맨 앞을 꺼내요.',
                  'queue 줄을 고쳐 남은 작업을 준비 큐의 맨 뒤로 보내세요. 채점은 작업과 할당량이 다른 자료로도 실행해요.',
                  os5, '        queue.insert(0, name)\n', '        queue.append(name)\n',
                  ['append는 줄 맨 뒤에 넣어요. 맨 앞에 넣으면 같은 작업이 바로 다시 실행돼요.'],
                  ('RR이 작업을 번갈아 실행하는 규칙을 코드로 쓰는 문제예요.', 'A가 4, B가 6에 끝났어요. A를 줄 맨 앞에 다시 넣어 연달아 실행했어요.',
                   'insert(0, name)을 append(name)으로 바꿔요.', 'B가 4, A가 6에 끝나요. A와 B가 2씩 번갈아 실행했죠.',
                   '조심하세요. 남은 작업을 맨 앞에 넣으면 할당량이 끝나도 CPU를 놓지 않아서 FCFS처럼 돼요.'),
                  edit('queue.insert(0, name)', 'queue.append(name)'), 'queue.append(name)',
                  '이 스텝의 실제 실수(남은 작업을 줄 맨 앞에 넣기)와 그 결과를 정확히 말해요.',
                  cases=[{'jobs': {'A': 5, 'B': 3, 'C': 1}, 'quantum': 2}, {'jobs': {'A': 3, 'B': 3}, 'quantum': 1}],
                  reject=[([['        queue.append(name)\n', '        queue.insert(1, name)\n']], 'Second place in the queue')],
                  accept=[([['        queue.append(name)\n', '        queue += [name]\n']], 'List concatenation')]),
    one_line_step('stp_eab6d0dc-021e-4b54-bd8e-6e33660c500c', '가상 주소를 페이지 번호와 오프셋으로 나누세요',
                  '페이징에서 가상 주소를 페이지 번호와 오프셋으로 나누는 계산을 코드로 써요.',
                  '자, 이번에는 메모리예요. 페이지 크기는 4바이트, 가상 주소는 9예요.\n\n'
                  '페이징은 주소 공간을 같은 크기의 페이지로 나눠요. 페이지 번호는 주소를 페이지 크기로 나눈 몫이에요. '
                  '오프셋은 그 나머지, 페이지 안에서의 위치예요. 파이썬에서 몫은 `//`, 나머지는 `%`예요.',
                  'page 줄을 고쳐 페이지 번호를 구하세요. 채점은 다른 주소와 페이지 크기로도 실행해요.',
                  os6, 'page = address % page_size\n', 'page = address // page_size\n',
                  ['페이지 번호는 몫(//)이에요. 나머지(%)는 오프셋이에요.'],
                  ('가상 주소를 페이지 번호와 오프셋으로 나누는 문제예요.', '페이지 번호와 오프셋이 둘 다 1이에요. 페이지 번호에도 나머지를 썼거든요.',
                   '%를 몫을 구하는 //로 바꿔요.', '페이지 번호 2, 오프셋 1이에요. 9는 4씩 두 묶음 넘고 1이 남죠.',
                   '조심하세요. /로 나누면 2.25처럼 소수가 나와서 페이지 번호가 아니에요.'),
                  edit('page = address % page_size', 'page = address // page_size'), 'address // page_size',
                  '이 스텝의 실제 실수(/로 나눠 소수 페이지 번호 얻기)와 그 결과를 정확히 말해요.',
                  cases=[{'page_size': 8, 'address': 30}, {'page_size': 4, 'address': 11}],
                  reject=[([['page = address // page_size\n', 'page = address / page_size\n']], 'True division'),
                          ([['page = address // page_size\n', 'page = round(address / page_size)\n']], 'Rounding instead of the quotient')],
                  accept=[([['page = address // page_size\n', 'page, _ = divmod(address, page_size)\n']], 'divmod')]),
    one_line_step('stp_87a7a7dd-1205-491e-852d-53bd79a74e3c', '페이지 테이블로 물리 주소를 계산하세요',
                  '페이지 테이블의 프레임 번호와 오프셋으로 물리 주소를 계산해요.',
                  '같은 가상 주소 9예요. page_table은 페이지 번호 자리에 그 페이지가 실린 프레임 번호를 담고 있어요.\n\n'
                  '물리 주소는 프레임의 시작 위치에 오프셋을 더한 값이에요. 프레임의 시작 위치는 프레임 번호 × 페이지 크기예요.',
                  'physical 줄을 고쳐 프레임 번호와 오프셋으로 물리 주소를 계산하세요. 채점은 다른 페이지 테이블로도 실행해요.',
                  os7, 'physical = frame + offset\n', 'physical = frame * page_size + offset\n',
                  ['프레임 번호에 페이지 크기를 곱해야 그 프레임이 시작하는 주소가 돼요.'],
                  ('페이지 테이블로 가상 주소를 물리 주소로 옮기는 문제예요.', '페이지 2가 프레임 5에 있는데 물리 주소가 6이에요. 프레임 번호를 주소처럼 더했어요.',
                   'frame에 page_size를 곱해 프레임의 시작 주소로 만들어요.', '물리 주소는 21이에요. 프레임 5는 20에서 시작하고 오프셋 1을 더했죠.',
                   '조심하세요. page에 페이지 크기를 곱하면 가상 주소가 그대로 돌아와요. 프레임 번호를 써야 해요.'),
                  edit('physical = frame + offset', 'physical = frame * page_size + offset'), 'frame * page_size + offset',
                  '이 스텝의 실제 실수(페이지 번호로 곱해 가상 주소 그대로 얻기)와 그 결과를 정확히 말해요.',
                  cases=[{'page_size': 8, 'address': 30, 'page_table': [2, 6, 1, 4]}, {'page_size': 4, 'address': 3, 'page_table': [7]}],
                  reject=[([['physical = frame * page_size + offset\n', 'physical = page * page_size + offset\n']], 'Using the page number')],
                  accept=[([['physical = frame * page_size + offset\n', 'physical = frame * page_size + address % page_size\n']], 'Offset recomputed')]),
    one_line_step('stp_6377b931-10cf-4e52-a5a5-ec5db79583ef', '페이지 폴트와 보호 오류를 나누세요',
                  '쓸 수 있는 페이지가 메모리에 없을 때 페이지 폴트로 판단하는 조건을 코드로 써요.',
                  'memory에는 지금 메모리에 올라와 있는 페이지가 있어요. allowed는 이 프로세스가 쓸 수 있는 페이지예요.\n\n'
                  '페이지 폴트는 쓸 수 있는 페이지가 아직 메모리에 없을 때 생겨요. 운영체제가 디스크에서 그 페이지를 읽어 와요. '
                  '허용되지 않은 주소에 접근하면 보호 오류예요.',
                  'elif 줄을 고쳐 쓸 수 있는 페이지가 메모리에 없을 때 페이지 폴트로 판단하세요. 채점은 다른 페이지로도 실행해요.',
                  os8, 'elif page in memory:\n', 'elif page not in memory:\n',
                  ['allowed를 통과한 페이지 중 메모리에 없는 것이 페이지 폴트예요.'],
                  ('페이지 폴트와 보호 오류를 구별하는 조건을 쓰는 문제예요.', '페이지 1이 메모리에 없는데 접근 성공이 나왔어요. 조건이 거꾸로예요.',
                   'in을 not in으로 바꿔요.', '페이지 1 → 페이지 폴트예요. 쓸 수 있지만 아직 메모리에 없었죠.',
                   '조심하세요. allowed만 보고 페이지 폴트라고 하면 메모리에 있는 페이지도 폴트로 잘못 나와요.'),
                  edit('elif page in memory:', 'elif page not in memory:'), 'elif page not in memory:',
                  '이 스텝의 실제 실수(allowed만 확인해 모든 페이지를 폴트로 판단하기)와 그 결과를 정확히 말해요.',
                  cases=[{'memory': [0, 2], 'allowed': [0, 1, 2], 'page': 2}, {'memory': [1], 'allowed': [0, 1], 'page': 3},
                         {'memory': [1], 'allowed': [0, 1], 'page': 0}],
                  reject=[([['elif page not in memory:\n', 'elif page in allowed:\n']], 'Checking only the allowed list')],
                  accept=[([['elif page not in memory:\n', 'elif memory.count(page) == 0:\n']], 'list.count')]),
    one_line_step('stp_20c4c025-4b91-4385-ba3b-cc96eebb2227', 'FIFO로 가장 먼저 들어온 페이지를 교체하세요',
                  'FIFO 페이지 교체가 가장 먼저 들어온 페이지를 내보내는 규칙을 코드로 써요.',
                  '프레임은 2개, 참조열은 1→2→1→3이에요. loaded에는 페이지마다 메모리에 들어온 시각이 있어요.\n\n'
                  'FIFO 교체는 프레임이 가득 찼을 때 가장 먼저 들어온 페이지를 내보내요. 최근에 다시 썼는지는 보지 않아요.',
                  'victim 줄을 고쳐 들어온 시각이 가장 이른 페이지를 고르세요. 채점은 다른 참조열과 프레임 수로도 실행해요.',
                  os9, '        victim = max(memory, key=loaded.get)\n', '        victim = min(memory, key=loaded.get)\n',
                  ['loaded의 값이 들어온 시각이에요. 가장 작은 값이 가장 먼저 들어온 페이지예요.', '중간에 다시 참조해도 들어온 시각은 바뀌지 않아요.'],
                  ('FIFO가 내보낼 페이지를 고르는 규칙을 쓰는 문제예요.', '2를 내보냈어요. 가장 늦게 들어온 페이지를 골랐거든요.',
                   'max를 min으로 바꿔 가장 먼저 들어온 페이지를 골라요.', '1을 내보냈어요. FIFO는 들어온 순서만 보거든요.',
                   '조심하세요. 최근 참조를 보고 2를 내보내면 LRU예요. FIFO는 다시 참조한 기록을 무시해요.'),
                  edit('victim = max(memory, key=loaded.get)', 'victim = min(memory, key=loaded.get)'), 'min(memory, key=loaded.get)',
                  '이 스텝의 실제 실수(최근 참조로 골라 LRU처럼 교체하기)와 그 결과를 정확히 말해요.',
                  first='print("FIFO 교체', last='print("남은 페이지',
                  cases=[{'frames': 3, 'refs': [7, 0, 1, 2, 0, 3]}, {'frames': 2, 'refs': [1, 2, 3, 1, 4]}],
                  reject=[([['        victim = min(memory, key=loaded.get)\n', '        victim = memory[-1]\n']], 'The newest page')],
                  accept=[([['        victim = min(memory, key=loaded.get)\n', '        victim = memory[0]\n']], 'Front of the list')]),
    one_line_step('stp_eda7d8c6-921d-4f0f-b61f-3759f8324c05', 'LRU로 최근 사용 이력을 반영하세요',
                  'LRU 페이지 교체가 다시 쓴 페이지를 가장 최근 자리로 옮기는 규칙을 코드로 써요.',
                  '프레임은 2개, 참조열은 1→2→1→3→1이에요. memory 목록의 맨 앞이 가장 오래 쓰지 않은 페이지예요.\n\n'
                  'LRU 교체는 가장 오랫동안 쓰지 않은 페이지를 내보내요. 그래서 이미 있는 페이지를 다시 쓰면 그 페이지를 가장 최근 자리로 옮겨요.',
                  'memory 줄을 고쳐 다시 쓴 페이지를 가장 최근에 쓴 자리(맨 뒤)에 넣으세요. 채점은 다른 참조열과 프레임 수로도 실행해요.',
                  os10, '        memory.insert(0, page)\n', '        memory.append(page)\n',
                  ['맨 뒤가 가장 최근에 쓴 자리예요. 교체할 때는 맨 앞을 빼요.'],
                  ('LRU가 최근 사용 이력을 기록하는 규칙을 쓰는 문제예요.', '페이지 폴트가 4예요. 다시 쓴 1을 맨 앞에 넣어 가장 먼저 내보냈어요.',
                   'insert(0, page)를 append(page)로 바꿔요.', '페이지 폴트가 3이에요. 3이 들어올 때 오래 안 쓴 2가 나갔죠.',
                   '조심하세요. 다시 쓴 페이지를 맨 앞에 두면 가장 최근에 쓴 페이지를 가장 먼저 버려요.'),
                  edit('memory.insert(0, page)', 'memory.append(page)'), 'memory.append(page)#1',
                  '이 스텝의 실제 실수(다시 쓴 페이지를 맨 앞에 두기)와 그 결과를 정확히 말해요.',
                  cases=[{'frames': 3, 'refs': [7, 0, 1, 2, 0, 3, 0, 4]}, {'frames': 2, 'refs': [1, 2, 3, 1, 2, 3, 1]}],
                  reject=[([['        memory.append(page)\n', '        memory.insert(1, page)\n']], 'Second slot')],
                  accept=[([['        memory.append(page)\n', '        memory += [page]\n']], 'List concatenation')]),
    one_line_step('stp_b9f70d0f-1b50-4b15-8f69-71e102df4f66', '교착 상태의 네 조건을 코드로 확인하세요',
                  '교착 상태의 네 조건 중 순환 대기를 기다림 관계로 판단해요.',
                  '자, 두 작업이 자원을 하나씩 가진 채 다른 자원을 기다려요. holds는 가진 자원, wants는 기다리는 자원이에요.\n\n'
                  '교착 상태(deadlock)는 상호 배제·점유 대기·비선점·순환 대기가 모두 성립할 때 생겨요. '
                  '이 프로그램은 앞의 세 조건이 성립한다고 두고, 순환 대기만 기다림 관계로 확인해요. waits_for는 각 작업이 기다리는 상대예요.',
                  'cycle 줄을 고쳐 A가 B를, B가 A를 기다릴 때만 True가 되게 하세요. 채점은 다른 자원 관계로도 실행해요.',
                  os11, 'cycle = False\n', 'cycle = waits_for["A"] == "B" and waits_for["B"] == "A"\n',
                  ['A가 B를 기다리고 B도 A를 기다려야 원을 이뤄요. 한쪽만 기다리면 순환 대기가 아니에요.'],
                  ('교착 상태의 마지막 조건인 순환 대기를 판단하는 문제예요.', 'A는 B를, B는 A를 기다리는데 조건이 셋뿐이에요. cycle이 늘 False거든요.',
                   '서로를 기다리는지 두 방향을 모두 확인해요.', '네 조건이 모두 성립해서 교착 상태예요. 둘은 서로 놓지 않고 기다리죠.',
                   '조심하세요. A가 B를 기다리는지만 보면 B가 다른 자원을 기다릴 때도 교착이라고 잘못 판단해요.'),
                  edit('cycle = False', 'cycle = waits_for["A"] == "B" and waits_for["B"] == "A"'), 'waits_for["B"] == "A"',
                  '이 스텝의 실제 실수(한쪽 방향만 확인하기)와 그 결과를 정확히 말해요.',
                  first='print("기다리는', last='print("교착',
                  cases=[{'holds': {'A': '파일', 'B': '프린터'}, 'wants': {'A': '프린터', 'B': '스캐너'}},
                         {'holds': {'A': 'DB', 'B': '로그'}, 'wants': {'A': '로그', 'B': 'DB'}}],
                  reject=[([['cycle = waits_for["A"] == "B" and waits_for["B"] == "A"\n', 'cycle = waits_for["A"] == "B"\n']], 'Checking only one direction'),
                          ([['cycle = waits_for["A"] == "B" and waits_for["B"] == "A"\n', 'cycle = True\n']], 'Always a cycle')],
                  accept=[([['cycle = waits_for["A"] == "B" and waits_for["B"] == "A"\n', 'cycle = (waits_for["A"], waits_for["B"]) == ("B", "A")\n']], 'Tuple comparison')]),
    one_line_step('stp_e88d4cd4-24ff-4f18-b1bc-0ab566242cc4', '자원 순서 규칙으로 순환 대기를 막으세요',
                  '모든 작업이 같은 순서로 자원을 얻게 해 순환 대기를 예방해요.',
                  '같은 파일과 프린터예요. 이번에는 교착 상태를 예방하는 규칙을 코드로 써요.\n\n'
                  'order는 모든 작업이 자원을 얻는 정해진 순서예요. 모두 이 순서로만 얻으면 서로 반대 순서로 기다릴 수 없어요. '
                  '그래서 순환 대기가 생기지 않아요. `sorted(wanted, key=order.index)`는 order에서의 위치로 정렬해요.',
                  'granted 줄을 고쳐 요청을 order의 자원 순서대로 정렬하세요. 채점은 다른 순서와 요청으로도 실행해요.',
                  os12, '    granted = list(wanted)\n', '    granted = sorted(wanted, key=order.index)\n',
                  ['order에서의 위치로 정렬해요. 이름의 가나다순은 정해진 자원 순서가 아니에요.'],
                  ('자원 순서 규칙으로 순환 대기를 막는 문제예요.', 'B가 프린터를 먼저 얻어요. A와 반대 순서라 서로 기다릴 수 있어요.',
                   'sorted와 key=order.index로 정해진 순서대로 정렬해요.', '이제 A와 B 모두 파일→프린터 순서예요. 순환 대기를 막는 규칙이죠.',
                   '조심하세요. sorted(wanted)만 쓰면 가나다순이 돼요. order가 바뀌면 순서가 어긋나요.'),
                  edit('granted = list(wanted)', 'granted = sorted(wanted, key=order.index)'), 'sorted(wanted, key=order.index)',
                  '이 스텝의 실제 실수(가나다순 정렬)와 그 결과를 정확히 말해요.',
                  first='    print(job', last='print("모든',
                  cases=[{'order': ['프린터', '파일', '스캐너'], 'requests': {'A': ['스캐너', '파일'], 'B': ['파일', '프린터', '스캐너']}},
                         {'order': ['프린터', '파일'], 'requests': {'A': ['파일', '프린터'], 'B': ['프린터']}}],
                  reject=[([['    granted = sorted(wanted, key=order.index)\n', '    granted = sorted(wanted)\n']], 'Alphabetical order'),
                          ([['    granted = sorted(wanted, key=order.index)\n', '    granted = list(order)\n']], 'All resources in order')],
                  accept=[([['    granted = sorted(wanted, key=order.index)\n', '    granted = [res for res in order if res in wanted]\n']], 'Filter over order')]),
    one_line_step('stp_309794ec-e4ba-457b-b05a-2f5e495040e7', '안전 순서를 찾아 교착 회피를 판단하세요',
                  '자원을 주기 전 안전한 완료 순서가 있는지 확인하는 교착 회피를 코드로 써요.',
                  '남은 자원(available)은 1개예요. jobs에는 작업마다 가진 수(held)와 더 필요한 수(need)가 있어요.\n\n'
                  '교착 회피는 자원을 주기 전에 모든 작업이 끝날 수 있는 순서(안전 순서)가 있는지 확인해요. 은행원 알고리즘이 대표예요. '
                  '더 필요한 수가 지금 남은 자원(work) 이하인 작업은 끝낼 수 있어요. 끝나면 가진 자원을 돌려줘서 work가 늘어요.',
                  'if 줄을 고쳐 더 필요한 수가 지금 남은 자원 이하일 때만 끝낼 수 있게 하세요. 채점은 자원이 부족한 자료로도 실행해요.',
                  os13, '        if name not in done and job["need"] >= 0:\n', '        if name not in done and job["need"] <= work:\n',
                  ['work는 지금 쓸 수 있는 자원이에요. 더 필요한 수가 work 이하여야 끝낼 수 있어요.'],
                  ('교착 회피가 안전 순서를 찾는 조건을 쓰는 문제예요.', 'A, B 순서로 허용했어요. 남은 자원을 보지 않아 A가 끝날 수 있다고 봤어요.',
                   'need가 work 이하인지 확인해요.', '안전 순서가 B, A예요. B가 끝나 자원을 돌려준 뒤 A가 끝나죠.',
                   '조심하세요. 남은 자원과 비교하지 않으면 자원이 모자랄 때도 요청을 허용해서 교착을 막지 못해요.'),
                  edit('job["need"] >= 0', 'job["need"] <= work'), 'job["need"] <= work',
                  '이 스텝의 실제 실수(남은 자원과 비교하지 않기)와 그 결과를 정확히 말해요.',
                  first='print("안전', last='print("교착',
                  cases=[{'available': 0, 'jobs': {'A': {'held': 1, 'need': 2}, 'B': {'held': 1, 'need': 1}}},
                         {'available': 2, 'jobs': {'A': {'held': 1, 'need': 3}, 'B': {'held': 2, 'need': 2}, 'C': {'held': 1, 'need': 4}}}],
                  reject=[([['job["need"] <= work', 'job["need"] < work']], 'Strictly less than')],
                  accept=[([['job["need"] <= work', 'work >= job["need"]']], 'Reversed comparison')]),
    one_line_step('stp_3f6e002f-bc09-438d-a6ab-27f340de8bef', 'I/O 요청을 대기 상태로 보내세요',
                  '프로세스 상태 전이에서 I/O를 요청한 작업이 대기 상태로 가는 것을 코드로 확인해요.',
                  '실행 중인 작업이 디스크 응답을 기다려요. transitions는 (지금 상태, 사건)마다 다음 상태를 적은 표예요.\n\n'
                  '준비 상태는 CPU만 받으면 바로 실행할 수 있는 상태예요. 대기 상태는 I/O 같은 사건이 끝나기를 기다리는 상태예요. '
                  '할당 시간이 끝난 작업은 준비로, I/O를 요청한 작업은 대기로 가요.',
                  '표의 한 값을 고쳐 I/O를 요청한 실행 중 작업이 대기 상태로 가게 하세요. 채점은 다른 상태와 사건으로도 실행해요.',
                  os14, '    ("실행", "디스크 읽기 요청"): "준비",\n', '    ("실행", "디스크 읽기 요청"): "대기",\n',
                  ['I/O 완료를 기다리는 동안은 CPU를 줘도 실행할 수 없어요. 그래서 준비가 아니라 대기예요.'],
                  ('I/O를 요청한 작업의 다음 상태를 정하는 문제예요.', '실행 → 준비예요. 디스크를 기다리는데 CPU만 받으면 된다고 적혀 있어요.',
                   '디스크 읽기 요청의 다음 상태를 대기로 바꿔요.', '실행 → 대기예요. 디스크 읽기가 끝나면 그때 준비로 가죠.',
                   '조심하세요. 할당 시간 끝까지 대기로 바꾸면 안 돼요. 그 작업은 CPU만 받으면 되니 준비예요.'),
                  edit('("실행", "디스크 읽기 요청"): "준비"', '("실행", "디스크 읽기 요청"): "대기"'), '("실행", "디스크 읽기 요청"): "대기"',
                  '이 스텝의 실제 실수(할당 시간 끝도 대기로 보내기)와 그 결과를 정확히 말해요.',
                  cases=[{'state': '실행', 'event': '디스크 읽기 요청'}, {'state': '실행', 'event': '할당 시간 끝'}, {'state': '대기', 'event': '디스크 읽기 완료'}],
                  reject=[([['    ("실행", "할당 시간 끝"): "준비",\n', '    ("실행", "할당 시간 끝"): "대기",\n']], 'Every interruption waits')],
                  accept=[([['print(state, "→", transitions[(state, event)])\n', 'print(state, "→", transitions.get((state, event)))\n']], 'dict.get lookup')]),
]
