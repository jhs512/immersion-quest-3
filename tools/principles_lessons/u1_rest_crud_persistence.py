"""U1 REST와 저장(이슈 #25 수업 A): 메모리 목록 → H2 파일 저장 → 201·Location → 없는 글 404 → 수정의 영향 행 수 → 삭제 도전.

모든 스텝이 `spring-boot-web` + `h2` 묶음(`java_libraries`, 컴파일 실행)이에요. 준비 파일 app/Check.java가
앱을 켜고 입력 한 줄마다 실제 HTTP 요청을 보내 상태 코드·Location·Content-Type·본문을 한 줄로 출력해요.
입력의 「재시작」 줄에서는 앱을 껐다가 같은 실행 폴더에서 다시 켜요. 저장은 JDBC로 실행 폴더의 H2 파일
(./memo)에 해요.
"""
from common import TODO_RUN_BEFORE, TODO_RUN_AFTER, TODO_SUBMIT, java_lesson
from rest_common import CHECK_FILES, MAIN_A, error_body, rest

ADDED_ON = '2026-12-07'
APPROVAL = dict(
    status='approved', mode='delegated_scope', by='오너의 위임 결정(2026-12-06, 이슈 #10 분할 계획 6절)',
    evidence='2026-12-06 오너 결정: #10을 하위 이슈 #21~#34로 나누고 「사람 검토 없이 위임 진행. 검증은 실제 실행 근거로 보고」. '
             '#25 범위(메모리 목록 → JDBC(H2) 저장 → 생성 201·Location → 수정·삭제와 없는 대상 404, 옛 초안 원본이 없어 새로 작성)로 만든 수업이에요. '
             '이 PRD와 문제 내용을 사람이 개별 검토했다고 주장하지 않아요.')

IMPORTS = """package app;

import java.net.URI;
import java.sql.Connection;
import java.sql.DriverManager;
import java.sql.PreparedStatement;
import java.sql.ResultSet;
import java.sql.SQLException;
import java.sql.Statement;
import java.util.ArrayList;
import java.util.List;
import java.util.Optional;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.http.ResponseEntity;
import org.springframework.stereotype.Repository;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RestController;

// 저장된 메모 한 개예요. JSON으로는 {"id":1,"title":"요가"}가 돼요.
record Memo(long id, String title) {}

// 새 메모를 만들거나 고칠 때 요청 본문으로 받는 값이에요. {"title":"요가"}
record NewMemo(String title) {}
"""


def store_interface(*extra):
    lines = ['    // 저장하고, 새로 붙은 번호(id)와 함께 돌려줘요.',
             '    Memo save(String title) throws SQLException;',
             '    // 저장된 메모를 번호 순서로 모두 돌려줘요.',
             '    List<Memo> findAll() throws SQLException;']
    for item in extra:
        lines += item
    return ('\n// 메모를 보관하는 곳의 약속(인터페이스)이에요. 컨트롤러는 이 약속만 알고, 어디에 보관하는지는 몰라요.\n'
            'interface MemoStore {\n' + '\n'.join(lines) + '\n}\n')


FIND_SIG = ['    // 번호로 메모 하나를 찾아요. 없으면 빈 Optional이에요.', '    Optional<Memo> findById(long id) throws SQLException;']
UPDATE_SIG = ['    // 제목을 바꾸고, 바뀐 행 수를 돌려줘요. 그 번호의 행이 없으면 0이에요.', '    int update(long id, String title) throws SQLException;']
DELETE_SIG = ['    // 지우고, 지운 행 수를 돌려줘요. 그 번호의 행이 없으면 0이에요.', '    int delete(long id) throws SQLException;']

MEMORY_STORE = """
// 자바 메모리(리스트)에 보관해요. 앱을 끄면 리스트도 같이 사라져요.
@Repository
class MemoryMemoStore implements MemoStore {
    private final List<Memo> memos = new ArrayList<>();

    public Memo save(String title) {
        Memo memo = new Memo(memos.size() + 1, title);
        memos.add(memo);
        return memo;
    }

    public List<Memo> findAll() {
        return List.copyOf(memos);
    }
}
"""

JDBC_HEAD = """
// H2 파일 DB에 보관해요. 실행 폴더에 memo.mv.db 파일이 생기고, 앱을 다시 켜도 남아요.
class JdbcMemoStore implements MemoStore {
    // 실행 폴더의 memo 파일 DB에 접속하는 주소예요. jdbc:h2:mem:이 아니라 파일이에요.
    private static final String URL = "jdbc:h2:./memo";

    // 스프링이 이 객체를 만들 때 표가 없으면 만들어요. 이미 있으면 그대로 써요.
    JdbcMemoStore() throws SQLException {
        try (Connection c = DriverManager.getConnection(URL); Statement s = c.createStatement()) {
            s.execute("CREATE TABLE IF NOT EXISTS memo (id BIGINT AUTO_INCREMENT PRIMARY KEY, title VARCHAR(100) NOT NULL)");
        }
    }

    public Memo save(String title) throws SQLException {
        // 번호는 DB가 붙여요(AUTO_INCREMENT). 붙은 번호는 getGeneratedKeys로 읽어요.
        try (Connection c = DriverManager.getConnection(URL);
             PreparedStatement ps = c.prepareStatement("INSERT INTO memo (title) VALUES (?)", Statement.RETURN_GENERATED_KEYS)) {
            ps.setString(1, title);
            ps.executeUpdate();
            ResultSet keys = ps.getGeneratedKeys();
            keys.next();
            return new Memo(keys.getLong(1), title);
        }
    }

    public List<Memo> findAll() throws SQLException {
        try (Connection c = DriverManager.getConnection(URL);
             ResultSet rs = c.createStatement().executeQuery("SELECT id, title FROM memo ORDER BY id")) {
            List<Memo> memos = new ArrayList<>();
            while (rs.next()) memos.add(new Memo(rs.getLong("id"), rs.getString("title")));
            return memos;
        }
    }
"""
JDBC_FIND = """
    public Optional<Memo> findById(long id) throws SQLException {
        try (Connection c = DriverManager.getConnection(URL);
             PreparedStatement ps = c.prepareStatement("SELECT id, title FROM memo WHERE id = ?")) {
            ps.setLong(1, id);
            ResultSet rs = ps.executeQuery();
            // 행이 있으면 메모를 담고, 없으면 빈 Optional을 돌려줘요.
            return rs.next() ? Optional.of(new Memo(rs.getLong("id"), rs.getString("title"))) : Optional.empty();
        }
    }
"""
JDBC_UPDATE = """
    public int update(long id, String title) throws SQLException {
        try (Connection c = DriverManager.getConnection(URL);
             PreparedStatement ps = c.prepareStatement("UPDATE memo SET title = ? WHERE id = ?")) {
            ps.setString(1, title);
            ps.setLong(2, id);
            // executeUpdate는 바뀐 행 수를 돌려줘요. WHERE에 맞는 행이 없으면 0이에요.
            return ps.executeUpdate();
        }
    }
"""
JDBC_DELETE_BAD = """
    public int delete(long id) throws SQLException {
        try (Connection c = DriverManager.getConnection(URL);
             // 고칠 곳: 어느 행을 지울지 정하지 않았어요.
             PreparedStatement ps = c.prepareStatement("DELETE FROM memo")) {
            // executeUpdate는 지운 행 수를 돌려줘요.
            return ps.executeUpdate();
        }
    }
"""

CONTROLLER_HEAD = """
// 메모 API예요. 주소 /memos 아래의 요청을 받아요.
@RestController
class MemoController {
    private final MemoStore store;

    // 스프링이 등록된 저장소(MemoStore 빈)를 넣어 줘요. 어느 클래스인지는 컨트롤러가 몰라요.
    MemoController(MemoStore store) {
        this.store = store;
    }
"""
CREATE_200 = """
    // POST /memos: 본문의 제목으로 새 메모를 만들어요.
    @PostMapping("/memos")
    Memo create(@RequestBody NewMemo request) throws SQLException {
        return store.save(request.title());
    }
"""
CREATE_201 = """
    // POST /memos: 새 메모를 만들고 201 Created와 새 메모의 주소(Location)로 응답해요.
    @PostMapping("/memos")
    ResponseEntity<Memo> create(@RequestBody NewMemo request) throws SQLException {
        Memo saved = store.save(request.title());
        return ResponseEntity.created(URI.create("/memos/" + saved.id())).body(saved);
    }
"""
LIST = """
    // GET /memos: 저장된 메모 목록이에요.
    @GetMapping("/memos")
    List<Memo> list() throws SQLException {
        return store.findAll();
    }
"""
FIND_OK = """
    // GET /memos/{id}: 있으면 200과 메모, 없으면 본문 없는 404예요.
    @GetMapping("/memos/{id}")
    ResponseEntity<Memo> find(@PathVariable long id) throws SQLException {
        return store.findById(id).map(ResponseEntity::ok).orElse(ResponseEntity.notFound().build());
    }
"""
UPDATE_OK = """
    // PUT /memos/{id}: 제목을 바꿔요. 바뀐 행이 없으면, 곧 그런 메모가 없으면 404예요.
    @PutMapping("/memos/{id}")
    ResponseEntity<Memo> update(@PathVariable long id, @RequestBody NewMemo request) throws SQLException {
        int changed = store.update(id, request.title());
        if (changed == 0) return ResponseEntity.notFound().build();
        return ResponseEntity.ok(new Memo(id, request.title()));
    }
"""
END = '}\n'

# ---------------------------------------------------------------- 1. 메모리 대신 파일 DB에 저장
S1_START = (IMPORTS + store_interface() + MEMORY_STORE + JDBC_HEAD.replace(
    '\n// H2 파일 DB에 보관해요.', '\n// 고칠 곳: 준비해 둔 JDBC 저장소예요. 아직 스프링에 등록하지 않았어요.\n// H2 파일 DB에 보관해요.') + END
            + CONTROLLER_HEAD + CREATE_200 + LIST + END + MAIN_A)
FIX1A = ("""// 자바 메모리(리스트)에 보관해요. 앱을 끄면 리스트도 같이 사라져요.
@Repository
class MemoryMemoStore""", """// 자바 메모리(리스트)에 보관해요. 앱을 끄면 리스트도 같이 사라져요.
// 이제 쓰지 않으니 스프링에 등록하지 않아요.
class MemoryMemoStore""")
FIX1B = ("""// 고칠 곳: 준비해 둔 JDBC 저장소예요. 아직 스프링에 등록하지 않았어요.
// H2 파일 DB에 보관해요. 실행 폴더에 memo.mv.db 파일이 생기고, 앱을 다시 켜도 남아요.
class JdbcMemoStore""", """// H2 파일 DB에 보관해요. 실행 폴더에 memo.mv.db 파일이 생기고, 앱을 다시 켜도 남아요.
// @Repository를 붙여 이 저장소를 스프링에 등록해요. 컨트롤러에는 이제 이 객체가 들어가요.
@Repository
class JdbcMemoStore""")
S1_SOLUTION = S1_START.replace(*FIX1A).replace(*FIX1B)

# ---------------------------------------------------------------- 2. 201 Created와 Location
S2_START = (IMPORTS + store_interface() + JDBC_HEAD.replace('class JdbcMemoStore', '@Repository\nclass JdbcMemoStore', 1) + END
            + CONTROLLER_HEAD + """
    // POST /memos: 본문의 제목으로 새 메모를 만들어요.
    // 고칠 곳: 무엇을 돌려줘도 상태 코드는 200이에요.
    @PostMapping("/memos")
    Memo create(@RequestBody NewMemo request) throws SQLException {
        Memo saved = store.save(request.title());
        return saved;
    }
""" + LIST + END + MAIN_A)
FIX2 = ("""    // 고칠 곳: 무엇을 돌려줘도 상태 코드는 200이에요.
    @PostMapping("/memos")
    Memo create(@RequestBody NewMemo request) throws SQLException {
        Memo saved = store.save(request.title());
        return saved;
    }""", """    // 새로 만들었으니 201 Created로 응답해요. Location 헤더에는 새 메모를 읽을 주소를 담아요.
    @PostMapping("/memos")
    ResponseEntity<Memo> create(@RequestBody NewMemo request) throws SQLException {
        Memo saved = store.save(request.title());
        // 주소의 번호는 DB가 붙인 saved.id()예요. 숫자를 직접 적지 않아요.
        return ResponseEntity.created(URI.create("/memos/" + saved.id())).body(saved);
    }""")
S2_SOLUTION = S2_START.replace(*FIX2)

# ---------------------------------------------------------------- 3. 없는 글은 404
JDBC_REPO = JDBC_HEAD.replace('class JdbcMemoStore', '@Repository\nclass JdbcMemoStore', 1)
S3_START = (IMPORTS + store_interface(FIND_SIG) + JDBC_REPO + JDBC_FIND + END
            + CONTROLLER_HEAD + CREATE_201 + LIST + """
    // GET /memos/{id}: 번호로 메모 하나를 읽어요.
    // 고칠 곳: 찾은 결과가 비어 있어도 그대로 꺼내요.
    @GetMapping("/memos/{id}")
    ResponseEntity<Memo> find(@PathVariable long id) throws SQLException {
        Optional<Memo> found = store.findById(id);
        return ResponseEntity.ok(found.get());
    }
""" + END + MAIN_A)
FIX3 = ("""    // 고칠 곳: 찾은 결과가 비어 있어도 그대로 꺼내요.
    @GetMapping("/memos/{id}")
    ResponseEntity<Memo> find(@PathVariable long id) throws SQLException {
        Optional<Memo> found = store.findById(id);
        return ResponseEntity.ok(found.get());
    }""", """    // DB에 그 번호의 행이 없으면 Optional이 비어 있어요. 그때는 본문 없는 404로 응답해요.
    @GetMapping("/memos/{id}")
    ResponseEntity<Memo> find(@PathVariable long id) throws SQLException {
        Optional<Memo> found = store.findById(id);
        if (found.isEmpty()) return ResponseEntity.notFound().build();
        return ResponseEntity.ok(found.get());
    }""")
S3_SOLUTION = S3_START.replace(*FIX3)

# ---------------------------------------------------------------- 4. 수정: 바뀐 행 수로 404
S4_START = (IMPORTS + store_interface(FIND_SIG, UPDATE_SIG) + JDBC_REPO + JDBC_FIND + JDBC_UPDATE + END
            + CONTROLLER_HEAD + CREATE_201 + LIST + FIND_OK + """
    // PUT /memos/{id}: 그 번호의 제목을 바꿔요.
    // 고칠 곳: 바뀐 행 수를 보지 않고 늘 200으로 응답해요.
    @PutMapping("/memos/{id}")
    ResponseEntity<Memo> update(@PathVariable long id, @RequestBody NewMemo request) throws SQLException {
        store.update(id, request.title());
        return ResponseEntity.ok(new Memo(id, request.title()));
    }
""" + END + MAIN_A)
FIX4 = ("""    // 고칠 곳: 바뀐 행 수를 보지 않고 늘 200으로 응답해요.
    @PutMapping("/memos/{id}")
    ResponseEntity<Memo> update(@PathVariable long id, @RequestBody NewMemo request) throws SQLException {
        store.update(id, request.title());""", """    // UPDATE가 바꾼 행 수를 받아요. 0이면 그 번호의 메모가 없다는 뜻이라 404로 응답해요.
    @PutMapping("/memos/{id}")
    ResponseEntity<Memo> update(@PathVariable long id, @RequestBody NewMemo request) throws SQLException {
        int changed = store.update(id, request.title());
        if (changed == 0) return ResponseEntity.notFound().build();""")
S4_SOLUTION = S4_START.replace(*FIX4)

# ---------------------------------------------------------------- 5. 도전: 삭제
S5_START = (IMPORTS + store_interface(FIND_SIG, UPDATE_SIG, DELETE_SIG) + JDBC_REPO + JDBC_FIND + JDBC_UPDATE + JDBC_DELETE_BAD + END
            + CONTROLLER_HEAD + CREATE_201 + LIST + FIND_OK + UPDATE_OK + """
    // DELETE /memos/{id}: 그 번호의 메모를 지우고, 본문 없는 204 No Content로 응답해요.
    // 고칠 곳: 지운 행 수를 보지 않아요.
    @DeleteMapping("/memos/{id}")
    ResponseEntity<Void> delete(@PathVariable long id) throws SQLException {
        store.delete(id);
        return ResponseEntity.noContent().build();
    }
""" + END + MAIN_A)
FIX5A = ("""             // 고칠 곳: 어느 행을 지울지 정하지 않았어요.
             PreparedStatement ps = c.prepareStatement("DELETE FROM memo")) {""", """             // WHERE로 그 번호의 행만 지워요. WHERE가 없으면 표의 모든 행이 지워져요.
             PreparedStatement ps = c.prepareStatement("DELETE FROM memo WHERE id = ?")) {
            ps.setLong(1, id);""")
FIX5B = ("""    // 고칠 곳: 지운 행 수를 보지 않아요.
    @DeleteMapping("/memos/{id}")
    ResponseEntity<Void> delete(@PathVariable long id) throws SQLException {
        store.delete(id);""", """    // 지운 행 수가 0이면 그 번호의 메모가 없었다는 뜻이라 404로 응답해요.
    @DeleteMapping("/memos/{id}")
    ResponseEntity<Void> delete(@PathVariable long id) throws SQLException {
        if (store.delete(id) == 0) return ResponseEntity.notFound().build();""")
S5_SOLUTION = S5_START.replace(*FIX5A).replace(*FIX5B)

C1 = '조심하세요. 두 저장소에 다 붙이면 앱이 아예 안 켜져요. 넣을 빈이 둘이거든요.'
C2 = '조심하세요. 201만 맞추고 Location을 빼기 쉬워요. 새 글의 주소를 알 수 없죠.'
C3 = '조심하세요. orElse(null)로 넘기면 200에 빈 본문이 가요. 없다는 뜻이 안 돼요.'
C4 = '조심하세요. 없다고 400을 보내기 쉬워요. 요청 모양은 맞으니 404예요.'
C5 = '조심하세요. 404만 고치면 하나를 지울 때 다른 글도 다 사라져요. WHERE가 없어서요.'

YOGA = '{"title":"요가"}'
GYM = '{"title":"운동"}'
P_YOGA = 'POST /memos ' + YOGA
P_GYM = 'POST /memos ' + GYM
RESTARTED = '-- 앱을 다시 켰어요 --'


def created(n, title, location=True):
    head = f'201 Location=/memos/{n}' if location else '201'
    return f'{head} application/json {{"id":{n},"title":"{title}"}}'


def ok_memo(n, title):
    return f'200 application/json {{"id":{n},"title":"{title}"}}'


def listing(*memos):
    return '200 application/json [' + ','.join(f'{{"id":{n},"title":"{t}"}}' for n, t in memos) + ']'


NOT_FOUND = '404 - (본문 없음)'
NO_CONTENT = '204 - (본문 없음)'

LESSON = java_lesson(
    key='rest-crud-persistence', folder='rest_crud_persistence', pilot='글', revision=1,
    category='spring', category_title='Spring', track=None,
    category_evidence='스프링 부트 메모 API를 DB에 저장하고 생성·수정·삭제의 상태 코드를 맞추는 웹 수업이에요. Spring Boot 웹 수업과 같은 Spring 분류에 들어가요.',
    track_evidence='트랙 없음: 새 수업의 트랙(필수·고급)은 사용자 승인 없이 정하지 않아요.',
    added_on=ADDED_ON, approval=APPROVAL,
    origin='이슈 #25(#10 분할, 2026-12-06 오너 위임 결정) 수업 A로 새로 만든 REST 저장 선택 수업. 옛 초안은 원본이 없어 쓰지 않았어요.',
    decided_by='오너 위임: 2026-12-06 #10 분할 계획 결정(자리와 분류는 작성자 판단)',
    after='sql-version-retry',
    sequence_rationale=('rest_rationale',
                        'REST 저장과 API 테스트 두 수업(rest-crud-persistence → rest-api-test)은 DB 마무리 수업(sql-version-retry) 뒤, JPA 수업 앞에 둔다. '
                        '선수는 입력 검증과 오류 응답(spring-rest-validation), JDBC(java-jdbc), H2 메모리와 파일(h2-memory-file), 작은 테스트(java-testing)다. '
                        'spring-boot-web과 h2 묶음만 쓰고, 저장은 JDBC로 직접 한다. JPA는 다음 수업들(#26)에서 다룬다(2026-12-07 #25). 기존 수업의 상대 순서와 선수 관계는 유지한다.'),
    title='REST와 저장 · 다시 켜도 남는 글',
    audience='스프링 부트 컨트롤러로 요청에 응답하고 입력을 검증해 봤고, JDBC로 H2에 SQL을 보내 본 자바 학습자. 웹 API의 데이터를 DB에 저장해 본 적은 없는 사람',
    prerequisites=['@RestController·@PathVariable·ResponseEntity로 상태 코드와 JSON 응답을 정해 봤어요(Spring Boot 웹 두 수업).',
                   'JDBC로 H2에 INSERT·SELECT를 보내고 executeUpdate의 결과를 읽어 봤어요(JDBC).',
                   'H2 메모리 DB와 파일 DB의 차이를 알아요(H2 메모리와 파일).'],
    objectives=['메모리 목록과 H2 파일 DB 저장소를 바꿔 끼우고, 앱을 다시 켜도 글이 남는지 실제 요청으로 확인해요.',
                '만들기는 201 Created와 새 글의 주소(Location)로 응답해요.',
                '읽기·수정·삭제에서 없는 글은 404로 응답하고, 그 판단을 조회 결과와 바뀐 행 수로 해요.'],
    scope=['MemoStore 인터페이스와 @Repository 저장소 바꿔 끼우기, JDBC로 H2 파일 DB(jdbc:h2:./memo)에 저장, 앱 재시작 뒤 목록, '
           'ResponseEntity.created와 Location, Optional로 없는 글 404, executeUpdate가 돌려준 행 수로 수정·삭제의 404, DELETE의 WHERE와 204 No Content'],
    out_of_scope=['테스트 코드로 동작 고정하기(다음 수업 rest-api-test)', 'JPA·Spring Data(#26의 JPA 수업)', '스프링 부트 DB 자동 설정·커넥션 풀',
                  '입력 검증(앞 수업)', '페이지 나누기·PATCH'],
    sources=[
        ('https://docs.spring.io/spring-framework/reference/web/webmvc/mvc-controller/ann-methods/responseentity.html',
         'ResponseEntity는 상태 코드·헤더·본문을 함께 정하는 반환 값이에요. created(URI)는 201과 Location 헤더를 함께 만들어요.',
         '공식 참조 문서예요. 200이던 만들기 응답이 201과 Location=/memos/번호로 바뀌는 것을 spring-boot-web 4.2.0 실행으로 확인해요.'),
        ('https://www.rfc-editor.org/rfc/rfc9110.html#name-201-created',
         'RFC 9110: 201 Created는 새 자원을 만들었다는 뜻이고, Location 헤더로 그 자원을 가리켜요. 204 No Content는 보낼 본문이 없다는 뜻이에요.',
         'HTTP 표준이에요. 수업의 상태 코드 기준(201·204·404)을 여기에 맞췄어요.'),
        ('https://docs.oracle.com/en/java/javase/25/docs/api/java.sql/java/sql/PreparedStatement.html#executeUpdate()',
         'executeUpdate는 INSERT·UPDATE·DELETE가 바꾼 행 수를 돌려줘요. 바뀐 행이 없으면 0이에요.',
         'JDK 25 공식 API 문서예요. 없는 번호의 UPDATE·DELETE가 0을 돌려줘 404로 바뀌는 것을 H2 2.4.240 실행으로 확인해요.'),
        ('https://h2database.com/html/features.html#embedded_databases',
         'jdbc:h2:./이름 주소는 현재 폴더의 파일 DB예요. 프로그램을 다시 켜도 파일의 데이터가 남아요.',
         'H2 공식 문서예요. 앱을 껐다 켠 뒤에도 목록이 남는 것을 같은 실행 폴더에서 확인해요.'),
    ],
    description='메모 API의 글을 자바 리스트 대신 H2 파일 DB에 저장해 앱을 다시 켜도 남게 해요. 만들기는 201과 Location, 없는 글의 읽기·수정·삭제는 404로 응답해요.',
    brief=('저장소 바꿔 끼우기, H2 파일 DB 저장, 201과 Location, 없는 글 404, 바뀐 행 수로 고르는 수정·삭제 응답을 다뤄요.',
           '메모 API가 하나만 지우고, 없는 글을 지우면 404로 응답하게 고쳐요.',
           ['앱을 다시 켜도 남으려면 디스크에 저장해요.', '만들면 201과 새 주소(Location)로 알려요.', '없는 글은 404예요. 판단은 DB가 돌려준 결과로 해요.'],
           '모든 스텝을 spring-boot-web 4.2.0과 H2 2.4.240 묶음으로 실행해요. 검사 코드가 127.0.0.1의 자동 배정 포트로 실제 요청을 보내고, 앱을 껐다 켜기도 해요.',
           '앱을 껐다 켰는데 글이 사라지면 무엇이 곤란할까요?'),
    representative=dict(slug='delete-where-404', expected_action='DELETE 문에 WHERE와 번호를 넣고, 지운 행이 없으면 404로 응답하게 고쳐요.',
                        acceptance='두 글 중 하나를 지우면 204이고 다른 글은 목록에 남아야 해요. 없는 번호를 지우면 404여야 해요.',
                        reset='준비 코드와 입력으로 돌아가요.', narration='하나를 지웠는데 목록이 비는 것을 보고 WHERE를 넣은 뒤, 없는 번호의 204를 404로 고쳐요.'),
    chapters=[
        dict(title='다시 켜도 남게 저장해요', objectives=['메모 API의 저장소를 H2 파일 DB로 바꾸고, 만들기 응답을 201과 Location으로 정해요.'],
             units=[
                 dict(title='저장소를 바꿔 끼우기',
                      objectives=['메모리 리스트에 저장한 글이 앱을 다시 켜면 사라지는 것을 보고, H2 파일 DB 저장소로 바꿔 끼워요.',
                                  '새 글을 만들면 201 Created와 새 글의 주소(Location)로 응답해요.'],
                      premise='메모 API는 POST /memos로 글을 만들고 GET /memos로 목록을 줘요. 준비 파일 Check.java가 앱을 켜고 입력의 요청을 실제로 보내요. 「재시작」 줄에서는 앱을 껐다 켜요.',
                      steps=[
                          rest(slug='memory-to-file', title='앱을 다시 켜도 글이 남게 저장소를 바꾸세요',
                               objectives=['자바 리스트에 둔 글은 앱을 끄면 사라지고, H2 파일 DB에 둔 글은 남는 것을 같은 요청으로 비교해요.'],
                               intro=['메모 API가 글을 자바 리스트에 저장해요. 앱을 다시 켜면 목록이 비어요.',
                                      'JDBC로 H2 파일 DB에 저장하는 JdbcMemoStore를 준비해 뒀어요. 아직 스프링에 등록하지 않았어요.'],
                               know='컨트롤러는 MemoStore 약속(인터페이스)만 알아요. 스프링은 @Repository가 붙은 클래스의 객체를 만들어 컨트롤러에 넣어요. 그래서 어느 클래스에 붙이느냐로 저장 위치가 바뀌어요. jdbc:h2:./memo는 실행 폴더의 파일 DB예요.',
                               todo=[TODO_RUN_BEFORE + ' 재시작 뒤의 목록을 확인하세요.',
                                     '`MemoryMemoStore` 위의 `@Repository`를 지우세요.',
                                     '`JdbcMemoStore` 위에 `@Repository`를 붙이세요.',
                                     TODO_RUN_AFTER, TODO_SUBMIT],
                               starter=S1_START, solution=S1_SOLUTION, files=CHECK_FILES,
                               tests=[(f'{P_YOGA}\nGET /memos\n재시작\nGET /memos',
                                       '\n'.join([ok_memo(1, '요가'), listing((1, '요가')), RESTARTED, listing((1, '요가'))])),
                                      (f'{P_YOGA}\n{P_GYM}\n재시작\nGET /memos',
                                       '\n'.join([ok_memo(1, '요가'), ok_memo(2, '운동'), RESTARTED,
                                                  listing((1, '요가'), (2, '운동'))])),
                                      (f'{P_YOGA}\n재시작\n{P_GYM}\nGET /memos',
                                       '\n'.join([ok_memo(1, '요가'), RESTARTED, ok_memo(2, '운동'),
                                                  listing((1, '요가'), (2, '운동'))]))],
                               success='재시작 뒤에도 목록에 요가가 남아 있어요.',
                               complexity=dict(prior='스프링 컨테이너가 등록된 빈을 생성자로 넣어 주는 것과, JDBC로 H2에 저장하는 것을 해 봤어요.',
                                               new='메모리 저장과 파일 DB 저장의 차이(앱 재시작)',
                                               changed='@Repository를 MemoryMemoStore에서 JdbcMemoStore로', evidence='재시작 뒤의 빈 목록 []과 남은 목록', lines=2),
                               narration=[
                                   ('say', '앱을 껐다 켜도 글이 남게 하는 문제예요.', 'text:앱을 다시 켜도 글이 남게 저장소를 바꾸세요'),
                                   ('run',),
                                   ('say', '요가를 만들고 목록에서 봤어요. 그런데 재시작 뒤 목록은 빈 대괄호예요.', 'output'),
                                   ('say', '글이 자바 리스트에 있었거든요. 앱을 끄면 리스트도 사라져요.', 'code:class MemoryMemoStore'),
                                   ('patch', *FIX1A, '메모리 저장소의 등록을 빼요.'),
                                   ('patch', *FIX1B, 'JDBC 저장소를 스프링에 등록해요.'),
                                   ('run',),
                                   ('say', '이번엔 재시작 뒤에도 요가가 목록에 있어요.', 'output'),
                                   ('say', '컨트롤러는 그대로예요. 들어가는 저장소만 바뀌었죠.', 'code:MemoController(MemoStore store)'),
                                   ('say', C1, 'code:@Repository#2'),
                                   ('submit',)],
                               review={C1: '「새 저장소도 등록하면 되겠지」로 두 클래스에 모두 @Repository를 붙이는 실수예요. 기록된 오답(둘 다 등록)이 빈 두 개 때문에 앱이 켜지지 않아 아무 응답도 출력하지 못하고 거절되는 것을 실행으로 확인해요.'},
                               accepts=[([('@Repository\nclass JdbcMemoStore', '@org.springframework.stereotype.Component\nclass JdbcMemoStore')],
                                         '@Component로 등록해도 스프링이 같은 저장소를 컨트롤러에 넣어요.')],
                               rejects=[([('// 이제 쓰지 않으니 스프링에 등록하지 않아요.\nclass MemoryMemoStore', '@Repository\nclass MemoryMemoStore')],
                                         '두 저장소를 모두 등록하면 MemoStore 빈이 둘이라 앱이 켜지지 않아요.'),
                                        ([('"jdbc:h2:./memo"', '"jdbc:h2:mem:memo"')],
                                         'H2 메모리 DB(jdbc:h2:mem:)는 마지막 연결이 닫히면 사라져요. 파일 DB여야 다시 켜도 남아요.')]),
                          rest(slug='created-location', title='새 글을 만들면 201과 Location으로 알리세요',
                               objectives=['만들기 요청에는 201 Created와, 새 글을 읽을 주소를 담은 Location 헤더로 응답해요.'],
                               intro=['이제 글은 H2 파일 DB에 남아요. 그런데 새 글을 만들어도 응답은 200이고, 새 글의 주소도 알려 주지 않아요.'],
                               know='HTTP에서 201 Created는 「새로 만들었어요」라는 뜻이에요. 새로 만든 것의 주소는 Location 헤더에 담아요. ResponseEntity.created(URI)는 201과 Location을 함께 만들어요. 번호는 DB가 붙인 값(saved.id())을 써요.',
                               todo=[TODO_RUN_BEFORE + ' 만들기 응답의 상태 코드와 헤더를 확인하세요.',
                                     '`create`가 `ResponseEntity<Memo>`를 돌려주게 바꾸세요.',
                                     '`ResponseEntity.created(URI.create("/memos/" + saved.id())).body(saved)`를 돌려주세요.',
                                     TODO_RUN_AFTER, TODO_SUBMIT],
                               starter=S2_START, solution=S2_SOLUTION, files=CHECK_FILES,
                               tests=[(f'{P_YOGA}\n{P_GYM}', created(1, '요가') + '\n' + created(2, '운동')),
                                      (f'{P_YOGA}\n재시작\n{P_GYM}\nGET /memos',
                                       '\n'.join([created(1, '요가'), RESTARTED, created(2, '운동'), listing((1, '요가'), (2, '운동'))])),
                                      (P_GYM, created(1, '운동'))],
                               success='만들기 응답이 201이고, Location이 /memos/1, /memos/2로 새 번호를 가리켜요.',
                               complexity=dict(prior='ResponseEntity로 200과 404를 골라 봤어요.', new='201 Created와 Location 헤더',
                                               changed='반환 값을 ResponseEntity.created(...)로', evidence='200 응답과 201 Location=/memos/번호 응답', lines=2),
                               narration=[
                                   ('say', '새 글을 만든 응답을 HTTP 약속에 맞추는 문제예요.', 'text:새 글을 만들면 201과 Location으로 알리세요'),
                                   ('run',),
                                   ('say', '두 글 모두 200이에요. 새 글을 어디서 읽는지도 안 알려 줘요.', 'output'),
                                   ('say', '메모 객체만 돌려주니 상태 코드는 기본값 200이에요.', 'code:Memo create(@RequestBody NewMemo request)'),
                                   ('patch', *FIX2, '201과 새 글의 주소를 함께 보내요.'),
                                   ('run',),
                                   ('say', '이제 201이고 Location은 /memos/1, /memos/2예요.', 'output'),
                                   ('say', '받는 쪽은 Location만 보고 새 글을 다시 읽을 수 있어요.', 'text:새로 만든 것의 주소는 Location 헤더에 담아요.'),
                                   ('say', C2, 'code:ResponseEntity.created'),
                                   ('submit',)],
                               review={C2: '「201로 바꾸면 끝」이라고 여기는 실수예요. 기록된 오답(ResponseEntity.status(201).body(saved))이 Location 없는 201로 출력돼 거절되는 것을 실행으로 확인해요.'},
                               accepts=[([('        return ResponseEntity.created(URI.create("/memos/" + saved.id())).body(saved);\n',
                                           '        return ResponseEntity.created(org.springframework.web.servlet.support.ServletUriComponentsBuilder.fromCurrentRequest()\n'
                                           '                .path("/{id}").buildAndExpand(saved.id()).toUri()).body(saved);\n')],
                                         '지금 요청 주소에 번호를 붙여 만든 전체 주소(http://127.0.0.1:포트/memos/1)도 같은 자원을 가리켜요. 검사 코드는 포트 앞부분을 떼고 비교해요.'),
                                        ([('        return ResponseEntity.created(URI.create("/memos/" + saved.id())).body(saved);\n',
                                           '        return ResponseEntity.status(201).location(URI.create("/memos/" + saved.id())).body(saved);\n')],
                                         '상태 코드와 Location을 따로 정해도 같은 응답이에요.')],
                               rejects=[([('        return ResponseEntity.created(URI.create("/memos/" + saved.id())).body(saved);\n',
                                           '        return ResponseEntity.status(201).body(saved);\n')],
                                         '201만 보내면 Location 헤더가 없어 새 글의 주소를 알 수 없어요.'),
                                        ([('URI.create("/memos/" + saved.id())', 'URI.create("/memos/1")')],
                                         '주소 번호를 1로 적어 두면 두 번째 글도 /memos/1을 가리켜요.')]),
                      ]),
             ]),
        dict(title='없는 글에는 404로 답해요', objectives=['읽기·수정·삭제에서 그 번호의 글이 없으면 404로 응답하고, 그 판단을 DB가 돌려준 결과로 해요.'],
             units=[
                 dict(title='DB가 돌려준 결과로 판단하기',
                      objectives=['조회 결과(Optional)가 비면 404로 응답해요.', '수정·삭제는 executeUpdate가 돌려준 행 수가 0이면 404로 응답해요.'],
                      premise='메모 API는 글을 H2 파일 DB에 저장하고 만들기에 201과 Location으로 응답해요. 이제 번호로 읽고, 고치고, 지우는 주소를 더해요.',
                      steps=[
                          rest(slug='find-404', title='없는 번호를 읽으면 404로 응답하세요',
                               objectives=['DB에서 찾은 결과가 빈 Optional이면 꺼내지 않고 404로 응답해요.'],
                               intro=['GET /memos/번호로 메모 하나를 읽어요. 그런데 없는 번호를 물으면 500 오류가 나요.'],
                               know='findById는 행이 없으면 빈 Optional을 돌려줘요. 빈 Optional에서 get()으로 꺼내면 예외가 나고, 처리하지 못한 예외는 500 Internal Server Error가 돼요. 없는 자원은 404 Not Found로 알려요.',
                               todo=[TODO_RUN_BEFORE + ' 없는 번호의 응답을 확인하세요.',
                                     '`found.isEmpty()`이면 `ResponseEntity.notFound().build()`를 돌려주세요.',
                                     TODO_RUN_AFTER, TODO_SUBMIT],
                               starter=S3_START, solution=S3_SOLUTION, files=CHECK_FILES,
                               tests=[(f'{P_YOGA}\nGET /memos/1\nGET /memos/9', '\n'.join([created(1, '요가'), ok_memo(1, '요가'), NOT_FOUND])),
                                      (f'{P_YOGA}\n{P_GYM}\n재시작\nGET /memos/2\nGET /memos/3',
                                       '\n'.join([created(1, '요가'), created(2, '운동'), RESTARTED, ok_memo(2, '운동'), NOT_FOUND])),
                                      ('GET /memos/1', NOT_FOUND)],
                               success='있는 번호는 200과 메모, 없는 번호는 본문 없는 404예요.',
                               complexity=dict(prior='ResponseEntity로 404를 보내 봤어요. JDBC로 행을 찾아 봤어요.', new='빈 Optional과 500·404',
                                               changed='빈 결과일 때 404로 먼저 돌려보내기', evidence='500 기본 오류 본문과 404', lines=1),
                               narration=[
                                   ('say', '없는 번호를 읽을 때 알맞게 답하는 문제예요.', 'text:없는 번호를 읽으면 404로 응답하세요'),
                                   ('run',),
                                   ('say', '1번은 200이에요. 9번은 500 Internal Server Error고요.', 'output'),
                                   ('say', '9번은 행이 없어서 Optional이 비어요. 빈 걸 get으로 꺼냈죠.', 'code:found.get()'),
                                   ('patch', *FIX3, '비어 있으면 404로 먼저 돌려보내요.'),
                                   ('run',),
                                   ('say', '9번은 이제 본문 없는 404예요.', 'output'),
                                   ('say', '500은 서버 잘못, 404는 그런 글이 없다는 뜻이에요.', 'text:없는 자원은 404 Not Found로 알려요.'),
                                   ('say', C3, 'code:if (found.isEmpty())'),
                                   ('submit',)],
                               review={C3: '500을 없애려고 orElse(null)로 바꾸는 실수예요. 기록된 오답(found.orElse(null))이 없는 번호에 200과 빈 본문을 보내 거절되는 것을 실행으로 확인해요.'},
                               accepts=[([('        if (found.isEmpty()) return ResponseEntity.notFound().build();\n        return ResponseEntity.ok(found.get());\n',
                                           '        return found.map(ResponseEntity::ok).orElse(ResponseEntity.notFound().build());\n')],
                                         'Optional의 map과 orElse로 써도 있으면 200, 없으면 404예요.'),
                                        ([('        if (found.isEmpty()) return ResponseEntity.notFound().build();\n        return ResponseEntity.ok(found.get());\n',
                                           '        if (found.isPresent()) return ResponseEntity.ok(found.get());\n        return ResponseEntity.notFound().build();\n')],
                                         '있는지 먼저 물어도 같은 응답이에요.')],
                               rejects=[([('        if (found.isEmpty()) return ResponseEntity.notFound().build();\n        return ResponseEntity.ok(found.get());\n',
                                           '        return ResponseEntity.ok(found.orElse(null));\n')],
                                         '빈 결과를 null로 넘기면 500은 사라져도 200과 빈 본문이 가요.')]),
                          rest(slug='update-rows-404', title='고친 행이 없으면 404로 응답하세요',
                               objectives=['UPDATE의 executeUpdate가 돌려준 행 수로 그 번호의 글이 있었는지 판단해 404로 응답해요.'],
                               intro=['PUT /memos/번호로 제목을 바꿔요. 그런데 없는 번호를 고쳐도 200이 오고, 고친 척한 메모가 본문에 담겨요.'],
                               know='executeUpdate는 UPDATE가 바꾼 행 수를 돌려줘요. WHERE id = ?에 맞는 행이 없으면 0이에요. 그래서 따로 조회하지 않아도 0이면 「그런 글이 없다」고 알 수 있어요.',
                               todo=[TODO_RUN_BEFORE + ' 없는 번호를 고친 응답과 목록을 비교하세요.',
                                     '`store.update(...)`의 결과를 `int changed`로 받으세요.',
                                     '`changed`가 0이면 `ResponseEntity.notFound().build()`를 돌려주세요.',
                                     TODO_RUN_AFTER, TODO_SUBMIT],
                               starter=S4_START, solution=S4_SOLUTION, files=CHECK_FILES,
                               tests=[(f'{P_YOGA}\nPUT /memos/1 {{"title":"수영"}}\nPUT /memos/9 {{"title":"독서"}}\nGET /memos',
                                       '\n'.join([created(1, '요가'), ok_memo(1, '수영'), NOT_FOUND, listing((1, '수영'))])),
                                      (f'{P_YOGA}\n{P_GYM}\n재시작\nPUT /memos/2 {{"title":"산책"}}\nGET /memos/2\nPUT /memos/3 {{"title":"독서"}}',
                                       '\n'.join([created(1, '요가'), created(2, '운동'), RESTARTED, ok_memo(2, '산책'), ok_memo(2, '산책'), NOT_FOUND])),
                                      ('PUT /memos/1 {"title":"독서"}\nGET /memos', NOT_FOUND + '\n' + listing())],
                               success='있는 번호는 200과 바뀐 제목, 없는 번호는 404이고 목록에 아무것도 생기지 않아요.',
                               complexity=dict(prior='JDBC executeUpdate를 실행해 봤어요. Optional이 비면 404로 응답해 봤어요.', new='executeUpdate가 돌려준 행 수로 존재 판단',
                                               changed='행 수를 받아 0이면 404', evidence='없는 번호의 200 {"id":9,…}과 404', lines=2),
                               narration=[
                                   ('say', '없는 글을 고치라는 요청에 정직하게 답하는 문제예요.', 'text:고친 행이 없으면 404로 응답하세요'),
                                   ('run',),
                                   ('say', '9번을 고쳤더니 200과 독서가 왔어요. 그런데 목록에는 수영 하나뿐이에요.', 'output'),
                                   ('say', 'update가 돌려준 행 수를 버리고 있어요.', 'code:store.update(id, request.title());'),
                                   ('patch', *FIX4, '바뀐 행 수가 0이면 404로 답해요.'),
                                   ('run',),
                                   ('say', '이제 9번은 404예요. 1번은 그대로 200이고요.', 'output'),
                                   ('say', '행 수 0이 곧 그런 글이 없다는 뜻이에요. 조회를 한 번 아꼈죠.', 'text:따로 조회하지 않아도 0이면'),
                                   ('say', C4, 'code:if (changed == 0)'),
                                   ('submit',)],
                               review={C4: '「요청이 잘못됐다」며 400을 고르는 실수예요. 기록된 오답(ResponseEntity.badRequest())이 없는 번호에 400을 보내 거절되는 것을 실행으로 확인해요.'},
                               accepts=[([('        int changed = store.update(id, request.title());\n        if (changed == 0) return ResponseEntity.notFound().build();\n',
                                           '        if (store.findById(id).isEmpty()) return ResponseEntity.notFound().build();\n        store.update(id, request.title());\n')],
                                         '먼저 조회해 없으면 404로 돌려보내도 응답은 같아요. 쿼리가 한 번 더 나갈 뿐이에요.'),
                                        ([('if (changed == 0)', 'if (changed != 1)')],
                                         '번호는 기본 키라 바뀐 행은 0 아니면 1이에요. 1이 아닐 때 404여도 같아요.')],
                               rejects=[([('if (changed == 0) return ResponseEntity.notFound().build();', 'if (changed == 0) return ResponseEntity.badRequest().build();')],
                                         '없는 글에 400을 보내면 요청 모양이 틀렸다는 뜻이 돼요.')]),
                          rest(slug='delete-where-404', title='하나만 지우고, 없는 글을 지우면 404로 응답하세요',
                               objectives=['DELETE 문에 WHERE로 지울 행을 정하고, 지운 행 수가 0이면 404로 응답해요.'],
                               intro=['DELETE /memos/번호로 메모 하나를 지우고 204 No Content로 응답해요. 그런데 하나를 지우면 다른 글도 사라져요.',
                                      '없는 번호를 지워도 204예요. 지운 글은 하나만, 없는 글은 404여야 해요.'],
                               know='고칠 곳은 두 군데예요. 앞 단원에서 한 것을 함께 써요. 204 No Content는 「처리했고 보낼 본문은 없어요」라는 뜻이에요.',
                               todo=[TODO_RUN_BEFORE + ' 지운 뒤의 목록을 확인하세요.',
                                     'DELETE 문에 `WHERE id = ?`를 붙이고 `ps.setLong(1, id);`로 번호를 넣으세요.',
                                     '`store.delete(id)`가 0이면 `ResponseEntity.notFound().build()`를 돌려주세요.',
                                     TODO_RUN_AFTER, TODO_SUBMIT],
                               starter=S5_START, solution=S5_SOLUTION, files=CHECK_FILES,
                               tests=[(f'{P_YOGA}\n{P_GYM}\nDELETE /memos/1\nGET /memos\nDELETE /memos/9',
                                       '\n'.join([created(1, '요가'), created(2, '운동'), NO_CONTENT, listing((2, '운동')), NOT_FOUND])),
                                      (f'{P_YOGA}\nDELETE /memos/1\nDELETE /memos/1\nGET /memos',
                                       '\n'.join([created(1, '요가'), NO_CONTENT, NOT_FOUND, listing()])),
                                      (f'{P_YOGA}\n{P_GYM}\n재시작\nDELETE /memos/2\nGET /memos',
                                       '\n'.join([created(1, '요가'), created(2, '운동'), RESTARTED, NO_CONTENT, listing((1, '요가'))]))],
                               success='1번만 지워져 목록에 운동이 남고, 없는 9번은 404예요.',
                               complexity=dict(prior='바뀐 행 수가 0이면 404로 응답해 봤어요. PreparedStatement의 ?에 값을 넣어 봤어요.', new='DELETE의 WHERE와 204, 행 수로 고르는 404를 함께 맞추기',
                                               changed='DELETE 문의 WHERE와 지운 행 수 확인', evidence='빈 목록 [], 없는 번호의 204와 404', lines=3),
                               narration=[
                                   ('say', '메모 하나만 지우고, 없는 글엔 404로 답하는 도전이에요.', 'text:하나만 지우고, 없는 글을 지우면 404로 응답하세요'),
                                   ('run',),
                                   ('say', '1번을 지웠는데 목록이 빈 대괄호예요. 9번도 204고요.', 'output'),
                                   ('say', 'DELETE 문에 WHERE가 없어요. 표의 모든 행을 지운 거죠.', 'code:"DELETE FROM memo"'),
                                   ('patch', *FIX5A, 'WHERE로 그 번호의 행만 지워요.'),
                                   ('run',),
                                   ('say', '이제 운동이 남았어요. 그런데 9번은 아직 204예요.', 'output'),
                                   ('patch', *FIX5B, '지운 행이 없으면 404로 답해요.'),
                                   ('run',),
                                   ('say', '1번만 지워지고 9번은 404예요.', 'output'),
                                   ('say', 'SQL은 지울 행을, 행 수는 응답을 정해요.', 'text:지운 글은 하나만, 없는 글은 404여야 해요.'),
                                   ('say', C5, 'code:DELETE FROM memo WHERE id = ?'),
                                   ('submit',)],
                               review={C5: '204를 404로 고치는 데서 멈추는 실수예요. 기록된 오답(컨트롤러만 고침)이 하나를 지우면 목록이 빈 대괄호가 돼 거절되는 것을 실행으로 확인해요.'},
                               accepts=[([('        if (store.delete(id) == 0) return ResponseEntity.notFound().build();\n',
                                           '        int deleted = store.delete(id);\n        if (deleted == 0) return ResponseEntity.notFound().build();\n')],
                                         '지운 행 수를 변수에 받아 비교해도 같아요.')],
                               rejects=[([('             PreparedStatement ps = c.prepareStatement("DELETE FROM memo WHERE id = ?")) {\n            ps.setLong(1, id);\n',
                                           '             PreparedStatement ps = c.prepareStatement("DELETE FROM memo")) {\n')],
                                         '컨트롤러만 고치면 하나를 지울 때 다른 글도 모두 사라져요.'),
                                        ([('        if (store.delete(id) == 0) return ResponseEntity.notFound().build();\n', '        store.delete(id);\n')],
                                         'WHERE만 고치면 없는 번호를 지워도 204예요.')]),
                      ]),
             ]),
    ],
)
LESSON.update(
    release={'at': '2026-12-07T15:00:00Z', 'summary': 'REST 저장과 API 테스트 수업 두 개를 추가했어요.',
             'reason': '이슈 #25(#10 분할)로 메모 API를 H2 파일 DB에 저장하고 생성·수정·삭제의 상태 코드를 맞추는 수업과, 그 동작을 실제 요청 테스트로 고정하는 수업을 만들었어요.',
             'details': ['「REST와 저장 · 다시 켜도 남는 글」은 저장소 바꿔 끼우기, 201과 Location, 없는 글의 404, 수정·삭제의 행 수를 5단계로 다뤄요.',
                         '「API 테스트 · 일부러 깨 보면 보이는 것」은 기대값 적기, 실패할 수 있는 테스트, 재시작 테스트, 삭제 테스트를 4단계로 다뤄요. 버그를 심은 앱에서 테스트가 실패하는지도 채점해요.',
                         '모든 단계를 spring-boot-web 4.2.0과 H2 2.4.240 묶음으로 실행하고, 실제 HTTP 응답과 테스트 결과 줄로 채점해요. Spring 묶음을 지원하는 플레이어(v0.1.0-build.203 이상)가 필요해요.',
                         '기존 수업의 순서·문제·학습 기록은 그대로예요. 새 수업은 DB 마무리 수업(버전 열과 재시도) 다음, JPA 수업 앞에 연결해요.']},
    openings=['이 수업에서는 메모 API의 글을 H2 파일 DB에 저장하고, 만들기·읽기·수정·삭제의 응답을 HTTP 약속에 맞춰요.',
              '앱을 껐다 켜도 글이 남게 하는 것부터 시작해요. 그다음 201과 Location을 보내고, 없는 글에는 404로 답해요. 마지막엔 하나만 지우게 고쳐요.'],
    sequence_prerequisites=['spring-rest-validation', 'java-jdbc', 'h2-memory-file'],
    challenge_reason='DELETE 문의 WHERE와 지운 행 수로 고르는 404를 함께 고치는 마지막 문제를 spring-boot-web·H2 실행의 실제 HTTP 응답과 남은 목록으로 채점해요.')
