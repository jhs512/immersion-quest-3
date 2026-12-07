"""U3 세션·CSRF·CORS(이슈 #27 수업 C): 세션 쿠키 → CSRF 토큰 → 상태 변경을 GET으로 받지 않기 → CORS 허용 출처와 쿠키 → 사전 요청과 보안 필터 → 도전.

모든 스텝이 `spring-boot-web` + `spring-boot-security` 묶음(`java_libraries`, 컴파일 실행)으로 채점해요. 같은 JVM의 검사 코드가
브라우저 하나를 흉내 내요: 쿠키 저장소, 로그인 폼의 숨은 _csrf 칸, 내 화면의 요청(CSRF 토큰 헤더), 다른 사이트가 보내게 만든 요청
(쿠키만, 토큰 없음, 폼 POST에만 Origin), 다른 출처 화면의 요청(쿠키 없는 사전 요청 OPTIONS 뒤 본 요청, CORS 헤더로 읽기 판정).
실제 브라우저(Playwright)는 쓰지 않아요. 브라우저의 CORS 판정 규칙(쿠키를 보낸 요청은 허용 출처가 정확히 같고 쿠키 허용이 true일 때만
읽기)은 검사 코드가 Fetch 표준대로 계산하고, 그 근거가 되는 응답 헤더는 실제 서버 응답이에요. 실제 브라우저 CORS는 #31 수업(cors-origins)이
다뤄요. 판정은 상태 코드와 그 뒤 다시 읽은 메모 목록(데이터가 실제로 바뀌었는지)으로 해요. DB는 없어요.
"""
from common import START_PREV, TODO_RUN_BEFORE, TODO_RUN_AFTER, TODO_SUBMIT, java_lesson
from spring_security_common import MAIN, PORT_LINE, RATIONALE, SPRING, default_error, sec

IMPORTS = """package app;

import java.net.CookieManager;
import java.net.URI;
import java.net.URLEncoder;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.nio.charset.StandardCharsets;
import java.security.Principal;
import java.util.ArrayList;
import java.util.List;
import java.util.Scanner;
import java.util.regex.Matcher;
import java.util.regex.Pattern;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.security.config.Customizer;
import org.springframework.security.config.annotation.web.builders.HttpSecurity;
import org.springframework.security.core.userdetails.User;
import org.springframework.security.core.userdetails.UserDetailsService;
import org.springframework.security.crypto.factory.PasswordEncoderFactories;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.security.provisioning.InMemoryUserDetailsManager;
import org.springframework.security.web.SecurityFilterChain;
import org.springframework.security.web.csrf.CsrfToken;
import org.springframework.web.bind.annotation.CrossOrigin;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RestController;
"""

CHECK_BROWSER = r"""
// 검사 코드예요. 고치지 않아요.
// 브라우저 하나를 흉내 내요. 쿠키 저장소가 있어서, 서버가 준 쿠키를 그 서버로 가는 요청에 자동으로 실어요.
// 입력 한 줄이 브라우저가 보내는 요청 하나예요.
//   로그인 alice sky123                         로그인 화면(GET /login)의 폼을 채워 POST /login으로 보내요.
//   GET /memos, POST /memos 요가                내 화면이 보내는 요청이에요. 상태를 바꾸는 요청에는 CSRF 토큰을 헤더에 실어요.
//   공격 POST /memos 광고                       다른 사이트(http://evil.example)가 보내게 만든 요청이에요. 쿠키는 가지만 토큰은 없어요.
//   출처 http://app.example PUT /memos/1 요가   다른 출처의 화면이 쿠키와 함께 보내는 요청이에요. 필요하면 사전 요청을 먼저 보내요.
class Check {
    static String base;
    static HttpClient browser;

    static void send(int port) throws Exception {
        base = "http://127.0.0.1:" + port;
        browser = HttpClient.newBuilder().cookieHandler(new CookieManager()).build();
        Scanner in = new Scanner(System.in);
        while (in.hasNextLine()) {
            String line = in.nextLine().trim();
            if (line.isEmpty()) continue;
            String[] words = line.split(" ", 2);
            if (words[0].equals("로그인")) login(words[1].split(" "));
            else if (words[0].equals("공격")) attack(words[1].split(" ", 3));
            else if (words[0].equals("출처")) cross(words[1].split(" ", 4));
            else mine(line.split(" ", 3));
        }
    }

    // 로그인 화면의 폼에 숨은 칸(_csrf)이 있으면 그 값도 함께 보내요. 브라우저가 폼을 보낼 때와 같아요.
    static void login(String[] user) throws Exception {
        HttpResponse<String> page = browser.send(HttpRequest.newBuilder(URI.create(base + "/login")).build(), HttpResponse.BodyHandlers.ofString());
        Matcher hidden = Pattern.compile("name=\"_csrf\" type=\"hidden\" value=\"([^\"]*)\"").matcher(page.body());
        String form = "username=" + user[0] + "&password=" + user[1]
                + (hidden.find() ? "&_csrf=" + URLEncoder.encode(hidden.group(1), StandardCharsets.UTF_8) : "");
        HttpRequest request = HttpRequest.newBuilder(URI.create(base + "/login"))
                .header("Content-Type", "application/x-www-form-urlencoded")
                .POST(HttpRequest.BodyPublishers.ofString(form)).build();
        HttpResponse<String> response = browser.send(request, HttpResponse.BodyHandlers.ofString());
        // 로그인 응답이 새 세션 쿠키(JSESSIONID)를 주는지도 보여 줘요. HttpOnly면 화면의 자바스크립트가 읽지 못해요.
        String cookie = response.headers().allValues("Set-Cookie").stream().filter(c -> c.startsWith("JSESSIONID="))
                .findFirst().map(c -> " [새 세션 쿠키: JSESSIONID" + (c.contains("HttpOnly") ? ", HttpOnly" : "") + "]").orElse("");
        print("로그인 " + user[0], response, cookie);
    }

    // 내 화면(같은 서버에서 받은 화면)이 보내는 요청이에요. 상태를 바꾸는 요청에는 미리 받아 둔 CSRF 토큰을 실어요.
    static void mine(String[] parts) throws Exception {
        HttpRequest.Builder request = HttpRequest.newBuilder(URI.create(base + parts[1]));
        if (!parts[0].equals("GET")) {
            String token = token();
            if (!token.isEmpty()) request.header("X-CSRF-TOKEN", token);
        }
        print("내 화면 " + parts[0] + " " + parts[1], browser.send(body(request, parts, 0), HttpResponse.BodyHandlers.ofString()), "");
    }

    // 다른 사이트의 폼(POST)이나 그림 태그(GET)가 내 서버로 보내게 만든 요청이에요.
    // 브라우저는 이 서버의 쿠키를 함께 실어요. 하지만 다른 사이트는 내 화면의 CSRF 토큰을 알 수 없어요.
    // 폼 POST에는 브라우저가 보낸 곳의 출처(Origin 헤더)를 붙이고, 그림 태그의 GET에는 붙이지 않아요.
    static void attack(String[] parts) throws Exception {
        HttpRequest.Builder request = HttpRequest.newBuilder(URI.create(base + parts[1]));
        if (!parts[0].equals("GET")) request.header("Origin", "http://evil.example");
        print("다른 사이트 " + parts[0] + " " + parts[1], browser.send(body(request, parts, 0), HttpResponse.BodyHandlers.ofString()), "");
    }

    // 다른 출처(예: http://app.example)의 화면이 쿠키와 함께 보내는 요청이에요.
    // GET이 아닌 요청은 CSRF 토큰 헤더를 붙여서, 브라우저가 먼저 사전 요청(OPTIONS, 쿠키 없음)으로 허락을 물어요.
    // 허락을 못 받으면 본 요청을 보내지 않아요. 토큰은 화면이 미리 받아 두었다고 쳐요.
    static void cross(String[] parts) throws Exception {
        String origin = parts[0];
        String method = parts[1];
        String path = parts[2];
        String token = "";
        if (!method.equals("GET")) {
            HttpRequest preflight = HttpRequest.newBuilder(URI.create(base + path))
                    .header("Origin", origin).header("Access-Control-Request-Method", method)
                    .header("Access-Control-Request-Headers", "x-csrf-token")
                    .method("OPTIONS", HttpRequest.BodyPublishers.noBody()).build();
            // 사전 요청에는 쿠키를 싣지 않아요. 그래서 쿠키 저장소가 없는 클라이언트로 보내요.
            HttpResponse<String> answer = HttpClient.newHttpClient().send(preflight, HttpResponse.BodyHandlers.ofString());
            print("  사전 요청 OPTIONS " + path, answer, cors(answer));
            boolean allowed = answer.statusCode() / 100 == 2 && readable(answer, origin)
                    && answer.headers().firstValue("Access-Control-Allow-Methods").orElse("").contains(method);
            if (!allowed) {
                System.out.println("  → 허락을 못 받아서 브라우저가 본 요청을 보내지 않아요");
                return;
            }
            token = token();
        }
        HttpRequest.Builder request = HttpRequest.newBuilder(URI.create(base + path)).header("Origin", origin);
        if (!token.isEmpty()) request.header("X-CSRF-TOKEN", token);
        HttpResponse<String> response = browser.send(body(request, parts, 1), HttpResponse.BodyHandlers.ofString());
        print(origin + " 화면 " + method + " " + path, response,
                cors(response) + " 화면이 응답을 읽음: " + (readable(response, origin) ? "예" : "아니요"));
    }

    // 쿠키를 함께 보낸 요청의 응답은 허용 출처가 정확히 이 출처이고 쿠키 허용이 true일 때만 화면의 코드가 읽어요(Fetch 표준의 CORS 검사).
    static boolean readable(HttpResponse<String> response, String origin) {
        return response.headers().firstValue("Access-Control-Allow-Origin").orElse("").equals(origin)
                && response.headers().firstValue("Access-Control-Allow-Credentials").orElse("").equals("true");
    }

    static String cors(HttpResponse<String> response) {
        return " [허용 출처: " + response.headers().firstValue("Access-Control-Allow-Origin").orElse("없음")
                + ", 쿠키 허용: " + response.headers().firstValue("Access-Control-Allow-Credentials").orElse("없음") + "]";
    }

    // 지금 세션의 CSRF 토큰을 받아 와요. 토큰이 없거나(보호가 꺼짐) 받을 수 없으면 빈 글자예요.
    static String token() throws Exception {
        HttpResponse<String> response = browser.send(HttpRequest.newBuilder(URI.create(base + "/csrf")).build(), HttpResponse.BodyHandlers.ofString());
        return response.statusCode() == 200 ? response.body() : "";
    }

    // 「메서드 경로 [본문]」에서 본문이 있으면 글자(text/plain)로 실어요.
    static HttpRequest body(HttpRequest.Builder request, String[] parts, int at) {
        if (parts.length > at + 2) {
            return request.header("Content-Type", "text/plain;charset=UTF-8").method(parts[at], HttpRequest.BodyPublishers.ofString(parts[at + 2])).build();
        }
        return request.method(parts[at], HttpRequest.BodyPublishers.noBody()).build();
    }

    static void print(String what, HttpResponse<String> response, String extra) {
        // 스프링 부트 기본 오류 본문의 시각(timestamp)은 실행마다 달라서 …로 가려요.
        String body = response.body().replaceAll("\"timestamp\":\"[^\"]*\"", "\"timestamp\":\"…\"");
        // 다른 곳으로 보내는 응답(3xx)은 본문 대신 보내는 곳(Location)을 보여 줘요. 포트는 실행마다 달라서 빼요.
        if (response.statusCode() / 100 == 3) body = "→ " + response.headers().firstValue("Location").orElse("").replace(base, "");
        System.out.println(what + " → " + response.statusCode() + " " + (body.isEmpty() ? "(본문 없음)" : body) + extra);
    }
}
"""

USERS = """
    // 이 앱의 사용자 두 명이에요. 비밀번호는 위임 인코더로 바꾼 값({bcrypt}…)만 저장해요.
    @Bean
    UserDetailsService users() {
        PasswordEncoder encoder = PasswordEncoderFactories.createDelegatingPasswordEncoder();
        return new InMemoryUserDetailsManager(
                User.withUsername("alice").password(encoder.encode("sky123")).roles("USER").build(),
                User.withUsername("bob").password(encoder.encode("sea456")).roles("USER").build());
    }
"""
FORM = """            // 로그인 폼(GET /login 화면, POST /login 처리)으로 로그인해요. 성공하면 세션에 로그인 결과를 기억하고
            // 브라우저에 세션 쿠키(JSESSIONID)를 줘요. 그 뒤 요청은 비밀번호 없이 쿠키만으로 누구인지 알아요.
            .formLogin(Customizer.withDefaults())"""
BASIC = """            // 고칠 곳: Basic 방식이라 요청마다 비밀번호를 실어야 해요. 로그인 폼(/login)이 없어요.
            .httpBasic(Customizer.withDefaults())"""
CSRF_OFF = """
            // 고칠 곳: 예전 화면이 토큰 없이 POST를 보내다 403을 받아서 CSRF 보호를 꺼 두었어요.
            .csrf(csrf -> csrf.disable())"""
CORS_ON = """
            // 다른 출처의 사전 요청(OPTIONS)을 로그인 검사보다 먼저 CORS 설정(@CrossOrigin)으로 처리해요.
            // 사전 요청에는 쿠키가 없어서, 이 줄이 없으면 로그인 화면으로 보내져요(302).
            .cors(Customizer.withDefaults())"""


def config(login, extra=''):
    return """
// 보안 설정이에요. 요청이 컨트롤러에 닿기 전에 필터 체인의 규칙으로 먼저 검사해요.
@Configuration
class SecurityConfig {
    @Bean
    SecurityFilterChain rules(HttpSecurity http) throws Exception {
        http.authorizeHttpRequests(requests -> requests
                // 모든 요청은 로그인한 사람만 통과해요.
                .anyRequest().authenticated())
""" + login + extra + """;
        return http.build();
    }
""" + USERS + '}\n'


DELETE_GET = """    // 고칠 곳: 메모를 지우는 요청을 GET으로 받아요.
    @GetMapping("/memos/{id}/delete")"""
DELETE_POST = """    // 메모를 지워요. 상태를 바꾸는 요청이라 POST로만 받아요. 그래서 CSRF 토큰 검사를 거쳐요.
    @PostMapping("/memos/{id}/delete")"""
CROSS_ANY = """// 고칠 곳: 어느 출처의 화면이든 응답을 읽게 허용해요.
@CrossOrigin(origins = "*")"""
CROSS_APP = """// http://app.example 화면이 쿠키와 함께 보낸 요청에 응답을 읽도록 허용해요. 다른 출처는 거절해요.
@CrossOrigin(origins = "http://app.example", allowCredentials = "true")"""


def controller(delete=DELETE_POST, cross=''):
    return """
""" + (cross + '\n' if cross else '') + """@RestController
class MemoController {
    // DB 대신 메모리에 둔 메모 목록이에요. 번호는 1부터예요.
    private final List<String> memos = new ArrayList<>(List.of("장보기", "운동"));

    // 로그인한 사람의 이름이에요.
    @GetMapping("/me")
    String me(Principal principal) {
        return principal.getName();
    }

    // 내 화면이 상태를 바꾸는 요청에 실어 보낼 CSRF 토큰을 받아 가는 경로예요. CSRF 보호가 꺼져 있으면 토큰이 없어요.
    @GetMapping("/csrf")
    String csrf(CsrfToken token) {
        return token == null ? "" : token.getToken();
    }

    @GetMapping("/memos")
    String list() {
        return String.join(", ", memos);
    }

    // 메모를 더해요. 요청 본문의 글자가 제목이에요.
    @PostMapping("/memos")
    String add(@RequestBody String title) {
        memos.add(title);
        return "더했어요: " + title;
    }

    // 메모 제목을 바꿔요.
    @PutMapping("/memos/{id}")
    String edit(@PathVariable int id, @RequestBody String title) {
        memos.set(id - 1, title);
        return "바꿨어요: " + id + " " + title;
    }

""" + delete + """
    String delete(@PathVariable int id) {
        return "지웠어요: " + memos.remove(id - 1);
    }
}
"""


def source(login, extra='', delete=DELETE_POST, cross=''):
    return IMPORTS + config(login, extra) + controller(delete, cross) + MAIN + CHECK_BROWSER


# ---------------------------------------------------------------- 1. 세션 쿠키
S1_START = source(BASIC)
FIX1 = (BASIC, FORM)
S1_SOLUTION = S1_START.replace(*FIX1)
# ---------------------------------------------------------------- 2. CSRF 토큰
S2_START = source(FORM, CSRF_OFF)
CSRF_FIX = (CSRF_OFF, '')
S2_SOLUTION = S2_START.replace(*CSRF_FIX)
assert S2_SOLUTION == S1_SOLUTION
# ---------------------------------------------------------------- 3. GET으로 바꾸지 않기
S3_START = source(FORM, delete=DELETE_GET)
FIX3 = ('    // 고칠 곳: 메모를 지우는 요청을 GET으로 받아요.\n    @GetMapping("/memos/{id}/delete")', DELETE_POST)
S3_SOLUTION = S3_START.replace(*FIX3)
assert S3_SOLUTION == S1_SOLUTION
# ---------------------------------------------------------------- 4. CORS 허용 출처와 쿠키
S4_START = source(FORM, cross=CROSS_ANY)
FIX4 = (CROSS_ANY, CROSS_APP)
S4_SOLUTION = S4_START.replace(*FIX4)
# ---------------------------------------------------------------- 5. 사전 요청과 보안 필터
S5_START = S4_SOLUTION.replace(FORM + ';', FORM + """
            // 고칠 곳: 다른 출처의 사전 요청도 로그인 검사부터 받아요.
            ;""")
FIX5 = ("""
            // 고칠 곳: 다른 출처의 사전 요청도 로그인 검사부터 받아요.
            ;""", CORS_ON + ';')
S5_SOLUTION = S5_START.replace(*FIX5)
assert S5_SOLUTION == source(FORM, CORS_ON, cross=CROSS_APP)
# ---------------------------------------------------------------- 6. 도전
S6_SOLUTION = S5_SOLUTION
S6_START = source(FORM, """
            // 고칠 곳 2: 다른 출처의 사전 요청도 로그인 검사부터 받아요.
            """, delete=DELETE_GET.replace('고칠 곳:', '고칠 곳 1:'), cross=CROSS_APP)
FIX6A = ('    // 고칠 곳 1: 메모를 지우는 요청을 GET으로 받아요.\n    @GetMapping("/memos/{id}/delete")', DELETE_POST)
FIX6B = ("""
            // 고칠 곳 2: 다른 출처의 사전 요청도 로그인 검사부터 받아요.
            ;""", CORS_ON + ';')
assert S6_START.replace(*FIX6A).replace(*FIX6B) == S6_SOLUTION

COOKIE = ' [새 세션 쿠키: JSESSIONID, HttpOnly]'
LOGIN_OK = '로그인 {} → 302 → /' + COOKIE
LOGIN_BAD = '로그인 {} → 302 → /login?error'


def mine(method, path, result):
    return f'내 화면 {method} {path} → {result}'


def evil(method, path, result):
    return f'다른 사이트 {method} {path} → {result}'


def csrf403(path):
    return '403 ' + default_error(403, 'Forbidden', path)


APP = 'http://app.example'
EVIL = 'http://evil.example'
READ_YES = f' [허용 출처: {APP}, 쿠키 허용: true] 화면이 응답을 읽음: 예'
INVALID = '403 Invalid CORS request [허용 출처: 없음, 쿠키 허용: 없음] 화면이 응답을 읽음: 아니요'
PRE_OK = f'  사전 요청 OPTIONS {{}} → 200 (본문 없음) [허용 출처: {APP}, 쿠키 허용: true]'
PRE_302 = '  사전 요청 OPTIONS {} → 302 → /login [허용 출처: 없음, 쿠키 허용: 없음]\n  → 허락을 못 받아서 브라우저가 본 요청을 보내지 않아요'

C1 = '조심하세요. 세션 쿠키가 곧 로그인이에요. 쿠키를 가진 요청은 비밀번호 없이 통과해요.'
C2 = '조심하세요. 403이 귀찮다고 CSRF를 끄면, 다른 사이트가 내 쿠키로 글을 써요.'
C3 = '조심하세요. CSRF 보호는 GET을 검사하지 않아요. 상태를 바꾸는 일은 GET으로 받지 마세요.'
C4 = '조심하세요. 별표와 쿠키 허용은 함께 쓸 수 없어요. 앱이 시작하지 못해요.'
C5 = '조심하세요. 사전 요청에는 쿠키가 없어요. 로그인 검사보다 CORS가 먼저예요.'
C6 = '조심하세요. CORS는 다른 출처의 읽기를 정할 뿐이에요. 그림 태그의 GET은 막지 못해요.'

LESSON = java_lesson(
    key='spring-security-browser', folder='spring_security_browser', pilot='쿠', revision=1, **SPRING,
    origin='이슈 #27(#10 분할, 2026-12-06 오너 위임 결정) 수업 C로 새로 만든 Spring Security 세션·CSRF·CORS 선택 수업. 실제 브라우저의 CORS는 #31 수업(cors-origins)과 역할을 나눴어요. 옛 초안은 원본이 없어 쓰지 않았어요.',
    after='spring-security-authz', sequence_rationale=RATIONALE,
    title='세션·CSRF·CORS · 브라우저가 대신 보내는 것들',
    audience='Spring Security로 401·403과 Basic 로그인, 소유자 검사를 해 본 자바 학습자. 브라우저 화면이 서버에 요청을 보내는 앱을 만들려는 사람',
    prerequisites=['필터 체인 규칙과 로그인으로 401·403·200을 나눠 봤어요(인증 · 누구인지 모르면 401, 인가 · 누구인지 알아도 남의 글은 403).',
                   'HTTP 헤더(Cookie·Set-Cookie·Origin)와 출처(스킴·호스트·포트)를 읽을 수 있어요(HTTP 요청과 응답).'],
    objectives=['로그인 폼으로 한 번 로그인하면 세션 쿠키로 다음 요청이 통과하는 것을 확인해요.',
                '쿠키가 자동으로 실려 가는 탓에 생기는 CSRF를 토큰으로 막고, 상태를 바꾸는 요청을 GET으로 받지 않아요.',
                'CORS로 다른 출처의 화면이 쿠키와 함께 받은 응답을 읽을지 정하고, 쿠키 없는 사전 요청을 보안 필터 앞에서 처리해요.'],
    scope=['formLogin과 세션 쿠키(JSESSIONID·HttpOnly), CSRF 토큰(로그인 폼의 _csrf, X-CSRF-TOKEN 헤더)과 csrf().disable()의 위험, '
           'CSRF가 GET을 검사하지 않는 까닭, @CrossOrigin의 origins·allowCredentials, 별표(*)와 쿠키 허용, 사전 요청(OPTIONS)과 http.cors()'],
    out_of_scope=['JWT·OAuth', 'SameSite 쿠키 속성', '쿠키에 담는 CSRF 토큰(CookieCsrfTokenRepository)과 SPA 설정', '실제 브라우저에서 보는 CORS 오류(#31 수업 cors-origins)',
                  '세션 고정 공격과 동시 세션 제어', '로그아웃'],
    sources=[
        ('https://docs.spring.io/spring-security/reference/servlet/authentication/passwords/form.html',
         'formLogin은 GET /login에서 로그인 폼을 보여 주고 POST /login을 처리해요. 인증된 결과는 세션에 저장돼 다음 요청에서 쓰여요.',
         '공식 참조 문서예요. Basic 설정에서는 로그인 폼이 없어 이후 요청이 막히고, formLogin에서는 302와 HttpOnly 세션 쿠키 뒤 GET /me가 200인 것을 spring-boot-security 4.2.0(Spring Security 7.2.0) 실행으로 확인해요.'),
        ('https://docs.spring.io/spring-security/reference/servlet/exploits/csrf.html',
         'CSRF 보호는 기본으로 켜져 있고 POST·PUT·DELETE 같은 안전하지 않은 메서드에만 토큰을 요구해요. GET 같은 안전한 메서드는 상태를 바꾸지 않아야 해요.',
         '공식 참조 문서예요. 토큰 없는 다른 사이트의 POST가 403이고 메모가 그대로인 것, GET으로 받은 삭제는 토큰 없이 지워지는 것을 실행과 다시 읽은 목록으로 확인해요.'),
        ('https://docs.spring.io/spring-security/reference/servlet/integrations/cors.html',
         'CORS는 Spring Security보다 먼저 처리돼야 해요. 사전 요청에는 쿠키가 없어서 보안 필터가 먼저 받으면 인증되지 않은 요청으로 거절해요. http.cors()는 Spring MVC의 CORS 설정을 써요.',
         '공식 참조 문서예요. @CrossOrigin만 있으면 사전 요청이 302 /login이고, http.cors()를 더하면 200과 허용 헤더가 오는 것을 실행으로 확인해요.'),
        ('https://fetch.spec.whatwg.org/#cors-check',
         '쿠키를 함께 보낸 요청의 응답은 Access-Control-Allow-Origin이 요청 출처와 정확히 같고 Access-Control-Allow-Credentials가 true여야 읽을 수 있어요. 별표(*)는 허용되지 않아요.',
         'Fetch 표준이에요. 검사 코드는 이 규칙으로 「화면이 응답을 읽음」을 계산하고, 근거인 응답 헤더는 실제 서버 응답이에요. 스프링이 별표와 allowCredentials를 함께 쓰면 시작을 거부하는 것도 실행으로 확인해요.'),
    ],
    description='브라우저는 쿠키를 알아서 실어 보내요. 그 덕에 한 번 로그인하면 되지만, 다른 사이트가 보내게 만든 요청에도 쿠키가 실려요. 세션 쿠키, CSRF 토큰, CORS를 실제 응답과 다시 읽은 메모 목록으로 확인해요.',
    brief=('세션 쿠키, CSRF 토큰과 GET, CORS 허용 출처와 쿠키, 사전 요청을 다뤄요.',
           '다른 사이트가 보내게 만든 요청은 403이나 405로 막히고 메모는 그대로예요. http://app.example 화면은 사전 요청을 통과해 메모를 고쳐요.',
           ['세션 쿠키는 브라우저가 알아서 실어요.', 'CSRF 토큰은 다른 사이트가 알 수 없어요.', 'CORS는 다른 출처가 응답을 읽을지를 정해요.'],
           '모든 스텝을 spring-boot-web과 spring-boot-security 4.2.0 묶음으로 실행해요. 같은 프로그램 안의 검사 코드가 쿠키 저장소를 가진 브라우저를 흉내 내요. 실제 브라우저와 DB는 쓰지 않아요.',
           '내가 로그인한 브라우저로 다른 사이트를 열면, 그 사이트가 내 서버에 보낸 요청에도 내 쿠키가 실릴까요?'),
    representative=dict(slug='browser-challenge', expected_action='삭제 요청을 POST로만 받고, 보안 설정에 http.cors()를 더해요.',
                        acceptance='그림 태그의 GET 삭제는 지우지 못하고(405), http://app.example 화면의 PUT은 사전 요청 200 뒤 200이고 화면이 응답을 읽어요. 다시 읽은 목록이 맞아야 해요.',
                        reset='준비 코드와 입력으로 돌아가요.', narration='다른 사이트의 GET이 메모를 지우는 것을 보고 POST로 바꾼 뒤, 사전 요청이 302인 것을 보고 http.cors()를 더해요.'),
    chapters=[
        dict(title='쿠키가 알아서 실려 가요', objectives=['세션 쿠키로 로그인을 이어 가고, 쿠키가 자동으로 실리는 탓에 생기는 CSRF를 토큰과 메서드로 막아요.'],
             units=[
                 dict(title='한 번 로그인하고 쿠키로',
                      objectives=['로그인 폼으로 로그인하면 세션 쿠키가 생기고, 그 쿠키만으로 다음 요청이 통과하는 것을 확인해요.'],
                      premise='이 메모 앱은 브라우저 화면이 써요. 입력 한 줄이 브라우저가 보내는 요청이에요. 「로그인」 줄은 로그인 폼을 채워 보내고, 나머지 줄은 비밀번호 없이 쿠키만 실어요.',
                      steps=[
                          sec(slug='session-cookie', title='로그인 폼으로 로그인하고 쿠키로 다시 오세요',
                              objectives=['formLogin으로 로그인하면 세션 쿠키(JSESSIONID)가 생기고, 비밀번호 없는 다음 요청이 그 쿠키로 통과하는 것을 확인해요.'],
                              intro=['브라우저 화면은 로그인 폼으로 한 번 로그인하고, 그 뒤에는 비밀번호 없이 요청해요.',
                                     '그런데 지금 설정은 요청마다 비밀번호를 실어야 하는 Basic 방식이에요. 로그인 폼(/login)도 없어서 로그인이 안 돼요.'],
                              know='formLogin()은 GET /login에 로그인 폼을 띄우고 POST /login을 처리해요. 로그인에 성공하면 서버는 로그인 결과를 세션에 기억하고, 응답의 Set-Cookie로 세션 쿠키(JSESSIONID)를 줘요. 브라우저는 그 쿠키를 다음 요청마다 알아서 실어요.',
                              todo=[TODO_RUN_BEFORE + ' 로그인 줄과 GET /me의 결과를 확인하세요.',
                                    '`.httpBasic(Customizer.withDefaults())`를 `.formLogin(Customizer.withDefaults())`로 바꾸세요.',
                                    TODO_RUN_AFTER + ' 로그인 줄의 세션 쿠키와 GET /me를 확인하세요.', TODO_SUBMIT],
                              starter=S1_START, solution=S1_SOLUTION,
                              tests=[('로그인 alice sky123\nGET /me', LOGIN_OK.format('alice') + '\n' + mine('GET', '/me', '200 alice')),
                                     ('로그인 alice sky999\nGET /me', LOGIN_BAD.format('alice') + '\n' + mine('GET', '/me', '302 → /login')),
                                     ('로그인 bob sea456\nGET /me\nGET /memos', LOGIN_OK.format('bob') + '\n' + mine('GET', '/me', '200 bob') + '\n' + mine('GET', '/memos', '200 장보기, 운동'))],
                              success='로그인하면 302와 함께 세션 쿠키가 오고, 비밀번호 없는 GET /me가 200이에요.',
                              complexity=dict(prior='Basic 방식으로 요청마다 비밀번호를 보내 봤어요. Set-Cookie와 Cookie 헤더를 알아요.', new='formLogin과 세션 쿠키',
                                              changed='로그인 방법을 Basic에서 로그인 폼으로', evidence='로그인 실패와 GET /me 거절 → 세션 쿠키와 GET /me 200', lines=1),
                              narration=[
                                  ('say', '로그인 폼으로 로그인하고 쿠키로 다시 오는 문제예요.', 'text:로그인 폼으로 로그인하고 쿠키로 다시 오세요'),
                                  ('run',),
                                  ('say', '로그인이 거절됐어요. GET /me도 401이고요.', 'output'),
                                  ('say', 'Basic 방식엔 로그인 폼이 없거든요.', 'code:.httpBasic(Customizer.withDefaults())'),
                                  ('patch', *FIX1, '로그인 폼으로 로그인하게 바꿔요.'),
                                  ('run',),
                                  ('say', '로그인이 302로 끝났어요. 새 세션 쿠키도 받았죠.', 'output'),
                                  ('say', '그 뒤 GET /me는 비밀번호 없이 200 alice예요.', 'output'),
                                  ('say', '브라우저가 쿠키를 알아서 실었거든요.', 'text:브라우저는 그 쿠키를 다음 요청마다 알아서 실어요.'),
                                  ('say', C1, 'text:세션 쿠키(JSESSIONID)'),
                                  ('submit',)],
                              review={C1: '세션 쿠키가 비밀번호만큼 중요하다는 것을 놓치는 실수예요. 출력의 HttpOnly 표시와 비밀번호 없는 GET /me 200으로 짚고, 다음 스텝의 다른 사이트 요청이 같은 쿠키로 글을 쓰는 것을 실행으로 보여 줘요.'},
                              accepts=[([('            .formLogin(Customizer.withDefaults())', '            .formLogin(form -> {})')],
                                        '빈 설정 람다를 넘겨도 기본 로그인 폼이에요.')],
                              rejects=[([('            .formLogin(Customizer.withDefaults())', '            .httpBasic(Customizer.withDefaults()).formLogin(form -> form.loginPage("/signin"))')],
                                        '없는 화면(/signin)을 로그인 화면으로 정하면 로그인 폼을 받을 수 없어요.')]),
                      ]),
                 dict(title='다른 사이트가 보내게 만든 요청',
                      objectives=['토큰 없는 다른 사이트의 요청을 CSRF 보호로 거절하고, 상태를 바꾸는 요청을 GET으로 받지 않아요.'],
                      premise='alice가 로그인한 브라우저로 다른 사이트(http://evil.example)를 열었어요. 그 사이트에는 내 서버로 요청을 보내는 폼과 그림 태그가 숨어 있어요. 「공격」 줄이 그 요청이에요. 쿠키는 실리지만 토큰은 없어요.',
                      steps=[
                          sec(slug='csrf-token', title='꺼 둔 CSRF 보호를 다시 켜세요',
                              objectives=['CSRF 보호를 끄면 다른 사이트의 POST가 내 쿠키로 메모를 쓰는 것을 보고, 보호를 켜서 토큰 없는 요청을 403으로 거절해요.'],
                              intro=['예전 화면이 토큰 없이 POST를 보내다 403을 받자, 누군가 CSRF 보호를 꺼 버렸어요.',
                                     '이제 내 화면은 토큰을 함께 보내요. 꺼 둔 보호를 다시 켜서, 다른 사이트가 보낸 POST가 메모를 쓰지 못하게 하세요.'],
                              know='CSRF(사이트 간 요청 위조)는 다른 사이트가 내 브라우저를 시켜 내 서버에 요청을 보내는 공격이에요. 쿠키는 알아서 실려 가니 서버는 진짜 내 요청인지 몰라요. CSRF 보호는 내 화면만 아는 토큰을 요구해요. 토큰이 없거나 틀리면 403이에요.',
                              todo=[TODO_RUN_BEFORE + ' 다른 사이트의 POST 결과와 마지막 목록을 확인하세요.',
                                    '`.csrf(csrf -> csrf.disable())`와 그 위 주석을 지우세요.',
                                    TODO_RUN_AFTER + ' 두 POST의 상태 코드와 목록을 비교하세요.', TODO_SUBMIT],
                              starter=S2_START, solution=S2_SOLUTION,
                              tests=[('로그인 alice sky123\n공격 POST /memos 광고\nPOST /memos 요가\nGET /memos',
                                      LOGIN_OK.format('alice') + '\n' + evil('POST', '/memos', csrf403('/memos')) + '\n' + mine('POST', '/memos', '200 더했어요: 요가') + '\n' + mine('GET', '/memos', '200 장보기, 운동, 요가')),
                                     ('로그인 bob sea456\n공격 PUT /memos/1 광고\nGET /memos',
                                      LOGIN_OK.format('bob') + '\n' + evil('PUT', '/memos/1', csrf403('/memos/1')) + '\n' + mine('GET', '/memos', '200 장보기, 운동')),
                                     ('로그인 alice sky123\nPUT /memos/2 요가\n공격 POST /memos 광고\nGET /memos',
                                      LOGIN_OK.format('alice') + '\n' + mine('PUT', '/memos/2', '200 바꿨어요: 2 요가') + '\n' + evil('POST', '/memos', csrf403('/memos')) + '\n' + mine('GET', '/memos', '200 장보기, 요가'))],
                              success='다른 사이트의 POST는 403이고 목록에 광고가 없어요. 내 화면의 POST는 200이에요.',
                              complexity=dict(prior='로그인 폼과 세션 쿠키로 로그인을 이어 가 봤어요.', new='CSRF 공격과 CSRF 토큰',
                                              changed='CSRF 보호 끄기 줄 지우기', evidence='다른 사이트 POST 200과 광고 메모 → 403과 그대로인 목록', lines=2),
                              narration=[
                                  ('say', '꺼 둔 CSRF 보호를 다시 켜는 문제예요.', 'text:꺼 둔 CSRF 보호를 다시 켜세요'),
                                  ('run',),
                                  ('say', '다른 사이트의 POST가 200이에요. 목록에 광고가 생겼죠.', 'output'),
                                  ('say', '내 쿠키가 실려 갔으니 서버는 alice의 요청으로 알아요.', 'text:쿠키는 알아서 실려 가니 서버는 진짜 내 요청인지 몰라요.'),
                                  ('patch', *CSRF_FIX, 'CSRF 보호를 끄는 줄을 지워요.'),
                                  ('run',),
                                  ('say', '다른 사이트의 POST는 403이에요. 토큰이 없으니까요.', 'output'),
                                  ('say', '토큰을 실은 내 화면의 POST는 200이고, 광고는 없어요.', 'output'),
                                  ('say', C2, 'text:예전 화면이 토큰 없이 POST를 보내다 403을 받자, 누군가 CSRF 보호를 꺼 버렸어요.'),
                                  ('submit',)],
                              review={C2: '403을 없애려고 CSRF 보호를 끄는 실수예요. 시작 코드의 실행에서 다른 사이트의 POST가 광고 메모를 남기는 것과, 기록된 오답(/memos만 보호에서 빼기)이 같은 이유로 거절되는 것을 실행으로 확인해요.'},
                              accepts=[([('            .formLogin(Customizer.withDefaults());', '            .formLogin(Customizer.withDefaults())\n            .csrf(Customizer.withDefaults());')],
                                        'CSRF 보호를 기본 설정으로 적어 두어도 켜진 상태예요.')],
                              rejects=[([('            .formLogin(Customizer.withDefaults());', '            .formLogin(Customizer.withDefaults())\n            .csrf(csrf -> csrf.ignoringRequestMatchers("/memos"));')],
                                        '/memos만 보호에서 빼면 다른 사이트의 POST /memos가 그대로 통과해요.')]),
                          sec(slug='no-get-changes', title='메모를 지우는 요청을 GET으로 받지 마세요',
                              objectives=['CSRF 보호가 GET을 검사하지 않아 그림 태그의 GET이 메모를 지우는 것을 보고, 삭제를 POST로만 받아요.'],
                              intro=['CSRF 보호는 켜져 있어요. 그런데 다른 사이트의 그림 태그가 GET /memos/1/delete를 불러 메모를 지웠어요.',
                                     '삭제는 POST로만 받으세요. 내 화면은 토큰을 실은 POST로 지워요.'],
                              know='CSRF 보호는 GET·HEAD·OPTIONS처럼 상태를 바꾸지 않아야 하는 요청에는 토큰을 요구하지 않아요. 그래서 GET으로 상태를 바꾸면 보호를 받지 못해요. 그림 태그나 링크는 GET 요청을 보내요.',
                              todo=[TODO_RUN_BEFORE + ' 다른 사이트의 GET 결과와 목록을 확인하세요.',
                                    '`@GetMapping("/memos/{id}/delete")`를 `@PostMapping("/memos/{id}/delete")`로 바꾸세요.',
                                    TODO_RUN_AFTER, TODO_SUBMIT],
                              starter=S3_START, solution=S3_SOLUTION,
                              tests=[('로그인 alice sky123\n공격 GET /memos/1/delete\nGET /memos',
                                      LOGIN_OK.format('alice') + '\n' + evil('GET', '/memos/1/delete', '405 ' + default_error(405, 'Method Not Allowed', '/memos/1/delete')) + '\n' + mine('GET', '/memos', '200 장보기, 운동')),
                                     ('로그인 alice sky123\nPOST /memos/1/delete\n공격 POST /memos/1/delete\nGET /memos',
                                      LOGIN_OK.format('alice') + '\n' + mine('POST', '/memos/1/delete', '200 지웠어요: 장보기') + '\n' + evil('POST', '/memos/1/delete', csrf403('/memos/1/delete')) + '\n' + mine('GET', '/memos', '200 운동')),
                                     ('로그인 bob sea456\n공격 GET /memos/2/delete\nPOST /memos/2/delete\nGET /memos',
                                      LOGIN_OK.format('bob') + '\n' + evil('GET', '/memos/2/delete', '405 ' + default_error(405, 'Method Not Allowed', '/memos/2/delete')) + '\n' + mine('POST', '/memos/2/delete', '200 지웠어요: 운동') + '\n' + mine('GET', '/memos', '200 장보기'))],
                              success='다른 사이트의 GET은 지우지 못하고(405), 토큰을 실은 내 화면의 POST만 지워요.',
                              complexity=dict(prior='CSRF 보호가 토큰 없는 POST를 403으로 거절하는 것을 봤어요.', new='CSRF 보호를 받지 않는 GET과 안전한 메서드',
                                              changed='삭제 경로의 메서드를 GET에서 POST로', evidence='다른 사이트 GET 200과 지워진 메모 → 405와 그대로인 목록', lines=1),
                              narration=[
                                  ('say', '메모를 지우는 요청을 GET으로 받지 않는 문제예요.', 'text:메모를 지우는 요청을 GET으로 받지 마세요'),
                                  ('run',),
                                  ('say', '다른 사이트의 GET이 200이에요. 장보기가 지워졌죠.', 'output'),
                                  ('say', 'CSRF 보호가 켜져 있는데도요. 삭제가 GET이라서 그래요.', 'code:@GetMapping("/memos/{id}/delete")'),
                                  ('patch', *FIX3, '삭제를 POST로만 받아요.'),
                                  ('run',),
                                  ('say', '같은 GET이 이제 405예요. 목록은 그대로고요.', 'output'),
                                  ('say', C3, 'text:CSRF 보호는 GET·HEAD·OPTIONS처럼 상태를 바꾸지 않아야 하는 요청에는 토큰을 요구하지 않아요.'),
                                  ('submit',)],
                              review={C3: 'CSRF 보호가 모든 요청을 지킨다고 여기는 실수예요. 시작 코드의 실행과 기록된 오답(@RequestMapping으로 모든 메서드 받기)이 다른 사이트의 GET으로 메모를 지워 거절되는 것을 실행으로 확인해요.'},
                              accepts=[([('    @PostMapping("/memos/{id}/delete")', '    @RequestMapping(path = "/memos/{id}/delete", method = RequestMethod.POST)'),
                                         ('import org.springframework.web.bind.annotation.RequestBody;\n',
                                          'import org.springframework.web.bind.annotation.RequestBody;\nimport org.springframework.web.bind.annotation.RequestMapping;\nimport org.springframework.web.bind.annotation.RequestMethod;\n')],
                                        'RequestMapping에 POST 메서드를 정해도 같은 경로예요.')],
                              rejects=[([('    @PostMapping("/memos/{id}/delete")', '    @RequestMapping("/memos/{id}/delete")'),
                                         ('import org.springframework.web.bind.annotation.RequestBody;\n',
                                          'import org.springframework.web.bind.annotation.RequestBody;\nimport org.springframework.web.bind.annotation.RequestMapping;\n')],
                                        '메서드를 정하지 않은 RequestMapping은 GET도 받아서 그림 태그가 지워요.')]),
                      ]),
             ]),
        dict(title='다른 출처의 화면', objectives=['CORS로 다른 출처 화면이 응답을 읽을지 정하고, 사전 요청이 보안 필터에 막히지 않게 해요.'],
             units=[
                 dict(title='허용 출처와 사전 요청',
                      objectives=['허용 출처와 쿠키 허용을 정해 http://app.example 화면만 응답을 읽게 해요.',
                                  '쿠키 없는 사전 요청을 http.cors()로 로그인 검사보다 먼저 처리해요.'],
                      premise='메모 화면을 다른 서버(http://app.example)로 옮겼어요. 출처가 다르니 브라우저가 CORS 규칙을 적용해요. 「출처」 줄이 그 화면이 쿠키와 함께 보내는 요청이에요. 검사 코드는 응답 헤더를 보고 화면이 응답을 읽을 수 있는지 함께 출력해요.',
                      steps=[
                          sec(slug='cors-origin', title='app.example 화면만 쿠키와 함께 응답을 읽게 하세요',
                              objectives=['@CrossOrigin의 origins와 allowCredentials로 허용 출처를 정확히 정하고, 쿠키를 보낸 요청의 응답을 그 출처만 읽게 해요.'],
                              intro=['컨트롤러에 @CrossOrigin(origins = "*")가 붙어 있어요. 그런데 app.example 화면이 로그인 쿠키와 함께 받은 목록을 읽지 못해요.',
                                     'app.example 화면만 쿠키와 함께 받은 응답을 읽게 하세요. 다른 출처는 거절해요.'],
                              know='CORS(교차 출처 리소스 공유)는 다른 출처의 화면이 응답을 읽어도 되는지 서버가 헤더로 알리는 규칙이에요. 쿠키를 보낸 요청은 Access-Control-Allow-Origin이 그 출처와 정확히 같고, Access-Control-Allow-Credentials가 true여야 읽혀요. 별표(*)로는 안 돼요.',
                              todo=[TODO_RUN_BEFORE + ' 두 출처의 허용 출처와 「화면이 응답을 읽음」을 확인하세요.',
                                    '`@CrossOrigin(origins = "*")`를 `@CrossOrigin(origins = "http://app.example", allowCredentials = "true")`로 바꾸세요.',
                                    TODO_RUN_AFTER, TODO_SUBMIT],
                              starter=S4_START, solution=S4_SOLUTION,
                              tests=[(f'로그인 alice sky123\n출처 {APP} GET /memos\n출처 {EVIL} GET /memos',
                                      LOGIN_OK.format('alice') + f'\n{APP} 화면 GET /memos → 200 장보기, 운동' + READ_YES + f'\n{EVIL} 화면 GET /memos → ' + INVALID),
                                     (f'로그인 bob sea456\n출처 {APP} GET /me', LOGIN_OK.format('bob') + f'\n{APP} 화면 GET /me → 200 bob' + READ_YES),
                                     (f'로그인 alice sky123\n출처 http://app.example:8080 GET /me\nGET /me',
                                      LOGIN_OK.format('alice') + '\nhttp://app.example:8080 화면 GET /me → ' + INVALID + '\n' + mine('GET', '/me', '200 alice'))],
                              success='app.example 화면은 응답을 읽고(예), 다른 출처는 403 Invalid CORS request예요.',
                              complexity=dict(prior='세션 쿠키와 CSRF 토큰을 써 봤어요. 출처(스킴·호스트·포트)를 알아요.', new='CORS 허용 출처와 쿠키 허용',
                                              changed='@CrossOrigin의 origins와 allowCredentials', evidence='허용 출처 *와 읽음 아니요 → app.example과 읽음 예', lines=1),
                              narration=[
                                  ('say', 'app.example 화면만 쿠키와 함께 응답을 읽게 하는 문제예요.', 'text:app.example 화면만 쿠키와 함께 응답을 읽게 하세요'),
                                  ('run',),
                                  ('say', '응답은 200인데 허용 출처가 별표예요. 화면은 못 읽어요.', 'output'),
                                  ('say', 'evil.example 화면도 똑같이 200을 받았고요.', 'output'),
                                  ('say', '쿠키를 보낸 요청에는 별표가 통하지 않거든요.', 'text:별표(*)로는 안 돼요.'),
                                  ('patch', *FIX4, '허용 출처를 app.example로 정하고 쿠키를 허용해요.'),
                                  ('run',),
                                  ('say', 'app.example 화면은 이제 응답을 읽어요.', 'output'),
                                  ('say', 'evil.example은 403 Invalid CORS request예요. 스프링이 거절했죠.', 'output'),
                                  ('say', C4, 'code:allowCredentials = "true"'),
                                  ('submit',)],
                              review={C4: '별표와 쿠키 허용을 함께 쓰는 실수예요. 기록된 오답(origins = "*", allowCredentials = "true")이 앱 시작 실패로 거절되는 것을 실행으로 확인해요.'},
                              accepts=[([('@CrossOrigin(origins = "http://app.example", allowCredentials = "true")', '@CrossOrigin(originPatterns = "http://app.example", allowCredentials = "true")')],
                                        '패턴에 출처 하나를 그대로 적어도 같은 출처만 허용해요.')],
                              rejects=[([('@CrossOrigin(origins = "http://app.example", allowCredentials = "true")', '@CrossOrigin(origins = "*", allowCredentials = "true")')],
                                        '별표와 쿠키 허용은 함께 쓸 수 없어서 앱이 시작하지 못해요.'),
                                       ([('@CrossOrigin(origins = "http://app.example", allowCredentials = "true")', '@CrossOrigin(origins = "http://app.example")')],
                                        '쿠키 허용이 없으면 쿠키를 보낸 요청의 응답을 화면이 읽지 못해요.')]),
                          sec(slug='cors-preflight', title='app.example 화면의 수정 요청이 사전 요청을 통과하게 하세요', start=START_PREV,
                              objectives=['쿠키 없는 사전 요청이 로그인 검사에 막혀 302가 되는 것을 보고, http.cors()로 보안 필터 앞에서 CORS를 처리해요.'],
                              intro=['app.example 화면이 1번 메모 제목을 바꾸려고 PUT을 보내요. 그 전에 브라우저가 사전 요청(OPTIONS)으로 허락을 물어요.',
                                     '그런데 사전 요청이 로그인 화면으로 보내져서(302) 본 요청이 나가지 않아요. 사전 요청이 통과하게 하세요.'],
                              know='GET이 아니거나 특별한 헤더(X-CSRF-TOKEN)를 붙인 요청은 브라우저가 먼저 사전 요청을 보내요. 사전 요청에는 쿠키가 없어요. http.cors()를 더하면 보안 필터 체인이 로그인 검사보다 먼저 @CrossOrigin 설정으로 사전 요청에 답해요.',
                              todo=[TODO_RUN_BEFORE + ' 사전 요청의 상태 코드와 목록을 확인하세요.',
                                    '`.formLogin(Customizer.withDefaults())` 아래에 `.cors(Customizer.withDefaults())`를 더하세요.',
                                    TODO_RUN_AFTER, TODO_SUBMIT],
                              starter=S5_START, solution=S5_SOLUTION,
                              tests=[(f'로그인 alice sky123\n출처 {APP} PUT /memos/1 요가\nGET /memos',
                                      LOGIN_OK.format('alice') + '\n' + PRE_OK.format('/memos/1') + f'\n{APP} 화면 PUT /memos/1 → 200 바꿨어요: 1 요가' + READ_YES + '\n' + mine('GET', '/memos', '200 요가, 운동')),
                                     (f'로그인 bob sea456\n출처 {APP} POST /memos 독서\n출처 {EVIL} PUT /memos/1 광고\nGET /memos',
                                      LOGIN_OK.format('bob') + '\n' + PRE_OK.format('/memos') + f'\n{APP} 화면 POST /memos → 200 더했어요: 독서' + READ_YES
                                      + f'\n  사전 요청 OPTIONS /memos/1 → 403 Invalid CORS request [허용 출처: 없음, 쿠키 허용: 없음]\n  → 허락을 못 받아서 브라우저가 본 요청을 보내지 않아요\n'
                                      + mine('GET', '/memos', '200 장보기, 운동, 독서')),
                                     (f'출처 {APP} PUT /memos/2 요가\nGET /memos',
                                      PRE_OK.format('/memos/2') + f'\n{APP} 화면 PUT /memos/2 → 302 → /login [허용 출처: 없음, 쿠키 허용: 없음] 화면이 응답을 읽음: 아니요\n'
                                      + mine('GET', '/memos', '302 → /login'))],
                              success='사전 요청이 200이고, app.example 화면의 PUT이 메모를 바꿔요. 로그인 전 요청은 여전히 막혀요.',
                              complexity=dict(prior='@CrossOrigin으로 허용 출처와 쿠키 허용을 정해 봤어요.', new='사전 요청(OPTIONS)과 http.cors()',
                                              changed='보안 설정에 cors 한 줄', evidence='사전 요청 302와 그대로인 목록 → 사전 요청 200과 바뀐 메모', lines=1),
                              narration=[
                                  ('say', 'app.example 화면의 수정 요청이 사전 요청을 통과하게 하는 문제예요.', 'text:app.example 화면의 수정 요청이 사전 요청을 통과하게 하세요'),
                                  ('run',),
                                  ('say', '사전 요청이 302로 로그인 화면에 보내졌어요. 본 요청은 안 나갔죠.', 'output'),
                                  ('say', '사전 요청에는 쿠키가 없어서 로그인 검사에 걸렸어요.', 'text:사전 요청에는 쿠키가 없어요.'),
                                  ('patch', *FIX5, '보안 필터가 CORS부터 처리하게 해요.'),
                                  ('run',),
                                  ('say', '사전 요청이 200이에요. PUT이 나가 제목이 요가로 바뀌었어요.', 'output'),
                                  ('say', C5, 'code:.cors(Customizer.withDefaults())'),
                                  ('submit',)],
                              review={C5: '사전 요청도 쿠키를 싣는다고 여기는 실수예요. 시작 코드의 302와, 기록된 오답(모든 요청 permitAll)이 로그인 전 PUT까지 통과시켜 거절되는 것을 실행으로 확인해요.'},
                              accepts=[([('                // 모든 요청은 로그인한 사람만 통과해요.\n                .anyRequest().authenticated())',
                                          '                // 사전 요청(OPTIONS)은 쿠키가 없으니 로그인 검사 없이 통과시켜요. CORS 판단은 @CrossOrigin이 해요.\n'
                                          '                .requestMatchers(HttpMethod.OPTIONS, "/**").permitAll()\n'
                                          '                // 모든 요청은 로그인한 사람만 통과해요.\n                .anyRequest().authenticated())'),
                                         (CORS_ON, ''),
                                         ('import org.springframework.context.annotation.Configuration;\n',
                                          'import org.springframework.context.annotation.Configuration;\nimport org.springframework.http.HttpMethod;\n')],
                                        '사전 요청만 로그인 검사에서 빼도, CORS 판단은 @CrossOrigin이 해서 같은 결과예요.')],
                              rejects=[([('                .anyRequest().authenticated())', '                .anyRequest().permitAll())'), (CORS_ON, '')],
                                        '모든 요청을 열면 사전 요청은 통과하지만 로그인 전 PUT까지 메모를 바꿔요.')]),
                          sec(slug='browser-challenge', title='그림 태그의 삭제를 막고 app.example 화면의 수정을 통과시키세요',
                              objectives=['CSRF 보호가 검사하지 않는 GET 삭제와 보안 필터에 막힌 사전 요청을 함께 찾아 고쳐요.'],
                              intro=['새 동료가 정리하다 두 군데를 망가뜨렸어요. 다른 사이트의 그림 태그가 메모를 지우고, app.example 화면의 수정은 나가지 않아요.',
                                     '그림 태그의 GET은 지우지 못하고, app.example 화면의 PUT은 사전 요청을 통과해 메모를 바꿔야 해요.'],
                              know='고칠 곳은 두 군데예요. 앞의 스텝에서 본 「CSRF는 GET을 검사하지 않음」과 「사전 요청에는 쿠키가 없음」을 단서로 써요.',
                              todo=[TODO_RUN_BEFORE + ' 다른 사이트의 GET, 사전 요청, 목록을 확인하세요.',
                                    '삭제 경로를 `@PostMapping`으로 바꾸세요.',
                                    '보안 설정에 `.cors(Customizer.withDefaults())`를 더하세요.',
                                    TODO_RUN_AFTER, TODO_SUBMIT],
                              starter=S6_START, solution=S6_SOLUTION,
                              tests=[(f'로그인 alice sky123\n공격 GET /memos/1/delete\n출처 {APP} PUT /memos/2 요가\nGET /memos',
                                      LOGIN_OK.format('alice') + '\n' + evil('GET', '/memos/1/delete', '405 ' + default_error(405, 'Method Not Allowed', '/memos/1/delete')) + '\n'
                                      + PRE_OK.format('/memos/2') + f'\n{APP} 화면 PUT /memos/2 → 200 바꿨어요: 2 요가' + READ_YES + '\n' + mine('GET', '/memos', '200 장보기, 요가')),
                                     ('로그인 bob sea456\n공격 GET /memos/2/delete\nPOST /memos/1/delete\nGET /memos',
                                      LOGIN_OK.format('bob') + '\n' + evil('GET', '/memos/2/delete', '405 ' + default_error(405, 'Method Not Allowed', '/memos/2/delete')) + '\n'
                                      + mine('POST', '/memos/1/delete', '200 지웠어요: 장보기') + '\n' + mine('GET', '/memos', '200 운동')),
                                     (f'로그인 alice sky123\n출처 {APP} POST /memos/1/delete\n공격 POST /memos/2/delete\nGET /memos',
                                      LOGIN_OK.format('alice') + '\n' + PRE_OK.format('/memos/1/delete') + f'\n{APP} 화면 POST /memos/1/delete → 200 지웠어요: 장보기' + READ_YES + '\n'
                                      + evil('POST', '/memos/2/delete', csrf403('/memos/2/delete')) + '\n' + mine('GET', '/memos', '200 운동'))],
                              success='그림 태그의 GET은 405이고, app.example 화면의 PUT은 사전 요청 200 뒤 메모를 바꿔요.',
                              complexity=dict(prior='CSRF와 GET, @CrossOrigin과 사전 요청을 하나씩 봤어요.', new='CSRF와 CORS가 각각 막는 것 구별하기',
                                              changed='삭제 경로의 메서드와 보안 설정의 cors', evidence='GET 삭제 200과 사전 요청 302 → 405와 사전 요청 200', lines=2),
                              narration=[
                                  ('say', '그림 태그의 삭제를 막고 app.example 화면의 수정을 통과시키는 도전이에요.', 'text:그림 태그의 삭제를 막고 app.example 화면의 수정을 통과시키세요'),
                                  ('run',),
                                  ('say', '그림 태그의 GET이 장보기를 지웠어요. 사전 요청은 302고요.', 'output'),
                                  ('say', '삭제가 GET이에요. CSRF 보호를 받지 못하죠.', 'code:@GetMapping("/memos/{id}/delete")'),
                                  ('patch', *FIX6A, '삭제를 POST로만 받아요.'),
                                  ('run',),
                                  ('say', 'GET은 405로 막혔어요. 그래도 사전 요청은 여전히 302예요.', 'output'),
                                  ('patch', *FIX6B, '보안 필터가 CORS부터 처리하게 해요.'),
                                  ('run',),
                                  ('say', '사전 요청이 200이고, 2번 메모가 요가로 바뀌었어요.', 'output'),
                                  ('say', C6, 'code:@CrossOrigin(origins = "http://app.example", allowCredentials = "true")'),
                                  ('submit',)],
                              review={C6: 'CORS 설정이 모든 다른 사이트 요청을 막는다고 여기는 실수예요. 기록된 오답(cors만 더함)이 Origin 없는 그림 태그의 GET으로 메모가 지워져 거절되는 것을 실행으로 확인해요.'},
                              accepts=[([('    @PostMapping("/memos/{id}/delete")', '    @RequestMapping(path = "/memos/{id}/delete", method = RequestMethod.POST)'),
                                         ('import org.springframework.web.bind.annotation.RequestBody;\n',
                                          'import org.springframework.web.bind.annotation.RequestBody;\nimport org.springframework.web.bind.annotation.RequestMapping;\nimport org.springframework.web.bind.annotation.RequestMethod;\n')],
                                        'RequestMapping에 POST 메서드를 정해도 같은 경로예요.')],
                              rejects=[([(DELETE_POST, DELETE_GET.replace('고칠 곳:', '고칠 곳 1:'))], 'cors만 더하면 Origin이 없는 그림 태그의 GET이 메모를 지워요.'),
                                       ([(CORS_ON, '')], 'GET만 고치면 사전 요청이 여전히 302라 수정이 나가지 않아요.')]),
                      ]),
             ]),
    ],
)
LESSON.update(
    openings=['이 수업에서는 브라우저가 알아서 실어 보내는 쿠키와, 그 탓에 생기는 일을 봐요.',
              '로그인 폼과 세션 쿠키부터 시작해요. 그다음 다른 사이트가 보내게 만든 요청을 CSRF 토큰으로 막고, 다른 출처 화면의 CORS를 확인해요.'],
    sequence_prerequisites=['spring-security-authz', 'network-http'],
    challenge_reason='GET 삭제와 사전 요청을 함께 고치는 마지막 문제를 실제 HTTP 상태 코드(405·200), 실제 CORS 응답 헤더, 다시 읽은 메모 목록으로 채점해요.')
