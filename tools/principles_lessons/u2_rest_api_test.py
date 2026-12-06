"""U2 API 테스트(이슈 #25 수업 B): 기대값 적기 → 실패할 수 있는 테스트 → 재시작 테스트 → 삭제 테스트 도전.

모든 스텝이 `spring-boot-web` + `h2` 묶음(`java_libraries`, 컴파일 실행)이에요. 학습자는 Main.java의 테스트만 써요.
테스트할 메모 API(app/MemoApp.java)와 버그를 하나씩 심은 저장소(app/Bugs.java), 테스트를 돌리는 검사 코드
(app/Api.java)는 준비 파일이에요. 입력 한 줄마다 앱을 새로 켜요. 「정상」은 원래 앱, 「버그 이름」은 그 이름의
프로필로 버그 저장소가 @Primary로 끼워진 앱이에요. 채점 출력은 앱마다 테스트 한 줄(통과·실패와 이유)이라서,
정답 테스트가 정상 앱에서 통과하고 버그 앱에서 실패하는지를 함께 확인해요.
"""
from common import TODO_RUN_BEFORE, TODO_RUN_AFTER, TODO_SUBMIT, java_lesson
from rest_common import TEST_FILES, rest

ADDED_ON = '2026-12-07'
APPROVAL = dict(
    status='approved', mode='delegated_scope', by='오너의 위임 결정(2026-12-06, 이슈 #10 분할 계획 6절)',
    evidence='2026-12-06 오너 결정: #10을 하위 이슈 #21~#34로 나누고 「사람 검토 없이 위임 진행. 검증은 실제 실행 근거로 보고」. '
             '#25 범위(API 동작을 실제 요청 테스트로 고정하고 일부러 깨 봄, 정답 테스트는 올바른 구현에서 통과·버그 심은 구현에서 실패, 옛 초안 원본이 없어 새로 작성)로 만든 수업이에요. '
             '이 PRD와 문제 내용을 사람이 개별 검토했다고 주장하지 않아요.')

HEAD = """package app;

// 메모 API의 약속을 테스트로 적어요. 검사 코드(Api.java)가 앱을 켜고 이 테스트들을 위에서부터 돌려요.
// 테스트 하나 = 이름 + 요청 + 「기대한 값과 실제 값이 같은지」 확인(Api.expect)이에요.
public class Main {
    static void tests(Api api) throws Exception {"""
TAIL = """    }

    public static void main(String[] args) throws Exception {
        // 입력 한 줄마다(정상 / 버그 이름) 앱을 새로 켜고 위의 테스트를 모두 돌려요.
        Api.runAll(Main::tests);
    }
}
"""

T1_OK = """
        // 만들기 요청은 201 Created로 응답해야 해요.
        api.test("글을 만들면 201", () -> {
            Api.Res created = api.post("/memos", "요가");
            Api.expect(201, created.status());
        });"""
T2_OK = """
        // 만든 글을 Location 주소로 다시 읽으면, 보낸 제목이 그대로 있어야 해요.
        api.test("만든 글을 다시 읽으면 같은 제목", () -> {
            Api.Res created = api.post("/memos", "요가");
            Api.Res found = api.get(created.location());
            Api.expect(200, found.status());
            Api.expect("요가", found.field("title"));
        });"""
T3_OK = """
        // 앱을 껐다 켜도 만든 글을 다시 읽을 수 있어야 해요.
        api.test("다시 켜도 글이 남아요", () -> {
            Api.Res created = api.post("/memos", "요가");
            api.restart();
            Api.Res found = api.get(created.location());
            Api.expect(200, found.status());
        });"""

# ---------------------------------------------------------------- 1. 기대값을 약속에서 적기
S1_START = HEAD + """
        // 만들기 요청이 어떤 상태 코드로 응답해야 하는지 적은 테스트예요.
        api.test("글을 만들면 201", () -> {
            Api.Res created = api.post("/memos", "요가");
            // 고칠 곳: 기대한 상태 코드가 약속과 달라요.
            Api.expect(200, created.status());
        });
""" + TAIL
FIX1 = ("""            // 고칠 곳: 기대한 상태 코드가 약속과 달라요.
            Api.expect(200, created.status());""", """            // 기대값은 API의 약속(만들기는 201 Created)에서 와요. 앱이 지금 돌려주는 값을 베끼지 않아요.
            Api.expect(201, created.status());""")
S1_SOLUTION = S1_START.replace(*FIX1)

# ---------------------------------------------------------------- 2. 실패할 수 있는 테스트
S2_START = HEAD + T1_OK + """
        // 만든 글을 Location 주소로 다시 읽는 테스트예요.
        api.test("만든 글을 다시 읽으면 같은 제목", () -> {
            Api.Res created = api.post("/memos", "요가");
            Api.Res found = api.get(created.location());
            // 고칠 곳: 상태 코드만 확인하고 제목은 확인하지 않아요.
            Api.expect(200, found.status());
        });
""" + TAIL
FIX2 = ("""            // 고칠 곳: 상태 코드만 확인하고 제목은 확인하지 않아요.
            Api.expect(200, found.status());""", """            Api.expect(200, found.status());
            // 본문의 제목까지 확인해요. 제목을 잃는 버그가 있으면 여기서 실패해요.
            Api.expect("요가", found.field("title"));""")
S2_SOLUTION = S2_START.replace(*FIX2)

# ---------------------------------------------------------------- 3. 재시작을 재현하는 테스트
S3_START = HEAD + T1_OK + T2_OK + """
        // 앱을 껐다 켜도 글이 남는지 확인하려는 테스트예요.
        api.test("다시 켜도 글이 남아요", () -> {
            Api.Res created = api.post("/memos", "요가");
            // 고칠 곳: 이름은 「다시 켜도」인데 앱을 다시 켜지 않아요.
            Api.Res found = api.get(created.location());
            Api.expect(200, found.status());
        });
""" + TAIL
FIX3 = ("""            // 고칠 곳: 이름은 「다시 켜도」인데 앱을 다시 켜지 않아요.
            Api.Res found""", """            // 글을 만든 다음 앱을 껐다 켜요. 테스트가 확인하려는 상황을 직접 만들어야 해요.
            api.restart();
            Api.Res found""")
S3_SOLUTION = S3_START.replace(*FIX3)

# ---------------------------------------------------------------- 4. 도전: 삭제 테스트
S4_START = HEAD + T1_OK + T2_OK + T3_OK + """
        // 지우기의 약속을 적는 테스트예요. 하나만 지워지고, 없는 글을 지우면 404여야 해요.
        api.test("하나만 지우고 없는 글은 404", () -> {
            Api.Res first = api.post("/memos", "요가");
            Api.Res second = api.post("/memos", "운동");
            Api.expect(204, api.delete(first.location()).status());
            // 고칠 곳: 약속의 나머지 두 가지를 확인하지 않아요.
        });
""" + TAIL
FIX4 = ("""            // 고칠 곳: 약속의 나머지 두 가지를 확인하지 않아요.
""", """            // 다른 글(운동)은 그대로 남아 있어야 해요.
            Api.expect(200, api.get(second.location()).status());
            // 없는 글을 지우면 404여야 해요.
            Api.expect(404, api.delete("/memos/999").status());
""")
S4_SOLUTION = S4_START.replace(*FIX4)
# 해설은 두 확인을 하나씩 더해요. 둘을 다 더한 결과는 정답과 같아요.
FIX4A = ("""            // 고칠 곳: 약속의 나머지 두 가지를 확인하지 않아요.
""", """            // 다른 글(운동)은 그대로 남아 있어야 해요.
            Api.expect(200, api.get(second.location()).status());
            // 고칠 곳: 약속의 나머지 두 가지를 확인하지 않아요.
""")
FIX4B = ("""            // 고칠 곳: 약속의 나머지 두 가지를 확인하지 않아요.
""", """            // 없는 글을 지우면 404여야 해요.
            Api.expect(404, api.delete("/memos/999").status());
""")
assert S4_START.replace(*FIX4A).replace(*FIX4B) == S4_SOLUTION

C1 = '조심하세요. 실제 값을 기대값에 베끼기 쉬워요. 그러면 버그도 통과해요.'
C2 = '조심하세요. 본문에 title이 있는지만 보면, 빈 제목도 통과해요.'
C3 = '조심하세요. restart를 만들기 앞에 두면 다시 켠 앱에 새로 만드는 거예요.'
C4 = '조심하세요. 하나만 더하면 다른 버그 앱이 통과해요. 둘 다 확인해요.'

def line(app, name, result):
    return f'[{app}] {name}: {result}'


N1, N2, N3, N4 = '글을 만들면 201', '만든 글을 다시 읽으면 같은 제목', '다시 켜도 글이 남아요', '하나만 지우고 없는 글은 404'
PASS = '통과'


def app_lines(app, results):
    names = [N1, N2, N3, N4][:len(results)]
    return [line(app, n, r) for n, r in zip(names, results)]


NORMAL = '정상 앱'
SAVE_FAILS, TITLE_LOST, MEMORY, DELETE_ALL, ALWAYS_204 = '버그: 저장-실패', '버그: 제목-빠짐', '버그: 메모리-저장', '버그: WHERE-빠짐', '버그: 없는-글-204'
FAIL_500 = '실패 - 기대 201, 실제 500'
FAIL_LOCATION = '실패 - 요청 주소가 없어요(Location 없음)'


def out(*groups):
    return '\n'.join(l for app, results in groups for l in app_lines(app, results))


LESSON = java_lesson(
    key='rest-api-test', folder='rest_api_test', pilot='틀', revision=1,
    category='spring', category_title='Spring', track=None,
    category_evidence='스프링 부트 메모 API의 동작을 실제 요청 테스트로 고정하고, 버그를 심은 앱에서 그 테스트가 실패하는지 확인하는 수업이에요. 앞의 REST 저장 수업과 같은 Spring 분류에 들어가요.',
    track_evidence='트랙 없음: 새 수업의 트랙(필수·고급)은 사용자 승인 없이 정하지 않아요.',
    added_on=ADDED_ON, approval=APPROVAL,
    origin='이슈 #25(#10 분할, 2026-12-06 오너 위임 결정) 수업 B로 새로 만든 API 테스트 선택 수업. 옛 초안은 원본이 없어 쓰지 않았어요.',
    decided_by='오너 위임: 2026-12-06 #10 분할 계획 결정(자리와 분류는 작성자 판단)',
    after='rest-crud-persistence',
    title='API 테스트 · 일부러 깨 보면 보이는 것',
    audience='메모 API를 H2 파일 DB에 저장하고 201·404·204 응답을 맞춰 봤고, 작은 테스트로 메서드의 결과를 확인해 본 자바 학습자. 웹 API의 동작을 테스트로 고정해 본 적은 없는 사람',
    prerequisites=['메모 API의 만들기 201·Location, 없는 글 404, 지우기 204를 만들어 봤어요(REST와 저장).',
                   '기대값과 실제 값을 비교하는 작은 테스트를 써 봤어요(테스트).'],
    objectives=['API의 약속(상태 코드·본문)을 기대값으로 적은 테스트를 실제 요청으로 돌리고, 실패 메시지의 기대값과 실제 값을 읽어요.',
                '버그를 하나씩 심은 앱에서도 테스트를 돌려, 정상 앱에서는 통과하고 버그 앱에서는 실패하는 테스트로 고쳐요.',
                '재시작·삭제처럼 테스트가 확인하려는 상황을 테스트 안에서 직접 만들어요.'],
    scope=['실제 HTTP 요청으로 돌리는 API 테스트, Api.expect로 기대값과 실제 값 비교, 실패 메시지 읽기, '
           '버그 심은 앱(프로필로 바꿔 끼운 저장소)에서 테스트가 실패하는지 확인, 본문 필드 확인, Location으로 다시 읽기, 테스트 안의 재시작, 삭제의 남은 글과 404 확인'],
    out_of_scope=['JUnit·MockMvc 같은 테스트 프레임워크(이 실행 환경의 묶음에 없어요)', '테스트 대상 앱 고치기(앞 수업)', 'JPA(#26)', '테스트 커버리지 도구'],
    sources=[
        ('https://docs.spring.io/spring-framework/reference/core/beans/environment.html#beans-definition-profiles',
         '@Profile이 붙은 빈은 그 프로필이 켜졌을 때만 등록돼요. 같은 타입의 빈이 둘이면 @Primary가 붙은 쪽이 주입돼요.',
         '공식 참조 문서예요. 버그 이름의 프로필로 켠 앱에서 버그 저장소가 원래 저장소 대신 쓰이는 것을 spring-boot-web 4.2.0 실행으로 확인해요.'),
        ('https://docs.spring.io/spring-boot/4.2/reference/testing/spring-boot-applications.html',
         '스프링 부트는 실제 포트에 앱을 띄우고 실제 HTTP 요청으로 테스트하는 방법을 제공해요.',
         '공식 문서예요. 이 수업은 테스트 프레임워크 없이, 같은 생각(실제 포트·실제 요청)을 Api.java 검사 코드로 돌려요.'),
        ('https://www.rfc-editor.org/rfc/rfc9110.html#name-201-created',
         'RFC 9110: 201 Created는 새 자원을 만들었다는 뜻이고, Location 헤더로 그 자원을 가리켜요. 204 No Content는 보낼 본문이 없다는 뜻이에요.',
         'HTTP 표준이에요. 테스트의 기대값(201·204·404)을 이 약속에서 가져와요.'),
    ],
    description='메모 API의 약속을 실제 요청 테스트로 적고, 버그를 하나씩 심은 앱에서도 돌려 봐요. 정상 앱에서는 통과하고 버그 앱에서는 실패하는 테스트로 고쳐요.',
    brief=('기대값 적기, 실패 메시지 읽기, 버그 심은 앱에서 실패하는 테스트, 테스트 안에서 재시작, 삭제의 남은 글과 404 확인을 다뤄요.',
           '지우기 테스트가 「모두 지우는 버그」와 「없는 글도 204인 버그」를 둘 다 잡게 고쳐요.',
           ['기대값은 지금 출력이 아니라 약속에서 가져와요.', '버그를 심어 봐야 테스트가 실패할 수 있는지 알아요.', '확인하려는 상황은 테스트가 직접 만들어요.'],
           '모든 스텝을 spring-boot-web 4.2.0과 H2 2.4.240 묶음으로 실행해요. 검사 코드가 정상 앱과 버그를 심은 앱을 차례로 켜고, 같은 테스트를 실제 요청으로 돌려요.',
           '모든 앱에서 통과하는 테스트는 무엇을 지켜 줄까요?'),
    representative=dict(slug='delete-test-two-bugs', expected_action='지우기 테스트에 남은 글의 200과 없는 글의 404 확인을 더해요.',
                        acceptance='정상 앱에서는 네 테스트가 모두 통과하고, WHERE-빠짐과 없는-글-204 앱에서는 지우기 테스트가 실패해야 해요.',
                        reset='준비 코드와 입력으로 돌아가요.', narration='두 버그 앱이 모두 통과하는 것을 보고, 남은 글 확인과 없는 글 404 확인을 하나씩 더해요.'),
    chapters=[
        dict(title='실패할 수 있는 테스트', objectives=['API의 약속을 기대값으로 적고, 버그를 심은 앱에서 실패하는 테스트로 고쳐요.'],
             units=[
                 dict(title='기대값과 버그 앱',
                      objectives=['실패 메시지의 기대값과 실제 값을 읽고, 기대값을 API의 약속에서 가져와요.',
                                  '버그 앱에서도 통과하는 테스트를 찾아, 본문까지 확인해 실패하게 고쳐요.'],
                      premise='Main.java에는 테스트만 있어요. 테스트할 메모 API는 MemoApp.java, 버그를 하나씩 심은 저장소는 Bugs.java, 테스트를 돌리는 검사 코드는 Api.java예요. 입력 한 줄마다 앱을 새로 켜요. 「정상」은 원래 앱, 「버그 이름」은 그 버그를 심은 앱이에요.',
                      steps=[
                          rest(slug='expect-from-contract', title='만들기 테스트의 기대값을 약속에 맞추세요',
                               objectives=['테스트의 기대값을 API의 약속(만들기는 201)에서 가져오고, 정상 앱에서 통과·버그 앱에서 실패하는 것을 확인해요.'],
                               intro=['만들기 요청의 상태 코드를 확인하는 테스트가 있어요. 그런데 정상 앱에서 실패해요.',
                                      '입력의 「버그 저장-실패」는 저장할 때마다 예외가 나는 앱이에요.'],
                               know='Api.expect(기대값, 실제 값)는 둘이 다르면 테스트를 실패로 끝내고 「기대 …, 실제 …」를 출력해요. 기대값은 API의 약속에서 와요. 만들기의 약속은 201 Created예요. 실패한 테스트는 약속과 앱 중 어느 쪽이 틀렸는지부터 따져요.',
                               todo=[TODO_RUN_BEFORE + ' 정상 앱의 실패 메시지를 읽으세요.',
                                     '`Api.expect(200, ...)`의 기대값을 약속대로 `201`로 고치세요.',
                                     TODO_RUN_AFTER, TODO_SUBMIT],
                               starter=S1_START, solution=S1_SOLUTION, files=TEST_FILES,
                               tests=[('정상\n버그 저장-실패', out((NORMAL, [PASS]), (SAVE_FAILS, [FAIL_500]))),
                                      ('버그 저장-실패\n정상', out((SAVE_FAILS, [FAIL_500]), (NORMAL, [PASS]))),
                                      ('정상', out((NORMAL, [PASS])))],
                               success='정상 앱에서는 통과, 저장-실패 앱에서는 「기대 201, 실제 500」으로 실패해요.',
                               complexity=dict(prior='기대값과 실제 값을 비교하는 작은 테스트를 써 봤어요. 만들기 응답을 201로 정해 봤어요.',
                                               new='실제 요청으로 돌리는 API 테스트와 버그 앱',
                                               changed='기대값 200을 약속의 201로', evidence='「기대 200, 실제 201」 실패와 버그 앱의 「실제 500」', lines=1),
                               narration=[
                                   ('say', '만들기 테스트가 무엇을 기대해야 하는지 고치는 문제예요.', 'text:만들기 테스트의 기대값을 약속에 맞추세요'),
                                   ('run',),
                                   ('say', '정상 앱이 실패했어요. 기대 200, 실제 201이에요.', 'output'),
                                   ('say', '앱은 약속대로 201을 보냈어요. 틀린 건 테스트의 기대값이죠.', 'code:Api.expect(200, created.status());'),
                                   ('patch', *FIX1, '기대값을 약속의 201로 고쳐요.'),
                                   ('run',),
                                   ('say', '정상 앱은 통과예요. 저장-실패 앱은 실제 500으로 실패하고요.', 'output'),
                                   ('say', '좋은 테스트는 정상에선 통과하고, 버그에선 실패해요.', 'text:기대값은 API의 약속에서 와요.'),
                                   ('say', C1, 'code:Api.expect(201, created.status());'),
                                   ('submit',)],
                               review={C1: '실패를 없애려고 실제 값을 그대로 기대값에 넣는 실수예요. 기록된 오답(Api.expect(created.status(), created.status()))이 저장-실패 앱에서도 통과해 거절되는 것을 실행으로 확인해요.'},
                               accepts=[([('            Api.expect(201, created.status());\n', '            Api.expect(201, api.post("/memos", "운동").status());\n')],
                                         '다른 제목으로 만든 응답을 바로 확인해도 약속은 같은 201이에요.')],
                               rejects=[([('            Api.expect(201, created.status());\n', '            Api.expect(created.status(), created.status());\n')],
                                         '실제 값을 기대값에 넣으면 저장-실패 앱의 500도 통과해요.'),
                                        ([('            Api.expect(201, created.status());\n', '')],
                                         '확인을 지우면 어떤 앱에서도 통과해요.')]),
                          rest(slug='assert-the-body', title='버그 앱에서도 통과하는 테스트를 고치세요',
                               objectives=['상태 코드만 확인하는 테스트는 본문 버그를 못 잡는 것을 보고, 본문의 제목까지 확인해 버그 앱에서 실패하게 해요.'],
                               intro=['만든 글을 Location 주소로 다시 읽는 테스트를 더했어요.',
                                      '입력의 「버그 제목-빠짐」은 제목을 빈 글자로 저장하는 앱이에요. 그런데 이 앱에서도 두 테스트가 모두 통과해요.'],
                               know='버그 앱에서도 통과하는 테스트는 그 버그를 지켜 주지 못해요. 응답의 무엇을 확인하느냐가 테스트가 잡는 버그를 정해요. found.field("title")은 본문 JSON의 title 값을 꺼내요.',
                               todo=[TODO_RUN_BEFORE + ' 제목-빠짐 앱의 결과를 확인하세요.',
                                     '`Api.expect("요가", found.field("title"));`를 더하세요.',
                                     TODO_RUN_AFTER, TODO_SUBMIT],
                               starter=S2_START, solution=S2_SOLUTION, files=TEST_FILES,
                               tests=[('정상\n버그 제목-빠짐', out((NORMAL, [PASS, PASS]), (TITLE_LOST, [PASS, '실패 - 기대 "요가", 실제 ""']))),
                                      ('버그 제목-빠짐', out((TITLE_LOST, [PASS, '실패 - 기대 "요가", 실제 ""']))),
                                      ('정상\n버그 저장-실패', out((NORMAL, [PASS, PASS]), (SAVE_FAILS, [FAIL_500, FAIL_LOCATION])))],
                               success='제목-빠짐 앱에서 「기대 "요가", 실제 ""」로 실패하고, 정상 앱에서는 둘 다 통과해요.',
                               complexity=dict(prior='기대값을 약속에서 적고, 버그 앱에서 실패하는 것을 봤어요.', new='버그를 잡지 못하는 테스트와 본문 확인',
                                               changed='본문 제목 확인 한 줄 추가', evidence='제목-빠짐 앱의 통과와 「실제 ""」 실패', lines=1),
                               narration=[
                                   ('say', '버그를 잡지 못하는 테스트를 찾아 고치는 문제예요.', 'text:버그 앱에서도 통과하는 테스트를 고치세요'),
                                   ('run',),
                                   ('say', '제목-빠짐 앱에서도 두 테스트가 통과예요. 버그가 있는데도요.', 'output'),
                                   ('say', '상태 코드만 봐요. 제목이 비어도 200이거든요.', 'code:Api.expect(200, found.status());'),
                                   ('patch', *FIX2, '본문의 제목까지 확인해요.'),
                                   ('run',),
                                   ('say', '이제 제목-빠짐 앱은 기대 요가, 실제 빈 글자로 실패해요.', 'output'),
                                   ('say', '무엇을 확인하느냐가 잡는 버그를 정해요.', 'text:응답의 무엇을 확인하느냐가 테스트가 잡는 버그를 정해요.'),
                                   ('say', C2, 'code:found.field("title")'),
                                   ('submit',)],
                               review={C2: '「본문에 제목이 있나」만 확인하는 실수예요. 기록된 오답(Api.expect(true, found.body().contains("title")))이 빈 제목에서도 통과해 거절되는 것을 실행으로 확인해요.',
                                       '상태 코드만 봐요. 제목이 비어도 200이거든요.': '제목-빠짐 앱은 빈 제목을 저장하고 다시 읽으면 200을 돌려줘요. 녹화된 실행에서 이 앱의 두 테스트가 모두 통과한 것과 맞아요.'},
                               accepts=[([('            Api.expect("요가", found.field("title"));\n', '            Api.expect("요가", api.get("/memos").field("title"));\n')],
                                         '목록의 첫 제목을 봐도 빈 제목으로 저장하는 버그에서 실패해요.')],
                               rejects=[([('            Api.expect("요가", found.field("title"));\n', '            Api.expect(true, found.body().contains("title"));\n')],
                                         '본문에 title이 있는지만 보면 빈 제목도 통과해요.')]),
                      ]),
             ]),
        dict(title='상황을 테스트가 만들어요', objectives=['재시작과 삭제처럼 확인하려는 상황을 테스트 안에서 직접 만들고, 약속의 각 부분을 확인해요.'],
             units=[
                 dict(title='재시작과 지우기',
                      objectives=['테스트 안에서 앱을 다시 켜서, 메모리에 저장하는 버그 앱에서 실패하게 해요.',
                                  '지우기의 약속(하나만 지움, 없는 글 404)을 모두 확인해 두 버그 앱을 다 잡아요.'],
                      premise='테스트는 정상 앱과 버그 앱에서 같은 요청을 보내요. api.restart()는 앱을 껐다가 같은 DB 파일로 다시 켜요.',
                      steps=[
                          rest(slug='restart-in-test', title='테스트 안에서 앱을 다시 켜세요',
                               objectives=['「다시 켜도 남는다」를 확인하려면 테스트가 재시작을 직접 해야 한다는 것을, 메모리 저장 버그 앱으로 확인해요.'],
                               intro=['「다시 켜도 글이 남아요」 테스트를 더했어요.',
                                      '입력의 「버그 메모리-저장」은 DB 대신 자바 리스트에 저장하는 앱이에요. 그런데 이 앱에서도 통과해요.'],
                               know='테스트 이름은 약속일 뿐이에요. 확인하려는 상황(앱 재시작)은 테스트가 직접 만들어야 해요. api.restart()는 앱을 껐다가 같은 DB 파일로 다시 켜요. 자바 리스트는 비워지고 파일은 남아요.',
                               todo=[TODO_RUN_BEFORE + ' 메모리-저장 앱의 결과를 확인하세요.',
                                     '글을 만든 줄과 다시 읽는 줄 사이에 `api.restart();`를 넣으세요.',
                                     TODO_RUN_AFTER, TODO_SUBMIT],
                               starter=S3_START, solution=S3_SOLUTION, files=TEST_FILES,
                               tests=[('정상\n버그 메모리-저장', out((NORMAL, [PASS, PASS, PASS]), (MEMORY, [PASS, PASS, '실패 - 기대 200, 실제 404']))),
                                      ('버그 메모리-저장\n정상', out((MEMORY, [PASS, PASS, '실패 - 기대 200, 실제 404']), (NORMAL, [PASS, PASS, PASS]))),
                                      ('정상\n버그 제목-빠짐', out((NORMAL, [PASS, PASS, PASS]), (TITLE_LOST, [PASS, '실패 - 기대 "요가", 실제 ""', PASS])))],
                               success='메모리-저장 앱에서 「기대 200, 실제 404」로 실패하고, 정상 앱에서는 세 테스트가 모두 통과해요.',
                               complexity=dict(prior='버그 앱에서 실패하는 테스트로 고쳐 봤어요. 앱을 껐다 켜면 메모리 저장이 사라지는 것을 봤어요.', new='테스트 안에서 상황 만들기(재시작)',
                                               changed='api.restart() 한 줄 추가', evidence='메모리-저장 앱의 통과와 「실제 404」 실패', lines=1),
                               narration=[
                                   ('say', '재시작 테스트가 정말 재시작을 하게 만드는 문제예요.', 'text:테스트 안에서 앱을 다시 켜세요'),
                                   ('run',),
                                   ('say', '메모리-저장 앱에서도 세 테스트가 통과예요.', 'output'),
                                   ('say', '이름은 다시 켜도인데, 앱을 켠 채로 읽고 있어요.', 'code:// 고칠 곳: 이름은 「다시 켜도」인데 앱을 다시 켜지 않아요.'),
                                   ('patch', *FIX3, '만든 다음 앱을 껐다 켜요.'),
                                   ('run',),
                                   ('say', '이제 메모리-저장 앱은 기대 200, 실제 404로 실패해요.', 'output'),
                                   ('say', '확인하려는 상황은 테스트가 직접 만들어요.', 'text:확인하려는 상황(앱 재시작)은 테스트가 직접 만들어야 해요.'),
                                   ('say', C3, 'code:api.restart();'),
                                   ('submit',)],
                               review={C3: 'restart 줄을 아무 데나 넣는 실수예요. 기록된 오답(만들기 앞에서 restart)이 메모리-저장 앱에서도 통과해 거절되는 것을 실행으로 확인해요.'},
                               accepts=[([('            api.restart();\n            Api.Res found = api.get(created.location());\n            Api.expect(200, found.status());\n        });\n',
                                           '            api.restart();\n            Api.expect(200, api.get(created.location()).status());\n        });\n')],
                                         '다시 켠 뒤 변수 없이 바로 읽어 확인해도 같은 테스트예요.')],
                               rejects=[([('            Api.Res created = api.post("/memos", "요가");\n            // 글을 만든 다음 앱을 껐다 켜요. 테스트가 확인하려는 상황을 직접 만들어야 해요.\n            api.restart();\n',
                                           '            api.restart();\n            Api.Res created = api.post("/memos", "요가");\n')],
                                         '만들기 앞에서 다시 켜면, 다시 켠 앱에 새로 만든 글을 읽어요. 메모리-저장 앱도 통과해요.')]),
                          rest(slug='delete-test-two-bugs', title='지우기 테스트가 두 버그를 모두 잡게 하세요',
                               objectives=['지우기의 약속을 남은 글 확인과 없는 글 404 확인으로 나눠 적어, 서로 다른 두 버그 앱에서 모두 실패하게 해요.'],
                               intro=['지우기 테스트는 204만 확인해요. 그래서 두 버그 앱에서도 통과해요.',
                                      '「버그 WHERE-빠짐」은 하나를 지우라고 해도 모두 지워요. 「버그 없는-글-204」는 없는 글을 지워도 204예요.'],
                               know='고칠 곳은 한 군데지만 확인할 약속은 두 가지예요. 앞 단원에서 한 것을 함께 써요. 다른 글은 Location으로 다시 읽어 200인지, 없는 번호(/memos/999)를 지우면 404인지 확인해요.',
                               todo=[TODO_RUN_BEFORE + ' 두 버그 앱의 지우기 테스트 결과를 확인하세요.',
                                     '`second.location()`을 다시 읽어 200인지 확인하는 줄을 더하세요.',
                                     '`/memos/999`를 지우면 404인지 확인하는 줄을 더하세요.',
                                     TODO_RUN_AFTER, TODO_SUBMIT],
                               starter=S4_START, solution=S4_SOLUTION, files=TEST_FILES,
                               tests=[('정상\n버그 WHERE-빠짐\n버그 없는-글-204',
                                       out((NORMAL, [PASS] * 4), (DELETE_ALL, [PASS, PASS, PASS, '실패 - 기대 200, 실제 404']),
                                           (ALWAYS_204, [PASS, PASS, PASS, '실패 - 기대 404, 실제 204']))),
                                      ('버그 없는-글-204\n정상', out((ALWAYS_204, [PASS, PASS, PASS, '실패 - 기대 404, 실제 204']), (NORMAL, [PASS] * 4))),
                                      ('버그 WHERE-빠짐\n버그 메모리-저장',
                                       out((DELETE_ALL, [PASS, PASS, PASS, '실패 - 기대 200, 실제 404']), (MEMORY, [PASS, PASS, '실패 - 기대 200, 실제 404', PASS])))],
                               success='정상 앱은 네 테스트 모두 통과, WHERE-빠짐과 없는-글-204 앱은 지우기 테스트에서 실패해요.',
                               complexity=dict(prior='버그 앱에서 실패하게 확인을 더하고, 테스트 안에서 상황을 만들어 봤어요.', new='약속 하나를 여러 확인으로 나눠 여러 버그 잡기',
                                               changed='남은 글 확인과 없는 글 404 확인 추가', evidence='두 버그 앱의 통과, 「실제 404」와 「실제 204」 실패', lines=2),
                               narration=[
                                   ('say', '지우기 테스트가 두 가지 버그를 다 잡게 하는 도전이에요.', 'text:지우기 테스트가 두 버그를 모두 잡게 하세요'),
                                   ('run',),
                                   ('say', '두 버그 앱 모두 네 테스트가 통과예요.', 'output'),
                                   ('say', '지우기 테스트가 204만 보고 끝나요.', 'code:Api.expect(204, api.delete(first.location()).status());'),
                                   ('patch', *FIX4A, '먼저 다른 글이 남았는지 확인해요.'),
                                   ('run',),
                                   ('say', 'WHERE-빠짐 앱은 실패해요. 없는-글-204 앱은 아직 통과고요.', 'output'),
                                   ('patch', *FIX4B, '없는 글을 지우면 404인지도 확인해요.'),
                                   ('run',),
                                   ('say', '이제 두 버그 앱 모두 지우기 테스트에서 실패해요.', 'output'),
                                   ('say', '약속의 부분마다 확인이 하나씩 필요해요.', 'text:확인할 약속은 두 가지예요.'),
                                   ('say', C4, 'code:Api.expect(404, api.delete("/memos/999").status());'),
                                   ('submit',)],
                               review={C4: '한 버그 앱이 실패하면 끝났다고 여기는 실수예요. 기록된 오답 두 개(남은 글 확인만, 404 확인만)가 각각 다른 버그 앱에서 통과해 거절되는 것을 실행으로 확인해요.'},
                               accepts=[([('            Api.expect(200, api.get(second.location()).status());\n',
                                           '            Api.expect(200, api.get("/memos/" + second.field("id")).status());\n')],
                                         '응답 본문의 번호로 주소를 만들어 읽어도 같은 글을 확인해요.')],
                               rejects=[([('            Api.expect(404, api.delete("/memos/999").status());\n', '')],
                                         '남은 글만 확인하면 없는-글-204 앱이 통과해요.'),
                                        ([('            Api.expect(200, api.get(second.location()).status());\n', '')],
                                         '404만 확인하면 WHERE-빠짐 앱이 통과해요.')]),
                      ]),
             ]),
    ],
)
LESSON.update(
    openings=['이 수업에서는 메모 API의 약속을 테스트로 적고, 버그를 심은 앱에서 그 테스트가 실패하는지 확인해요.',
              '기대값을 약속에서 가져오는 것부터 시작해요. 그다음 버그 앱에서도 통과하는 테스트를 찾아 고쳐요. 마지막엔 지우기 테스트가 두 버그를 다 잡게 해요.'],
    sequence_prerequisites=['rest-crud-persistence', 'java-testing'],
    challenge_reason='지우기 테스트가 정상 앱에서는 통과하고 WHERE-빠짐·없는-글-204 두 버그 앱에서는 모두 실패하는지를, spring-boot-web·H2 실행의 실제 테스트 결과 줄로 채점해요.')
