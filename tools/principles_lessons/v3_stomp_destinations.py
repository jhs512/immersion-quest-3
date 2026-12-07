"""V3 실시간 수업 C(이슈 #32): STOMP 브로커 목적지 → /app 목적지와 컨트롤러 → 목적지 변수로 방 나누기 → 인터셉터로 /topic 직접 보내기 막기 → 공지 권한(도전).

모든 스텝이 `spring-websocket` 묶음(`java_libraries`, 컴파일 실행)으로 채점해요. STOMP는 새 전송 방식이 아니라 웹소켓 글 안에
넣는 프레임 약속이라는 것을, 준비 파일 app/Check.java의 클라이언트가 웹소켓 위로 STOMP 프레임 글자를 직접 보내며 보여 줘요.
검사 코드는 서버의 inbound·outbound 채널을 스레드 하나로 두고, 프레임마다 ping의 pong을 기다려 결과가 늘 같아요.
권한 단계는 Spring Security(#27, 아직 공개 전) 없이 ChannelInterceptor와 연결 때 확인한 역할만으로 다뤄요.
"""
from common import TODO_RUN_BEFORE, TODO_RUN_AFTER, TODO_SUBMIT, java_lesson
from realtime_common import STOMP_FILES, ws_step

ADDED_ON = '2026-12-07'
APPROVAL = dict(
    status='approved', mode='delegated_scope', by='오너의 위임 결정(2026-12-06, 이슈 #10 분할 계획 6절)',
    evidence='2026-12-06 오너 결정: #10을 하위 이슈 #21~#34로 나누고 「사람 검토 없이 위임 진행. 검증은 실제 실행 근거로 보고」. '
             '#32 수업 C 범위(STOMP 목적지·구독 → 메시지 권한, STOMP를 별도 전송 기술로 혼동하지 않음, spring-websocket 묶음, 옛 초안 원본이 없어 새로 작성)로 만든 수업이에요. '
             '권한 단계는 #27(Spring Security)이 공개 전이라 ChannelInterceptor로만 다뤄요. 이 PRD와 문제 내용을 사람이 개별 검토했다고 주장하지 않아요.')

BASE = ['org.springframework.boot.SpringApplication', 'org.springframework.boot.autoconfigure.SpringBootApplication',
        'org.springframework.context.annotation.Configuration', 'org.springframework.messaging.simp.config.MessageBrokerRegistry',
        'org.springframework.web.socket.config.annotation.EnableWebSocketMessageBroker',
        'org.springframework.web.socket.config.annotation.StompEndpointRegistry',
        'org.springframework.web.socket.config.annotation.WebSocketMessageBrokerConfigurer']
CONTROLLER = ['org.springframework.messaging.handler.annotation.MessageMapping', 'org.springframework.messaging.handler.annotation.SendTo',
              'org.springframework.stereotype.Controller']
GUARD = ['org.springframework.messaging.Message', 'org.springframework.messaging.MessageChannel', 'org.springframework.messaging.MessageDeliveryException',
         'org.springframework.messaging.simp.config.ChannelRegistration', 'org.springframework.messaging.simp.stomp.StompCommand',
         'org.springframework.messaging.simp.stomp.StompHeaderAccessor', 'org.springframework.messaging.support.ChannelInterceptor']


def imports(*names):
    return 'package app;\n\n' + '\n'.join(f'import {n};' for n in sorted(set(names), key=lambda n: (not n.startswith('java.'), n))) + '\n'


CONFIG_HEAD = r"""
// STOMP 설정이에요. 클라이언트는 /stomp 웹소켓 연결 위로 STOMP 프레임(글자)을 주고받아요.
@Configuration
@EnableWebSocketMessageBroker
class StompConfig implements WebSocketMessageBrokerConfigurer {
"""
ENDPOINT = r"""    // STOMP 클라이언트가 연결할 웹소켓 주소예요.
    @Override
    public void registerStompEndpoints(StompEndpointRegistry registry) {
        registry.addEndpoint("/stomp");
    }

    @Override
    public void configureMessageBroker(MessageBrokerRegistry registry) {
"""
BROKER_QUEUE = r"""        // 고칠 곳: 브로커가 맡을 목적지의 앞부분이에요.
        registry.enableSimpleBroker("/queue");
"""
BROKER_TOPIC = r"""        // 브로커가 맡을 목적지의 앞부분이에요. 이 앞부분의 목적지로 온 글은 그 목적지를 구독한 클라이언트에게 가요.
        registry.enableSimpleBroker("/topic");
"""
APP_NONE = r"""        // 고칠 곳: 서버 코드(@MessageMapping)가 맡을 목적지의 앞부분을 정해요.
"""
APP_PREFIX = r"""        // 서버 코드(@MessageMapping)가 맡을 목적지의 앞부분이에요. /app/chat은 앞부분을 뗀 /chat으로 @MessageMapping 메서드에 가요.
        registry.setApplicationDestinationPrefixes("/app");
"""
BROKER_END = r"""    }
"""
CONFIG_END = r"""}
"""
MAIN = r"""
// 스프링 부트 앱의 시작점이에요. 내장 웹 서버(톰캣)가 웹소켓 연결을 받고, 그 위의 STOMP 프레임은 스프링이 처리해요.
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
CHAT = r"""
// /app/chat으로 온 글을 서버 코드가 먼저 다듬어 /topic/chat 구독자에게 보내요.
@Controller
class ChatController {
    @MessageMapping("/chat")
    @SendTo("/topic/chat")
    String chat(String text) {
        // 나쁜 말을 가려요.
        return text.replace("바보", "**");
    }
}
"""

# ---------------------------------------------------------------- 1. 브로커 목적지
S1_START = imports(*BASE) + CONFIG_HEAD + ENDPOINT + BROKER_QUEUE + BROKER_END + CONFIG_END + MAIN
FIX1 = (BROKER_QUEUE, BROKER_TOPIC)
S1_SOLUTION = S1_START.replace(*FIX1)

# ---------------------------------------------------------------- 2. /app 목적지
S2_START = imports(*BASE, *CONTROLLER) + CONFIG_HEAD + ENDPOINT + BROKER_TOPIC + APP_NONE + BROKER_END + CONFIG_END + CHAT + MAIN
FIX2 = (APP_NONE, APP_PREFIX)
S2_SOLUTION = S2_START.replace(*FIX2)

# ---------------------------------------------------------------- 3. 목적지 변수로 방 나누기
ROOM = r"""
// 방마다 목적지가 달라요. /app/room/1로 온 글은 1번 방 구독자에게 가야 해요.
@Controller
class RoomController {
    // {room} 자리의 값(방 번호)을 room 매개변수로 받아요.
    @MessageMapping("/room/{room}")
    // 고칠 곳: 답을 보낼 목적지예요.
    @SendTo("/topic/room/1")
    String room(@DestinationVariable String room, String text) {
        return room + "번 방: " + text;
    }
}
"""
FIX3 = ("""    // 고칠 곳: 답을 보낼 목적지예요.
    @SendTo("/topic/room/1")
""", """    // 받은 목적지의 {room} 값을 답의 목적지에도 넣어요. 2번 방 글은 /topic/room/2로 가요.
    @SendTo("/topic/room/{room}")
""")
S3_START = (imports(*BASE, *CONTROLLER, 'org.springframework.messaging.handler.annotation.DestinationVariable')
            + CONFIG_HEAD + ENDPOINT + BROKER_TOPIC + APP_PREFIX + BROKER_END + CONFIG_END + ROOM + MAIN)
S3_SOLUTION = S3_START.replace(*FIX3)

# ---------------------------------------------------------------- 4. 인터셉터로 /topic 직접 보내기 막기
INBOUND_HEAD = r"""
    // 클라이언트가 보낸 STOMP 프레임이 서버 안으로 들어가는 길(clientInboundChannel)에 검사를 끼워요.
    @Override
    public void configureClientInboundChannel(ChannelRegistration registration) {
        registration.interceptors(new ChannelInterceptor() {
            // 프레임이 브로커·컨트롤러로 가기 전에 불려요. 예외를 던지면 그 프레임은 막히고, 클라이언트는 ERROR 프레임을 받은 뒤 연결이 닫혀요.
            @Override
            public Message<?> preSend(Message<?> message, MessageChannel channel) {
                StompHeaderAccessor stomp = StompHeaderAccessor.wrap(message);
"""
GUARD_NONE = r"""                // 고칠 곳: 클라이언트가 /topic 목적지로 바로 보내는(SEND) 프레임을 막아요.
"""
GUARD_TOPIC = r"""                // /topic 목적지에는 서버 코드만 보내요. 클라이언트가 바로 보내면(SEND) 필터를 건너뛰니까 막아요.
                if (StompCommand.SEND.equals(stomp.getCommand()) && stomp.getDestination().startsWith("/topic/")) {
                    throw new MessageDeliveryException("/topic에는 서버만 보낼 수 있어요");
                }
"""
INBOUND_TAIL = r"""                return message;
            }
        });
    }
"""
S4_START = (imports(*BASE, *CONTROLLER, *GUARD) + CONFIG_HEAD + ENDPOINT + BROKER_TOPIC + APP_PREFIX + BROKER_END
            + INBOUND_HEAD + GUARD_NONE + INBOUND_TAIL + CONFIG_END + CHAT + MAIN)
FIX4 = (GUARD_NONE, GUARD_TOPIC)
S4_SOLUTION = S4_START.replace(*FIX4)

# ---------------------------------------------------------------- 5. 도전: 공지 권한
ROLES = r"""    // 연결할 때 내미는 열쇠(passcode)와 그 역할이에요. 실제 서비스는 로그인으로 사람을 확인해요(Spring Security).
    static final Map<String, String> ROLES = Map.of("k-admin", "관리자", "k-member", "회원");

"""
CONNECT_ROLE = r"""                if (StompCommand.CONNECT.equals(stomp.getCommand())) {
                    // 연결할 때 한 번 열쇠로 역할을 찾아 이 연결의 보관함(세션 attributes)에 둬요. 열쇠가 없거나 틀리면 손님이에요.
                    // 열쇠 없이 연결하면 passcode가 null이에요. Map.of로 만든 맵은 null로 찾을 수 없어서 빈 글자로 바꿔 찾아요.
                    String key = stomp.getPasscode() == null ? "" : stomp.getPasscode();
                    stomp.getSessionAttributes().put("role", ROLES.getOrDefault(key, "손님"));
                }
                String role = (String) stomp.getSessionAttributes().get("role");
"""
GUARD_CHAT_ONLY = r"""                // 고칠 곳(1): 클라이언트가 /topic 목적지로 바로 보내는(SEND) 프레임을 막아요.
                if (StompCommand.SEND.equals(stomp.getCommand()) && "/topic/chat".equals(stomp.getDestination())) {
                    throw new MessageDeliveryException("/topic에는 서버만 보낼 수 있어요");
                }
                // 고칠 곳(2): 공지(/app/notice)는 관리자만 보내요.
                if (StompCommand.SEND.equals(stomp.getCommand()) && "/app/notice".equals(stomp.getDestination())) {
                    throw new MessageDeliveryException("공지는 관리자만 보낼 수 있어요");
                }
"""
GUARD_FIX_A = ("""                // 고칠 곳(1): 클라이언트가 /topic 목적지로 바로 보내는(SEND) 프레임을 막아요.
                if (StompCommand.SEND.equals(stomp.getCommand()) && "/topic/chat".equals(stomp.getDestination())) {
""", """                // /topic 아래 모든 목적지에는 서버 코드만 보내요. /topic/chat 하나만 막으면 /topic/notice로 바로 보낼 수 있어요.
                if (StompCommand.SEND.equals(stomp.getCommand()) && stomp.getDestination().startsWith("/topic/")) {
""")
GUARD_FIX_B = ("""                // 고칠 곳(2): 공지(/app/notice)는 관리자만 보내요.
                if (StompCommand.SEND.equals(stomp.getCommand()) && "/app/notice".equals(stomp.getDestination())) {
""", """                // 공지(/app/notice)는 연결 때 확인한 역할이 관리자가 아닐 때만 막아요. 관리자의 공지는 통과해요.
                if (StompCommand.SEND.equals(stomp.getCommand()) && "/app/notice".equals(stomp.getDestination()) && !"관리자".equals(role)) {
""")
NOTICE = r"""
// 채팅은 나쁜 말을 가리고, 공지는 머리말을 붙여 각자의 목적지로 보내요.
@Controller
class ChatController {
    @MessageMapping("/chat")
    @SendTo("/topic/chat")
    String chat(String text) {
        return text.replace("바보", "**");
    }

    @MessageMapping("/notice")
    @SendTo("/topic/notice")
    String notice(String text) {
        return "[공지] " + text;
    }
}
"""
S5_START = (imports(*BASE, *CONTROLLER, *GUARD, 'java.util.Map') + CONFIG_HEAD + ROLES + ENDPOINT + BROKER_TOPIC + APP_PREFIX + BROKER_END
            + INBOUND_HEAD + CONNECT_ROLE + GUARD_CHAT_ONLY + INBOUND_TAIL + CONFIG_END + NOTICE + MAIN)
S5_SOLUTION = S5_START.replace(*GUARD_FIX_A).replace(*GUARD_FIX_B)

TOPIC_ERROR = 'ERROR /topic에는 서버만 보낼 수 있어요'
NOTICE_ERROR = 'ERROR 공지는 관리자만 보낼 수 있어요'

LESSON = java_lesson(
    key='stomp-destinations', folder='stomp_destinations', pilot='스', revision=1,
    category='spring', category_title='스프링', track=None,
    category_evidence='스프링 부트 앱의 STOMP 설정(브로커·/app 목적지, @MessageMapping·@SendTo, 목적지 변수)과 ChannelInterceptor로 메시지를 막는 것을 실제 웹소켓 연결로 다루는 스프링 수업이에요.',
    track_evidence='트랙 없음: 새 수업의 트랙(필수·고급)은 사용자 승인 없이 정하지 않아요.',
    added_on=ADDED_ON, approval=APPROVAL,
    origin='이슈 #32 수업 C(#10 분할, 2026-12-06 오너 위임 결정)로 새로 만든 실시간 통신 선택 수업.',
    decided_by='오너 위임: 2026-12-06 #10 분할 계획 결정(분류는 작성자 판단)',
    title='STOMP · 목적지와 구독',
    audience='WebSocket 수업을 마친 자바 학습자. 웹소켓 핸들러로 주고받기와 방송을 해 봤고, 연결 명단을 직접 관리하는 번거로움을 겪은 사람',
    prerequisites=['웹소켓 연결로 글을 주고받고, 열린 연결 명단으로 방송해 봤어요(WebSocket · 한 연결로 주고받기).',
                   '스프링 부트 앱의 컨트롤러가 주소별로 요청을 받는 것을 알아요(Spring Boot 첫 앱).'],
    objectives=['STOMP는 새 전송 방식이 아니라 웹소켓 글 안에 넣는 프레임 약속이고, 브로커가 목적지별 구독자에게 MESSAGE를 나눠 준다는 것을 확인해요.',
                '/app 목적지는 서버 코드(@MessageMapping)를 거치고 /topic 목적지는 브로커로 바로 간다는 것을 구별하고, 목적지 변수로 방마다 다른 목적지에 보내요.',
                '클라이언트가 보낸 프레임을 ChannelInterceptor로 명령과 목적지를 보고 막고, 역할은 연결 때 확인한 값으로 판단해요.'],
    scope=['spring-websocket 묶음의 @EnableWebSocketMessageBroker, 단순 브로커(enableSimpleBroker)와 애플리케이션 목적지 앞부분(setApplicationDestinationPrefixes), '
           '@MessageMapping·@SendTo·@DestinationVariable, CONNECT·SUBSCRIBE·SEND·MESSAGE·ERROR 프레임, '
           'configureClientInboundChannel의 ChannelInterceptor.preSend와 StompHeaderAccessor(명령·목적지·passcode·세션 attributes), MessageDeliveryException으로 막기. '
           '클라이언트는 웹소켓 위로 STOMP 프레임 글자를 보내는 준비 파일의 작은 클라이언트예요.'],
    out_of_scope=['Spring Security의 메시지 보안과 로그인(#27 이후)', '외부 브로커(RabbitMQ 등)와 브로커 릴레이', '사용자별 목적지(/user)와 @SendToUser',
                  '하트비트·ACK·트랜잭션 프레임', '브라우저의 STOMP 자바스크립트 클라이언트', 'SockJS'],
    sources=[
        ('https://stomp.github.io/stomp-specification-1.2.html#STOMP_Frames',
         'STOMP 프레임은 명령 줄, 헤더 줄들, 빈 줄, 본문, 널 문자(^@)로 이루어진 글자예요. 클라이언트는 CONNECT·SUBSCRIBE·SEND를, 서버는 CONNECTED·MESSAGE·RECEIPT·ERROR를 보내요.',
         'STOMP 1.2 명세예요. 준비 파일의 클라이언트가 이 글자를 웹소켓 글로 직접 보내요. 서버가 ERROR를 보내면 연결을 닫는 것도 명세대로예요.'),
        ('https://docs.spring.io/spring-framework/reference/web/websocket/stomp/message-flow.html',
         '목적지가 애플리케이션 앞부분(/app)으로 시작하면 @MessageMapping 메서드로, 브로커 앞부분(/topic)으로 시작하면 브로커로 바로 가요. 메서드의 반환값은 @SendTo의 목적지로 브로커에 보내져요.',
         '스프링 공식 문서(Flow of Messages)예요. /topic으로 바로 보낸 글이 컨트롤러의 필터를 건너뛰는 것을 실행으로 확인해요.'),
        ('https://docs.spring.io/spring-framework/reference/web/websocket/stomp/handle-annotations.html',
         '@MessageMapping의 경로에 {변수}를 두고 @DestinationVariable로 받을 수 있고, @SendTo 목적지에도 같은 변수 자리를 쓸 수 있어요.',
         '스프링 공식 문서(Annotated Controllers)예요. @SendTo("/topic/room/{room}")가 방마다 다른 목적지로 가는 것을 실행으로 확인해요.'),
        ('https://docs.spring.io/spring-framework/reference/web/websocket/stomp/interceptors.html',
         'configureClientInboundChannel에 ChannelInterceptor를 등록하면 클라이언트가 보낸 메시지를 처리 전에 볼 수 있어요. StompHeaderAccessor로 명령과 헤더를 읽어요.',
         '스프링 공식 문서(Interception)예요. preSend에서 예외를 던지면 클라이언트가 ERROR 프레임을 받고 연결이 1002로 닫히는 것을 실행으로 확인해요.'),
        ('https://docs.spring.io/spring-framework/reference/web/websocket/stomp/authentication.html',
         'STOMP의 login·passcode 헤더로 사람을 확인하는 대신 HTTP 쪽 인증을 쓰는 것을 권해요. 메시지 권한은 Spring Security가 맡아요.',
         '스프링 공식 문서(Authentication)예요. 이 수업의 passcode 열쇠는 「연결 때 한 번 확인한 역할을 이후 프레임에 쓴다」를 보이는 작은 모형이고, 실제 인증 방법이 아니에요.'),
    ],
    description='스프링 부트 앱의 STOMP 설정과 컨트롤러를 고쳐요. 준비된 클라이언트가 입력대로 연결·구독·보냄을 하면, 클라이언트마다 받은 STOMP 프레임을 세요.',
    brief=('웹소켓 위의 STOMP로 목적지를 구독하고, 서버가 목적지마다 글을 나눠 주는 법을 다뤄요.',
           '대화방을 목적지로 나누고, 서버 코드를 거치게 하고, 아무나 보낼 수 없게 막아요.',
           ['STOMP는 웹소켓 글 안의 약속이에요.', '/app은 서버 코드, /topic은 브로커예요.', '프레임을 명령과 목적지로 막아요.'],
           '스프링 부트 4.2와 spring-websocket 묶음을 컴파일해 실행해요. 준비된 클라이언트가 웹소켓 위로 STOMP 프레임을 보내요.',
           '연결 명단을 직접 돌리지 않고, 「이 목적지를 듣는 사람에게」 보내려면 무엇이 필요할까요?'),
    representative=dict(slug='notice-permission', expected_action='공지 검사에 연결 때 확인한 역할 조건을 더해 관리자의 공지만 통과시키고, /topic 아래 모든 목적지로 바로 보내기를 막아요.',
                        acceptance='관리자의 공지는 구독자에게 가고, 회원·손님의 공지와 /topic/notice로 바로 보낸 글은 ERROR로 막혀야 해요.',
                        reset='준비 코드와 입력으로 돌아가요.', narration='관리자의 공지까지 막히는 것을 보고 역할 조건을 더한 뒤, /topic 검사도 넓혀 다시 실행해요.'),
    chapters=[
        dict(title='목적지로 보내고 구독으로 받아요', objectives=['STOMP 프레임이 웹소켓 글 안에 들어 있다는 것을 보고, 브로커 목적지와 애플리케이션 목적지를 구별해요.'],
             units=[
                 dict(title='브로커와 /app', objectives=['브로커가 맡는 목적지 앞부분을 정해야 구독자가 MESSAGE를 받는다는 것을 확인해요.',
                                                     '/app 목적지는 @MessageMapping 메서드를 거쳐 @SendTo 목적지로 간다는 것을 확인해요.'],
                      premise='스프링 부트 앱이 /stomp 주소에서 웹소켓 연결을 받아요. 준비 파일(app/Check.java)의 클라이언트가 입력 한 줄마다 STOMP 프레임을 보내요: `A 연결`은 CONNECT, `A 구독 /topic/news`는 SUBSCRIBE, `A 보냄 /topic/news 속보`는 SEND예요. 끝나면 클라이언트마다 받은 프레임을 「MESSAGE 목적지 본문」처럼 출력해요.',
                      steps=[
                          ws_step(slug='broker-prefix', title='구독자가 아무것도 못 받는 브로커 설정을 고치세요',
                                  objectives=['단순 브로커는 enableSimpleBroker로 정한 앞부분의 목적지만 맡아, 그 목적지를 구독한 클라이언트에게 MESSAGE를 보낸다는 것을 확인해요.'],
                                  intro=['입력 `B 연결`, `B 구독 /topic/news`, `A 연결`, `A 보냄 /topic/news 속보`로 실행하면 B가 받은 것이 없어요.',
                                         '브로커 설정은 `configureMessageBroker`에 있어요.'],
                                  know='STOMP는 새 연결 방식이 아니에요. 웹소켓 글 하나에 프레임 하나를 넣는 약속이에요. 프레임은 명령 줄(SEND), 헤더 줄(destination:/topic/news), 빈 줄, 본문(속보), 널 문자로 끝나요. 브로커(broker)는 목적지마다 구독자 명단을 가진 우체국이에요. `enableSimpleBroker(앞부분)`으로 맡을 목적지를 정해요.',
                                  todo=[TODO_RUN_BEFORE + ' `B 받음` 뒤의 목록을 보세요.',
                                        '`고칠 곳` 아래 줄의 앞부분 `/queue`를 클라이언트가 쓰는 목적지의 앞부분으로 바꾸세요.',
                                        TODO_RUN_AFTER, TODO_SUBMIT],
                                  starter=S1_START, solution=S1_SOLUTION, files=STOMP_FILES,
                                  tests=[('B 연결\nB 구독 /topic/news\nA 연결\nA 보냄 /topic/news 속보', 'B 받음 [MESSAGE /topic/news 속보]\nA 받음 []'),
                                         ('A 연결\nB 연결\nC 연결\nA 구독 /topic/news\nB 구독 /topic/sports\nC 보냄 /topic/news 비\nC 보냄 /topic/sports 골',
                                          'A 받음 [MESSAGE /topic/news 비]\nB 받음 [MESSAGE /topic/sports 골]\nC 받음 []'),
                                         ('A 연결\nA 구독 /topic/news\nA 보냄 /topic/news 나에게', 'A 받음 [MESSAGE /topic/news 나에게]')],
                                  success='목적지를 구독한 클라이언트만 그 목적지로 보낸 글을 MESSAGE로 받아요.',
                                  complexity=dict(prior='웹소켓 연결 명단으로 직접 방송해 봤어요.', new='STOMP 프레임과 브로커 목적지',
                                                  changed='브로커가 맡는 앞부분을 /queue에서 /topic으로', evidence='클라이언트마다 받은 MESSAGE 프레임', lines=1),
                                  narration=[
                                      ('say', 'B가 /topic/news를 구독하고, A가 거기로 속보를 보내요.', 'text:입력 B 연결, B 구독 /topic/news, A 연결, A 보냄 /topic/news 속보로 실행하면 B가 받은 것이 없어요.'),
                                      ('run',),
                                      ('say', 'B 받음 뒤가 빈 대괄호예요. 속보가 아무에게도 안 갔어요.', 'output'),
                                      ('say', '브로커가 /queue로 시작하는 목적지만 맡고 있어요. /topic/news는 맡는 곳이 없어요.', 'code:registry.enableSimpleBroker("/queue");'),
                                      ('patch', *FIX1, '브로커가 /topic으로 시작하는 목적지를 맡게 해요.'),
                                      ('run',),
                                      ('say', '이제 B가 MESSAGE /topic/news 속보를 받았어요. 보낸 A는 구독하지 않아서 빈 목록이고요.', 'output'),
                                      ('say', '명단을 직접 돌리지 않았어요. 브로커가 구독자에게 나눠 줬어요.', 'text:브로커(broker)는 목적지마다 구독자 명단을 가진 우체국이에요.'),
                                      ('say', '조심하세요. 목적지 하나(/topic/news)를 통째로 적기 쉬워요. 그러면 /topic/sports 같은 다른 목적지는 아무도 못 받아요.', 'code:registry.enableSimpleBroker("/topic");'),
                                      ('submit',)],
                                  review={'조심하세요. 목적지 하나(/topic/news)를 통째로 적기 쉬워요. 그러면 /topic/sports 같은 다른 목적지는 아무도 못 받아요.':
                                          '앞부분이 아니라 목적지 하나를 등록한다고 보는 것이 이 스텝의 실제 오해예요. 기록된 오답(enableSimpleBroker("/topic/news"))이 둘째 입력에서 sports 구독자가 빈 목록이라 거절되는 것을 실행으로 확인해요.'},
                                  accepts=[([('registry.enableSimpleBroker("/topic");', 'registry.enableSimpleBroker("/topic", "/queue");')],
                                            '앞부분을 여럿 맡겨도 /topic 목적지는 브로커가 맡아요.')],
                                  rejects=[([('registry.enableSimpleBroker("/topic");', 'registry.enableSimpleBroker("/topic/news");')],
                                            '목적지 하나만 맡기면 /topic/sports는 아무도 받지 못해요.'),
                                           ([('registry.enableSimpleBroker("/topic");', 'registry.enableSimpleBroker("topic");')],
                                            '목적지는 /로 시작해요. 앞부분도 /topic이어야 맞아요.')]),
                          ws_step(slug='app-destination', title='서버 코드를 거치지 않는 글을 고치세요',
                                  objectives=['/app으로 시작하는 목적지는 @MessageMapping 메서드를 거쳐 @SendTo 목적지로 가고, /topic 목적지는 서버 코드 없이 브로커로 바로 간다는 것을 확인해요.'],
                                  intro=['채팅 컨트롤러는 /app/chat으로 온 글에서 「바보」를 가려 /topic/chat으로 보내요. 입력 `B 연결`, `B 구독 /topic/chat`, `A 연결`, `A 보냄 /app/chat 바보야`로 실행하면 B가 받은 것이 없어요.',
                                         '브로커 설정은 고쳐 두었어요. `/app` 앞부분은 아직 아무 곳에도 연결되지 않았어요.'],
                                  know='목적지 앞부분이 프레임이 갈 곳을 정해요. `setApplicationDestinationPrefixes("/app")`을 두면 /app/chat은 앞부분을 뗀 /chat으로 `@MessageMapping("/chat")` 메서드에 가요. 메서드가 돌려준 값은 `@SendTo`의 목적지로 브로커에 가요. /topic으로 바로 보낸 글은 메서드를 거치지 않아요.',
                                  todo=[TODO_RUN_BEFORE + ' B가 받은 것을 보세요.',
                                        '`고칠 곳` 아래에 서버 코드가 맡을 목적지 앞부분을 `/app`으로 정하는 줄을 쓰세요.',
                                        TODO_RUN_AFTER,
                                        '입력 `A 연결`, `A 구독 /topic/chat`, `A 보냄 /app/chat 안녕`, `A 보냄 /topic/chat 바보`로도 실행해 두 글의 차이를 보세요.',
                                        TODO_SUBMIT],
                                  starter=S2_START, solution=S2_SOLUTION, files=STOMP_FILES,
                                  tests=[('B 연결\nB 구독 /topic/chat\nA 연결\nA 보냄 /app/chat 바보야', 'B 받음 [MESSAGE /topic/chat **야]\nA 받음 []'),
                                         ('A 연결\nA 구독 /topic/chat\nA 보냄 /app/chat 안녕\nA 보냄 /topic/chat 바보', 'A 받음 [MESSAGE /topic/chat 안녕, MESSAGE /topic/chat 바보]'),
                                         ('A 연결\nB 연결\nB 구독 /topic/chat\nA 보냄 /app/chat 바보 바보', 'A 받음 []\nB 받음 [MESSAGE /topic/chat ** **]')],
                                  success='/app/chat으로 보낸 글은 가려진 채 /topic/chat 구독자에게 가요.',
                                  complexity=dict(prior='브로커 목적지로 보내고 구독해 봤어요.', new='애플리케이션 목적지(/app)와 @MessageMapping·@SendTo',
                                                  changed='/app 앞부분을 서버 코드에 연결', evidence='구독자가 받은 글이 가려졌는지', lines=1),
                                  narration=[
                                      ('say', 'A가 /app/chat으로 바보야를 보내요. 컨트롤러가 가려서 /topic/chat으로 보내야 해요.', 'text:채팅 컨트롤러는 /app/chat으로 온 글에서 「바보」를 가려 /topic/chat으로 보내요.'),
                                      ('run',),
                                      ('say', 'B가 받은 것이 없어요. 글이 컨트롤러에 닿지 않았어요.', 'output'),
                                      ('say', '/app 앞부분을 서버 코드에 연결하는 설정이 없어요.', 'code:// 고칠 곳: 서버 코드(@MessageMapping)가 맡을 목적지의 앞부분을 정해요.'),
                                      ('patch', *FIX2, '/app 앞부분을 서버 코드에 연결해요.'),
                                      ('run',),
                                      ('say', '이제 B가 MESSAGE /topic/chat **야를 받았어요. 바보가 가려졌죠.', 'output'),
                                      ('say', '/app/chat은 컨트롤러를 거쳐 @SendTo의 /topic/chat으로 갔어요.', 'code:@SendTo("/topic/chat")'),
                                      ('say', '조심하세요. @MessageMapping에 /app/chat을 통째로 적기 쉬워요. 앞부분은 설정이 떼고 나머지 /chat만 맞춰요.', 'code:@MessageMapping("/chat")'),
                                      ('submit',)],
                                  review={'조심하세요. @MessageMapping에 /app/chat을 통째로 적기 쉬워요. 앞부분은 설정이 떼고 나머지 /chat만 맞춰요.':
                                          '목적지 전체를 매핑에 적는 것이 이 스텝의 실제 실수예요. 기록된 오답(@MessageMapping("/app/chat"))이 앞부분을 뗀 /chat과 맞지 않아 아무도 받지 못해 거절되는 것을 실행으로 확인해요.'},
                                  accepts=[([('registry.setApplicationDestinationPrefixes("/app");', 'registry.setApplicationDestinationPrefixes("/app/");')],
                                            '/app/으로 적어도 /app/chat에서 같은 /chat이 남아요.')],
                                  rejects=[([('    @MessageMapping("/chat")\n', '    @MessageMapping("/app/chat")\n')],
                                            '앞부분은 설정이 떼요. 매핑에 /app/chat을 적으면 남은 /chat과 맞지 않아요.'),
                                           ([('@SendTo("/topic/chat")', '@SendTo("/app/chat")')],
                                            '답을 /app으로 보내면 브로커가 맡지 않아 구독자에게 가지 않아요.')]),
                      ]),
             ]),
        dict(title='구독을 나누고 보내기를 막아요', objectives=['목적지 변수로 방마다 다른 목적지에 보내고, 클라이언트가 보낸 프레임을 명령·목적지·역할로 막아요.'],
             units=[
                 dict(title='방 나누기와 막기', objectives=['@MessageMapping의 목적지 변수를 @SendTo에도 써서, 방마다 그 방 구독자에게만 가게 해요.',
                                                       'ChannelInterceptor로 클라이언트가 /topic으로 바로 보내는 SEND를 막고, 막힌 클라이언트가 ERROR 프레임을 받는 것을 확인해요.'],
                      premise='/app 앞부분은 서버 코드, /topic 앞부분은 브로커가 맡는 설정이에요. 출력의 「ERROR 글」은 서버가 보낸 ERROR 프레임의 message 헤더이고, 「서버가 닫음 1002」는 그 뒤 서버가 연결을 닫았다는 뜻이에요.',
                      steps=[
                          ws_step(slug='room-destination', title='모든 방의 글이 1번 방으로 가는 것을 고치세요',
                                  objectives=['목적지 변수 {room}을 @SendTo 목적지에도 넣어, 방마다 그 방을 구독한 클라이언트에게만 보내요.'],
                                  intro=['방 컨트롤러는 /app/room/1, /app/room/2처럼 방 번호가 들어간 목적지로 글을 받아요. 입력 `A 연결`, `B 연결`, `A 구독 /topic/room/1`, `B 구독 /topic/room/2`, `A 보냄 /app/room/1 안녕`, `B 보냄 /app/room/2 반가워`로 실행하면 2번 방 글이 1번 방으로 가요.',
                                         '받은 방 번호는 `@DestinationVariable`로 매개변수 `room`에 들어와요.'],
                                  know='`@MessageMapping("/room/{room}")`의 {room}은 목적지의 그 자리 값을 받는 변수예요. `@SendTo`에도 같은 {room} 자리를 쓰면 받은 방 번호가 답의 목적지에 들어가요. 구독은 목적지 글자가 같아야 받아요.',
                                  todo=[TODO_RUN_BEFORE + ' A와 B가 받은 방을 보세요.',
                                        '`고칠 곳` 아래 `@SendTo`의 목적지에서 `1`을 받은 방 번호 자리 `{room}`으로 바꾸세요.',
                                        TODO_RUN_AFTER, TODO_SUBMIT],
                                  starter=S3_START, solution=S3_SOLUTION, files=STOMP_FILES,
                                  tests=[('A 연결\nB 연결\nA 구독 /topic/room/1\nB 구독 /topic/room/2\nA 보냄 /app/room/1 안녕\nB 보냄 /app/room/2 반가워',
                                          'A 받음 [MESSAGE /topic/room/1 1번 방: 안녕]\nB 받음 [MESSAGE /topic/room/2 2번 방: 반가워]'),
                                         ('A 연결\nA 구독 /topic/room/1\nA 구독 /topic/room/3\nA 보냄 /app/room/3 셋', 'A 받음 [MESSAGE /topic/room/3 3번 방: 셋]'),
                                         ('A 연결\nB 연결\nC 연결\nA 구독 /topic/room/2\nB 구독 /topic/room/2\nC 보냄 /app/room/2 둘에게',
                                          'A 받음 [MESSAGE /topic/room/2 2번 방: 둘에게]\nB 받음 [MESSAGE /topic/room/2 2번 방: 둘에게]\nC 받음 []')],
                                  success='방 글은 그 방을 구독한 클라이언트에게만 가요.',
                                  complexity=dict(prior='/app 목적지와 @SendTo로 구독자에게 보내 봤어요.', new='목적지 변수(@DestinationVariable)와 방마다 다른 목적지',
                                                  changed='@SendTo 목적지의 고정 번호를 {room}으로', evidence='클라이언트마다 받은 방의 MESSAGE', lines=1),
                                  narration=[
                                      ('say', 'A는 1번 방, B는 2번 방을 구독하고 각자 자기 방에 글을 보내요.', 'text:방 컨트롤러는 /app/room/1, /app/room/2처럼 방 번호가 들어간 목적지로 글을 받아요.'),
                                      ('run',),
                                      ('say', 'A가 2번 방: 반가워까지 받았어요. 목적지는 /topic/room/1이고요. B는 아무것도 못 받았어요.', 'output'),
                                      ('say', '답의 목적지가 1번 방으로 고정돼 있어요.', 'code:@SendTo("/topic/room/1")'),
                                      ('patch', *FIX3, '받은 방 번호를 답의 목적지에 넣어요.'),
                                      ('run',),
                                      ('say', '이제 A는 1번 방 글만, B는 2번 방 글만 받아요.', 'output'),
                                      ('say', '조심하세요. /topic/room/*로 보내면 모든 방이 받는다고 생각하기 쉬워요. 별표는 보내는 목적지에서 그냥 글자라 아무도 못 받아요.', 'code:@SendTo("/topic/room/{room}")'),
                                      ('submit',)],
                                  review={'조심하세요. /topic/room/*로 보내면 모든 방이 받는다고 생각하기 쉬워요. 별표는 보내는 목적지에서 그냥 글자라 아무도 못 받아요.':
                                          '보내는 목적지에 와일드카드를 쓰면 여러 방에 간다고 보는 것이 이 스텝의 실제 오해예요. 기록된 오답(@SendTo("/topic/room/*"))이 모든 클라이언트를 빈 목록으로 만들어 거절되는 것을 실행으로 확인해요.'},
                                  accepts=[([('import org.springframework.messaging.handler.annotation.SendTo;\n', 'import org.springframework.messaging.simp.SimpMessagingTemplate;\n'),
                                             ('    // 받은 목적지의 {room} 값을 답의 목적지에도 넣어요. 2번 방 글은 /topic/room/2로 가요.\n    @SendTo("/topic/room/{room}")\n    String room(@DestinationVariable String room, String text) {\n        return room + "번 방: " + text;\n    }\n',
                                              '    void room(@DestinationVariable String room, String text) {\n        template.convertAndSend("/topic/room/" + room, room + "번 방: " + text);\n    }\n'),
                                             ('class RoomController {\n', 'class RoomController {\n    private final SimpMessagingTemplate template;\n\n    RoomController(SimpMessagingTemplate template) {\n        this.template = template;\n    }\n\n')],
                                            'SimpMessagingTemplate으로 방 목적지를 직접 만들어 보내도 같은 방 구독자만 받아요.')],
                                  rejects=[([('@SendTo("/topic/room/{room}")', '@SendTo("/topic/room/*")')],
                                            '별표는 보내는 목적지에서 그냥 글자예요. /topic/room/1을 구독한 사람은 받지 못해요.'),
                                           ([('@SendTo("/topic/room/{room}")', '@SendTo("/topic/room")')],
                                            '/topic/room은 /topic/room/1과 다른 목적지예요. 구독은 글자가 같아야 받아요.')]),
                          ws_step(slug='block-direct-topic', title='필터를 건너뛰는 직접 보내기를 막으세요',
                                  objectives=['ChannelInterceptor의 preSend에서 명령(SEND)과 목적지(/topic/)를 함께 보고 막아야, 구독은 되고 직접 보내기만 ERROR가 된다는 것을 확인해요.'],
                                  intro=['채팅 컨트롤러가 나쁜 말을 가리지만, 클라이언트가 /topic/chat으로 바로 보내면 거치지 않아요. 입력 `B 연결`, `B 구독 /topic/chat`, `A 연결`, `A 보냄 /app/chat 바보야`, `A 보냄 /topic/chat 바보`로 실행하면 가리지 않은 바보가 B에게 가요.',
                                         '클라이언트 프레임이 서버 안으로 들어가는 길에 인터셉터가 끼워져 있어요. `stomp.getCommand()`는 명령, `stomp.getDestination()`은 목적지예요.'],
                                  know='`ChannelInterceptor.preSend`는 클라이언트가 보낸 프레임이 브로커·컨트롤러로 가기 전에 불려요. 여기서 `MessageDeliveryException`을 던지면 그 프레임은 막히고, 클라이언트는 그 예외의 글이 message 헤더에 담긴 ERROR 프레임을 받아요. STOMP 규칙대로 서버는 ERROR 뒤에 연결을 닫아요.',
                                  todo=[TODO_RUN_BEFORE + ' B가 받은 두 글을 비교하세요.',
                                        '`고칠 곳` 아래에, 명령이 `StompCommand.SEND`이고 목적지가 `/topic/`으로 시작하면 `new MessageDeliveryException("/topic에는 서버만 보낼 수 있어요")`를 던지는 if 문을 쓰세요.',
                                        TODO_RUN_AFTER, TODO_SUBMIT],
                                  starter=S4_START, solution=S4_SOLUTION, files=STOMP_FILES,
                                  tests=[('B 연결\nB 구독 /topic/chat\nA 연결\nA 보냄 /app/chat 바보야\nA 보냄 /topic/chat 바보',
                                          f'B 받음 [MESSAGE /topic/chat **야]\nA 받음 [{TOPIC_ERROR}] · 서버가 닫음 1002'),
                                         ('A 연결\nA 구독 /topic/chat\nA 보냄 /app/chat 안녕', 'A 받음 [MESSAGE /topic/chat 안녕]'),
                                         ('A 연결\nA 구독 /topic/news\nB 연결\nB 보냄 /topic/news 가짜 속보', f'A 받음 []\nB 받음 [{TOPIC_ERROR}] · 서버가 닫음 1002')],
                                  success='/topic으로 바로 보낸 글은 ERROR로 막히고, 구독과 /app 글은 그대로 돼요.',
                                  complexity=dict(prior='/app과 /topic 목적지의 차이를 봤어요.', new='ChannelInterceptor로 프레임 막기와 ERROR 프레임',
                                                  changed='SEND이면서 /topic 목적지인 프레임을 막음', evidence='구독자가 받은 글과 보낸 사람의 ERROR·1002', lines=3),
                                  narration=[
                                      ('say', 'A가 /app/chat과 /topic/chat으로 한 번씩 보내요.', 'text:채팅 컨트롤러가 나쁜 말을 가리지만, 클라이언트가 /topic/chat으로 바로 보내면 거치지 않아요.'),
                                      ('run',),
                                      ('say', 'B가 **야와 함께 가려지지 않은 바보도 받았어요.', 'output'),
                                      ('say', '인터셉터가 모든 프레임을 그대로 통과시키고 있어요.', 'code:return message;'),
                                      ('patch', *FIX4, 'SEND이면서 /topic으로 가는 프레임이면 예외를 던져 막아요.'),
                                      ('run',),
                                      ('say', '이제 B는 **야만 받았어요. A는 ERROR를 받고 서버가 닫음 1002예요.', 'output'),
                                      ('say', '조심하세요. 명령은 보지 않고 목적지만 보고 막기 쉬워요. 그러면 /topic 구독(SUBSCRIBE)까지 막혀 아무도 못 받아요.', 'code:if (StompCommand.SEND.equals(stomp.getCommand()) && stomp.getDestination().startsWith("/topic/")) {'),
                                      ('submit',)],
                                  review={'조심하세요. 명령은 보지 않고 목적지만 보고 막기 쉬워요. 그러면 /topic 구독(SUBSCRIBE)까지 막혀 아무도 못 받아요.':
                                          '목적지만 보면 된다는 것이 이 스텝의 실제 실수예요. 기록된 오답(명령 확인 없이 /topic 목적지 모두 막음)이 구독한 B를 ERROR로 끊어 거절되는 것을 실행으로 확인해요.'},
                                  accepts=[([('StompCommand.SEND.equals(stomp.getCommand())', 'stomp.getCommand() == StompCommand.SEND')],
                                            'StompCommand는 열거형이라 ==로 비교해도 같아요.')],
                                  rejects=[([('if (StompCommand.SEND.equals(stomp.getCommand()) && stomp.getDestination().startsWith("/topic/")) {',
                                              'if (stomp.getDestination() != null && stomp.getDestination().startsWith("/topic/")) {')],
                                            '명령을 보지 않으면 /topic 구독까지 막혀요.'),
                                           ([('                    throw new MessageDeliveryException("/topic에는 서버만 보낼 수 있어요");\n', '                    return null;\n')],
                                            'null을 돌려주면 프레임이 조용히 버려져서 보낸 사람은 막힌 줄 몰라요.'),
                                           ([('stomp.getDestination().startsWith("/topic/")', '"/topic/chat".equals(stomp.getDestination())')],
                                            '/topic/chat 하나만 막으면 /topic/news 같은 다른 목적지로 바로 보낼 수 있어요.')]),
                      ]),
                 dict(title='역할로 막기', objectives=['연결 때 확인한 역할을 세션에 두고, 명령과 목적지에 따라 역할이 맞는 프레임만 통과시켜요.'],
                      premise='공지(/app/notice)는 관리자만 보낼 수 있어야 해요. 클라이언트는 연결할 때 열쇠를 내밀어요: `M 연결 k-admin`은 관리자 열쇠, `U 연결 k-member`는 회원 열쇠, 열쇠 없이 `G 연결`이면 손님이에요. 서버는 CONNECT 때 한 번 열쇠로 역할을 찾아 그 연결의 세션 attributes에 둬요.',
                      steps=[
                          ws_step(slug='notice-permission', title='공지와 /topic 직접 보내기를 모두 막으세요',
                                  objectives=['/topic 아래 모든 목적지로 바로 보내기를 막고, /app/notice는 연결 때 세션에 둔 역할이 관리자일 때만 통과시켜요.'],
                                  intro=['입력 `M 연결 k-admin`, `U 연결 k-member`, `G 연결`, `G 구독 /topic/notice`, `M 보냄 /app/notice 점검 안내`, `U 보냄 /app/notice 가짜 공지`로 실행하면 관리자 M의 공지까지 막혀 G가 아무것도 못 받아요.',
                                         '고칠 곳은 두 군데예요. 공지 검사가 역할을 보지 않고 모든 공지를 막고, /topic 직접 보내기 검사는 /topic/chat 하나만 막아요. 이 연결의 역할은 변수 `role`에 들어 있어요.'],
                                  know='권한은 「누가(역할) · 무엇을(명령) · 어디에(목적지)」를 함께 봐요. 역할은 프레임마다 클라이언트가 적은 헤더로 믿지 않고, 연결할 때 서버가 확인해 세션 attributes에 둔 값을 꺼내 써요. 실제 서비스에서는 로그인과 Spring Security가 이 확인을 맡아요.',
                                  todo=[TODO_RUN_BEFORE + ' M과 G가 받은 것을 보세요.',
                                        '`고칠 곳(1)`의 조건을 목적지가 `/topic/`으로 시작하는지 보도록 바꾸세요.',
                                        '`고칠 곳(2)` 아래 if 문의 조건 끝에, `role`이 「관리자」가 아니라는 조건을 `&&`로 더하세요.',
                                        TODO_RUN_AFTER, TODO_SUBMIT],
                                  starter=S5_START, solution=S5_SOLUTION, files=STOMP_FILES,
                                  tests=[('M 연결 k-admin\nU 연결 k-member\nG 연결\nG 구독 /topic/notice\nM 보냄 /app/notice 점검 안내\nU 보냄 /app/notice 가짜 공지',
                                          f'M 받음 []\nU 받음 [{NOTICE_ERROR}] · 서버가 닫음 1002\nG 받음 [MESSAGE /topic/notice [공지] 점검 안내]'),
                                         ('U 연결 k-member\nU 구독 /topic/notice\nG 연결\nG 보냄 /topic/notice 가짜',
                                          f'U 받음 []\nG 받음 [{TOPIC_ERROR}] · 서버가 닫음 1002'),
                                         ('M 연결 k-admin\nM 구독 /topic/notice\nM 보냄 /app/notice 안녕\nG 연결 wrong-key\nG 보냄 /app/notice 나도',
                                          f'M 받음 [MESSAGE /topic/notice [공지] 안녕]\nG 받음 [{NOTICE_ERROR}] · 서버가 닫음 1002')],
                                  success='관리자의 공지만 구독자에게 가고, 회원·손님의 공지와 /topic/notice 직접 보내기는 ERROR로 막혀요.',
                                  complexity=dict(prior='인터셉터로 /topic 직접 보내기를 막아 봤어요.', new='연결 때 확인한 역할로 명령·목적지 권한 판단',
                                                  changed='공지 검사에 역할 조건을 더하고 /topic 검사를 앞부분으로 넓힘', evidence='공지 구독자가 받은 글과 ERROR·1002', lines=2),
                                  narration=[
                                      ('say', '관리자 M과 회원 U가 공지를 하나씩 보내고, 손님 G가 공지를 구독해요.', 'text:입력 M 연결 k-admin, U 연결 k-member, G 연결, G 구독 /topic/notice, M 보냄 /app/notice 점검 안내, U 보냄 /app/notice 가짜 공지로 실행하면 관리자 M의 공지까지 막혀 G가 아무것도 못 받아요.'),
                                      ('run',),
                                      ('say', 'M도 U도 ERROR를 받았어요. 관리자의 점검 안내까지 막혀서 G가 받은 것이 없어요.', 'output'),
                                      ('say', '공지 검사가 누가 보냈는지 보지 않아요. role에는 연결 때 찾은 역할이 있어요.', 'code:String role = (String) stomp.getSessionAttributes().get("role");'),
                                      ('patch', *GUARD_FIX_B, '역할이 관리자가 아닐 때만 막도록 조건을 더해요.'),
                                      ('run',),
                                      ('say', '이제 U의 가짜 공지는 ERROR로 막혔어요. G는 M의 점검 안내만 받았고요.', 'output'),
                                      ('say', '그런데 /topic 검사는 /topic/chat 하나만 막아요. /topic/notice로 바로 보내면 공지 검사를 건너뛰어요.', 'code:"/topic/chat".equals(stomp.getDestination())'),
                                      ('patch', *GUARD_FIX_A, '/topic으로 시작하는 모든 목적지로 바로 보내기를 막아요.'),
                                      ('run',),
                                      ('say', '첫 입력의 결과는 그대로예요. 두 검사가 함께 공지를 지켜요.', 'output'),
                                      ('say', '조심하세요. 역할을 SEND 프레임의 passcode 헤더로 다시 찾기 쉬워요. 연결 뒤 프레임에는 열쇠가 없어서 관리자도 막혀요.', 'code:stomp.getSessionAttributes().put("role", ROLES.getOrDefault(key, "손님"));'),
                                      ('submit',)],
                                  review={'조심하세요. 역할을 SEND 프레임의 passcode 헤더로 다시 찾기 쉬워요. 연결 뒤 프레임에는 열쇠가 없어서 관리자도 막혀요.':
                                          '역할을 프레임마다 그 프레임의 헤더로 판단하는 것이 이 도전의 실제 실수예요. 기록된 오답(SEND의 passcode로 역할을 찾음)이 관리자 M의 공지까지 ERROR로 막아 거절되는 것을 실행으로 확인해요.'},
                                  accepts=[([('&& !"관리자".equals(role)) {', '&& !Objects.equals(role, "관리자")) {'),
                                             ('import java.util.Map;\n', 'import java.util.Map;\nimport java.util.Objects;\n')],
                                            'Objects.equals로 비교해도 같아요.')],
                                  rejects=[([('&& !"관리자".equals(role)) {', '&& !"관리자".equals(ROLES.get(stomp.getPasscode()))) {')],
                                            'SEND 프레임에는 열쇠가 없어요. 연결 때 세션에 둔 역할을 써야 해요.'),
                                           ([('if (StompCommand.SEND.equals(stomp.getCommand()) && "/app/notice".equals(stomp.getDestination()) && !"관리자".equals(role)) {',
                                              'if (StompCommand.SUBSCRIBE.equals(stomp.getCommand()) && "/topic/notice".equals(stomp.getDestination()) && !"관리자".equals(role)) {')],
                                            '구독을 막으면 회원은 공지를 못 받고, 회원의 가짜 공지는 그대로 나가요.'),
                                           ([('stomp.getDestination().startsWith("/topic/")', '"/topic/chat".equals(stomp.getDestination())')],
                                            '/topic/chat만 막으면 /topic/notice로 바로 보내 공지 검사를 건너뛸 수 있어요.')]),
                      ]),
             ]),
    ],
    after='websocket-basics', sequence_prerequisites=['websocket-basics'],
    openings=['이 수업에서는 웹소켓 위에서 목적지와 구독으로 글을 나눠 주는 STOMP를 배워요.',
              '준비된 클라이언트가 보낸 STOMP 프레임과 받은 프레임을 출력으로 봐요.'],
    challenge_reason='/topic 직접 보내기 검사를 넓히고 공지 권한을 연결 때 확인한 역할로 판단해, 목적지·구독과 메시지 권한을 묶는 마지막 문제예요.',
)
