"""P2 Spring Boot 첫 앱(이슈 #24 수업 A): 실제 포트로 요청 → 주소와 메서드 연결 → 경로 변수 → 없는 번호 404 → JSON 응답.

모든 스텝이 `spring-boot-web` 묶음(`java_libraries`, 컴파일 실행)으로 채점해요. 앱은 빈 포트(server.port=0)에서
열리고, 같은 JVM의 검사 코드가 그 포트로 실제 HTTP 요청을 보내 상태 코드·Content-Type·본문을 출력해요. DB는 없어요.
"""
from common import TODO_RUN_BEFORE, TODO_RUN_AFTER, TODO_SUBMIT, java_lesson
from spring_web_common import CHECK_GET, MAIN, PORT_LINE, default_error, web

ADDED_ON = '2026-12-07'
APPROVAL = dict(
    status='approved', mode='delegated_scope', by='오너의 위임 결정(2026-12-06, 이슈 #10 분할 계획 6절)',
    evidence='2026-12-06 오너 결정: #10을 하위 이슈 #21~#34로 나누고 「사람 검토 없이 위임 진행. 검증은 실제 실행 근거로 보고」. '
             '#24 범위(수업 A: Boot 컨트롤러 → 경로 변수·없는 번호 404 → JSON 응답, 옛 초안 원본이 없어 새로 작성)로 만든 수업이에요. '
             '이 PRD와 문제 내용을 사람이 개별 검토했다고 주장하지 않아요.')

IMPORTS = """package app;

import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.util.Map;
import java.util.Scanner;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RestController;
"""

HELLO = """
// 요청을 받아 응답 본문을 돌려주는 컨트롤러예요.
@RestController
class HelloController {
    // GET /hello 요청이 오면 이 메서드가 불리고, 돌려준 글자가 응답 본문이 돼요.
    @GetMapping("/hello")
    String hello() {
        return "안녕하세요";
    }
}
"""

# ---------------------------------------------------------------- 1. 실제 포트로 요청
S1_START = IMPORTS + HELLO + """
// 스프링 부트 앱의 시작점이에요. 같은 패키지(app)의 컨트롤러를 찾아 등록해요.
@SpringBootApplication
public class Main {
    public static void main(String[] args) throws Exception {
        // 내장 웹 서버(톰캣)를 띄워요. try가 끝나면 서버도 닫혀요.
        try (var context = SpringApplication.run(Main.class, args)) {
            // 서버에 설정된 포트 값을 보여 줘요. 0이면 빈 포트를 자동으로 고른다는 뜻이에요.
            System.out.println("server.port=" + context.getEnvironment().getProperty("server.port"));
            // 고칠 곳: 요청을 보낼 포트를 8080으로 정해 두었어요.
            int port = 8080;
            Check.send(port);
        }
    }
}
""" + CHECK_GET
FIX1 = ("""            // 고칠 곳: 요청을 보낼 포트를 8080으로 정해 두었어요.
            int port = 8080;
""", """            // 서버가 실제로 연 포트를 읽어요. 실행할 때마다 바뀌니 숫자로 적어 두지 않아요.
""" + PORT_LINE)
S1_SOLUTION = S1_START.replace(*FIX1)

# ---------------------------------------------------------------- 2. 주소와 메서드 연결
S2_START = IMPORTS + """
// 요청을 받아 응답 본문을 돌려주는 컨트롤러예요.
@RestController
class HelloController {
    // GET /hello 요청이 오면 이 메서드가 불리고, 돌려준 글자가 응답 본문이 돼요.
    @GetMapping("/hello")
    String hello() {
        return "안녕하세요";
    }

    // 고칠 곳: 메서드는 있지만 어느 주소의 요청을 받을지 적지 않았어요.
    String bye() {
        return "또 만나요";
    }
}
""" + MAIN + CHECK_GET
FIX2 = ("""    // 고칠 곳: 메서드는 있지만 어느 주소의 요청을 받을지 적지 않았어요.
    String bye() {""", """    // GET /bye 요청을 이 메서드에 연결해요. 애너테이션이 없으면 스프링은 이 메서드를 모르는 척해요.
    @GetMapping("/bye")
    String bye() {""")
S2_SOLUTION = S2_START.replace(*FIX2)

# ---------------------------------------------------------------- 3. 경로 변수
MEMOS = """
// 번호로 메모를 찾아 응답하는 컨트롤러예요.
@RestController
class MemoController {
    // 미리 넣어 둔 메모예요. 1번은 장보기, 2번은 운동이에요.
    private final Map<Integer, String> memos = Map.of(1, "장보기", 2, "운동");
"""
S3_START = IMPORTS + MEMOS + """
    // 고칠 곳: /memos/1 주소 하나만 받아요.
    @GetMapping("/memos/1")
    String memo() {
        return memos.get(1);
    }
}
""" + MAIN + CHECK_GET
FIX3 = ("""    // 고칠 곳: /memos/1 주소 하나만 받아요.
    @GetMapping("/memos/1")
    String memo() {
        return memos.get(1);
    }""", """    // 주소의 {id} 자리에 온 값이 매개변수 id로 들어와요. /memos/2면 id는 2예요.
    @GetMapping("/memos/{id}")
    String memo(@PathVariable int id) {
        return memos.get(id);
    }""")
S3_SOLUTION = S3_START.replace(*FIX3)

# ---------------------------------------------------------------- 4. 없는 번호는 404
S4_START = IMPORTS + MEMOS + """
    // 주소의 {id} 자리에 온 값이 매개변수 id로 들어와요.
    // 고칠 곳: 없는 번호여도 상태 코드는 200이에요.
    @GetMapping("/memos/{id}")
    String memo(@PathVariable int id) {
        String title = memos.get(id);
        return title;
    }
}
""" + MAIN + CHECK_GET
FIX4 = ("""    // 고칠 곳: 없는 번호여도 상태 코드는 200이에요.
    @GetMapping("/memos/{id}")
    String memo(@PathVariable int id) {
        String title = memos.get(id);
        return title;
    }""", """    // ResponseEntity는 상태 코드와 본문을 함께 담는 응답이에요.
    @GetMapping("/memos/{id}")
    ResponseEntity<String> memo(@PathVariable int id) {
        String title = memos.get(id);
        // 없는 번호면 본문 없이 404 Not Found로 응답해요.
        if (title == null) return ResponseEntity.notFound().build();
        // 있으면 200 OK와 함께 제목을 본문에 담아요.
        return ResponseEntity.ok(title);
    }""")
S4_SOLUTION = S4_START.replace(*FIX4)

# ---------------------------------------------------------------- 5. JSON 응답
RECORD = """
// 응답 본문으로 보낼 메모예요. 구성요소 title이 JSON의 키가 돼요.
record MemoResponse(String title) {}
"""
S5_START = IMPORTS + RECORD + MEMOS + """
    // 고칠 곳: 제목 글자만 본문에 담아요.
    @GetMapping("/memos/{id}")
    ResponseEntity<String> memo(@PathVariable int id) {
        String title = memos.get(id);
        // 없는 번호면 본문 없이 404 Not Found로 응답해요.
        if (title == null) return ResponseEntity.notFound().build();
        return ResponseEntity.ok(title);
    }
}
""" + MAIN + CHECK_GET
FIX5A = ("""    // 고칠 곳: 제목 글자만 본문에 담아요.
    @GetMapping("/memos/{id}")
    ResponseEntity<String> memo(@PathVariable int id) {""", """    // 객체를 돌려주면 스프링이 JSON으로 바꾸고 Content-Type을 application/json으로 정해요.
    @GetMapping("/memos/{id}")
    ResponseEntity<MemoResponse> memo(@PathVariable int id) {""")
FIX5B = ("""        return ResponseEntity.ok(title);""", """        // 제목을 MemoResponse에 담아 돌려줘요. 본문은 {"title":"장보기"} 모양이 돼요.
        return ResponseEntity.ok(new MemoResponse(title));""")
S5_SOLUTION = S5_START.replace(*FIX5A).replace(*FIX5B)

# ---------------------------------------------------------------- 6. 도전
S6_START = IMPORTS + RECORD + MEMOS + """
    // 고칠 곳이 두 군데 있어요. 실행해서 출력부터 확인하세요.
    @GetMapping("/memos/{no}")
    ResponseEntity<MemoResponse> memo(@PathVariable int id) {
        String title = memos.get(id);
        return ResponseEntity.ok(new MemoResponse(title));
    }
}
""" + MAIN + CHECK_GET
FIX6A = ("""    // 고칠 곳이 두 군데 있어요. 실행해서 출력부터 확인하세요.
    @GetMapping("/memos/{no}")""", """    // 주소의 {id}와 매개변수 이름 id가 같아야 값이 들어와요.
    @GetMapping("/memos/{id}")""")
FIX6B = ("""        String title = memos.get(id);
        return ResponseEntity.ok(""", """        String title = memos.get(id);
        // 없는 번호면 본문 없이 404로 응답해요. 빈 제목을 200으로 보내지 않아요.
        if (title == null) return ResponseEntity.notFound().build();
        return ResponseEntity.ok(""")
S6_SOLUTION = S6_START.replace(*FIX6A).replace(*FIX6B)

C1 = '조심하세요. 8080처럼 익숙한 포트를 적기 쉬워요. 서버는 다른 포트에 열려서 연결이 거부돼요.'
C2 = '조심하세요. PostMapping을 붙이면 GET 요청은 405로 거절돼요. 메서드가 다르거든요.'
C3 = '조심하세요. 주소만 {id}로 바꾸고 memos.get(1)을 두기 쉬워요. 그러면 늘 장보기예요.'
C4 = '조심하세요. 본문에 없다고 적어도 상태 코드가 200이면 받는 쪽은 성공으로 읽어요.'
C5 = '조심하세요. JSON 모양 글자를 이어 붙이기 쉬워요. 그러면 Content-Type은 text/plain이에요.'
C6 = '조심하세요. 주소 이름만 고치면 9번이 여전히 200으로 나가요. null 제목을 담아서요.'

HELLO_OK = '200 text/plain;charset=UTF-8 안녕하세요'
BYE_OK = '200 text/plain;charset=UTF-8 또 만나요'
SHOP = '200 text/plain;charset=UTF-8 장보기'
GYM = '200 text/plain;charset=UTF-8 운동'
NOT_FOUND_EMPTY = '404 - (본문 없음)'
SHOP_JSON = '200 application/json {"title":"장보기"}'
GYM_JSON = '200 application/json {"title":"운동"}'

LESSON = java_lesson(
    key='spring-boot-first', folder='spring_boot_first', pilot='봄', revision=1,
    category='spring', category_title='Spring', track=None,
    category_evidence='스프링 부트로 HTTP 요청 하나에 응답 하나를 돌려주는 첫 웹 수업이에요. Spring DI 수업과 같은 Spring 분류에 들어가요.',
    track_evidence='트랙 없음: 새 수업의 트랙(필수·고급)은 사용자 승인 없이 정하지 않아요.',
    added_on=ADDED_ON, approval=APPROVAL,
    origin='이슈 #24(#10 분할, 2026-12-06 오너 위임 결정) 수업 A로 새로 만든 Spring Boot 첫 웹 선택 수업. 옛 초안은 원본이 없어 쓰지 않았어요.',
    decided_by='오너 위임: 2026-12-06 #10 분할 계획 결정(자리와 분류는 작성자 판단)',
    after='web-name-routing',
    sequence_rationale=('spring_web_rationale',
                        'Spring Boot 웹 두 수업(spring-boot-first → spring-rest-validation)은 웹서버 세 수업(web-name-routing) 뒤, SQL 앞에 둔다. '
                        '선수는 Spring DI(spring-di), HTTP 요청과 응답(network-http), 주소와 포트(network-endpoints)다. spring-boot-web 묶음만 쓰고 DB는 쓰지 않는다. '
                        '후속 JPA·Spring Security 수업의 선수다(2026-12-07 #24). 기존 수업의 상대 순서와 선수 관계는 유지한다.'),
    title='Spring Boot · 요청 하나에 응답 하나',
    audience='HTTP 요청과 응답(상태 코드·헤더·본문), 주소와 포트를 알고, 스프링 컨테이너가 객체를 만들어 건네는 것을 본 자바 학습자. 스프링 부트로 웹 앱을 처음 만드는 사람',
    prerequisites=['HTTP 요청 줄·상태 코드·헤더·본문을 읽을 수 있어요(HTTP 요청과 응답).',
                   'IP 주소와 포트로 프로그램을 찾아가는 것을 알아요(주소와 포트).',
                   '스프링 컨테이너가 빈을 만들고 건네는 것을 봤어요(Spring DI).'],
    objectives=['스프링 부트 앱이 띄운 내장 서버에 실제 HTTP 요청을 보내고, 상태 코드·Content-Type·본문을 읽어요.',
                '요청 주소를 컨트롤러 메서드에 연결하고, 주소의 번호를 경로 변수로 받아요.',
                '없는 번호에 404로 응답하고, 객체를 돌려줘 JSON 응답과 application/json 헤더를 만들어요.'],
    scope=['SpringApplication.run과 내장 서버, 자동 배정 포트(server.port=0)와 local.server.port, '
           '@RestController·@GetMapping, @PathVariable, ResponseEntity로 상태 코드 정하기(200·404), '
           'record를 돌려주는 JSON 응답과 Content-Type'],
    out_of_scope=['요청 본문·검증·오류 본문 통일·필터(다음 수업 spring-rest-validation)', 'DB·JPA', '자동 설정의 내부 동작',
                  '쿼리 매개변수·POST 같은 다른 매핑', '애너테이션 목록 암기'],
    sources=[
        ('https://docs.spring.io/spring-boot/4.2/how-to/webserver.html',
         'server.port를 0으로 두면 빈 포트를 자동으로 골라요. 실제 포트는 실행 중에 local.server.port 속성으로 읽어요.',
         '공식 문서예요. 8080에 보낸 요청이 거부되고 local.server.port로 보낸 요청이 성공하는 것을 spring-boot-web 4.2.0 실행으로 확인해요.'),
        ('https://docs.spring.io/spring-framework/reference/web/webmvc/mvc-controller/ann-requestmapping.html',
         '@GetMapping은 GET 요청의 주소를 메서드에 연결하고, {id} 같은 URI 변수는 @PathVariable로 받아요.',
         '공식 참조 문서예요. 연결하지 않은 메서드의 404, POST로 연결했을 때의 405, 경로 변수로 고른 메모를 실행으로 확인해요.'),
        ('https://docs.spring.io/spring-framework/reference/web/webmvc/mvc-controller/ann-methods/responseentity.html',
         'ResponseEntity는 상태 코드·헤더·본문을 함께 정하는 반환 값이에요.',
         '공식 참조 문서예요. 없는 번호가 200 빈 본문에서 404로 바뀌는 것을 실행으로 확인해요.'),
        ('https://docs.spring.io/spring-framework/reference/web/webmvc/mvc-controller/ann-methods/return-types.html',
         '@RestController 메서드가 돌려준 객체는 메시지 변환기로 본문이 돼요. 글자는 text/plain, 객체는 JSON(application/json)이에요.',
         '공식 참조 문서예요. 글자를 이어 붙인 JSON과 record의 Content-Type 차이를 실제 응답 헤더로 확인해요.'),
    ],
    description='스프링 부트 앱에 실제 HTTP 요청을 보내 응답을 읽어요. 주소를 메서드에 연결하고, 번호로 메모를 골라 없으면 404, 있으면 JSON으로 응답해요.',
    brief=('자동 배정 포트로 요청 보내기, @GetMapping, @PathVariable, ResponseEntity와 404, JSON 응답을 다뤄요.',
           '번호로 메모 하나를 찾아 있으면 JSON, 없으면 404로 응답하는 주소를 만들어요.',
           ['요청은 서버가 실제로 연 포트로 보내요.', '주소는 애너테이션으로 메서드에 연결해요.', '상태 코드와 Content-Type도 응답이에요.'],
           '모든 스텝을 spring-boot-web 4.2.0 묶음으로 실행해요. 같은 프로그램 안의 검사 코드가 127.0.0.1의 자동 배정 포트로 실제 요청을 보내요. DB는 쓰지 않아요.',
           '없는 메모를 찾았는데 200이 오면 무엇이 곤란할까요?'),
    representative=dict(slug='memo-json-challenge', expected_action='경로 변수 이름을 맞추고, 없는 번호는 404로 응답하게 고쳐요.',
                        acceptance='있는 번호는 200과 application/json의 {"title":…} 본문, 없는 번호는 본문 없는 404여야 해요.',
                        reset='준비 코드와 입력으로 돌아가요.', narration='500 오류를 보고 주소의 변수 이름을 맞춘 뒤, 200으로 나가는 없는 번호를 404로 고쳐요.'),
    chapters=[
        dict(title='요청이 메서드에 닿게 해요', objectives=['스프링 부트 앱이 연 실제 포트로 요청을 보내고, 요청 주소를 컨트롤러 메서드에 연결해요.'],
             units=[
                 dict(title='부트 앱에 요청 보내기',
                      objectives=['고정 포트로 보낸 요청이 거부되는 것을 보고, 서버가 실제로 연 포트로 보내요.',
                                  '메서드에 주소를 연결하지 않으면 404, 다른 HTTP 메서드로 연결하면 405가 나오는 것을 확인해요.'],
                      premise='Main은 스프링 부트 앱을 띄우고, 같은 프로그램 아래쪽 검사 코드(Check)가 그 앱에 실제 HTTP 요청을 보내요. 입력 한 줄이 GET 요청 하나예요.',
                      steps=[
                          web(slug='auto-port', title='서버가 실제로 연 포트로 요청을 보내세요',
                              objectives=['스프링 부트 내장 서버가 빈 포트에서 열린다는 것을 보고, 실행 중에 읽은 포트로 요청을 보내요.'],
                              intro=['검사 코드가 127.0.0.1의 8080 포트로 요청을 보내요. 그런데 연결이 거부돼요.'],
                              know='SpringApplication.run은 내장 웹 서버를 띄워요. 이 실행 환경은 server.port를 0으로 줘서, 서버가 빈 포트를 골라 열어요. 실제 포트는 실행 중에 local.server.port 속성으로 읽어요.',
                              todo=[TODO_RUN_BEFORE + ' server.port 값과 오류를 확인하세요.',
                                    '`int port = 8080;`을 `local.server.port` 속성을 읽는 줄로 고치세요.',
                                    TODO_RUN_AFTER, TODO_SUBMIT],
                              starter=S1_START, solution=S1_SOLUTION,
                              tests=[('/hello', 'server.port=0\n' + HELLO_OK),
                                     ('/hello\n/hi', 'server.port=0\n' + HELLO_OK + '\n' + default_error(404, 'Not Found', '/hi'))],
                              success='server.port는 0이고, /hello 요청이 200과 안녕하세요로 돌아와요.',
                              complexity=dict(prior='주소와 포트, HTTP 요청과 응답을 읽어 봤어요. 스프링 컨테이너를 띄워 봤어요.',
                                              new='내장 서버의 자동 배정 포트와 local.server.port',
                                              changed='고정 포트 8080을 실행 중에 읽은 포트로', evidence='연결 거부 오류와 200 응답 줄', lines=1),
                              narration=[
                                  ('say', '스프링 부트 앱에 처음으로 요청을 보내는 문제예요.', 'text:서버가 실제로 연 포트로 요청을 보내세요'),
                                  ('run', None, 'ConnectException'),
                                  ('say', 'server.port는 0이에요. 그리고 ConnectException으로 멈췄어요.', 'output'),
                                  ('say', '0은 빈 포트를 알아서 고르라는 뜻이에요. 8080에는 아무도 없죠.', 'code:int port = 8080;'),
                                  ('patch', *FIX1, '서버가 실제로 연 포트를 읽어서 보내요.'),
                                  ('run',),
                                  ('say', '이번엔 200과 text/plain, 본문 안녕하세요가 왔어요.', 'output'),
                                  ('say', '실제 포트는 실행마다 달라요. 그래서 실행 중에 읽어요.', 'text:실제 포트는 실행 중에 local.server.port 속성으로 읽어요.'),
                                  ('say', C1, 'code:local.server.port'),
                                  ('submit',)],
                              review={C1: '이슈의 완료 기준(고정 포트 사용 답은 거절)과 같은 실수예요. 시작 코드(8080)가 연결 거부로 실패하고, --server.port=8080으로 서버까지 고정한 오답은 server.port 줄이 달라 거절되는 것을 실행으로 확인해요.'},
                              accepts=[([(PORT_LINE, '            int port = ((org.springframework.boot.web.server.context.WebServerApplicationContext) context).getWebServer().getPort();\n')],
                                        '실행 중인 웹 서버에게 포트를 직접 물어도 같은 포트예요.'),
                                       ([(PORT_LINE, '            int port = context.getEnvironment().getProperty("local.server.port", Integer.class);\n')],
                                        '속성을 정수로 바로 읽어도 같은 포트예요.')],
                              rejects=[([('SpringApplication.run(Main.class, args)', 'SpringApplication.run(Main.class, "--server.port=8080")'),
                                         (PORT_LINE, '            int port = 8080;\n')],
                                        '서버까지 8080에 고정하면 포트 자동 배정을 끄는 거예요. server.port가 0이 아니라서 거절돼요.')]),
                          web(slug='map-method', title='/bye 요청을 메서드에 연결하세요',
                              objectives=['@GetMapping으로 요청 주소를 메서드에 연결해야 그 메서드가 불린다는 것을 확인해요.'],
                              intro=['HelloController에 작별 인사를 돌려줄 bye 메서드를 더했어요. 그런데 /bye 요청은 404예요.'],
                              know='스프링은 @GetMapping 같은 애너테이션에 적힌 주소와 HTTP 메서드로 요청을 메서드에 연결해요. 연결되지 않은 주소는 404 Not Found예요.',
                              todo=[TODO_RUN_BEFORE + ' /bye 요청의 상태 코드를 확인하세요.',
                                    '`bye()` 메서드 위에 `@GetMapping("/bye")`를 붙이세요.',
                                    TODO_RUN_AFTER, TODO_SUBMIT],
                              starter=S2_START, solution=S2_SOLUTION,
                              tests=[('/bye', BYE_OK),
                                     ('/hello\n/bye', HELLO_OK + '\n' + BYE_OK),
                                     ('/bye\n/hi', BYE_OK + '\n' + default_error(404, 'Not Found', '/hi'))],
                              success='/bye 요청이 200과 또 만나요로 돌아와요.',
                              complexity=dict(prior='/hello 요청이 컨트롤러 메서드에서 응답을 받는 것을 봤어요.', new='@GetMapping으로 주소와 메서드 연결',
                                              changed='연결 애너테이션 한 줄 추가', evidence='/bye의 404와 200', lines=1),
                              narration=[
                                  ('say', '/bye 요청이 bye 메서드에 닿게 하는 문제예요.', 'text:/bye 요청을 메서드에 연결하세요'),
                                  ('run',),
                                  ('say', '/bye는 404 Not Found예요. 본문은 스프링 부트의 기본 오류 JSON이고요.', 'output'),
                                  ('say', 'bye 메서드 위에 연결하는 애너테이션이 없어요.', 'code:String bye() {'),
                                  ('patch', *FIX2, 'GET /bye를 이 메서드에 연결해요.'),
                                  ('run',),
                                  ('say', '이제 200, 본문은 또 만나요예요.', 'output'),
                                  ('say', '주소와 HTTP 메서드, 둘 다 맞아야 메서드가 불려요.', 'text:주소와 HTTP 메서드로 요청을 메서드에 연결해요.'),
                                  ('say', C2, 'code:@GetMapping("/bye")'),
                                  ('submit',)],
                              review={C2: '「연결만 하면 되겠지」로 POST를 고르는 실수예요. 기록된 오답(@PostMapping("/bye"))이 GET 요청에 405로 거절되는 것을 실행으로 확인해요.'},
                              accepts=[([('    @GetMapping("/bye")\n', '    @org.springframework.web.bind.annotation.RequestMapping("/bye")\n')],
                                        '메서드를 정하지 않은 @RequestMapping도 GET 요청을 받아요.')],
                              rejects=[([('    @GetMapping("/bye")\n', '    @org.springframework.web.bind.annotation.PostMapping("/bye")\n')],
                                        'POST로 연결하면 GET /bye는 405 Method Not Allowed예요.')]),
                      ]),
             ]),
        dict(title='응답을 정해요', objectives=['주소의 번호로 메모를 고르고, 상태 코드와 Content-Type까지 요청한 사람이 읽을 응답으로 정해요.'],
             units=[
                 dict(title='번호로 메모 하나 고르기',
                      objectives=['주소의 번호를 경로 변수로 받아 그 메모를 돌려줘요.', '없는 번호가 200 빈 본문으로 나가는 것을 보고 404로 바꿔요.'],
                      premise='MemoController는 1번 장보기, 2번 운동 두 메모를 가지고 있어요. 요청 주소 /memos/번호로 메모 하나를 찾아요.',
                      steps=[
                          web(slug='path-variable', title='주소의 번호로 메모를 고르세요',
                              objectives=['주소 일부를 {id}로 적고 @PathVariable로 받으면, 한 메서드가 여러 주소를 받는다는 것을 확인해요.'],
                              intro=['메서드가 /memos/1 주소만 받아요. /memos/2를 물으면 404예요.'],
                              know='@GetMapping("/memos/{id}")처럼 주소에 {이름}을 적으면 그 자리는 무엇이든 받아요. 그 값은 같은 이름의 @PathVariable 매개변수로 들어와요. 이것을 경로 변수라고 해요.',
                              todo=[TODO_RUN_BEFORE + ' /memos/2의 상태 코드를 확인하세요.',
                                    '주소를 `"/memos/{id}"`로 바꾸세요.',
                                    '메서드가 `@PathVariable int id`를 받게 하고 `memos.get(id)`를 돌려주세요.',
                                    TODO_RUN_AFTER, TODO_SUBMIT],
                              starter=S3_START, solution=S3_SOLUTION,
                              tests=[('/memos/1\n/memos/2', SHOP + '\n' + GYM),
                                     ('/memos/2', GYM),
                                     ('/memos/2\n/memos/1', GYM + '\n' + SHOP)],
                              success='/memos/1은 장보기, /memos/2는 운동이에요.',
                              complexity=dict(prior='@GetMapping으로 주소 하나를 메서드에 연결해 봤어요.', new='경로 변수(@PathVariable)',
                                              changed='고정 주소를 {id} 주소와 매개변수로', evidence='/memos/2의 404와 운동', lines=3),
                              narration=[
                                  ('say', '주소에 든 번호로 메모 하나를 고르는 문제예요.', 'text:주소의 번호로 메모를 고르세요'),
                                  ('run',),
                                  ('say', '1번은 장보기인데, 2번은 404예요.', 'output'),
                                  ('say', '연결된 주소가 /memos/1 하나뿐이거든요.', 'code:@GetMapping("/memos/1")'),
                                  ('patch', *FIX3, '번호 자리를 {id}로 비우고 매개변수로 받아요.'),
                                  ('run',),
                                  ('say', '이제 1번은 장보기, 2번은 운동이에요.', 'output'),
                                  ('say', '주소의 2가 매개변수 id로 들어왔어요.', 'text:같은 이름의 @PathVariable 매개변수로 들어와요.'),
                                  ('say', C3, 'code:memos.get(id)'),
                                  ('submit',)],
                              review={C3: '주소만 바꾸고 본문을 그대로 두는 실수예요. 기록된 오답(memos.get(1) 유지)이 /memos/2에 장보기를 돌려줘 거절되는 것을 실행으로 확인해요.'},
                              accepts=[([('    String memo(@PathVariable int id) {\n        return memos.get(id);',
                                          '    String memo(@PathVariable("id") int number) {\n        return memos.get(number);')],
                                        '@PathVariable("id")로 이름을 적으면 매개변수 이름은 달라도 돼요.')],
                              rejects=[([('        return memos.get(id);', '        return memos.get(1);')],
                                        '주소만 {id}로 바꾸고 1번을 돌려주면 /memos/2도 장보기예요.')]),
                          web(slug='not-found-404', title='없는 번호에는 404로 응답하세요',
                              objectives=['없는 번호가 200 빈 본문으로 나가는 것을 보고, ResponseEntity로 404 Not Found를 정해요.'],
                              intro=['/memos/9처럼 없는 번호를 물으면 200이 와요. 본문은 비어 있어요.'],
                              know='상태 코드는 요청한 쪽이 성공과 실패를 가르는 기준이에요. ResponseEntity를 돌려주면 상태 코드와 본문을 함께 정해요. ResponseEntity.notFound().build()는 본문 없는 404, ResponseEntity.ok(값)은 200과 본문이에요.',
                              todo=[TODO_RUN_BEFORE + ' /memos/9의 상태 코드와 본문을 확인하세요.',
                                    '반환 타입을 `ResponseEntity<String>`으로 바꾸세요.',
                                    '`title`이 `null`이면 `ResponseEntity.notFound().build()`를 돌려주세요.',
                                    '있으면 `ResponseEntity.ok(title)`을 돌려주세요.',
                                    TODO_RUN_AFTER, TODO_SUBMIT],
                              starter=S4_START, solution=S4_SOLUTION,
                              tests=[('/memos/1\n/memos/9', SHOP + '\n' + NOT_FOUND_EMPTY),
                                     ('/memos/7\n/memos/2', NOT_FOUND_EMPTY + '\n' + GYM),
                                     ('/memos/0', NOT_FOUND_EMPTY)],
                              success='있는 번호는 200과 제목, 없는 번호는 본문 없는 404예요.',
                              complexity=dict(prior='경로 변수로 메모를 골라 봤어요. HTTP 상태 코드 200·404를 읽어 봤어요.', new='ResponseEntity로 상태 코드 정하기',
                                              changed='반환 타입과 없는 번호의 응답', evidence='/memos/9의 200 빈 본문과 404', lines=3),
                              narration=[
                                  ('say', '없는 번호를 물었을 때 404로 답하는 문제예요.', 'text:없는 번호에는 404로 응답하세요'),
                                  ('run',),
                                  ('say', '9번은 없는데 200이에요. 본문만 비어 있죠.', 'output'),
                                  ('say', 'Map에 없으면 title이 null이에요. 그걸 그대로 돌려줘요.', 'code:return title;'),
                                  ('patch', *FIX4, '상태 코드를 직접 정하는 ResponseEntity로 바꿔요.'),
                                  ('run',),
                                  ('say', '9번은 404, 1번은 여전히 200 장보기예요.', 'output'),
                                  ('say', '받는 쪽은 상태 코드부터 보고 성공인지 가려요.', 'text:상태 코드는 요청한 쪽이 성공과 실패를 가르는 기준이에요.'),
                                  ('say', C4, 'code:ResponseEntity.notFound().build()'),
                                  ('submit',)],
                              review={C4: '「없음」을 본문 글자로만 알리는 실수예요. 기록된 오답(없으면 "없는 메모예요"를 200으로)이 404가 아니라서 거절되는 것을 실행으로 확인해요.'},
                              accepts=[([('        if (title == null) return ResponseEntity.notFound().build();\n', ''),
                                         ('        return ResponseEntity.ok(title);', '        return ResponseEntity.of(java.util.Optional.ofNullable(title));')],
                                        'ResponseEntity.of는 값이 없으면 404, 있으면 200이에요.'),
                                       ([('ResponseEntity.notFound().build()', 'ResponseEntity.status(404).build()')],
                                        '상태 코드 404를 숫자로 정해도 같은 응답이에요.')],
                              rejects=[([('        if (title == null) return ResponseEntity.notFound().build();\n', ''),
                                         ('        return ResponseEntity.ok(title);', '        return ResponseEntity.ok(title == null ? "없는 메모예요" : title);')],
                                        '없다는 글자를 200으로 보내면 받는 쪽은 성공으로 읽어요.')]),
                      ]),
                 dict(title='JSON으로 응답하기',
                      objectives=['객체를 돌려주면 JSON 본문과 application/json 헤더가 함께 정해진다는 것을 확인해요.',
                                  '경로 변수와 404, JSON 응답을 한 메서드에서 함께 맞춰요.'],
                      premise='메모 앱 화면은 응답이 JSON이라고 Content-Type으로 확인한 뒤 title 키를 읽어요. MemoResponse 레코드를 준비해 두었어요.',
                      steps=[
                          web(slug='json-response', title='메모를 JSON으로 응답하세요',
                              objectives=['글자 대신 record를 돌려주면 스프링이 JSON 본문과 application/json 헤더를 만든다는 것을 확인해요.'],
                              intro=['지금은 제목 글자만 text/plain으로 보내요. 화면은 application/json의 {"title":…}을 기다려요.'],
                              know='컨트롤러가 객체를 돌려주면 스프링이 JSON 변환기로 본문을 만들어요. 레코드의 구성요소 이름이 JSON의 키가 돼요. 이때 Content-Type 헤더도 application/json이 돼요.',
                              todo=[TODO_RUN_BEFORE + ' Content-Type과 본문을 확인하세요.',
                                    '반환 타입을 `ResponseEntity<MemoResponse>`로 바꾸세요.',
                                    '`ResponseEntity.ok(new MemoResponse(title))`를 돌려주세요.',
                                    TODO_RUN_AFTER, TODO_SUBMIT],
                              starter=S5_START, solution=S5_SOLUTION,
                              tests=[('/memos/1', SHOP_JSON),
                                     ('/memos/2\n/memos/9', GYM_JSON + '\n' + NOT_FOUND_EMPTY),
                                     ('/memos/9\n/memos/1', NOT_FOUND_EMPTY + '\n' + SHOP_JSON)],
                              success='있는 번호는 application/json과 {"title":…} 본문이에요.',
                              complexity=dict(prior='ResponseEntity로 200과 404를 정해 봤어요. 응답 헤더 Content-Type을 읽어 봤어요.', new='record 반환과 JSON 변환·Content-Type',
                                              changed='글자 본문을 MemoResponse로', evidence='Content-Type 헤더와 본문 모양', lines=2),
                              narration=[
                                  ('say', '메모 하나를 JSON 본문으로 보내는 문제예요.', 'text:메모를 JSON으로 응답하세요'),
                                  ('run',),
                                  ('say', 'Content-Type이 text/plain이고, 본문은 장보기 글자뿐이에요.', 'output'),
                                  ('say', '반환 타입이 String이라 글자로 보내요.', 'code:ResponseEntity<String> memo'),
                                  ('patch', *FIX5A, '반환 타입을 MemoResponse로 바꿔요.'),
                                  ('patch', *FIX5B, '제목을 MemoResponse에 담아 돌려줘요.'),
                                  ('run',),
                                  ('say', '이제 application/json이에요. 본문엔 title 키가 있고요.', 'output'),
                                  ('say', '구성요소 이름 title이 그대로 JSON 키가 됐어요.', 'text:레코드의 구성요소 이름이 JSON의 키가 돼요.'),
                                  ('say', C5, 'code:new MemoResponse(title)'),
                                  ('submit',)],
                              review={C5: '본문 모양만 맞추는 실수예요. 기록된 오답(JSON 모양 글자를 이어 붙여 String으로)이 본문은 같아도 Content-Type이 text/plain이라 거절되는 것을 실제 응답 헤더로 확인해요.'},
                              accepts=[([('        return ResponseEntity.ok(new MemoResponse(title));', '        return ResponseEntity.ok().body(new MemoResponse(title));')],
                                        'ok()로 상태를 정하고 body로 본문을 담아도 같은 응답이에요.')],
                              rejects=[([('ResponseEntity<MemoResponse> memo', 'ResponseEntity<String> memo'),
                                         ('        return ResponseEntity.ok(new MemoResponse(title));', '        return ResponseEntity.ok("{\\"title\\":\\"" + title + "\\"}");')],
                                        '글자로 JSON 모양을 만들면 본문은 같아도 Content-Type이 text/plain이에요.')]),
                          web(slug='memo-json-challenge', title='번호로 고른 메모를 JSON으로, 없으면 404로 응답하세요',
                              objectives=['경로 변수 이름, 없는 번호의 404, JSON 응답을 한 메서드에서 함께 맞춰요.'],
                              intro=['메모 하나를 JSON으로 돌려주는 메서드예요. 그런데 어떤 번호를 물어도 500이 와요.',
                                     '있는 번호는 200과 JSON, 없는 번호는 본문 없는 404여야 해요.'],
                              know='고칠 곳은 두 군데예요. 앞의 두 단원에서 한 것을 함께 써요. 500 Internal Server Error는 서버 코드가 요청을 처리하지 못했다는 뜻이에요.',
                              todo=[TODO_RUN_BEFORE + ' 상태 코드를 확인하세요.',
                                    '주소의 경로 변수 이름을 매개변수 `id`와 맞추세요.',
                                    '`title`이 `null`이면 `ResponseEntity.notFound().build()`를 돌려주세요.',
                                    TODO_RUN_AFTER, TODO_SUBMIT],
                              starter=S6_START, solution=S6_SOLUTION,
                              tests=[('/memos/1\n/memos/9', SHOP_JSON + '\n' + NOT_FOUND_EMPTY),
                                     ('/memos/2', GYM_JSON),
                                     ('/memos/3\n/memos/2', NOT_FOUND_EMPTY + '\n' + GYM_JSON)],
                              success='있는 번호는 200과 JSON, 없는 번호는 본문 없는 404예요.',
                              complexity=dict(prior='경로 변수, ResponseEntity의 404, record JSON 응답을 따로 해 봤어요.', new='경로 변수·404·JSON을 한 메서드에서 함께 맞추기',
                                              changed='경로 변수 이름과 없는 번호의 응답', evidence='500, 200 null 본문, 404', lines=2),
                              narration=[
                                  ('say', '번호로 고른 메모를 JSON으로, 없으면 404로 답하는 도전이에요.', 'text:번호로 고른 메모를 JSON으로, 없으면 404로 응답하세요'),
                                  ('run',),
                                  ('say', '1번도 9번도 500 Internal Server Error예요.', 'output'),
                                  ('say', '주소는 {no}인데 매개변수는 id예요. 이름이 달라 값을 못 넣어요.', 'code:@GetMapping("/memos/{no}")'),
                                  ('patch', *FIX6A, '주소의 변수 이름을 id로 맞춰요.'),
                                  ('run',),
                                  ('say', '1번은 JSON으로 왔어요. 그런데 9번이 200이고 title은 null이에요.', 'output'),
                                  ('patch', *FIX6B, '없는 번호는 404로 돌려보내요.'),
                                  ('run',),
                                  ('say', '1번은 JSON, 9번은 본문 없는 404예요.', 'output'),
                                  ('say', '주소, 상태 코드, 본문 모양을 모두 맞췄어요.', 'text:있는 번호는 200과 JSON, 없는 번호는 본문 없는 404여야 해요.'),
                                  ('say', C6, 'code:if (title == null)'),
                                  ('submit',)],
                              review={C6: '500을 고치고 멈추는 실수예요. 기록된 오답(주소 이름만 고침)이 없는 번호에 200 {"title":null}을 보내 거절되는 것을 실행으로 확인해요.'},
                              accepts=[([('    @GetMapping("/memos/{id}")\n    ResponseEntity<MemoResponse> memo(@PathVariable int id) {',
                                          '    @GetMapping("/memos/{no}")\n    ResponseEntity<MemoResponse> memo(@PathVariable("no") int id) {')],
                                        '주소는 {no}로 두고 @PathVariable("no")로 이름을 적어도 같은 값이 들어와요.')],
                              rejects=[([('        if (title == null) return ResponseEntity.notFound().build();\n', '')],
                                        '주소 이름만 맞추면 없는 번호가 200 {"title":null}로 나가요.'),
                                       ([('    @GetMapping("/memos/{id}")\n', '    @GetMapping("/memos/{no}")\n')],
                                        '404만 더하고 주소 이름을 그대로 두면 모든 요청이 500이에요.')]),
                      ]),
             ]),
    ],
)
LESSON.update(
    release={'at': '2026-12-07T09:00:00Z', 'summary': 'Spring Boot 첫 웹 수업 두 개를 추가했어요.',
             'reason': '이슈 #24(#10 분할)로 스프링 부트 컨트롤러와 입력 검증·오류 응답·필터를 다루는 Spring Boot 웹 선택 수업 두 개를 만들었어요.',
             'details': ['「Spring Boot · 요청 하나에 응답 하나」는 자동 배정 포트, 주소 연결, 경로 변수, 404, JSON 응답을 6단계로 다뤄요.',
                         '「입력 검증과 오류 응답」은 요청 본문 DTO, @Valid와 400, 오류 본문 통일, 필터로 보는 요청 흐름을 8단계로 다뤄요.',
                         '모든 단계를 spring-boot-web 4.2.0 묶음으로 실행하고, 같은 프로그램 안의 검사 코드가 실제 HTTP 응답의 상태 코드·헤더·본문을 채점해요. Spring 묶음을 지원하는 플레이어(v0.1.0-build.203 이상)가 필요해요.',
                         '기존 수업의 순서·문제·학습 기록은 그대로예요. 새 수업은 웹서버 수업 다음, SQL 앞에 연결해요.']},
    openings=['이 수업에서는 스프링 부트 앱에 실제 HTTP 요청을 보내고 응답을 정해 봐요.',
              '서버가 연 포트로 요청을 보내는 것부터 시작해요. 그다음 주소를 메서드에 연결하고, 번호로 메모를 골라요. 마지막엔 404와 JSON 응답을 맞춰요.'],
    sequence_prerequisites=['spring-di', 'network-endpoints', 'network-http'],
    challenge_reason='경로 변수 이름, 없는 번호의 404, JSON 응답을 함께 고치는 마지막 문제를 spring-boot-web 실행의 실제 HTTP 응답(상태 코드·Content-Type·본문)으로 채점해요.')
