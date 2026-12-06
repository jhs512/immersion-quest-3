"""Q1 DB 마무리 A(이슈 #28): 같은 Java·SQL을 MySQL 8.4와 PostgreSQL 18에 함께 보내 다른 답을 비교해요.

공통 SQL은 다시 가르치지 않고 차이만 다뤄요: 문자열 비교의 대소문자, 생성 키(getGeneratedKeys),
오류 코드(SQLSTATE), MySQL의 경고, 격리 수준 기본값. 모든 스텝은 Docker의 실제 두 엔진과
JDBC 드라이버 두 개(`mysql-connector-j`, `postgresql-jdbc`)로 채점해요. 출력 줄마다 엔진 이름을 붙여
한 엔진의 결과를 다른 엔진의 결과로 보이지 않게 해요.
"""
from common import TODO_RUN_BEFORE, TODO_RUN_AFTER, TODO_SUBMIT
from sql_lab import MYSQL, PG

ADDED_ON = '2026-12-07'
APPROVAL = dict(
    status='approved', mode='delegated_scope', by='오너의 위임 결정(2026-12-06, 이슈 #10 분할 계획 6절)',
    evidence='2026-12-06 오너 결정: #10을 하위 이슈 #21~#34로 나누고 「사람 검토 없이 위임 진행. 검증은 실제 실행 근거로 보고」. '
             '#28 범위(엔진 차이·생성 키, 옛 초안 mysql-differences 원본이 없어 새로 작성)로 만든 수업이에요. '
             '이 PRD와 문제 내용을 사람이 개별 검토했다고 주장하지 않아요.')
START = '이 스텝은 제공된 준비 코드에서 시작해요. 같은 Java 코드가 MySQL과 PostgreSQL에 차례로 접속해요.'

COMPOSE = f'''services:
  mysql:
    image: {MYSQL}
    environment: {{MYSQL_ROOT_PASSWORD: lab, MYSQL_DATABASE: lab}}
    tmpfs: [/var/lib/mysql]
    ports: ["127.0.0.1::3306"]
    healthcheck:
      test: ["CMD", "mysqladmin", "ping", "-h", "127.0.0.1", "-uroot", "-plab"]
      interval: 1s
      timeout: 3s
      retries: 90
  postgres:
    image: {PG}
    environment: {{POSTGRES_PASSWORD: lab, POSTGRES_DB: lab}}
    tmpfs: [/var/lib/postgresql]
    ports: ["127.0.0.1::5432"]
    healthcheck:
      test: ["CMD", "pg_isready", "-h", "127.0.0.1", "-U", "postgres", "-d", "lab"]
      interval: 1s
      timeout: 1s
      retries: 60
'''
SCRIPT = '''# 제공 실습: 두 DB 엔진을 띄우고, 같은 Main.java가 두 엔진에 차례로 접속해요.
set -e
docker compose up -d --wait mysql postgres >/dev/null 2>&1
export MQ3_MYSQL_URL="jdbc:mysql://$(docker compose port mysql 3306)/lab"
export MQ3_PG_URL="jdbc:postgresql://$(docker compose port postgres 5432)/lab"
"$MQ3_JAVA" -Dstdout.encoding=UTF-8 -Dstderr.encoding=UTF-8 --class-path "$MQ3_CLASSPATH" Main.java
'''

HEAD = '''import java.sql.*;
import java.util.*;

class Main {
    // 같은 Java 코드로 두 엔진에 접속해요. 주소는 lab.sh가 환경 변수로 넘겨요.
    static Connection open(String engine) throws SQLException {
        if (engine.equals("MySQL")) {
            return DriverManager.getConnection(System.getenv("MQ3_MYSQL_URL"), "root", "lab");
        }
        return DriverManager.getConnection(System.getenv("MQ3_PG_URL"), "postgres", "lab");
    }
'''
MAIN = '''
    public static void main(String[] args) throws Exception {
        String input = new Scanner(System.in).nextLine().trim();
        // 두 엔진에 차례로 같은 일을 시키고, 줄 앞에 엔진 이름을 붙여요.
        for (String engine : List.of("MySQL", "PostgreSQL")) {
            try (Connection c = open(engine)) {
                prepare(c, engine);
                System.out.println(engine + " " + run(c, engine, input));
            } catch (SQLException e) {
                // 엔진이 거절하면 표준 오류 코드(SQLSTATE)를 출력해요.
                System.out.println(engine + " 오류 " + e.getSQLState());
            }
        }
    }
}
'''


def program(body):
    return HEAD + body + MAIN


def step(**fields):
    fields.setdefault('language', 'docker')
    fields.setdefault('docker_images', [MYSQL, PG])
    fields.setdefault('libraries', ['mysql-connector-j', 'postgresql-jdbc'])
    fields.setdefault('entry_file', 'Main.java')
    fields.setdefault('files', {'compose.yaml': COMPOSE, 'lab.sh': SCRIPT})
    fields.setdefault('start', START)
    return fields


def both(line_mysql, line_pg=None):
    return f'MySQL {line_mysql}\nPostgreSQL {line_pg if line_pg is not None else line_mysql}'


# ---------------------------------------------------------------- 1. 문자열 비교
CASE = '''
    // 실험용 member 표만 지우고 같은 네 행으로 다시 만들어요.
    static void prepare(Connection c, String engine) throws SQLException {
        try (Statement s = c.createStatement()) {
            s.execute("DROP TABLE IF EXISTS member");
            s.execute("CREATE TABLE member(name VARCHAR(20))");
            s.execute("INSERT INTO member VALUES ('Kim'), ('kim'), ('KIM'), ('Lee')");
        }
    }

    // 입력한 아이디와 같은 회원이 몇 명인지 세요.
    static String run(Connection c, String engine, String id) throws SQLException {
        try (PreparedStatement p = c.prepareStatement(
                "SELECT COUNT(*) FROM member WHERE name = ?")) {
            p.setString(1, id);
            try (ResultSet r = p.executeQuery()) {
                r.next();
                return "같은 아이디 " + r.getInt(1) + "명";
            }
        }
    }
'''
CASE_BEFORE = '"SELECT COUNT(*) FROM member WHERE name = ?")) {'
CASE_ILIKE = '"SELECT COUNT(*) FROM member WHERE name ILIKE ?")) {'
CASE_AFTER = ('// 두 엔진 모두 소문자로 바꿔 비교해요. 엔진의 기본 비교 규칙에 기대지 않아요.\n'
              '                "SELECT COUNT(*) FROM member WHERE LOWER(name) = LOWER(?)")) {')
S1_START = program(CASE)
S1_SOLUTION = S1_START.replace(CASE_BEFORE, CASE_AFTER)
C1 = '조심하세요. ILIKE는 PostgreSQL에만 있어요. MySQL은 문법 오류예요.'

S1 = step(
    slug='case-compare', title='두 엔진이 대소문자를 가리지 않고 같은 수를 세게 하세요',
    objectives=['같은 = 비교도 엔진의 기본 비교 규칙(콜레이션)에 따라 대소문자를 다르게 다룬다는 것을 실행 결과로 확인해요.'],
    intro=['표에는 Kim, kim, KIM, Lee 네 행이 있어요. 입력한 아이디와 같은 회원을 세요.',
           '로그인 아이디는 대소문자를 가리지 않기로 했어요. 그래서 kim을 넣으면 두 엔진 모두 3명이 나와야 해요.'],
    know='MySQL 8.4의 기본 비교 규칙(콜레이션, utf8mb4_0900_ai_ci)은 대소문자를 가리지 않아요. PostgreSQL은 글자를 그대로 비교해요. '
         '두 엔진에서 같은 규칙을 쓰려면 비교하는 양쪽을 `LOWER()`로 똑같이 바꿔요.',
    todo=[TODO_RUN_BEFORE + ' 두 엔진의 줄을 비교하세요.',
          '`WHERE name = ?`를 `WHERE LOWER(name) = LOWER(?)`로 고치세요.',
          TODO_RUN_AFTER, TODO_SUBMIT],
    starter=S1_START, solution=S1_SOLUTION,
    tests=[('kim', both('같은 아이디 3명')), ('LEE', both('같은 아이디 1명')), ('park', both('같은 아이디 0명'))],
    success='kim·LEE·park 어느 입력이든 두 엔진이 같은 수를 세요.',
    complexity=dict(prior='SELECT·WHERE와 JDBC PreparedStatement를 써 봤어요.', new='엔진마다 다른 문자열 비교 규칙(콜레이션)',
                    changed='WHERE의 비교를 양쪽 LOWER()로 바꾸기', evidence='MySQL 줄과 PostgreSQL 줄의 회원 수', lines=1, services=0),
    narration=[
        ('say', '같은 SQL을 두 엔진에 보내 회원 수를 세는 문제예요.', 'text:입력한 아이디와 같은 회원을 세요.'),
        ('run',),
        ('say', 'kim을 넣었는데 MySQL은 3명, PostgreSQL은 1명이에요.', 'output'),
        ('say', 'MySQL의 기본 비교는 대소문자를 가리지 않거든요.', 'text:MySQL 8.4의 기본 비교 규칙'),
        ('say', '그럼 PostgreSQL의 ILIKE를 써 볼까요?', 'code:WHERE name = ?'),
        ('patch', CASE_BEFORE, CASE_ILIKE, 'PostgreSQL에서 대소문자를 무시하는 ILIKE로 바꿔요.'),
        ('run',),
        ('say', C1, 'output'),
        ('patch', CASE_ILIKE, CASE_AFTER, '양쪽을 LOWER로 바꿔 두 엔진이 같은 규칙으로 비교하게 해요.'),
        ('run',),
        ('say', '이제 두 엔진 모두 같은 아이디 3명이에요.', 'output'),
        ('submit',)],
    review={C1: '실제로 ILIKE로 바꿔 실행하면 MySQL 줄이 오류 42000이 되는 것을 해설이 보여 줘요. 한 엔진의 문법만 아는 흔한 실수예요.'},
    accepts=[([(CASE_AFTER, '"SELECT COUNT(*) FROM member WHERE UPPER(name) = UPPER(?)")) {')],
              '양쪽을 대문자로 바꿔 비교해도 두 엔진의 규칙이 같아져요.')],
    rejects=[([(CASE_AFTER, CASE_ILIKE)], 'ILIKE는 MySQL에서 문법 오류(42000)예요.'),
             ([(CASE_AFTER, '"SELECT COUNT(*) FROM member WHERE LOWER(name) = ?")) {')],
              '열만 소문자로 바꾸면 LEE처럼 대문자로 넣은 입력에서 PostgreSQL이 0명을 세요.')])

# ---------------------------------------------------------------- 2. 생성 키
KEY = '''
    // 번호를 자동으로 매기는 문법은 엔진마다 달라서, 준비 코드가 엔진별로 골라요.
    static void prepare(Connection c, String engine) throws SQLException {
        String id = engine.equals("MySQL") ? "INT AUTO_INCREMENT" : "INT GENERATED ALWAYS AS IDENTITY";
        try (Statement s = c.createStatement()) {
            s.execute("DROP TABLE IF EXISTS member");
            s.execute("CREATE TABLE member(id " + id + " PRIMARY KEY, name VARCHAR(20))");
        }
    }

    // 입력: 먼저 가입한 회원 수와 새 회원 이름. 새 회원이 받은 번호를 알려 줘요.
    static String run(Connection c, String engine, String input) throws SQLException {
        String[] parts = input.split(" ");
        try (Statement s = c.createStatement()) {
            for (int i = 0; i < Integer.parseInt(parts[0]); i++) {
                s.executeUpdate("INSERT INTO member(name) VALUES ('먼저 온 회원')");
            }
        }
        try (PreparedStatement p = c.prepareStatement(
                "INSERT INTO member(name) VALUES (?)")) {
            p.setString(1, parts[1]);
            p.executeUpdate();
            // 바로 뒤에 다른 회원이 가입해요.
            try (Statement s = c.createStatement()) {
                s.executeUpdate("INSERT INTO member(name) VALUES ('다음 회원')");
            }
            // DB가 방금 내 행에 붙인 번호를 받아요.
            try (ResultSet keys = p.getGeneratedKeys()) {
                if (!keys.next()) {
                    return "받은 번호 없음";
                }
                return parts[1] + " 번호 " + keys.getLong(1);
            }
        }
    }
'''
KEY_BEFORE = '"INSERT INTO member(name) VALUES (?)")) {'
KEY_AFTER = ('// 생성 키를 돌려 달라고 미리 말해 둬요.\n'
             '                "INSERT INTO member(name) VALUES (?)", Statement.RETURN_GENERATED_KEYS)) {')
S2_START = program(KEY)
S2_SOLUTION = S2_START.replace(KEY_BEFORE, KEY_AFTER)
KEY_READ = '''            try (ResultSet keys = p.getGeneratedKeys()) {
                if (!keys.next()) {
                    return "받은 번호 없음";
                }
                return parts[1] + " 번호 " + keys.getLong(1);
            }'''
KEY_MAX = '''            try (ResultSet keys = c.createStatement().executeQuery("SELECT MAX(id) FROM member")) {
                keys.next();
                return parts[1] + " 번호 " + keys.getLong(1);
            }'''
C2 = '조심하세요. 생성 키 열 이름은 엔진마다 달라요. 첫 열로 읽어요.'

S2 = step(
    slug='generated-key', title='두 엔진에서 새 회원이 받은 번호를 받아 오세요',
    objectives=['자동 증가 번호는 INSERT를 실행할 때 생성 키를 요청해야 JDBC로 돌려받는다는 것을 확인해요.'],
    intro=['입력은 먼저 가입한 회원 수와 새 회원 이름이에요. 새 회원을 넣은 바로 뒤에 다른 회원이 한 명 더 가입해요.',
           '새 회원이 받은 번호를 두 엔진 모두에서 출력해야 해요. 자동 번호 문법은 엔진마다 달라 준비 코드가 골라 줘요.'],
    know='JDBC는 생성 키(getGeneratedKeys)를 미리 요청한 INSERT에서만 돌려줘요. '
         '`prepareStatement`의 두 번째 인수로 `Statement.RETURN_GENERATED_KEYS`를 넘기세요. '
         '요청하지 않으면 MySQL 드라이버는 오류를 내고, PostgreSQL 드라이버는 빈 결과를 줘요.',
    todo=[TODO_RUN_BEFORE + ' 두 엔진의 줄을 비교하세요.',
          '`prepareStatement`에 두 번째 인수 `Statement.RETURN_GENERATED_KEYS`를 넘기세요.',
          TODO_RUN_AFTER, TODO_SUBMIT],
    starter=S2_START, solution=S2_SOLUTION,
    tests=[('3 park', both('park 번호 4')), ('0 lee', both('lee 번호 1')), ('5 choi', both('choi 번호 6'))],
    success='먼저 온 회원 수가 달라도 두 엔진 모두 새 회원의 번호를 출력해요.',
    complexity=dict(prior='JDBC INSERT와 ResultSet을 써 봤어요.', new='생성 키 요청(RETURN_GENERATED_KEYS)과 getGeneratedKeys',
                    changed='prepareStatement에 생성 키 요청 인수 더하기', evidence='MySQL의 오류 줄과 PostgreSQL의 받은 번호 없음', lines=1, services=0),
    narration=[
        ('say', '새 회원이 받은 번호를 두 엔진에서 받아 오는 문제예요.', 'text:새 회원이 받은 번호를 두 엔진 모두에서 출력해야 해요.'),
        ('run',),
        ('say', 'MySQL은 오류, PostgreSQL은 받은 번호 없음이에요.', 'output'),
        ('say', '두 엔진 모두 번호를 요청하지 않아서예요.', 'text:JDBC는 생성 키(getGeneratedKeys)를 미리 요청한 INSERT에서만 돌려줘요.'),
        ('say', '드라이버마다 반응만 달랐던 거예요.', 'code:p.getGeneratedKeys()'),
        ('patch', KEY_BEFORE, KEY_AFTER, 'INSERT를 준비할 때 생성 키를 요청해요.'),
        ('run',),
        ('say', '이제 두 엔진 모두 park 번호 4가 나와요.', 'output'),
        ('say', '바로 뒤 가입자의 번호 5가 아니라 내 번호예요.', 'code:INSERT INTO member(name) VALUES (\'다음 회원\')'),
        ('say', C2, 'code:keys.getLong(1)'),
        ('submit',)],
    review={C2: 'MySQL 드라이버는 생성 키 열 이름이 GENERATED_KEY라서 getLong("id")가 실패해요. 기록된 오답(열 이름으로 읽기)이 MySQL에서 거절되는 것을 실행으로 확인해요.'},
    accepts=[([(KEY_AFTER, '"INSERT INTO member(name) VALUES (?)", new String[] {"id"})) {')],
              '돌려받을 열 이름을 배열로 넘겨도 두 드라이버가 생성 키를 돌려줘요.')],
    rejects=[([('keys.getLong(1)', 'keys.getLong("id")')],
              'MySQL 드라이버의 생성 키 열 이름은 id가 아니라서 열 이름으로 읽으면 실패해요.'),
             ([(KEY_READ, KEY_MAX)], 'MAX(id)는 바로 뒤에 가입한 다른 회원의 번호를 읽어요.')])

# ---------------------------------------------------------------- 3. 오류 코드
STATE = '''
    // 이름이 겹치면 안 되는(UNIQUE) 실험용 member 표예요.
    static void prepare(Connection c, String engine) throws SQLException {
        try (Statement s = c.createStatement()) {
            s.execute("DROP TABLE IF EXISTS member");
            s.execute("CREATE TABLE member(name VARCHAR(20) UNIQUE)");
        }
    }

    // 입력한 이름들을 차례로 저장하고, 규칙에 어긋난 이름은 거절해요.
    static String run(Connection c, String engine, String input) throws SQLException {
        List<String> results = new ArrayList<>();
        for (String name : input.split(" ")) {
            try (PreparedStatement p = c.prepareStatement("INSERT INTO member(name) VALUES (?)")) {
                p.setString(1, name);
                p.executeUpdate();
                results.add("저장 " + name);
            } catch (SQLException e) {
                // 제약 위반이면 이 이름만 거절하고 다음 이름으로 넘어가요. 다른 오류는 그대로 올려요.
                if ("23505".equals(e.getSQLState())) {
                    results.add("거절 " + name);
                } else {
                    throw e;
                }
            }
        }
        return String.join(", ", results);
    }
'''
STATE_BEFORE = 'if ("23505".equals(e.getSQLState())) {'
STATE_AFTER = ('// SQLSTATE의 앞 두 글자 23은 「제약 위반」 분류예요. 두 엔진이 같이 써요.\n'
               '                if (e.getSQLState().startsWith("23")) {')
S3_START = program(STATE)
S3_SOLUTION = S3_START.replace(STATE_BEFORE, STATE_AFTER)
C3 = '조심하세요. 모든 오류를 거절로 바꾸면 너무 긴 이름도 숨겨져요.'

S3 = step(
    slug='error-state', title='두 엔진의 중복 오류를 같은 거절로 처리하세요',
    objectives=['같은 제약 위반도 엔진마다 SQLSTATE 코드가 다르고, 앞 두 글자(분류)로 묶어 처리할 수 있다는 것을 확인해요.'],
    intro=['입력한 이름들을 차례로 저장해요. 이미 있는 이름은 UNIQUE 제약에 걸려요.',
           '제약에 걸린 이름은 「거절」로 적고 다음 이름으로 넘어가야 해요. 다른 오류는 숨기지 않아요.'],
    know='SQLSTATE는 SQL 표준 오류 코드예요. 앞 두 글자가 분류이고 23은 제약 위반이에요. '
         '중복 이름에 PostgreSQL은 23505를, MySQL은 23000을 보내요. 22001(값이 너무 김)처럼 다른 분류의 오류는 그대로 올려요.',
    todo=[TODO_RUN_BEFORE + ' 두 엔진의 줄을 비교하세요.',
          '`"23505".equals(e.getSQLState())`를 `e.getSQLState().startsWith("23")`으로 고치세요.',
          TODO_RUN_AFTER, TODO_SUBMIT],
    starter=S3_START, solution=S3_SOLUTION,
    tests=[('park lee park', both('저장 park, 저장 lee, 거절 park')),
           ('kim kim kim', both('저장 kim, 거절 kim, 거절 kim')),
           ('park abcdefghijklmnopqrstuvwxyz', both('오류 22001'))],
    success='중복 이름은 두 엔진 모두 거절로, 너무 긴 이름은 두 엔진 모두 오류 22001로 나와요.',
    complexity=dict(prior='SQLException과 UNIQUE 제약을 써 봤어요.', new='SQLSTATE 분류(23 = 제약 위반)',
                    changed='오류 코드 검사를 분류 검사로 바꾸기', evidence='MySQL의 오류 23000 줄과 PostgreSQL의 거절 줄', lines=1, services=0),
    narration=[
        ('say', '중복 이름을 두 엔진에서 똑같이 거절하는 문제예요.', 'text:제약에 걸린 이름은 「거절」로 적고 다음 이름으로 넘어가야 해요.'),
        ('run',),
        ('say', 'PostgreSQL은 거절 park인데, MySQL은 오류 23000이에요.', 'output'),
        ('say', '코드가 PostgreSQL의 23505만 보고 있거든요.', 'code:"23505".equals(e.getSQLState())'),
        ('say', '앞 두 글자 23은 두 엔진 모두 제약 위반이에요.', 'text:앞 두 글자가 분류이고 23은 제약 위반이에요.'),
        ('patch', STATE_BEFORE, STATE_AFTER, '오류 코드의 분류 23으로 묶어 검사해요.'),
        ('run',),
        ('say', '이제 두 엔진 모두 저장, 저장, 거절 순서예요.', 'output'),
        ('say', C3, 'code:throw e;'),
        ('submit',)],
    review={C3: '기록된 오답(모든 SQLException을 거절로 처리)은 22001 입력에서 거절을 출력해 실패해요. 오류를 삼키는 흔한 실수를 짚어요.'},
    accepts=[([(STATE_AFTER, 'if (Set.of("23000", "23505").contains(e.getSQLState())) {')],
              '두 엔진의 코드를 모두 적어도 같은 이름만 거절해요.')],
    rejects=[([(STATE_AFTER, 'if (e instanceof SQLIntegrityConstraintViolationException) {')],
              'PostgreSQL 드라이버는 이 예외 클래스를 쓰지 않아 중복이 오류로 남아요.'),
             ([(STATE_AFTER, 'if (true) {')], '모든 오류를 거절로 바꾸면 너무 긴 이름(22001)도 거절로 숨겨요.')])

# ---------------------------------------------------------------- 4. 경고
WARN = '''
    // 이 스텝은 표 없이 계산만 해요.
    static void prepare(Connection c, String engine) throws SQLException {
    }

    // 입력: 합계와 수량. DB가 나눈 단가를 받아요.
    static String run(Connection c, String engine, String input) throws SQLException {
        String[] n = input.split(" ");
        try (PreparedStatement p = c.prepareStatement("SELECT ? / ?")) {
            p.setInt(1, Integer.parseInt(n[0]));
            p.setInt(2, Integer.parseInt(n[1]));
            try (ResultSet r = p.executeQuery()) {
                r.next();
                int price = r.getInt(1);
                return "단가 " + price;
            }
        }
    }
'''
WARN_BEFORE = '                int price = r.getInt(1);\n'
WARN_AFTER = ('                int price = r.getInt(1);\n'
              '                // MySQL은 0으로 나누면 오류 대신 경고를 남기고 NULL을 돌려줘요.\n'
              '                // 경고(SQLWarning)는 문장에 붙어요. 있으면 오류처럼 던져요.\n'
              '                if (p.getWarnings() != null) throw p.getWarnings();\n')
S4_START = program(WARN)
S4_SOLUTION = S4_START.replace(WARN_BEFORE, WARN_AFTER)
C4 = '조심하세요. 경고는 ResultSet이 아니라 문장 p에서 읽어요.'

S4 = step(
    slug='warning-check', title='MySQL이 경고로 넘긴 0 나누기를 오류로 멈추세요',
    objectives=['MySQL은 일부 잘못된 계산을 오류 대신 경고(SQLWarning)와 NULL로 넘긴다는 것을 보고, 경고를 읽어 처리해요.'],
    intro=['합계를 수량으로 나눈 단가를 DB가 계산해요. 수량이 0이면 단가를 낼 수 없어요.',
           '수량이 0일 때 두 엔진 모두 단가 대신 오류를 내야 해요.'],
    know='PostgreSQL은 0으로 나누면 오류(22012)를 내요. MySQL은 결과를 NULL로 돌려주고 경고만 남겨요. '
         '`getInt`는 NULL을 0으로 읽어서 단가 0처럼 보여요. 경고는 `p.getWarnings()`로 읽어요. '
         '`SQLWarning`도 `SQLException`이라 그대로 던질 수 있어요.',
    todo=[TODO_RUN_BEFORE + ' 두 엔진의 줄을 비교하세요.',
          '`int price = r.getInt(1);` 다음 줄에 `if (p.getWarnings() != null) throw p.getWarnings();`를 쓰세요.',
          TODO_RUN_AFTER, TODO_SUBMIT],
    starter=S4_START, solution=S4_SOLUTION,
    tests=[('90 0', both('오류 22012')), ('100 4', both('단가 25')), ('0 0', both('오류 22012'))],
    success='수량이 0이면 두 엔진 모두 오류 22012, 아니면 같은 단가가 나와요.',
    complexity=dict(prior='SQLException과 SQLSTATE를 읽어 봤어요.', new='MySQL의 경고(SQLWarning)와 getWarnings',
                    changed='실행한 문장의 경고를 읽어 던지기', evidence='MySQL의 단가 0 줄과 PostgreSQL의 오류 22012 줄', lines=1, services=0),
    narration=[
        ('say', '수량이 0일 때 두 엔진 모두 멈추게 하는 문제예요.', 'text:수량이 0일 때 두 엔진 모두 단가 대신 오류를 내야 해요.'),
        ('run',),
        ('say', 'PostgreSQL은 오류 22012인데, MySQL은 단가 0이에요.', 'output'),
        ('say', 'MySQL은 NULL과 경고만 남겼고, getInt가 0으로 읽었어요.', 'code:int price = r.getInt(1);'),
        ('patch', WARN_BEFORE, WARN_AFTER, '문장 p에 경고가 있으면 오류처럼 던져요.'),
        ('run',),
        ('say', '이제 MySQL도 오류 22012예요. 경고의 코드도 같았어요.', 'output'),
        ('say', C4, 'code:if (p.getWarnings() != null)'),
        ('submit',)],
    review={C4: 'MySQL 드라이버에서 r.getWarnings()는 null이라 기록된 오답이 단가 0을 그대로 출력해 거절돼요. 경고가 붙는 곳을 헷갈리는 실수예요.'},
    accepts=[([(WARN_AFTER, WARN_BEFORE + '                SQLWarning warning = p.getWarnings();\n'
                                           '                if (warning != null) throw new SQLException(warning.getMessage(), warning.getSQLState());\n')],
              '경고의 메시지와 코드로 새 SQLException을 만들어 던져도 같아요.')],
    rejects=[([(WARN_AFTER, WARN_BEFORE + '                if (r.getWarnings() != null) throw r.getWarnings();\n')],
              'MySQL 드라이버는 이 경고를 ResultSet에 붙이지 않아 단가 0이 그대로 나와요.')])

# ---------------------------------------------------------------- 5. 격리 수준 기본값
ISO = '''
    // 실험용 account 표만 지우고 잔액 100인 행 하나로 다시 만들어요.
    static void prepare(Connection c, String engine) throws SQLException {
        try (Statement s = c.createStatement()) {
            s.execute("DROP TABLE IF EXISTS account");
            s.execute("CREATE TABLE account(id INT PRIMARY KEY, balance INT)");
            s.execute("INSERT INTO account VALUES (1, 100)");
        }
    }

    static int balance(Connection c) throws SQLException {
        try (ResultSet r = c.createStatement().executeQuery("SELECT balance FROM account WHERE id = 1")) {
            r.next();
            return r.getInt(1);
        }
    }

    // 입력: 다른 연결이 바꿀 잔액. 한 트랜잭션에서 잔액을 두 번 읽어요.
    static String run(Connection c, String engine, String input) throws SQLException {
        try (Connection other = open(engine)) {
            c.setAutoCommit(false);
            int first = balance(c);
            // 그 사이 다른 연결이 잔액을 바꾸고 바로 확정해요.
            other.createStatement().executeUpdate("UPDATE account SET balance = " + input + " WHERE id = 1");
            int again = balance(c);
            c.commit();
            return "첫 조회 " + first + ", 다시 조회 " + again;
        }
    }
'''
ISO_BEFORE = '            c.setAutoCommit(false);\n'
ISO_AFTER = ('            // 기본값에 맡기지 않고, 트랜잭션을 시작하기 전에 격리 수준을 정해요.\n'
             '            c.setTransactionIsolation(Connection.TRANSACTION_REPEATABLE_READ);\n'
             '            c.setAutoCommit(false);\n')
S5_START = program(ISO)
S5_SOLUTION = S5_START.replace(ISO_BEFORE, ISO_AFTER)
C5 = '조심하세요. 첫 조회 뒤에 바꾸면 PostgreSQL은 오류를 내요.'

S5 = step(
    slug='isolation-default', title='두 엔진의 격리 수준을 직접 정해 같은 잔액을 다시 읽으세요',
    objectives=['격리 수준의 기본값이 MySQL(REPEATABLE READ)과 PostgreSQL(READ COMMITTED)에서 달라, 기본값에 기대면 결과가 갈린다는 것을 확인해요.'],
    intro=['한 트랜잭션에서 잔액을 읽고, 그 사이 다른 연결이 잔액을 바꿔 확정한 뒤, 다시 읽어요.',
           '한 트랜잭션 안에서는 두 엔진 모두 두 조회가 같은 잔액이어야 해요.'],
    know='격리 수준의 기본값은 MySQL이 REPEATABLE READ, PostgreSQL이 READ COMMITTED예요. '
         '`setTransactionIsolation`으로 트랜잭션을 시작하기 전에 직접 정하세요. 격리 수준의 뜻은 격리·잠금 수업에서 다뤘어요.',
    todo=[TODO_RUN_BEFORE + ' 두 엔진의 줄을 비교하세요.',
          '`c.setAutoCommit(false);` 앞 줄에 `c.setTransactionIsolation(Connection.TRANSACTION_REPEATABLE_READ);`를 쓰세요.',
          TODO_RUN_AFTER, TODO_SUBMIT],
    starter=S5_START, solution=S5_SOLUTION,
    tests=[('150', both('첫 조회 100, 다시 조회 100')), ('80', both('첫 조회 100, 다시 조회 100'))],
    success='다른 연결이 바꿔도 두 엔진 모두 한 트랜잭션 안에서 100을 두 번 읽어요.',
    complexity=dict(prior='격리 수준과 두 연결 실험을 격리·잠금 수업에서 해 봤어요.', new='엔진마다 다른 격리 수준 기본값',
                    changed='트랜잭션 시작 전에 격리 수준을 정하기', evidence='MySQL과 PostgreSQL의 다시 조회 값', lines=1, services=0),
    narration=[
        ('say', '한 트랜잭션에서 두 번 읽은 잔액을 비교하는 문제예요.', 'text:한 트랜잭션 안에서는 두 엔진 모두 두 조회가 같은 잔액이어야 해요.'),
        ('run',),
        ('say', 'MySQL은 100, 100인데 PostgreSQL은 100, 150이에요.', 'output'),
        ('say', '격리 수준을 정하지 않아 엔진의 기본값을 썼거든요.', 'text:격리 수준의 기본값은 MySQL이 REPEATABLE READ'),
        ('patch', ISO_BEFORE, ISO_AFTER, '트랜잭션을 시작하기 전에 격리 수준을 직접 정해요.'),
        ('run',),
        ('say', '이제 두 엔진 모두 100을 두 번 읽어요.', 'output'),
        ('say', C5, 'code:c.setTransactionIsolation(Connection.TRANSACTION_REPEATABLE_READ);'),
        ('submit',)],
    review={C5: '기록된 오답(첫 조회 뒤에 격리 수준 설정)은 PostgreSQL에서 오류 25001로 거절돼요. MySQL은 다음 트랜잭션에 적용해 오류 없이 넘어가므로 한 엔진만 보고 놓치기 쉬워요.'},
    accepts=[([(ISO_AFTER, '            c.setAutoCommit(false);\n'
                            '            c.createStatement().execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ");\n')],
              '트랜잭션의 첫 문장으로 SET TRANSACTION을 보내도 두 엔진이 같은 격리 수준을 써요.')],
    rejects=[([(ISO_AFTER, '            c.setTransactionIsolation(Connection.TRANSACTION_READ_COMMITTED);\n            c.setAutoCommit(false);\n')],
              'READ COMMITTED로 맞추면 MySQL도 바뀐 잔액을 다시 읽어요.'),
             ([(ISO_AFTER, ISO_BEFORE), ('            int first = balance(c);\n',
                '            int first = balance(c);\n            c.setTransactionIsolation(Connection.TRANSACTION_REPEATABLE_READ);\n')],
              '트랜잭션 중간에 격리 수준을 바꾸면 PostgreSQL은 오류 25001을 내요.')])

# ---------------------------------------------------------------- 6. 도전: 가입 처리
SIGNUP = '''
    // 이름이 겹치면 안 되는 회원 표예요. 자동 번호 문법만 엔진별로 골라요.
    static void prepare(Connection c, String engine) throws SQLException {
        String id = engine.equals("MySQL") ? "INT AUTO_INCREMENT" : "INT GENERATED ALWAYS AS IDENTITY";
        try (Statement s = c.createStatement()) {
            s.execute("DROP TABLE IF EXISTS member");
            s.execute("CREATE TABLE member(id " + id + " PRIMARY KEY, name VARCHAR(20) UNIQUE)");
        }
    }

    // 입력한 이름을 차례로 가입시켜요. 가입하면 받은 번호를, 이름이 겹치면 거절을 적어요.
    static String run(Connection c, String engine, String input) throws SQLException {
        List<String> results = new ArrayList<>();
        for (String name : input.split(" ")) {
            try (PreparedStatement p = c.prepareStatement(
                    "INSERT INTO member(name) VALUES (?)")) {
                p.setString(1, name);
                p.executeUpdate();
                try (ResultSet keys = p.getGeneratedKeys()) {
                    keys.next();
                    results.add(name + " " + keys.getLong(1) + "번");
                }
            } catch (SQLException e) {
                if ("23505".equals(e.getSQLState())) {
                    results.add("거절 " + name);
                } else {
                    throw e;
                }
            }
        }
        return String.join(", ", results);
    }
'''
FIX6A = ('                    "INSERT INTO member(name) VALUES (?)")) {',
         '                    // 생성 키를 돌려 달라고 미리 말해 둬요.\n'
         '                    "INSERT INTO member(name) VALUES (?)", Statement.RETURN_GENERATED_KEYS)) {')
FIX6B = ('                if ("23505".equals(e.getSQLState())) {',
         '                // 23은 두 엔진이 함께 쓰는 「제약 위반」 분류예요.\n'
         '                if (e.getSQLState().startsWith("23")) {')
S6_START = program(SIGNUP)
S6_SOLUTION = S6_START.replace(*FIX6A).replace(*FIX6B)
C6 = '조심하세요. 거절된 가입도 번호 하나를 써 버려요.'

S6 = step(
    slug='signup-challenge', title='두 엔진에서 가입 번호와 중복 거절을 함께 처리하세요',
    objectives=['생성 키 요청과 SQLSTATE 분류를 한 가입 흐름에 함께 적용해 두 엔진이 같은 결과를 내게 해요.'],
    intro=['도전 문제예요. 입력한 이름을 차례로 가입시켜요. 가입하면 받은 번호를, 이름이 겹치면 거절을 적어요.',
           '두 엔진의 줄이 같아야 해요. 준비 코드에는 앞에서 본 엔진 차이가 두 군데 숨어 있어요.'],
    know='생성 키는 요청한 INSERT에서만 받아요. 제약 위반은 SQLSTATE 앞 두 글자 23으로 묶어요. '
         '거절된 INSERT도 자동 번호를 하나 써요. 그래서 번호에 빈칸이 생겨요.',
    todo=[TODO_RUN_BEFORE + ' 두 엔진의 줄을 비교하세요.',
          'MySQL 줄의 오류가 사라지도록 생성 키를 요청하세요.',
          '두 엔진 모두 겹친 이름을 거절로 적게 오류 검사를 고치세요.',
          TODO_RUN_AFTER, TODO_SUBMIT],
    starter=S6_START, solution=S6_SOLUTION,
    tests=[('park lee park kim', both('park 1번, lee 2번, 거절 park, kim 4번')),
           ('a b c', both('a 1번, b 2번, c 3번')),
           ('x x x y', both('x 1번, 거절 x, 거절 x, y 4번')),
           ('park abcdefghijklmnopqrstuvwxyz', both('오류 22001'))],
    success='번호와 거절이 두 엔진에서 같은 줄로 나와요.',
    complexity=dict(prior='생성 키 요청과 SQLSTATE 분류를 이 수업에서 했어요.', new=None,
                    changed='생성 키 요청과 제약 위반 분류 검사를 함께 고치기', evidence='두 엔진의 가입 결과 줄', lines=2, services=0),
    narration=[
        ('say', '가입 번호와 중복 거절을 두 엔진에서 맞추는 도전이에요.', 'text:두 엔진의 줄이 같아야 해요.'),
        ('run',),
        ('say', 'MySQL은 오류이고, PostgreSQL도 첫 가입에서 멈췄어요.', 'output'),
        ('say', '번호를 요청하지 않아 생성 키가 비어 있거든요.', 'code:"INSERT INTO member(name) VALUES (?)")) {'),
        ('patch', *FIX6A, '생성 키를 요청해요.'),
        ('run',),
        ('say', 'PostgreSQL은 맞았는데 MySQL은 오류 23000이에요.', 'output'),
        ('patch', *FIX6B, '제약 위반을 분류 23으로 묶어요.'),
        ('run',),
        ('say', '두 엔진 모두 park 1번, lee 2번, 거절, kim 4번이에요.', 'output'),
        ('say', C6, 'text:거절된 INSERT도 자동 번호를 하나 써요.'),
        ('submit',)],
    review={C6: '실제 두 엔진에서 거절된 park가 3번을 써서 kim이 4번을 받아요. 번호를 가입자 수로 읽는 흔한 오해를 실제 출력으로 짚어요.'},
    accepts=[([(FIX6B[1], '                if (Set.of("23000", "23505").contains(e.getSQLState())) {')],
              '두 엔진의 제약 위반 코드를 모두 적어도 같아요.')],
    rejects=[([(FIX6B[1], FIX6B[0])], 'MySQL은 중복 이름이 23000이라 오류로 남아요.'),
             ([(FIX6A[1], FIX6A[0])], '생성 키를 요청하지 않으면 MySQL은 오류, PostgreSQL은 빈 결과예요.'),
             ([(FIX6B[1], '                if (true) {')], '모든 오류를 거절로 바꾸면 너무 긴 이름(22001)도 숨겨요.')])

SOURCES = [
    ('https://dev.mysql.com/doc/refman/8.4/en/charset-collation-names.html',
     'MySQL 8.4의 기본 utf8mb4 콜레이션(utf8mb4_0900_ai_ci)은 대소문자를 가리지 않아요(_ci).',
     '공식 문서예요. Kim·kim·KIM 세기를 MySQL 8.4.13과 PostgreSQL 18.6에서 실행해 확인해요.'),
    ('https://dev.mysql.com/doc/connector-j/en/connector-j-usagenotes-last-insert-id.html',
     'Connector/J는 RETURN_GENERATED_KEYS로 요청한 문장에서 getGeneratedKeys로 자동 증가 값을 돌려줘요.',
     '공식 문서예요. 요청하지 않으면 「Generated keys not requested」 오류가 나는 것을 Connector/J 26.10.0으로 확인해요.'),
    ('https://www.postgresql.org/docs/18/errcodes-appendix.html',
     'SQLSTATE의 앞 두 글자는 분류이고, 23은 무결성 제약 위반(23505 unique_violation), 22012는 0으로 나누기예요.',
     '공식 문서예요. MySQL의 중복 이름은 23000, 0 나누기 경고는 22012로 오는 것을 실행으로 확인해요.'),
    ('https://dev.mysql.com/doc/refman/8.4/en/innodb-transaction-isolation-levels.html',
     'InnoDB의 기본 격리 수준은 REPEATABLE READ예요. PostgreSQL의 기본은 READ COMMITTED예요(postgresql.org/docs/18/transaction-iso.html).',
     '공식 문서예요. 같은 두 연결 실험에서 다시 조회 값이 갈리는 것을 실행으로 확인해요.'),
]

LESSON = dict(
    key='sql-engine-differences', folder='sql_engine_differences', pilot='엔', revision=1,
    category='db', category_title='DB', track=None,
    category_evidence='실제 MySQL 8.4와 PostgreSQL 18에 같은 SQL·JDBC 코드를 보내 엔진마다 다른 결과를 비교하는 DB 수업이에요.',
    track_evidence='트랙 없음: 새 수업의 트랙(필수·고급)은 사용자 승인 없이 정하지 않아요.',
    added_on=ADDED_ON, approval=APPROVAL,
    origin='이슈 #28(#10 분할, 2026-12-06 오너 위임 결정)으로 새로 만든 DB 마무리 선택 수업. 옛 초안(mysql-differences)은 원본이 없어 쓰지 않았어요.',
    decided_by='오너 위임: 2026-12-06 #10 분할 계획 결정(배치는 작성자 판단)',
    after='docker-compose-db',
    sequence_rationale=('db_engine_rationale',
                        'DB 마무리 수업(sql-engine-differences, sql-version-retry)은 Compose·DB(docker-compose-db) 뒤, 클라우드 앞에 둔다. '
                        '선수는 MySQL 제약, JDBC, 격리·잠금 수업이다. 공통 SQL은 다시 가르치지 않고 엔진 차이와 버전 열·재시도만 다룬다(2026-12-07 #28). '
                        '기존 수업의 상대 순서와 선수 관계는 유지한다.'),
    title='같은 SQL, 다른 엔진 · MySQL과 PostgreSQL이 다르게 답해요',
    audience='SQL·JDBC·트랜잭션을 한 엔진에서 써 봤고, 같은 코드를 다른 엔진에 옮길 때 무엇이 달라지는지 알고 싶은 학습자',
    prerequisites=['MySQL에서 표와 제약(NOT NULL·UNIQUE)을 실행해 봤어요(MySQL 제약 수업).',
                   'JDBC의 Connection·PreparedStatement·ResultSet과 SQLException을 써 봤어요(JDBC 수업).',
                   '격리 수준과 두 연결 실험을 해 봤어요(격리·잠금 수업). Docker Desktop을 켤 수 있어요.'],
    objectives=['같은 SQL·JDBC 코드가 MySQL과 PostgreSQL에서 다른 답을 내는 지점(문자열 비교, 생성 키, 오류 코드, 경고, 격리 기본값)을 실제 두 엔진의 출력으로 비교해요.',
                '엔진의 기본값에 기대지 않고 코드에서 규칙을 명시해 두 엔진이 같은 결과를 내게 해요.'],
    scope=['문자열 비교의 대소문자(콜레이션)와 LOWER, getGeneratedKeys와 RETURN_GENERATED_KEYS(MySQL Connector/J 첫 사용), '
           'SQLSTATE 분류(23 제약 위반)와 엔진별 코드, MySQL의 경고(SQLWarning)와 0 나누기, 격리 수준 기본값과 setTransactionIsolation'],
    out_of_scope=['공통 SQL 문법 반복(SELECT·JOIN·집계는 앞 수업)', 'MySQL 프로시저·함수·트리거, PL/pgSQL·RLS·Supabase',
                  'SQL 모드 설정과 서버 설정 변경', 'ORM(JPA)'],
    sources=SOURCES,
    description='같은 Java 코드가 MySQL과 PostgreSQL에 차례로 접속해 같은 일을 해요. 두 엔진의 줄이 갈리는 곳을 찾아 코드에서 규칙을 명시해요.',
    brief=('문자열 비교, 생성 키, 오류 코드(SQLSTATE), 경고, 격리 기본값이 엔진마다 어떻게 다른지 실제 두 엔진으로 비교해요.',
           '가입 번호와 중복 거절을 두 엔진에서 같은 결과로 처리하세요.',
           ['같은 SQL도 엔진의 기본 규칙이 달라요.', '드라이버마다 오류·경고를 다르게 알려 줘요.', '기본값에 기대지 말고 코드에서 정해요.'],
           '실제 MySQL 8.4와 PostgreSQL 18을 함께 띄우고, JDBC 드라이버 두 개(mysql-connector-j, postgresql-jdbc)로 접속해요. PC에는 자동 배정한 루프백 포트만 열어요.',
           'MySQL에서 잘 돌던 코드가 PostgreSQL에서는 왜 다른 답을 낼까요?'),
    representative=dict(slug='signup-challenge', expected_action='생성 키를 요청하고, 제약 위반을 SQLSTATE 분류로 검사해요.',
                        acceptance='여러 입력에서 두 엔진의 가입 번호·거절·오류 줄이 기대 출력과 같아야 해요.',
                        reset='앱 소유의 새 실습 DB 두 개에서 시작해요. 준비 코드가 실험용 표만 다시 만들어요.',
                        narration='MySQL 오류와 PostgreSQL의 멈춤을 보고 생성 키를 요청한 뒤, MySQL의 23000을 분류로 묶어요.'),
    grading=['실제 MySQL 8.4·PostgreSQL 18과 앱 채점기로 정답·준비 코드·오답을 실행해요.',
             '두 엔진의 출력 줄을 따로 비교해요. 한 엔진만 맞춘 코드는 통과하지 못해요.',
             '여러 입력과 동등한 다른 풀이를 비교해요.'],
    reset=['실행마다 준비 코드가 실험용 표만 지우고 다시 만들어요.', '제출 검사는 별도 실습 DB에서 해요.',
           '수업을 나갈 때 앱 소유 컨테이너를 정리해요. 사용자의 기존 DB·컨테이너와 학습 진도는 지우지 않아요.'],
    narration_policy=['수정 전 실행 → 두 엔진의 줄 비교 → 고칠 한 곳 → 다시 실행해 비교해요.',
                      '「조심하세요」는 그 스텝에서 한 엔진만 보고 하기 쉬운 실수에만 써요.'],
    verification=['실제 두 엔진의 출력과 오류 코드를 확인해요.', '준비 코드 실패·정답 통과·오답 거부·다른 정답 허용을 확인해요(tests/lesson-cases).'],
    learning_strategy='각 스텝은 먼저 실행해 두 엔진의 줄이 갈리는 곳을 봐요. 원인이 된 기본값을 찾은 뒤 표시한 한 곳만 고치고 다시 실행해요.',
    chapters=[
        dict(title='두 엔진에 같은 코드를 보내요', objectives=['같은 코드가 두 엔진에서 다른 답을 내는 지점을 찾아 코드에서 규칙을 명시해요.'],
             units=[
                 dict(title='값을 비교하고 번호를 받아요', objectives=['문자열 비교와 생성 키가 엔진·드라이버마다 다르게 동작하는 것을 보고 맞춰요.'],
                      premise='같은 Main.java가 MySQL과 PostgreSQL에 차례로 접속해요. 줄 앞의 엔진 이름이 어느 엔진의 결과인지 알려 줘요.',
                      steps=[S1, S2]),
                 dict(title='오류와 경고를 읽어요', objectives=['같은 실패를 엔진마다 다른 코드·경고로 알려 주는 것을 보고 같은 처리로 묶어요.'],
                      premise='두 엔진에 같은 입력을 보내고, 엔진이 거절하면 SQLSTATE를 출력해요.',
                      steps=[S3, S4]),
                 dict(title='기본값에 기대지 않아요', objectives=['격리 수준의 기본값 차이를 보고, 앞의 차이를 한 가입 흐름에 함께 적용해요.'],
                      premise='엔진의 기본값은 다를 수 있어요. 필요한 규칙은 코드에 적어요.',
                      steps=[S5, S6]),
             ]),
    ],
)
LESSON.update(
    release={'at': '2026-12-07T09:00:00Z', 'summary': '엔진 차이 수업을 추가했어요.',
             'reason': '이슈 #28(#10 분할)로 같은 SQL·JDBC 코드가 MySQL과 PostgreSQL에서 다르게 답하는 지점을 다루는 DB 마무리 선택 수업을 만들었어요.',
             'details': ['문자열 비교, 생성 키, SQLSTATE, MySQL 경고, 격리 기본값을 6단계로 다뤄요.',
                         '실제 MySQL 8.4·PostgreSQL 18과 mysql-connector-j·postgresql-jdbc 묶음으로 채점해요. MySQL Connector/J 묶음을 지원하는 플레이어(v0.1.0-build.203 이상)가 필요해요.',
                         '기존 수업의 순서·문제·학습 기록은 그대로예요. 새 수업은 Compose·DB 수업 다음에 연결해요.']},
    openings=['이 수업에서는 같은 SQL이 엔진마다 다르게 답하는 곳을 찾아요.',
              '한 코드가 두 엔진에 차례로 접속해요. 줄이 갈리면 원인이 된 기본값을 찾아 코드에서 규칙을 정해요.'],
    sequence_prerequisites=['sql-tables-constraints', 'java-jdbc', 'sql-isolation-locks', 'docker-compose-db'],
    challenge_reason='생성 키 요청과 SQLSTATE 분류를 한 가입 흐름에 함께 고쳐 두 엔진이 같은 번호·거절을 내게 하는 마지막 문제를 실제 두 엔진 출력으로 채점해요.')
