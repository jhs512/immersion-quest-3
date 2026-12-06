"""X1 HTTP 심화(이슈 #31 수업 A): 연결 재사용(keep-alive) → Connection: close → ETag·If-None-Match·304 → Cache-Control.

JDK 25 단일 파일 하나가 루프백 빈 포트에 com.sun.net.httpserver.HttpServer를 띄우고, 같은 프로그램의
java.net.http.HttpClient가 요청을 보내요. 기존 `java` 런타임으로 채점하므로 앱 릴리스가 필요 없어요.
시간은 실제 시계 대신 입력의 「초」를 써서 출력이 늘 같아요.
"""
from common import START_NEW, TODO_RUN_BEFORE, TODO_RUN_AFTER, TODO_SUBMIT, java_lesson

ADDED_ON = '2026-12-07'
APPROVAL = dict(
    status='approved', mode='delegated_scope', by='오너의 위임 결정(2026-12-06, 이슈 #10 분할 계획 6절)',
    evidence='2026-12-06 오너 결정: #10을 하위 이슈 #21~#34로 나누고 「사람 검토 없이 위임 진행. 검증은 실제 실행 근거로 보고」. '
             '#31 수업 A 범위(연결 재사용·Connection: close·ETag/304·Cache-Control, JDK만)로 만든 수업이에요. '
             '이 PRD와 문제 내용을 사람이 개별 검토했다고 주장하지 않아요.')


def step(**fields):
    fields.setdefault('language', 'java')
    return fields


# ---------------------------------------------------------------- chapter 1: 연결 재사용
CONN_IMPORTS = """import com.sun.net.httpserver.HttpServer;
import java.net.InetAddress;
import java.net.InetSocketAddress;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.nio.charset.StandardCharsets;
import java.util.LinkedHashMap;
import java.util.Map;
import java.util.Scanner;
"""

S1_START = CONN_IMPORTS + """
// 한 프로그램 안에서 서버와 클라이언트를 함께 띄워요. 서버는 루프백(127.0.0.1)의 빈 포트에서 기다려요.
class Main {
    public static void main(String[] args) throws Exception {
        Scanner in = new Scanner(System.in);
        int count = in.nextInt();
        // 서버가 본 TCP 연결: 클라이언트 쪽 포트 → 연결 번호. 포트가 같으면 같은 연결이에요.
        Map<Integer, Integer> connections = new LinkedHashMap<>();
        HttpServer server = HttpServer.create(new InetSocketAddress(InetAddress.getLoopbackAddress(), 0), 0);
        server.createContext("/", exchange -> {
            int port = exchange.getRemoteAddress().getPort();
            int number = connections.computeIfAbsent(port, p -> connections.size() + 1);
            byte[] body = ("연결 #" + number).getBytes(StandardCharsets.UTF_8);
            exchange.sendResponseHeaders(200, body.length);
            exchange.getResponseBody().write(body);
            exchange.close();
        });
        server.start();
        // try-finally: 요청 중에 오류가 나도 서버를 멈춰 프로그램이 끝나요.
        try {
            URI uri = URI.create("http://127.0.0.1:" + server.getAddress().getPort() + "/");
            for (int i = 1; i <= count; i++) {
                // 고칠 곳: 요청마다 새 클라이언트를 만들어요.
                HttpClient client = HttpClient.newBuilder().version(HttpClient.Version.HTTP_1_1).build();
                HttpResponse<String> response = client.send(HttpRequest.newBuilder(uri).build(), HttpResponse.BodyHandlers.ofString());
                System.out.println("요청 " + i + ": " + response.statusCode() + " " + response.body());
            }
        } finally {
            server.stop(0);
        }
        System.out.println("연결 수 " + connections.size());
    }
}
"""
FIX1 = ("""        for (int i = 1; i <= count; i++) {
                // 고칠 곳: 요청마다 새 클라이언트를 만들어요.
                HttpClient client = HttpClient.newBuilder().version(HttpClient.Version.HTTP_1_1).build();
""", """        // 클라이언트 하나를 반복문 밖에서 만들어요. 응답이 끝난 연결을 보관했다가 다음 요청에 다시 써요.
            HttpClient client = HttpClient.newBuilder().version(HttpClient.Version.HTTP_1_1).build();
            for (int i = 1; i <= count; i++) {
""")
S1_SOLUTION = S1_START.replace(*FIX1)

S2_START = CONN_IMPORTS + """
// 서버를 점검하려고 내리기 전이에요. 점검 중에는 클라이언트가 연결을 붙잡고 있지 않게 해야 해요.
class Main {
    public static void main(String[] args) throws Exception {
        Scanner in = new Scanner(System.in);
        boolean draining = in.next().equals("점검");
        int count = in.nextInt();
        // 서버가 본 TCP 연결: 클라이언트 쪽 포트 → 연결 번호
        Map<Integer, Integer> connections = new LinkedHashMap<>();
        HttpServer server = HttpServer.create(new InetSocketAddress(InetAddress.getLoopbackAddress(), 0), 0);
        server.createContext("/", exchange -> {
            int port = exchange.getRemoteAddress().getPort();
            int number = connections.computeIfAbsent(port, p -> connections.size() + 1);
            byte[] body = ("연결 #" + number).getBytes(StandardCharsets.UTF_8);
            if (draining) {
                // 고칠 곳: 이 응답을 보낸 뒤 연결을 닫는다고 알려요.
            }
            exchange.sendResponseHeaders(200, body.length);
            exchange.getResponseBody().write(body);
            exchange.close();
        });
        server.start();
        // try-finally: 요청 중에 오류가 나도 서버를 멈춰 프로그램이 끝나요.
        try {
            URI uri = URI.create("http://127.0.0.1:" + server.getAddress().getPort() + "/");
            // 클라이언트는 하나예요. 앞 스텝처럼 연결을 다시 쓰려고 해요.
            HttpClient client = HttpClient.newBuilder().version(HttpClient.Version.HTTP_1_1).build();
            for (int i = 1; i <= count; i++) {
                HttpResponse<String> response = client.send(HttpRequest.newBuilder(uri).build(), HttpResponse.BodyHandlers.ofString());
                String connection = response.headers().firstValue("Connection").orElse("없음");
                System.out.println("요청 " + i + ": " + response.body() + " · Connection " + connection);
            }
        } finally {
            server.stop(0);
        }
        System.out.println("연결 수 " + connections.size());
    }
}
"""
FIX2 = ("""                // 고칠 곳: 이 응답을 보낸 뒤 연결을 닫는다고 알려요.
""", """                // 응답 헤더 Connection: close는 「이 응답 뒤에 연결을 닫아요」라는 뜻이에요. 클라이언트는 다음 요청에 새 연결을 열어요.
                exchange.getResponseHeaders().set("Connection", "close");
""")
S2_SOLUTION = S2_START.replace(*FIX2)

# ---------------------------------------------------------------- chapter 2: ETag와 304
DOC_IMPORTS = """import com.sun.net.httpserver.HttpExchange;
import com.sun.net.httpserver.HttpServer;
import java.io.IOException;
import java.net.InetAddress;
import java.net.InetSocketAddress;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.nio.charset.StandardCharsets;
import java.util.Scanner;
"""

DOC_STATE = """    // 서버의 문서와 판(버전)이에요. 문서를 고칠 때마다 판이 1 올라요.
    // volatile: 서버 스레드와 main이 함께 읽고 써서 바뀐 값을 바로 보게 해요.
    static volatile String doc = "초안";
    static volatile int version = 1;
    // 서버가 지금까지 보낸 본문 바이트 수
    static volatile int sentBytes = 0;
"""

SERVE_BODY = """        byte[] body = doc.getBytes(StandardCharsets.UTF_8);
        sentBytes += body.length;
        exchange.sendResponseHeaders(200, body.length);
        exchange.getResponseBody().write(body);
        exchange.close();
    }
"""

SERVE_304 = """    // 서버: 문서를 주고, 지금 판을 ETag로 알려요.
    static void serve(HttpExchange exchange) throws IOException {
        String etag = "\\"v" + version + "\\"";
        exchange.getResponseHeaders().set("ETag", etag);
        // 클라이언트가 보낸 태그가 지금 태그와 같으면 본문 없이 304로 답해요.
        if (etag.equals(exchange.getRequestHeaders().getFirst("If-None-Match"))) {
            exchange.sendResponseHeaders(304, -1);
            exchange.close();
            return;
        }
""" + SERVE_BODY

DOC_MAIN_HEAD = """
    public static void main(String[] args) throws Exception {
        Scanner in = new Scanner(System.in);
        HttpServer server = HttpServer.create(new InetSocketAddress(InetAddress.getLoopbackAddress(), 0), 0);
        server.createContext("/doc", Main::serve);
        server.start();
        // try-finally: 요청 중에 오류가 나도 서버를 멈춰 프로그램이 끝나요.
        try {
            URI uri = URI.create("http://127.0.0.1:" + server.getAddress().getPort() + "/doc");
            HttpClient client = HttpClient.newBuilder().version(HttpClient.Version.HTTP_1_1).build();
            // 클라이언트가 기억하는 것: 마지막으로 200으로 받은 본문과 그 ETag
            String cachedBody = null;
            String cachedEtag = null;
            while (in.hasNext()) {
                String command = in.next();
                if (command.equals("edit")) {
                    // 다른 사람이 서버의 문서를 고쳤어요.
                    doc = in.next();
                    version++;
                    System.out.println("수정 [" + doc + "]");
                    continue;
                }
                HttpRequest.Builder request = HttpRequest.newBuilder(uri);
                if (cachedEtag != null) {
                    // 가진 본문의 태그를 보내 「이것과 같으면 본문을 다시 보내지 마세요」라고 물어요.
                    request.header("If-None-Match", cachedEtag);
                }
                HttpResponse<String> response = client.send(request.build(), HttpResponse.BodyHandlers.ofString());
                int received = response.body().getBytes(StandardCharsets.UTF_8).length;
                if (response.statusCode() == 200) {
                    cachedBody = response.body();
                    cachedEtag = response.headers().firstValue("ETag").orElse(null);
                }
"""

DOC_MAIN_TAIL = """            System.out.println("GET " + response.statusCode() + " · 받은 본문 " + received + "바이트 · 문서 [" + shown + "]");
            }
        } finally {
            server.stop(0);
        }
        System.out.println("서버가 보낸 본문 합계 " + sentBytes + "바이트");
    }
}
"""

SHOWN_OK = """            // 304면 본문이 비어 와요. 내가 가진 본문이 아직 최신이라는 뜻이니 그것을 보여 줘요.
                String shown = response.statusCode() == 304 ? cachedBody : response.body();
"""

S3_START = DOC_IMPORTS + """
// 문서 서버와, 받은 문서를 기억해 두는 클라이언트예요.
class Main {
""" + DOC_STATE + "\n" + SERVE_304 + DOC_MAIN_HEAD + """                // 고칠 곳: 화면에 보여 줄 본문을 골라요.
                String shown = response.body();
""" + DOC_MAIN_TAIL
FIX3 = ("""            // 고칠 곳: 화면에 보여 줄 본문을 골라요.
                String shown = response.body();
""", SHOWN_OK)
S3_SOLUTION = S3_START.replace(*FIX3)

SERVE_NO_CHECK = """    // 서버: 문서를 주고, 지금 판을 ETag로 알려요.
    static void serve(HttpExchange exchange) throws IOException {
        String etag = "\\"v" + version + "\\"";
        exchange.getResponseHeaders().set("ETag", etag);
        // 고칠 곳: 클라이언트가 보낸 If-None-Match가 지금 태그와 같은지 확인해요.
        boolean same = false;
        if (same) {
            exchange.sendResponseHeaders(304, -1);
            exchange.close();
            return;
        }
""" + SERVE_BODY
S4_START = DOC_IMPORTS + """
// 문서 서버와, 받은 문서를 기억해 두는 클라이언트예요. 이번에는 서버를 고쳐요.
class Main {
""" + DOC_STATE + "\n" + SERVE_NO_CHECK + DOC_MAIN_HEAD + SHOWN_OK + DOC_MAIN_TAIL
FIX4 = ("""        // 고칠 곳: 클라이언트가 보낸 If-None-Match가 지금 태그와 같은지 확인해요.
        boolean same = false;
""", """        // 클라이언트가 보낸 태그와 지금 태그를 글자로 비교해요. 문자열은 ==가 아니라 equals로 비교해요.
        boolean same = etag.equals(exchange.getRequestHeaders().getFirst("If-None-Match"));
""")
S4_SOLUTION = S4_START.replace(*FIX4)

SERVE_LENGTH_TAG = """    // 서버: 문서를 주고, 문서를 나타내는 태그를 ETag로 알려요.
    static void serve(HttpExchange exchange) throws IOException {
        // 고칠 곳: 문서가 바뀌면 태그도 바뀌어야 해요. 지금은 문서의 바이트 수로 태그를 만들어요.
        String etag = "\\"" + doc.getBytes(StandardCharsets.UTF_8).length + "\\"";
        exchange.getResponseHeaders().set("ETag", etag);
        // 클라이언트가 보낸 태그가 지금 태그와 같으면 본문 없이 304로 답해요.
        if (etag.equals(exchange.getRequestHeaders().getFirst("If-None-Match"))) {
            exchange.sendResponseHeaders(304, -1);
            exchange.close();
            return;
        }
""" + SERVE_BODY
S5_START = DOC_IMPORTS + """
// 다른 팀이 만든 문서 서버예요. 판 대신 다른 값으로 ETag를 만들었어요.
class Main {
""" + DOC_STATE + "\n" + SERVE_LENGTH_TAG + DOC_MAIN_HEAD + SHOWN_OK + DOC_MAIN_TAIL
FIX5 = ("""        // 고칠 곳: 문서가 바뀌면 태그도 바뀌어야 해요. 지금은 문서의 바이트 수로 태그를 만들어요.
        String etag = "\\"" + doc.getBytes(StandardCharsets.UTF_8).length + "\\"";
""", """        // 문서를 고칠 때마다 오르는 판으로 태그를 만들어요. 길이가 같은 수정도 태그가 달라져요.
        String etag = "\\"v" + version + "\\"";
""")
S5_SOLUTION = S5_START.replace(*FIX5)

# ---------------------------------------------------------------- chapter 3: Cache-Control
CC_STATE = """    // 서버의 문서와 판, 그리고 모든 응답에 붙일 Cache-Control 값이에요.
    static volatile String doc = "초안";
    static volatile int version = 1;
    static volatile String cacheControl = "";
    // 서버가 받은 요청 수
    static volatile int requests = 0;
"""

CC_SERVE = """    // 서버: Cache-Control과 ETag를 붙여 답하고, 태그가 같으면 304로 답해요.
    static void serve(HttpExchange exchange) throws IOException {
        requests++;
        String etag = "\\"v" + version + "\\"";
        exchange.getResponseHeaders().set("ETag", etag);
        exchange.getResponseHeaders().set("Cache-Control", cacheControl);
        if (etag.equals(exchange.getRequestHeaders().getFirst("If-None-Match"))) {
            exchange.sendResponseHeaders(304, -1);
            exchange.close();
            return;
        }
        byte[] body = doc.getBytes(StandardCharsets.UTF_8);
        exchange.sendResponseHeaders(200, body.length);
        exchange.getResponseBody().write(body);
        exchange.close();
    }
"""

S6_START = DOC_IMPORTS + """
// 문서 서버와 클라이언트예요. 시간은 입력의 「초」로 흘러가요.
class Main {
""" + CC_STATE + "\n" + CC_SERVE + """
    public static void main(String[] args) throws Exception {
        Scanner in = new Scanner(System.in);
        cacheControl = in.next();
        // max-age=10이면 받은 뒤 10초 동안은 서버에 묻지 않고 써도 된다는 뜻이에요.
        int maxAge = Integer.parseInt(cacheControl.substring("max-age=".length()));
        HttpServer server = HttpServer.create(new InetSocketAddress(InetAddress.getLoopbackAddress(), 0), 0);
        server.createContext("/doc", Main::serve);
        server.start();
        // try-finally: 요청 중에 오류가 나도 서버를 멈춰 프로그램이 끝나요.
        try {
            URI uri = URI.create("http://127.0.0.1:" + server.getAddress().getPort() + "/doc");
            HttpClient client = HttpClient.newBuilder().version(HttpClient.Version.HTTP_1_1).build();
            String cachedBody = null;
            String cachedEtag = null;
            // 서버에 마지막으로 확인한 시각(초). 200이든 304든 확인하면 다시 새것이 돼요.
            int checkedAt = 0;
            while (in.hasNext()) {
                String command = in.next();
                if (command.equals("edit")) {
                    doc = in.next();
                    version++;
                    System.out.println("수정 [" + doc + "]");
                    continue;
                }
                int now = in.nextInt();
                // 고칠 곳: 가진 본문이 있고 확인한 지 maxAge초가 안 지났으면 서버에 묻지 않아요.
                boolean fresh = false;
                if (fresh) {
                    System.out.println(now + "초 GET 요청 안 함 · 문서 [" + cachedBody + "]");
                    continue;
                }
                HttpRequest.Builder request = HttpRequest.newBuilder(uri);
                if (cachedEtag != null) {
                    request.header("If-None-Match", cachedEtag);
                }
                HttpResponse<String> response = client.send(request.build(), HttpResponse.BodyHandlers.ofString());
                if (response.statusCode() == 200) {
                    cachedBody = response.body();
                    cachedEtag = response.headers().firstValue("ETag").orElse(null);
                }
                checkedAt = now;
                System.out.println(now + "초 GET " + response.statusCode() + " · 문서 [" + cachedBody + "]");
            }
        } finally {
            server.stop(0);
        }
        System.out.println("서버가 받은 요청 " + requests + "번");
    }
}
"""
FIX6 = ("""            // 고칠 곳: 가진 본문이 있고 확인한 지 maxAge초가 안 지났으면 서버에 묻지 않아요.
                boolean fresh = false;
""", """            // 가진 본문이 있고, 확인한 뒤 지난 시간(나이)이 maxAge보다 작으면 아직 새것이에요.
                boolean fresh = cachedBody != null && now - checkedAt < maxAge;
""")
S6_SOLUTION = S6_START.replace(*FIX6)

S7_IMPORTS = """import com.sun.net.httpserver.HttpExchange;
import com.sun.net.httpserver.HttpServer;
import java.io.IOException;
import java.net.InetAddress;
import java.net.InetSocketAddress;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.nio.charset.StandardCharsets;
import java.util.LinkedHashMap;
import java.util.Map;
import java.util.Scanner;
"""
S7_START = S7_IMPORTS + """
// 문서 보기 앱이에요. 연결 재사용, ETag 확인, Cache-Control을 모두 지켜야 해요.
class Main {
    static volatile String doc = "초안";
    static volatile int version = 1;
    static volatile String cacheControl = "";
    static volatile int requests = 0;
    static volatile int sentBytes = 0;
    // 서버가 본 TCP 연결: 클라이언트 쪽 포트 → 연결 번호
    static final Map<Integer, Integer> connections = new LinkedHashMap<>();

    static void serve(HttpExchange exchange) throws IOException {
        requests++;
        connections.computeIfAbsent(exchange.getRemoteAddress().getPort(), p -> connections.size() + 1);
        String etag = "\\"v" + version + "\\"";
        exchange.getResponseHeaders().set("ETag", etag);
        exchange.getResponseHeaders().set("Cache-Control", cacheControl);
        if (etag.equals(exchange.getRequestHeaders().getFirst("If-None-Match"))) {
            exchange.sendResponseHeaders(304, -1);
            exchange.close();
            return;
        }
        byte[] body = doc.getBytes(StandardCharsets.UTF_8);
        sentBytes += body.length;
        exchange.sendResponseHeaders(200, body.length);
        exchange.getResponseBody().write(body);
        exchange.close();
    }

    public static void main(String[] args) throws Exception {
        Scanner in = new Scanner(System.in);
        // max-age=N, no-cache, no-store 중 하나예요.
        cacheControl = in.next();
        int maxAge = cacheControl.startsWith("max-age=") ? Integer.parseInt(cacheControl.substring("max-age=".length())) : 0;
        HttpServer server = HttpServer.create(new InetSocketAddress(InetAddress.getLoopbackAddress(), 0), 0);
        server.createContext("/doc", Main::serve);
        server.start();
        // try-finally: 요청 중에 오류가 나도 서버를 멈춰 프로그램이 끝나요.
        try {
            URI uri = URI.create("http://127.0.0.1:" + server.getAddress().getPort() + "/doc");
            String cachedBody = null;
            String cachedEtag = null;
            int checkedAt = 0;
            while (in.hasNext()) {
                String command = in.next();
                if (command.equals("edit")) {
                    doc = in.next();
                    version++;
                    System.out.println("수정 [" + doc + "]");
                    continue;
                }
                int now = in.nextInt();
                boolean fresh = cachedBody != null && now - checkedAt < maxAge;
                if (fresh) {
                    System.out.println(now + "초 GET 요청 안 함 · 문서 [" + cachedBody + "]");
                    continue;
                }
                // 고칠 곳(1): 요청마다 새 클라이언트를 만들어요.
                HttpClient client = HttpClient.newBuilder().version(HttpClient.Version.HTTP_1_1).build();
                HttpRequest.Builder request = HttpRequest.newBuilder(uri);
                if (cachedEtag != null) {
                    request.header("If-None-Match", cachedEtag);
                }
                HttpResponse<String> response = client.send(request.build(), HttpResponse.BodyHandlers.ofString());
                String shown = response.statusCode() == 304 ? cachedBody : response.body();
                // 고칠 곳(2): 이 응답을 저장해도 되는지 정해요.
                boolean store = !cacheControl.startsWith("no-");
                if (store && response.statusCode() == 200) {
                    cachedBody = response.body();
                    cachedEtag = response.headers().firstValue("ETag").orElse(null);
                }
                checkedAt = now;
                System.out.println(now + "초 GET " + response.statusCode() + " · 문서 [" + shown + "]");
            }
        } finally {
            server.stop(0);
        }
        System.out.println("서버가 받은 요청 " + requests + "번 · 보낸 본문 " + sentBytes + "바이트 · 연결 수 " + connections.size());
    }
}
"""
FIX7A = ("""        URI uri = URI.create("http://127.0.0.1:" + server.getAddress().getPort() + "/doc");
            String cachedBody = null;
""", """        URI uri = URI.create("http://127.0.0.1:" + server.getAddress().getPort() + "/doc");
            // 클라이언트는 하나만 만들어 연결을 다시 써요.
            HttpClient client = HttpClient.newBuilder().version(HttpClient.Version.HTTP_1_1).build();
            String cachedBody = null;
""")
FIX7B = ("""            // 고칠 곳(1): 요청마다 새 클라이언트를 만들어요.
                HttpClient client = HttpClient.newBuilder().version(HttpClient.Version.HTTP_1_1).build();
""", '')
FIX7C = ("""            // 고칠 곳(2): 이 응답을 저장해도 되는지 정해요.
                boolean store = !cacheControl.startsWith("no-");
""", """            // no-store만 저장 금지예요. no-cache는 저장하되 쓸 때마다 서버에 확인(304)하라는 뜻이에요.
                boolean store = !cacheControl.equals("no-store");
""")
S7_SOLUTION = S7_START.replace(*FIX7A).replace(*FIX7B).replace(*FIX7C)


LESSON = java_lesson(
    key='http-reuse-cache', folder='http_reuse_cache', pilot='캐', revision=1,
    category='network', category_title='네트워크', track=None,
    category_evidence='HTTP/1.1의 연결 재사용(keep-alive)·Connection: close·ETag/304·Cache-Control을 실제 루프백 연결로 다루는 네트워크 심화 수업이에요.',
    track_evidence='트랙 없음: 새 수업의 트랙(필수·고급)은 사용자 승인 없이 정하지 않아요.',
    added_on=ADDED_ON, approval=APPROVAL,
    origin='이슈 #31 수업 A(#10 분할, 2026-12-06 오너 위임 결정)로 새로 만든 HTTP 심화 선택 수업.',
    decided_by='오너 위임: 2026-12-06 #10 분할 계획 결정(분류는 작성자 판단)',
    title='연결 재사용과 캐시 검증 · 다시 받지 않아도 되는 응답',
    audience='네트워크 · HTTP 요청과 응답 읽기 수업을 마친 자바 학습자. HTTP 요청·상태 줄·헤더를 읽을 수 있는 사람',
    prerequisites=['HTTP 요청 줄·상태 줄·헤더·본문을 구별해요(네트워크 · HTTP 요청과 응답 읽기).',
                   '주소와 포트로 연결의 양 끝을 구별하고, TCP 연결을 맺어야 데이터가 오간다는 것을 알아요(네트워크 주소·포트, TCP 수업).'],
    objectives=['요청마다 새 TCP 연결을 맺는 것과 한 연결을 다시 쓰는 것(keep-alive)을 서버가 본 연결 수로 구별하고, Connection: close가 재사용을 멈추게 하는 것을 확인해요.',
                'ETag와 If-None-Match로 서버가 본문 없이 304를 보내는 조건을 만들고, 304를 받은 클라이언트가 가진 본문을 쓰게 해요. 문서가 바뀌면 태그도 바뀌어야 하는 이유를 반례로 봐요.',
                'Cache-Control의 max-age·no-cache·no-store가 「묻지 않고 쓰기」「쓸 때마다 확인하기」「저장하지 않기」 중 무엇인지 요청 수와 받은 바이트로 구별해요.'],
    scope=['JDK HttpServer·HttpClient(HTTP/1.1)로 같은 프로그램 안의 루프백 요청, 서버가 본 클라이언트 포트로 센 연결 수, '
           '응답 헤더 Connection: close, ETag·If-None-Match·304 Not Modified, 판(버전)으로 만든 태그, '
           'Cache-Control max-age·no-cache·no-store를 따르는 작은 클라이언트 캐시(입력의 초로 흐르는 시간)'],
    out_of_scope=['HTTP/2·HTTP/3의 다중화', 'HTTPS·TLS', '브라우저 캐시와 CDN·프록시 캐시의 실제 동작(public·private·s-maxage·Vary)',
                  'Last-Modified·If-Modified-Since', 'CORS(이 이슈의 수업 B)', '연결 풀 크기·유휴 시간 설정'],
    sources=[
        ('https://www.rfc-editor.org/rfc/rfc9112#section-9.3',
         'HTTP/1.1은 따로 닫는다고 하지 않으면 연결을 유지해요(persistent). 응답의 Connection: close는 그 응답 뒤에 연결을 닫는다는 신호예요.',
         'RFC 9112 9.3·9.6이에요. JDK 25에서 한 HttpClient로 보낸 요청이 연결 1개를 쓰고, close를 붙이면 요청마다 새 연결이 생기는 것을 실행으로 확인해요.'),
        ('https://docs.oracle.com/en/java/javase/25/docs/api/java.net.http/java/net/http/HttpClient.html',
         'HttpClient는 여러 요청에 다시 쓰도록 만든 객체예요. 연결을 보관하는 곳(연결 풀)이 클라이언트마다 따로 있어요.',
         '공식 API 설명이에요. 요청마다 새 HttpClient를 만들면 연결 수가 요청 수와 같아지는 것을 실행으로 확인해요.'),
        ('https://www.rfc-editor.org/rfc/rfc9110#section-13.1.2',
         'If-None-Match의 태그가 지금 표현의 ETag와 같으면 서버는 GET에 304 Not Modified로 답해요. 304에는 본문이 없어요.',
         'RFC 9110 13.1.2·15.4.5예요. 두 번째 GET이 0바이트를 받고, 클라이언트가 가진 본문을 쓰는 것을 실행으로 확인해요.'),
        ('https://www.rfc-editor.org/rfc/rfc9110#section-8.8.3',
         'ETag는 표현이 바뀌면 달라져야 하는 표시예요. 서버가 어떤 값으로 만들지는 정할 수 있어요.',
         'RFC 9110 8.8.3이에요. 길이로 만든 태그는 길이가 같은 수정을 놓쳐 낡은 문서를 304로 주는 것을 실행으로 확인해요.'),
        ('https://www.rfc-editor.org/rfc/rfc9111#section-5.2.2',
         'max-age는 받은 뒤 그 초만큼 새것으로 쓴다는 뜻이고, no-cache는 저장해도 되지만 쓰기 전에 서버에 확인하라는 뜻이에요. no-store는 저장하지 말라는 뜻이에요.',
         'RFC 9111 5.2.2와 4.2(나이가 max-age보다 작아야 새것)예요. 이 수업의 클라이언트 캐시는 이 세 지시만 따르는 작은 모형이고, 브라우저 캐시 전체가 아니에요.'),
    ],
    description='한 프로그램 안의 문서 서버와 클라이언트를 고쳐요. 연결을 다시 쓰는지, 본문을 다시 받는지, 서버에 다시 묻는지를 각각 출력으로 세요.',
    brief=('HTTP 연결 재사용(keep-alive)과 Connection: close, ETag·304 캐시 검증, Cache-Control을 다뤄요.',
           '문서 보기 앱이 연결을 다시 쓰고, 바뀌지 않은 문서는 다시 받지 않고, 지시에 맞게 서버에 묻게 고쳐요.',
           ['요청마다 연결을 새로 맺지 않아요.', '바뀌지 않았으면 304로 본문을 아껴요.', 'max-age·no-cache·no-store를 구별해요.'],
           '실제 JDK 25의 HttpServer·HttpClient로 루프백 빈 포트에서 실행해요. 시간은 입력에 적은 초로 흘러요.',
           '요청을 보낼 때마다 서버와 새로 연결하고 문서를 통째로 다시 받아야 할까요?'),
    representative=dict(slug='cache-directives-challenge', expected_action='클라이언트를 하나로 만들어 연결을 다시 쓰고, no-store만 저장하지 않게 바꿔 no-cache 응답은 304로 확인해요.',
                        acceptance='max-age 안에서는 요청하지 않고, no-cache는 매번 304로 확인하고, no-store는 매번 200으로 받으며, 연결은 1개여야 해요.',
                        reset='준비 코드와 입력으로 돌아가요.', narration='no-cache 입력에서 요청마다 200과 새 연결이 생기는 것을 보고 두 곳을 고쳐 다시 실행해요.'),
    chapters=[
        dict(title='연결을 다시 써요', objectives=['요청 여러 번이 TCP 연결 몇 개를 쓰는지 서버가 본 연결 수로 세고, 재사용을 켜고 끄는 쪽이 어디인지 구별해요.'],
             units=[
                 dict(title='한 클라이언트, 한 연결', objectives=['같은 HttpClient로 보낸 요청은 연결을 다시 쓰고, 클라이언트를 새로 만들면 새 연결이 생긴다는 것을 설명해요.',
                                                            '서버가 Connection: close로 답하면 클라이언트가 다음 요청에 새 연결을 맺는다는 것을 확인해요.'],
                      premise='한 자바 프로그램이 루프백의 빈 포트에 HTTP 서버를 띄우고, 같은 프로그램의 HttpClient로 요청을 보내요. 서버는 클라이언트 쪽 포트로 연결에 번호를 붙여 응답 본문에 적어요.',
                      steps=[
                          step(slug='one-client-reuses', title='요청마다 새 연결을 맺는 클라이언트를 고치세요',
                               objectives=['HttpClient 하나가 응답이 끝난 연결을 보관했다가 다음 요청에 다시 쓴다는 것을 연결 수로 확인해요.'],
                               start=START_NEW,
                               intro=['입력은 보낼 요청 수예요. 입력 `3`으로 실행하면 요청 세 번에 연결 3개가 생겨요.',
                                      '응답 본문의 `연결 #번호`는 서버가 클라이언트 쪽 포트로 센 TCP 연결 번호예요. 포트가 같으면 같은 연결이에요.'],
                               know='HTTP/1.1은 따로 닫지 않으면 응답이 끝난 연결을 다음 요청에 다시 써요(keep-alive, 지속 연결). 연결을 보관하는 곳은 HttpClient 객체마다 따로 있어요. 이 수업은 `.version(HttpClient.Version.HTTP_1_1)`로 HTTP/1.1만 써요.',
                               todo=[TODO_RUN_BEFORE + ' 요청마다 `연결 #` 번호가 어떻게 바뀌는지 보세요.',
                                     '`HttpClient client` 줄을 `for` 반복문 위로 옮겨 클라이언트를 한 번만 만드세요.',
                                     TODO_RUN_AFTER, TODO_SUBMIT],
                               starter=S1_START, solution=S1_SOLUTION,
                               tests=[('3', '요청 1: 200 연결 #1\n요청 2: 200 연결 #1\n요청 3: 200 연결 #1\n연결 수 1'),
                                      ('1', '요청 1: 200 연결 #1\n연결 수 1'),
                                      ('5', '요청 1: 200 연결 #1\n요청 2: 200 연결 #1\n요청 3: 200 연결 #1\n요청 4: 200 연결 #1\n요청 5: 200 연결 #1\n연결 수 1')],
                               success='요청을 여러 번 보내도 모두 연결 #1을 쓰고 연결 수가 1이에요.',
                               complexity=dict(prior='HTTP 요청과 응답을 루프백 연결에서 읽어 봤어요.', new='연결 재사용(keep-alive)과 클라이언트의 연결 보관',
                                               changed='클라이언트를 요청마다 만들던 것을 한 번만', evidence='요청마다의 연결 번호와 연결 수', lines=2),
                               narration=[
                                   ('say', '요청을 세 번 보내는 코드예요. 서버는 연결마다 번호를 붙여 돌려줘요.', 'text:입력 3으로 실행하면 요청 세 번에 연결 3개가 생겨요.'),
                                   ('run',),
                                   ('say', '연결 #1, #2, #3이 나왔어요. 연결 수도 3이에요.', 'output'),
                                   ('say', '반복문 안에서 요청마다 새 클라이언트를 만들고 있어요. 새 클라이언트는 보관한 연결이 없죠.', 'code:HttpClient client = HttpClient.newBuilder().version(HttpClient.Version.HTTP_1_1).build();'),
                                   ('patch', *FIX1, '클라이언트를 반복문 위로 옮겨 한 번만 만들어요.'),
                                   ('run',),
                                   ('say', '이제 세 요청이 모두 연결 #1이에요. 연결 수는 1이고요.', 'output'),
                                   ('say', '응답이 끝난 연결을 클라이언트가 보관했다가 다음 요청에 다시 쓴 거예요.', 'text:HTTP/1.1은 따로 닫지 않으면 응답이 끝난 연결을 다음 요청에 다시 써요(keep-alive, 지속 연결).'),
                                   ('say', '조심하세요. 요청에 Connection: keep-alive 헤더를 붙이면 된다고 생각하기 쉬워요. HttpClient는 그 헤더를 막아 요청이 오류로 끝나요.', 'code:HttpClient client = HttpClient.newBuilder().version(HttpClient.Version.HTTP_1_1).build();'),
                                   ('submit',)],
                               review={'조심하세요. 요청에 Connection: keep-alive 헤더를 붙이면 된다고 생각하기 쉬워요. HttpClient는 그 헤더를 막아 요청이 오류로 끝나요.':
                                       '연결 유지를 헤더로 켜려는 것이 흔한 오해예요. HTTP/1.1은 기본이 지속 연결이고, JDK HttpClient는 Connection을 제한 헤더로 막아요. 기록된 오답(클라이언트는 그대로 두고 헤더만 붙임)이 IllegalArgumentException으로 거절되는 것을 실행으로 확인해요.'},
                               accepts=[([('            HttpClient client = HttpClient.newBuilder().version(HttpClient.Version.HTTP_1_1).build();\n            for',
                                           '            HttpClient client = HttpClient.newBuilder()\n                    .version(HttpClient.Version.HTTP_1_1)\n                    .build();\n            for')],
                                         '빌더를 여러 줄로 나눠 써도 클라이언트 하나를 만드는 것은 같아요.')],
                               rejects=[([('HttpResponse<String> response = client.send(HttpRequest.newBuilder(uri).build(),',
                                           'HttpClient fresh = HttpClient.newBuilder().version(HttpClient.Version.HTTP_1_1).build();\n                HttpResponse<String> response = fresh.send(HttpRequest.newBuilder(uri).build(),')],
                                         '위에서 하나를 만들어도 요청을 보내는 데 새 클라이언트를 쓰면 요청마다 새 연결이 생겨요.'),
                                        ([('HttpRequest.newBuilder(uri).build()', 'HttpRequest.newBuilder(uri).header("Connection", "keep-alive").build()'),
                                          ('            // 클라이언트 하나를 반복문 밖에서 만들어요. 응답이 끝난 연결을 보관했다가 다음 요청에 다시 써요.\n            HttpClient client = HttpClient.newBuilder().version(HttpClient.Version.HTTP_1_1).build();\n            for (int i = 1; i <= count; i++) {\n',
                                           '            for (int i = 1; i <= count; i++) {\n                HttpClient client = HttpClient.newBuilder().version(HttpClient.Version.HTTP_1_1).build();\n')],
                                         '연결 유지는 헤더로 켜는 것이 아니에요. HttpClient는 Connection 헤더를 막아 요청이 오류로 끝나요.')]),
                          step(slug='connection-close', title='점검 중에는 응답마다 연결을 닫게 하세요',
                               objectives=['응답 헤더 Connection: close가 그 응답 뒤에 연결을 닫게 해, 다음 요청이 새 연결을 맺는다는 것을 확인해요.'],
                               start=START_NEW,
                               intro=['첫 입력은 `점검` 또는 `평소`, 둘째 입력은 요청 수예요. 서버를 내리기 전 점검 중에는 클라이언트가 연결을 붙잡고 있지 않게 해야 해요.',
                                      '클라이언트는 하나라서 지금은 점검 중에도 연결 1개를 계속 써요.'],
                               know='응답 헤더 `Connection: close`는 「이 응답을 보낸 뒤 연결을 닫아요」라는 뜻이에요. 클라이언트는 그 연결을 보관하지 않고, 다음 요청에 새 연결을 맺어요. 헤더는 `exchange.getResponseHeaders().set(이름, 값)`으로 붙여요.',
                               todo=[TODO_RUN_BEFORE + ' 입력 `점검 3`의 `연결 #` 번호와 `Connection` 값을 보세요.',
                                     '`if (draining)` 블록 안 `고칠 곳` 자리에 응답 헤더 `Connection: close`를 붙이는 줄을 쓰세요.',
                                     TODO_RUN_AFTER, TODO_SUBMIT],
                               starter=S2_START, solution=S2_SOLUTION,
                               tests=[('점검 3', '요청 1: 연결 #1 · Connection close\n요청 2: 연결 #2 · Connection close\n요청 3: 연결 #3 · Connection close\n연결 수 3'),
                                      ('평소 3', '요청 1: 연결 #1 · Connection 없음\n요청 2: 연결 #1 · Connection 없음\n요청 3: 연결 #1 · Connection 없음\n연결 수 1'),
                                      ('점검 1', '요청 1: 연결 #1 · Connection close\n연결 수 1')],
                               success='점검 중에는 요청마다 새 연결을 쓰고, 평소에는 연결 1개를 다시 써요.',
                               complexity=dict(prior='한 클라이언트가 연결을 다시 쓰는 것을 봤어요.', new='응답 헤더 Connection: close',
                                               changed='점검 중 응답에 Connection: close를 붙임', evidence='요청마다의 연결 번호, Connection 값, 연결 수', lines=1),
                               narration=[
                                   ('say', '점검 중에 요청을 세 번 보내는 경우예요. 클라이언트는 하나예요.', 'text:서버를 내리기 전 점검 중에는 클라이언트가 연결을 붙잡고 있지 않게 해야 해요.'),
                                   ('run',),
                                   ('say', '세 요청이 모두 연결 #1이고, Connection 값은 없음이에요. 점검 중인데도 연결을 계속 붙잡고 있어요.', 'output'),
                                   ('say', '점검 중일 때 들어가는 블록이 비어 있어요.', 'code:if (draining) {'),
                                   ('patch', *FIX2, '점검 중에는 응답에 Connection: close를 붙여요.'),
                                   ('run',),
                                   ('say', '이번엔 연결 #1, #2, #3이에요. 응답마다 Connection close가 왔죠.', 'output'),
                                   ('say', '서버가 닫는다고 알리니 클라이언트가 다음 요청에 새 연결을 맺었어요.', 'text:클라이언트는 그 연결을 보관하지 않고, 다음 요청에 새 연결을 맺어요.'),
                                   ('say', '조심하세요. if 밖에 이 줄을 쓰기 쉬워요. 그러면 평소에도 요청마다 새 연결을 맺어 재사용이 사라져요.', 'code:if (draining) {'),
                                   ('submit',)],
                               review={'조심하세요. if 밖에 이 줄을 쓰기 쉬워요. 그러면 평소에도 요청마다 새 연결을 맺어 재사용이 사라져요.':
                                       '헤더 줄을 조건 밖에 쓰는 것이 이 스텝의 실제 실수예요. 기록된 오답(모든 응답에 close)이 평소 3 입력에서 연결 수 3을 출력해 거절되는 것을 실행으로 확인해요.'},
                               accepts=[([('exchange.getResponseHeaders().set("Connection", "close");', 'exchange.getResponseHeaders().add("Connection", "close");')],
                                         'add로 붙여도 이 응답에는 Connection 헤더가 하나뿐이라 같아요.')],
                               rejects=[([('            if (draining) {\n', '            exchange.getResponseHeaders().set("Connection", "close");\n            if (draining) {\n'),
                                          ('                exchange.getResponseHeaders().set("Connection", "close");\n', '')],
                                         '모든 응답에 close를 붙이면 평소에도 요청마다 새 연결을 맺어요.'),
                                        ([('exchange.getResponseHeaders().set("Connection", "close");', 'exchange.getResponseHeaders().set("Keep-Alive", "timeout=0");')],
                                         'Keep-Alive 헤더는 연결을 닫으라는 신호가 아니에요. 클라이언트는 연결을 계속 다시 써요.')]),
                      ]),
             ]),
        dict(title='바뀌지 않았으면 본문을 다시 받지 않아요', objectives=['ETag·If-None-Match·304로 본문 없이 「그대로예요」를 주고받고, 태그가 문서의 변화를 따라가야 한다는 것을 확인해요.'],
             units=[
                 dict(title='ETag와 304', objectives=['304를 받은 클라이언트가 가진 본문을 쓰고, 서버가 태그를 비교해 304를 보내게 해요.',
                                                     '길이처럼 문서와 함께 바뀌지 않는 값으로 만든 태그가 낡은 문서를 주는 반례를 보고, 판으로 태그를 만들어요.'],
                      premise='문서 서버는 문서 하나와 판(버전)을 가져요. 응답에 ETag를 붙이고, 클라이언트는 받은 본문과 태그를 기억했다가 다음 GET에 If-None-Match로 보내요. 입력의 get은 문서 읽기, edit 글자는 다른 사람의 수정이에요.',
                      steps=[
                          step(slug='client-uses-cache-on-304', title='304를 받으면 가진 문서를 보여 주세요',
                               objectives=['304 Not Modified는 본문 없이 「가진 것이 최신이에요」라는 뜻임을 확인하고, 클라이언트가 기억한 본문을 써요.'],
                               start=START_NEW,
                               intro=['입력 `get get`은 문서를 두 번 읽어요. 두 번째 GET은 304이고 받은 본문은 0바이트인데, 문서 칸이 비어 나와요.',
                                      '서버는 이미 태그를 비교해 304로 답해요. 이번에는 클라이언트를 고쳐요.'],
                               know='클라이언트가 If-None-Match로 가진 태그를 보내고 그 태그가 지금 ETag와 같으면, 서버는 304 Not Modified로 답해요. 304에는 본문이 없어요. 클라이언트는 기억해 둔 본문을 그대로 써요.',
                               todo=[TODO_RUN_BEFORE + ' 두 GET 줄의 상태 코드, 받은 본문 바이트, 문서 칸을 비교하세요.',
                                     '`String shown` 줄을 상태 코드가 304면 `cachedBody`, 아니면 `response.body()`를 쓰도록 고치세요.',
                                     TODO_RUN_AFTER, TODO_SUBMIT],
                               starter=S3_START, solution=S3_SOLUTION,
                               tests=[('get get', 'GET 200 · 받은 본문 6바이트 · 문서 [초안]\nGET 304 · 받은 본문 0바이트 · 문서 [초안]\n서버가 보낸 본문 합계 6바이트'),
                                      ('get get edit 최종본 get get', 'GET 200 · 받은 본문 6바이트 · 문서 [초안]\nGET 304 · 받은 본문 0바이트 · 문서 [초안]\n수정 [최종본]\nGET 200 · 받은 본문 9바이트 · 문서 [최종본]\nGET 304 · 받은 본문 0바이트 · 문서 [최종본]\n서버가 보낸 본문 합계 15바이트'),
                                      ('get get get', 'GET 200 · 받은 본문 6바이트 · 문서 [초안]\nGET 304 · 받은 본문 0바이트 · 문서 [초안]\nGET 304 · 받은 본문 0바이트 · 문서 [초안]\n서버가 보낸 본문 합계 6바이트')],
                               success='304를 받은 GET도 기억한 문서를 보여 주고, 서버는 본문을 한 번만 보내요.',
                               complexity=dict(prior='HTTP 상태 줄과 본문을 구별해 봤어요.', new='304 Not Modified와 클라이언트의 저장 본문',
                                               changed='보여 줄 본문을 상태 코드에 따라 고름', evidence='GET 줄의 상태·받은 바이트·문서 칸과 서버가 보낸 합계', lines=1),
                               narration=[
                                   ('say', '같은 문서를 두 번 읽는 경우예요.', 'text:입력 get get은 문서를 두 번 읽어요.'),
                                   ('run',),
                                   ('say', '첫 GET은 200이고 6바이트를 받았어요. 두 번째는 304, 0바이트인데 문서 칸이 비었어요.', 'output'),
                                   ('say', '304에는 본문이 없어요. 그런데 이 줄은 응답 본문을 그대로 보여 줘요.', 'code:String shown = response.body();'),
                                   ('patch', *FIX3, '304면 기억한 본문을, 아니면 받은 본문을 보여 줘요.'),
                                   ('run',),
                                   ('say', '두 번째 GET도 문서 초안이 나와요. 서버가 보낸 본문은 합계 6바이트예요.', 'output'),
                                   ('say', '조심하세요. 304를 실패로 보고 태그 없이 다시 받기 쉬워요. 그러면 문서는 맞게 나와도 서버가 본문을 또 보내요.', 'text:304에는 본문이 없어요.'),
                                   ('submit',)],
                               review={'조심하세요. 304를 실패로 보고 태그 없이 다시 받기 쉬워요. 그러면 문서는 맞게 나와도 서버가 본문을 또 보내요.':
                                       '200이 아니면 실패로 다루는 습관이 304에 그대로 적용되는 실수예요. 기록된 오답(304면 태그 없이 다시 GET)이 서버가 보낸 합계 12바이트를 출력해 거절되는 것을 실행으로 확인해요.'},
                               accepts=[([('                String shown = response.statusCode() == 304 ? cachedBody : response.body();', '            String shown = cachedBody;')],
                                         '200이면 바로 위에서 cachedBody를 받은 본문으로 바꾸므로 언제나 cachedBody를 보여 줘도 같아요.')],
                               rejects=[([('                String shown = response.statusCode() == 304 ? cachedBody : response.body();',
                                           '                String shown = response.statusCode() == 304 ? client.send(HttpRequest.newBuilder(uri).build(), HttpResponse.BodyHandlers.ofString()).body() : response.body();')],
                                         '304를 실패로 보고 태그 없이 다시 받으면 서버가 같은 본문을 또 보내요.')]),
                          step(slug='server-sends-304', title='태그가 같으면 서버가 304로 답하게 하세요',
                               objectives=['서버가 If-None-Match의 태그를 지금 ETag와 비교해, 같을 때만 본문 없이 304로 답하게 해요.'],
                               start=START_NEW,
                               intro=['클라이언트는 앞 스텝에서 고친 대로 태그를 보내고 304를 처리해요. 이번에는 서버를 고쳐요.',
                                      '입력 `get get`으로 실행하면 두 GET 모두 200이고, 서버가 같은 본문을 두 번 보내요.'],
                               know='요청 헤더는 `exchange.getRequestHeaders().getFirst("If-None-Match")`로 읽어요. 보낸 태그가 없으면 null이에요. 서버는 지금 판으로 만든 `etag`와 이 값이 같을 때만 304로 답해야 해요.',
                               todo=[TODO_RUN_BEFORE + ' 두 GET의 상태 코드와 서버가 보낸 합계를 보세요.',
                                     '`boolean same` 줄을 `etag`와 요청의 `If-None-Match` 값을 `equals`로 비교하는 코드로 고치세요.',
                                     TODO_RUN_AFTER, TODO_SUBMIT],
                               starter=S4_START, solution=S4_SOLUTION,
                               tests=[('get get', 'GET 200 · 받은 본문 6바이트 · 문서 [초안]\nGET 304 · 받은 본문 0바이트 · 문서 [초안]\n서버가 보낸 본문 합계 6바이트'),
                                      ('get edit 최종본 get get', 'GET 200 · 받은 본문 6바이트 · 문서 [초안]\n수정 [최종본]\nGET 200 · 받은 본문 9바이트 · 문서 [최종본]\nGET 304 · 받은 본문 0바이트 · 문서 [최종본]\n서버가 보낸 본문 합계 15바이트'),
                                      ('get get edit 메모 get', 'GET 200 · 받은 본문 6바이트 · 문서 [초안]\nGET 304 · 받은 본문 0바이트 · 문서 [초안]\n수정 [메모]\nGET 200 · 받은 본문 6바이트 · 문서 [메모]\n서버가 보낸 본문 합계 12바이트')],
                               success='태그가 같은 GET만 304이고, 문서가 바뀐 뒤 GET은 새 본문을 200으로 받아요.',
                               complexity=dict(prior='304를 받은 클라이언트가 가진 본문을 쓰게 했어요.', new='서버의 조건부 요청 처리(If-None-Match 비교)',
                                               changed='304를 보낼 조건을 태그 비교로', evidence='GET의 상태 코드와 서버가 보낸 합계', lines=1),
                               narration=[
                                   ('say', '이번엔 서버 쪽이에요. 같은 문서를 두 번 읽어 볼게요.', 'text:입력 get get으로 실행하면 두 GET 모두 200이고, 서버가 같은 본문을 두 번 보내요.'),
                                   ('run',),
                                   ('say', '두 GET 모두 200이에요. 서버가 보낸 본문은 합계 12바이트고요.', 'output'),
                                   ('say', 'same이 늘 false라서 304로 가는 블록에 들어가지 않아요.', 'code:boolean same = false;'),
                                   ('patch', *FIX4, '요청의 If-None-Match를 지금 태그와 equals로 비교해요.'),
                                   ('run',),
                                   ('say', '두 번째 GET이 304, 0바이트가 됐어요. 합계는 6바이트로 줄었어요.', 'output'),
                                   ('say', '조심하세요. 문자열을 ==로 비교하기 쉬워요. 글자가 같아도 다른 객체라 false가 되고 304가 나오지 않아요.', 'code:etag.equals(exchange.getRequestHeaders().getFirst("If-None-Match"))'),
                                   ('submit',)],
                               review={'조심하세요. 문자열을 ==로 비교하기 쉬워요. 글자가 같아도 다른 객체라 false가 되고 304가 나오지 않아요.':
                                       '헤더 값은 요청마다 새로 만든 문자열이라 ==는 false예요. 기록된 오답(==)이 두 번째 GET도 200으로 받아 합계 12바이트를 출력해 거절되는 것을 실행으로 확인해요. 「같아도」 뒤에 예상과 다른 결과(false)가 와요.'},
                               accepts=[([('boolean same = etag.equals(exchange.getRequestHeaders().getFirst("If-None-Match"));',
                                           'boolean same = java.util.Objects.equals(exchange.getRequestHeaders().getFirst("If-None-Match"), etag);')],
                                         'Objects.equals도 두 문자열을 글자로 비교하고 null도 다뤄요.')],
                               rejects=[([('boolean same = etag.equals(exchange.getRequestHeaders().getFirst("If-None-Match"));',
                                           'boolean same = etag == exchange.getRequestHeaders().getFirst("If-None-Match");')],
                                         '==는 같은 객체인지 비교해요. 글자가 같은 태그도 다르다고 봐서 304가 나오지 않아요.'),
                                        ([('boolean same = etag.equals(exchange.getRequestHeaders().getFirst("If-None-Match"));',
                                           'boolean same = exchange.getRequestHeaders().containsKey("If-None-Match");')],
                                         '태그를 보냈다는 것만으로 304를 주면 문서가 바뀐 뒤에도 낡은 문서를 보여 줘요.')]),
                          step(slug='etag-follows-content', title='길이가 같은 수정도 다시 받게 태그를 고치세요',
                               objectives=['ETag는 문서가 바뀔 때마다 달라져야 한다는 것을 반례로 확인하고, 수정마다 오르는 판으로 태그를 만들어요.'],
                               start=START_NEW,
                               intro=['다른 팀의 서버는 문서의 바이트 수로 ETag를 만들어요. 입력 `get edit 최종 get`은 초안을 최종으로 고친 뒤 다시 읽어요.',
                                      '초안과 최종은 둘 다 6바이트예요. 고친 뒤 GET이 304로 낡은 초안을 보여 줘요.'],
                               know='ETag는 「이 표현을 나타내는 표시」라서 표현이 바뀌면 달라져야 해요. 무엇으로 만들지는 서버가 정해요. 이 서버에는 문서를 고칠 때마다 1씩 오르는 `version`이 있어요.',
                               todo=[TODO_RUN_BEFORE + ' 고친 뒤 GET의 상태 코드와 문서 칸을 보세요.',
                                     '`String etag` 줄을 `version`으로 태그를 만드는 `"\\"v" + version + "\\""`로 고치세요.',
                                     TODO_RUN_AFTER, TODO_SUBMIT],
                               starter=S5_START, solution=S5_SOLUTION,
                               tests=[('get edit 최종 get', 'GET 200 · 받은 본문 6바이트 · 문서 [초안]\n수정 [최종]\nGET 200 · 받은 본문 6바이트 · 문서 [최종]\n서버가 보낸 본문 합계 12바이트'),
                                      ('get get edit 최종본 get get', 'GET 200 · 받은 본문 6바이트 · 문서 [초안]\nGET 304 · 받은 본문 0바이트 · 문서 [초안]\n수정 [최종본]\nGET 200 · 받은 본문 9바이트 · 문서 [최종본]\nGET 304 · 받은 본문 0바이트 · 문서 [최종본]\n서버가 보낸 본문 합계 15바이트'),
                                      ('get edit abcdef get edit 초안 get', 'GET 200 · 받은 본문 6바이트 · 문서 [초안]\n수정 [abcdef]\nGET 200 · 받은 본문 6바이트 · 문서 [abcdef]\n수정 [초안]\nGET 200 · 받은 본문 6바이트 · 문서 [초안]\n서버가 보낸 본문 합계 18바이트')],
                               success='길이가 같은 수정 뒤에도 새 문서를 200으로 받고, 바뀌지 않은 GET만 304예요.',
                               complexity=dict(prior='서버가 태그를 비교해 304를 보내게 했어요.', new='표현과 함께 바뀌는 ETag',
                                               changed='태그를 만드는 값을 바이트 수에서 판으로', evidence='고친 뒤 GET의 상태 코드와 문서 칸', lines=1),
                               narration=[
                                   ('say', '초안을 같은 6바이트인 최종으로 고친 뒤 다시 읽는 경우예요.', 'text:초안과 최종은 둘 다 6바이트예요.'),
                                   ('run',),
                                   ('say', '수정 최종 다음 GET이 304예요. 문서 칸은 낡은 초안이에요.', 'output'),
                                   ('say', '태그를 바이트 수로 만들어서 수정 전후 태그가 둘 다 6이에요.', 'code:String etag = "\\"" + doc.getBytes(StandardCharsets.UTF_8).length + "\\"";'),
                                   ('patch', *FIX5, '수정마다 오르는 판으로 태그를 만들어요.'),
                                   ('run',),
                                   ('say', '이제 고친 뒤 GET이 200이고 문서는 최종이에요.', 'output'),
                                   ('say', '조심하세요. 낡은 문서가 무서워 요청마다 새 태그를 주기 쉬워요. 그러면 304가 한 번도 안 나와 매번 본문을 다시 받아요.', 'text:ETag는 「이 표현을 나타내는 표시」라서 표현이 바뀌면 달라져야 해요.'),
                                   ('submit',)],
                               review={'조심하세요. 낡은 문서가 무서워 요청마다 새 태그를 주기 쉬워요. 그러면 304가 한 번도 안 나와 매번 본문을 다시 받아요.':
                                       '태그 문제를 캐시를 끄는 것으로 피하는 수정이 흔해요. 기록된 오답(System.nanoTime 태그)이 두 번째 입력에서 304 없이 합계를 늘려 거절되는 것을 실행으로 확인해요.'},
                               accepts=[([('        String etag = "\\"v" + version + "\\"";', '        String etag = "\\"" + Integer.toHexString(doc.hashCode()) + "\\"";')],
                                         '문서 내용으로 계산한 값도 수정과 함께 바뀌어요. 이 입력들에서는 판과 같은 결과예요.')],
                               rejects=[([('        String etag = "\\"v" + version + "\\"";', '        String etag = "\\"" + System.nanoTime() + "\\"";')],
                                         '요청마다 새 태그를 주면 304가 나오지 않아 같은 본문을 매번 다시 보내요.'),
                                        ([('        String etag = "\\"v" + version + "\\"";', '        String etag = "\\"" + doc.length() + "\\"";')],
                                         '글자 수도 길이예요. 길이가 같은 수정을 놓쳐 낡은 문서를 304로 줘요.')]),
                      ]),
             ]),
        dict(title='언제 서버에 다시 물을지 정해요', objectives=['Cache-Control의 max-age·no-cache·no-store가 각각 요청을 건너뛰는지, 확인하는지, 저장하지 않는지 요청 수로 구별하고 앞의 연결 재사용과 묶어요.'],
             units=[
                 dict(title='Cache-Control max-age', objectives=['max-age 동안은 서버에 묻지 않고 가진 본문을 쓰고, 지나면 ETag로 확인한다는 것을 요청 수로 확인해요.'],
                      premise='서버는 모든 응답에 입력으로 받은 Cache-Control 값을 붙여요. 시간은 실제 시계가 아니라 입력에 적은 초예요. get 5는 5초에 읽는다는 뜻이에요.',
                      steps=[
                          step(slug='max-age-skips-request', title='max-age 동안은 서버에 묻지 말고 쓰세요',
                               objectives=['max-age는 확인한 뒤 그 초 동안 요청 없이 써도 된다는 뜻임을 확인하고, 새것인지 판단하는 조건을 써요.'],
                               start=START_NEW,
                               intro=['입력 `max-age=10 get 0 get 5 get 12`는 0초, 5초, 12초에 문서를 읽어요. 지금은 5초에도 서버에 물어 요청이 3번이에요.',
                                      '`checkedAt`은 서버에 마지막으로 확인한 시각이에요. 200이든 304든 확인하면 그 시각으로 바뀌어요.'],
                               know='`Cache-Control: max-age=10`은 받은 뒤 10초 동안 그 응답이 새것(fresh)이라는 뜻이에요. 확인한 뒤 지난 시간(나이)이 max-age보다 작으면 서버에 묻지 않고 가진 본문을 써요. 나이가 max-age가 되면 ETag로 다시 확인해요.',
                               todo=[TODO_RUN_BEFORE + ' 5초 GET 줄과 서버가 받은 요청 수를 보세요.',
                                     '`boolean fresh` 줄을 가진 본문이 있고 `now - checkedAt`이 `maxAge`보다 작을 때 true가 되도록 고치세요.',
                                     TODO_RUN_AFTER, TODO_SUBMIT],
                               starter=S6_START, solution=S6_SOLUTION,
                               tests=[('max-age=10 get 0 get 5 get 12', '0초 GET 200 · 문서 [초안]\n5초 GET 요청 안 함 · 문서 [초안]\n12초 GET 304 · 문서 [초안]\n서버가 받은 요청 2번'),
                                      ('max-age=10 get 0 get 10 get 15 get 21', '0초 GET 200 · 문서 [초안]\n10초 GET 304 · 문서 [초안]\n15초 GET 요청 안 함 · 문서 [초안]\n21초 GET 304 · 문서 [초안]\n서버가 받은 요청 3번'),
                                      ('max-age=10 get 0 edit 최종 get 3 get 11', '0초 GET 200 · 문서 [초안]\n수정 [최종]\n3초 GET 요청 안 함 · 문서 [초안]\n11초 GET 200 · 문서 [최종]\n서버가 받은 요청 2번'),
                                      ('max-age=0 get 0 get 1', '0초 GET 200 · 문서 [초안]\n1초 GET 304 · 문서 [초안]\n서버가 받은 요청 2번')],
                               success='max-age 안의 GET은 요청하지 않고, 지난 뒤 GET은 304나 200으로 확인해요.',
                               complexity=dict(prior='ETag와 304로 본문을 다시 받지 않게 했어요.', new='Cache-Control max-age와 새것 판단(나이 < max-age)',
                                               changed='묻기 전에 새것인지 판단', evidence='요청 안 함 줄과 서버가 받은 요청 수', lines=1),
                               narration=[
                                   ('say', 'max-age=10인 문서를 0초, 5초, 12초에 읽는 경우예요.', 'text:입력 max-age=10 get 0 get 5 get 12는 0초, 5초, 12초에 문서를 읽어요.'),
                                   ('run',),
                                   ('say', '5초 GET도 304로 서버에 물었어요. 서버가 받은 요청은 3번이에요.', 'output'),
                                   ('say', 'fresh가 늘 false라서 한 번도 건너뛰지 않아요.', 'code:boolean fresh = false;'),
                                   ('patch', *FIX6, '가진 본문이 있고 나이가 maxAge보다 작으면 새것이에요.'),
                                   ('run',),
                                   ('say', '5초 GET은 요청 안 함이고, 12초 GET만 304로 확인했어요. 요청은 2번이에요.', 'output'),
                                   ('say', '조심하세요. cachedBody != null을 빼기 쉬워요. 그러면 0초 첫 GET도 나이 0이라 새것으로 보고 빈 문서를 보여 줘요.', 'code:cachedBody != null'),
                                   ('submit',)],
                               review={'조심하세요. cachedBody != null을 빼기 쉬워요. 그러면 0초 첫 GET도 나이 0이라 새것으로 보고 빈 문서를 보여 줘요.':
                                       '나이 비교만 쓰는 것이 흔한 실수예요. checkedAt이 0으로 시작해 첫 GET의 나이도 0이에요. 기록된 오답(본문 확인 없이 나이만 비교)이 0초 GET에서 문서 [null]을 출력해 거절되는 것을 실행으로 확인해요.'},
                               accepts=[([('boolean fresh = cachedBody != null && now - checkedAt < maxAge;', 'boolean fresh = cachedEtag != null && maxAge > now - checkedAt;')],
                                         '200을 받으면 본문과 태그를 함께 기억하므로 태그로 확인해도 같고, 부등식을 뒤집어 써도 같아요.')],
                               rejects=[([('boolean fresh = cachedBody != null && now - checkedAt < maxAge;', 'boolean fresh = now - checkedAt < maxAge;')],
                                         '가진 본문이 없는 첫 GET도 나이 0이라 새것으로 봐서 빈 문서를 보여 줘요.'),
                                        ([('boolean fresh = cachedBody != null && now - checkedAt < maxAge;', 'boolean fresh = cachedBody != null && now - checkedAt <= maxAge;')],
                                         '나이가 max-age와 같으면 이미 새것이 아니에요. 10초 GET은 서버에 확인해야 해요.')]),
                      ]),
                 dict(title='도전: 문서 보기 앱의 캐시', objectives=['연결 재사용, ETag 확인, Cache-Control 세 지시를 한 클라이언트에 함께 지켜요.'],
                      premise='서버 응답의 Cache-Control은 max-age=N, no-cache, no-store 중 하나예요. 앱은 서버가 받은 요청 수, 보낸 본문 바이트, 연결 수를 마지막 줄에 보여 줘요.',
                      steps=[
                          step(slug='cache-directives-challenge', title='세 가지 Cache-Control을 지키고 연결을 다시 쓰세요',
                               objectives=['no-cache는 저장하되 쓸 때마다 304로 확인하고, no-store는 저장하지 않는다는 차이를 요청·바이트·연결 수로 확인하며 클라이언트를 하나로 써요.'],
                               start=START_NEW,
                               intro=['입력 `no-cache get 0 get 1 get 2`로 실행하면 세 GET이 모두 200이고 연결도 3개예요.',
                                      'no-cache는 저장해도 되지만 쓰기 전에 서버에 확인하라는 뜻이에요. 그래서 두 번째부터는 304여야 해요. no-store는 저장하지 말라는 뜻이라 매번 200이 맞아요.'],
                               know='`no-cache`는 이름과 달리 「저장 금지」가 아니에요. 저장하되 쓸 때마다 ETag로 확인하라는 뜻이에요(max-age 0과 같아요). 저장 금지는 `no-store`예요.',
                               todo=[TODO_RUN_BEFORE + ' 세 GET의 상태 코드와 마지막 줄의 요청·본문·연결 수를 보세요.',
                                     '`고칠 곳(1)`의 `HttpClient client` 줄을 `while` 반복문 위로 옮겨 클라이언트를 한 번만 만드세요.',
                                     '`고칠 곳(2)`의 `boolean store` 줄을 `cacheControl`이 `no-store`일 때만 false가 되도록 고치세요.',
                                     TODO_RUN_AFTER, TODO_SUBMIT],
                               starter=S7_START, solution=S7_SOLUTION,
                               tests=[('no-cache get 0 get 1 get 2', '0초 GET 200 · 문서 [초안]\n1초 GET 304 · 문서 [초안]\n2초 GET 304 · 문서 [초안]\n서버가 받은 요청 3번 · 보낸 본문 6바이트 · 연결 수 1'),
                                      ('no-store get 0 get 1 get 2', '0초 GET 200 · 문서 [초안]\n1초 GET 200 · 문서 [초안]\n2초 GET 200 · 문서 [초안]\n서버가 받은 요청 3번 · 보낸 본문 18바이트 · 연결 수 1'),
                                      ('max-age=5 get 0 get 3 edit 최종본 get 4 get 6', '0초 GET 200 · 문서 [초안]\n3초 GET 요청 안 함 · 문서 [초안]\n수정 [최종본]\n4초 GET 요청 안 함 · 문서 [초안]\n6초 GET 200 · 문서 [최종본]\n서버가 받은 요청 2번 · 보낸 본문 15바이트 · 연결 수 1'),
                                      ('no-cache get 0 edit 최종본 get 1 get 2', '0초 GET 200 · 문서 [초안]\n수정 [최종본]\n1초 GET 200 · 문서 [최종본]\n2초 GET 304 · 문서 [최종본]\n서버가 받은 요청 3번 · 보낸 본문 15바이트 · 연결 수 1')],
                               success='no-cache는 304로 확인하고, no-store는 매번 200으로 받고, max-age 안에서는 묻지 않으며, 연결은 1개예요.',
                               complexity=dict(prior='연결 재사용, 304, max-age를 따로 고쳐 봤어요.', new='no-cache와 no-store의 차이, 세 동작의 조합',
                                               changed='클라이언트를 하나로, 저장 금지를 no-store로만', evidence='GET의 상태 코드와 요청·본문·연결 수', lines=3),
                               narration=[
                                   ('say', 'no-cache 문서를 0초, 1초, 2초에 읽는 경우예요.', 'text:입력 no-cache get 0 get 1 get 2로 실행하면 세 GET이 모두 200이고 연결도 3개예요.'),
                                   ('run',),
                                   ('say', '세 GET이 모두 200이에요. 본문은 18바이트를 보냈고 연결은 3개예요.', 'output'),
                                   ('say', '먼저 연결이요. 요청마다 새 클라이언트를 만들고 있어요.', 'code:HttpClient client = HttpClient.newBuilder().version(HttpClient.Version.HTTP_1_1).build();'),
                                   ('patch', *FIX7A, '반복문 위에서 클라이언트를 한 번 만들어요.'),
                                   ('patch', *FIX7B, '반복문 안의 클라이언트 줄은 지워요.'),
                                   ('run',),
                                   ('say', '연결 수가 1이 됐어요. 그런데 아직 세 GET이 모두 200이에요.', 'output'),
                                   ('say', 'no로 시작하면 저장하지 않아서 no-cache 응답도 버리고 있어요.', 'code:boolean store = !cacheControl.startsWith("no-");'),
                                   ('patch', *FIX7C, 'no-store일 때만 저장하지 않아요.'),
                                   ('run',),
                                   ('say', '이제 1초와 2초 GET이 304예요. 본문은 6바이트만 보냈어요.', 'output'),
                                   ('say', '조심하세요. no-cache를 저장 금지로 읽기 쉬워요. 그러면 확인만 하면 될 본문을 매번 다시 받아요.', 'text:no-cache는 이름과 달리 「저장 금지」가 아니에요.'),
                                   ('submit',)],
                               review={'조심하세요. no-cache를 저장 금지로 읽기 쉬워요. 그러면 확인만 하면 될 본문을 매번 다시 받아요.':
                                       'no-cache를 no-store로 읽는 것이 이 지시의 대표적인 오해예요. 시작 코드와 기록된 오답이 no-cache 입력에서 매번 200을 받아 거절되는 것을 실행으로 확인해요.'},
                               accepts=[([('                boolean store = !cacheControl.equals("no-store");', '                boolean store = !"no-store".equals(cacheControl);')],
                                         '비교하는 순서를 바꿔도 no-store일 때만 false예요.')],
                               rejects=[([('                boolean store = !cacheControl.equals("no-store");', '                boolean store = true;')],
                                         'no-store 응답도 저장하면 다음 GET에 태그를 보내 304를 받아요. 저장하지 말라는 지시를 어겨요.'),
                                        ([('                boolean store = !cacheControl.equals("no-store");', '                boolean store = !cacheControl.equals("no-cache");')],
                                         'no-cache를 저장 금지로 읽으면 확인만 하면 될 본문을 매번 다시 받아요.'),
                                        ([('                HttpResponse<String> response = client.send(',
                                           '                HttpClient perRequest = HttpClient.newBuilder().version(HttpClient.Version.HTTP_1_1).build();\n                HttpResponse<String> response = perRequest.send(')],
                                         '요청마다 새 클라이언트로 보내면 결과는 맞아도 연결 수가 요청 수만큼 늘어요.')]),
                      ]),
             ]),
    ],
)
LESSON.update(
    after='network-http', sequence_prerequisites=['network-http'],
    sequence_rationale=('http_deep_rationale',
                        'HTTP 심화 수업 A(http-reuse-cache)는 네트워크 · HTTP 요청과 응답 읽기(network-http) 바로 뒤에 둔다. '
                        'JDK HttpServer·HttpClient만 쓰고 선수는 network-http다(주소·포트·TCP 수업을 거쳐 온다). '
                        '기존 수업의 상대 순서와 선수 관계는 유지한다(2026-12-07 #31).'),
    release={'at': '2026-12-07T00:00:00Z', 'summary': 'HTTP 연결 재사용과 캐시 검증 수업을 추가했어요.',
             'reason': '이슈 #31(#10 분할)로 JDK HttpServer·HttpClient만 쓰는 HTTP 심화 선택 수업을 만들었어요.',
             'details': ['요청 여러 번의 연결 수, Connection: close, ETag·If-None-Match·304, Cache-Control의 max-age·no-cache·no-store를 7단계로 다뤄요.',
                         '모두 기존 JDK 25 단일 파일 실행으로 채점해요. 새 플레이어가 필요하지 않아요.',
                         '기존 수업의 순서·문제·학습 기록은 그대로예요. 새 수업은 HTTP 요청과 응답 읽기 다음에 연결해요.']},
    openings=['이 수업에서는 HTTP 요청을 보낼 때 연결과 본문을 언제 다시 쓰는지 배워요.',
              '먼저 요청 여러 번이 연결 몇 개를 쓰는지 세요. 그다음 ETag와 304로 본문을 아끼고, 마지막엔 Cache-Control로 서버에 언제 물을지 정해요.'],
    challenge_reason='연결 재사용, ETag 확인, Cache-Control 세 지시를 한 클라이언트에 묶는 마지막 문제를 요청 수·보낸 바이트·연결 수의 실제 실행 출력으로 채점해요.',
)
