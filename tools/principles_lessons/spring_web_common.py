"""Spring Boot 웹 수업(이슈 #24) 공용 조각: spring-boot-web 묶음 스텝과 같은 JVM 검사 코드.

검사 코드는 Main.java 아래에 두고 학습자는 고치지 않아요. 실행 환경이 server.port=0과
server.address=127.0.0.1을 주므로 앱은 빈 포트에서 열려요. 검사 코드는 그 실제 포트로
java.net.http.HttpClient 요청을 보내고 상태 코드·Content-Type 헤더·본문을 한 줄로 출력해요.
"""
from common import START_NEW

WEB = ['spring-boot-web']


def web(**fields):
    fields.setdefault('language', 'java_libraries')
    fields.setdefault('libraries', WEB)
    fields.setdefault('start', START_NEW)
    return fields


PORT_LINE = '            int port = Integer.parseInt(context.getEnvironment().getProperty("local.server.port"));\n'

# 수업 A: 입력 한 줄이 GET 요청 하나(경로만)예요.
CHECK_GET = """
// 검사 코드예요. 고치지 않아요.
// 입력 한 줄이 GET 요청 하나예요(예: /hello). 앱이 연 포트로 실제 HTTP 요청을 보내고
// 상태 코드, Content-Type 헤더, 본문을 한 줄로 출력해요.
class Check {
    static void send(int port) throws Exception {
        HttpClient client = HttpClient.newHttpClient();
        Scanner in = new Scanner(System.in);
        while (in.hasNextLine()) {
            String path = in.nextLine().trim();
            if (path.isEmpty()) continue;
            HttpRequest request = HttpRequest.newBuilder(URI.create("http://127.0.0.1:" + port + path)).GET().build();
            HttpResponse<String> response = client.send(request, HttpResponse.BodyHandlers.ofString());
            String type = response.headers().firstValue("Content-Type").orElse("-");
            // 스프링 부트 기본 오류 본문의 시각(timestamp)은 실행마다 달라서 …로 가려요.
            String body = response.body().replaceAll("\\"timestamp\\":\\"[^\\"]*\\"", "\\"timestamp\\":\\"…\\"");
            System.out.println(response.statusCode() + " " + type + " " + (body.isEmpty() ? "(본문 없음)" : body));
        }
    }
}
"""

# 수업 B: 입력 한 줄이 「메서드 경로 [JSON 본문]」 요청 하나예요.
CHECK_ANY = """
// 검사 코드예요. 고치지 않아요.
// 입력 한 줄이 요청 하나예요(예: GET /memos/1, POST /memos {"title":"요가"}).
// 앱이 연 포트로 실제 HTTP 요청을 보내고 상태 코드, Content-Type 헤더, 본문을 한 줄로 출력해요.
class Check {
    static void send(int port) throws Exception {
        HttpClient client = HttpClient.newHttpClient();
        Scanner in = new Scanner(System.in);
        while (in.hasNextLine()) {
            String[] parts = in.nextLine().trim().split(" ", 3);
            if (parts.length < 2) continue;
            HttpRequest.Builder request = HttpRequest.newBuilder(URI.create("http://127.0.0.1:" + port + parts[1]));
            if (parts.length == 3) {
                // 본문이 있으면 JSON이라고 알리고 함께 보내요.
                request.header("Content-Type", "application/json").method(parts[0], HttpRequest.BodyPublishers.ofString(parts[2]));
            } else {
                request.method(parts[0], HttpRequest.BodyPublishers.noBody());
            }
            HttpResponse<String> response = client.send(request.build(), HttpResponse.BodyHandlers.ofString());
            String type = response.headers().firstValue("Content-Type").orElse("-");
            // 스프링 부트 기본 오류 본문의 시각(timestamp)은 실행마다 달라서 …로 가려요.
            String body = response.body().replaceAll("\\"timestamp\\":\\"[^\\"]*\\"", "\\"timestamp\\":\\"…\\"");
            System.out.println(response.statusCode() + " " + type + " " + (body.isEmpty() ? "(본문 없음)" : body));
        }
    }
}
"""

MAIN = """
// 스프링 부트 앱의 시작점이에요. 같은 패키지(app)의 컨트롤러를 찾아 등록해요.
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


def default_error(status, error, path):
    """Spring Boot's default error body as the check prints it (timestamp hidden)."""
    return (f'{status} application/json {{"timestamp":"…","status":{status},"error":"{error}","path":"{path}"}}')
