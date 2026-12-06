"""P3 입력 검증과 오류 응답(이슈 #24 수업 B): 요청 본문 DTO → @Valid로 400 → 제약 더하기 → 오류 본문 통일 → 필드 메시지 → 필터로 요청 흐름 보기.

모든 스텝이 `spring-boot-web` 묶음(`java_libraries`, 컴파일 실행)으로 채점해요. 같은 JVM의 검사 코드가 앱의 자동 배정
포트로 실제 HTTP 요청(GET·POST·DELETE)을 보내 상태 코드·Content-Type·본문을 출력해요. DB는 없어요.
필터 스텝은 필터와 컨트롤러가 출력한 줄을 함께 봐요. 두 줄 모두 응답이 나가기 전에 출력돼서 순서가 정해져 있어요.
"""
from common import TODO_RUN_BEFORE, TODO_RUN_AFTER, TODO_SUBMIT, java_lesson
from spring_web_common import CHECK_ANY, MAIN, default_error, web

ADDED_ON = '2026-12-07'
APPROVAL = dict(
    status='approved', mode='delegated_scope', by='오너의 위임 결정(2026-12-06, 이슈 #10 분할 계획 6절)',
    evidence='2026-12-06 오너 결정: #10을 하위 이슈 #21~#34로 나누고 「사람 검토 없이 위임 진행. 검증은 실제 실행 근거로 보고」. '
             '#24 범위(수업 B: DTO → 검증 실패 400 → 오류 본문 통일 → 요청 흐름을 보는 필터, 옛 초안 원본이 없어 새로 작성)로 만든 수업이에요. '
             '이 PRD와 문제 내용을 사람이 개별 검토했다고 주장하지 않아요.')

BASE_IMPORTS = """package app;

import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.util.Scanner;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RestController;
"""
VALID_IMPORTS = """import jakarta.validation.Valid;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Size;
"""
ERROR_IMPORTS = """import java.util.HashMap;
import java.util.Map;
import org.springframework.http.HttpStatus;
import org.springframework.validation.FieldError;
import org.springframework.web.bind.MethodArgumentNotValidException;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestControllerAdvice;
"""
FILTER_IMPORTS = """import jakarta.servlet.FilterChain;
import jakarta.servlet.ServletException;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import java.io.IOException;
import org.springframework.stereotype.Component;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.filter.OncePerRequestFilter;
"""
IMPORTS1 = BASE_IMPORTS
IMPORTS2 = VALID_IMPORTS + BASE_IMPORTS.replace('package app;\n\n', '')
IMPORTS2 = 'package app;\n\n' + IMPORTS2
IMPORTS4 = 'package app;\n\n' + VALID_IMPORTS + BASE_IMPORTS.replace('package app;\n\n', '') + ERROR_IMPORTS
IMPORTS6 = 'package app;\n\n' + VALID_IMPORTS + FILTER_IMPORTS + BASE_IMPORTS.replace('package app;\n\n', '') + ERROR_IMPORTS

RESPONSE = """
// 응답 본문으로 보내는 메모예요. {"id":3,"title":"요가"} 모양의 JSON이 돼요.
record MemoResponse(int id, String title) {}
"""
NEXT_ID = """    // 미리 1번 장보기, 2번 운동이 있다고 치고 새 메모는 3번부터 번호를 붙여요.
    private int nextId = 3;
"""
NOT_BLANK = 'record MemoRequest(@NotBlank(message = "제목을 입력하세요") String title) {}'
SIZE = '@Size(max = 20, message = "제목은 20자까지예요")'
BOTH = f'record MemoRequest(@NotBlank(message = "제목을 입력하세요") {SIZE} String title) {{}}'

# ---------------------------------------------------------------- 1. 요청 본문을 객체로
S1_START = IMPORTS1 + """
// 메모를 만들 때 받는 요청 본문이에요. {"title":"요가"} 같은 JSON을 이 레코드로 받을 수 있어요.
record MemoRequest(String title) {}
""" + RESPONSE + """
// POST /memos로 새 메모를 만드는 컨트롤러예요.
@RestController
class MemoController {
""" + NEXT_ID + """
    // 고칠 곳: 요청 본문을 JSON 글자 그대로 받아요.
    @PostMapping("/memos")
    MemoResponse add(@RequestBody String body) {
        return new MemoResponse(nextId++, body);
    }
}
""" + MAIN + CHECK_ANY
FIX1 = ("""    // 고칠 곳: 요청 본문을 JSON 글자 그대로 받아요.
    @PostMapping("/memos")
    MemoResponse add(@RequestBody String body) {
        return new MemoResponse(nextId++, body);""", """    // 매개변수 타입이 레코드면 스프링이 JSON 본문을 읽어 MemoRequest 객체로 바꿔 줘요.
    @PostMapping("/memos")
    MemoResponse add(@RequestBody MemoRequest request) {
        // JSON의 title 값은 request.title()로 꺼내요.
        return new MemoResponse(nextId++, request.title());""")
S1_SOLUTION = S1_START.replace(*FIX1)

# ---------------------------------------------------------------- 2. @Valid로 400
CONTROLLER2_HEAD = """
// POST /memos로 새 메모를 만드는 컨트롤러예요.
@RestController
class MemoController {
""" + NEXT_ID
S2_START = IMPORTS2 + """
// 메모를 만들 때 받는 요청 본문이에요. 제목은 비어 있으면 안 된다는 제약(@NotBlank)을 적어 두었어요.
""" + NOT_BLANK + '\n' + RESPONSE + CONTROLLER2_HEAD + """
    // 고칠 곳: 빈 제목을 직접 검사해 예외를 던져요.
    @PostMapping("/memos")
    MemoResponse add(@RequestBody MemoRequest request) {
        if (request.title() == null || request.title().isBlank()) throw new IllegalArgumentException("제목이 비었어요");
        return new MemoResponse(nextId++, request.title());
    }
}
""" + MAIN + CHECK_ANY
FIX2 = ("""    // 고칠 곳: 빈 제목을 직접 검사해 예외를 던져요.
    @PostMapping("/memos")
    MemoResponse add(@RequestBody MemoRequest request) {
        if (request.title() == null || request.title().isBlank()) throw new IllegalArgumentException("제목이 비었어요");
""", """    // @Valid가 붙은 매개변수는 메서드가 불리기 전에 레코드의 제약을 검사해요.
    // 제약을 어기면 메서드는 불리지 않고 400 Bad Request로 거절돼요.
    @PostMapping("/memos")
    MemoResponse add(@Valid @RequestBody MemoRequest request) {
""")
S2_SOLUTION = S2_START.replace(*FIX2)

# ---------------------------------------------------------------- 3. 제약 더하기
ADD_VALID = """    // @Valid가 붙은 매개변수는 메서드가 불리기 전에 레코드의 제약을 검사해요. 어기면 400이에요.
    @PostMapping("/memos")
    MemoResponse add(@Valid @RequestBody MemoRequest request) {
        return new MemoResponse(nextId++, request.title());
    }
"""
S3_START = IMPORTS2 + """
// 메모를 만들 때 받는 요청 본문이에요.
// 고칠 곳: 비어 있으면 안 된다는 제약만 있고, 길이 제약이 없어요.
""" + NOT_BLANK + '\n' + RESPONSE + CONTROLLER2_HEAD + '\n' + ADD_VALID + "}\n" + MAIN + CHECK_ANY
FIX3 = ("""// 고칠 곳: 비어 있으면 안 된다는 제약만 있고, 길이 제약이 없어요.
""" + NOT_BLANK, """// 제약은 필드마다 여러 개 붙일 수 있어요. @Valid가 모두 검사해요.
// @Size(max = 20)은 글자 수가 20을 넘으면 어긴 것으로 봐요.
""" + BOTH)
S3_SOLUTION = S3_START.replace(*FIX3)

# ---------------------------------------------------------------- 4. 오류 본문 통일
ERRORS_TYPES = """
// 오류가 나면 보내는 본문이에요. 모든 오류를 {"code":…,"message":…} 모양으로 맞춰요.
record ErrorBody(String code, String message) {}

// 없는 번호를 찾을 때 던지는 예외예요.
class MemoNotFoundException extends RuntimeException {
    MemoNotFoundException(int id) {
        super(id + "번 메모가 없어요");
    }
}
"""
CONTROLLER4 = """
// 메모를 만들고(POST) 번호로 찾는(GET) 컨트롤러예요.
@RestController
class MemoController {
    // 1번 장보기, 2번 운동이 들어 있어요. 새 메모는 3번부터 번호를 붙여요.
    private final Map<Integer, String> memos = new HashMap<>(Map.of(1, "장보기", 2, "운동"));
    private int nextId = 3;

    @PostMapping("/memos")
    MemoResponse add(@Valid @RequestBody MemoRequest request) {
        int id = nextId++;
        memos.put(id, request.title());
        return new MemoResponse(id, request.title());
    }

    @GetMapping("/memos/{id}")
    MemoResponse find(@PathVariable int id) {
        String title = memos.get(id);
        if (title == null) throw new MemoNotFoundException(id);
        return new MemoResponse(id, title);
    }
}
"""
NOT_FOUND_HANDLER = """
// 컨트롤러에서 나온 예외를 응답으로 바꾸는 곳이에요.
@RestControllerAdvice
class ApiErrors {
    // MemoNotFoundException이 나면 이 메서드가 받아 404와 ErrorBody로 응답해요.
    @ExceptionHandler(MemoNotFoundException.class)
    @ResponseStatus(HttpStatus.NOT_FOUND)
    ErrorBody notFound(MemoNotFoundException e) {
        return new ErrorBody("NOT_FOUND", e.getMessage());
    }
"""
REQUEST_BOTH = """
// 메모를 만들 때 받는 요청 본문이에요. 제목은 비어 있으면 안 되고 20자까지예요.
""" + BOTH + '\n'
S4_START = IMPORTS4 + REQUEST_BOTH + RESPONSE + ERRORS_TYPES + CONTROLLER4 + NOT_FOUND_HANDLER + """
    // 고칠 곳: 검증 실패를 받을 메서드인데, 받을 예외와 상태 코드를 적지 않았어요.
    ErrorBody invalid(MethodArgumentNotValidException e) {
        return new ErrorBody("INVALID", "입력이 잘못됐어요");
    }
}
""" + MAIN + CHECK_ANY
FIX4 = ("""    // 고칠 곳: 검증 실패를 받을 메서드인데, 받을 예외와 상태 코드를 적지 않았어요.
    ErrorBody invalid(""", """    // @Valid 검사에 실패하면 MethodArgumentNotValidException이 나요. 그 예외를 여기서 받아요.
    // 상태 코드를 적지 않으면 200이 나가요. 검증 실패는 400 Bad Request로 정해요.
    @ExceptionHandler(MethodArgumentNotValidException.class)
    @ResponseStatus(HttpStatus.BAD_REQUEST)
    ErrorBody invalid(""")
S4_SOLUTION = S4_START.replace(*FIX4)

# ---------------------------------------------------------------- 5. 필드 메시지
INVALID_HANDLER = """    // @Valid 검사에 실패하면 MethodArgumentNotValidException이 나요. 그 예외를 400과 ErrorBody로 바꿔요.
    @ExceptionHandler(MethodArgumentNotValidException.class)
    @ResponseStatus(HttpStatus.BAD_REQUEST)
    ErrorBody invalid(MethodArgumentNotValidException e) {
"""
S5_START = IMPORTS4 + REQUEST_BOTH + RESPONSE + ERRORS_TYPES + CONTROLLER4 + NOT_FOUND_HANDLER + '\n' + INVALID_HANDLER + """        // 고칠 곳: 어떤 필드가 왜 잘못됐는지 알려 주지 않아요.
        return new ErrorBody("INVALID", "입력이 잘못됐어요");
    }
}
""" + MAIN + CHECK_ANY
FIX5 = ("""        // 고칠 곳: 어떤 필드가 왜 잘못됐는지 알려 주지 않아요.
        return new ErrorBody("INVALID", "입력이 잘못됐어요");""", """        // 검증에 실패한 필드 하나를 꺼내요. 필드 이름과 제약에 적은 message가 들어 있어요.
        FieldError error = e.getBindingResult().getFieldError();
        return new ErrorBody("INVALID", error.getField() + ": " + error.getDefaultMessage());""")
S5_SOLUTION = S5_START.replace(*FIX5)

# ---------------------------------------------------------------- 6. 필터와 chain.doFilter
FIELD_HANDLER = INVALID_HANDLER + """        // 검증에 실패한 필드 하나의 이름과 제약에 적은 message를 본문에 담아요.
        FieldError error = e.getBindingResult().getFieldError();
        return new ErrorBody("INVALID", error.getField() + ": " + error.getDefaultMessage());
    }
}
"""
CONTROLLER6 = """
// 메모를 만들고(POST) 번호로 찾는(GET) 컨트롤러예요. 불릴 때마다 한 줄 출력해요.
@RestController
class MemoController {
    // 1번 장보기, 2번 운동이 들어 있어요. 새 메모는 3번부터 번호를 붙여요.
    private final Map<Integer, String> memos = new HashMap<>(Map.of(1, "장보기", 2, "운동"));
    private int nextId = 3;

    @PostMapping("/memos")
    MemoResponse add(@Valid @RequestBody MemoRequest request) {
        System.out.println("컨트롤러: 저장 " + request.title());
        int id = nextId++;
        memos.put(id, request.title());
        return new MemoResponse(id, request.title());
    }

    @GetMapping("/memos/{id}")
    MemoResponse find(@PathVariable int id) {
        System.out.println("컨트롤러: 조회 " + id);
        String title = memos.get(id);
        if (title == null) throw new MemoNotFoundException(id);
        return new MemoResponse(id, title);
    }
"""
FILTER6 = """
// 모든 요청이 컨트롤러에 닿기 전에 먼저 지나가는 필터예요. 들어온 요청을 한 줄 출력해요.
@Component
class TraceFilter extends OncePerRequestFilter {
    @Override
    protected void doFilterInternal(HttpServletRequest request, HttpServletResponse response, FilterChain chain)
            throws ServletException, IOException {
        System.out.println("필터: " + request.getMethod() + " " + request.getRequestURI());
        // 고칠 곳: 요청을 다음 단계로 넘기지 않아요.
    }
}
"""
S6_START = IMPORTS6 + REQUEST_BOTH + RESPONSE + ERRORS_TYPES + FILTER6 + CONTROLLER6 + '}\n' + NOT_FOUND_HANDLER + '\n' + FIELD_HANDLER + MAIN + CHECK_ANY
FIX6 = ("""        // 고칠 곳: 요청을 다음 단계로 넘기지 않아요.
""", """        // 다음 필터나 컨트롤러로 요청을 넘겨요. 이 줄이 없으면 요청은 여기서 끝나요.
        chain.doFilter(request, response);
""")
S6_SOLUTION = S6_START.replace(*FIX6)

# ---------------------------------------------------------------- 7. 필터에서 막기
DELETE = """
    @DeleteMapping("/memos/{id}")
    void delete(@PathVariable int id) {
        System.out.println("컨트롤러: 삭제 " + id);
        memos.remove(id);
    }
"""
FILTER7 = """
// 모든 요청이 컨트롤러에 닿기 전에 먼저 지나가는 필터예요.
@Component
class TraceFilter extends OncePerRequestFilter {
    @Override
    protected void doFilterInternal(HttpServletRequest request, HttpServletResponse response, FilterChain chain)
            throws ServletException, IOException {
        System.out.println("필터: " + request.getMethod() + " " + request.getRequestURI());
        // 메모 삭제는 아직 열지 않았어요. DELETE 요청은 403 Forbidden과 ErrorBody 모양 본문으로 막아요.
        if (request.getMethod().equals("DELETE")) {
            response.setStatus(HttpServletResponse.SC_FORBIDDEN);
            response.setContentType("application/json");
            response.setCharacterEncoding("UTF-8");
            response.getWriter().write("{\\"code\\":\\"FORBIDDEN\\",\\"message\\":\\"메모 삭제는 아직 막아 두었어요\\"}");
            // 고칠 곳: 막는 응답을 써 놓고도 요청을 계속 넘겨요.
        }
        // 다음 필터나 컨트롤러로 요청을 넘겨요.
        chain.doFilter(request, response);
    }
}
"""
S7_START = IMPORTS6 + REQUEST_BOTH + RESPONSE + ERRORS_TYPES + FILTER7 + CONTROLLER6 + DELETE + '}\n' + NOT_FOUND_HANDLER + '\n' + FIELD_HANDLER + MAIN + CHECK_ANY
FIX7 = ("""            // 고칠 곳: 막는 응답을 써 놓고도 요청을 계속 넘겨요.
""", """            // 막았으면 여기서 돌아가요. chain.doFilter를 부르지 않으니 컨트롤러에 닿지 않아요.
            return;
""")
S7_SOLUTION = S7_START.replace(*FIX7)

# ---------------------------------------------------------------- 8. 도전
FILTER8 = FILTER7.replace("""            // 고칠 곳: 막는 응답을 써 놓고도 요청을 계속 넘겨요.
""", """            // 막았으면 여기서 돌아가요. 컨트롤러에 닿지 않아요.
            return;
""").replace("""        // 다음 필터나 컨트롤러로 요청을 넘겨요.
        chain.doFilter(request, response);
""", """        // 고칠 곳이 두 군데 있어요. 실행해서 출력부터 확인하세요.
""")
S8_START = (IMPORTS6 + REQUEST_BOTH + RESPONSE + ERRORS_TYPES + FILTER8 + CONTROLLER6 + DELETE + '}\n' + NOT_FOUND_HANDLER + '\n'
            + FIELD_HANDLER.replace('    @ResponseStatus(HttpStatus.BAD_REQUEST)\n    ErrorBody invalid(', '    ErrorBody invalid(')
            + MAIN + CHECK_ANY)
FIX8A = ("""        // 고칠 곳이 두 군데 있어요. 실행해서 출력부터 확인하세요.
""", """        // 다음 필터나 컨트롤러로 요청을 넘겨요.
        chain.doFilter(request, response);
""")
FIX8B = ("""    @ExceptionHandler(MethodArgumentNotValidException.class)
    ErrorBody invalid(""", """    @ExceptionHandler(MethodArgumentNotValidException.class)
    @ResponseStatus(HttpStatus.BAD_REQUEST)
    ErrorBody invalid(""")
S8_SOLUTION = S8_START.replace(*FIX8A).replace(*FIX8B)

C1 = '조심하세요. 글자를 잘라 제목을 꺼내기 쉬워요. 공백 하나만 달라도 제목이 깨져요.'
C2 = '조심하세요. 직접 검사만 지우고 Valid를 빼먹으면 빈 제목이 200으로 저장돼요.'
C3 = '조심하세요. 숫자용 Max를 쓰기 쉬워요. 글자에 붙이면 짧은 제목까지 400이 돼요.'
C4 = '조심하세요. ExceptionHandler만 붙이면 오류 본문인데 상태 코드는 200이에요.'
C5 = '조심하세요. 메시지를 글자로 적어 두면 긴 제목에도 입력하라는 말이 나가요.'
C6 = '조심하세요. 필터를 끄려고 Component를 지우면 요청은 가도 흐름은 안 보여요.'
C7 = '조심하세요. return을 if 맨 앞에 두면 403을 쓰기 전에 나가요. 결과는 빈 200이에요.'
C8 = '조심하세요. chain.doFilter만 고치기 쉬워요. 그러면 빈 제목이 200으로 나가요.'

LONG = '주말 아침에 장보기 하고 공원 산책하기'   # 21자
EXACT = '일요일에 동생과 공원 산책하고 장보기'   # 20자


def post(title):
    return 'POST /memos {"title":"' + title + '"}'


def made(i, title):
    return f'200 application/json {{"id":{i},"title":"{title}"}}'


def err(status, code, message):
    return f'{status} application/json {{"code":"{code}","message":"{message}"}}'


BAD400 = default_error(400, 'Bad Request', '/memos')
NOT_FOUND9 = err(404, 'NOT_FOUND', '9번 메모가 없어요')
BLANK = err(400, 'INVALID', 'title: 제목을 입력하세요')
TOO_LONG = err(400, 'INVALID', 'title: 제목은 20자까지예요')
FORBIDDEN = '403 application/json;charset=UTF-8 {"code":"FORBIDDEN","message":"메모 삭제는 아직 막아 두었어요"}'

LESSON = java_lesson(
    key='spring-rest-validation', folder='spring_rest_validation', pilot='검', revision=1,
    category='spring', category_title='Spring', track=None,
    category_evidence='스프링 부트 웹 앱에서 요청 본문 검증, 오류 응답, 필터를 다루는 Spring 수업이에요. Spring DI·Spring Boot 첫 수업과 같은 분류에 들어가요.',
    track_evidence='트랙 없음: 새 수업의 트랙(필수·고급)은 사용자 승인 없이 정하지 않아요.',
    added_on=ADDED_ON, approval=APPROVAL,
    origin='이슈 #24(#10 분할, 2026-12-06 오너 위임 결정) 수업 B로 새로 만든 Spring Boot 입력 검증·오류 응답 선택 수업. 후보 키 http-filter-flow의 필터 내용은 이 수업의 마지막 단원에 넣었어요. 옛 초안은 원본이 없어 쓰지 않았어요.',
    decided_by='오너 위임: 2026-12-06 #10 분할 계획 결정(자리와 분류는 작성자 판단)',
    after='spring-boot-first',
    sequence_rationale=('spring_web_rationale',
                        'Spring Boot 웹 두 수업(spring-boot-first → spring-rest-validation)은 웹서버 세 수업(web-name-routing) 뒤, SQL 앞에 둔다. '
                        '선수는 Spring DI(spring-di), HTTP 요청과 응답(network-http), 주소와 포트(network-endpoints)다. spring-boot-web 묶음만 쓰고 DB는 쓰지 않는다. '
                        '후속 JPA·Spring Security 수업의 선수다(2026-12-07 #24). 기존 수업의 상대 순서와 선수 관계는 유지한다.'),
    title='입력 검증과 오류 응답 · 잘못된 요청을 일관되게 거절해요',
    audience='스프링 부트 컨트롤러로 GET 요청에 JSON과 404를 돌려 본 자바 학습자',
    prerequisites=['@RestController·@GetMapping·@PathVariable로 요청을 받고, ResponseEntity로 404를 정해 봤어요(Spring Boot · 요청 하나에 응답 하나).',
                   'HTTP 상태 코드 400·403·404·500과 요청 본문을 읽을 수 있어요(HTTP 요청과 응답).'],
    objectives=['JSON 요청 본문을 레코드(DTO)로 받고, @Valid와 제약으로 잘못된 입력을 500이 아닌 400으로 거절해요.',
                '@RestControllerAdvice로 404와 400의 오류 본문을 같은 모양으로 맞추고, 어긴 필드와 이유를 알려 줘요.',
                '필터가 컨트롤러보다 먼저 모든 요청을 받는 것을 출력으로 보고, 요청을 넘기거나 막아요.'],
    scope=['@RequestBody와 레코드 DTO, @Valid와 @NotBlank·@Size, MethodArgumentNotValidException과 400, '
           '@RestControllerAdvice·@ExceptionHandler·@ResponseStatus로 오류 본문 통일, FieldError의 필드 이름과 메시지, '
           'OncePerRequestFilter와 chain.doFilter, 필터에서 403으로 막기'],
    out_of_scope=['DB·JPA 저장', 'Spring Security(다음 Security 수업에서 필터 체인으로 이어서 다뤄요)', 'ProblemDetail 표준 오류 형식',
                  '필터 순서 지정과 여러 필터', '검증 그룹·사용자 정의 제약'],
    sources=[
        ('https://docs.spring.io/spring-framework/reference/web/webmvc/mvc-controller/ann-methods/requestbody.html',
         '@RequestBody는 요청 본문을 HttpMessageConverter로 읽어 객체로 바꾸고, @Valid를 붙이면 검증해요. 검증 실패는 MethodArgumentNotValidException이고 400이에요.',
         '공식 참조 문서예요. 글자로 받은 본문과 레코드로 받은 본문, 직접 던진 예외의 500과 @Valid의 400을 spring-boot-web 4.2.0 실행으로 비교해요.'),
        ('https://jakarta.ee/specifications/bean-validation/3.1/apidocs/jakarta/validation/constraints/size',
         '@Size는 문자열 길이가 min과 max 사이인지 검사해요.',
         '공식 API 문서예요. 20자 제목은 통과하고 21자 제목은 400인 것을 실행으로 확인해요.'),
        ('https://docs.spring.io/spring-framework/reference/web/webmvc/mvc-controller/ann-exceptionhandler.html',
         '@ExceptionHandler 메서드는 컨트롤러에서 나온 예외를 받아 응답을 만들고, @ControllerAdvice로 여러 컨트롤러에 함께 적용해요.',
         '공식 참조 문서예요. @ResponseStatus 없이 200으로 나가는 오류 본문과 400·404가 같은 모양이 되는 것을 실행으로 확인해요.'),
        ('https://docs.spring.io/spring-framework/reference/web/webmvc/filters.html',
         '서블릿 필터는 DispatcherServlet 앞에서 요청을 받아요. OncePerRequestFilter는 요청마다 한 번 실행돼요.',
         '공식 참조 문서예요. chain.doFilter를 부르지 않으면 컨트롤러에 닿지 않고, 막은 뒤 return하지 않으면 컨트롤러까지 가는 것을 출력 줄로 확인해요.'),
    ],
    description='메모를 만드는 POST 요청의 JSON 본문을 객체로 받고 검증해요. 잘못된 요청은 같은 모양의 오류 본문과 알맞은 상태 코드로 거절하고, 필터로 요청이 지나가는 길을 봐요.',
    brief=('요청 본문 DTO, @Valid와 400, @RestControllerAdvice로 오류 본문 통일, 필드 메시지, 필터와 chain.doFilter를 다뤄요.',
           '빈 제목이나 너무 긴 제목은 400과 {"code":…,"message":…} 본문으로 거절하고, 필터가 모든 요청을 먼저 보게 해요.',
           ['요청 본문은 레코드로 받아 @Valid로 검사해요.', '오류도 상태 코드와 같은 모양의 본문으로 알려요.', '필터는 요청을 넘기거나 막아요.'],
           '모든 스텝을 spring-boot-web 4.2.0 묶음으로 실행해요. 같은 프로그램 안의 검사 코드가 127.0.0.1의 자동 배정 포트로 GET·POST·DELETE 요청을 보내요. DB는 쓰지 않아요.',
           '빈 제목을 받은 서버가 500으로 답하면 무엇이 곤란할까요?'),
    representative=dict(slug='rest-errors-challenge', expected_action='필터가 요청을 컨트롤러로 넘기게 하고, 검증 실패 처리기에 400 상태 코드를 정해요.',
                        acceptance='정상 요청은 200과 메모 JSON, 빈 제목·긴 제목은 400 INVALID, 없는 번호는 404 NOT_FOUND, DELETE는 403이고 필터 줄이 모든 요청 앞에 나와야 해요.',
                        reset='준비 코드와 입력으로 돌아가요.', narration='모든 요청이 200 빈 본문인 것을 보고 필터를 고친 뒤, 200으로 나가는 검증 오류를 400으로 고쳐요.'),
    chapters=[
        dict(title='잘못된 입력을 거절해요', objectives=['JSON 요청 본문을 객체로 받고, 제약을 어긴 요청을 서버 오류(500)가 아닌 요청 오류(400)로 거절해요.'],
             units=[
                 dict(title='요청 본문을 객체로 받기',
                      objectives=['@RequestBody의 매개변수 타입을 레코드로 정하면 JSON이 객체로 바뀐다는 것을 확인해요.'],
                      premise='메모 앱 화면은 POST /memos에 {"title":"요가"} 같은 JSON 본문을 보내 새 메모를 만들어요. 서버는 3번부터 번호를 붙여 메모 JSON으로 답해요. 입력 한 줄이 요청 하나예요.',
                      steps=[
                          web(slug='request-body-dto', title='JSON 본문을 MemoRequest로 받으세요',
                              objectives=['요청 본문을 글자 대신 레코드(DTO)로 받으면 스프링이 JSON의 값을 꺼내 준다는 것을 확인해요.'],
                              intro=['POST /memos로 요가 메모를 만들었어요. 그런데 응답의 title에 JSON 글자 전체가 들어갔어요.'],
                              know='@RequestBody는 요청 본문을 매개변수로 받아요. 타입이 String이면 본문 글자 그대로예요. 레코드면 스프링이 JSON을 읽어 같은 이름의 구성요소에 값을 넣어요. 이렇게 요청·응답 모양을 담는 객체를 DTO라고 해요.',
                              todo=[TODO_RUN_BEFORE + ' 응답의 title 값을 확인하세요.',
                                    '매개변수를 `@RequestBody MemoRequest request`로 바꾸세요.',
                                    '`new MemoResponse(nextId++, request.title())`를 돌려주세요.',
                                    TODO_RUN_AFTER, TODO_SUBMIT],
                              starter=S1_START, solution=S1_SOLUTION,
                              tests=[(post('요가'), made(3, '요가')),
                                     ('POST /memos { "title": "산책" }\n' + post('독서'), made(3, '산책') + '\n' + made(4, '독서')),
                                     ('POST /memos {"title":"운동","done":false}', made(3, '운동'))],
                              success='응답의 title이 요청 JSON의 title 값과 같아요.',
                              complexity=dict(prior='GET 요청에 record를 JSON으로 응답해 봤어요. HTTP 요청 본문을 읽어 봤어요.', new='@RequestBody와 레코드 DTO',
                                              changed='본문 매개변수 타입을 String에서 MemoRequest로', evidence='응답 title 값', lines=2),
                              narration=[
                                  ('say', 'POST로 보낸 JSON 본문을 객체로 받는 문제예요.', 'text:JSON 본문을 MemoRequest로 받으세요'),
                                  ('run',),
                                  ('say', '200은 왔는데 title에 JSON 글자가 통째로 들어갔어요.', 'output'),
                                  ('say', '본문을 String으로 받아서 그래요. 글자 그대로예요.', 'code:@RequestBody String body'),
                                  ('patch', *FIX1, '본문을 MemoRequest 레코드로 받고 title을 꺼내요.'),
                                  ('run',),
                                  ('say', '이제 title이 요가예요. 번호는 3번이고요.', 'output'),
                                  ('say', 'JSON의 title 키가 레코드의 title에 들어갔어요.', 'text:같은 이름의 구성요소에 값을 넣어요.'),
                                  ('say', C1, 'code:nextId++, request.title()'),
                                  ('submit',)],
                              review={C1: '본문을 String으로 받은 채 substring으로 잘라 내는 실수예요. 기록된 오답이 공백이 든 { "title": "산책" } 입력에서 제목이 깨져 거절되는 것을 실행으로 확인해요.'},
                              accepts=[([('MemoResponse add(@RequestBody MemoRequest request) {', 'MemoResponse add(@RequestBody MemoRequest memo) {'),
                                         ('        return new MemoResponse(nextId++, request.title());', '        return new MemoResponse(nextId++, memo.title());')],
                                        '매개변수 이름은 무엇이든 같은 객체를 받아요.')],
                              rejects=[([('MemoResponse add(@RequestBody MemoRequest request) {', 'MemoResponse add(@RequestBody String body) {'),
                                         ('        return new MemoResponse(nextId++, request.title());', '        return new MemoResponse(nextId++, body.substring(10, body.length() - 2));')],
                                        '글자를 잘라 꺼내면 공백이나 다른 키가 있는 JSON에서 제목이 깨져요.')]),
                      ]),
                 dict(title='검증으로 400 돌려주기',
                      objectives=['직접 던진 예외는 500이 되고, @Valid와 제약은 같은 거절을 400으로 만든다는 것을 비교해요.',
                                  '필드에 제약을 더하면 @Valid가 모두 검사한다는 것을 확인해요.'],
                      premise='제목이 비었거나 너무 긴 메모는 만들지 않아요. 이건 서버가 고장 난 게 아니라 요청이 잘못된 경우예요.',
                      steps=[
                          web(slug='valid-400', title='빈 제목을 500이 아닌 400으로 거절하세요',
                              objectives=['직접 던진 예외가 500이 되는 것을 보고, @Valid로 레코드의 제약을 검사해 400으로 거절해요.'],
                              intro=['MemoRequest의 title에는 @NotBlank 제약이 적혀 있어요. 그런데 컨트롤러가 빈 제목을 직접 검사해 예외를 던지고, 응답은 500이에요.'],
                              know='500 Internal Server Error는 서버 쪽 잘못이에요. 빈 제목은 보낸 쪽 잘못이니 400 Bad Request가 맞아요. 매개변수에 @Valid를 붙이면 메서드가 불리기 전에 제약을 검사하고, 어기면 400으로 거절해요.',
                              todo=[TODO_RUN_BEFORE + ' 빈 제목 요청의 상태 코드를 확인하세요.',
                                    '매개변수 앞에 `@Valid`를 붙이세요.',
                                    '빈 제목을 직접 검사하는 `if` 줄을 지우세요.',
                                    TODO_RUN_AFTER, TODO_SUBMIT],
                              starter=S2_START, solution=S2_SOLUTION,
                              tests=[(post('요가') + '\n' + post(' '), made(3, '요가') + '\n' + BAD400),
                                     ('POST /memos {}', BAD400),
                                     (post('') + '\n' + post('독서'), BAD400 + '\n' + made(3, '독서'))],
                              success='제목이 있으면 200, 비었거나 없으면 400이에요.',
                              complexity=dict(prior='레코드로 JSON 본문을 받아 봤어요. 상태 코드 400과 500의 뜻을 알아요.', new='@Valid와 Bean Validation 제약',
                                              changed='직접 검사·예외를 @Valid로', evidence='빈 제목 요청의 500과 400', lines=2),
                              narration=[
                                  ('say', '빈 제목을 서버 오류가 아닌 요청 오류로 거절하는 문제예요.', 'text:빈 제목을 500이 아닌 400으로 거절하세요'),
                                  ('run',),
                                  ('say', '요가는 200이에요. 공백 제목은 500 Internal Server Error고요.', 'output'),
                                  ('say', '직접 던진 IllegalArgumentException은 서버 오류로 나가요.', 'code:throw new IllegalArgumentException'),
                                  ('patch', *FIX2, 'Valid를 붙이고 직접 검사하던 줄을 지워요.'),
                                  ('run',),
                                  ('say', '이번엔 공백 제목이 400 Bad Request예요.', 'output'),
                                  ('say', '빈 제목은 보낸 쪽 잘못이니 400이 맞아요.', 'text:빈 제목은 보낸 쪽 잘못이니 400 Bad Request가 맞아요.'),
                                  ('say', C2, 'code:@Valid @RequestBody'),
                                  ('submit',)],
                              review={C2: '이슈의 오개념(레코드에 제약만 적으면 저절로 검사된다)이에요. 기록된 오답(if만 지우고 @Valid 없음)이 공백 제목을 200으로 저장해 거절되는 것을 실행으로 확인해요.'},
                              accepts=[([('    MemoResponse add(@Valid @RequestBody MemoRequest request) {\n',
                                          '    MemoResponse add(@Valid @RequestBody MemoRequest request) {\n        if (request.title().isBlank()) throw new IllegalArgumentException("제목이 비었어요");\n')],
                                        '@Valid가 먼저 거절하므로 남은 직접 검사 줄은 불리지 않아요.')],
                              rejects=[([('@Valid @RequestBody', '@RequestBody')],
                                        '제약은 적혀 있어도 @Valid가 없으면 검사하지 않아서 빈 제목이 200으로 저장돼요.')]),
                          web(slug='size-constraint', title='20자가 넘는 제목도 400으로 거절하세요',
                              objectives=['필드에 @Size 제약을 더하면 @Valid가 그 제약도 함께 검사한다는 것을 확인해요.'],
                              intro=['메모 화면은 제목을 20자까지만 보여 줘요. 그런데 21자 제목도 200으로 저장돼요.'],
                              know='제약은 필드 하나에 여러 개 붙일 수 있고, @Valid가 모두 검사해요. @Size(max = 20)은 글자 수가 20을 넘으면 어긴 것으로 봐요. 20자는 통과예요.',
                              todo=[TODO_RUN_BEFORE + ' 21자 제목의 상태 코드를 확인하세요.',
                                    '`title`에 `' + SIZE + '`를 더하세요.',
                                    TODO_RUN_AFTER, TODO_SUBMIT],
                              starter=S3_START, solution=S3_SOLUTION,
                              tests=[(post('요가') + '\n' + post(LONG), made(3, '요가') + '\n' + BAD400),
                                     (post(EXACT), made(3, EXACT)),
                                     (post(LONG) + '\n' + post(' '), BAD400 + '\n' + BAD400)],
                              success='20자까지는 200, 21자부터는 400이에요.',
                              complexity=dict(prior='@Valid와 @NotBlank로 빈 제목을 400으로 거절해 봤어요.', new='@Size 길이 제약',
                                              changed='title에 길이 제약 한 줄 추가', evidence='21자 제목의 200과 400', lines=1),
                              narration=[
                                  ('say', '20자가 넘는 제목도 거절하는 문제예요.', 'text:20자가 넘는 제목도 400으로 거절하세요'),
                                  ('run',),
                                  ('say', '21자 제목이 200으로 저장됐어요.', 'output'),
                                  ('say', 'title에는 비었는지 보는 제약 하나뿐이에요.', 'code:@NotBlank(message = "제목을 입력하세요") String title'),
                                  ('patch', *FIX3, '길이 제약 Size를 더해요.'),
                                  ('run',),
                                  ('say', '요가는 200이고, 21자 제목은 400이에요.', 'output'),
                                  ('say', '제약을 더하면 Valid가 함께 검사해요.', 'text:제약은 필드 하나에 여러 개 붙일 수 있고, @Valid가 모두 검사해요.'),
                                  ('say', C3, 'code:@Size(max = 20, message'),
                                  ('submit',)],
                              review={C3: '이름이 비슷한 @Max를 고르는 실수예요. 기록된 오답(@Max(20))이 숫자가 아닌 짧은 제목 요가까지 400으로 거절해 틀리는 것을 실행으로 확인해요.'},
                              accepts=[([(SIZE, '@Size(min = 1, max = 20, message = "제목은 20자까지예요")')],
                                        '최소 1자를 함께 적어도 결과는 같아요.')],
                              rejects=[([(SIZE, '@jakarta.validation.constraints.Max(20)')],
                                        '@Max는 숫자 크기를 보는 제약이라 글자 제목은 짧아도 400이에요.')]),
                      ]),
             ]),
        dict(title='오류와 요청 흐름을 한곳에서 다뤄요',
             objectives=['여러 종류의 오류를 같은 모양의 본문과 알맞은 상태 코드로 알리고, 필터로 모든 요청이 지나가는 길을 봐요.'],
             units=[
                 dict(title='오류 본문 맞추기',
                      objectives=['@RestControllerAdvice의 @ExceptionHandler로 검증 실패도 404와 같은 오류 본문으로 바꾸고, 상태 코드를 함께 정해요.',
                                  '어긴 필드와 제약의 메시지를 오류 본문에 담아요.'],
                      premise='메모 앱 화면은 오류가 나면 본문의 code와 message를 읽어요. 없는 번호의 404는 이미 이 모양이에요. GET /memos/번호로 메모를 찾을 수도 있어요.',
                      steps=[
                          web(slug='error-body-400', title='검증 실패도 같은 오류 본문으로 응답하세요',
                              objectives=['@ExceptionHandler로 검증 예외를 받아 ErrorBody로 바꾸고, @ResponseStatus로 400을 정해요.'],
                              intro=['없는 번호는 404와 {"code":"NOT_FOUND",…}로 답해요. 그런데 빈 제목은 스프링 부트 기본 오류 본문이에요.',
                                     'ApiErrors에 invalid 메서드를 만들어 두었지만 아직 쓰이지 않아요.'],
                              know='@RestControllerAdvice 클래스의 @ExceptionHandler 메서드는 컨트롤러에서 나온 예외를 받아 응답 본문을 만들어요. 상태 코드는 @ResponseStatus로 정해요. 정하지 않으면 200이에요.',
                              todo=[TODO_RUN_BEFORE + ' 404와 400의 본문 모양을 비교하세요.',
                                    '`invalid` 메서드에 `@ExceptionHandler(MethodArgumentNotValidException.class)`를 붙이세요.',
                                    '같은 메서드에 `@ResponseStatus(HttpStatus.BAD_REQUEST)`를 붙이세요.',
                                    TODO_RUN_AFTER, TODO_SUBMIT],
                              starter=S4_START, solution=S4_SOLUTION,
                              tests=[('GET /memos/9\n' + post(' '), NOT_FOUND9 + '\n' + err(400, 'INVALID', '입력이 잘못됐어요')),
                                     (post('독서') + '\nGET /memos/3', made(3, '독서') + '\n' + made(3, '독서')),
                                     (post(LONG) + '\nGET /memos/1', err(400, 'INVALID', '입력이 잘못됐어요') + '\n' + made(1, '장보기'))],
                              success='404와 400 모두 {"code":…,"message":…} 본문이고, 상태 코드도 알맞아요.',
                              complexity=dict(prior='@Valid로 400을 만들어 봤어요. 예외를 던지고 받아 봤어요.', new='@RestControllerAdvice·@ExceptionHandler·@ResponseStatus',
                                              changed='invalid 메서드에 받을 예외와 상태 코드', evidence='400 본문 모양과 상태 코드', lines=2),
                              narration=[
                                  ('say', '검증 실패도 404와 같은 모양의 본문으로 답하는 문제예요.', 'text:검증 실패도 같은 오류 본문으로 응답하세요'),
                                  ('run',),
                                  ('say', '9번은 code와 message 본문이에요. 빈 제목은 timestamp가 든 기본 본문이고요.', 'output'),
                                  ('say', 'invalid 메서드는 있는데 어떤 예외를 받을지 적지 않았어요.', 'code:ErrorBody invalid('),
                                  ('patch', *FIX4, '받을 예외와 400 상태 코드를 적어요.'),
                                  ('run',),
                                  ('say', '이제 빈 제목도 400과 INVALID 본문이에요.', 'output'),
                                  ('say', '오류 두 종류가 같은 모양이라 화면은 한 방법으로 읽어요.', 'text:없는 번호는 404와'),
                                  ('say', C4, 'code:@ResponseStatus(HttpStatus.BAD_REQUEST)'),
                                  ('submit',)],
                              review={C4: '예외만 받고 상태 코드를 잊는 실수예요. 기록된 오답(@ExceptionHandler만)이 오류 본문을 200으로 보내 거절되는 것을 실행으로 확인해요.'},
                              accepts=[([('    @ResponseStatus(HttpStatus.BAD_REQUEST)\n    ErrorBody invalid(MethodArgumentNotValidException e) {\n        return new ErrorBody("INVALID", "입력이 잘못됐어요");',
                                          '    org.springframework.http.ResponseEntity<ErrorBody> invalid(MethodArgumentNotValidException e) {\n        return org.springframework.http.ResponseEntity.badRequest().body(new ErrorBody("INVALID", "입력이 잘못됐어요"));')],
                                        'ResponseEntity.badRequest()로 400을 정해도 같은 응답이에요.')],
                              rejects=[([('    @ResponseStatus(HttpStatus.BAD_REQUEST)\n    ErrorBody invalid(', '    ErrorBody invalid(')],
                                        '@ResponseStatus가 없으면 오류 본문인데 상태 코드는 200이에요.')]),
                          web(slug='field-message', title='어긴 필드와 이유를 오류 본문에 담으세요',
                              objectives=['검증 예외에서 FieldError를 꺼내 필드 이름과 제약에 적은 메시지를 오류 본문에 담아요.'],
                              intro=['검증 실패는 400과 INVALID로 답해요. 그런데 빈 제목도, 긴 제목도 message가 「입력이 잘못됐어요」뿐이에요.'],
                              know='MethodArgumentNotValidException의 getBindingResult()에는 어긴 필드가 들어 있어요. getFieldError()로 하나를 꺼내면 getField()가 필드 이름, getDefaultMessage()가 제약의 message예요.',
                              todo=[TODO_RUN_BEFORE + ' 빈 제목과 긴 제목의 message를 비교하세요.',
                                    '`e.getBindingResult().getFieldError()`로 `FieldError error`를 꺼내세요.',
                                    'message를 `error.getField() + ": " + error.getDefaultMessage()`로 바꾸세요.',
                                    TODO_RUN_AFTER, TODO_SUBMIT],
                              starter=S5_START, solution=S5_SOLUTION,
                              tests=[(post(' ') + '\n' + post(LONG), BLANK + '\n' + TOO_LONG),
                                     ('POST /memos {}', BLANK),
                                     (post(LONG) + '\n' + post('요가'), TOO_LONG + '\n' + made(3, '요가'))],
                              success='빈 제목은 「title: 제목을 입력하세요」, 긴 제목은 「title: 제목은 20자까지예요」예요.',
                              complexity=dict(prior='@ExceptionHandler로 검증 예외를 400 ErrorBody로 바꿔 봤어요. 제약에 message를 적어 봤어요.', new='FieldError의 필드 이름과 메시지',
                                              changed='고정 메시지를 어긴 필드의 메시지로', evidence='두 요청의 message', lines=2),
                              narration=[
                                  ('say', '무엇이 왜 잘못됐는지 오류 본문에 담는 문제예요.', 'text:어긴 필드와 이유를 오류 본문에 담으세요'),
                                  ('run',),
                                  ('say', '빈 제목도 긴 제목도 message가 같아요.', 'output'),
                                  ('say', '메시지를 글자로 정해 두었거든요.', 'code:"입력이 잘못됐어요"'),
                                  ('patch', *FIX5, '어긴 필드를 꺼내 이름과 메시지를 담아요.'),
                                  ('run',),
                                  ('say', '빈 제목은 제목을 입력하세요, 긴 제목은 20자까지라고 나와요.', 'output'),
                                  ('say', '제약에 적은 message가 그대로 본문에 왔어요.', 'text:getDefaultMessage()가 제약의 message예요.'),
                                  ('say', C5, 'code:error.getDefaultMessage()'),
                                  ('submit',)],
                              review={C5: '첫 테스트 입력만 보고 메시지를 글자로 맞추는 실수예요. 기록된 오답(「title: 제목을 입력하세요」 고정)이 21자 제목에서 틀려 거절되는 것을 실행으로 확인해요.'},
                              accepts=[([('        FieldError error = e.getBindingResult().getFieldError();', '        FieldError error = e.getFieldError();')],
                                        '예외에서 바로 getFieldError()를 불러도 같은 필드 오류예요.')],
                              rejects=[([('        return new ErrorBody("INVALID", error.getField() + ": " + error.getDefaultMessage());',
                                          '        return new ErrorBody("INVALID", "title: 제목을 입력하세요");')],
                                        '메시지를 글자로 정해 두면 긴 제목에도 입력하라는 말이 나가요.')]),
                      ]),
                 dict(title='필터로 요청 흐름 보기',
                      objectives=['필터가 컨트롤러보다 먼저 모든 요청을 받는 것을 출력 줄로 확인하고, chain.doFilter로 요청을 넘겨요.',
                                  '필터에서 응답을 정하고 넘기지 않으면 컨트롤러에 닿기 전에 막힌다는 것을 확인해요.'],
                      premise='TraceFilter는 요청마다 「필터:」 줄을, 컨트롤러는 불릴 때 「컨트롤러:」 줄을 출력해요. 두 줄 다 응답이 나가기 전에 찍혀서, 출력 순서가 요청이 지나간 순서예요.',
                      steps=[
                          web(slug='filter-chain', title='필터가 요청을 컨트롤러로 넘기게 하세요',
                              objectives=['필터가 chain.doFilter를 불러야 요청이 컨트롤러에 닿는다는 것을 확인하고, 검증에 걸린 요청도 필터는 지나간다는 것을 봐요.'],
                              intro=['TraceFilter를 더했더니 모든 요청이 200 빈 본문이에요. 컨트롤러 줄도 나오지 않아요.'],
                              know='필터는 DispatcherServlet과 컨트롤러보다 앞에서 요청을 받아요. chain.doFilter(request, response)를 불러야 다음 필터나 컨트롤러로 넘어가요. 부르지 않으면 요청은 필터에서 끝나요.',
                              todo=[TODO_RUN_BEFORE + ' 필터 줄과 컨트롤러 줄을 확인하세요.',
                                    '필터의 `고칠 곳` 자리에 `chain.doFilter(request, response);`를 쓰세요.',
                                    TODO_RUN_AFTER, TODO_SUBMIT],
                              starter=S6_START, solution=S6_SOLUTION,
                              tests=[(post('요가') + '\n' + post(' '),
                                      '필터: POST /memos\n컨트롤러: 저장 요가\n' + made(3, '요가') + '\n필터: POST /memos\n' + BLANK),
                                     ('GET /memos/1\nGET /memos/9',
                                      '필터: GET /memos/1\n컨트롤러: 조회 1\n' + made(1, '장보기') + '\n필터: GET /memos/9\n컨트롤러: 조회 9\n' + NOT_FOUND9)],
                              success='요청마다 필터 줄이 먼저 나오고, 검증을 통과한 요청만 컨트롤러 줄이 나와요.',
                              complexity=dict(prior='컨트롤러와 오류 처리기로 요청이 응답이 되는 것을 봤어요.', new='서블릿 필터와 chain.doFilter',
                                              changed='필터에 넘기는 줄 하나', evidence='필터·컨트롤러 줄의 순서와 응답', lines=1),
                              narration=[
                                  ('say', '필터를 지난 요청이 컨트롤러까지 가게 하는 문제예요.', 'text:필터가 요청을 컨트롤러로 넘기게 하세요'),
                                  ('run',),
                                  ('say', '필터 줄만 나오고 응답은 200 본문 없음이에요.', 'output'),
                                  ('say', '필터가 출력만 하고 요청을 넘기지 않아요.', 'code:// 고칠 곳: 요청을 다음 단계로 넘기지 않아요.'),
                                  ('patch', *FIX6, 'chain.doFilter로 다음 단계에 넘겨요.'),
                                  ('run',),
                                  ('say', '요가는 필터, 컨트롤러, 200 순서예요.', 'output'),
                                  ('say', '빈 제목은 필터 다음 바로 400이에요. 컨트롤러 줄이 없죠.', 'output'),
                                  ('say', '필터는 검증보다 앞이라 거절될 요청도 다 봐요.', 'text:필터는 DispatcherServlet과 컨트롤러보다 앞에서 요청을 받아요.'),
                                  ('say', C6, 'code:@Component'),
                                  ('submit',)],
                              review={C6: '「필터 때문에 안 되니 필터를 빼자」는 실수예요. 기록된 오답(@Component 제거)이 응답은 맞아도 필터 줄이 사라져 거절되는 것을 실행으로 확인해요.'},
                              accepts=[([('        chain.doFilter(request, response);\n', '        try {\n            chain.doFilter(request, response);\n        } finally {\n        }\n')],
                                        'try 안에서 넘겨도 같은 흐름이에요.')],
                              rejects=[([('@Component\nclass TraceFilter', 'class TraceFilter')],
                                        '필터를 등록하지 않으면 요청은 가지만 필터 줄이 없어요.')]),
                          web(slug='filter-block', title='필터에서 막은 요청은 컨트롤러에 닿지 않게 하세요',
                              objectives=['필터가 응답을 직접 정했으면 chain.doFilter를 부르지 않고 돌아가야 컨트롤러에 닿지 않는다는 것을 확인해요.'],
                              intro=['메모 삭제는 아직 열지 않아서 필터가 DELETE 요청에 403을 써요. 그런데 1번 메모가 지워졌어요.'],
                              know='필터는 요청을 넘기지 않고 응답을 직접 정해서 막을 수 있어요. 응답을 쓴 뒤 return으로 돌아가야 해요. 그대로 chain.doFilter까지 가면 컨트롤러가 실행돼요. 다음 Security 수업의 로그인 검사도 이렇게 필터에서 막아요.',
                              todo=[TODO_RUN_BEFORE + ' 삭제 뒤 1번 조회 결과를 확인하세요.',
                                    '필터의 `고칠 곳` 자리에 `return;`을 쓰세요.',
                                    TODO_RUN_AFTER, TODO_SUBMIT],
                              starter=S7_START, solution=S7_SOLUTION,
                              tests=[('DELETE /memos/1\nGET /memos/1',
                                      '필터: DELETE /memos/1\n' + FORBIDDEN + '\n필터: GET /memos/1\n컨트롤러: 조회 1\n' + made(1, '장보기')),
                                     ('DELETE /memos/2\nGET /memos/2',
                                      '필터: DELETE /memos/2\n' + FORBIDDEN + '\n필터: GET /memos/2\n컨트롤러: 조회 2\n' + made(2, '운동'))],
                              success='DELETE는 403이고 컨트롤러 줄이 없어요. 메모는 그대로 남아요.',
                              complexity=dict(prior='필터가 chain.doFilter로 요청을 넘기는 것을 봤어요.', new='필터에서 응답을 정하고 막기',
                                              changed='막은 뒤 return 한 줄', evidence='삭제 컨트롤러 줄과 뒤이은 조회 결과', lines=1),
                              narration=[
                                  ('say', '필터가 막은 요청이 컨트롤러까지 가지 않게 하는 문제예요.', 'text:필터에서 막은 요청은 컨트롤러에 닿지 않게 하세요'),
                                  ('run',),
                                  ('say', '응답은 403인데 컨트롤러가 삭제를 했어요. 1번 조회는 404고요.', 'output'),
                                  ('say', '403을 쓴 뒤에도 아래 chain.doFilter까지 내려가요.', 'code:chain.doFilter(request, response);'),
                                  ('patch', *FIX7, '막았으면 바로 돌아가요.'),
                                  ('run',),
                                  ('say', 'DELETE는 필터 줄과 403뿐이에요. 1번은 장보기로 남았어요.', 'output'),
                                  ('say', '막는 일도 컨트롤러 앞, 필터에서 끝냈어요.', 'text:필터는 요청을 넘기지 않고 응답을 직접 정해서 막을 수 있어요.'),
                                  ('say', C7, 'code:return;'),
                                  ('submit',)],
                              review={C7: 'return을 넣는 자리를 잘못 고르는 실수예요. 기록된 오답(if 맨 앞의 return)이 403을 쓰기 전에 돌아가 200 빈 본문이 되어 거절되는 것을 실행으로 확인해요.'},
                              accepts=[([('            return;\n        }\n        // 다음 필터나 컨트롤러로 요청을 넘겨요.\n        chain.doFilter(request, response);\n',
                                          '        } else {\n            // 막지 않은 요청만 다음 필터나 컨트롤러로 넘겨요.\n            chain.doFilter(request, response);\n        }\n')],
                                        'else로 나눠 막을 때는 넘기지 않아도 같은 흐름이에요.')],
                              rejects=[([('        if (request.getMethod().equals("DELETE")) {\n', '        if (request.getMethod().equals("DELETE")) {\n            return;\n'),
                                         ('            // 막았으면 여기서 돌아가요. chain.doFilter를 부르지 않으니 컨트롤러에 닿지 않아요.\n            return;\n', '')],
                                        '응답을 쓰기 전에 돌아가면 막긴 해도 200 빈 본문이에요.')]),
                          web(slug='rest-errors-challenge', title='모든 요청이 필터를 지나고 잘못된 요청은 400으로 거절되게 하세요',
                              objectives=['필터의 요청 넘기기와 검증 오류의 상태 코드를 함께 고쳐, 요청 흐름과 오류 응답을 모두 맞춰요.'],
                              intro=['메모 API를 다시 맞춰 보는 문제예요. 지금은 모든 요청이 200 빈 본문이에요.',
                                     '정상 요청은 200과 메모 JSON, 검증에 걸린 요청은 400과 INVALID 본문이어야 해요. 필터 줄은 모든 요청 앞에 나와야 하고요.'],
                              know='고칠 곳은 두 군데예요. 필터 단원과 오류 본문 단원에서 한 것을 함께 써요.',
                              todo=[TODO_RUN_BEFORE + ' 응답의 상태 코드와 본문을 확인하세요.',
                                    '필터의 `고칠 곳` 자리에 `chain.doFilter(request, response);`를 쓰세요.',
                                    '`invalid` 메서드에 `@ResponseStatus(HttpStatus.BAD_REQUEST)`를 붙이세요.',
                                    TODO_RUN_AFTER, TODO_SUBMIT],
                              starter=S8_START, solution=S8_SOLUTION,
                              tests=[(post('요가') + '\n' + post(' ') + '\nDELETE /memos/1',
                                      '필터: POST /memos\n컨트롤러: 저장 요가\n' + made(3, '요가') + '\n필터: POST /memos\n' + BLANK + '\n필터: DELETE /memos/1\n' + FORBIDDEN),
                                     ('GET /memos/9\n' + post(LONG),
                                      '필터: GET /memos/9\n컨트롤러: 조회 9\n' + NOT_FOUND9 + '\n필터: POST /memos\n' + TOO_LONG)],
                              success='필터 줄이 모든 요청 앞에 있고, 정상 200·검증 400·없는 번호 404·삭제 403이에요.',
                              complexity=dict(prior='chain.doFilter, @ExceptionHandler와 @ResponseStatus를 따로 해 봤어요.', new='필터와 오류 처리기를 한 앱에서 함께 맞추기',
                                              changed='필터의 넘기기와 검증 오류의 상태 코드', evidence='필터·컨트롤러 줄, 상태 코드', lines=2),
                              narration=[
                                  ('say', '요청 흐름과 오류 응답을 함께 맞추는 도전이에요.', 'text:모든 요청이 필터를 지나고 잘못된 요청은 400으로 거절되게 하세요'),
                                  ('run',),
                                  ('say', '필터 줄 다음이 모두 200 본문 없음이에요. DELETE만 403이고요.', 'output'),
                                  ('say', '필터가 막지 않는 요청도 넘기지 않아요.', 'code:// 고칠 곳이 두 군데 있어요. 실행해서 출력부터 확인하세요.'),
                                  ('patch', *FIX8A, '막지 않는 요청은 다음 단계로 넘겨요.'),
                                  ('run',),
                                  ('say', '요가는 200이에요. 그런데 빈 제목이 INVALID 본문에 200이에요.', 'output'),
                                  ('say', '검증 실패 처리기에 상태 코드가 없어요.', 'code:ErrorBody invalid('),
                                  ('patch', *FIX8B, '400 상태 코드를 정해요.'),
                                  ('run',),
                                  ('say', '이제 빈 제목은 400 INVALID, DELETE는 403이에요.', 'output'),
                                  ('say', '흐름과 상태 코드, 본문 모양까지 모두 맞았어요.', 'text:정상 요청은 200과 메모 JSON, 검증에 걸린 요청은 400과 INVALID 본문이어야 해요.'),
                                  ('say', C8, 'code:@ResponseStatus(HttpStatus.BAD_REQUEST)'),
                                  ('submit',)],
                              review={C8: '첫 번째 고장만 고치고 멈추는 실수예요. 기록된 오답(chain.doFilter만 추가)이 빈 제목에 오류 본문을 200으로 보내 거절되는 것을 실행으로 확인해요.'},
                              accepts=[([('    @ExceptionHandler(MethodArgumentNotValidException.class)\n    @ResponseStatus(HttpStatus.BAD_REQUEST)\n',
                                          '    @ResponseStatus(HttpStatus.BAD_REQUEST)\n    @ExceptionHandler(MethodArgumentNotValidException.class)\n')],
                                        '두 애너테이션의 순서는 바뀌어도 같아요.')],
                              rejects=[([('    @ExceptionHandler(MethodArgumentNotValidException.class)\n    @ResponseStatus(HttpStatus.BAD_REQUEST)\n',
                                          '    @ExceptionHandler(MethodArgumentNotValidException.class)\n')],
                                        '필터만 고치면 빈 제목이 오류 본문과 함께 200으로 나가요.'),
                                       ([('        // 다음 필터나 컨트롤러로 요청을 넘겨요.\n        chain.doFilter(request, response);\n    }\n}', '    }\n}')],
                                        '상태 코드만 고치면 모든 요청이 필터에서 끝나 200 빈 본문이에요.')]),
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
    openings=['이 수업에서는 잘못된 요청을 일관되게 거절하는 법을 배워요.',
              'JSON 본문을 객체로 받고, 제약을 어긴 요청을 400으로 거절해요. 그다음 오류 본문의 모양을 맞추고, 마지막엔 필터로 요청이 지나가는 길을 봐요.'],
    sequence_prerequisites=['spring-boot-first'],
    challenge_reason='필터의 요청 넘기기와 검증 오류의 상태 코드를 함께 고치는 마지막 문제를 spring-boot-web 실행의 실제 HTTP 응답과 필터·컨트롤러 출력 줄로 채점해요.')
