"""U2 인가(이슈 #27 수업 B): 역할 검사 → 규칙 순서 → 소유자 검사 → 401과 403 구별 → 도전(주인이나 관리자만 지우기).

모든 스텝이 `spring-boot-web` + `spring-boot-security` 묶음(`java_libraries`, 컴파일 실행)으로 채점해요. 같은 JVM의 검사 코드가
앱의 자동 배정 포트로 실제 HTTP 요청(GET·PUT·DELETE)을 보내요. 상태 코드만이 아니라 그 뒤에 다시 읽은 메모(제목·남은 목록)로
데이터가 실제로 바뀌었는지 함께 판정해요. 요청은 매번 Basic 헤더로 비밀번호를 보내는 프로그램이라 CSRF 보호는 꺼 두었어요
(쿠키로 로그인하는 브라우저의 CSRF는 수업 C). DB는 없어요.
"""
from common import START_PREV, TODO_RUN_BEFORE, TODO_RUN_AFTER, TODO_SUBMIT, java_lesson
from spring_security_common import BASIC_IMPORTS, CHECK_BASIC, MAIN, RATIONALE, SPRING, default_error, sec

IMPORTS = 'package app;\n\n' + BASIC_IMPORTS + """import java.security.Principal;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.TreeMap;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.http.HttpMethod;
import org.springframework.security.access.AccessDeniedException;
import org.springframework.security.config.Customizer;
import org.springframework.security.config.annotation.web.builders.HttpSecurity;
import org.springframework.security.core.Authentication;
import org.springframework.security.core.userdetails.User;
import org.springframework.security.core.userdetails.UserDetailsService;
import org.springframework.security.crypto.factory.PasswordEncoderFactories;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.security.provisioning.InMemoryUserDetailsManager;
import org.springframework.security.web.SecurityFilterChain;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RestController;
"""

USERS = """
    // 이 앱의 사용자 세 명이에요. 비밀번호는 위임 인코더로 바꾼 값({bcrypt}…)만 저장해요.
    @Bean
    UserDetailsService users() {
        PasswordEncoder encoder = PasswordEncoderFactories.createDelegatingPasswordEncoder();
        return new InMemoryUserDetailsManager(
                User.withUsername("alice").password(encoder.encode("sky123")).roles("USER").build(),
                User.withUsername("bob").password(encoder.encode("sea456")).roles("USER").build(),
                // admin은 USER와 ADMIN 두 역할을 가져요. roles("ADMIN")은 권한 이름 ROLE_ADMIN으로 저장돼요.
                User.withUsername("admin").password(encoder.encode("root789")).roles("USER", "ADMIN").build());
    }
"""
TAIL = """)
            // 요청의 Authorization 헤더에 실린 「이름:비밀번호」(Basic 방식)로 누구인지 확인해요.
            .httpBasic(Customizer.withDefaults())
            // 이 수업의 요청은 브라우저가 아니라 매번 비밀번호를 실어 보내는 프로그램이 보내요.
            // 그래서 CSRF 보호를 꺼 두었어요. 쿠키로 로그인하는 브라우저 앱에서는 끄면 안 돼요(다음 수업).
            .csrf(csrf -> csrf.disable());
        return http.build();
    }
"""


def config(rules):
    return """
// 보안 설정이에요. 요청이 컨트롤러에 닿기 전에 필터 체인의 규칙으로 먼저 검사해요.
@Configuration
class SecurityConfig {
    @Bean
    SecurityFilterChain rules(HttpSecurity http) throws Exception {
        http.authorizeHttpRequests(requests -> requests
""" + rules + TAIL + USERS + '}\n'


AUTH_ONLY = """                // 고칠 곳: 로그인만 하면 누구나 /admin 아래 경로까지 들어가요.
                .anyRequest().authenticated()"""
ADMIN_RULE = """                // /admin 아래 경로는 ADMIN 역할이 있는 사람만 통과해요.
                .requestMatchers("/admin/**").hasRole("ADMIN")"""
REST = """
                // 나머지 요청은 로그인한 사람이면 통과해요.
                .anyRequest().authenticated()"""
ROLE_RULES = ADMIN_RULE + REST

ADMIN_CONTROLLER = """
@RestController
class AdminController {
    // 관리 화면용 전체 메모 목록이에요.
    @GetMapping("/admin/memos")
    String all() {
        return "1 alice:장보기, 2 alice:운동, 3 bob:독서";
    }

    // 서버가 살아 있는지 보는 상태 확인 경로예요.
    @GetMapping("/admin/health")
    String health() {
        return "정상";
    }

    // 로그인한 사람이 자기 이름을 확인하는 경로예요.
    @GetMapping("/me")
    String me(Principal principal) {
        return principal.getName();
    }
}
"""

# ---------------------------------------------------------------- 1. 역할 검사
S1_START = IMPORTS + config(AUTH_ONLY) + ADMIN_CONTROLLER + MAIN + CHECK_BASIC
FIX1 = (AUTH_ONLY, ROLE_RULES)
S1_SOLUTION = S1_START.replace(*FIX1)

# ---------------------------------------------------------------- 2. 규칙 순서
HEALTH_AFTER = """                // 고칠 곳: 상태 확인은 로그인한 사람 누구나 보게 하려고 이 규칙을 더했어요.
                .requestMatchers("/admin/health").authenticated()"""
HEALTH_FIRST = """                // 상태 확인은 로그인한 사람 누구나 봐요. 더 좁은 경로라서 /admin/** 규칙보다 위에 둬요.
                .requestMatchers("/admin/health").authenticated()"""
S2_START = S1_SOLUTION.replace(ROLE_RULES, ADMIN_RULE + '\n' + HEALTH_AFTER + REST)
FIX2 = (ADMIN_RULE + '\n' + HEALTH_AFTER, HEALTH_FIRST + '\n' + ADMIN_RULE)
S2_SOLUTION = S2_START.replace(*FIX2)

# ---------------------------------------------------------------- 3. 소유자 검사
MEMO_CONTROLLER_HEAD = """
// 메모 하나예요. owner는 쓴 사람이고, title은 바꿀 수 있어요.
class Memo {
    final String owner;
    String title;

    Memo(String owner, String title) {
        this.owner = owner;
        this.title = title;
    }
}

@RestController
class MemoController {
    // DB 대신 메모리에 둔 메모예요. 1·2번은 alice, 3번은 bob이 썼어요.
    private final Map<Integer, Memo> memos = new TreeMap<>(Map.of(
            1, new Memo("alice", "장보기"), 2, new Memo("alice", "운동"), 3, new Memo("bob", "독서")));

    // 메모 하나를 읽어요.
    @GetMapping("/memos/{id}")
    String read(@PathVariable int id) {
        Memo memo = memos.get(id);
        return memo.owner + ":" + memo.title;
    }

    // 관리 화면용 전체 메모 목록이에요.
    @GetMapping("/admin/memos")
    String all() {
        List<String> lines = new ArrayList<>();
        for (var entry : memos.entrySet()) {
            lines.add(entry.getKey() + " " + entry.getValue().owner + ":" + entry.getValue().title);
        }
        return String.join(", ", lines);
    }
"""
EDIT_OPEN = """
    // 메모 제목을 바꿔요. 요청 본문의 글자가 새 제목이에요. 요청이 컨트롤러까지 왔는지 보이도록 한 줄을 먼저 출력해요.
    // 고칠 곳: 로그인만 했으면 누구의 메모든 바꿔요.
    @PutMapping("/memos/{id}")
    String edit(@PathVariable int id, @RequestBody String title, Principal principal) {
        System.out.println("  (컨트롤러가 PUT 요청을 받았어요)");
        Memo memo = memos.get(id);
        memo.title = title;
        return "바꿨어요: " + memo.owner + ":" + memo.title;
    }
"""
OWNER_OLD = """    // 고칠 곳: 로그인만 했으면 누구의 메모든 바꿔요.
    @PutMapping("/memos/{id}")
    String edit(@PathVariable int id, @RequestBody String title, Principal principal) {
        System.out.println("  (컨트롤러가 PUT 요청을 받았어요)");
        Memo memo = memos.get(id);
        memo.title = title;"""
OWNER_NEW = """    @PutMapping("/memos/{id}")
    String edit(@PathVariable int id, @RequestBody String title, Principal principal) {
        System.out.println("  (컨트롤러가 PUT 요청을 받았어요)");
        Memo memo = memos.get(id);
        // 메모 주인이 아니면 바꾸기 전에 거절해요. 보안 필터가 이 예외를 403 응답으로 바꿔요.
        if (!memo.owner.equals(principal.getName())) {
            throw new AccessDeniedException("남의 메모예요");
        }
        memo.title = title;"""
EDIT_OWNER = EDIT_OPEN.replace(OWNER_OLD, OWNER_NEW)
S3_START = IMPORTS + config(ROLE_RULES) + MEMO_CONTROLLER_HEAD + EDIT_OPEN + '}\n' + MAIN + CHECK_BASIC
FIX3 = (OWNER_OLD, OWNER_NEW)
S3_SOLUTION = S3_START.replace(*FIX3)

# ---------------------------------------------------------------- 4. 401과 403 구별
OPEN_ALL = """                // 고칠 곳: 메모 읽기를 누구나 하게 하려고 /memos 아래를 모두 열었어요.
                .requestMatchers("/memos/**").permitAll()"""
OPEN_GET = """                // 메모 읽기(GET)는 누구나 해요. 바꾸는 요청은 아래 규칙대로 로그인해야 해요.
                .requestMatchers(HttpMethod.GET, "/memos/**").permitAll()"""
GUARD_OLD = """        // 고칠 곳 2: 익명 요청이 500으로 끝나서, 로그인한 사람일 때만 주인을 비교하게 했어요.
        if (principal != null && !memo.owner.equals(principal.getName())) {"""
GUARD_NEW = """        // 메모 주인이 아니면 바꾸기 전에 거절해요. 보안 필터가 이 예외를 403 응답으로 바꿔요.
        if (!memo.owner.equals(principal.getName())) {"""
S4_SOLUTION = IMPORTS + config(ADMIN_RULE + '\n' + OPEN_GET + REST) + MEMO_CONTROLLER_HEAD + EDIT_OWNER + '}\n' + MAIN + CHECK_BASIC
OPEN_ALL1 = OPEN_ALL.replace('고칠 곳:', '고칠 곳 1:')
S4_START = S4_SOLUTION.replace(OPEN_GET, OPEN_ALL1).replace(GUARD_NEW, GUARD_OLD)
FIX4 = (OPEN_ALL1, OPEN_GET)
FIX4B = (GUARD_OLD, GUARD_NEW)
assert S4_START.replace(*FIX4).replace(*FIX4B) == S4_SOLUTION

# ---------------------------------------------------------------- 5. 도전: 주인이나 관리자만 지우기
DELETE_OPEN = """
    // 메모를 지워요. 주인이나 관리자만 지울 수 있어야 해요.
    @DeleteMapping("/memos/{id}")
    String delete(@PathVariable int id, Authentication authentication) {
        Memo memo = memos.get(id);
        // 고칠 곳 2: 요청한 사람에게 관리자 권한이 있는지 봐요.
        boolean admin = authentication.getAuthorities().stream().anyMatch(a -> a.getAuthority().equals("ADMIN"));
        // 고칠 곳 1: 지우기 전에 아무것도 확인하지 않아요.
        memos.remove(id);
        return "지웠어요: " + id;
    }
"""
FIX5A = ("""        // 고칠 곳 1: 지우기 전에 아무것도 확인하지 않아요.
        memos.remove(id);""", """        // 주인도 관리자도 아니면 지우기 전에 거절해요(403).
        if (!memo.owner.equals(authentication.getName()) && !admin) throw new AccessDeniedException("주인이나 관리자만 지워요");
        memos.remove(id);""")
FIX5B = ("""        // 고칠 곳 2: 요청한 사람에게 관리자 권한이 있는지 봐요.
        boolean admin = authentication.getAuthorities().stream().anyMatch(a -> a.getAuthority().equals("ADMIN"));""",
         """        // 요청한 사람에게 관리자 권한이 있는지 봐요. roles("ADMIN")은 ROLE_ADMIN으로 저장돼요.
        boolean admin = authentication.getAuthorities().stream().anyMatch(a -> a.getAuthority().equals("ROLE_ADMIN"));""")
S5_START = IMPORTS + config(ADMIN_RULE + '\n' + OPEN_GET + REST) + MEMO_CONTROLLER_HEAD + EDIT_OWNER + DELETE_OPEN + '}\n' + MAIN + CHECK_BASIC
S5_SOLUTION = S5_START.replace(*FIX5A).replace(*FIX5B)
assert S4_SOLUTION in S4_SOLUTION and S5_START.replace(DELETE_OPEN, '') == S4_SOLUTION

ASK = ' [로그인 요청: Basic]'
NO401 = '401 (본문 없음)' + ASK


def req(who, method, path, result):
    return f'{who} {method} {path} → {result}'


def deny(who, method, path):
    return req(who, method, path, '403 ' + default_error(403, 'Forbidden', path))


GOT = '  (컨트롤러가 PUT 요청을 받았어요)'


def put(who, path, result):
    """A PUT that reached the controller: the controller line comes first."""
    return GOT + '\n' + (deny(who, 'PUT', path) if result == 403 else req(who, 'PUT', path, result))


ALL3 = '1 alice:장보기, 2 alice:운동, 3 bob:독서'

C1 = '조심하세요. hasAuthority("ADMIN")은 ROLE_ 없는 이름을 찾아요. admin도 403이 돼요.'
C2 = '조심하세요. 규칙은 처음 맞는 하나만 봐요. 좁은 경로를 넓은 경로보다 위에 두세요.'
C3 = '조심하세요. 바꾼 다음에 검사하면 403이 나가도 제목은 이미 바뀌었어요.'
C4 = '조심하세요. 익명 거절은 필터 규칙으로 해요. 컨트롤러까지 오면 늦을 수 있어요.'
C5 = '조심하세요. 인증만 확인하고 주인 검사를 빼면, 로그인한 누구나 남의 메모를 지워요.'

LESSON = java_lesson(
    key='spring-security-authz', folder='spring_security_authz', pilot='권', revision=1, **SPRING,
    origin='이슈 #27(#10 분할, 2026-12-06 오너 위임 결정) 수업 B로 새로 만든 Spring Security 인가·소유자 검사 선택 수업. 옛 초안은 원본이 없어 쓰지 않았어요.',
    after='spring-security-authn', sequence_rationale=RATIONALE,
    title='인가 · 누구인지 알아도 남의 글은 403',
    audience='Spring Security로 401과 Basic 로그인, Principal을 써 본 자바 학습자',
    prerequisites=['보안 필터 체인 규칙(permitAll·authenticated)과 Basic 로그인으로 익명 401, 로그인 200을 나눠 봤어요(인증 · 누구인지 모르면 401).',
                   'Principal로 로그인한 사람의 이름을 읽어 봤어요(인증 · 누구인지 모르면 401).'],
    objectives=['역할(hasRole)로 경로를 나누고, 규칙이 위에서부터 처음 맞는 하나만 적용되는 것을 확인해요.',
                '메모 주인을 로그인한 사람과 비교해 남의 메모를 바꾸는 요청을 403으로 거절하고, 다시 읽은 메모로 데이터가 그대로인지 확인해요.',
                '누구인지 모르는 요청은 필터에서 401, 누구인지 알지만 권한이 없는 요청은 403이 되게 규칙과 검사 위치를 나눠요.'],
    scope=['hasRole과 roles()의 ROLE_ 접두사, hasAuthority와의 차이, requestMatchers 규칙 순서(처음 맞는 규칙), HttpMethod로 메서드별 규칙, '
           '컨트롤러의 소유자 검사와 AccessDeniedException(403), 익명 요청의 401과 인증된 요청의 403, Authentication.getAuthorities'],
    out_of_scope=['세션·CSRF·CORS(다음 수업 spring-security-browser)', '@PreAuthorize 같은 메서드 보안', 'DB에 저장한 소유자(JPA)', 'JWT·OAuth', '역할 계층'],
    sources=[
        ('https://docs.spring.io/spring-security/reference/servlet/authorization/authorize-http-requests.html',
         'requestMatchers 규칙은 선언한 순서대로 맞춰 보고 처음 맞는 규칙을 써요. hasRole("ADMIN")은 ROLE_ADMIN 권한을 찾아요. anyRequest 뒤에는 규칙을 더할 수 없어요.',
         '공식 참조 문서예요. /admin/** 규칙 아래에 둔 /admin/health 규칙이 쓰이지 않는 것, hasAuthority("ADMIN")이면 admin도 403인 것을 spring-boot-security 4.2.0(Spring Security 7.2.0) 실행으로 확인해요.'),
        ('https://docs.spring.io/spring-security/reference/servlet/architecture.html',
         'ExceptionTranslationFilter는 AccessDeniedException을 받으면 익명 사용자에게는 인증을 시작(401)하고, 인증된 사용자에게는 403으로 응답해요.',
         '공식 참조 문서예요. 컨트롤러가 던진 AccessDeniedException이 bob에게 403이 되는 것을 실행으로 확인해요.'),
        ('https://www.rfc-editor.org/rfc/rfc9110#name-403-forbidden',
         '403은 서버가 요청을 이해했지만 들어주지 않는다는 뜻이고, 인증 정보를 다시 보내도 결과가 같다는 뜻이에요. 401은 인증 정보가 없거나 맞지 않다는 뜻이에요.',
         'HTTP 표준 문서예요. 익명 PUT은 401, bob의 남의 메모 PUT은 403인 것을 실제 응답과 다시 읽은 메모로 확인해요.'),
    ],
    description='역할로 관리 화면을 나누고, 메모는 주인만 고치고 지우게 해요. 상태 코드(401·403·200)와 다시 읽은 메모로 데이터가 실제로 바뀌었는지 함께 봐요.',
    brief=('역할 검사, 규칙 순서, 소유자 검사, 401과 403의 구별을 다뤄요.',
           'bob이 alice의 메모를 고치거나 지우면 403이고 메모는 그대로예요. 익명은 401, 관리자는 누구의 메모든 지워요.',
           ['401은 「누구세요?」, 403은 「당신은 안 돼요」예요.', '규칙은 처음 맞는 하나만 적용돼요.', '바꾸기 전에 주인인지 확인해요.'],
           '모든 스텝을 spring-boot-web과 spring-boot-security 4.2.0 묶음으로 실행해요. 같은 프로그램 안의 검사 코드가 GET·PUT·DELETE 요청을 보내고 메모를 다시 읽어요. DB는 쓰지 않아요.',
           '로그인한 bob이 alice의 메모를 지우려 하면 서버는 무엇을 확인해야 할까요?'),
    representative=dict(slug='authz-challenge', expected_action='지우기 전에 주인 또는 관리자인지 확인하고, 관리자 권한 이름을 ROLE_ADMIN으로 고쳐요.',
                        acceptance='bob이 alice의 메모를 지우면 403이고 메모가 남아요. alice는 자기 메모를, admin은 누구의 메모든 지워요. 익명은 401이에요.',
                        reset='준비 코드와 입력으로 돌아가요.', narration='bob이 alice의 메모를 지우는 것을 보고 주인 검사를 넣은 뒤, admin까지 403인 원인을 권한 이름에서 찾아 고쳐요.'),
    chapters=[
        dict(title='역할로 경로를 나눠요', objectives=['역할 규칙으로 관리 경로를 나누고, 규칙의 순서가 결과를 바꾸는 것을 확인해요.'],
             units=[
                 dict(title='관리 화면은 관리자만',
                      objectives=['hasRole로 /admin 아래를 관리자에게만 열고, 익명 401·일반 사용자 403·관리자 200을 비교해요.',
                                  '좁은 경로 규칙을 넓은 경로 규칙보다 위에 둬야 하는 까닭을 출력으로 확인해요.'],
                      premise='메모 앱에 사용자 세 명이 있어요. alice와 bob은 USER, admin은 USER와 ADMIN 역할이에요. 입력 한 줄이 요청 하나이고, 앞의 「이름:비밀번호」로 로그인 정보를 보내요.',
                      steps=[
                          sec(slug='role-admin', title='관리 경로를 ADMIN 역할에게만 여세요',
                              objectives=['hasRole("ADMIN") 규칙으로 /admin 아래를 관리자에게만 열고, 일반 사용자는 403·익명은 401인 것을 확인해요.'],
                              intro=['로그인만 하면 alice도 /admin/memos에서 모든 메모를 봐요.',
                                     '/admin 아래 경로는 ADMIN 역할이 있는 사람에게만 여세요. 다른 경로는 지금처럼 로그인한 사람이면 돼요.'],
                              know='hasRole("ADMIN")은 그 역할이 있는 사람만 통과시켜요. 사용자를 만들 때 roles("ADMIN")으로 준 역할은 ROLE_ADMIN이라는 권한 이름으로 저장되고, hasRole이 ROLE_을 붙여 찾아요. 누구인지는 알지만 권한이 없으면 403이에요.',
                              todo=[TODO_RUN_BEFORE + ' alice의 /admin/memos 결과를 확인하세요.',
                                    '`.anyRequest().authenticated()` 위에 `.requestMatchers("/admin/**").hasRole("ADMIN")`을 더하세요.',
                                    TODO_RUN_AFTER + ' alice·admin·익명의 결과를 비교하세요.', TODO_SUBMIT],
                              starter=S1_START, solution=S1_SOLUTION,
                              tests=[('alice:sky123 GET /admin/memos\nadmin:root789 GET /admin/memos\nalice:sky123 GET /me',
                                      deny('alice', 'GET', '/admin/memos') + '\n' + req('admin', 'GET', '/admin/memos', '200 ' + ALL3) + '\n' + req('alice', 'GET', '/me', '200 alice')),
                                     ('GET /admin/memos\nbob:sea456 GET /admin/health',
                                      req('익명', 'GET', '/admin/memos', NO401) + '\n' + deny('bob', 'GET', '/admin/health')),
                                     ('admin:root789 GET /admin/health\nbob:sea456 GET /me',
                                      req('admin', 'GET', '/admin/health', '200 정상') + '\n' + req('bob', 'GET', '/me', '200 bob'))],
                              success='alice와 bob은 /admin 아래에서 403, admin은 200, 익명은 401이에요.',
                              complexity=dict(prior='authenticated 규칙과 Basic 로그인으로 401과 200을 나눠 봤어요.', new='hasRole 역할 규칙과 403',
                                              changed='/admin/** 역할 규칙 한 줄', evidence='alice의 200 → 403, admin의 200', lines=1),
                              narration=[
                                  ('say', '관리 경로를 ADMIN 역할에게만 여는 문제예요.', 'text:관리 경로를 ADMIN 역할에게만 여세요'),
                                  ('run',),
                                  ('say', 'alice가 관리 화면의 전체 메모를 봤어요.', 'output'),
                                  ('say', '로그인만 확인하는 규칙 하나뿐이거든요.', 'code:.anyRequest().authenticated()'),
                                  ('patch', *FIX1, '/admin 아래는 ADMIN 역할만 통과시켜요.'),
                                  ('run',),
                                  ('say', 'alice는 403이에요. 누구인지는 알지만 권한이 없죠.', 'output'),
                                  ('say', 'admin은 200, alice의 /me는 그대로 200이에요.', 'output'),
                                  ('say', C1, 'text:roles("ADMIN")으로 준 역할은 ROLE_ADMIN이라는 권한 이름으로 저장되고'),
                                  ('submit',)],
                              review={C1: 'hasRole과 hasAuthority를 같은 것으로 여기는 실수예요. 기록된 오답(hasAuthority("ADMIN"))이 admin까지 403으로 막아 거절되는 것을 실행으로 확인해요.'},
                              accepts=[([('.hasRole("ADMIN")', '.hasAuthority("ROLE_ADMIN")')], '권한 이름 ROLE_ADMIN을 직접 써도 같은 규칙이에요.')],
                              rejects=[([('.hasRole("ADMIN")', '.hasAuthority("ADMIN")')], 'hasAuthority는 ROLE_을 붙이지 않아서 admin의 ROLE_ADMIN과 맞지 않아요.'),
                                       ([(ROLE_RULES, """                // 나머지 요청은 로그인한 사람이면 통과해요.
                .anyRequest().authenticated()
                // /admin 아래 경로는 ADMIN 역할이 있는 사람만 통과해요.
                .requestMatchers("/admin/**").hasRole("ADMIN")""")],
                                        'anyRequest 뒤에 규칙을 붙이면 앱이 시작하지 못해요.')]),
                          sec(slug='rule-order', title='상태 확인 경로를 로그인한 사람 누구나 보게 하세요', start=START_PREV,
                              objectives=['규칙은 위에서부터 처음 맞는 하나만 적용된다는 것을 보고, 좁은 경로 규칙을 넓은 경로 규칙 위로 옮겨요.'],
                              intro=['동료가 /admin/health 규칙을 더했어요. 상태 확인은 로그인한 사람 누구나 보게 하려고요.',
                                     '그런데 alice는 여전히 /admin/health에서 403이에요. 규칙 순서를 고쳐 alice도 보게 하세요. /admin/memos는 그대로 관리자만이에요.'],
                              know='요청이 오면 규칙을 위에서부터 하나씩 맞춰 보고, 처음 맞는 규칙 하나만 써요. /admin/health 요청은 /admin/**에도 맞아요. 그래서 /admin/** 규칙이 위에 있으면 아래 규칙은 쓰이지 않아요.',
                              todo=[TODO_RUN_BEFORE + ' alice의 /admin/health 결과를 확인하세요.',
                                    '`/admin/health` 규칙(주석과 두 줄)을 `/admin/**` 규칙 위로 옮기세요.',
                                    TODO_RUN_AFTER, TODO_SUBMIT],
                              starter=S2_START, solution=S2_SOLUTION,
                              tests=[('alice:sky123 GET /admin/health\nalice:sky123 GET /admin/memos\nadmin:root789 GET /admin/health',
                                      req('alice', 'GET', '/admin/health', '200 정상') + '\n' + deny('alice', 'GET', '/admin/memos') + '\n' + req('admin', 'GET', '/admin/health', '200 정상')),
                                     ('GET /admin/health\nbob:sea456 GET /admin/health',
                                      req('익명', 'GET', '/admin/health', NO401) + '\n' + req('bob', 'GET', '/admin/health', '200 정상')),
                                     ('admin:root789 GET /admin/memos\nbob:sea456 GET /admin/memos',
                                      req('admin', 'GET', '/admin/memos', '200 ' + ALL3) + '\n' + deny('bob', 'GET', '/admin/memos'))],
                              success='/admin/health는 로그인한 사람 누구나 200, /admin/memos는 여전히 관리자만 200이에요.',
                              complexity=dict(prior='hasRole로 /admin 아래를 관리자에게만 열어 봤어요.', new='규칙 순서(처음 맞는 규칙)',
                                              changed='/admin/health 규칙의 위치', evidence='alice의 /admin/health 403 → 200', lines=2),
                              narration=[
                                  ('say', '상태 확인 경로를 로그인한 사람 누구나 보게 하는 문제예요.', 'text:상태 확인 경로를 로그인한 사람 누구나 보게 하세요'),
                                  ('run',),
                                  ('say', '규칙을 더했는데도 alice의 /admin/health가 403이에요.', 'output'),
                                  ('say', '/admin/health는 위의 /admin/** 규칙에 먼저 맞아요.', 'code:.requestMatchers("/admin/**").hasRole("ADMIN")'),
                                  ('patch', *FIX2, '좁은 경로 규칙을 위로 옮겨요.'),
                                  ('run',),
                                  ('say', '이제 alice도 정상을 받았어요. /admin/memos는 여전히 403이고요.', 'output'),
                                  ('say', C2, 'text:처음 맞는 규칙 하나만 써요.'),
                                  ('submit',)],
                              review={C2: '더 너그러운 규칙이 이긴다고 여기는 실수예요. 기록된 오답(아래 규칙을 permitAll로 바꿈)이 alice의 403 그대로라 거절되는 것을 실행으로 확인해요.'},
                              accepts=[([('                .requestMatchers("/admin/health").authenticated()\n                // /admin 아래',
                                          '                .requestMatchers("/admin/health").hasAnyRole("USER", "ADMIN")\n                // /admin 아래')],
                                        'USER나 ADMIN 역할을 요구해도 이 앱의 로그인한 사람은 모두 통과해요.')],
                              rejects=[([(FIX2[1], FIX2[0].replace('.requestMatchers("/admin/health").authenticated()', '.requestMatchers("/admin/health").permitAll()'))],
                                        '아래에 둔 규칙은 permitAll이어도 쓰이지 않아요. 순서가 그대로예요.')]),
                      ]),
             ]),
        dict(title='주인만 바꿔요', objectives=['로그인한 사람과 메모 주인을 비교해 거절하고, 401과 403이 나오는 자리를 나눠요.'],
             units=[
                 dict(title='남의 메모는 403',
                      objectives=['바꾸기 전에 주인을 확인해 403으로 거절하고, 다시 읽은 메모가 그대로인지 확인해요.',
                                  '익명 요청은 필터에서 401, 남의 메모 요청은 컨트롤러에서 403이 되게 나눠요.'],
                      premise='메모 1·2번은 alice, 3번은 bob이 썼어요. PUT /memos/{번호}의 본문 글자가 새 제목이에요. 요청 뒤에 GET으로 메모를 다시 읽어 실제로 바뀌었는지 봐요.',
                      steps=[
                          sec(slug='owner-check', title='남의 메모를 고치는 요청을 403으로 거절하세요',
                              objectives=['컨트롤러에서 메모 주인과 로그인한 사람을 비교해, 바꾸기 전에 AccessDeniedException으로 403을 돌려줘요.'],
                              intro=['bob이 alice의 1번 메모 제목을 바꿨어요. 200이 왔고, alice가 다시 읽으니 제목이 바뀌어 있어요.',
                                     '로그인했다고 모든 메모를 바꿀 수 있으면 안 돼요. 주인만 바꾸게 하세요.'],
                              know='필터 체인의 규칙은 경로와 역할만 봐요. 메모의 주인은 메모를 꺼내 봐야 알죠. 그래서 소유자 검사는 컨트롤러에서 해요. AccessDeniedException을 던지면 보안 필터가 403 응답으로 바꿔요.',
                              todo=[TODO_RUN_BEFORE + ' bob의 PUT 결과와 다시 읽은 1번 메모를 확인하세요.',
                                    '`memo.title = title;` 위에 `memo.owner`와 `principal.getName()`이 다르면 `AccessDeniedException`을 던지는 `if`를 더하세요.',
                                    TODO_RUN_AFTER + ' 다시 읽은 메모의 제목을 확인하세요.', TODO_SUBMIT],
                              starter=S3_START, solution=S3_SOLUTION,
                              tests=[('bob:sea456 PUT /memos/1 bob이 바꿈\nalice:sky123 GET /memos/1',
                                      put('bob', '/memos/1', 403) + '\n' + req('alice', 'GET', '/memos/1', '200 alice:장보기')),
                                     ('alice:sky123 PUT /memos/1 장보기 목록\nbob:sea456 GET /memos/1',
                                      put('alice', '/memos/1', '200 바꿨어요: alice:장보기 목록') + '\n' + req('bob', 'GET', '/memos/1', '200 alice:장보기 목록')),
                                     ('alice:sky123 PUT /memos/3 alice가 바꿈\nbob:sea456 PUT /memos/3 책 읽기\nadmin:root789 GET /admin/memos',
                                      put('alice', '/memos/3', 403) + '\n' + put('bob', '/memos/3', '200 바꿨어요: bob:책 읽기') + '\n'
                                      + req('admin', 'GET', '/admin/memos', '200 1 alice:장보기, 2 alice:운동, 3 bob:책 읽기'))],
                              success='남의 메모를 고치면 403이고 제목은 그대로예요. 자기 메모는 200이고 제목이 바뀌어요.',
                              complexity=dict(prior='Principal로 로그인한 사람 이름을 읽고, 역할 규칙으로 403을 봤어요.', new='컨트롤러의 소유자 검사와 AccessDeniedException',
                                              changed='바꾸기 전 주인 비교', evidence='bob의 200과 바뀐 제목 → 403과 그대로인 제목', lines=3),
                              narration=[
                                  ('say', '남의 메모를 고치는 요청을 403으로 거절하는 문제예요.', 'text:남의 메모를 고치는 요청을 403으로 거절하세요'),
                                  ('run',),
                                  ('say', 'bob의 요청이 200이고, alice가 읽으니 제목이 바뀌었어요.', 'output'),
                                  ('say', '주인을 보지 않고 바로 제목을 바꾸거든요.', 'code:memo.title = title;'),
                                  ('patch', *FIX3, '바꾸기 전에 주인인지 확인해요.'),
                                  ('run',),
                                  ('say', 'bob은 403이에요. 다시 읽은 제목도 장보기 그대로죠.', 'output'),
                                  ('say', C3, 'code:throw new AccessDeniedException("남의 메모예요");'),
                                  ('submit',)],
                              review={C3: '검사 위치를 바꾼 뒤로 두는 실수예요. 기록된 오답(제목을 바꾼 다음 검사)이 403을 돌려주면서 제목은 바뀌어 거절되는 것을 실행으로 확인해요.'},
                              accepts=[([('            throw new AccessDeniedException("남의 메모예요");', '            throw new ResponseStatusException(HttpStatus.FORBIDDEN, "남의 메모예요");'),
                                         ('import org.springframework.http.HttpMethod;\n',
                                          'import org.springframework.http.HttpMethod;\nimport org.springframework.http.HttpStatus;\nimport org.springframework.web.server.ResponseStatusException;\n')],
                                        'ResponseStatusException으로 403을 정해도 같은 응답이에요.')],
                              rejects=[([("""        // 메모 주인이 아니면 바꾸기 전에 거절해요. 보안 필터가 이 예외를 403 응답으로 바꿔요.
        if (!memo.owner.equals(principal.getName())) {
            throw new AccessDeniedException("남의 메모예요");
        }
        memo.title = title;""", """        memo.title = title;
        if (!memo.owner.equals(principal.getName())) {
            throw new AccessDeniedException("남의 메모예요");
        }""")],
                                        '바꾼 다음에 검사하면 403이 나가도 제목은 이미 바뀌었어요.'),
                                       ([('            throw new AccessDeniedException("남의 메모예요");', '            return "남의 메모예요";')],
                                        '글자로만 알리면 상태 코드가 200이라 요청이 성공한 것처럼 보여요.')]),
                          sec(slug='anonymous-401', title='익명의 수정 요청은 필터에서 401로 돌려보내세요',
                              objectives=['메서드별 규칙(HttpMethod.GET)으로 읽기만 열고, 익명의 PUT은 컨트롤러에 닿기 전에 필터에서 401로 돌려보내요.'],
                              intro=['메모 읽기는 누구나 하게 하려고 /memos 아래를 모두 열었어요. 그러자 익명 PUT이 컨트롤러까지 들어와 오류가 났어요.',
                                     '동료가 오류를 없애려고 「로그인한 사람일 때만 주인을 비교」하게 고쳤어요. 이제 익명이 남의 메모를 바꿔요.',
                                     '익명의 수정 요청은 컨트롤러에 닿기 전에 401로 돌려보내세요. 읽기는 누구나 그대로예요.'],
                              know='permitAll은 그 경로의 모든 메서드를 열어요. requestMatchers(HttpMethod.GET, "/memos/**")처럼 메서드를 함께 주면 GET만 열려요. 나머지 메서드는 아래 anyRequest().authenticated()에 걸려 필터에서 401이 돼요. 그러면 컨트롤러의 principal은 null일 수 없어요.',
                              todo=[TODO_RUN_BEFORE + ' 익명 PUT의 결과와 다시 읽은 1번 메모를 확인하세요.',
                                    '`.requestMatchers("/memos/**").permitAll()`을 `.requestMatchers(HttpMethod.GET, "/memos/**").permitAll()`로 바꾸세요.',
                                    '주인 비교의 `principal != null &&`를 지우세요.',
                                    TODO_RUN_AFTER + ' 익명 PUT에 컨트롤러 줄이 있는지 확인하세요.', TODO_SUBMIT],
                              starter=S4_START, solution=S4_SOLUTION,
                              tests=[('GET /memos/1\nPUT /memos/1 익명이 바꿈\nGET /memos/1',
                                      req('익명', 'GET', '/memos/1', '200 alice:장보기') + '\n' + req('익명', 'PUT', '/memos/1', NO401) + '\n' + req('익명', 'GET', '/memos/1', '200 alice:장보기')),
                                     ('bob:sea456 PUT /memos/1 bob이 바꿈\nGET /memos/1',
                                      put('bob', '/memos/1', 403) + '\n' + req('익명', 'GET', '/memos/1', '200 alice:장보기')),
                                     ('alice:sky123 PUT /memos/2 요가\nPUT /memos/2 광고\nGET /memos/2',
                                      put('alice', '/memos/2', '200 바꿨어요: alice:요가') + '\n' + req('익명', 'PUT', '/memos/2', NO401) + '\n' + req('익명', 'GET', '/memos/2', '200 alice:요가'))],
                              success='익명 GET은 200, 익명 PUT은 컨트롤러 줄 없이 401, bob의 남의 메모 PUT은 403이고 메모는 그대로예요.',
                              complexity=dict(prior='소유자 검사로 남의 메모를 403으로 거절해 봤어요.', new='HttpMethod로 메서드별 규칙과 401·403의 자리',
                                              changed='/memos/** 허용 규칙에 GET 메서드 지정, null 비교 지우기', evidence='익명 PUT 200과 바뀐 제목 → 컨트롤러 줄 없는 401', lines=2),
                              narration=[
                                  ('say', '익명의 수정 요청을 필터에서 401로 돌려보내는 문제예요.', 'text:익명의 수정 요청은 필터에서 401로 돌려보내세요'),
                                  ('run',),
                                  ('say', '익명 PUT이 200이에요. 다시 읽으니 제목이 바뀌었죠.', 'output'),
                                  ('say', '로그인한 사람일 때만 주인을 비교해서, 익명은 그냥 지나가요.', 'code:principal != null &&'),
                                  ('say', '익명이 컨트롤러까지 온 게 문제예요. 모든 메서드를 열었거든요.', 'code:.requestMatchers("/memos/**").permitAll()'),
                                  ('patch', *FIX4, 'GET만 누구나 하게 열어요.'),
                                  ('patch', *FIX4B, '이제 principal이 null일 수 없으니 null 비교를 지워요.'),
                                  ('run',),
                                  ('say', '익명 PUT은 401이에요. 컨트롤러 줄도 없죠.', 'output'),
                                  ('say', '필터가 로그인하라고 돌려보냈어요. 제목은 그대로고요.', 'output'),
                                  ('say', C4, 'text:나머지 메서드는 아래 anyRequest().authenticated()에 걸려 필터에서 401이 돼요.'),
                                  ('submit',)],
                              review={C4: '익명 거절을 컨트롤러에 맡기는 실수예요. 기록된 오답(규칙은 두고 null 비교만 지움, 컨트롤러에서 null이면 403)이 익명 PUT에 컨트롤러 줄을 찍어 거절되는 것을 실행으로 확인해요.'},
                              accepts=[([FIX4B[::-1]], 'null 비교를 남겨 두어도 익명은 이제 필터에서 돌아가서 결과가 같아요.')],
                              rejects=[([(OPEN_GET, OPEN_ALL1)], '규칙을 그대로 두고 null 비교만 지우면 익명이 컨트롤러까지 들어와요.'),
                                       ([(OPEN_GET, OPEN_ALL1),
                                         ('        Memo memo = memos.get(id);\n        // 메모 주인이 아니면',
                                          '        if (principal == null) {\n            throw new ResponseStatusException(HttpStatus.FORBIDDEN, "로그인이 필요해요");\n        }\n        Memo memo = memos.get(id);\n        // 메모 주인이 아니면'),
                                         ('import org.springframework.http.HttpMethod;\n',
                                          'import org.springframework.http.HttpMethod;\nimport org.springframework.http.HttpStatus;\nimport org.springframework.web.server.ResponseStatusException;\n')],
                                        '컨트롤러에서 익명을 거절하면 익명 요청이 컨트롤러까지 들어와요.')]),
                          sec(slug='authz-challenge', title='메모는 주인이나 관리자만 지우게 하세요',
                              objectives=['인증된 요청에서도 주인과 관리자 권한(ROLE_ADMIN)을 확인해 지우기를 403으로 거절하고, 남은 목록으로 데이터를 확인해요.'],
                              intro=['DELETE /memos/{번호}로 메모를 지울 수 있게 했어요. 그런데 로그인한 사람이면 누구의 메모든 지워져요.',
                                     '주인은 자기 메모를, 관리자는 누구의 메모든 지워요. 그 밖에는 403이고 메모가 남아야 해요. 익명은 401이에요.'],
                              know='고칠 곳은 두 군데예요. 앞의 스텝에서 본 소유자 검사와 ROLE_ 권한 이름을 함께 써요. Authentication.getAuthorities()는 그 사람의 권한 이름 목록이에요.',
                              todo=[TODO_RUN_BEFORE + ' bob의 DELETE 결과와 남은 목록을 확인하세요.',
                                    '`memos.remove(id);` 위에 주인도 관리자도 아니면 `AccessDeniedException`을 던지는 `if` 한 줄을 더하세요.',
                                    '관리자 권한 이름을 `"ROLE_ADMIN"`으로 고치세요.',
                                    TODO_RUN_AFTER, TODO_SUBMIT],
                              starter=S5_START, solution=S5_SOLUTION,
                              tests=[('bob:sea456 DELETE /memos/1\nalice:sky123 DELETE /memos/2\nadmin:root789 DELETE /memos/3\nadmin:root789 GET /admin/memos',
                                      deny('bob', 'DELETE', '/memos/1') + '\n' + req('alice', 'DELETE', '/memos/2', '200 지웠어요: 2') + '\n'
                                      + req('admin', 'DELETE', '/memos/3', '200 지웠어요: 3') + '\n' + req('admin', 'GET', '/admin/memos', '200 1 alice:장보기')),
                                     ('DELETE /memos/1\nalice:sky123 DELETE /memos/3\nadmin:root789 GET /admin/memos',
                                      req('익명', 'DELETE', '/memos/1', NO401) + '\n' + deny('alice', 'DELETE', '/memos/3') + '\n' + req('admin', 'GET', '/admin/memos', '200 ' + ALL3)),
                                     ('admin:root789 DELETE /memos/1\nbob:sea456 DELETE /memos/3\nadmin:root789 GET /admin/memos',
                                      req('admin', 'DELETE', '/memos/1', '200 지웠어요: 1') + '\n' + req('bob', 'DELETE', '/memos/3', '200 지웠어요: 3') + '\n'
                                      + req('admin', 'GET', '/admin/memos', '200 2 alice:운동'))],
                              success='남의 메모 DELETE는 403이고 메모가 남아요. 주인과 관리자는 200, 익명은 401이에요.',
                              complexity=dict(prior='소유자 검사, 역할과 ROLE_ 접두사, 401과 403의 자리를 하나씩 봤어요.', new='주인 또는 관리자 조건 묶기',
                                              changed='지우기 전 검사와 관리자 권한 이름', evidence='bob의 200 → 403, admin의 403 → 200, 남은 목록', lines=2),
                              narration=[
                                  ('say', '메모를 주인이나 관리자만 지우게 하는 도전이에요.', 'text:메모는 주인이나 관리자만 지우게 하세요'),
                                  ('run',),
                                  ('say', 'bob이 alice의 1번 메모를 지웠어요. 목록에서 사라졌죠.', 'output'),
                                  ('say', '로그인은 확인했지만 주인은 확인하지 않아요.', 'code:memos.remove(id);'),
                                  ('patch', *FIX5A, '주인도 관리자도 아니면 지우기 전에 거절해요.'),
                                  ('run',),
                                  ('say', 'bob은 403이에요. 그런데 admin도 bob의 메모를 못 지우고 403이에요.', 'output'),
                                  ('say', '권한 이름을 ADMIN으로 찾고 있어요. 저장된 이름은 ROLE_ADMIN이죠.', 'code:a.getAuthority().equals("ADMIN")'),
                                  ('patch', *FIX5B, '권한 이름을 ROLE_ADMIN으로 고쳐요.'),
                                  ('run',),
                                  ('say', '이제 admin은 지우고, bob은 403이에요. 1번 메모가 남았어요.', 'output'),
                                  ('say', C5, 'output'),
                                  ('submit',)],
                              review={C5: '인증만 확인하고 소유자 검사를 빼는 실수예요(이슈 #27의 대표 오답). 기록된 오답(권한 이름만 고침)이 bob의 남의 메모 삭제 200과 사라진 메모로 거절되는 것을 실행으로 확인해요.'},
                              accepts=[([('throw new AccessDeniedException("주인이나 관리자만 지워요");', 'throw new ResponseStatusException(HttpStatus.FORBIDDEN, "주인이나 관리자만 지워요");'),
                                         ('import org.springframework.http.HttpMethod;\n',
                                          'import org.springframework.http.HttpMethod;\nimport org.springframework.http.HttpStatus;\nimport org.springframework.web.server.ResponseStatusException;\n')],
                                        'ResponseStatusException으로 403을 정해도 같은 응답이에요.')],
                              rejects=[([(FIX5A[1], FIX5A[0])], '권한 이름만 고치고 주인 검사를 빼면 로그인한 누구나 남의 메모를 지워요.'),
                                       ([(FIX5B[1], FIX5B[0])], 'ADMIN으로 찾으면 ROLE_ADMIN인 admin도 403이에요.')]),
                      ]),
             ]),
    ],
)
LESSON.update(
    openings=['이 수업에서는 누구인지 알아도 할 수 없는 일을 403으로 거절해요.',
              '역할로 관리 경로를 나누는 것부터 시작해요. 그다음 규칙 순서, 메모 주인 검사, 401과 403의 자리를 차례로 확인해요.'],
    sequence_prerequisites=['spring-security-authn'],
    challenge_reason='주인 또는 관리자 조건을 함께 고치는 마지막 문제를 실제 HTTP 상태 코드(401·403·200)와 지운 뒤 다시 읽은 메모 목록으로 채점해요.')
