"""REST 저장과 API 테스트 수업(이슈 #25) 공용 조각: spring-boot-web + h2 묶음 스텝과 검사 코드.

두 수업 모두 `spring-boot-web`(컴파일 실행, 자동 배정 포트)과 `h2`(H2 2.4.240 드라이버)를 함께 써요.
스프링 부트의 DB 자동 설정은 쓰지 않아요(웹 묶음에 spring-jdbc가 없어요). 저장소 클래스가 JDBC로
실행 폴더의 H2 파일 DB(`./memo`)에 직접 접속해요. 실행마다 새 폴더라 DB도 실행마다 비어 있어요.

검사 코드는 준비 파일(`app/Check.java`, `app/Api.java`)이고 학습자가 고치는 파일은 Main.java 하나예요.
"""
from common import START_NEW

LIBRARIES = ['spring-boot-web', 'h2']


def rest(**fields):
    fields.setdefault('language', 'java_libraries')
    fields.setdefault('libraries', LIBRARIES)
    fields.setdefault('start', START_NEW)
    return fields


# ---------------------------------------------------------------- 수업 A: 요청 한 줄 = HTTP 요청 하나, 「재시작」 = 앱 껐다 켜기
CHECK_JAVA = """package app;

import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.util.Scanner;
import org.springframework.boot.SpringApplication;
import org.springframework.context.ConfigurableApplicationContext;

// 검사 코드예요. 고치지 않아요.
// 입력 한 줄이 요청 하나예요(예: GET /memos, POST /memos {"title":"요가"}).
// 「재시작」 줄에서는 앱을 껐다가 다시 켜요. 자바 메모리는 비워지고 디스크의 파일은 남아요.
// 응답마다 상태 코드, Location 헤더(있을 때만), Content-Type, 본문을 한 줄로 출력해요.
public class Check {
    public static void run(Class<?> app, String[] args) throws Exception {
        HttpClient client = HttpClient.newHttpClient();
        Scanner in = new Scanner(System.in);
        ConfigurableApplicationContext context = SpringApplication.run(app, args);
        try {
            while (in.hasNextLine()) {
                String line = in.nextLine().trim();
                if (line.isEmpty()) continue;
                if (line.equals("재시작")) {
                    // 앱(스프링 컨테이너와 내장 서버)을 닫고 같은 폴더에서 새로 켜요.
                    context.close();
                    context = SpringApplication.run(app, args);
                    System.out.println("-- 앱을 다시 켰어요 --");
                    continue;
                }
                String base = "http://127.0.0.1:" + context.getEnvironment().getProperty("local.server.port");
                String[] parts = line.split(" ", 3);
                HttpRequest.Builder request = HttpRequest.newBuilder(URI.create(base + parts[1]));
                if (parts.length == 3) {
                    // 본문이 있으면 JSON이라고 알리고 함께 보내요.
                    request.header("Content-Type", "application/json").method(parts[0], HttpRequest.BodyPublishers.ofString(parts[2]));
                } else {
                    request.method(parts[0], HttpRequest.BodyPublishers.noBody());
                }
                HttpResponse<String> response = client.send(request.build(), HttpResponse.BodyHandlers.ofString());
                StringBuilder out = new StringBuilder().append(response.statusCode());
                // Location은 앞의 http://127.0.0.1:포트를 떼고 경로만 보여 줘요. 포트는 실행마다 달라서요.
                response.headers().firstValue("Location").ifPresent(l -> out.append(" Location=").append(l.replace(base, "")));
                out.append(' ').append(response.headers().firstValue("Content-Type").orElse("-"));
                // 스프링 부트 기본 오류 본문의 시각(timestamp)은 실행마다 달라서 …로 가려요.
                String body = response.body().replaceAll("\\"timestamp\\":\\"[^\\"]*\\"", "\\"timestamp\\":\\"…\\"");
                out.append(' ').append(body.isEmpty() ? "(본문 없음)" : body);
                System.out.println(out);
            }
        } finally {
            context.close();
        }
    }
}
"""
CHECK_FILES = {'app/Check.java': CHECK_JAVA}

MAIN_A = """
// 스프링 부트 앱의 시작점이에요. 같은 패키지(app)의 컨트롤러와 저장소를 찾아 등록해요.
@SpringBootApplication
public class Main {
    public static void main(String[] args) throws Exception {
        // 검사 코드(Check.java)가 앱을 켜고 입력의 요청을 보내요. 「재시작」 줄에서는 앱을 껐다 켜요.
        Check.run(Main.class, args);
    }
}
"""


def error_body(status, error, path):
    """Spring Boot's default error body as the check prints it (timestamp hidden)."""
    return f'{status} application/json {{"timestamp":"…","status":{status},"error":"{error}","path":"{path}"}}'


# ---------------------------------------------------------------- 수업 B: 테스트를 돌리는 검사 코드와 테스트 대상 앱
API_JAVA = """package app;

import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.util.Objects;
import java.util.Scanner;
import java.util.regex.Matcher;
import java.util.regex.Pattern;
import org.springframework.boot.SpringApplication;
import org.springframework.context.ConfigurableApplicationContext;

// 테스트를 돌리는 검사 코드예요. 고치지 않아요.
// 입력 한 줄마다 앱을 새로 켜요. 「정상」은 원래 앱, 「버그 이름」은 Bugs.java의 그 버그를 심은 앱이에요.
// 앱마다 새 DB 파일을 쓰고, Main.tests의 테스트를 위에서부터 차례로 돌려 통과·실패를 한 줄씩 출력해요.
public class Api {
    // 응답 하나예요. 상태 코드, Location 헤더(없으면 null), 본문을 담아요.
    public record Res(int status, String location, String body) {
        // 본문 JSON에서 이름이 name인 첫 값을 글자로 꺼내요. 없으면 null이에요. 예: field("title")
        public String field(String name) {
            Matcher m = Pattern.compile("\\"" + Pattern.quote(name) + "\\":(\\"([^\\"]*)\\"|[^,}\\\\]]+)").matcher(body);
            if (!m.find()) return null;
            return m.group(2) != null ? m.group(2) : m.group(1);
        }
    }

    public interface Tests {
        void define(Api api) throws Exception;
    }

    public interface Body {
        void run() throws Exception;
    }

    private final HttpClient client = HttpClient.newHttpClient();
    private final String label;
    private final String[] args;
    private ConfigurableApplicationContext context;

    private Api(String label, String[] args) {
        this.label = label;
        this.args = args;
        this.context = SpringApplication.run(MemoApp.class, args);
    }

    public static void runAll(Tests tests) throws Exception {
        Scanner in = new Scanner(System.in);
        int count = 0;
        while (in.hasNextLine()) {
            String line = in.nextLine().trim();
            if (line.isEmpty()) continue;
            count++;
            // 앱마다 DB 파일을 따로 써요. 앞 앱의 글이 다음 앱의 테스트에 섞이지 않아요.
            String db = "--memo.db=jdbc:h2:./db/app" + count;
            Api api;
            if (line.equals("정상")) {
                api = new Api("정상 앱", new String[] {db});
            } else if (line.startsWith("버그 ")) {
                String bug = line.substring(3).trim();
                // 버그 이름을 프로필로 켜면 Bugs.java의 같은 이름 저장소가 원래 저장소 대신 쓰여요.
                api = new Api("버그: " + bug, new String[] {db, "--spring.profiles.active=" + bug});
            } else {
                throw new IllegalArgumentException("입력은 「정상」 또는 「버그 이름」이에요: " + line);
            }
            try {
                tests.define(api);
            } finally {
                api.context.close();
            }
        }
    }

    // 테스트 하나를 바로 돌려요. 안에서 expect가 어긋나면 실패, 끝까지 가면 통과예요.
    public void test(String name, Body body) {
        String result;
        try {
            body.run();
            result = "통과";
        } catch (AssertionError e) {
            result = "실패 - " + e.getMessage();
        } catch (Exception e) {
            result = "실패 - 예외 " + e.getClass().getSimpleName();
        }
        System.out.println("[" + label + "] " + name + ": " + result);
    }

    // 기대한 값과 실제 값이 다르면 테스트를 실패로 끝내요.
    public static void expect(Object expected, Object actual) {
        if (!Objects.equals(expected, actual)) {
            throw new AssertionError("기대 " + shown(expected) + ", 실제 " + shown(actual));
        }
    }

    private static String shown(Object value) {
        return value instanceof String s ? "\\"" + s + "\\"" : String.valueOf(value);
    }

    // 앱을 껐다가 같은 DB 파일로 다시 켜요. 자바 메모리는 비워지고 파일은 남아요.
    public void restart() {
        context.close();
        context = SpringApplication.run(MemoApp.class, args);
    }

    // 제목이 title인 새 메모를 만들어요. 본문은 {"title":"요가"} 모양이에요.
    public Res post(String path, String title) throws Exception {
        return send("POST", path, "{\\"title\\":\\"" + title + "\\"}");
    }

    public Res get(String path) throws Exception {
        return send("GET", path, null);
    }

    public Res delete(String path) throws Exception {
        return send("DELETE", path, null);
    }

    private Res send(String method, String path, String json) throws Exception {
        // 앞 응답에 Location이 없어서 주소가 null이면, 요청을 보내지 않고 실패로 알려요.
        if (path == null) throw new AssertionError("요청 주소가 없어요(Location 없음)");
        String base = "http://127.0.0.1:" + context.getEnvironment().getProperty("local.server.port");
        HttpRequest.Builder request = HttpRequest.newBuilder(URI.create(base + path));
        if (json != null) {
            request.header("Content-Type", "application/json").method(method, HttpRequest.BodyPublishers.ofString(json));
        } else {
            request.method(method, HttpRequest.BodyPublishers.noBody());
        }
        HttpResponse<String> response = client.send(request.build(), HttpResponse.BodyHandlers.ofString());
        // Location은 앞의 http://127.0.0.1:포트를 떼고 경로만 담아요.
        String location = response.headers().firstValue("Location").map(l -> l.replace(base, "")).orElse(null);
        return new Res(response.statusCode(), location, response.body());
    }
}
"""

MEMO_APP_JAVA = """package app;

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
import org.springframework.beans.factory.annotation.Value;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.http.ResponseEntity;
import org.springframework.stereotype.Repository;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RestController;

// 테스트할 메모 API예요. 앞 수업에서 만든 것과 같은 약속을 지켜요. 고치지 않아요.
// 만들기는 201과 Location, 없는 글은 404, 지우면 204예요.
@SpringBootApplication
public class MemoApp {
}

// 저장된 메모 한 개예요. JSON으로는 {"id":1,"title":"요가"}가 돼요.
record Memo(long id, String title) {}

// 새 메모를 만들 때 요청 본문으로 받는 값이에요.
record NewMemo(String title) {}

// 메모를 보관하는 곳의 약속이에요. 컨트롤러는 이 약속만 알아요.
interface MemoStore {
    Memo save(String title) throws SQLException;
    List<Memo> findAll() throws SQLException;
    Optional<Memo> findById(long id) throws SQLException;
    int delete(long id) throws SQLException;
}

// H2 파일 DB에 보관해요. 앱을 다시 켜도 파일에 남아요.
@Repository
class JdbcMemoStore implements MemoStore {
    // 접속 주소는 검사 코드가 앱을 켤 때 정해 줘요(memo.db). 테스트 앱마다 새 파일이에요.
    final String url;

    JdbcMemoStore(@Value("${memo.db}") String url) throws SQLException {
        this.url = url;
        try (Connection c = DriverManager.getConnection(url); Statement s = c.createStatement()) {
            s.execute("CREATE TABLE IF NOT EXISTS memo (id BIGINT AUTO_INCREMENT PRIMARY KEY, title VARCHAR(100) NOT NULL)");
        }
    }

    public Memo save(String title) throws SQLException {
        try (Connection c = DriverManager.getConnection(url);
             PreparedStatement ps = c.prepareStatement("INSERT INTO memo (title) VALUES (?)", Statement.RETURN_GENERATED_KEYS)) {
            ps.setString(1, title);
            ps.executeUpdate();
            ResultSet keys = ps.getGeneratedKeys();
            keys.next();
            return new Memo(keys.getLong(1), title);
        }
    }

    public List<Memo> findAll() throws SQLException {
        try (Connection c = DriverManager.getConnection(url);
             ResultSet rs = c.createStatement().executeQuery("SELECT id, title FROM memo ORDER BY id")) {
            List<Memo> memos = new ArrayList<>();
            while (rs.next()) memos.add(new Memo(rs.getLong("id"), rs.getString("title")));
            return memos;
        }
    }

    public Optional<Memo> findById(long id) throws SQLException {
        try (Connection c = DriverManager.getConnection(url);
             PreparedStatement ps = c.prepareStatement("SELECT id, title FROM memo WHERE id = ?")) {
            ps.setLong(1, id);
            ResultSet rs = ps.executeQuery();
            return rs.next() ? Optional.of(new Memo(rs.getLong("id"), rs.getString("title"))) : Optional.empty();
        }
    }

    public int delete(long id) throws SQLException {
        try (Connection c = DriverManager.getConnection(url);
             PreparedStatement ps = c.prepareStatement("DELETE FROM memo WHERE id = ?")) {
            ps.setLong(1, id);
            return ps.executeUpdate();
        }
    }
}

@RestController
class MemoController {
    private final MemoStore store;

    MemoController(MemoStore store) {
        this.store = store;
    }

    @PostMapping("/memos")
    ResponseEntity<Memo> create(@RequestBody NewMemo request) throws SQLException {
        Memo saved = store.save(request.title());
        return ResponseEntity.created(URI.create("/memos/" + saved.id())).body(saved);
    }

    @GetMapping("/memos")
    List<Memo> list() throws SQLException {
        return store.findAll();
    }

    @GetMapping("/memos/{id}")
    ResponseEntity<Memo> find(@PathVariable long id) throws SQLException {
        return store.findById(id).map(ResponseEntity::ok).orElse(ResponseEntity.notFound().build());
    }

    @DeleteMapping("/memos/{id}")
    ResponseEntity<Void> delete(@PathVariable long id) throws SQLException {
        if (store.delete(id) == 0) return ResponseEntity.notFound().build();
        return ResponseEntity.noContent().build();
    }
}
"""

BUGS_JAVA = """package app;

import java.sql.Connection;
import java.sql.DriverManager;
import java.sql.SQLException;
import java.util.ArrayList;
import java.util.List;
import java.util.Optional;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.context.annotation.Primary;
import org.springframework.context.annotation.Profile;
import org.springframework.stereotype.Repository;

// 일부러 버그를 하나씩 심은 저장소예요. 고치지 않아요.
// 검사 코드가 「버그 이름」 줄에서 그 이름의 프로필로 앱을 켜면, @Primary가 붙은 이 저장소가
// 원래 저장소(JdbcMemoStore) 대신 컨트롤러에 들어가요. 좋은 테스트라면 이 앱에서 실패해야 해요.

// 저장하려고 하면 늘 예외가 나요. 그래서 만들기 요청이 500이 돼요.
@Primary
@Profile("저장-실패")
@Repository
class SaveFailsStore extends JdbcMemoStore {
    SaveFailsStore(@Value("${memo.db}") String url) throws SQLException {
        super(url);
    }

    @Override
    public Memo save(String title) throws SQLException {
        throw new SQLException("저장 실패");
    }
}

// 제목을 빼고 빈 글자로 저장해요. 상태 코드는 정상(201)이에요.
@Primary
@Profile("제목-빠짐")
@Repository
class TitleLostStore extends JdbcMemoStore {
    TitleLostStore(@Value("${memo.db}") String url) throws SQLException {
        super(url);
    }

    @Override
    public Memo save(String title) throws SQLException {
        return super.save("");
    }
}

// DB 대신 자바 리스트에 보관해요. 앱을 다시 켜면 비어 있어요.
@Primary
@Profile("메모리-저장")
@Repository
class MemoryStore implements MemoStore {
    private final List<Memo> memos = new ArrayList<>();

    public Memo save(String title) {
        Memo memo = new Memo(memos.size() + 1, title);
        memos.add(memo);
        return memo;
    }

    public List<Memo> findAll() {
        return List.copyOf(memos);
    }

    public Optional<Memo> findById(long id) {
        return memos.stream().filter(m -> m.id() == id).findFirst();
    }

    public int delete(long id) {
        return memos.removeIf(m -> m.id() == id) ? 1 : 0;
    }
}

// DELETE 문에 WHERE가 빠져서 한 개를 지우라고 해도 전부 지워요.
@Primary
@Profile("WHERE-빠짐")
@Repository
class DeleteAllStore extends JdbcMemoStore {
    DeleteAllStore(@Value("${memo.db}") String url) throws SQLException {
        super(url);
    }

    @Override
    public int delete(long id) throws SQLException {
        try (Connection c = DriverManager.getConnection(url)) {
            return c.createStatement().executeUpdate("DELETE FROM memo");
        }
    }
}

// 지운 행 수를 보지 않고 늘 1을 돌려줘요. 그래서 없는 글을 지워도 204예요.
@Primary
@Profile("없는-글-204")
@Repository
class AlwaysDeletedStore extends JdbcMemoStore {
    AlwaysDeletedStore(@Value("${memo.db}") String url) throws SQLException {
        super(url);
    }

    @Override
    public int delete(long id) throws SQLException {
        super.delete(id);
        return 1;
    }
}
"""
TEST_FILES = {'app/Api.java': API_JAVA, 'app/MemoApp.java': MEMO_APP_JAVA, 'app/Bugs.java': BUGS_JAVA}
