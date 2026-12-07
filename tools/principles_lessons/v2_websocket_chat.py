"""V2 실시간 수업 B(이슈 #32): WebSocket 메아리 하나 → 연결마다 따로인 상태 → 여러 연결에 방송 → 닫힌 연결 정리 → 입장·퇴장 알림(도전).

모든 스텝이 `spring-websocket` 묶음(`java_libraries`, 컴파일 실행)으로 채점해요. 앱은 빈 포트(server.port=0)에서
열리고, 준비 파일 app/Check.java의 클라이언트가 입력 한 줄마다 웹소켓으로 연결·보냄·끊음을 하고, 끝에 클라이언트마다
받은 글을 출력해요. 행동마다 서버가 그 일을 다 처리할 때까지 기다리므로 결과가 늘 같아요(realtime_common.py).
"""
from common import TODO_RUN_BEFORE, TODO_RUN_AFTER, TODO_SUBMIT, java_lesson
from realtime_common import WS_FILES, ws_step

ADDED_ON = '2026-12-07'
APPROVAL = dict(
    status='approved', mode='delegated_scope', by='오너의 위임 결정(2026-12-06, 이슈 #10 분할 계획 6절)',
    evidence='2026-12-06 오너 결정: #10을 하위 이슈 #21~#34로 나누고 「사람 검토 없이 위임 진행. 검증은 실제 실행 근거로 보고」. '
             '#32 수업 B 범위(WebSocket 에코 하나 → 여러 클라이언트에 방송 → 연결 종료 처리, spring-websocket 묶음, 옛 초안 원본이 없어 새로 작성)로 만든 수업이에요. '
             '이 PRD와 문제 내용을 사람이 개별 검토했다고 주장하지 않아요.')


def imports(*extra):
    lines = ['package app;', '']
    java = sorted({'java.util.Set', 'java.util.concurrent.CopyOnWriteArraySet'} & set(extra)) + sorted(e for e in extra if e.startswith('java.') and e not in ('java.util.Set', 'java.util.concurrent.CopyOnWriteArraySet'))
    spring = ['org.springframework.boot.SpringApplication', 'org.springframework.boot.autoconfigure.SpringBootApplication',
              'org.springframework.context.annotation.Configuration'] + [e for e in extra if e.startswith('org.')] + [
              'org.springframework.web.socket.TextMessage', 'org.springframework.web.socket.WebSocketSession',
              'org.springframework.web.socket.config.annotation.EnableWebSocket', 'org.springframework.web.socket.config.annotation.WebSocketConfigurer',
              'org.springframework.web.socket.config.annotation.WebSocketHandlerRegistry', 'org.springframework.web.socket.handler.TextWebSocketHandler']
    return '\n'.join(lines + [f'import {name};' for name in sorted(set(java))] + [f'import {name};' for name in sorted(set(spring))]) + '\n'


TAIL = r"""
// /chat 주소로 오는 웹소켓 연결을 ChatHandler에 맡겨요.
@Configuration
@EnableWebSocket
class SocketConfig implements WebSocketConfigurer {
    @Override
    public void registerWebSocketHandlers(WebSocketHandlerRegistry registry) {
        registry.addHandler(new ChatHandler(), "/chat");
    }
}

// 스프링 부트 앱의 시작점이에요. 내장 웹 서버(톰캣)가 웹소켓 연결도 받아요.
@SpringBootApplication
public class Main {
    public static void main(String[] args) throws Exception {
        try (var context = SpringApplication.run(Main.class, args)) {
            // 서버가 실제로 연 포트예요. 검사 코드(app/Check.java)의 클라이언트가 이 포트로 연결해요.
            int port = Integer.parseInt(context.getEnvironment().getProperty("local.server.port"));
            Check.run(port);
        }
    }
}
"""

# ---------------------------------------------------------------- 1. 메아리
S1_HANDLER = r"""
// 웹소켓 연결로 오는 글(텍스트 메시지)을 처리해요. 연결 하나가 세션(WebSocketSession) 하나예요.
class ChatHandler extends TextWebSocketHandler {
    // 클라이언트가 글을 보내면 불려요. 연결은 글을 주고받는 동안 계속 열려 있어요.
    @Override
    protected void handleTextMessage(WebSocketSession session, TextMessage message) throws Exception {
        String text = message.getPayload();
        // 고칠 곳: 받은 글 앞에 「메아리: 」를 붙여 보낸 사람에게 돌려줘요.
    }
}
"""
FIX1 = ("""        // 고칠 곳: 받은 글 앞에 「메아리: 」를 붙여 보낸 사람에게 돌려줘요.
""", """        // 이 연결(세션)로 글을 보내요. 요청이 없어도 서버가 언제든 보낼 수 있어요.
        session.sendMessage(new TextMessage("메아리: " + text));
""")
S1_START = imports() + S1_HANDLER + TAIL
S1_SOLUTION = S1_START.replace(*FIX1)

# ---------------------------------------------------------------- 2. 연결마다 따로인 상태
S2_HANDLER = r"""
// 웹소켓 연결로 오는 글에 몇 번째 글인지 붙여 돌려줘요.
class ChatHandler extends TextWebSocketHandler {
    // 받은 글 수예요.
    private int count = 0;

    @Override
    protected void handleTextMessage(WebSocketSession session, TextMessage message) throws Exception {
        // 고칠 곳: 이 연결에서 받은 글 수를 세요.
        count++;
        session.sendMessage(new TextMessage(count + "번째: " + message.getPayload()));
    }
}
"""
FIX2A = ("""    // 받은 글 수예요.
    private int count = 0;

""", "")
FIX2B = ("""        // 고칠 곳: 이 연결에서 받은 글 수를 세요.
        count++;
""", """        // 세션마다 따로 있는 보관함(attributes)에 이 연결의 글 수를 둬요.
        int count = (int) session.getAttributes().getOrDefault("count", 0) + 1;
        session.getAttributes().put("count", count);
""")
S2_START = imports() + S2_HANDLER + TAIL
S2_SOLUTION = S2_START.replace(*FIX2A).replace(*FIX2B)

# ---------------------------------------------------------------- 3. 방송
SET_IMPORTS = ('java.util.Set', 'java.util.concurrent.CopyOnWriteArraySet')
S3_HANDLER = r"""
// 여러 웹소켓 연결이 한 대화방을 같이 써요.
class ChatHandler extends TextWebSocketHandler {
    // 지금 열려 있는 연결(세션)이에요. 여러 연결이 함께 쓰고, 넣은 순서대로 돌아요.
    private final Set<WebSocketSession> sessions = new CopyOnWriteArraySet<>();

    // 핸드셰이크(101)가 끝나 연결이 열리면 불려요.
    @Override
    public void afterConnectionEstablished(WebSocketSession session) {
        sessions.add(session);
    }

    @Override
    protected void handleTextMessage(WebSocketSession session, TextMessage message) throws Exception {
        // 글 앞에 지금 대화방 인원을 붙여요.
        TextMessage chat = new TextMessage("[" + sessions.size() + "명] " + message.getPayload());
        // 고칠 곳: 받은 글을 보낸 사람에게만 보내요.
        session.sendMessage(chat);
    }
}
"""
FIX3 = ("""        // 고칠 곳: 받은 글을 보낸 사람에게만 보내요.
        session.sendMessage(chat);
""", """        // 열려 있는 모든 연결에 보내요(방송). 보낸 사람도 받아요.
        for (WebSocketSession each : sessions) each.sendMessage(chat);
""")
S3_START = imports(*SET_IMPORTS) + S3_HANDLER + TAIL
S3_SOLUTION = S3_START.replace(*FIX3)

# ---------------------------------------------------------------- 4. 닫힌 연결 정리
CLOSE_IMPORTS = SET_IMPORTS + ('org.springframework.web.socket.CloseStatus',)
CLOSED_HOOK = r"""        for (WebSocketSession each : sessions) each.sendMessage(chat);
    }

    // 연결이 닫히면 불려요(클라이언트가 끊었거나 네트워크가 끊겼을 때).
    @Override
    public void afterConnectionClosed(WebSocketSession session, CloseStatus status) {
        // 고칠 곳: 닫힌 연결을 정리해요.
    }
"""
S4_START = (imports(*CLOSE_IMPORTS) + S3_HANDLER + TAIL).replace(*FIX3).replace(
    """        for (WebSocketSession each : sessions) each.sendMessage(chat);
    }
""", CLOSED_HOOK, 1)
FIX4 = ("""        // 고칠 곳: 닫힌 연결을 정리해요.
""", """        // 닫힌 연결은 명단에서 빼요. 그래야 다음 방송이 닫힌 연결로 가지 않아요.
        sessions.remove(session);
""")
S4_SOLUTION = S4_START.replace(*FIX4)

# ---------------------------------------------------------------- 5. 도전: 입장·퇴장 알림
S5_HANDLER = r"""
// 여러 웹소켓 연결이 한 대화방을 같이 써요. 들어오고 나갈 때 모두에게 알려요.
class ChatHandler extends TextWebSocketHandler {
    // 지금 열려 있는 연결(세션)이에요. 여러 연결이 함께 쓰고, 넣은 순서대로 돌아요.
    private final Set<WebSocketSession> sessions = new CopyOnWriteArraySet<>();

    // 명단의 모든 연결에 같은 글을 보내요.
    private void broadcast(String text) throws Exception {
        TextMessage message = new TextMessage(text);
        for (WebSocketSession each : sessions) each.sendMessage(message);
    }

    @Override
    public void afterConnectionEstablished(WebSocketSession session) throws Exception {
        sessions.add(session);
        // 고칠 곳(1): 새 사람이 들어온 것을 알려요.
        session.sendMessage(new TextMessage("입장 · " + sessions.size() + "명"));
    }

    @Override
    protected void handleTextMessage(WebSocketSession session, TextMessage message) throws Exception {
        broadcast("[" + sessions.size() + "명] " + message.getPayload());
    }

    @Override
    public void afterConnectionClosed(WebSocketSession session, CloseStatus status) throws Exception {
        // 고칠 곳(2): 남은 사람들에게 나간 것을 알려요.
        broadcast("퇴장 · " + sessions.size() + "명");
        sessions.remove(session);
    }
}
"""
FIX5A = ("""        // 고칠 곳(1): 새 사람이 들어온 것을 알려요.
        session.sendMessage(new TextMessage("입장 · " + sessions.size() + "명"));
""", """        // 들어온 사람만이 아니라 대화방 모두에게 알려요.
        broadcast("입장 · " + sessions.size() + "명");
""")
FIX5B = ("""        // 고칠 곳(2): 남은 사람들에게 나간 것을 알려요.
        broadcast("퇴장 · " + sessions.size() + "명");
        sessions.remove(session);
""", """        // 닫힌 연결을 먼저 빼요. 그래야 퇴장 알림이 닫힌 연결로 가지 않고 인원도 맞아요.
        sessions.remove(session);
        broadcast("퇴장 · " + sessions.size() + "명");
""")
S5_START = imports(*CLOSE_IMPORTS) + S5_HANDLER + TAIL
S5_SOLUTION = S5_START.replace(*FIX5A).replace(*FIX5B)


LESSON = java_lesson(
    key='websocket-basics', folder='websocket_basics', pilot='쏘', revision=1,
    category='spring', category_title='스프링', track=None,
    category_evidence='스프링 부트 앱에 웹소켓 핸들러를 등록해 한 연결로 주고받기, 여러 연결에 방송, 연결 종료 처리를 실제 연결로 다루는 스프링 수업이에요.',
    track_evidence='트랙 없음: 새 수업의 트랙(필수·고급)은 사용자 승인 없이 정하지 않아요.',
    added_on=ADDED_ON, approval=APPROVAL,
    origin='이슈 #32 수업 B(#10 분할, 2026-12-06 오너 위임 결정)로 새로 만든 실시간 통신 선택 수업.',
    decided_by='오너 위임: 2026-12-06 #10 분할 계획 결정(분류는 작성자 판단)',
    title='WebSocket · 한 연결로 주고받기',
    audience='Spring Boot 첫 앱과 SSE 수업을 마친 자바 학습자. 스프링 부트 앱을 실행해 실제 포트로 요청을 보내 봤고, SSE의 한 방향 알림을 아는 사람',
    prerequisites=['SpringApplication.run으로 앱을 띄우고 실제 포트로 요청을 보내 봤어요(Spring Boot 첫 앱).',
                   '응답 하나를 열어 두고 서버가 한 방향으로 알림을 보내는 SSE를 써 봤어요(SSE · 서버가 먼저 보내는 한 줄).',
                   'TCP 연결 하나로 데이터가 양쪽으로 오간다는 것을 알아요(TCP 수업).'],
    objectives=['WebSocket은 HTTP 요청으로 시작해(101 Switching Protocols) 한 연결로 양쪽이 언제든 글을 보내는 방식이라는 것을 확인하고, 서버가 세션으로 글을 보내요.',
                '연결 하나가 세션 하나이고, 연결마다 따로 둘 상태는 세션에 둬야 한다는 것을 두 클라이언트로 확인해요.',
                '열린 연결 명단으로 여러 클라이언트에 방송하고, 닫힌 연결을 명단에서 빼지 않으면 다른 사람의 연결까지 끊기는 것을 보고 고쳐요.'],
    scope=['spring-websocket 묶음의 @EnableWebSocket·WebSocketConfigurer로 /chat에 TextWebSocketHandler 등록, '
           'handleTextMessage·afterConnectionEstablished·afterConnectionClosed, WebSocketSession.sendMessage와 getAttributes, '
           'CopyOnWriteArraySet으로 둔 열린 연결 명단과 방송, 닫힌 세션에 보낼 때의 오류(1011). 클라이언트는 준비 파일의 작은 웹소켓 클라이언트예요.'],
    out_of_scope=['STOMP와 메시지 브로커(다음 수업)', '브라우저의 WebSocket API와 자바스크립트', '여러 스레드가 한 세션에 동시에 보내기(ConcurrentWebSocketSessionDecorator)',
                  'SockJS·하트비트·재연결', '인증과 권한', '여러 서버에 걸친 방송(외부 브로커)'],
    sources=[
        ('https://www.rfc-editor.org/rfc/rfc6455#section-1.3',
         'WebSocket 연결은 Upgrade: websocket 헤더가 있는 HTTP GET으로 시작하고, 서버가 101 Switching Protocols로 답하면 같은 TCP 연결이 웹소켓 프레임을 주고받는 통로가 돼요.',
         'RFC 6455 1.3·4장이에요. 준비 파일의 클라이언트가 이 핸드셰이크를 직접 보내고 101을 확인해요.'),
        ('https://www.rfc-editor.org/rfc/rfc6455#section-5.5.1',
         '닫기(Close) 프레임에는 상태 코드가 붙어요. 1000은 정상 종료, 1011은 서버가 예상치 못한 상황 때문에 요청을 끝까지 처리하지 못해 닫는다는 뜻이에요.',
         'RFC 6455 5.5.1·7.4.1이에요. 닫힌 세션에 보내다 오류가 나면 스프링이 보낸 사람의 연결을 1011로 닫는 것을 실행으로 확인해요.'),
        ('https://docs.spring.io/spring-framework/reference/web/websocket/server.html',
         'WebSocketHandler를 구현해(TextWebSocketHandler) WebSocketConfigurer로 주소에 등록해요. 연결이 열리고 닫힐 때와 글이 올 때 핸들러의 메서드가 불려요.',
         '스프링 공식 문서(WebSocket API)예요. 이 수업은 SockJS 없이 순수 웹소켓만 써요.'),
        ('https://docs.spring.io/spring-framework/docs/current/javadoc-api/org/springframework/web/socket/WebSocketSession.html',
         'WebSocketSession은 연결 하나를 나타내고, sendMessage로 글을 보내고 getAttributes로 그 연결에만 속한 값을 둘 수 있어요.',
         '공식 API 설명이에요. 핸들러 객체 하나를 모든 연결이 같이 쓰므로, 필드에 둔 값은 연결끼리 섞이는 것을 실행으로 확인해요.'),
        ('https://docs.spring.io/spring-framework/docs/current/javadoc-api/org/springframework/web/socket/handler/ExceptionWebSocketHandlerDecorator.html',
         '핸들러에서 예외가 나면 스프링이 그 세션을 SERVER_ERROR(1011)로 닫아요.',
         '공식 API 설명이에요. 방송 중 닫힌 세션에 보내다 난 예외로 보낸 사람의 연결이 닫히는 것을 실행으로 확인해요.'),
    ],
    description='스프링 부트 앱의 웹소켓 대화방을 고쳐요. 준비된 클라이언트가 입력대로 연결하고 글을 보내고 끊으면, 클라이언트마다 받은 글을 세요.',
    brief=('WebSocket으로 한 연결에서 서버와 클라이언트가 언제든 주고받는 법을 다뤄요.',
           '대화방 서버가 글을 돌려주고, 모두에게 방송하고, 나간 사람을 정리하게 고쳐요.',
           ['한 연결로 여러 번 주고받아요.', '연결마다 상태를 따로 둬요.', '닫힌 연결을 빼야 방송이 안전해요.'],
           '스프링 부트 4.2와 spring-websocket 묶음을 컴파일해 실행해요. 준비된 웹소켓 클라이언트가 입력에 적은 순서대로 움직여요.',
           'SSE는 서버만 보낼 수 있었는데, 클라이언트도 같은 연결로 보내려면 무엇이 달라야 할까요?'),
    representative=dict(slug='join-leave-notices', expected_action='입장 알림을 방송으로 바꾸고, 닫힌 연결을 먼저 뺀 뒤 퇴장 알림을 방송해요.',
                        acceptance='모두가 입장·퇴장 알림과 맞는 인원을 받고, 누가 나가도 남은 사람의 연결이 닫히지 않아야 해요.',
                        reset='준비 코드와 입력으로 돌아가요.', narration='B가 나간 뒤 A의 연결이 1011로 닫히는 것을 보고 두 곳을 고쳐 다시 실행해요.'),
    chapters=[
        dict(title='한 연결로 주고받아요', objectives=['웹소켓 연결 하나로 클라이언트와 서버가 여러 번 주고받고, 연결마다 세션이 하나씩 있다는 것을 확인해요.'],
             units=[
                 dict(title='세션으로 보내기', objectives=['서버가 세션의 sendMessage로 클라이언트에게 글을 보낸다는 것을 확인해요.',
                                                       '연결마다 따로 둘 값은 핸들러 필드가 아니라 세션의 attributes에 둬야 한다는 것을 확인해요.'],
                      premise='스프링 부트 앱이 /chat 주소에 웹소켓 핸들러를 등록해 둬요. 준비 파일(app/Check.java)의 클라이언트가 입력 한 줄마다 움직여요: `A 연결`은 A가 연결, `A 보냄 안녕`은 A가 글 보내기, `A 끊음`은 A가 연결 끊기예요. 끝나면 클라이언트마다 받은 글을 순서대로 출력해요.',
                      steps=[
                          ws_step(slug='echo-reply', title='받기만 하는 핸들러가 글을 돌려주게 하세요',
                                  objectives=['웹소켓은 요청-응답이 아니라 열린 연결이라서, 서버가 세션의 sendMessage로 보내야 클라이언트가 받는다는 것을 확인해요.'],
                                  intro=['입력 `A 연결`, `A 보냄 안녕`, `A 보냄 반가워`로 실행하면 A가 받은 글이 비어 있어요.',
                                         '핸들러는 글을 받아 `text`에 담기만 해요.'],
                                  know='웹소켓 연결은 `Upgrade: websocket` 헤더가 있는 HTTP 요청으로 시작해요. 서버가 101 Switching Protocols로 답하면 같은 TCP 연결이 웹소켓 통로가 돼요. 그다음부터는 요청-응답이 아니라 양쪽이 아무 때나 글(메시지)을 보내요. 서버는 `session.sendMessage(new TextMessage(글))`로 보내요.',
                                  todo=[TODO_RUN_BEFORE + ' `A 받음` 뒤의 목록을 보세요.',
                                        '`고칠 곳` 아래에 `text` 앞에 「메아리: 」를 붙여 같은 세션으로 보내는 줄을 쓰세요.',
                                        TODO_RUN_AFTER, TODO_SUBMIT],
                                  starter=S1_START, solution=S1_SOLUTION, files=WS_FILES,
                                  tests=[('A 연결\nA 보냄 안녕\nA 보냄 반가워', 'A 받음 [메아리: 안녕, 메아리: 반가워]'),
                                         ('A 연결\nB 연결\nA 보냄 하나\nB 보냄 둘\nA 보냄 셋', 'A 받음 [메아리: 하나, 메아리: 셋]\nB 받음 [메아리: 둘]'),
                                         ('A 연결\nA 보냄 끝', 'A 받음 [메아리: 끝]')],
                                  success='보낸 글마다 「메아리: 」가 붙은 글이 같은 연결로 돌아와요.',
                                  complexity=dict(prior='스프링 부트 앱을 실제 포트로 띄우고 요청을 보내 봤어요.', new='웹소켓 세션의 sendMessage',
                                                  changed='받기만 하던 핸들러가 같은 세션으로 글을 보냄', evidence='클라이언트마다 받은 글 목록', lines=1),
                                  narration=[
                                      ('say', 'A가 연결해서 글 두 개를 보내는 순서예요.', 'text:입력 A 연결, A 보냄 안녕, A 보냄 반가워로 실행하면 A가 받은 글이 비어 있어요.'),
                                      ('run',),
                                      ('say', 'A 받음 뒤가 빈 대괄호예요. 서버에서 온 글이 없어요.', 'output'),
                                      ('say', '핸들러는 글을 text에 담기만 하고 아무것도 보내지 않아요.', 'code:String text = message.getPayload();'),
                                      ('patch', *FIX1, '같은 세션으로 메아리를 보내요.'),
                                      ('run',),
                                      ('say', '이제 메아리: 안녕, 메아리: 반가워가 왔어요. 연결은 하나 그대로고요.', 'output'),
                                      ('say', 'HTTP처럼 요청마다 응답을 만드는 게 아니에요. 열린 연결로 서버가 보낸 거예요.', 'text:그다음부터는 요청-응답이 아니라 양쪽이 아무 때나 글(메시지)을 보내요.'),
                                      ('say', '조심하세요. text 대신 message를 그대로 붙이기 쉬워요. 그러면 글 대신 TextMessage 설명 글자가 가요.', 'code:session.sendMessage(new TextMessage("메아리: " + text));'),
                                      ('submit',)],
                                  review={'조심하세요. text 대신 message를 그대로 붙이기 쉬워요. 그러면 글 대신 TextMessage 설명 글자가 가요.':
                                          '메시지 객체와 본문(payload)을 혼동하는 것이 이 스텝의 실제 실수예요. 기록된 오답(「메아리: 」 + message)이 「TextMessage payload=[안녕]…」을 보내 거절되는 것을 실행으로 확인해요.'},
                                  accepts=[([('        session.sendMessage(new TextMessage("메아리: " + text));\n',
                                              '        TextMessage reply = new TextMessage("메아리: " + message.getPayload());\n        session.sendMessage(reply);\n')],
                                            '답을 변수에 먼저 담고 본문을 다시 꺼내 써도 같은 세션으로 같은 글이 가요.')],
                                  rejects=[([('new TextMessage("메아리: " + text)', 'new TextMessage("메아리: " + message)')],
                                            'message는 TextMessage 객체예요. 글자로 붙이면 본문이 아니라 객체 설명이 가요.'),
                                           ([('        session.sendMessage(new TextMessage("메아리: " + text));\n',
                                              '        if (first == null) first = session;\n        first.sendMessage(new TextMessage("메아리: " + text));\n'),
                                             ('class ChatHandler extends TextWebSocketHandler {\n', 'class ChatHandler extends TextWebSocketHandler {\n    private WebSocketSession first;\n\n')],
                                            '처음 연결한 세션을 기억해 보내면 다른 클라이언트의 메아리가 엉뚱한 사람에게 가요. 연결마다 세션이 따로 있어요.')]),
                          ws_step(slug='state-per-session', title='연결마다 글 수를 따로 세게 하세요',
                                  objectives=['핸들러 객체 하나를 모든 연결이 같이 쓰므로, 연결마다 따로 둘 값은 세션의 attributes에 둬야 한다는 것을 확인해요.'],
                                  intro=['핸들러는 받은 글에 몇 번째 글인지 붙여 돌려줘요. 입력 `A 연결`, `B 연결`, `A 보냄 하나`, `B 보냄 둘`, `A 보냄 셋`으로 실행하면 번호가 섞여요.',
                                         '번호는 지금 핸들러의 필드 `count`에 있어요.'],
                                  know='`registry.addHandler(new ChatHandler(), "/chat")`로 만든 핸들러 객체는 하나예요. 모든 연결이 이 객체 하나를 같이 써서, 필드는 모든 연결이 나눠 가져요. 연결마다 따로인 값은 `session.getAttributes()`에 둬요. 연결이 닫히면 그 값도 함께 사라져요.',
                                  todo=[TODO_RUN_BEFORE + ' A와 B가 받은 번호를 보세요.',
                                        '필드 `count` 두 줄(주석 포함)을 지우세요.',
                                        '`고칠 곳` 아래 `count++;`를, 세션의 attributes에서 `count`를 꺼내 1을 더하고 다시 넣는 두 줄로 바꾸세요.',
                                        TODO_RUN_AFTER, TODO_SUBMIT],
                                  starter=S2_START, solution=S2_SOLUTION, files=WS_FILES,
                                  tests=[('A 연결\nB 연결\nA 보냄 하나\nB 보냄 둘\nA 보냄 셋', 'A 받음 [1번째: 하나, 2번째: 셋]\nB 받음 [1번째: 둘]'),
                                         ('A 연결\nA 보냄 하나\nA 보냄 둘', 'A 받음 [1번째: 하나, 2번째: 둘]'),
                                         ('A 연결\nA 보냄 가\nA 끊음\nB 연결\nB 보냄 나\nB 보냄 다', 'A 받음 [1번째: 가]\nB 받음 [1번째: 나, 2번째: 다]')],
                                  success='A와 B가 각자 1번째부터 세고, 새 연결은 다시 1번째부터예요.',
                                  complexity=dict(prior='세션으로 글을 돌려줘 봤어요.', new='연결마다 따로인 상태(세션 attributes)',
                                                  changed='핸들러 필드의 글 수를 세션 attributes로', evidence='클라이언트마다 받은 번호', lines=3),
                                  narration=[
                                      ('say', 'A와 B가 번갈아 글을 보내요. 각자 몇 번째 글인지 받아야 해요.', 'text:핸들러는 받은 글에 몇 번째 글인지 붙여 돌려줘요.'),
                                      ('run',),
                                      ('say', 'A는 1번째, 3번째, B는 2번째를 받았어요. 둘의 번호가 섞였죠.', 'output'),
                                      ('say', 'count가 핸들러의 필드예요. 핸들러는 하나라서 모든 연결이 이 값을 같이 써요.', 'code:private int count = 0;'),
                                      ('patch', *FIX2A, '필드를 지워요.'),
                                      ('patch', *FIX2B, '세션의 attributes에서 이 연결의 글 수를 꺼내고 다시 넣어요.'),
                                      ('run',),
                                      ('say', '이제 A는 1번째, 2번째, B는 1번째예요. 연결마다 따로 세요.', 'output'),
                                      ('say', '조심하세요. 메서드 안에 int count = 0을 두기 쉬워요. 그러면 글마다 0에서 새로 세서 늘 1번째예요.', 'code:int count = (int) session.getAttributes().getOrDefault("count", 0) + 1;'),
                                      ('submit',)],
                                  review={'조심하세요. 메서드 안에 int count = 0을 두기 쉬워요. 그러면 글마다 0에서 새로 세서 늘 1번째예요.':
                                          '지역 변수로 옮기면 섞이지 않는다고 보는 것이 이 스텝의 실제 실수예요. 기록된 오답(메서드 안 지역 변수)이 「1번째: 셋」을 보내 거절되는 것을 실행으로 확인해요.'},
                                  accepts=[([('        int count = (int) session.getAttributes().getOrDefault("count", 0) + 1;\n        session.getAttributes().put("count", count);\n',
                                              '        int count = (int) session.getAttributes().merge("count", 1, (a, b) -> (int) a + (int) b);\n')],
                                            'merge로 한 번에 더해도 세션마다 따로 세는 것은 같아요.'),
                                           ([('class ChatHandler extends TextWebSocketHandler {\n',
                                              'class ChatHandler extends TextWebSocketHandler {\n    // 세션 번호마다 글 수를 둬요.\n    private final java.util.Map<String, Integer> counts = new java.util.concurrent.ConcurrentHashMap<>();\n\n'),
                                             ('        int count = (int) session.getAttributes().getOrDefault("count", 0) + 1;\n        session.getAttributes().put("count", count);\n',
                                              '        int count = counts.merge(session.getId(), 1, Integer::sum);\n')],
                                            '세션 번호(getId)를 열쇠로 하는 맵에 두어도 연결마다 따로 세요.')],
                                  rejects=[([('        int count = (int) session.getAttributes().getOrDefault("count", 0) + 1;\n        session.getAttributes().put("count", count);\n',
                                              '        int count = 0;\n        count++;\n')],
                                            '지역 변수는 글이 올 때마다 새로 만들어져서 늘 1번째예요.'),
                                           ([('session.getAttributes().getOrDefault("count", 0)', 'session.getAttributes().getOrDefault("count", 1)')],
                                            '처음 값을 1로 두면 첫 글이 2번째가 돼요.')]),
                      ]),
             ]),
        dict(title='여럿에게 보내고 정리해요', objectives=['열린 연결 명단으로 여러 클라이언트에 방송하고, 연결이 닫히면 명단에서 빼야 한다는 것을 확인해요.'],
             units=[
                 dict(title='명단으로 방송하기', objectives=['연결이 열릴 때 명단에 넣고, 글을 명단의 모든 세션에 보내 방송해요.',
                                                       '닫힌 연결을 명단에 남기면 방송 중 오류로 보낸 사람의 연결까지 1011로 닫힌다는 것을 보고, 닫힐 때 명단에서 빼요.'],
                      premise='대화방 서버는 열린 연결(세션)을 명단 `sessions`에 모아 둬요. 서버는 글 앞에 지금 인원을 `[2명]`처럼 붙여요. 출력의 「서버가 닫음 1011」은 서버가 그 클라이언트의 연결을 오류로 닫았다는 뜻이에요.',
                      steps=[
                          ws_step(slug='broadcast-to-all', title='보낸 사람만 받는 대화방을 방송하게 하세요',
                                  objectives=['열린 연결 명단의 모든 세션에 보내야 여러 클라이언트가 같은 글을 받는다는 것을 확인해요.'],
                                  intro=['세 사람이 들어온 대화방이에요. 입력 `A 연결`, `B 연결`, `C 연결`, `A 보냄 안녕`, `C 보냄 반가워`로 실행하면 자기 글만 받아요.',
                                         '연결이 열리면 `afterConnectionEstablished`가 그 세션을 명단 `sessions`에 넣어요.'],
                                  know='방송(broadcast)은 같은 글을 여러 연결에 하나씩 보내는 거예요. 웹소켓에는 「모두에게」 보내는 기능이 따로 없어서, 서버가 열린 연결 명단을 돌며 `sendMessage`를 불러요. 명단은 여러 연결이 함께 쓰므로 `CopyOnWriteArraySet`처럼 동시에 써도 안전한 집합에 둬요.',
                                  todo=[TODO_RUN_BEFORE + ' 누가 누구의 글을 받았는지 보세요.',
                                        '`고칠 곳` 아래 `session.sendMessage(chat);`을 명단 `sessions`의 모든 세션에 `chat`을 보내는 반복문으로 바꾸세요.',
                                        TODO_RUN_AFTER, TODO_SUBMIT],
                                  starter=S3_START, solution=S3_SOLUTION, files=WS_FILES,
                                  tests=[('A 연결\nB 연결\nC 연결\nA 보냄 안녕\nC 보냄 반가워',
                                          'A 받음 [[3명] 안녕, [3명] 반가워]\nB 받음 [[3명] 안녕, [3명] 반가워]\nC 받음 [[3명] 안녕, [3명] 반가워]'),
                                         ('A 연결\nB 연결\nB 보냄 하나', 'A 받음 [[2명] 하나]\nB 받음 [[2명] 하나]'),
                                         ('A 연결\nA 보냄 혼자\nB 연결\nA 보냄 둘이', 'A 받음 [[1명] 혼자, [2명] 둘이]\nB 받음 [[2명] 둘이]')],
                                  success='누가 보내든 열린 연결 모두가 같은 글을 받아요.',
                                  complexity=dict(prior='세션으로 글을 보내고 세션마다 상태를 둬 봤어요.', new='열린 연결 명단으로 방송',
                                                  changed='보낸 사람에게만 보내던 것을 명단의 모두에게', evidence='클라이언트마다 받은 글', lines=1),
                                  narration=[
                                      ('say', '세 사람이 들어오고 A와 C가 글을 보내요.', 'text:입력 A 연결, B 연결, C 연결, A 보냄 안녕, C 보냄 반가워로 실행하면 자기 글만 받아요.'),
                                      ('run',),
                                      ('say', 'A는 안녕만, C는 반가워만 받았어요. B는 아무것도 못 받았고요.', 'output'),
                                      ('say', '글을 보낸 세션 하나에만 보내고 있어요.', 'code:session.sendMessage(chat);'),
                                      ('patch', *FIX3, '명단의 모든 세션에 보내요.'),
                                      ('run',),
                                      ('say', '이제 셋 모두 [3명] 안녕, [3명] 반가워를 받았어요.', 'output'),
                                      ('say', '조심하세요. 반복문 안에서 each 대신 session에 보내기 쉬워요. 그러면 보낸 사람만 인원수만큼 받아요.', 'code:for (WebSocketSession each : sessions) each.sendMessage(chat);'),
                                      ('submit',)],
                                  review={'조심하세요. 반복문 안에서 each 대신 session에 보내기 쉬워요. 그러면 보낸 사람만 인원수만큼 받아요.':
                                          '반복 변수 대신 바깥 변수를 쓰는 것이 이 스텝의 실제 실수예요. 기록된 오답(반복문 안 session.sendMessage)이 보낸 사람에게만 같은 글을 세 번 보내 거절되는 것을 실행으로 확인해요.'},
                                  accepts=[([('        for (WebSocketSession each : sessions) each.sendMessage(chat);\n',
                                              '        for (WebSocketSession each : sessions) {\n            each.sendMessage(chat);\n        }\n')],
                                            '중괄호를 둘러도 같은 반복문이에요.')],
                                  rejects=[([('for (WebSocketSession each : sessions) each.sendMessage(chat);', 'for (WebSocketSession each : sessions) session.sendMessage(chat);')],
                                            '반복문 안에서 보낸 사람 세션에 보내면 보낸 사람만 여러 번 받아요.'),
                                           ([('    public void afterConnectionEstablished(WebSocketSession session) {\n        sessions.add(session);\n    }\n',
                                              '    public void afterConnectionEstablished(WebSocketSession session) {\n    }\n'),
                                             ('        // 글 앞에 지금 대화방 인원을 붙여요.\n', '        sessions.add(session);\n        // 글 앞에 지금 대화방 인원을 붙여요.\n')],
                                            '글을 보낼 때 명단에 넣으면 아직 말하지 않은 사람은 방송을 못 받아요. 명단에는 연결이 열릴 때 넣어요.')]),
                          ws_step(slug='remove-closed-session', title='나간 사람 때문에 끊기는 대화방을 고치세요',
                                  objectives=['닫힌 연결을 명단에 남기면 방송이 닫힌 세션에 보내다 실패해 보낸 사람의 연결이 1011로 닫힌다는 것을 보고, 닫힐 때 명단에서 빼요.'],
                                  intro=['방송하는 대화방이에요. 입력 `A 연결`, `B 연결`, `B 끊음`, `A 보냄 안녕`, `C 연결`, `A 보냄 또`로 실행하면 A의 연결이 닫혀요.',
                                         '연결이 닫히면 `afterConnectionClosed`가 불리는데, 지금은 비어 있어요.'],
                                  know='연결이 닫혀도 명단 속 세션 객체는 그대로 남아요. 닫힌 세션에 `sendMessage`를 부르면 예외가 나고, 스프링은 그 예외가 난 핸들러의 세션, 즉 글을 보낸 사람의 연결을 1011(서버 오류)로 닫아요. 그래서 닫힐 때 명단에서 빼야 해요.',
                                  todo=[TODO_RUN_BEFORE + ' A의 줄 끝과 인원 수를 보세요.',
                                        '`afterConnectionClosed`의 `고칠 곳` 아래에 닫힌 `session`을 명단 `sessions`에서 빼는 줄을 쓰세요.',
                                        TODO_RUN_AFTER, TODO_SUBMIT],
                                  starter=S4_START, solution=S4_SOLUTION, files=WS_FILES,
                                  tests=[('A 연결\nB 연결\nB 끊음\nA 보냄 안녕\nC 연결\nA 보냄 또', 'A 받음 [[1명] 안녕, [2명] 또]\nB 받음 []\nC 받음 [[2명] 또]'),
                                         ('A 연결\nB 연결\nA 끊음\nB 보냄 혼자', 'A 받음 []\nB 받음 [[1명] 혼자]'),
                                         ('A 연결\nB 연결\nC 연결\nB 끊음\nC 보냄 둘만', 'A 받음 [[2명] 둘만]\nB 받음 []\nC 받음 [[2명] 둘만]')],
                                  success='누가 나가도 남은 사람의 연결은 닫히지 않고, 인원 수가 맞아요.',
                                  complexity=dict(prior='열린 연결 명단으로 방송해 봤어요.', new='연결 종료 처리(afterConnectionClosed)',
                                                  changed='닫힌 연결을 명단에서 뺌', evidence='「서버가 닫음 1011」 유무와 인원 수', lines=1),
                                  narration=[
                                      ('say', 'B가 나간 뒤에 A가 글을 보내는 순서예요.', 'text:입력 A 연결, B 연결, B 끊음, A 보냄 안녕, C 연결, A 보냄 또로 실행하면 A의 연결이 닫혀요.'),
                                      ('run',),
                                      ('say', 'A는 [2명] 안녕을 받은 뒤 서버가 닫음 1011이에요. C는 아무것도 못 받았어요.', 'output'),
                                      ('say', 'B는 나갔는데 인원이 2명이에요. 닫힌 B가 명단에 남아 있어요.', 'code:for (WebSocketSession each : sessions) each.sendMessage(chat);'),
                                      ('say', '방송이 닫힌 B에 보내다 예외가 났고, 스프링이 보낸 사람 A의 연결을 1011로 닫았어요.', 'text:스프링은 그 예외가 난 핸들러의 세션, 즉 글을 보낸 사람의 연결을 1011(서버 오류)로 닫아요.'),
                                      ('patch', *FIX4, '연결이 닫히면 명단에서 빼요.'),
                                      ('run',),
                                      ('say', '이제 A는 [1명] 안녕, [2명] 또를 받고, C도 [2명] 또를 받았어요.', 'output'),
                                      ('say', '조심하세요. 보낼 때 isOpen으로 닫힌 세션만 건너뛰기 쉬워요. 오류는 사라져도 명단은 계속 커지고 인원이 틀려요.', 'code:sessions.remove(session);'),
                                      ('submit',)],
                                  review={'조심하세요. 보낼 때 isOpen으로 닫힌 세션만 건너뛰기 쉬워요. 오류는 사라져도 명단은 계속 커지고 인원이 틀려요.':
                                          '닫힌 세션을 건너뛰기만 하면 된다고 보는 것이 이 스텝의 실제 실수예요. 기록된 오답(isOpen 검사, 예외 무시)이 「[2명] 안녕」처럼 나간 사람까지 센 인원을 보내 거절되는 것을 실행으로 확인해요.'},
                                  accepts=[([('        sessions.remove(session);\n', '        sessions.removeIf(each -> each.getId().equals(session.getId()));\n')],
                                            '세션 번호가 같은 것을 지워도 닫힌 연결이 명단에서 빠져요.')],
                                  rejects=[([('for (WebSocketSession each : sessions) each.sendMessage(chat);', 'for (WebSocketSession each : sessions) if (each.isOpen()) each.sendMessage(chat);'),
                                             ('        sessions.remove(session);\n', '')],
                                            '닫힌 세션을 건너뛰기만 하면 명단에 남아 인원이 틀려요.'),
                                           ([('for (WebSocketSession each : sessions) each.sendMessage(chat);',
                                              'for (WebSocketSession each : sessions) {\n            try {\n                each.sendMessage(chat);\n            } catch (Exception ignored) {\n            }\n        }'),
                                             ('        sessions.remove(session);\n', '')],
                                            '예외를 무시해도 닫힌 세션이 명단에 남아 인원이 틀려요.')]),
                      ]),
                 dict(title='들어오고 나갈 때 알리기', objectives=['연결이 열리고 닫히는 순간을 방송으로 알리고, 명단을 고치는 순서가 알림의 대상과 인원을 바꾼다는 것을 확인해요.'],
                      premise='대화방 서버가 누가 들어오면 「입장 · n명」, 누가 나가면 「퇴장 · n명」을 알려요. n은 그 순간 대화방 인원이에요. 모두에게 보내는 `broadcast` 메서드가 준비돼 있어요. 입력이 끝나면 클라이언트는 남은 연결을 처음 연결한 순서대로 끊고, 그때 오는 퇴장 알림도 받은 글에 들어가요.',
                      steps=[
                          ws_step(slug='join-leave-notices', title='입장·퇴장 알림이 모두에게 맞게 가게 하세요',
                                  objectives=['입장 알림은 명단 모두에게 방송하고, 퇴장 알림은 닫힌 연결을 명단에서 뺀 뒤 방송해야 대상과 인원이 맞는다는 것을 확인해요.'],
                                  intro=['입력 `A 연결`, `B 연결`, `A 보냄 안녕`, `B 끊음`, `A 보냄 혼자`로 실행하면 A가 B의 입장을 모르고, B가 나간 뒤 A의 연결이 닫혀요.',
                                         '고칠 곳은 두 군데예요. 입장 알림을 누구에게 보내는지와, 퇴장 알림과 명단 정리의 순서예요.'],
                                  know='알림의 대상은 그 순간의 명단이에요. 새 사람을 명단에 넣은 뒤 방송하면 새 사람과 기존 사람 모두 받아요. 나간 사람은 명단에서 먼저 빼고 방송해야, 닫힌 연결로 보내지 않고 인원도 남은 사람 수가 돼요.',
                                  todo=[TODO_RUN_BEFORE + ' A가 받은 입장 알림과 A의 줄 끝을 보세요.',
                                        '`고칠 곳(1)` 아래 줄을 `broadcast`로 입장 알림을 보내는 줄로 바꾸세요.',
                                        '`고칠 곳(2)` 아래 두 줄의 순서를 바꿔 명단에서 먼저 빼고 퇴장 알림을 방송하세요.',
                                        TODO_RUN_AFTER, TODO_SUBMIT],
                                  starter=S5_START, solution=S5_SOLUTION, files=WS_FILES,
                                  tests=[('A 연결\nB 연결\nA 보냄 안녕\nB 끊음\nA 보냄 혼자',
                                          'A 받음 [입장 · 1명, 입장 · 2명, [2명] 안녕, 퇴장 · 1명, [1명] 혼자]\nB 받음 [입장 · 2명, [2명] 안녕]'),
                                         ('A 연결\nB 연결\nC 연결\nA 끊음\nC 보냄 남은 둘',
                                          'A 받음 [입장 · 1명, 입장 · 2명, 입장 · 3명]\nB 받음 [입장 · 2명, 입장 · 3명, 퇴장 · 2명, [2명] 남은 둘]\nC 받음 [입장 · 3명, 퇴장 · 2명, [2명] 남은 둘, 퇴장 · 1명]'),
                                         ('A 연결\nA 끊음\nB 연결\nB 보냄 처음', 'A 받음 [입장 · 1명]\nB 받음 [입장 · 1명, [1명] 처음]')],
                                  success='모두가 입장·퇴장 알림과 맞는 인원을 받고, 누가 나가도 남은 사람의 연결이 닫히지 않아요.',
                                  complexity=dict(prior='방송하고 닫힌 연결을 명단에서 빼 봤어요.', new='연결 열림·닫힘 순간의 방송과 명단 정리 순서',
                                                  changed='입장 알림을 방송으로, 퇴장 알림을 명단 정리 뒤로', evidence='클라이언트마다 받은 입장·퇴장 알림과 인원, 1011 유무', lines=3),
                                  narration=[
                                      ('say', 'A와 B가 들어와 이야기하다가 B가 나가는 순서예요.', 'text:입력 A 연결, B 연결, A 보냄 안녕, B 끊음, A 보냄 혼자로 실행하면 A가 B의 입장을 모르고, B가 나간 뒤 A의 연결이 닫혀요.'),
                                      ('run',),
                                      ('say', 'A는 입장 · 1명만 받았어요. B가 들어온 건 몰라요. 그리고 A가 1011로 닫혔어요.', 'output'),
                                      ('say', '입장 알림을 들어온 사람에게만 보내고 있어요.', 'code:session.sendMessage(new TextMessage("입장 · " + sessions.size() + "명"));'),
                                      ('patch', *FIX5A, '입장 알림을 broadcast로 모두에게 보내요.'),
                                      ('run',),
                                      ('say', '이제 A가 입장 · 2명도 받았어요. 하지만 A는 아직 1011로 닫혀요.', 'output'),
                                      ('say', '퇴장 알림을 먼저 방송해서, 닫힌 B에게도 보내려다 실패해요. 그래서 명단에서 빼는 줄까지 못 가요.', 'code:broadcast("퇴장 · " + sessions.size() + "명");'),
                                      ('patch', *FIX5B, '명단에서 먼저 빼고 퇴장 알림을 방송해요.'),
                                      ('run',),
                                      ('say', 'A가 퇴장 · 1명, [1명] 혼자까지 받았어요. 연결도 닫히지 않았고요.', 'output'),
                                      ('say', '조심하세요. 퇴장 알림에서 isOpen으로 닫힌 연결만 건너뛰기 쉬워요. 오류는 없어도 인원이 나간 사람까지 세요.', 'code:sessions.remove(session);'),
                                      ('submit',)],
                                  review={'조심하세요. 퇴장 알림에서 isOpen으로 닫힌 연결만 건너뛰기 쉬워요. 오류는 없어도 인원이 나간 사람까지 세요.':
                                          '대상만 거르면 된다고 보는 것이 이 도전의 실제 실수예요. 기록된 오답(isOpen으로 거른 뒤 명단에서 뺌)이 「퇴장 · 2명」처럼 나간 사람까지 센 인원을 보내 거절되는 것을 실행으로 확인해요.'},
                                  accepts=[([('        sessions.remove(session);\n        broadcast("퇴장 · " + sessions.size() + "명");\n',
                                              '        if (sessions.remove(session)) {\n            broadcast("퇴장 · " + sessions.size() + "명");\n        }\n')],
                                            '명단에서 뺀 경우에만 알려도 같아요.')],
                                  rejects=[([('        // 들어온 사람만이 아니라 대화방 모두에게 알려요.\n        broadcast("입장 · " + sessions.size() + "명");\n',
                                              '        session.sendMessage(new TextMessage("입장 · " + sessions.size() + "명"));\n')],
                                            '들어온 사람에게만 알리면 기존 사람은 누가 들어왔는지 몰라요.'),
                                           ([('        sessions.remove(session);\n        broadcast("퇴장 · " + sessions.size() + "명");\n',
                                              '        for (WebSocketSession each : sessions) if (each.isOpen()) each.sendMessage(new TextMessage("퇴장 · " + sessions.size() + "명"));\n        sessions.remove(session);\n')],
                                            '닫힌 연결을 건너뛰어도 아직 명단에 있어서 인원이 나간 사람까지 세요.'),
                                           ([('        sessions.remove(session);\n        broadcast("퇴장 · " + sessions.size() + "명");\n',
                                              '        broadcast("퇴장 · " + sessions.size() + "명");\n        sessions.remove(session);\n')],
                                            '먼저 방송하면 닫힌 연결로 보내다 실패해 명단에서 빼지 못해요.')]),
                      ]),
             ]),
    ],
    after='spring-rest-validation', sequence_prerequisites=['spring-boot-first', 'sse-reconnect', 'network-tcp'],
    sequence_rationale=('realtime_rationale',
                        '실시간 수업 B·C(websocket-basics → stomp-destinations)는 Spring Boot 웹 두 수업(spring-rest-validation) 바로 뒤, SQL 앞에 둔다. '
                        'DB 없이 spring-websocket 묶음만 쓴다. B의 선수는 Spring Boot 첫 앱(spring-boot-first), SSE(sse-reconnect), TCP(network-tcp)이고, C의 선수는 B다. '
                        'SSE(sse-reconnect)는 HTTP 심화(http-reuse-cache) 바로 뒤에 있어 B보다 앞선다. 기존 수업의 상대 순서는 바꾸지 않는다.'),
    openings=['이 수업에서는 연결 하나로 서버와 클라이언트가 언제든 주고받는 WebSocket을 배워요.',
              '준비된 클라이언트가 입력대로 움직이고, 누가 무엇을 받았는지 출력으로 봐요.'],
    challenge_reason='입장 알림의 대상과 퇴장 알림·명단 정리의 순서를 함께 바로잡아, 방송과 연결 종료 처리를 묶는 마지막 문제예요.',
)
