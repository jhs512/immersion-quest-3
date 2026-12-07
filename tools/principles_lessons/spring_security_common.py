"""Spring Security 수업(이슈 #27) 공용 조각: spring-boot-web + spring-boot-security 묶음 스텝과 같은 JVM 검사 코드.

검사 코드는 Main.java 아래에 두고 학습자는 고치지 않아요. 실행 환경이 server.port=0과
server.address=127.0.0.1을 주므로 앱은 빈 포트에서 열려요. 검사 코드는 그 실제 포트로
java.net.http.HttpClient 요청을 보내고 상태 코드와 본문을 한 줄로 출력해요.

- CHECK_BASIC(수업 A·B): 한 줄이 요청 하나. 맨 앞 「이름:비밀번호」가 있으면 Basic 헤더를 실어요.
- CHECK_BROWSER(수업 C): 브라우저 하나를 흉내 내요. 쿠키 저장소를 두고, 로그인 폼·내 화면의 요청(CSRF 토큰)·
  다른 사이트의 요청(쿠키만, 토큰 없음)·다른 출처 화면의 요청(사전 요청 뒤 본 요청)을 보내요.
"""
from common import START_NEW

SECURE = ['spring-boot-web', 'spring-boot-security']
ADDED_ON = '2026-12-07'
APPROVAL = dict(
    status='approved', mode='delegated_scope', by='오너의 위임 결정(2026-12-06, 이슈 #10 분할 계획 6절)',
    evidence='2026-12-06 오너 결정: #10을 하위 이슈 #21~#34로 나누고 「사람 검토 없이 위임 진행. 검증은 실제 실행 근거로 보고」. '
             '#27 범위(인증 401 → 인가 403과 소유자 → 세션·CSRF·CORS, 옛 초안 원본이 없어 새로 작성)로 만든 수업이에요. '
             '이 PRD와 문제 내용을 사람이 개별 검토했다고 주장하지 않아요.')
SPRING = dict(category='spring', category_title='Spring', track=None,
              category_evidence='스프링 부트 웹 앱에 Spring Security 필터 체인을 더해 인증·인가·브라우저 보안을 다루는 Spring 수업이에요. Spring Boot 웹 수업과 같은 분류에 들어가요.',
              track_evidence='트랙 없음: 새 수업의 트랙(필수·고급)은 사용자 승인 없이 정하지 않아요.',
              added_on=ADDED_ON, approval=APPROVAL,
              decided_by='오너 위임: 2026-12-06 #10 분할 계획 결정(자리와 분류는 작성자 판단)')
RATIONALE = ('spring_security_rationale',
             'Spring Security 세 수업(spring-security-authn → spring-security-authz → spring-security-browser)은 Spring Boot 웹 두 수업(spring-rest-validation) 바로 뒤에 둔다. '
             'A의 선수는 입력 검증과 필터(spring-rest-validation), 비밀번호 저장(password-and-signatures)이다. B는 A, C는 A·B와 HTTP 요청과 응답(network-http)이 선수다. '
             'spring-boot-web + spring-boot-security 묶음만 쓰고 DB는 쓰지 않는다(2026-12-07 #27). 기존 수업의 상대 순서와 선수 관계는 유지한다.')


def sec(**fields):
    fields.setdefault('language', 'java_libraries')
    fields.setdefault('libraries', SECURE)
    fields.setdefault('start', START_NEW)
    return fields


PORT_LINE = '            int port = Integer.parseInt(context.getEnvironment().getProperty("local.server.port"));\n'

# 수업 A·B: 입력 한 줄이 「[이름:비밀번호] 메서드 경로 [본문]」 요청 하나예요.
CHECK_BASIC = r"""
// 검사 코드예요. 고치지 않아요.
// 입력 한 줄이 요청 하나예요. 예: GET /memos, alice:sky123 GET /memos, bob:sea456 PUT /memos/1 새 제목
// 맨 앞에 「이름:비밀번호」가 있으면 그 사람의 로그인 정보를 함께 보내요(Basic 방식). 없으면 익명이에요.
// 앱이 연 포트로 실제 HTTP 요청을 보내고, 누가 보낸 요청인지와 상태 코드·본문을 한 줄로 출력해요.
class Check {
    static void send(int port) throws Exception {
        HttpClient client = HttpClient.newHttpClient();
        Scanner in = new Scanner(System.in);
        while (in.hasNextLine()) {
            String line = in.nextLine().trim();
            if (line.isEmpty()) continue;
            String who = "익명";
            HttpRequest.Builder request = HttpRequest.newBuilder();
            String first = line.split(" ", 2)[0];
            if (first.contains(":")) {
                who = first.substring(0, first.indexOf(':'));
                // Basic 방식: 「이름:비밀번호」를 Base64 글자로 바꿔 Authorization 헤더에 실어요.
                String login = Base64.getEncoder().encodeToString(first.getBytes(StandardCharsets.UTF_8));
                request.header("Authorization", "Basic " + login);
                line = line.substring(first.length()).trim();
            }
            String[] parts = line.split(" ", 3);
            request.uri(URI.create("http://127.0.0.1:" + port + parts[1]));
            if (parts.length == 3) {
                // 본문이 있으면 글자(text/plain)로 보내요.
                request.header("Content-Type", "text/plain;charset=UTF-8").method(parts[0], HttpRequest.BodyPublishers.ofString(parts[2]));
            } else {
                request.method(parts[0], HttpRequest.BodyPublishers.noBody());
            }
            HttpResponse<String> response = client.send(request.build(), HttpResponse.BodyHandlers.ofString());
            // 스프링 부트 기본 오류 본문의 시각(timestamp)은 실행마다 달라서 …로 가려요.
            String body = response.body().replaceAll("\"timestamp\":\"[^\"]*\"", "\"timestamp\":\"…\"");
            // 401 응답의 WWW-Authenticate 헤더는 「어떤 방식으로 로그인하라」는 안내예요. 방식 이름만 보여 줘요.
            String ask = response.headers().firstValue("WWW-Authenticate").map(v -> " [로그인 요청: " + v.split(" ")[0] + "]").orElse("");
            System.out.println(who + " " + parts[0] + " " + parts[1] + " → " + response.statusCode() + " "
                    + (body.isEmpty() ? "(본문 없음)" : body) + ask);
        }
    }

    // 사용자 저장소에 실제로 저장된 비밀번호 값을 출력해요. BCrypt 해시(솔트 포함 53자)는 실행마다 달라서 줄여 보여 줘요.
    static void stored(UserDetailsService users, String... names) {
        for (String name : names) {
            String value = users.loadUserByUsername(name).getPassword();
            System.out.println(name + " 저장값: " + value.replaceAll("\\$2([aby])\\$(\\d\\d)\\$[./A-Za-z0-9]{53}", "\\$2$1\\$$2\\$(솔트와 해시 53자)"));
        }
    }
}
"""

BASIC_IMPORTS = """import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.nio.charset.StandardCharsets;
import java.util.Base64;
import java.util.Scanner;
"""

MAIN = """
// 스프링 부트 앱의 시작점이에요. 같은 패키지(app)의 설정과 컨트롤러를 찾아 등록해요.
@SpringBootApplication
public class Main {
    public static void main(String[] args) throws Exception {
        // 내장 웹 서버(톰캣)를 띄워요. try가 끝나면 서버도 닫혀요.
        try (var context = SpringApplication.run(Main.class, args)) {
            // 서버가 실제로 연 포트예요. 실행 환경이 빈 포트를 골라 줘요.
""" + PORT_LINE + """            Check.send(port);
        }
    }
}
"""

MAIN_STORED = """
// 스프링 부트 앱의 시작점이에요. 같은 패키지(app)의 설정과 컨트롤러를 찾아 등록해요.
@SpringBootApplication
public class Main {
    public static void main(String[] args) throws Exception {
        // 내장 웹 서버(톰캣)를 띄워요. try가 끝나면 서버도 닫혀요.
        try (var context = SpringApplication.run(Main.class, args)) {
            // 사용자 저장소에 비밀번호가 어떤 값으로 저장됐는지 먼저 출력해요.
            Check.stored(context.getBean(UserDetailsService.class), "alice", "bob");
            // 서버가 실제로 연 포트예요. 실행 환경이 빈 포트를 골라 줘요.
""" + PORT_LINE + """            Check.send(port);
        }
    }
}
"""


def default_error(status, error, path):
    """Spring Boot's default error body as the check prints it (timestamp hidden)."""
    return f'{{"timestamp":"…","status":{status},"error":"{error}","path":"{path}"}}'
