"""engineer-build: every step is a coding step (issue #12, 2026-12-06).

Steps 1-10 used to be judgment choices and version fills; each is now a one-line edit in a small model of
the idea (packaging a build artifact, building from the verified commit, the SHA-256 integrity check, the
missing prerequisites for the install manual, SemVer PATCH/MINOR/MAJOR bumps, numeric version comparison,
a changelog line with the real effect, rollback readiness). The final challenge used to ask for three
version strings; it now classifies each change and computes its next version, so the SemVer terms are
printed next to every result. Prepared cases rerun with other versions, files and states, so a typed answer
and the named common mistakes fail."""
from _kit import Script, code_step, one_line_step

PRD_SCOPE = ['2챕터·3단원·11스텝으로 같은 상황을 점진적으로 바꿔요.',
             '빌드 출처·해시 무결성·설치 준비·SemVer·변경 이력·되돌림 준비를 작은 Python 모델의 한 줄을 고쳐 실행해요. '
             '마지막 도전은 변경을 MAJOR·MINOR·PATCH로 분류하고 다음 버전을 계산해요.']
PRD_GRADING = ['모든 스텝: 시작 코드는 실패하고 정답은 통과해요. 실제 Python으로 실행하고 준비 값을 바꾼 사례로 다시 실행해, 결과를 적은 답과 흔한 실수를 거절해요.',
               '마지막 도전: 다른 현재 버전과 변경 목록(호환성을 깨면서 기능도 더한 변경 포함)으로 실행해, 분류 순서가 틀린 답과 PATCH를 0으로 되돌리지 않은 답을 거절해요.']

b1 = ('def package(files, version):\n    # 빌드·패키징: 소스 파일을 묶어 설치할 산출물(배포 파일)을 만들어요.\n'
      '    return {"name": f"stock-{version}.zip", "contents": sorted(files)}\n\n\n'
      'source = ["app.py", "view.py"]\nversion = "1.4.3"\n# 수정한 소스를 저장했어요. 이 줄을 고쳐 소스를 빌드·패키징한 배포 파일을 dist에 담으세요.\ndist = []\n'
      'print("소스:", source)\nprint("배포 파일:", [item["name"] for item in dist])\n')
b2 = ('# 커밋 a1f3을 검사해 통과했어요. 그 뒤 소스를 더 고쳐 지금 커밋(head)은 c9e2예요.\nverified = {"commit": "a1f3", "tests": "통과"}\nhead = "c9e2"\n'
      '# 이 줄을 고쳐 검증을 통과한 커밋으로 빌드하세요.\nbuild_from = head\n'
      'print("빌드 출처 커밋:", build_from)\nprint("검증한 소스와 같음:", build_from == verified["commit"])\n')
b3 = ('import hashlib\n\n# 릴리즈 페이지에 공개한 SHA-256 해시예요.\npublished = "cc79637535e1a45498980d0f5f917c05d84bab7bf541603d98094c10f8608666"\n'
      '# 내려받은 파일의 내용이에요.\ndownloaded = "재고 앱 1.4.3"\n'
      '# 이 줄을 고쳐 받은 내용의 SHA-256 해시를 구하세요.\ndigest = hashlib.md5(downloaded.encode()).hexdigest()\n'
      'print("받은 파일의 해시:", digest[:16])\nprint("무결성:", "확인됨" if digest == published else "같은 내용인지 확인되지 않음")\n')
b4 = ('requires = ["Python 3.12", "SQLite 3", "재고 앱 설치 파일"]\ninstalled = ["SQLite 3"]\n'
      '# 이 줄을 고쳐 필요한 것 중 아직 설치되지 않은 항목을 requires 순서대로 구하세요.\nmissing = []\n'
      'print("설치 매뉴얼에 적을 준비 항목:", missing)\nprint("바로 시작할 수 있음:", not missing)\n')
SEMVER = 'current = "1.4.2"\nmajor, minor, patch = map(int, current.split("."))\n'
b5 = (SEMVER + '# 공개 API를 유지한 채 표시 결함만 고쳐요. SemVer의 PATCH 변경이에요.\n# 이 줄을 고쳐 PATCH 자리만 1 올리세요.\nminor += 1\n'
      'print("PATCH 변경:", current, "→", f"{major}.{minor}.{patch}")\n')
b6 = (SEMVER + '# 기존 API를 유지하며 새 조회 기능을 더해요. SemVer의 MINOR 변경이에요.\n# 이 줄을 고쳐 MINOR를 1 올리고 PATCH를 0으로 되돌리세요.\nminor += 1\n'
      'print("MINOR 변경:", current, "→", f"{major}.{minor}.{patch}")\n')
b7 = (SEMVER + '# 기존 공개 API의 필수 인수를 바꿔요. 호출하던 코드가 깨지니 SemVer의 MAJOR 변경이에요.\n'
      '# 이 줄을 고쳐 MAJOR를 1 올리고 MINOR와 PATCH를 0으로 되돌리세요.\nmajor += 1\n'
      'print("MAJOR 변경:", current, "→", f"{major}.{minor}.{patch}")\n')
b8 = ('a = "1.10.0"\nb = "1.9.9"\n# 이 줄을 고쳐 점으로 나눈 각 자리를 숫자로 비교하세요. 지금은 글자로 비교해요.\nhigher = max(a, b)\n'
      'print("더 높은 버전:", higher)\n')
b9 = ('area = "재고 화면"\nbefore = "재고 0이 빈칸으로 보임"\nafter = "재고 0이 0으로 보임"\n'
      '# 이 줄을 고쳐 「영역: 이전 → 이후」 형식의 변경 이력 한 줄을 만드세요.\nentry = "표시 관련 버그를 수정했어요"\n'
      'print("1.4.3 변경 이력 -", entry)\n')
b10 = ('# 되돌릴 1.4.2 릴리즈에 필요한 것이에요. 새 버전은 자료 스키마를 8로 올려요.\n'
       'previous = {"산출물": "stock-1.4.2.zip", "설정": "config-1.4.2.toml", "복구 절차": "rollback-1.4.2.md", "자료 스키마": 7}\n'
       '# 배포 전에 실제로 준비해 둔 것이에요.\n'
       'ready = {"산출물": "stock-1.4.2.zip", "설정": None, "복구 절차": None, "자료 스키마": 8}\n'
       'print("준비 안 된 항목:", [k for k in previous if ready[k] != previous[k]])\n'
       '# 이 줄을 고쳐 모든 항목이 이전 릴리즈와 같을 때만 되돌릴 수 있다고 판단하세요.\ncan_rollback = ready["산출물"] == previous["산출물"]\n'
       'print("이전 릴리즈로 되돌릴 수 있음:", can_rollback)\n')


def edit(before, after):
    return f'`{before.strip()}`를 `{after.strip()}`로 고치세요.'


def swap(after, wrong, label):
    return ([[after, wrong]], label)


SEMVER_INTRO = ('SemVer는 버전을 MAJOR.MINOR.PATCH 세 숫자로 써요. '
                '기존 API와 호환되는 결함 수정은 PATCH, 호환되는 기능 추가는 MINOR, 호환을 깨는 변경은 MAJOR를 올려요. '
                '앞자리를 올리면 뒷자리는 0으로 되돌려요.')

# The final challenge: classify three independent changes from 2.4.7 and compute each next version.
b11 = '''current = "2.4.7"
changes = [
    {"name": "결함 수정", "breaks_api": False, "adds_feature": False},
    {"name": "새 공개 기능", "breaks_api": False, "adds_feature": True},
    {"name": "API 호출 변경", "breaks_api": True, "adds_feature": False},
]
major, minor, patch = map(int, current.split("."))
for change in changes:
    # 1) 이 줄을 고쳐 호환을 깨면 MAJOR, 아니고 기능을 더하면 MINOR, 나머지는 PATCH로 분류하세요.
    kind = "PATCH"
    if kind == "MAJOR":
        version = f"{major + 1}.0.0"
    elif kind == "MINOR":
        # 2) 이 줄을 고쳐 MINOR를 올릴 때 PATCH를 0으로 되돌리세요.
        version = f"{major}.{minor + 1}.{patch}"
    else:
        version = f"{major}.{minor}.{patch + 1}"
    print(change["name"], kind, current, "→", version)
'''
KIND = '    kind = "PATCH"\n'
KIND_FIX = '    kind = "MAJOR" if change["breaks_api"] else "MINOR" if change["adds_feature"] else "PATCH"\n'
MINOR = '        version = f"{major}.{minor + 1}.{patch}"\n'
MINOR_FIX = '        version = f"{major}.{minor + 1}.0"\n'
b11_sol = (b11.replace(KIND, '    # 호환을 깨는지 먼저 봐요. 기능을 더했더라도 호환을 깨면 MAJOR예요.\n' + KIND_FIX)
           .replace(MINOR, '        # 앞자리를 올리면 뒷자리는 0부터 다시 세요.\n' + MINOR_FIX))
x11 = (Script(b11)
       .say('마지막 도전이에요. 변경마다 SemVer의 종류를 정하고 다음 버전을 계산해요.', 'text:변경마다 SemVer의 종류를 정하고 다음 버전을 계산해요.')
       .run('    print(change["name"]', None)
       .say('세 변경이 모두 PATCH로 2.4.8이 됐어요. 분류가 늘 PATCH거든요.', 'output')
       .patch(KIND, KIND_FIX, '호환을 깨는지 먼저 보고, 그다음 기능 추가인지 봐요.')
       .run('    print(change["name"]', None)
       .say('결함 수정은 2.4.8, API 호출 변경은 3.0.0이에요. 그런데 새 공개 기능이 2.5.7이에요.', 'output')
       .patch(MINOR, MINOR_FIX, 'MINOR를 올릴 때 PATCH 자리를 0으로 써요.')
       .run('    print(change["name"]', None)
       .say('새 공개 기능이 2.5.0이에요. 세 변경이 PATCH 2.4.8, MINOR 2.5.0, MAJOR 3.0.0이 됐어요.', 'output')
       .say('조심하세요. 기능 추가를 먼저 확인하면 호환을 깨면서 기능도 더한 변경이 MINOR가 돼요. 호환을 먼저 봐야 해요.', 'code:change["breaks_api"]'))

SPECS = [
    one_line_step('stp_7c23a3bf-fc34-466f-96e2-3229969fabad', '소스를 빌드·패키징해 배포 파일을 만드세요',
                  '소스를 저장하는 것과 빌드·패키징으로 배포 파일을 만드는 것이 다른 단계임을 코드로 확인해요.',
                  '자, 재고가 0일 때 표시가 비어 있는 결함을 고쳤어요. 수정한 소스를 저장했죠.\n\n'
                  '소스를 저장해도 설치할 파일이 저절로 생기지는 않아요. 빌드·패키징 절차를 실행해야 배포 파일(산출물)이 생겨요. '
                  '이 코드에서는 package 함수가 그 절차예요.',
                  'dist 줄을 고쳐 소스를 빌드·패키징한 배포 파일을 dist에 담으세요. 채점은 다른 소스와 버전으로도 실행해요.',
                  b1, 'dist = []\n', 'dist = [package(source, version)]\n',
                  ['package가 소스를 묶어 배포 파일을 만들어요. 저장만으로는 dist가 비어 있어요.'],
                  ('저장한 소스에서 배포 파일을 만드는 문제예요.', '소스는 두 개인데 배포 파일은 비어 있어요. 빌드를 실행하지 않았거든요.',
                   'package(source, version)을 실행해 dist에 담아요.', '배포 파일 stock-1.4.3.zip이 생겼어요.',
                   '조심하세요. 배포 파일 이름만 적어 두면 소스가 바뀌어도 같은 이름이 나와요. 실제로 빌드해야 해요.'),
                  edit('dist = []', 'dist = [package(source, version)]'), 'package(source, version)',
                  '이 스텝의 실제 실수(빌드하지 않고 배포 파일 이름만 적기)와 그 결과를 정확히 말해요.',
                  first='print("소스', last='print("배포',
                  cases=[{'source': ['app.py', 'view.py'], 'version': '1.4.3'}, {'source': ['main.py'], 'version': '2.0.0'}],
                  reject=[swap('dist = [package(source, version)]\n', 'dist = [{"name": "stock-1.4.3.zip"}]\n', 'Typing the artifact name')],
                  accept=[swap('dist = [package(source, version)]\n', 'dist = []\ndist.append(package(source, version))\n', 'append')]),
    one_line_step('stp_e0e264fe-8230-4c94-9e2c-9d2660107957', '검증한 커밋으로 빌드하세요',
                  '검증한 소스와 실제 빌드 출처(커밋)를 맞춰야 검증 결과를 쓸 수 있음을 코드로 확인해요.',
                  '같은 수정이에요. 커밋 a1f3을 검사해 통과했어요. 그 뒤 소스를 더 고쳐 지금 커밋은 c9e2예요.\n\n'
                  '검증 결과는 검사한 그 소스에만 해당해요. 배포 파일이 검증 결과를 갖추려면 검증한 커밋으로 빌드해야 해요. '
                  '지금 커밋을 배포하려면 그 커밋을 다시 검사해야 하고요.',
                  'build_from 줄을 고쳐 검증을 통과한 커밋으로 빌드하세요. 채점은 다른 커밋으로도 실행해요.',
                  b2, 'build_from = head\n', 'build_from = verified["commit"]\n',
                  ['검증 결과는 그 커밋에만 해당해요. 빌드 출처를 검증한 커밋에 맞춰요.'],
                  ('검증한 소스와 빌드 출처를 맞추는 문제예요.', '빌드 출처가 c9e2라 검증한 소스와 달라요. 검사하지 않은 소스를 빌드했어요.',
                   'head 대신 verified의 커밋으로 빌드해요.', '빌드 출처가 a1f3이고 검증한 소스와 같아요.',
                   '조심하세요. 바뀐 줄이 적다고 이전 검증 결과를 새 커밋에 붙이면 검사하지 않은 코드가 배포돼요.'),
                  edit('build_from = head', 'build_from = verified["commit"]'), 'build_from = verified["commit"]',
                  '이 스텝의 실제 실수(이전 검증 결과를 새 커밋에 쓰기)와 그 결과를 정확히 말해요.',
                  first='print("빌드', last='print("검증',
                  cases=[{'verified': {'commit': 'a1f3', 'tests': '통과'}, 'head': 'c9e2'}, {'verified': {'commit': '7b20', 'tests': '통과'}, 'head': '88aa'}],
                  reject=[swap('build_from = verified["commit"]\n', 'build_from = "a1f3"\n', 'Typing the commit')],
                  accept=[swap('build_from = verified["commit"]\n', 'build_from = verified.get("commit")\n', 'dict.get')]),
    one_line_step('stp_d14e197e-12b2-4e16-aa8e-42f8332d88a6', 'SHA-256 해시로 무결성을 확인하세요',
                  '받은 파일의 SHA-256 해시를 공개한 해시와 비교해 무결성을 판단해요.',
                  '사용자가 릴리즈 파일을 내려받았어요. 릴리즈 페이지에는 SHA-256 해시를 공개해 뒀어요.\n\n'
                  '해시는 내용이 한 글자만 달라도 완전히 다른 값이 나와요. 받은 파일의 해시가 공개한 값과 같아야 같은 내용이라고 판단해요(무결성). '
                  '파일 이름의 버전이 같아도 내용은 다를 수 있어요. 공개한 값과 같은 알고리즘으로 계산해야 하고요.',
                  'digest 줄을 고쳐 받은 내용의 SHA-256 해시를 구하세요. 채점은 내용이 다른 파일로도 실행해요.',
                  b3, 'digest = hashlib.md5(downloaded.encode()).hexdigest()\n', 'digest = hashlib.sha256(downloaded.encode()).hexdigest()\n',
                  ['공개한 해시가 SHA-256이니 같은 알고리즘으로 계산해야 비교할 수 있어요.'],
                  ('받은 파일의 무결성을 해시로 확인하는 문제예요.', '같은 내용인지 확인되지 않았어요. 공개한 값과 다른 MD5로 계산했거든요.',
                   'md5를 sha256으로 바꿔요.', '해시가 cc796375로 시작하고 무결성이 확인됐어요.',
                   '조심하세요. digest에 공개한 해시를 그대로 넣으면 바뀐 파일도 확인됨으로 나와요. 받은 내용으로 계산해야 해요.'),
                  edit('hashlib.md5(', 'hashlib.sha256('), 'hashlib.sha256(downloaded.encode())',
                  '이 스텝의 실제 실수(공개한 해시를 그대로 쓰기)와 그 결과를 정확히 말해요.',
                  first='print("받은', last='print("무결성',
                  cases=[{'downloaded': '재고 앱 1.4.3'}, {'downloaded': '재고 앱 1.4.3 '}],
                  reject=[swap('digest = hashlib.sha256(downloaded.encode()).hexdigest()\n', 'digest = published\n', 'Copying the published hash')],
                  accept=[swap('digest = hashlib.sha256(downloaded.encode()).hexdigest()\n', 'digest = hashlib.new("sha256", downloaded.encode()).hexdigest()\n', 'hashlib.new')]),
    one_line_step('stp_75973506-b78f-4b73-aab5-4176941b6307', '설치 매뉴얼에 적을 준비 항목을 구하세요',
                  '실행에 필요한데 설치되지 않은 항목을 찾아 설치 매뉴얼의 준비 절차로 연결해요.',
                  '사용자가 앱을 시작하지 못했어요. 실행에 필요한 도구가 없었거든요.\n\n'
                  '설치 매뉴얼에는 지원 환경, 준비할 도구, 설치와 시작 절차가 들어가요. '
                  'requires는 실행에 필요한 것, installed는 사용자 컴퓨터에 이미 있는 것이에요.',
                  'missing 줄을 고쳐 필요한 것 중 아직 설치되지 않은 항목을 requires 순서대로 구하세요. 채점은 다른 환경으로도 실행해요.',
                  b4, 'missing = []\n', 'missing = [item for item in requires if item not in installed]\n',
                  ['requires를 차례로 보며 installed에 없는 것만 남겨요.'],
                  ('설치 매뉴얼에 적을 준비 항목을 찾는 문제예요.', '준비 항목이 비어 있어서 바로 시작할 수 있다고 나왔어요.',
                   'requires 중 installed에 없는 것만 모아요.', 'Python 3.12와 재고 앱 설치 파일이 빠져 있어요. 그래서 바로 시작할 수 없죠.',
                   '조심하세요. installed에서 requires에 없는 것을 찾으면 방향이 반대예요. 필요한 쪽에서 빠진 것을 찾아야 해요.'),
                  edit('missing = []', 'missing = [item for item in requires if item not in installed]'), 'if item not in installed',
                  '이 스텝의 실제 실수(차집합 방향을 거꾸로 쓰기)와 그 결과를 정확히 말해요.',
                  first='print("설치', last='print("바로',
                  cases=[{'requires': ['Java 21', 'Docker'], 'installed': ['Docker', 'Git']}, {'requires': ['Node 22'], 'installed': ['Node 22']}],
                  reject=[swap('missing = [item for item in requires if item not in installed]\n', 'missing = [item for item in installed if item not in requires]\n', 'Reversed difference'),
                          swap('missing = [item for item in requires if item not in installed]\n', 'missing = requires\n', 'Listing everything')],
                  accept=[swap('missing = [item for item in requires if item not in installed]\n', 'missing = sorted(set(requires) - set(installed), key=requires.index)\n', 'Set difference in order')]),
    one_line_step('stp_f6190c79-69e8-47a1-a525-d1adb9c0eb48', '결함 수정의 다음 버전(PATCH)을 계산하세요',
                  'SemVer에서 호환되는 결함 수정은 PATCH만 올린다는 규칙을 코드로 써요.',
                  '이 앱은 공개 API를 정의하고 SemVer를 써요. 현재 버전은 1.4.2예요.\n\n' + SEMVER_INTRO,
                  '이 줄을 고쳐 PATCH 자리만 1 올리세요. 채점은 다른 현재 버전으로도 실행해요.',
                  b5, 'minor += 1\n', 'patch += 1\n',
                  ['공개 API를 유지한 결함 수정이라 PATCH만 올려요.'],
                  ('호환되는 결함 수정의 다음 버전을 정하는 문제예요.', '1.5.2가 나왔어요. 결함 수정인데 MINOR를 올렸어요.',
                   'minor 대신 patch를 1 올려요.', '1.4.3이에요. PATCH 자리만 올랐죠.',
                   '조심하세요. 결함 수정에 MINOR를 올리면 사용자는 새 기능이 생긴 줄 알아요.'),
                  edit('minor += 1', 'patch += 1'), 'patch += 1',
                  '이 스텝의 실제 실수(결함 수정에 MINOR 올리기)와 그 결과를 정확히 말해요.',
                  cases=[{'current': '1.4.2'}, {'current': '2.9.9'}],
                  reject=[swap('patch += 1\n', 'patch = 3\n', 'Typing the patch number')],
                  accept=[swap('patch += 1\n', 'patch = patch + 1\n', 'Explicit addition')]),
    one_line_step('stp_9e94bf32-a116-4d0e-b3f2-b8df9a04e38d', '기능 추가의 다음 버전(MINOR)을 계산하세요',
                  'SemVer에서 호환되는 기능 추가는 MINOR를 올리고 PATCH를 0으로 되돌린다는 규칙을 코드로 써요.',
                  '같은 1.4.2에서 출발해요. 기존 API를 유지하며 새 조회 기능을 더해요.\n\n' + SEMVER_INTRO,
                  '이 줄을 고쳐 MINOR를 1 올리고 PATCH를 0으로 되돌리세요. 채점은 다른 현재 버전으로도 실행해요.',
                  b6, 'minor += 1\n', 'minor, patch = minor + 1, 0\n',
                  ['MINOR를 올리면 PATCH는 0부터 다시 세요.'],
                  ('호환되는 기능 추가의 다음 버전을 정하는 문제예요.', '1.5.2가 나왔어요. MINOR는 올렸는데 PATCH가 남았어요.',
                   'MINOR를 올리면서 PATCH를 0으로 써요.', '1.5.0이에요.',
                   '조심하세요. PATCH를 그대로 두면 1.5.2처럼 없던 수정 두 번이 있었던 것처럼 보여요.'),
                  edit('minor += 1', 'minor, patch = minor + 1, 0'), 'minor, patch = minor + 1, 0',
                  '이 스텝의 실제 실수(PATCH를 0으로 되돌리지 않기)와 그 결과를 정확히 말해요.',
                  cases=[{'current': '1.4.2'}, {'current': '3.0.12'}],
                  reject=[swap('minor, patch = minor + 1, 0\n', 'patch = 0\n', 'Resetting without raising')],
                  accept=[swap('minor, patch = minor + 1, 0\n', 'minor += 1\npatch = 0\n', 'Two statements')]),
    one_line_step('stp_4c744751-50dd-4eec-b07e-9d0c8614703f', '호환을 깨는 변경의 다음 버전(MAJOR)을 계산하세요',
                  'SemVer에서 호환을 깨는 변경은 MAJOR를 올리고 MINOR·PATCH를 0으로 되돌린다는 규칙을 코드로 써요.',
                  '같은 1.4.2에서 출발해요. 기존 공개 API의 필수 인수를 바꿔서, 그 API를 호출하던 코드가 깨져요.\n\n' + SEMVER_INTRO,
                  '이 줄을 고쳐 MAJOR를 1 올리고 MINOR와 PATCH를 0으로 되돌리세요. 채점은 다른 현재 버전으로도 실행해요.',
                  b7, 'major += 1\n', 'major, minor, patch = major + 1, 0, 0\n',
                  ['MAJOR를 올리면 MINOR와 PATCH는 둘 다 0부터 다시 세요.'],
                  ('호환을 깨는 변경의 다음 버전을 정하는 문제예요.', '2.4.2가 나왔어요. MAJOR만 올라가고 뒷자리가 남았어요.',
                   'MAJOR를 올리면서 MINOR와 PATCH를 0으로 써요.', '2.0.0이에요.',
                   '조심하세요. MINOR만 0으로 바꾸고 PATCH를 두면 2.0.2처럼 잘못된 버전이 나와요.'),
                  edit('major += 1', 'major, minor, patch = major + 1, 0, 0'), 'major + 1, 0, 0',
                  '이 스텝의 실제 실수(PATCH를 되돌리지 않기)와 그 결과를 정확히 말해요.',
                  cases=[{'current': '1.4.2'}, {'current': '0.9.3'}],
                  reject=[swap('major, minor, patch = major + 1, 0, 0\n', 'major, minor = major + 1, 0\n', 'Keeping the patch')],
                  accept=[swap('major, minor, patch = major + 1, 0, 0\n', 'major += 1\nminor = patch = 0\n', 'Chained assignment')]),
    one_line_step('stp_fee3dd1a-b849-4168-b4fc-f86f5746950f', '버전을 숫자로 비교하세요',
                  'SemVer 버전은 각 자리를 숫자로 비교한다는 것을 코드로 확인해요.',
                  '1.10.0과 1.9.9 중 어느 버전이 더 높은지 비교해요.\n\n'
                  'SemVer는 MAJOR, MINOR, PATCH를 왼쪽부터 숫자로 비교해요. 글자로 비교하면 "1"과 "9"를 먼저 비교해서 10이 9보다 작다고 판단해요. '
                  '`tuple(map(int, v.split(".")))`은 "1.10.0"을 (1, 10, 0)으로 바꿔요.',
                  'higher 줄을 고쳐 점으로 나눈 각 자리를 숫자로 비교하세요. 채점은 다른 버전 쌍으로도 실행해요.',
                  b8, 'higher = max(a, b)\n', 'higher = max(a, b, key=lambda v: tuple(map(int, v.split("."))))\n',
                  ['각 자리를 정수로 바꾼 튜플은 왼쪽 자리부터 숫자로 비교돼요.'],
                  ('두 버전 중 더 높은 버전을 고르는 문제예요.', '1.9.9가 나왔어요. 글자로 비교해서 9가 1보다 크다고 봤어요.',
                   '각 자리를 숫자로 바꾼 튜플로 비교해요.', '1.10.0이에요. MINOR 10이 9보다 크죠.',
                   '조심하세요. 글자 길이로 비교하면 1.2.10과 1.10.0처럼 길이가 같을 때 틀려요.'),
                  edit('higher = max(a, b)', 'higher = max(a, b, key=lambda v: tuple(map(int, v.split("."))))'), 'tuple(map(int, v.split(".")))',
                  '이 스텝의 실제 실수(글자 길이로 비교하기)와 그 결과를 정확히 말해요.',
                  cases=[{'a': '1.10.0', 'b': '1.9.9'}, {'a': '1.2.10', 'b': '1.10.0'}, {'a': '2.0.0', 'b': '10.0.0'}],
                  reject=[swap('higher = max(a, b, key=lambda v: tuple(map(int, v.split("."))))\n', 'higher = max(a, b, key=len)\n', 'Longer text')],
                  accept=[swap('higher = max(a, b, key=lambda v: tuple(map(int, v.split("."))))\n', 'higher = max(a, b, key=lambda v: [int(x) for x in v.split(".")])\n', 'List of ints')]),
    one_line_step('stp_841d6ba1-6106-4579-a8a1-6c39df5453c9', '변경 이력에 실제 영향을 적으세요',
                  '변경 이력(changelog)에 영역과 이전·이후의 실제 영향을 적어요.',
                  '0 재고의 빈 표시를 고쳐 1.4.3으로 배포해요. 변경 이력을 한 줄 적어요.\n\n'
                  '변경 이력은 사용자가 무엇이 바뀌었는지 판단하는 글이에요. 「표시 관련 버그 수정」처럼 쓰면 어떤 증상이 사라졌는지 알 수 없어요. '
                  '어디서, 이전에 어떻게 보였고, 지금 어떻게 보이는지 적어요.',
                  'entry 줄을 고쳐 「영역: 이전 → 이후」 형식의 변경 이력 한 줄을 만드세요. 영역·이전·이후 값은 area, before, after 변수를 쓰세요. 채점은 다른 변경으로도 실행해요.',
                  b9, 'entry = "표시 관련 버그를 수정했어요"\n', 'entry = f"{area}: {before} → {after}"\n',
                  ['영역, 이전 증상, 바뀐 결과가 한 줄에 보이게 적어요.'],
                  ('변경 이력에 실제 영향을 적는 문제예요.', '표시 관련 버그를 수정했다고만 나와요. 무엇이 어떻게 바뀌었는지 알 수 없죠.',
                   'area, before, after를 형식에 맞춰 이어요.', '재고 화면에서 빈칸으로 보이던 0이 0으로 보인다고 나와요.',
                   '조심하세요. 이 변경의 문장을 그대로 적어 두면 다음 변경에서도 같은 이력이 나와요.'),
                  edit('entry = "표시 관련 버그를 수정했어요"', 'entry = f"{area}: {before} → {after}"'), 'f"{area}: {before} → {after}"',
                  '이 스텝의 실제 실수(이번 문장을 그대로 박아 두기)와 그 결과를 정확히 말해요.',
                  cases=[{'area': '재고 화면', 'before': '재고 0이 빈칸으로 보임', 'after': '재고 0이 0으로 보임'},
                         {'area': '주문 목록', 'before': '취소한 주문이 남아 있음', 'after': '취소한 주문이 사라짐'}],
                  reject=[swap('entry = f"{area}: {before} → {after}"\n', 'entry = "재고 화면: 재고 0이 빈칸으로 보임 → 재고 0이 0으로 보임"\n', 'Typing the entry')],
                  accept=[swap('entry = f"{area}: {before} → {after}"\n', 'entry = area + ": " + before + " → " + after\n', 'Concatenation')]),
    one_line_step('stp_3bd23d3a-5709-4d36-9e7b-a26ceffd1dc4', '이전 릴리즈로 되돌릴 준비를 확인하세요',
                  '이전 산출물·설정·복구 절차·자료 호환성을 모두 갖춰야 되돌릴 수 있음을 코드로 판단해요.',
                  '새 버전 1.4.3에서 설치 문제가 생기면 1.4.2로 되돌려야 해요. 배포 전에 되돌림 준비를 확인해요.\n\n'
                  '되돌리려면 이전 산출물, 그 버전의 설정, 복구 절차가 있어야 해요. 자료도 이전 버전이 읽을 수 있는 형태(스키마)여야 하고요. '
                  'previous는 필요한 것, ready는 실제로 준비해 둔 것이에요.',
                  'can_rollback 줄을 고쳐 모든 항목이 이전 릴리즈와 같을 때만 되돌릴 수 있다고 판단하세요. 채점은 다른 준비 상태로도 실행해요.',
                  b10, 'can_rollback = ready["산출물"] == previous["산출물"]\n', 'can_rollback = ready == previous\n',
                  ['산출물만 있으면 부족해요. 설정·복구 절차·자료 스키마까지 모두 같아야 해요.'],
                  ('이전 릴리즈로 되돌릴 준비를 판단하는 문제예요.', '설정, 복구 절차, 자료 스키마가 빠졌는데 되돌릴 수 있다고 나왔어요.',
                   '두 사전 전체를 비교해요.', '되돌릴 수 있음이 False예요. 세 항목을 먼저 준비해야 하죠.',
                   '조심하세요. 산출물과 설정만 보면 자료 스키마가 올라간 경우를 놓쳐요. 이전 버전이 자료를 읽지 못해요.'),
                  edit('can_rollback = ready["산출물"] == previous["산출물"]', 'can_rollback = ready == previous'), 'ready == previous',
                  '이 스텝의 실제 실수(자료 호환성을 빼고 판단하기)와 그 결과를 정확히 말해요.',
                  first='print("준비', last='print("이전',
                  cases=[{'ready': {'산출물': 'stock-1.4.2.zip', '설정': 'config-1.4.2.toml', '복구 절차': 'rollback-1.4.2.md', '자료 스키마': 7}},
                         {'ready': {'산출물': 'stock-1.4.2.zip', '설정': 'config-1.4.2.toml', '복구 절차': 'rollback-1.4.2.md', '자료 스키마': 8}},
                         {'ready': {'산출물': 'stock-1.4.2.zip', '설정': None, '복구 절차': None, '자료 스키마': 8}}],
                  reject=[swap('can_rollback = ready == previous\n', 'can_rollback = ready["산출물"] == previous["산출물"] and ready["설정"] == previous["설정"] and ready["복구 절차"] == previous["복구 절차"]\n', 'Ignoring data compatibility')],
                  accept=[swap('can_rollback = ready == previous\n', 'can_rollback = all(ready[k] == previous[k] for k in previous)\n', 'all() over the items')]),
    code_step('stp_5dae5ecf-7b32-4d4c-b3c9-c400919a6c11', '각 변경에 맞는 다음 릴리즈 버전을 정하세요',
              '변경마다 SemVer의 종류를 정하고 다음 버전을 계산해요.',
              '처음 코드는 모든 변경을 PATCH로 분류해 2.4.8만 나온다. 호환을 먼저 보는 분류와 MINOR의 PATCH 0으로 고쳐 2.4.8, 2.5.0, 3.0.0을 확인한다. 채점은 다른 현재 버전과 변경 목록으로 실행한다.',
              '변경마다 SemVer의 종류를 정하고 다음 버전을 계산해요.\n\n'
              '현재 안정 버전은 2.4.7이고 SemVer를 따라요. changes의 세 변경은 서로 독립적이고, 모두 2.4.7에서 출발해요. 사전 배포 표기는 없어요. '
              'breaks_api는 기존 API 호출을 깨는지, adds_feature는 새 공개 기능을 더하는지예요. ' + SEMVER_INTRO + ' '
              '`A if 조건1 else B if 조건2 else C`는 조건1부터 차례로 확인해요.',
              '두 주석의 지시대로 고치세요. 채점은 다른 현재 버전과 변경 목록으로도 실행해요.',
              ['코드 실행을 눌러 수정 전 결과를 확인하세요.', '`kind = "PATCH"`를 호환을 먼저 확인하는 조건식으로 고치세요.',
               '`f"{major}.{minor + 1}.{patch}"`를 `f"{major}.{minor + 1}.0"`으로 고치세요.', '다시 실행해 결과를 확인하고 작성한 코드를 제출하세요.'],
              b11, b11_sol, x11, {x11.actions[-1]['text']: '호환을 깨면서 기능도 더한 변경을 MINOR로 분류하는 실제 실수를 말해요.'},
              cases=[{'current': '2.4.7'},
                     {'current': '3.1.0', 'changes': [{'name': '보고서 추가와 인수 변경', 'breaks_api': True, 'adds_feature': True},
                                                      {'name': '정렬 옵션 추가', 'breaks_api': False, 'adds_feature': True}]},
                     {'current': '1.0.9', 'changes': [{'name': '오타 수정', 'breaks_api': False, 'adds_feature': False}]}],
              reject=[([[KIND_FIX, '    kind = "MINOR" if change["adds_feature"] else "MAJOR" if change["breaks_api"] else "PATCH"\n']], 'Feature checked before compatibility'),
                      ([[MINOR_FIX, '        version = f"{major}.{minor + 1}.{patch}"\n']], 'Keeping the patch on MINOR')],
              accept=[([[KIND_FIX, '    if change["breaks_api"]:\n        kind = "MAJOR"\n    elif change["adds_feature"]:\n        kind = "MINOR"\n    else:\n        kind = "PATCH"\n']], 'if/elif chain')]),
]
