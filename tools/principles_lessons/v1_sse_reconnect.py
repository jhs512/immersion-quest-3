"""V1 실시간 수업 A(이슈 #32): SSE 한 줄 수신 → 빈 줄로 끝나는 이벤트 → 끊긴 뒤 재연결 → Last-Event-ID → 놓친 알림 다시 보내기 → 번호로 중복·빠짐 판정.

JDK 25 단일 파일 하나가 루프백 빈 포트에 com.sun.net.httpserver.HttpServer로 SSE 서버를 띄우고, 같은 프로그램의
java.net.http.HttpClient가 응답 본문을 줄 단위로 읽어 브라우저의 EventSource처럼 이벤트를 만들어요. 기존 `java`
런타임으로 채점하므로 앱 릴리스·라이브러리 묶음이 필요 없어요. 끊김과 재연결은 입력의 시간 순서로 일어나서
출력이 늘 같아요(시간 지연에 기대지 않아요). 재연결·유실은 이벤트 번호(id)의 순서로 판정해요.
"""
from common import START_NEW, TODO_RUN_BEFORE, TODO_RUN_AFTER, TODO_SUBMIT, java_lesson

ADDED_ON = '2026-12-07'
APPROVAL = dict(
    status='approved', mode='delegated_scope', by='오너의 위임 결정(2026-12-06, 이슈 #10 분할 계획 6절)',
    evidence='2026-12-06 오너 결정: #10을 하위 이슈 #21~#34로 나누고 「사람 검토 없이 위임 진행. 검증은 실제 실행 근거로 보고」. '
             '#32 수업 A 범위(SSE 한 줄 수신 → 끊긴 뒤 재연결 → Last-Event-ID로 빠진 이벤트 재전송, JDK만, 옛 초안 원본이 없어 새로 작성)로 만든 수업이에요. '
             '이 PRD와 문제 내용을 사람이 개별 검토했다고 주장하지 않아요.')


def step(**fields):
    fields.setdefault('language', 'java')
    fields.setdefault('start', START_NEW)
    return fields


# ---------------------------------------------------------------- chapter 1: 한 연결로 계속 받기
ONE_IMPORTS = r"""import com.sun.net.httpserver.HttpExchange;
import com.sun.net.httpserver.HttpServer;
import java.io.IOException;
import java.io.OutputStream;
import java.net.InetAddress;
import java.net.InetSocketAddress;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.nio.charset.StandardCharsets;
import java.util.Scanner;
import java.util.stream.Stream;
"""

ONE_SERVER_HEAD = r"""
// 알림 서버와 알림을 받는 클라이언트를 한 프로그램에서 함께 띄워요.
class Main {
    // 입력에 적힌 알림 이름이에요. 서버가 이 순서대로 보내요.
    static String[] alerts;

    // 서버: GET /events 요청 하나에 응답을 열어 두고, 알림을 차례로 써요.
    static void events(HttpExchange exchange) throws IOException {
"""
TYPE_PLAIN = r"""        // 고칠 곳: 응답의 종류(Content-Type)를 알려요.
        exchange.getResponseHeaders().set("Content-Type", "text/plain; charset=utf-8");
"""
TYPE_STREAM = r"""        // SSE 응답이라고 알려요. 클라이언트는 이 종류일 때만 이벤트로 읽어요.
        exchange.getResponseHeaders().set("Content-Type", "text/event-stream; charset=utf-8");
"""
ONE_SERVER_BODY = r"""        // 길이 0은 「길이를 미리 정하지 않고 계속 써요」라는 뜻이에요.
        exchange.sendResponseHeaders(200, 0);
        OutputStream out = exchange.getResponseBody();
        for (String alert : alerts) {
"""
WRITE_BLANK = r"""            // 알림 하나 = data 줄 하나 + 빈 줄 하나예요.
            out.write(("data: " + alert + "\n\n").getBytes(StandardCharsets.UTF_8));
"""
WRITE_NO_BLANK = r"""            // 고칠 곳: 알림 하나를 써요.
            out.write(("data: " + alert + "\n").getBytes(StandardCharsets.UTF_8));
"""
ONE_SERVER_TAIL = r"""            // 쓴 것을 바로 내보내요. 실제 서버는 알림이 생길 때마다 이렇게 써요.
            out.flush();
        }
        // 응답을 닫으면 연결이 끊겨요.
        exchange.close();
    }

    public static void main(String[] args) throws Exception {
        alerts = new Scanner(System.in).nextLine().trim().split(" ");
        HttpServer server = HttpServer.create(new InetSocketAddress(InetAddress.getLoopbackAddress(), 0), 0);
        server.createContext("/events", Main::events);
        server.start();
        // try-finally: 오류가 나도 서버를 멈춰 프로그램이 끝나요.
        try {
            URI uri = URI.create("http://127.0.0.1:" + server.getAddress().getPort() + "/events");
            HttpClient client = HttpClient.newHttpClient();
            // 클라이언트: 브라우저의 EventSource처럼 응답 본문을 줄 단위로 읽어요.
            HttpResponse<Stream<String>> response = client.send(HttpRequest.newBuilder(uri).build(), HttpResponse.BodyHandlers.ofLines());
            String type = response.headers().firstValue("Content-Type").orElse("없음");
            // EventSource는 text/event-stream이 아닌 응답을 이벤트로 읽지 않아요.
            if (!type.startsWith("text/event-stream")) {
                System.out.println("거절 · Content-Type " + type);
                return;
            }
            System.out.println("연결 열림");
            String data = null;
            for (String line : (Iterable<String>) response.body()::iterator) {
                if (line.startsWith("data:")) {
                    // data 줄이 여러 개면 한 알림으로 이어 붙여요.
                    data = (data == null ? "" : data + " / ") + line.substring(5).trim();
                } else if (line.isEmpty() && data != null) {
                    // 빈 줄을 만나면 모아 둔 알림 하나가 완성돼요.
                    System.out.println("  받음 " + data);
                    data = null;
                }
            }
            // 본문이 끝났는데 빈 줄을 못 만난 data는 알림이 되지 못하고 버려져요.
            System.out.println("연결 끊김");
        } finally {
            server.stop(0);
        }
    }
}
"""

S1_START = ONE_IMPORTS + ONE_SERVER_HEAD + TYPE_PLAIN + ONE_SERVER_BODY + WRITE_BLANK + ONE_SERVER_TAIL
FIX1 = (TYPE_PLAIN, TYPE_STREAM)
S1_SOLUTION = S1_START.replace(*FIX1)

S2_START = ONE_IMPORTS + ONE_SERVER_HEAD + TYPE_STREAM + ONE_SERVER_BODY + WRITE_NO_BLANK + ONE_SERVER_TAIL
FIX2 = (WRITE_NO_BLANK, WRITE_BLANK)
S2_SOLUTION = S2_START.replace(*FIX2)

# ---------------------------------------------------------------- chapter 2: 끊겨도 이어 받기
TWO_IMPORTS = r"""import com.sun.net.httpserver.HttpExchange;
import com.sun.net.httpserver.HttpServer;
import java.io.IOException;
import java.io.OutputStream;
import java.net.InetAddress;
import java.net.InetSocketAddress;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.nio.charset.StandardCharsets;
import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Deque;
import java.util.List;
import java.util.Scanner;
import java.util.stream.Stream;
"""

TWO_SERVER_HEAD = r"""
// 알림 서버와 알림을 받는 클라이언트를 한 프로그램에서 함께 띄워요.
class Main {
    // 입력은 시간 순서로 일어나는 일이에요. 알림 이름, 끊김(연결이 끊겨요), 재연결(클라이언트가 다시 붙어요)이 섞여 있어요.
    static Deque<String> timeline;
    // 서버가 지금까지 만든 알림이에요. 알림 번호는 자리 + 1이에요(1번, 2번, …).
    static List<String> log = new ArrayList<>();
    // 연결이 끊긴 채 다음 연결을 기다리는 중인지 기억해요.
    static boolean dropped = false;

    // 알림 하나를 이벤트 형식(id 줄, data 줄, 빈 줄)으로 써요.
    static void send(OutputStream out, int number) throws IOException {
        out.write(("id: " + number + "\ndata: " + log.get(number - 1) + "\n\n").getBytes(StandardCharsets.UTF_8));
        out.flush();
    }

    // 서버: 연결마다 놓친 알림을 다시 보내고, 연결된 동안 생기는 알림을 보내요.
    static void events(HttpExchange exchange) throws IOException {
        if (timeline.isEmpty()) {
            // 더 보낼 알림이 없어요. 204는 「다시 연결하지 마세요」라는 뜻이에요.
            exchange.sendResponseHeaders(204, -1);
            exchange.close();
            return;
        }
        exchange.getResponseHeaders().set("Content-Type", "text/event-stream; charset=utf-8");
        exchange.sendResponseHeaders(200, 0);
        OutputStream out = exchange.getResponseBody();
        if (dropped) {
            // 끊긴 동안 생긴 알림은 기록만 돼요. 그때는 연결된 클라이언트가 없었거든요.
            while (!timeline.peek().equals("재연결")) log.add(timeline.poll());
            timeline.poll();
            dropped = false;
        }
        String last = exchange.getRequestHeaders().getFirst("Last-Event-ID");
        if (last != null) {
"""
REPLAY_OK = r"""            // 클라이언트가 마지막으로 받은 번호 뒤의 알림부터 다시 보내요.
            for (int number = Integer.parseInt(last) + 1; number <= log.size(); number++) send(out, number);
"""
REPLAY_FROM_LAST = r"""            // 고칠 곳: 클라이언트가 마지막으로 받은 번호부터 다시 보내요.
            for (int number = Integer.parseInt(last); number <= log.size(); number++) send(out, number);
"""
REPLAY_RECENT = r"""            // 이 서버는 기억이 작아요. Last-Event-ID 값은 보지 않고 최근 알림 2개를 다시 보내요.
            for (int number = Math.max(1, log.size() - 1); number <= log.size(); number++) send(out, number);
"""
TWO_SERVER_TAIL = r"""        }
        while (!timeline.isEmpty()) {
            String next = timeline.poll();
            if (next.equals("끊김")) {
                dropped = true;
                break;
            }
            log.add(next);
            send(out, log.size());
        }
        // 응답을 닫으면 연결이 끊겨요.
        exchange.close();
    }

    public static void main(String[] args) throws Exception {
        timeline = new ArrayDeque<>(Arrays.asList(new Scanner(System.in).nextLine().trim().split(" ")));
        HttpServer server = HttpServer.create(new InetSocketAddress(InetAddress.getLoopbackAddress(), 0), 0);
        server.createContext("/events", Main::events);
        server.start();
        // try-finally: 오류가 나도 서버를 멈춰 프로그램이 끝나요.
        try {
            URI uri = URI.create("http://127.0.0.1:" + server.getAddress().getPort() + "/events");
            HttpClient client = HttpClient.newHttpClient();
            // 마지막으로 받은 알림 번호예요. 아직 받은 게 없으면 null이에요.
            String lastId = null;
"""
CLIENT_LOOP = r"""            // 클라이언트: 브라우저의 EventSource처럼 끊기면 다시 연결해요. 이 수업에서는 5번까지만 시도해요.
            for (int attempt = 1; attempt <= 5; attempt++) {
                HttpRequest.Builder request = HttpRequest.newBuilder(uri);
"""
HEADER_NONE = r"""                // 고칠 곳: 다시 연결할 때 서버에 알려 줄 것이 있어요.
"""
HEADER_SENT = r"""                // 받은 적이 있으면 마지막 번호를 Last-Event-ID로 알려요.
                if (lastId != null) request.header("Last-Event-ID", lastId);
"""
CLIENT_READ = r"""                HttpResponse<Stream<String>> response = client.send(request.build(), HttpResponse.BodyHandlers.ofLines());
                if (response.statusCode() == 204) {
                    System.out.println("연결 " + attempt + ": 204 · 더 받을 알림 없음");
                    break;
                }
                System.out.println("연결 " + attempt + ": 열림");
                String data = null;
                for (String line : (Iterable<String>) response.body()::iterator) {
                    if (line.startsWith("id:")) {
                        // id 줄의 번호를 마지막으로 받은 번호로 기억해요.
                        lastId = line.substring(3).trim();
                    } else if (line.startsWith("data:")) {
                        data = (data == null ? "" : data + " / ") + line.substring(5).trim();
                    } else if (line.isEmpty() && data != null) {
                        System.out.println("  받음 #" + lastId + " " + data);
                        data = null;
                    }
                }
                System.out.println("  끊김");
"""
STOP_ON_DROP = r"""                // 고칠 곳: 연결이 끊기면 여기서 멈춰요.
                break;
"""
GO_ON_DROP = r"""                // 멈추지 않으면 반복문이 다시 돌아 새로 연결해요.
"""
CLIENT_TAIL = r"""            }
        } finally {
            server.stop(0);
        }
    }
}
"""

S3_START = (TWO_IMPORTS + TWO_SERVER_HEAD + REPLAY_OK + TWO_SERVER_TAIL + CLIENT_LOOP + HEADER_NONE
            + CLIENT_READ + STOP_ON_DROP + CLIENT_TAIL)
FIX3 = (STOP_ON_DROP, GO_ON_DROP)
S3_SOLUTION = S3_START.replace(*FIX3)

S4_START = S3_SOLUTION
FIX4 = (HEADER_NONE, HEADER_SENT)
S4_SOLUTION = S4_START.replace(*FIX4)

S5_START = S4_SOLUTION.replace(REPLAY_OK, REPLAY_FROM_LAST)
FIX5 = (REPLAY_FROM_LAST, REPLAY_OK)
S5_SOLUTION = S5_START.replace(*FIX5)

# Challenge: a server that replays the two most recent alerts whatever the client says. The client
# tells duplicates (number not above the last seen) from gaps (number jumps) by the id order alone.
SEEN_VAR = r"""            String lastId = null;
"""
SEEN_VARS = r"""            String lastId = null;
            // 화면에 보여 준 마지막 알림 번호예요.
            int seen = 0;
"""
SHOW_ALL = r"""                    } else if (line.isEmpty() && data != null) {
                        System.out.println("  받음 #" + lastId + " " + data);
                        data = null;
                    }
"""
SHOW_CHECKED_START = r"""                    } else if (line.isEmpty() && data != null) {
                        int number = Integer.parseInt(lastId);
                        // 고칠 곳: 번호를 보고 이미 받은 알림은 버리고, 건너뛴 번호가 있으면 빠짐을 알려요.
                        System.out.println("  받음 #" + number + " " + data);
                        seen = number;
                        data = null;
                    }
"""
CHECK_BEFORE = r"""                        // 고칠 곳: 번호를 보고 이미 받은 알림은 버리고, 건너뛴 번호가 있으면 빠짐을 알려요.
                        System.out.println("  받음 #" + number + " " + data);
                        seen = number;
"""
CHECK_AFTER = r"""                        // 번호가 본 것보다 크지 않으면 이미 받은 알림이에요. 다시 보여 주지 않아요.
                        if (number > seen) {
                            // 번호가 1보다 크게 뛰면 그 사이 알림은 영영 못 받은 거예요.
                            if (number > seen + 1) System.out.println("  빠짐 " + (number - seen - 1) + "개");
                            System.out.println("  받음 #" + number + " " + data);
                            seen = number;
                        }
"""
S6_START = (S4_SOLUTION.replace(REPLAY_OK, REPLAY_RECENT).replace(SEEN_VAR, SEEN_VARS)
            .replace(SHOW_ALL, SHOW_CHECKED_START))
FIX6 = (CHECK_BEFORE, CHECK_AFTER)
S6_SOLUTION = S6_START.replace(*FIX6)


def out3(*connections):
    """Expected output: each connection is a list of received lines; the run ends with a 204."""
    lines = []
    for index, received in enumerate(connections, 1):
        lines.append(f'연결 {index}: 열림')
        lines += [f'  {item}' for item in received]
        lines.append('  끊김')
    lines.append(f'연결 {len(connections) + 1}: 204 · 더 받을 알림 없음')
    return '\n'.join(lines)


LESSON = java_lesson(
    key='sse-reconnect', folder='sse_reconnect', pilot='흐', revision=1,
    category='network', category_title='네트워크', track=None,
    category_evidence='HTTP 응답 하나를 열어 둔 채 서버가 알림을 보내는 SSE(text/event-stream)의 형식, 끊긴 뒤 재연결, Last-Event-ID 재전송을 실제 루프백 연결로 다루는 네트워크 심화 수업이에요.',
    track_evidence='트랙 없음: 새 수업의 트랙(필수·고급)은 사용자 승인 없이 정하지 않아요.',
    added_on=ADDED_ON, approval=APPROVAL,
    origin='이슈 #32 수업 A(#10 분할, 2026-12-06 오너 위임 결정)로 새로 만든 실시간 통신 선택 수업.',
    decided_by='오너 위임: 2026-12-06 #10 분할 계획 결정(분류는 작성자 판단)',
    title='SSE · 서버가 먼저 보내는 한 줄',
    audience='HTTP 요청과 응답, 연결 재사용과 캐시 검증 수업을 마친 자바 학습자. HTTP 상태 줄·헤더·본문과 TCP 연결을 구별할 수 있는 사람',
    prerequisites=['HTTP 요청 줄·상태 줄·헤더·본문을 구별해요(네트워크 · HTTP 요청과 응답 읽기).',
                   'TCP 연결이 맺어져 있어야 데이터가 오가고, 응답이 끝나면 연결이 닫힐 수 있다는 것을 알아요(TCP, 연결 재사용과 캐시 검증 수업).',
                   'JDK HttpServer·HttpClient로 한 프로그램 안에서 루프백 요청을 보내 봤어요(연결 재사용과 캐시 검증 수업).'],
    objectives=['SSE는 응답 하나를 열어 둔 채 서버가 text/event-stream 형식으로 이벤트를 계속 쓰는 HTTP라는 것을 확인하고, 이벤트가 빈 줄에서 끝난다는 것을 출력으로 봐요.',
                '연결이 끊기면 클라이언트가 다시 연결하고, 204가 오면 멈추는 흐름을 만들어요.',
                '끊긴 동안 생긴 알림을 Last-Event-ID와 이벤트 번호로 다시 받아요. 번호 순서로 빠짐과 중복을 판정해요.'],
    scope=['JDK HttpServer로 만든 SSE 서버(Content-Type text/event-stream, data·id 줄, 빈 줄로 끝나는 이벤트, 204로 재연결 멈춤), '
           'HttpClient로 본문을 줄 단위로 읽는 EventSource 모형(재연결, Last-Event-ID 요청 헤더), '
           '서버의 알림 기록과 「마지막 번호 뒤부터」 다시 보내기, 이벤트 번호로 판정하는 빠짐·중복. 끊김과 재연결은 입력의 시간 순서로 일어나요.'],
    out_of_scope=['브라우저의 EventSource API와 자바스크립트', 'event·retry 필드와 재연결 지연 시간', 'HTTP/2 위의 SSE와 연결 수 제한',
                  '프록시·로드 밸런서의 버퍼링과 시간 제한', '여러 서버가 알림 기록을 나눠 갖는 구성', 'WebSocket(다음 수업)'],
    sources=[
        ('https://html.spec.whatwg.org/multipage/server-sent-events.html#parsing-an-event-stream',
         '이벤트 스트림은 text/event-stream 형식의 줄이에요. data 줄을 모았다가 빈 줄을 만나면 이벤트 하나를 내보내고, 스트림이 빈 줄 없이 끝나면 마지막 이벤트는 버려요.',
         'HTML 표준 9.2.6(이벤트 스트림 해석)이에요. 이 수업의 클라이언트는 data·id 줄과 빈 줄만 따르는 작은 모형이에요. 빈 줄을 빼면 알림 0개가 되는 것을 실행으로 확인해요.'),
        ('https://html.spec.whatwg.org/multipage/server-sent-events.html#sse-processing-model',
         'EventSource는 응답의 Content-Type이 text/event-stream이 아니면 연결에 실패해요. 연결이 끝나면 다시 연결하고, 다시 연결할 때 마지막 이벤트 ID를 Last-Event-ID 헤더로 보내요. 204 No Content를 받으면 다시 연결하지 않아요.',
         'HTML 표준 9.2.3(처리 모델)이에요. 재연결 지연 시간은 이 수업에서 다루지 않고, 끊김은 입력의 순서로 일어나요.'),
        ('https://docs.oracle.com/en/java/javase/25/docs/api/java.net.http/java/net/http/HttpResponse.BodyHandlers.html#ofLines()',
         'BodyHandlers.ofLines()는 응답 본문을 줄의 Stream으로 줘요. 서버가 응답을 닫을 때까지 줄을 차례로 읽을 수 있어요.',
         '공식 API 설명이에요. 서버가 응답을 닫으면 줄 읽기가 끝나고, 클라이언트가 그것을 「끊김」으로 보는 것을 실행으로 확인해요.'),
        ('https://docs.oracle.com/en/java/javase/25/docs/api/jdk.httpserver/com/sun/net/httpserver/HttpExchange.html#sendResponseHeaders(int,long)',
         'sendResponseHeaders의 길이가 0이면 길이를 정하지 않고 본문을 이어 쓰고(청크 전송), -1이면 본문이 없어요.',
         '공식 API 설명이에요. 200은 길이 0으로 열어 두고, 204는 -1로 본문 없이 보내요.'),
    ],
    description='한 프로그램 안의 알림 서버와 알림 받는 클라이언트를 고쳐요. 끊김과 재연결이 입력의 순서대로 일어나고, 받은 알림의 번호로 빠짐과 중복을 세요.',
    brief=('SSE(Server-Sent Events)로 서버가 먼저 알림을 보내고, 끊긴 뒤 다시 이어 받는 법을 다뤄요.',
           '주문 알림 서버가 열어 둔 응답에 알림을 쓰고, 클라이언트가 끊겨도 놓친 알림까지 받게 고쳐요.',
           ['응답 하나를 열어 두고 이벤트를 계속 받아요.', '끊기면 다시 연결하고, 204면 멈춰요.', 'Last-Event-ID와 번호로 놓친 알림을 찾아요.'],
           '실제 JDK 25의 HttpServer·HttpClient로 루프백 빈 포트에서 실행해요. 끊김과 재연결은 입력에 적은 순서대로 일어나요.',
           '클라이언트가 묻지 않아도 서버가 먼저 알림을 보내려면 연결을 어떻게 써야 할까요?'),
    representative=dict(slug='ids-tell-gaps-and-duplicates', expected_action='알림 번호가 본 것보다 크지 않으면 버리고, 1보다 크게 뛰면 빠진 개수를 출력해요.',
                        acceptance='최근 2개를 다시 보내는 서버에서도 같은 알림이 두 번 보이지 않고, 끊긴 동안 놓친 알림은 「빠짐 n개」로 보여야 해요.',
                        reset='준비 코드와 입력으로 돌아가요.', narration='재연결 뒤 #2를 두 번 받는 것을 보고, 번호 비교로 중복을 버리고 빠짐을 세게 고쳐 다시 실행해요.'),
    chapters=[
        dict(title='응답 하나로 계속 받아요', objectives=['SSE는 끝나지 않은 HTTP 응답에 서버가 이벤트를 이어 쓰는 방식이라는 것을 확인하고, 응답 종류와 이벤트의 끝을 구별해요.'],
             units=[
                 dict(title='text/event-stream과 빈 줄', objectives=['Content-Type이 text/event-stream이어야 클라이언트가 응답을 이벤트로 읽는다는 것을 확인해요.',
                                                                   'data 줄은 빈 줄을 만나야 알림 하나가 된다는 것을 확인해요.'],
                      premise='한 자바 프로그램이 루프백의 빈 포트에 알림 서버를 띄워요. 같은 프로그램의 클라이언트가 GET /events를 보내고, 서버는 응답을 바로 끝내지 않고 입력의 알림을 차례로 써요. 클라이언트는 브라우저의 EventSource처럼 본문을 줄 단위로 읽어요.',
                      steps=[
                          step(slug='event-stream-type', title='클라이언트가 거절한 응답의 종류를 고치세요',
                               objectives=['SSE 응답의 Content-Type은 text/event-stream이어야 하고, 아니면 클라이언트가 이벤트로 읽지 않는다는 것을 확인해요.'],
                               intro=['입력은 서버가 보낼 알림 이름이에요. 입력 `주문 결제`로 실행하면 클라이언트가 응답을 거절해요.',
                                      '서버는 응답 하나를 열어 두고 알림을 `data: 이름` 줄로 이어 써요. 다 쓰면 응답을 닫아요.'],
                               know='SSE(Server-Sent Events)는 새 프로토콜이 아니라 끝나지 않은 HTTP 응답이에요. 응답 헤더 `Content-Type: text/event-stream`이 「이 본문은 이벤트 줄이에요」라는 표시예요. 브라우저의 EventSource는 이 종류가 아니면 연결에 실패해요.',
                               todo=[TODO_RUN_BEFORE + ' 클라이언트가 출력한 Content-Type을 보세요.',
                                     '`고칠 곳` 아래 줄의 Content-Type 값을 `text/event-stream; charset=utf-8`로 바꾸세요.',
                                     TODO_RUN_AFTER, TODO_SUBMIT],
                               starter=S1_START, solution=S1_SOLUTION,
                               tests=[('주문 결제', '연결 열림\n  받음 주문\n  받음 결제\n연결 끊김'),
                                      ('배송', '연결 열림\n  받음 배송\n연결 끊김'),
                                      ('주문 결제 배송 도착', '연결 열림\n  받음 주문\n  받음 결제\n  받음 배송\n  받음 도착\n연결 끊김')],
                               success='클라이언트가 연결을 열고 입력의 알림을 차례로 받아요.',
                               complexity=dict(prior='HTTP 응답 헤더와 본문을 루프백 연결에서 읽어 봤어요.', new='SSE 응답 종류 text/event-stream',
                                               changed='응답 Content-Type을 text/plain에서 text/event-stream으로', evidence='클라이언트의 거절·연결 열림 출력과 받은 알림', lines=1),
                               narration=[
                                   ('say', '서버가 주문과 결제 두 알림을 보내는 코드예요.', 'text:입력 주문 결제로 실행하면 클라이언트가 응답을 거절해요.'),
                                   ('run',),
                                   ('say', '거절이 나왔어요. Content-Type이 text/plain이래요.', 'output'),
                                   ('say', '서버는 알림을 썼지만, 클라이언트는 응답 종류부터 확인하고 멈췄어요.', 'code:if (!type.startsWith("text/event-stream")) {'),
                                   ('patch', *FIX1, '응답 종류를 text/event-stream으로 바꿔요.'),
                                   ('run',),
                                   ('say', '이번엔 연결 열림 뒤에 주문, 결제를 받았어요. 마지막에 연결 끊김이고요.', 'output'),
                                   ('say', '요청은 한 번인데 알림 둘이 같은 응답으로 왔어요. 이게 SSE예요.', 'text:SSE(Server-Sent Events)는 새 프로토콜이 아니라 끝나지 않은 HTTP 응답이에요.'),
                                   ('say', '조심하세요. 본문이 같으니 종류는 상관없다고 넘기기 쉬워요. text/event-stream만 이벤트로 읽어요.', 'code:exchange.getResponseHeaders().set("Content-Type", "text/event-stream; charset=utf-8");'),
                                   ('submit',)],
                               review={'조심하세요. 본문이 같으니 종류는 상관없다고 넘기기 쉬워요. text/event-stream만 이벤트로 읽어요.':
                                       '본문 줄만 맞으면 된다는 것이 이 스텝의 실제 오해예요. 기록된 오답(text/html, application/json으로 바꿈)이 모두 「거절」로 끝나 거절되는 것을 실행으로 확인해요.'},
                               accepts=[([('"text/event-stream; charset=utf-8"', '"text/event-stream"')],
                                         'charset을 빼도 종류는 text/event-stream이에요. SSE 본문은 늘 UTF-8이에요.'),
                                        ([('exchange.getResponseHeaders().set("Content-Type", "text/event-stream; charset=utf-8");',
                                           'exchange.getResponseHeaders().add("Content-Type", "text/event-stream; charset=utf-8");')],
                                         'add로 붙여도 이 응답의 Content-Type은 하나뿐이라 같아요.')],
                               rejects=[([('"text/event-stream; charset=utf-8"', '"application/json; charset=utf-8"')],
                                         '본문이 이벤트 줄이어도 종류가 JSON이면 클라이언트가 이벤트로 읽지 않아요.'),
                                        ([('"text/event-stream; charset=utf-8"', '"text/html; charset=utf-8"')],
                                         'text/html은 웹 문서라는 뜻이에요. 이벤트 스트림으로 읽지 않아요.')]),
                          step(slug='blank-line-ends-event', title='알림이 하나도 안 보이는 서버를 고치세요',
                               objectives=['SSE 이벤트는 빈 줄에서 끝나고, 빈 줄 없이 끝난 data는 버려진다는 것을 확인해요.'],
                               intro=['응답 종류는 고쳐 둔 서버예요. 입력 `주문 결제`로 실행하면 연결은 열리는데 받은 알림이 없어요.',
                                      '서버는 알림마다 `data: 이름` 한 줄만 쓰고 있어요.'],
                               know='이벤트 스트림에서 이벤트 하나는 `data:` 줄들과 그 뒤의 빈 줄 하나예요. 클라이언트는 data 줄을 모아 두었다가 빈 줄을 만나야 알림을 내보내요. 줄 끝은 `\\n`, 빈 줄은 `\\n`이 두 번 이어진 자리예요.',
                               todo=[TODO_RUN_BEFORE + ' `연결 열림`과 `연결 끊김` 사이에 받은 알림이 있는지 보세요.',
                                     '`고칠 곳` 아래 줄이 알림마다 빈 줄까지 쓰도록 바꾸세요.',
                                     TODO_RUN_AFTER, TODO_SUBMIT],
                               starter=S2_START, solution=S2_SOLUTION,
                               tests=[('주문 결제', '연결 열림\n  받음 주문\n  받음 결제\n연결 끊김'),
                                      ('배송', '연결 열림\n  받음 배송\n연결 끊김'),
                                      ('주문 결제 배송', '연결 열림\n  받음 주문\n  받음 결제\n  받음 배송\n연결 끊김')],
                               success='알림마다 빈 줄로 끝나 클라이언트가 알림을 하나씩 받아요.',
                               complexity=dict(prior='SSE 응답 종류를 맞춰 연결을 열어 봤어요.', new='빈 줄로 끝나는 이벤트',
                                               changed='알림마다 data 줄 뒤에 빈 줄을 씀', evidence='받은 알림의 수와 내용', lines=1),
                               narration=[
                                   ('say', '이번엔 응답 종류는 맞는데, 받은 알림이 없다고 해요.', 'text:입력 주문 결제로 실행하면 연결은 열리는데 받은 알림이 없어요.'),
                                   ('run',),
                                   ('say', '연결 열림, 연결 끊김뿐이에요. 사이에 받음이 하나도 없죠.', 'output'),
                                   ('say', '서버는 data 줄만 쓰고 줄바꿈은 한 번이에요. 빈 줄이 없어요.', 'code:out.write(("data: " + alert + "\\n").getBytes(StandardCharsets.UTF_8));'),
                                   ('say', '클라이언트는 빈 줄을 만나야 알림을 내보내요. 끝까지 못 만나서 다 버렸어요.', 'code:} else if (line.isEmpty() && data != null) {'),
                                   ('patch', *FIX2, '알림마다 줄바꿈을 두 번 써서 빈 줄을 만들어요.'),
                                   ('run',),
                                   ('say', '이제 주문, 결제를 하나씩 받았어요.', 'output'),
                                   ('say', '조심하세요. 마지막에 빈 줄 하나만 쓰기 쉬워요. 그러면 두 알림이 한 알림으로 붙어요.', 'code:out.write(("data: " + alert + "\\n\\n").getBytes(StandardCharsets.UTF_8));'),
                                   ('submit',)],
                               review={'조심하세요. 마지막에 빈 줄 하나만 쓰기 쉬워요. 그러면 두 알림이 한 알림으로 붙어요.':
                                       '빈 줄을 「스트림 끝 표시」로 오해하는 것이 이 스텝의 실제 실수예요. 기록된 오답(반복문 뒤에 빈 줄 한 번)이 「받음 주문 / 결제」 한 줄을 출력해 거절되는 것을 실행으로 확인해요.'},
                               accepts=[([('            out.write(("data: " + alert + "\\n\\n").getBytes(StandardCharsets.UTF_8));\n',
                                           '            out.write(("data: " + alert + "\\n").getBytes(StandardCharsets.UTF_8));\n            out.write("\\n".getBytes(StandardCharsets.UTF_8));\n')],
                                         '빈 줄을 따로 써도 data 줄 뒤에 빈 줄이 오는 것은 같아요.'),
                                        ([('"\\n\\n"', '"\\r\\n\\r\\n"')],
                                         '이벤트 스트림은 줄 끝으로 \\r\\n도 받아요. 빈 줄이 있는 것은 같아요.')],
                               rejects=[([('            out.write(("data: " + alert + "\\n\\n").getBytes(StandardCharsets.UTF_8));\n',
                                           '            out.write(("data: " + alert + "\\n").getBytes(StandardCharsets.UTF_8));\n'),
                                          ('        // 응답을 닫으면 연결이 끊겨요.\n', '        out.write("\\n".getBytes(StandardCharsets.UTF_8));\n        // 응답을 닫으면 연결이 끊겨요.\n')],
                                         '빈 줄을 마지막에 한 번만 쓰면 data 줄들이 모두 한 알림으로 붙어요.'),
                                        ([('"data: " + alert + "\\n\\n"', '"data: " + alert + " \\n"')],
                                         '줄 끝에 공백을 붙여도 빈 줄이 아니에요. 알림이 끝나지 않아요.')]),
                      ]),
             ]),
        dict(title='끊겨도 이어 받아요', objectives=['연결이 끊기면 다시 연결하고, 끊긴 동안 생긴 알림을 이벤트 번호와 Last-Event-ID로 다시 받아요. 번호 순서로 빠짐과 중복을 판정해요.'],
             units=[
                 dict(title='다시 연결하고 놓친 알림 받기', objectives=['연결이 끊기면 클라이언트가 다시 연결하고, 서버가 204로 답하면 멈춘다는 것을 확인해요.',
                                                                  '다시 연결할 때 마지막으로 받은 번호를 Last-Event-ID로 보내고, 서버가 그 뒤부터 다시 보내야 빠짐도 중복도 없다는 것을 번호로 확인해요.'],
                      premise='서버는 알림마다 번호(id)를 붙이고 만든 알림을 기록해 둬요. 입력은 시간 순서로 일어나는 일이에요. `끊김`이면 연결이 끊기고, `재연결` 앞의 알림은 연결이 없는 동안 생겨 기록만 돼요. 더 보낼 일이 없으면 서버는 204로 답해요.',
                      steps=[
                          step(slug='reconnect-after-drop', title='끊기면 멈추는 클라이언트가 다시 연결하게 하세요',
                               objectives=['SSE 클라이언트는 연결이 끊기면 다시 연결하고, 서버의 204를 받으면 멈춘다는 것을 확인해요.'],
                               intro=['입력 `주문 끊김 재연결 배송`은 주문을 받고 연결이 끊긴 뒤, 다시 연결해 배송을 받는 순서예요.',
                                      '지금 클라이언트는 첫 연결이 끊기면 멈춰서 배송을 못 받아요.'],
                               know='브라우저의 EventSource는 연결이 끊기면 스스로 다시 연결해요. 서버가 「그만」이라고 하려면 204 No Content로 답해요. 이 클라이언트는 같은 규칙을 따르고, 안전하게 5번까지만 시도해요.',
                               todo=[TODO_RUN_BEFORE + ' 연결이 몇 번 열리는지 보세요.',
                                     '`고칠 곳` 아래의 `break;` 줄을 지워 끊긴 뒤에도 반복문이 계속 돌게 하세요.',
                                     TODO_RUN_AFTER, TODO_SUBMIT],
                               starter=S3_START, solution=S3_SOLUTION,
                               tests=[('주문 끊김 재연결 배송', out3(['받음 #1 주문'], ['받음 #2 배송'])),
                                      ('주문 결제', out3(['받음 #1 주문', '받음 #2 결제'])),
                                      ('주문 끊김 재연결 결제 끊김 재연결 배송', out3(['받음 #1 주문'], ['받음 #2 결제'], ['받음 #3 배송']))],
                               success='끊길 때마다 다시 연결해 다음 알림을 받고, 204가 오면 멈춰요.',
                               complexity=dict(prior='SSE 응답 하나로 알림을 받아 봤어요.', new='끊긴 뒤 재연결과 204로 멈추기',
                                               changed='끊기면 멈추던 클라이언트가 다시 연결', evidence='연결 번호, 받은 알림 번호, 마지막 204', lines=1),
                               narration=[
                                   ('say', '주문을 받고 끊긴 뒤, 다시 붙어 배송을 받는 순서예요.', 'text:입력 주문 끊김 재연결 배송은 주문을 받고 연결이 끊긴 뒤, 다시 연결해 배송을 받는 순서예요.'),
                                   ('run',),
                                   ('say', '연결 1에서 1번 주문을 받고 끊겼어요. 그리고 끝이에요.', 'output'),
                                   ('say', '끊김을 출력한 바로 뒤에 break가 있어서 반복문을 빠져나가요.', 'code:System.out.println("  끊김");'),
                                   ('patch', *FIX3, 'break를 지워 끊긴 뒤에도 반복문이 돌게 해요.'),
                                   ('run',),
                                   ('say', '연결 2가 열려 2번 배송을 받았어요. 연결 3에서는 204가 와서 멈췄고요.', 'output'),
                                   ('say', '204는 서버가 더 보낼 게 없다는 신호예요. 그래서 다섯 번을 다 채우지 않았어요.', 'code:if (response.statusCode() == 204) {'),
                                   ('say', '조심하세요. 204도 끊김처럼 다시 연결하게 하기 쉬워요. 그러면 할 일 없는 연결을 계속 맺어요.', 'code:System.out.println("연결 " + attempt + ": 204 · 더 받을 알림 없음");'),
                                   ('submit',)],
                               review={'조심하세요. 204도 끊김처럼 다시 연결하게 하기 쉬워요. 그러면 할 일 없는 연결을 계속 맺어요.':
                                       '모든 끝을 재연결로 처리하는 것이 이 스텝의 실제 실수예요. 기록된 오답(204에서도 멈추지 않음)이 204 연결을 시도 한도까지 출력해 거절되는 것을 실행으로 확인해요.'},
                               accepts=[([('                // 멈추지 않으면 반복문이 다시 돌아 새로 연결해요.\n', '                continue;\n')],
                                         'continue로 다음 시도로 넘어가도 다시 연결하는 것은 같아요.')],
                               rejects=[([('                    System.out.println("연결 " + attempt + ": 204 · 더 받을 알림 없음");\n                    break;\n',
                                           '                    System.out.println("연결 " + attempt + ": 204 · 더 받을 알림 없음");\n                    continue;\n')],
                                         '204는 다시 연결하지 말라는 뜻이에요. 멈추지 않으면 할 일 없는 연결을 계속 맺어요.'),
                                        ([('                // 멈추지 않으면 반복문이 다시 돌아 새로 연결해요.\n', '                if (attempt == 1) continue;\n                break;\n')],
                                         '한 번만 다시 연결하면 두 번째로 끊긴 뒤의 알림을 못 받아요.')]),
                          step(slug='last-event-id-header', title='끊긴 동안 생긴 알림도 받게 하세요',
                               objectives=['다시 연결할 때 마지막으로 받은 번호를 Last-Event-ID 헤더로 보내야 끊긴 동안 생긴 알림을 받는다는 것을 번호 순서로 확인해요.'],
                               intro=['다시 연결하는 클라이언트예요. 입력 `주문 끊김 결제 재연결 배송`은 끊긴 동안 결제가 생기는 순서예요.',
                                      '서버는 요청에 Last-Event-ID가 있으면 그 번호 뒤의 알림을 다시 보내게 만들어져 있어요.'],
                               know='`Last-Event-ID`는 「제가 마지막으로 받은 이벤트 번호예요」라는 요청 헤더예요. EventSource는 id 줄로 받은 번호를 기억했다가 다시 연결할 때 이 헤더에 담아 보내요. 헤더는 `request.header(이름, 값)`으로 붙여요.',
                               todo=[TODO_RUN_BEFORE + ' 받은 알림 번호 중 빠진 번호가 있는지 보세요.',
                                     '`고칠 곳` 아래에, 받은 적이 있으면(`lastId`가 null이 아니면) `Last-Event-ID` 헤더에 `lastId`를 담는 줄을 쓰세요.',
                                     TODO_RUN_AFTER, TODO_SUBMIT],
                               starter=S4_START, solution=S4_SOLUTION,
                               tests=[('주문 끊김 결제 재연결 배송', out3(['받음 #1 주문'], ['받음 #2 결제', '받음 #3 배송'])),
                                      ('주문 결제 끊김 배송 도착 재연결 완료', out3(['받음 #1 주문', '받음 #2 결제'], ['받음 #3 배송', '받음 #4 도착', '받음 #5 완료'])),
                                      ('주문 끊김 재연결 결제', out3(['받음 #1 주문'], ['받음 #2 결제']))],
                               success='끊긴 동안 생긴 알림까지 번호가 빠짐없이 1, 2, 3 순서로 와요.',
                               complexity=dict(prior='끊기면 다시 연결하는 클라이언트를 만들었어요.', new='Last-Event-ID 요청 헤더',
                                               changed='다시 연결할 때 마지막 번호를 헤더로 보냄', evidence='받은 알림 번호의 순서와 빠진 번호', lines=1),
                               narration=[
                                   ('say', '이번엔 끊긴 동안 결제 알림이 생겨요.', 'text:입력 주문 끊김 결제 재연결 배송은 끊긴 동안 결제가 생기는 순서예요.'),
                                   ('run',),
                                   ('say', '1번 주문 다음에 바로 3번 배송이에요. 2번이 빠졌죠?', 'output'),
                                   ('say', '번호가 1에서 3으로 뛰었으니, 사이의 2번을 놓친 거예요. 끊긴 동안 생긴 결제예요.', 'text:서버는 요청에 Last-Event-ID가 있으면 그 번호 뒤의 알림을 다시 보내게 만들어져 있어요.'),
                                   ('say', '클라이언트는 lastId를 기억하는데, 다시 연결할 때 보내지 않아요.', 'code:// 고칠 곳: 다시 연결할 때 서버에 알려 줄 것이 있어요.'),
                                   ('patch', *FIX4, '받은 적이 있으면 마지막 번호를 Last-Event-ID로 보내요.'),
                                   ('run',),
                                   ('say', '이제 1번, 2번 결제, 3번 배송이 빠짐없이 와요.', 'output'),
                                   ('say', '조심하세요. 안전하게 Last-Event-ID를 0으로 보내기 쉬워요. 그러면 처음부터 다시 받아 1번이 두 번 와요.', 'code:if (lastId != null) request.header("Last-Event-ID", lastId);'),
                                   ('submit',)],
                               review={'조심하세요. 안전하게 Last-Event-ID를 0으로 보내기 쉬워요. 그러면 처음부터 다시 받아 1번이 두 번 와요.':
                                       '「다 다시 받으면 안전하다」는 것이 이 스텝의 실제 오해예요. 기록된 오답(늘 0을 보냄)이 「받음 #1 주문」을 두 번 출력해 거절되는 것을 실행으로 확인해요.'},
                               accepts=[([('                if (lastId != null) request.header("Last-Event-ID", lastId);\n',
                                           '                if (lastId != null) {\n                    request.setHeader("Last-Event-ID", lastId);\n                }\n')],
                                         'setHeader로 붙여도 같은 헤더가 하나 가요.')],
                               rejects=[([('                if (lastId != null) request.header("Last-Event-ID", lastId);\n',
                                           '                request.header("Last-Event-ID", "0");\n')],
                                         '0을 보내면 서버가 처음부터 다시 보내서 이미 받은 알림이 또 와요.'),
                                        ([('request.header("Last-Event-ID", lastId)', 'request.header("Last-Id", lastId)')],
                                         '서버가 읽는 헤더 이름은 Last-Event-ID예요. 다른 이름이면 끊긴 동안의 알림이 빠져요.')]),
                          step(slug='replay-after-last-id', title='같은 알림이 두 번 오는 서버를 고치세요',
                               objectives=['Last-Event-ID는 「마지막으로 받은 번호」라서 서버가 그다음 번호부터 다시 보내야 한다는 것을 중복으로 확인해요.'],
                               intro=['이번엔 서버 쪽을 고쳐요. 클라이언트는 Last-Event-ID를 제대로 보내요. 입력 `주문 끊김 결제 재연결 배송`으로 실행하면 같은 번호가 두 번 와요.',
                                      '서버의 `고칠 곳` 줄이 다시 보낼 번호를 정해요.'],
                               know='서버는 만든 알림을 기록해 두었다가 Last-Event-ID 뒤의 것을 다시 보내요(재전송). 번호는 이벤트마다 하나씩 오르고 연결이 바뀌어도 이어져야, 클라이언트와 서버가 같은 번호로 「어디까지 받았는지」를 맞출 수 있어요.',
                               todo=[TODO_RUN_BEFORE + ' 두 번 나온 번호가 있는지 보세요.',
                                     '`고칠 곳` 아래 반복문이 Last-Event-ID 다음 번호부터 시작하게 고치세요.',
                                     TODO_RUN_AFTER, TODO_SUBMIT],
                               starter=S5_START, solution=S5_SOLUTION,
                               tests=[('주문 끊김 결제 재연결 배송', out3(['받음 #1 주문'], ['받음 #2 결제', '받음 #3 배송'])),
                                      ('주문 결제 끊김 재연결 배송', out3(['받음 #1 주문', '받음 #2 결제'], ['받음 #3 배송'])),
                                      ('주문 끊김 결제 재연결 배송 끊김 도착 재연결 완료', out3(['받음 #1 주문'], ['받음 #2 결제', '받음 #3 배송'], ['받음 #4 도착', '받음 #5 완료']))],
                               success='다시 연결해도 같은 번호가 두 번 오지 않고, 놓친 번호부터 이어서 와요.',
                               complexity=dict(prior='Last-Event-ID로 놓친 알림을 받아 봤어요.', new='서버의 재전송 범위(마지막 번호 다음부터)',
                                               changed='다시 보낼 첫 번호를 Last-Event-ID에서 그다음으로', evidence='두 번 나온 번호의 유무', lines=1),
                               narration=[
                                   ('say', '이번엔 서버 쪽이에요. 같은 번호가 두 번 온다고 해요.', 'text:입력 주문 끊김 결제 재연결 배송으로 실행하면 같은 번호가 두 번 와요.'),
                                   ('run',),
                                   ('say', '연결 2에서 1번 주문이 또 왔어요. 이미 받은 알림이죠.', 'output'),
                                   ('say', '클라이언트가 보낸 1은 마지막으로 받은 번호예요. 서버는 그 1번부터 보내고 있어요.', 'code:for (int number = Integer.parseInt(last); number <= log.size(); number++) send(out, number);'),
                                   ('patch', *FIX5, '마지막 번호 다음부터 보내도록 1을 더해요.'),
                                   ('run',),
                                   ('say', '이제 연결 2는 2번 결제부터예요. 같은 번호가 두 번 오지 않아요.', 'output'),
                                   ('say', '조심하세요. 연결마다 번호를 1부터 다시 매기기 쉬워요. 그러면 Last-Event-ID가 다른 알림을 가리켜요.', 'code:send(out, log.size());'),
                                   ('submit',)],
                               review={'조심하세요. 연결마다 번호를 1부터 다시 매기기 쉬워요. 그러면 Last-Event-ID가 다른 알림을 가리켜요.':
                                       '번호를 연결 안의 순서로 오해하는 것이 이 스텝의 실제 실수예요. 기록된 오답(연결마다 1부터 세어 id를 붙임)이 다시 연결한 뒤 엉뚱한 번호의 알림을 다시 보내 거절되는 것을 실행으로 확인해요.'},
                               accepts=[([('            for (int number = Integer.parseInt(last) + 1; number <= log.size(); number++) send(out, number);\n',
                                           '            for (int number = 1; number <= log.size(); number++) {\n                if (number > Integer.parseInt(last)) send(out, number);\n            }\n')],
                                         '모두 돌면서 마지막 번호보다 큰 것만 보내도 같아요.')],
                               rejects=[([('for (int number = Integer.parseInt(last) + 1; number <= log.size(); number++)', 'for (int number = 1; number <= log.size(); number++)')],
                                         '처음부터 다시 보내면 이미 받은 알림이 모두 또 와요.'),
                                        ([('            log.add(next);\n            send(out, log.size());\n',
                                           '            log.add(next);\n            out.write(("id: " + (++sent) + "\\ndata: " + next + "\\n\\n").getBytes(StandardCharsets.UTF_8));\n            out.flush();\n'),
                                          ('        OutputStream out = exchange.getResponseBody();\n', '        OutputStream out = exchange.getResponseBody();\n        int sent = 0;\n')],
                                         '연결마다 1부터 매긴 번호로는 서버 기록의 어느 알림인지 알 수 없어요.')]),
                      ]),
                 dict(title='번호로 빠짐과 중복 가리기', objectives=['서버가 정확히 다시 보내 주지 못해도, 클라이언트가 번호 순서만으로 중복을 버리고 빠진 개수를 알아낼 수 있다는 것을 확인해요.'],
                      premise='이번 서버는 기억이 작아서 Last-Event-ID 값과 상관없이 최근 알림 2개만 다시 보내요. 그래서 이미 받은 알림이 또 오기도 하고, 오래 끊기면 다시 보내 줄 알림이 기록에서 밀려나기도 해요.',
                      steps=[
                          step(slug='ids-tell-gaps-and-duplicates', title='번호로 중복은 버리고 빠짐은 알리세요',
                               objectives=['클라이언트가 이벤트 번호를 본 것과 비교해, 같거나 작은 번호는 중복으로 버리고 1보다 크게 뛴 번호는 빠짐으로 판정해요.'],
                               intro=['이번 서버는 다시 연결하면 Last-Event-ID 값과 상관없이 최근 알림 2개를 다시 보내요.',
                                      '입력 `주문 결제 끊김 배송 재연결 도착`으로 실행하면 다시 연결한 뒤 #2 결제가 또 보여요.',
                                      '`seen`은 화면에 보여 준 마지막 번호예요. `고칠 곳` 아래 세 줄을 번호 비교로 감싸세요.'],
                               know='번호가 하나씩 오르는 이벤트라면 받은 번호만으로 상태를 알 수 있어요. 본 번호 이하면 이미 받은 알림(중복)이고, 본 번호 + 1보다 크면 그 사이를 놓친 거예요(빠짐). 빠진 알림은 이 서버로는 되찾을 수 없으니, 몇 개인지라도 알려야 화면을 새로 불러올지 정할 수 있어요.',
                               todo=[TODO_RUN_BEFORE + ' 두 번 나온 번호를 찾으세요.',
                                     '`number`가 `seen`보다 클 때만 알림을 출력하고 `seen`을 바꾸게 하세요.',
                                     '그 안에서 `number`가 `seen + 1`보다 크면 출력 형식 `  빠짐 n개`(앞에 공백 두 칸)로 빠진 개수를 먼저 출력하게 하세요.',
                                     '입력 `주문 끊김 결제 배송 도착 재연결 완료`로도 실행해 빠짐이 보이는지 확인하세요.',
                                     TODO_SUBMIT],
                               starter=S6_START, solution=S6_SOLUTION,
                               tests=[('주문 결제 끊김 배송 재연결 도착', out3(['받음 #1 주문', '받음 #2 결제'], ['받음 #3 배송', '받음 #4 도착'])),
                                      ('주문 끊김 결제 배송 도착 재연결 완료', out3(['받음 #1 주문'], ['빠짐 1개', '받음 #3 배송', '받음 #4 도착', '받음 #5 완료'])),
                                      ('주문 결제 끊김 재연결 배송', out3(['받음 #1 주문', '받음 #2 결제'], ['받음 #3 배송'])),
                                      ('주문 끊김 결제 배송 도착 완료 재연결 끝', out3(['받음 #1 주문'], ['빠짐 2개', '받음 #4 도착', '받음 #5 완료', '받음 #6 끝']))],
                               success='같은 번호는 한 번만 보이고, 놓친 알림은 빠진 개수로 보여요.',
                               complexity=dict(prior='Last-Event-ID와 서버의 재전송으로 놓친 알림을 받아 봤어요.', new='이벤트 번호로 판정하는 중복과 빠짐',
                                               changed='받은 번호를 본 번호와 비교해 버리거나 빠짐을 알림', evidence='두 번 나온 번호와 빠짐 n개 출력', lines=3),
                               narration=[
                                   ('say', '이번 서버는 다시 연결하면 최근 알림 2개를 무조건 보내요.', 'text:이번 서버는 다시 연결하면 Last-Event-ID 값과 상관없이 최근 알림 2개를 다시 보내요.'),
                                   ('run',),
                                   ('say', '연결 2에서 #2 결제가 또 나왔어요. 연결 1에서 이미 받았죠.', 'output'),
                                   ('say', '지금은 받은 번호를 따지지 않고 다 출력해요.', 'code:System.out.println("  받음 #" + number + " " + data);'),
                                   ('patch', *FIX6, '본 번호보다 클 때만 보여 주고, 1보다 크게 뛰면 빠진 개수를 먼저 알려요.'),
                                   ('run',),
                                   ('say', '이제 #2는 한 번만 보이고, 연결 2는 #3 배송부터예요.', 'output'),
                                   ('say', '조심하세요. 중복만 막고 빠짐 검사를 빼기 쉬워요. 오래 끊기면 #2처럼 영영 못 받은 알림이 조용히 사라져요.', 'code:if (number > seen + 1) System.out.println("  빠짐 " + (number - seen - 1) + "개");'),
                                   ('submit',)],
                               review={'조심하세요. 중복만 막고 빠짐 검사를 빼기 쉬워요. 오래 끊기면 #2처럼 영영 못 받은 알림이 조용히 사라져요.':
                                       '중복 제거만으로 충분하다고 보는 것이 이 도전의 실제 실수예요. 기록된 오답(중복만 버림)이 둘째 입력에서 「빠짐 1개」 없이 #3으로 넘어가 거절되는 것을 실행으로 확인해요.'},
                               accepts=[([('                        if (number > seen) {\n                            // 번호가 1보다 크게 뛰면 그 사이 알림은 영영 못 받은 거예요.\n                            if (number > seen + 1) System.out.println("  빠짐 " + (number - seen - 1) + "개");\n',
                                           '                        if (number > seen) {\n                            // 번호가 1보다 크게 뛰면 그 사이 알림은 영영 못 받은 거예요.\n                            int missed = number - seen - 1;\n                            if (missed > 0) System.out.println("  빠짐 " + missed + "개");\n')],
                                         '빠진 개수를 변수에 먼저 담아도 같아요.'),
                                        ([('                        if (number > seen) {\n', '                        if (number <= seen) {\n                            data = null;\n                            continue;\n                        }\n                        {\n')],
                                         '중복이면 먼저 넘어가는 방식으로 써도 같아요.')],
                               rejects=[([('                            if (number > seen + 1) System.out.println("  빠짐 " + (number - seen - 1) + "개");\n', '')],
                                         '중복만 버리면 끊긴 동안 놓친 알림이 있었다는 사실이 사라져요.'),
                                        ([('if (number > seen + 1) System.out.println("  빠짐 " + (number - seen - 1) + "개");',
                                           'if (number > seen + 1) System.out.println("  빠짐 " + (number - seen) + "개");')],
                                         '사이에 빠진 개수는 번호 차이에서 1을 뺀 수예요.'),
                                        ([('                        if (number > seen) {\n', '                        if (number != seen) {\n')],
                                         '작은 번호도 새 알림으로 보면 다시 보낸 옛 알림이 또 보여요.')]),
                      ]),
             ]),
    ],
    after='http-reuse-cache', sequence_prerequisites=['network-http', 'network-tcp', 'http-reuse-cache'],
    sequence_rationale=('sse_rationale',
                        'SSE 수업(sse-reconnect)은 연결 재사용과 캐시 검증(http-reuse-cache) 바로 뒤에 둔다. 같은 JDK HttpServer·HttpClient 루프백 실습 위에서 '
                        '「응답 하나를 열어 두고 이어 쓰기」와 재연결·Last-Event-ID를 다룬다. 선수는 HTTP 요청과 응답(network-http), TCP(network-tcp), 연결 재사용(http-reuse-cache)이다. '
                        '기존 수업의 상대 순서는 바꾸지 않는다.'),
    release={'at': '2026-12-07T00:00:00Z', 'summary': 'SSE와 WebSocket·STOMP 실시간 수업 세 개를 추가했어요.',
             'reason': '이슈 #32(#10 분할)로 서버가 먼저 보내는 SSE와, 한 연결로 주고받는 WebSocket·STOMP를 실제 연결로 다루는 실시간 통신 선택 수업을 만들었어요.',
             'details': ['SSE 수업은 JDK만으로 알림 한 줄 수신, 끊긴 뒤 재연결, Last-Event-ID 재전송, 번호로 빠짐·중복 판정을 다뤄요.',
                         'WebSocket 수업은 한 연결로 주고받기, 여러 연결에 방송, 연결 종료 처리를 spring-websocket 묶음으로 다뤄요.',
                         'STOMP 수업은 WebSocket 위의 목적지·구독과 메시지 권한을 다뤄요.']},
    openings=['이 수업에서는 서버가 먼저 알림을 보내는 SSE와, 끊긴 뒤 이어 받는 법을 배워요.',
              '응답 하나를 열어 둔 채 알림이 오는 모습을 출력으로 봐요.'],
    challenge_reason='Last-Event-ID를 무시하고 최근 알림만 다시 보내는 서버에서도, 클라이언트가 이벤트 번호만으로 중복과 빠짐을 판정하는 마지막 문제예요.',
)
