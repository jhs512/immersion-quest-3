"""U1 인증(이슈 #27 수업 A): 규칙으로 막기(403) → 로그인 방법(Basic)으로 401과 200 → 로그인한 사람의 메모만 → 비밀번호 인코더 → 도전.

모든 스텝이 `spring-boot-web` + `spring-boot-security` 묶음(`java_libraries`, 컴파일 실행)으로 채점해요. 같은 JVM의 검사 코드가
앱의 자동 배정 포트로 실제 HTTP 요청을 보내요. 컨트롤러는 요청을 받을 때 한 줄을 출력해서, 보안 필터가 컨트롤러 앞에서
요청을 돌려보냈는지(컨트롤러 줄 없음) 출력으로 보여요. 이 줄은 응답이 나가기 전에 출력돼서 순서가 정해져 있어요. DB는 없어요.
"""
from common import START_PREV, TODO_RUN_BEFORE, TODO_RUN_AFTER, TODO_SUBMIT, java_lesson
from spring_security_common import BASIC_IMPORTS, CHECK_BASIC, MAIN, MAIN_STORED, RATIONALE, SPRING, sec

IMPORTS = 'package app;\n\n' + BASIC_IMPORTS + """import java.security.Principal;
import java.util.ArrayList;
import java.util.List;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.security.config.Customizer;
import org.springframework.security.config.annotation.web.builders.HttpSecurity;
import org.springframework.security.core.userdetails.User;
import org.springframework.security.core.userdetails.UserDetailsService;
import org.springframework.security.crypto.bcrypt.BCryptPasswordEncoder;
import org.springframework.security.crypto.factory.PasswordEncoderFactories;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.security.provisioning.InMemoryUserDetailsManager;
import org.springframework.security.web.SecurityFilterChain;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RestController;
"""

NOOP_USERS = """    // 이 앱의 사용자 두 명이에요. 비밀번호는 아직 원문 그대로({noop}) 저장했어요. 수업 뒤쪽에서 고쳐요.
    @Bean
    UserDetailsService users() {
        return new InMemoryUserDetailsManager(
                User.withUsername("alice").password("{noop}sky123").roles("USER").build(),
                User.withUsername("bob").password("{noop}sea456").roles("USER").build());
    }
"""
ENCODED_USERS = """    // 이 앱의 사용자 두 명이에요. 비밀번호는 인코더로 바꾼 값만 저장해요.
    @Bean
    UserDetailsService users() {
        // 앞에 {bcrypt} 같은 방식 이름을 붙여 저장하는 인코더예요. 로그인할 때도 이 이름을 보고 비교해요.
        PasswordEncoder encoder = PasswordEncoderFactories.createDelegatingPasswordEncoder();
        return new InMemoryUserDetailsManager(
                User.withUsername("alice").password(encoder.encode("sky123")).roles("USER").build(),
                User.withUsername("bob").password(encoder.encode("sea456")).roles("USER").build());
    }
"""

RULES_OPEN = """    // 보안 필터 체인이에요. 요청이 컨트롤러에 닿기 전에 이 규칙으로 먼저 검사해요.
    @Bean
    SecurityFilterChain rules(HttpSecurity http) throws Exception {
        http.authorizeHttpRequests(requests -> requests
                // 고칠 곳: 모든 요청을 누구에게나 열어 두었어요.
                .anyRequest().permitAll());
        return http.build();
    }
"""
RULE_FIX_OLD = """                // 고칠 곳: 모든 요청을 누구에게나 열어 두었어요.
                .anyRequest().permitAll());"""
RULE_FIX_NEW = """                // /hello는 누구나 볼 수 있어요.
                .requestMatchers("/hello").permitAll()
                // 나머지 요청은 누구인지 확인된(인증된) 사람만 통과해요.
                .anyRequest().authenticated());"""
RULES_NO_BASIC = """    // 보안 필터 체인이에요. 요청이 컨트롤러에 닿기 전에 이 규칙으로 먼저 검사해요.
    @Bean
    SecurityFilterChain rules(HttpSecurity http) throws Exception {
        http.authorizeHttpRequests(requests -> requests
""" + RULE_FIX_NEW.replace('\n', '\n', 1) + """
        // 고칠 곳: 누구인지 확인할 방법(로그인 방법)을 아직 정하지 않았어요.
        return http.build();
    }
"""
BASIC_OLD = """        // 고칠 곳: 누구인지 확인할 방법(로그인 방법)을 아직 정하지 않았어요.
        return http.build();"""
BASIC_NEW = """        // 요청의 Authorization 헤더에 실린 「이름:비밀번호」(Basic 방식)로 누구인지 확인해요.
        // 확인할 정보가 없거나 틀리면 401과 함께 WWW-Authenticate 헤더로 로그인 방법을 알려요.
        http.httpBasic(Customizer.withDefaults());
        return http.build();"""
RULES_BASIC = RULES_NO_BASIC.replace(BASIC_OLD, BASIC_NEW)


def config(rules, users):
    return """
// 보안 설정이에요. 스프링이 이 클래스의 @Bean 메서드가 돌려준 객체를 등록해요.
@Configuration
class SecurityConfig {
""" + rules + '\n' + users + '}\n'


RECORD = """
// 메모 하나예요. owner는 메모를 쓴 사람의 이름이에요.
record Memo(String owner, String title) {}
"""
CONTROLLER_HEAD = """
@RestController
class MemoController {
    // DB 대신 메모리에 둔 메모예요. alice의 메모 두 개, bob의 메모 한 개가 있어요.
    private final List<Memo> memos = List.of(new Memo("alice", "장보기"), new Memo("alice", "운동"), new Memo("bob", "독서"));

    // 누구나 볼 수 있는 인사말이에요.
    @GetMapping("/hello")
    String hello() {
        return "안녕하세요";
    }
"""
LIST_ALL = """
    // 메모 목록이에요. 요청이 컨트롤러까지 왔는지 보이도록 한 줄을 먼저 출력해요.
    @GetMapping("/memos")
    String memos() {
        System.out.println("  (컨트롤러가 /memos 요청을 받았어요)");
        List<String> titles = new ArrayList<>();
        for (Memo memo : memos) {
            titles.add(memo.owner() + ":" + memo.title());
        }
        return String.join(", ", titles);
    }
}
"""
LIST_MINE = """
    // 메모 목록이에요. 요청이 컨트롤러까지 왔는지 보이도록 한 줄을 먼저 출력해요.
    // Principal은 보안 필터가 확인한 「지금 요청을 보낸 사람」이에요. 스프링이 매개변수로 넣어 줘요.
    @GetMapping("/memos")
    String memos(Principal principal) {
        System.out.println("  (컨트롤러가 /memos 요청을 받았어요)");
        List<String> titles = new ArrayList<>();
        for (Memo memo : memos) {
            // 로그인한 사람의 이름과 메모 주인이 같은 메모만 담아요.
            if (memo.owner().equals(principal.getName())) {
                titles.add(memo.owner() + ":" + memo.title());
            }
        }
        return String.join(", ", titles);
    }
}
"""
CONTROLLER_ALL = RECORD + CONTROLLER_HEAD + LIST_ALL
CONTROLLER_MINE = RECORD + CONTROLLER_HEAD + LIST_MINE

# ---------------------------------------------------------------- 1. 규칙으로 막기
S1_START = IMPORTS + config(RULES_OPEN, NOOP_USERS) + CONTROLLER_ALL + MAIN + CHECK_BASIC
FIX1 = (RULE_FIX_OLD, RULE_FIX_NEW)
S1_SOLUTION = S1_START.replace(*FIX1)

# ---------------------------------------------------------------- 2. 로그인 방법(Basic)
S2_START = IMPORTS + config(RULES_NO_BASIC, NOOP_USERS) + CONTROLLER_ALL + MAIN + CHECK_BASIC
assert S2_START == S1_SOLUTION.replace('        return http.build();\n    }\n', BASIC_OLD.split('\n')[0] + '\n        return http.build();\n    }\n', 1)
FIX2 = (BASIC_OLD, BASIC_NEW)
S2_SOLUTION = S2_START.replace(*FIX2)

# ---------------------------------------------------------------- 3. 로그인한 사람의 메모만
LIST_OLD = """    // 메모 목록이에요. 요청이 컨트롤러까지 왔는지 보이도록 한 줄을 먼저 출력해요.
    @GetMapping("/memos")
    String memos() {"""
S3_START = (IMPORTS + config(RULES_BASIC, NOOP_USERS) + CONTROLLER_ALL + MAIN + CHECK_BASIC).replace(
    LIST_OLD, """    // 메모 목록이에요. 요청이 컨트롤러까지 왔는지 보이도록 한 줄을 먼저 출력해요.
    // 고칠 곳: 누가 보냈든 모든 사람의 메모를 돌려줘요.
    @GetMapping("/memos")
    String memos() {""")
assert S3_START.replace('    // 고칠 곳: 누가 보냈든 모든 사람의 메모를 돌려줘요.\n', '') == S2_SOLUTION
FIX3A = ("""    // 고칠 곳: 누가 보냈든 모든 사람의 메모를 돌려줘요.
    @GetMapping("/memos")
    String memos() {""", """    // Principal은 보안 필터가 확인한 「지금 요청을 보낸 사람」이에요. 스프링이 매개변수로 넣어 줘요.
    @GetMapping("/memos")
    String memos(Principal principal) {""")
FIX3B = ("""        for (Memo memo : memos) {
            titles.add(memo.owner() + ":" + memo.title());
        }""", """        for (Memo memo : memos) {
            // 로그인한 사람의 이름과 메모 주인이 같은 메모만 담아요.
            if (memo.owner().equals(principal.getName())) {
                titles.add(memo.owner() + ":" + memo.title());
            }
        }""")
S3_SOLUTION = S3_START.replace(*FIX3A).replace(*FIX3B)
assert S3_SOLUTION == IMPORTS + config(RULES_BASIC, NOOP_USERS) + CONTROLLER_MINE + MAIN + CHECK_BASIC

# ---------------------------------------------------------------- 4. 비밀번호 인코더
NOOP_OLD = """    // 이 앱의 사용자 두 명이에요. 비밀번호는 아직 원문 그대로({noop}) 저장했어요. 수업 뒤쪽에서 고쳐요.
    @Bean
    UserDetailsService users() {
        return new InMemoryUserDetailsManager("""
S4_START = (IMPORTS + config(RULES_BASIC, NOOP_USERS) + CONTROLLER_MINE + MAIN_STORED + CHECK_BASIC).replace(
    NOOP_OLD, """    // 이 앱의 사용자 두 명이에요.
    // 고칠 곳: 비밀번호를 원문 그대로({noop}) 저장했어요.
    @Bean
    UserDetailsService users() {
        return new InMemoryUserDetailsManager(""")
FIX4A = ("""    // 이 앱의 사용자 두 명이에요.
    // 고칠 곳: 비밀번호를 원문 그대로({noop}) 저장했어요.
    @Bean
    UserDetailsService users() {
        return new InMemoryUserDetailsManager(""", """    // 이 앱의 사용자 두 명이에요. 비밀번호는 인코더로 바꾼 값만 저장해요.
    @Bean
    UserDetailsService users() {
        // 앞에 {bcrypt} 같은 방식 이름을 붙여 저장하는 인코더예요. 로그인할 때도 이 이름을 보고 비교해요.
        PasswordEncoder encoder = PasswordEncoderFactories.createDelegatingPasswordEncoder();
        return new InMemoryUserDetailsManager(""")
FIX4B = ('password("{noop}sky123")', 'password(encoder.encode("sky123"))')
FIX4C = ('password("{noop}sea456")', 'password(encoder.encode("sea456"))')
S4_SOLUTION = S4_START.replace(*FIX4A).replace(*FIX4B).replace(*FIX4C)
assert S4_SOLUTION == IMPORTS + config(RULES_BASIC, ENCODED_USERS) + CONTROLLER_MINE + MAIN_STORED + CHECK_BASIC

# ---------------------------------------------------------------- 5. 도전: 401·403에서 원인 찾기
S5_SOLUTION = S4_SOLUTION
S5_START = (S5_SOLUTION.replace(BASIC_NEW, BASIC_OLD.replace('고칠 곳: 누구인지 확인할 방법(로그인 방법)을 아직 정하지 않았어요.',
                                                               '고칠 곳 1: 로그인 방법을 정하는 줄이 빠졌어요.'))
            .replace("""                User.withUsername("bob").password(encoder.encode("sea456")).roles("USER").build());""",
                     """                // 고칠 곳 2: bob은 다른 사람이 BCryptPasswordEncoder로 직접 저장했어요.
                User.withUsername("bob").password(new BCryptPasswordEncoder().encode("sea456")).roles("USER").build());"""))
FIX5A = ("""        // 고칠 곳 1: 로그인 방법을 정하는 줄이 빠졌어요.
        return http.build();""", BASIC_NEW)
FIX5B = ("""                // 고칠 곳 2: bob은 다른 사람이 BCryptPasswordEncoder로 직접 저장했어요.
                User.withUsername("bob").password(new BCryptPasswordEncoder().encode("sea456")).roles("USER").build());""",
         """                User.withUsername("bob").password(encoder.encode("sea456")).roles("USER").build());""")
assert S5_START.replace(*FIX5A).replace(*FIX5B) == S5_SOLUTION

HELLO = '익명 GET /hello → 200 안녕하세요'
GOT = '  (컨트롤러가 /memos 요청을 받았어요)'
ALL = 'alice:장보기, alice:운동, bob:독서'
ALICE = 'alice:장보기, alice:운동'
BOB = 'bob:독서'
ASK = ' [로그인 요청: Basic]'


def line(who, path, result):
    return f'{who} GET {path} → {result}'


def ok(who, body):
    return GOT + '\n' + line(who, '/memos', '200 ' + body)


NO401 = '(본문 없음)' + ASK
STORED_NOOP = 'alice 저장값: {noop}sky123\nbob 저장값: {noop}sea456'
STORED = 'alice 저장값: {bcrypt}$2a$10$(솔트와 해시 53자)\nbob 저장값: {bcrypt}$2a$10$(솔트와 해시 53자)'

C1 = '조심하세요. anyRequest는 맨 마지막 규칙이에요. 그 뒤엔 다른 규칙을 붙일 수 없어요.'
C2 = '조심하세요. 403을 보고 막았으니 됐다고 끝내면 안 돼요. 로그인할 길이 없는 거예요.'
C3 = '조심하세요. 이름을 코드에 적어 걸러 내면 그 사람만 맞아요. bob에게는 남의 메모가 가요.'
C4 = '조심하세요. 방식 이름 없는 해시를 저장하면 맞는 비밀번호도 401이에요.'
C5 = '조심하세요. 401은 비밀번호가 틀렸다는 뜻만은 아니에요. 저장 방식도 의심하세요.'

LESSON = java_lesson(
    key='spring-security-authn', folder='spring_security_authn', pilot='문', revision=1, **SPRING,
    origin='이슈 #27(#10 분할, 2026-12-06 오너 위임 결정) 수업 A로 새로 만든 Spring Security 인증 선택 수업. 옛 초안은 원본이 없어 쓰지 않았어요.',
    after='spring-rest-validation', sequence_rationale=RATIONALE,
    title='인증 · 누구인지 모르면 401',
    audience='스프링 부트 컨트롤러로 요청을 받고 필터를 써 본 자바 학습자. 비밀번호를 해시로 저장하는 까닭을 아는 사람',
    prerequisites=['@RestController·@GetMapping으로 요청을 받고, 필터가 컨트롤러보다 먼저 요청을 받는 것을 봤어요(입력 검증과 오류 응답).',
                   '비밀번호를 원문이 아니라 솔트를 넣은 느린 해시로 저장하는 까닭을 알아요(비밀번호와 서명).',
                   'HTTP 상태 코드와 헤더를 읽을 수 있어요(HTTP 요청과 응답).'],
    objectives=['보안 필터 체인의 규칙으로 경로마다 누구나·인증된 사람만을 나누고, 막힌 요청이 컨트롤러에 닿지 않는 것을 출력으로 확인해요.',
                '로그인 방법(Basic)을 정해 익명 요청은 401, 맞는 비밀번호는 200, 틀린 비밀번호는 401이 되는 것을 비교해요.',
                '로그인한 사람(Principal)으로 응답을 고르고, 비밀번호를 인코더로 바꾼 값으로 저장해 로그인과 대조해요.'],
    scope=['SecurityFilterChain 빈, authorizeHttpRequests의 requestMatchers·permitAll·authenticated·anyRequest, '
           'httpBasic과 401·WWW-Authenticate, 로그인 방법이 없을 때의 403, InMemoryUserDetailsManager와 User, '
           'Principal로 로그인한 사람 이름 읽기, PasswordEncoderFactories의 위임 인코더와 {bcrypt}·{noop} 방식 이름'],
    out_of_scope=['역할·소유자 검사(다음 수업 spring-security-authz)', '세션·CSRF·CORS(수업 spring-security-browser)', 'JWT·OAuth',
                  'DB에 사용자 저장(JPA)', '로그인 화면 만들기', '비밀번호 해시 알고리즘의 내부(비밀번호와 서명 수업)'],
    sources=[
        ('https://docs.spring.io/spring-security/reference/servlet/authorization/authorize-http-requests.html',
         'authorizeHttpRequests의 규칙은 위에서부터 차례로 맞춰 보고, anyRequest는 마지막에 둬요. 규칙에 걸린 요청은 컨트롤러(DispatcherServlet)에 닿기 전에 거절돼요.',
         '공식 참조 문서예요. permitAll과 authenticated로 /hello와 /memos를 나누고, 막힌 요청에서 컨트롤러 줄이 출력되지 않는 것을 spring-boot-security 4.2.0(Spring Security 7.2.0) 실행으로 확인해요.'),
        ('https://docs.spring.io/spring-security/reference/servlet/authentication/passwords/basic.html',
         'HTTP Basic 인증은 인증되지 않은 요청에 401과 WWW-Authenticate 헤더를 돌려줘요.',
         '공식 참조 문서예요. httpBasic이 없으면 익명 요청이 403이고, 있으면 401과 「Basic」 안내가 오는 것을 실행으로 비교해요.'),
        ('https://docs.spring.io/spring-security/reference/features/authentication/password-storage.html',
         'DelegatingPasswordEncoder는 {id}로 저장 방식을 표시하고 기본으로 bcrypt를 써요. {id}가 없는 값은 비교할 인코더를 찾지 못해요.',
         '공식 참조 문서예요. {noop} 저장값, {bcrypt} 저장값, 방식 이름 없는 BCrypt 해시(맞는 비밀번호도 401)를 실행으로 비교해요.'),
        ('https://www.rfc-editor.org/rfc/rfc9110#name-401-unauthorized',
         '401은 대상에 맞는 인증 정보가 없다는 뜻이고 WWW-Authenticate 헤더를 함께 보내야 해요. 403은 요청을 이해했지만 들어주지 않는다는 뜻이에요.',
         'HTTP 표준 문서예요. 익명 401, 틀린 비밀번호 401, 로그인 방법 없음 403을 실제 응답으로 확인해요.'),
    ],
    description='메모 앱에 Spring Security 필터 체인을 더해요. 누구인지 모르는 요청은 401로 돌려보내고, 로그인한 사람에게 그 사람의 메모만 보여 줘요. 비밀번호는 인코더로 바꾼 값만 저장해요.',
    brief=('필터 체인 규칙, 로그인 방법(Basic)과 401, 로그인한 사람(Principal), 비밀번호 인코더를 다뤄요.',
           '익명은 401, alice와 bob은 각자의 메모만 받아요. 저장된 비밀번호는 {bcrypt}로 시작해요.',
           ['막힌 요청은 컨트롤러에 닿지 않아요.', '401은 「누구인지 밝히세요」예요.', '비밀번호는 방식 이름이 붙은 해시로 저장해요.'],
           '모든 스텝을 spring-boot-web과 spring-boot-security 4.2.0 묶음으로 실행해요. 같은 프로그램 안의 검사 코드가 127.0.0.1의 자동 배정 포트로 요청을 보내요. DB는 쓰지 않아요.',
           '서버가 「누구세요?」라고 되물을 때와 「안 돼요」라고 거절할 때는 무엇이 다를까요?'),
    representative=dict(slug='authn-challenge', expected_action='로그인 방법(httpBasic)을 다시 넣고, bob의 비밀번호를 위임 인코더로 저장해요.',
                        acceptance='/hello는 누구나 200, 익명 /memos는 401, alice와 bob은 각자의 메모로 200, 틀린 비밀번호는 401이고 두 저장값이 {bcrypt}로 시작해야 해요.',
                        reset='준비 코드와 입력으로 돌아가요.', narration='모든 /memos 요청이 403인 것을 보고 로그인 방법을 넣은 뒤, bob만 401인 원인을 저장값에서 찾아 고쳐요.'),
    chapters=[
        dict(title='누구인지 모르면 돌려보내요', objectives=['보안 필터 체인이 컨트롤러 앞에서 요청을 막고, 로그인 방법이 있어야 401과 200이 나뉘는 것을 확인해요.'],
             units=[
                 dict(title='필터 체인으로 막기',
                      objectives=['규칙으로 경로를 나누고, 막힌 요청이 컨트롤러에 닿지 않는 것을 봐요.',
                                  '로그인 방법이 없을 때의 403과 있을 때의 401·200을 비교해요.'],
                      premise='메모 앱의 GET /memos는 모든 사람의 메모를 돌려줘요. 아직 아무나 볼 수 있어요. 입력 한 줄이 요청 하나예요. 앞에 「이름:비밀번호」가 붙으면 그 사람의 로그인 정보를 함께 보내요.',
                      steps=[
                          sec(slug='filter-rule', title='메모 목록을 인증된 사람에게만 여세요',
                              objectives=['authorizeHttpRequests 규칙으로 /hello는 누구나, 나머지는 인증된 사람만 통과시키고 막힌 요청이 컨트롤러에 닿지 않는 것을 확인해요.'],
                              intro=['보안 필터 체인(SecurityFilterChain)은 요청이 컨트롤러에 닿기 전에 먼저 검사해요. 그런데 지금 규칙은 모든 요청을 통과시켜요.',
                                     '익명 요청도 모든 사람의 메모를 받아 가요. /hello는 그대로 열어 두고 나머지를 막으세요. 로그인은 다음 스텝에서 다뤄요.'],
                              know='requestMatchers("/hello").permitAll()은 그 경로를 누구에게나 열어요. anyRequest().authenticated()는 나머지 요청을 누구인지 확인된 사람만 통과시켜요. 규칙은 위에서부터 처음 맞는 하나만 적용돼서 anyRequest는 맨 끝에 둬요.',
                              todo=[TODO_RUN_BEFORE + ' 익명 /memos 요청의 상태 코드와 컨트롤러 줄을 확인하세요.',
                                    '`.anyRequest().permitAll()` 앞에 `.requestMatchers("/hello").permitAll()`을 더하세요.',
                                    '`.anyRequest().permitAll()`을 `.anyRequest().authenticated()`로 바꾸세요.',
                                    TODO_RUN_AFTER, TODO_SUBMIT],
                              starter=S1_START, solution=S1_SOLUTION,
                              tests=[('GET /hello\nGET /memos', HELLO + '\n' + line('익명', '/memos', '403 (본문 없음)')),
                                     ('GET /memos\nGET /hello', line('익명', '/memos', '403 (본문 없음)') + '\n' + HELLO),
                                     ('GET /memos/1', '익명 GET /memos/1 → 403 (본문 없음)')],
                              success='/hello는 200, /memos는 컨트롤러 줄 없이 막혀요.',
                              complexity=dict(prior='필터가 컨트롤러보다 먼저 요청을 받는 것을 봤어요.', new='SecurityFilterChain과 authorizeHttpRequests 규칙',
                                              changed='모든 요청 허용을 경로별 규칙으로', evidence='컨트롤러 줄과 200 → 컨트롤러 줄 없는 거절', lines=2),
                              narration=[
                                  ('say', '메모 목록을 인증된 사람에게만 여는 문제예요.', 'text:메모 목록을 인증된 사람에게만 여세요'),
                                  ('run',),
                                  ('say', '익명인데도 컨트롤러가 요청을 받고 모든 메모를 줬어요.', 'output'),
                                  ('say', '규칙이 모든 요청을 통과시키거든요.', 'code:.anyRequest().permitAll());'),
                                  ('patch', *FIX1, '/hello만 열고 나머지는 인증된 사람만 통과시켜요.'),
                                  ('run',),
                                  ('say', '/memos는 막혔어요. 컨트롤러 줄도 없죠.', 'output'),
                                  ('say', '필터가 컨트롤러 앞에서 돌려보낸 거예요. /hello는 그대로 200이고요.', 'output'),
                                  ('say', '그런데 상태 코드가 403이에요. 이건 다음 스텝에서 봐요.', 'output'),
                                  ('say', C1, 'code:.anyRequest().authenticated());'),
                                  ('submit',)],
                              review={C1: 'anyRequest 뒤에 규칙을 더 붙이는 실수예요. 기록된 오답(anyRequest 뒤에 /hello 규칙)이 앱 시작부터 실패해 거절되는 것을 실행으로 확인해요.'},
                              accepts=[([('.requestMatchers("/hello").permitAll()', '.requestMatchers(HttpMethod.GET, "/hello").permitAll()'),
                                         ('import org.springframework.context.annotation.Configuration;\n',
                                          'import org.springframework.context.annotation.Configuration;\nimport org.springframework.http.HttpMethod;\n')],
                                        'GET 메서드만 골라 열어도 이 입력에서는 같은 결과예요.')],
                              rejects=[([('                // /hello는 누구나 볼 수 있어요.\n                .requestMatchers("/hello").permitAll()\n', '')],
                                        'anyRequest().authenticated()만 두면 /hello까지 막혀요.'),
                                       ([('                .requestMatchers("/hello").permitAll()\n                // 나머지 요청은 누구인지 확인된(인증된) 사람만 통과해요.\n                .anyRequest().authenticated());',
                                          '                .anyRequest().authenticated()\n                .requestMatchers("/hello").permitAll());')],
                                        'anyRequest 뒤에 규칙을 붙이면 앱이 시작하지 못해요.')]),
                          sec(slug='basic-401', title='로그인 방법을 정해 401과 200을 나누세요', start=START_PREV,
                              objectives=['로그인 방법이 없으면 익명도 403이 되는 것을 보고, httpBasic을 더해 익명 401·맞는 비밀번호 200·틀린 비밀번호 401을 확인해요.'],
                              intro=['앞 스텝에서 /memos를 막았어요. 그런데 익명 요청이 403이에요. alice가 맞는 비밀번호를 보내도 403이고요.',
                                     '서버에 「누구인지 확인할 방법」이 없어서 그래요. 요청에 실린 이름과 비밀번호를 읽는 로그인 방법을 정하세요.'],
                              know='401 Unauthorized는 「누구인지 밝히세요」예요. WWW-Authenticate 헤더로 어떤 방식으로 밝힐지 알려요. 403 Forbidden은 「요청은 알겠지만 들어줄 수 없어요」예요. httpBasic()은 Authorization 헤더의 「이름:비밀번호」(Basic 방식)로 누구인지 확인해요.',
                              todo=[TODO_RUN_BEFORE + ' 익명 요청과 alice 요청의 상태 코드를 확인하세요.',
                                    '`return http.build();` 앞에 `http.httpBasic(Customizer.withDefaults());`를 더하세요.',
                                    TODO_RUN_AFTER + ' 401 줄의 로그인 요청 안내를 확인하세요.', TODO_SUBMIT],
                              starter=S2_START, solution=S2_SOLUTION,
                              tests=[('GET /memos\nalice:sky123 GET /memos\nalice:wrong GET /memos',
                                      line('익명', '/memos', '401 ' + NO401) + '\n' + ok('alice', ALL) + '\n' + line('alice', '/memos', '401 ' + NO401)),
                                     ('bob:sea456 GET /memos\nbob:sky123 GET /memos\nGET /hello',
                                      ok('bob', ALL) + '\n' + line('bob', '/memos', '401 ' + NO401) + '\n' + HELLO),
                                     ('carol:sky123 GET /memos', line('carol', '/memos', '401 ' + NO401))],
                              success='익명과 틀린 비밀번호는 401, 맞는 비밀번호는 200이에요.',
                              complexity=dict(prior='필터 체인 규칙으로 요청을 막아 봤어요.', new='httpBasic 로그인 방법과 401·WWW-Authenticate',
                                              changed='로그인 방법 한 줄 더하기', evidence='모두 403 → 익명·틀린 비밀번호 401과 맞는 비밀번호 200', lines=1),
                              narration=[
                                  ('say', '로그인 방법을 정해 401과 200을 나누는 문제예요.', 'text:로그인 방법을 정해 401과 200을 나누세요'),
                                  ('run',),
                                  ('say', '익명도 403, 맞는 비밀번호를 보낸 alice도 403이에요.', 'output'),
                                  ('say', C2, 'text:서버에 「누구인지 확인할 방법」이 없어서 그래요.'),
                                  ('patch', *FIX2, 'Basic 방식으로 이름과 비밀번호를 읽게 해요.'),
                                  ('run',),
                                  ('say', '익명은 401이에요. 로그인 요청 안내가 Basic이죠.', 'output'),
                                  ('say', 'alice는 컨트롤러까지 가서 200을 받았어요.', 'output'),
                                  ('say', '틀린 비밀번호는 다시 401이에요. 확인에 실패했으니까요.', 'output'),
                                  ('submit',)],
                              review={C2: '403을 보고 보호가 끝났다고 여기는 실수예요. 기록된 오답(로그인 방법 대신 formLogin)이 익명 요청을 302로 돌려 거절되는 것과, 시작 코드의 맞는 비밀번호 403을 실행으로 확인해요.'},
                              accepts=[([('        http.httpBasic(Customizer.withDefaults());\n', '        http.httpBasic(basic -> {});\n')],
                                        '빈 설정 람다를 넘겨도 기본 Basic 방식이에요.')],
                              rejects=[([('        http.httpBasic(Customizer.withDefaults());\n', '        http.formLogin(Customizer.withDefaults());\n')],
                                        '로그인 폼은 익명 요청을 로그인 화면으로 보내요(302). Basic 헤더도 읽지 않아요.')]),
                      ]),
             ]),
        dict(title='누구인지 알면 그 사람에게 맞게', objectives=['로그인한 사람의 이름으로 응답을 고르고, 비밀번호를 인코더로 바꾼 값으로 저장해 대조해요.'],
             units=[
                 dict(title='로그인한 사람과 저장된 비밀번호',
                      objectives=['Principal로 지금 요청을 보낸 사람을 읽어 그 사람의 메모만 돌려줘요.',
                                  '위임 인코더로 저장한 {bcrypt} 값과 로그인을 대조하고, 방식 이름이 없는 해시가 왜 실패하는지 확인해요.'],
                      premise='이제 익명은 401, 로그인한 사람은 200을 받아요. 이 단원에서는 로그인한 사람이 누구인지 쓰고, 그 사람의 비밀번호를 어떻게 저장했는지 봐요.',
                      steps=[
                          sec(slug='principal-memos', title='로그인한 사람의 메모만 돌려주세요',
                              objectives=['컨트롤러 매개변수 Principal로 로그인한 사람의 이름을 읽고, 그 사람의 메모만 돌려줘요.'],
                              intro=['alice로 로그인해도, bob으로 로그인해도 모든 사람의 메모가 와요.',
                                     '보안 필터는 누가 보냈는지 이미 확인했어요. 컨트롤러가 그 사람을 받아 메모를 골라야 해요.'],
                              know='컨트롤러 메서드에 Principal 매개변수를 두면 스프링이 지금 로그인한 사람을 넣어 줘요. getName()은 로그인한 이름이에요. 인증된 요청만 이 경로에 오니 principal은 null이 아니에요.',
                              todo=[TODO_RUN_BEFORE + ' alice와 bob이 받은 메모를 비교하세요.',
                                    '`memos()` 메서드에 `Principal principal` 매개변수를 더하세요.',
                                    '`memo.owner()`가 `principal.getName()`과 같을 때만 목록에 담으세요.',
                                    TODO_RUN_AFTER, TODO_SUBMIT],
                              starter=S3_START, solution=S3_SOLUTION,
                              tests=[('alice:sky123 GET /memos\nbob:sea456 GET /memos', ok('alice', ALICE) + '\n' + ok('bob', BOB)),
                                     ('bob:sea456 GET /memos\nGET /memos', ok('bob', BOB) + '\n' + line('익명', '/memos', '401 ' + NO401)),
                                     ('alice:sky123 GET /memos', ok('alice', ALICE))],
                              success='alice는 alice의 메모만, bob은 bob의 메모만 받아요.',
                              complexity=dict(prior='httpBasic으로 로그인한 요청이 200을 받는 것을 봤어요.', new='Principal로 로그인한 사람 읽기',
                                              changed='목록에 담을 메모를 로그인한 사람으로 거르기', evidence='모두 같은 목록 → 사람마다 다른 목록', lines=3),
                              narration=[
                                  ('say', '로그인한 사람의 메모만 돌려주는 문제예요.', 'text:로그인한 사람의 메모만 돌려주세요'),
                                  ('run',),
                                  ('say', 'alice도 bob도 세 메모를 다 받았어요.', 'output'),
                                  ('say', '컨트롤러가 누가 보냈는지 모르거든요.', 'code:String memos() {'),
                                  ('patch', *FIX3A, 'Principal로 로그인한 사람을 받아요.'),
                                  ('patch', *FIX3B, '메모 주인이 그 사람일 때만 담아요.'),
                                  ('run',),
                                  ('say', '이제 alice는 두 개, bob은 한 개예요.', 'output'),
                                  ('say', C3, 'code:memo.owner().equals(principal.getName())'),
                                  ('submit',)],
                              review={C3: '로그인한 사람 대신 이름을 코드에 적는 실수예요. 기록된 오답("alice" 고정)이 bob의 요청에 alice의 메모를 돌려줘 거절되는 것을 실행으로 확인해요.'},
                              accepts=[([('    String memos(Principal principal) {', '    String memos(Authentication principal) {'),
                                         ('import org.springframework.security.core.userdetails.User;\n',
                                          'import org.springframework.security.core.Authentication;\nimport org.springframework.security.core.userdetails.User;\n')],
                                        'Authentication도 Principal이에요. getName()이 같은 이름을 돌려줘요.')],
                              rejects=[([('            if (memo.owner().equals(principal.getName())) {', '            if (memo.owner().equals("alice")) {')],
                                        '이름을 코드에 적으면 bob에게도 alice의 메모가 가요.')]),
                          sec(slug='password-encoder', title='비밀번호를 인코더로 바꿔 저장하세요',
                              objectives=['위임 인코더(PasswordEncoderFactories)로 비밀번호를 {bcrypt} 해시로 저장하고, 맞는 비밀번호는 200·틀린 비밀번호는 401인 것을 확인해요.'],
                              intro=['실행하면 먼저 저장된 비밀번호 값을 출력해요. 지금은 {noop}sky123처럼 원문이 그대로 보여요.',
                                     '저장소가 새면 비밀번호도 그대로 새요. 인코더로 바꾼 값만 저장하세요. 로그인은 그대로 돼야 해요.'],
                              know='PasswordEncoderFactories.createDelegatingPasswordEncoder()는 위임 인코더를 만들어요. encode는 앞에 방식 이름 {bcrypt}를 붙인 BCrypt 해시를 돌려줘요. 로그인할 때는 저장값의 방식 이름을 보고 같은 방식으로 비교해요. {noop}은 「바꾸지 않음」이라는 방식 이름이에요.',
                              todo=[TODO_RUN_BEFORE + ' 저장값 두 줄을 확인하세요.',
                                    '`users()` 첫 줄에 `PasswordEncoder encoder = PasswordEncoderFactories.createDelegatingPasswordEncoder();`를 더하세요.',
                                    '`"{noop}sky123"`을 `encoder.encode("sky123")`로, `"{noop}sea456"`을 `encoder.encode("sea456")`로 바꾸세요.',
                                    TODO_RUN_AFTER + ' 저장값과 로그인 결과를 확인하세요.', TODO_SUBMIT],
                              starter=S4_START, solution=S4_SOLUTION,
                              tests=[('alice:sky123 GET /memos\nalice:sky124 GET /memos',
                                      STORED + '\n' + ok('alice', ALICE) + '\n' + line('alice', '/memos', '401 ' + NO401)),
                                     ('bob:sea456 GET /memos\nbob:{noop}sea456 GET /memos', STORED + '\n' + ok('bob', BOB) + '\n' + line('bob', '/memos', '401 ' + NO401)),
                                     ('GET /hello', STORED + '\n' + HELLO)],
                              success='두 저장값이 {bcrypt}로 시작하고, 맞는 비밀번호는 200·틀린 비밀번호는 401이에요.',
                              complexity=dict(prior='비밀번호를 솔트를 넣은 해시로 저장하는 까닭을 알아요. Basic 로그인을 해 봤어요.', new='위임 인코더와 {bcrypt} 저장값',
                                              changed='원문 저장을 인코더 저장으로', evidence='{noop} 원문 저장값 → {bcrypt} 해시 저장값과 같은 로그인 결과', lines=3),
                              narration=[
                                  ('say', '비밀번호를 인코더로 바꿔 저장하는 문제예요.', 'text:비밀번호를 인코더로 바꿔 저장하세요'),
                                  ('run',),
                                  ('say', '저장값에 sky123이 그대로 보여요. 로그인은 되고요.', 'output'),
                                  ('say', '{noop}은 바꾸지 않고 저장했다는 표시예요.', 'code:password("{noop}sky123")'),
                                  ('patch', *FIX4A, '위임 인코더를 만들어요.'),
                                  ('patch', *FIX4B, 'alice의 비밀번호를 인코더로 바꿔 저장해요.'),
                                  ('patch', *FIX4C, 'bob도 같게요.'),
                                  ('run',),
                                  ('say', '저장값이 {bcrypt}로 시작하는 해시가 됐어요. 원문은 없죠.', 'output'),
                                  ('say', '그래도 맞는 비밀번호는 200, 틀리면 401이에요.', 'output'),
                                  ('say', C4, 'text:로그인할 때는 저장값의 방식 이름을 보고 같은 방식으로 비교해요.'),
                                  ('submit',)],
                              review={C4: 'BCryptPasswordEncoder로 만든 해시를 방식 이름 없이 저장하는 실수예요. 기록된 오답이 저장값 $2a$10$… 와 맞는 비밀번호의 401로 거절되는 것을 실행으로 확인해요.'},
                              accepts=[([('password(encoder.encode("sky123"))', 'password("{bcrypt}" + new BCryptPasswordEncoder().encode("sky123"))'),
                                         ('password(encoder.encode("sea456"))', 'password("{bcrypt}" + new BCryptPasswordEncoder().encode("sea456"))')],
                                        'BCrypt 해시 앞에 {bcrypt}를 직접 붙여도 위임 인코더가 같은 방식으로 비교해요.')],
                              rejects=[([('password(encoder.encode("sky123"))', 'password(new BCryptPasswordEncoder().encode("sky123"))'),
                                         ('password(encoder.encode("sea456"))', 'password(new BCryptPasswordEncoder().encode("sea456"))')],
                                        '방식 이름이 없는 해시는 비교할 인코더를 찾지 못해 맞는 비밀번호도 401이에요.')]),
                          sec(slug='authn-challenge', title='모두 403인 앱을 고쳐 각자 로그인하게 하세요',
                              objectives=['403과 401의 차이, 저장값의 방식 이름을 단서로 빠진 로그인 방법과 잘못 저장한 비밀번호를 찾아 고쳐요.'],
                              intro=['새 동료가 설정을 정리하다 두 군데를 망가뜨렸어요. 지금은 모든 /memos 요청이 403이에요.',
                                     '/hello는 누구나 200, 익명 /memos는 401, alice와 bob은 각자의 메모로 200이어야 해요. 저장값은 모두 {bcrypt}로 시작해야 하고요.'],
                              know='고칠 곳은 두 군데예요. 앞의 스텝에서 본 403과 401, 저장값의 방식 이름을 단서로 써요.',
                              todo=[TODO_RUN_BEFORE + ' 상태 코드와 저장값을 확인하세요.',
                                    '로그인 방법을 정하는 줄을 다시 넣으세요.',
                                    'bob의 비밀번호를 `encoder.encode("sea456")`로 저장하세요.',
                                    TODO_RUN_AFTER, TODO_SUBMIT],
                              starter=S5_START, solution=S5_SOLUTION,
                              tests=[('GET /hello\nGET /memos\nalice:sky123 GET /memos\nbob:sea456 GET /memos',
                                      STORED + '\n' + HELLO + '\n' + line('익명', '/memos', '401 ' + NO401) + '\n' + ok('alice', ALICE) + '\n' + ok('bob', BOB)),
                                     ('bob:sky123 GET /memos\nbob:sea456 GET /memos', STORED + '\n' + line('bob', '/memos', '401 ' + NO401) + '\n' + ok('bob', BOB)),
                                     ('alice:sea456 GET /memos', STORED + '\n' + line('alice', '/memos', '401 ' + NO401))],
                              success='익명 401, alice와 bob은 각자의 메모로 200이고, 두 저장값이 {bcrypt}로 시작해요.',
                              complexity=dict(prior='규칙·로그인 방법·Principal·위임 인코더를 하나씩 써 봤어요.', new='403·401과 저장값으로 원인 찾기',
                                              changed='로그인 방법 줄과 bob의 저장 방식', evidence='모두 403 → bob만 401 → 모두 알맞은 결과', lines=2),
                              narration=[
                                  ('say', '모두 403인 앱을 고쳐 각자 로그인하게 하는 도전이에요.', 'text:모두 403인 앱을 고쳐 각자 로그인하게 하세요'),
                                  ('run',),
                                  ('say', '익명도 alice도 bob도 403이에요. 401이 하나도 없죠.', 'output'),
                                  ('say', '로그인 방법이 없을 때 본 모습이에요.', 'code:// 고칠 곳 1: 로그인 방법을 정하는 줄이 빠졌어요.'),
                                  ('patch', *FIX5A, '로그인 방법을 다시 넣어요.'),
                                  ('run',),
                                  ('say', '익명은 401, alice는 200이에요. 그런데 bob은 맞는 비밀번호로도 401이에요.', 'output'),
                                  ('say', 'bob의 저장값엔 {bcrypt}가 없어요. 방식 이름이 빠졌죠.', 'output'),
                                  ('patch', *FIX5B, 'bob도 위임 인코더로 저장해요.'),
                                  ('run',),
                                  ('say', '두 저장값이 {bcrypt}로 시작하고, bob도 자기 메모를 받았어요.', 'output'),
                                  ('say', C5, 'output'),
                                  ('submit',)],
                              review={C5: '401을 보고 비밀번호만 의심하는 실수예요. 기록된 오답(로그인 방법만 고침)이 bob의 맞는 비밀번호 401로 거절되는 것을 실행으로 확인해요.'},
                              accepts=[([('        http.httpBasic(Customizer.withDefaults());\n        return http.build();',
                                          '        return http.httpBasic(Customizer.withDefaults()).build();')],
                                        '설정을 이어 쓰고 바로 build해도 같은 필터 체인이에요.')],
                              rejects=[([('                User.withUsername("bob").password(encoder.encode("sea456")).roles("USER").build());',
                                          '                User.withUsername("bob").password(new BCryptPasswordEncoder().encode("sea456")).roles("USER").build());')],
                                        '로그인 방법만 고치면 bob은 맞는 비밀번호로도 401이에요.'),
                                       ([('        http.httpBasic(Customizer.withDefaults());\n', '')],
                                        '저장 방식만 고치면 모든 /memos 요청이 여전히 403이에요.')]),
                      ]),
             ]),
    ],
)
LESSON.update(
    release={'at': '2026-12-07T15:00:00Z', 'summary': 'Spring Security 인증·인가·브라우저 보안 수업 세 개를 추가했어요.',
             'reason': '이슈 #27(#10 분할)로 Spring Security의 인증(401), 인가와 소유자 검사(403), 세션·CSRF·CORS를 다루는 선택 수업 세 개를 만들었어요.',
             'details': ['「인증 · 누구인지 모르면 401」은 필터 체인 규칙, Basic 로그인과 401, 로그인한 사람, 비밀번호 인코더를 5단계로 다뤄요.',
                         '「인가 · 누구인지 알아도 남의 글은 403」은 역할 검사, 규칙 순서, 소유자 검사, 401과 403의 구별을 5단계로 다뤄요.',
                         '「세션·CSRF·CORS · 브라우저가 대신 보내는 것들」은 세션 쿠키, CSRF 토큰, GET으로 바꾸지 않기, CORS 출처와 사전 요청을 6단계로 다뤄요.',
                         '모든 단계를 spring-boot-web과 spring-boot-security 4.2.0 묶음으로 실행하고, 실제 HTTP 상태 코드와 그 뒤의 데이터(메모 목록·제목)로 채점해요. Spring 묶음을 지원하는 플레이어(v0.1.0-build.203 이상)가 필요해요.',
                         '기존 수업의 순서·문제·학습 기록은 그대로예요. 새 수업은 Spring Boot 입력 검증 수업 다음에 연결해요.']},
    openings=['이 수업에서는 메모 앱에 Spring Security를 더해 누구인지 모르는 요청을 돌려보내요.',
              '필터 체인 규칙으로 막는 것부터 시작해요. 그다음 로그인 방법과 401, 로그인한 사람, 비밀번호 저장을 하나씩 확인해요.'],
    sequence_prerequisites=['spring-rest-validation', 'password-and-signatures', 'network-http'],
    challenge_reason='로그인 방법과 저장 방식을 함께 고치는 마지막 문제를 실제 HTTP 상태 코드(401·403·200), 사람마다 다른 메모 목록, 저장값의 방식 이름으로 채점해요.')
