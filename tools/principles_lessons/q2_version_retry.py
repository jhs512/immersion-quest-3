"""Q2 DB 마무리 B(이슈 #28): 버전 열 조건부 UPDATE와 영향 행 수 → 다시 읽고 재시도 → PostgreSQL 직렬화 실패(40001) 재시도.

JPA @Version(#26)의 선행 원리를 SQL·JDBC만으로 다뤄요. 두 연결의 실행 순서는 준비 코드가 고정해요
(스레드·sleep 없음). 실제 PostgreSQL 18과 `postgresql-jdbc` 묶음으로 채점해요.
"""
from common import TODO_RUN_BEFORE, TODO_RUN_AFTER, TODO_SUBMIT
from sql_lab import PG
from q1_engine_differences import ADDED_ON, APPROVAL

START = '이 스텝은 제공된 준비 코드에서 시작해요. 연결 두 개가 정해진 순서로 같은 행을 다뤄요.'
COMPOSE = f'''services:
  db:
    image: {PG}
    environment:
      POSTGRES_PASSWORD: lab
      POSTGRES_DB: lab
    tmpfs: [/var/lib/postgresql]
    ports: ["127.0.0.1::5432"]
    healthcheck:
      test: ["CMD", "pg_isready", "-h", "127.0.0.1", "-U", "postgres", "-d", "lab"]
      interval: 1s
      timeout: 1s
      retries: 60
'''
SCRIPT = '''# 제공 실습: PostgreSQL을 띄우고 Main.java가 연결 두 개로 접속해요.
set -e
docker compose up -d --wait db >/dev/null 2>&1
export MQ3_DB_URL="jdbc:postgresql://$(docker compose port db 5432)/lab"
"$MQ3_JAVA" -Dstdout.encoding=UTF-8 -Dstderr.encoding=UTF-8 --class-path "$MQ3_CLASSPATH" Main.java
'''


def step(**fields):
    fields.setdefault('language', 'docker')
    fields.setdefault('docker_images', [PG])
    fields.setdefault('libraries', ['postgresql-jdbc'])
    fields.setdefault('entry_file', 'Main.java')
    fields.setdefault('files', {'compose.yaml': COMPOSE, 'lab.sh': SCRIPT})
    fields.setdefault('start', START)
    return fields


MEMO_HEAD = '''import java.sql.*;
import java.util.*;

class Main {
    static Connection open() throws SQLException {
        return DriverManager.getConnection(System.getenv("MQ3_DB_URL"), "postgres", "lab");
    }

    // 메모 내용과 그때의 버전을 함께 읽어 둬요.
    record Memo(String body, int version) {}

    static Memo read(Connection c) throws SQLException {
        try (ResultSet r = c.createStatement().executeQuery("SELECT body, version FROM memo WHERE id = 1")) {
            r.next();
            return new Memo(r.getString(1), r.getInt(2));
        }
    }

    // 실험용 memo 표만 지우고, 입력한 버전의 메모 한 줄로 다시 만들어요.
    static void prepare(Connection c, int version) throws SQLException {
        try (Statement s = c.createStatement()) {
            s.execute("DROP TABLE IF EXISTS memo");
            s.execute("CREATE TABLE memo(id INT PRIMARY KEY, body VARCHAR(200), version INT)");
            s.execute("INSERT INTO memo VALUES (1, '달걀', " + version + ")");
        }
    }

    // 읽어 둔 메모 뒤에 항목을 붙여 저장하고, 바뀐 행 수를 돌려줘요.
    static int save(Connection c, Memo seen, String item) throws SQLException {
        try (PreparedStatement p = c.prepareStatement(
'''
SAVE_PLAIN = '''                "UPDATE memo SET body = ?, version = version + 1 WHERE id = 1")) {
            p.setString(1, seen.body() + "," + item);
            return p.executeUpdate();
        }
    }
'''
SAVE_CHECKED = '''                // 내가 읽은 버전일 때만 바꿔요. 그사이 누가 고쳤으면 0행이 바뀌어요.
                "UPDATE memo SET body = ?, version = version + 1 WHERE id = 1 AND version = ?")) {
            p.setString(1, seen.body() + "," + item);
            p.setInt(2, seen.version());
            return p.executeUpdate();
        }
    }
'''
MEMO_INPUT = '''
    public static void main(String[] args) throws Exception {
        // 입력: A가 붙일 항목, B가 붙일 항목, 메모의 처음 버전.
        String[] in = new Scanner(System.in).nextLine().trim().split(" ");
        try (Connection a = open(); Connection b = open()) {
            prepare(a, Integer.parseInt(in[2]));
            // A와 B가 같은 메모를 열어 둬요.
            Memo seenByA = read(a);
            Memo seenByB = read(b);
'''
MEMO_END = '''            Memo now = read(a);
            System.out.println("메모 " + now.body() + " (버전 " + now.version() + ")");
        }
    }
}
'''

# ---------------------------------------------------------------- 1. 버전 조건
B1_MAIN = '''            System.out.println("A 저장 " + save(a, seenByA, in[0]) + "행");
            System.out.println("B 저장 " + save(b, seenByB, in[1]) + "행");
'''
S1_START = MEMO_HEAD + SAVE_PLAIN + MEMO_INPUT + B1_MAIN + MEMO_END
S1_SOLUTION = MEMO_HEAD + SAVE_CHECKED + MEMO_INPUT + B1_MAIN + MEMO_END
FIX1A = ('                "UPDATE memo SET body = ?, version = version + 1 WHERE id = 1")) {',
         '                // 내가 읽은 버전일 때만 바꿔요. 그사이 누가 고쳤으면 0행이 바뀌어요.\n'
         '                "UPDATE memo SET body = ?, version = version + 1 WHERE id = 1 AND version = ?")) {')
FIX1B = ('            p.setString(1, seen.body() + "," + item);\n            return p.executeUpdate();',
         '            p.setString(1, seen.body() + "," + item);\n            p.setInt(2, seen.version());\n            return p.executeUpdate();')
assert S1_START.replace(*FIX1A).replace(*FIX1B) == S1_SOLUTION
C1 = '조심하세요. 저장 직전에 버전을 다시 읽으면 충돌을 놓쳐요.'

S1 = step(
    slug='version-condition', title='읽은 버전일 때만 메모를 바꾸게 하세요',
    objectives=['UPDATE에 읽어 둔 버전을 조건으로 붙이면, 그사이 다른 사람이 고친 행은 바뀌지 않는다는 것(덮어쓰기 감지)을 확인해요.'],
    intro=['A와 B가 같은 장보기 메모(달걀)를 열어 뒀어요. A가 먼저 항목을 붙여 저장하고, 이어서 B가 저장해요.',
           'B가 A의 항목을 지우고 덮어쓰면 안 돼요. 메모에는 버전 열이 있고, 저장할 때마다 1씩 올라가요.'],
    know='버전 열(version)은 행이 몇 번 바뀌었는지 세요. 저장할 때 `WHERE ... AND version = ?`에 내가 읽은 버전을 넣으면, '
         '그사이 다른 사람이 저장해 버전이 올라간 행은 조건에 맞지 않아 0행이 바뀌어요. `executeUpdate`가 그 행 수를 돌려줘요.',
    todo=[TODO_RUN_BEFORE + ' A와 B의 저장 행 수와 메모를 확인하세요.',
          'UPDATE의 WHERE 끝에 `AND version = ?`를 붙이세요.',
          '`p.setInt(2, seen.version());`로 읽어 둔 버전을 넘기세요.',
          TODO_RUN_AFTER, TODO_SUBMIT],
    starter=S1_START, solution=S1_SOLUTION,
    tests=[('우유 빵 1', 'A 저장 1행\nB 저장 0행\n메모 달걀,우유 (버전 2)'),
           ('사과 배 7', 'A 저장 1행\nB 저장 0행\n메모 달걀,사과 (버전 8)')],
    success='B의 옛 버전 저장은 0행으로 끝나고 A의 항목이 남아요.',
    complexity=dict(prior='UPDATE·WHERE와 JDBC PreparedStatement, 갱신 손실을 격리·잠금 수업에서 봤어요.', new='버전 열 조건부 UPDATE',
                    changed='UPDATE에 읽은 버전 조건 붙이기', evidence='B의 저장 행 수와 최종 메모', lines=2, services=0),
    narration=[
        ('say', '같은 메모를 연 두 사람이 차례로 저장하는 문제예요.', 'text:A와 B가 같은 장보기 메모(달걀)를 열어 뒀어요.'),
        ('run',),
        ('say', '둘 다 1행을 바꿨고, 메모에서 우유가 사라졌어요.', 'output'),
        ('say', 'B가 옛 내용에 빵을 붙여 A의 우유를 덮었거든요.', 'code:version = version + 1 WHERE id = 1")) {'),
        ('patch', *FIX1A, '읽어 둔 버전일 때만 바꾸도록 조건을 붙여요.'),
        ('patch', *FIX1B, '읽어 둔 버전을 두 번째 물음표에 넘겨요.'),
        ('run',),
        ('say', 'B는 0행이고, 메모에 우유가 남았어요. 버전은 2예요.', 'output'),
        ('say', C1, 'code:p.setInt(2, seen.version());'),
        ('submit',)],
    review={C1: '기록된 오답(저장 직전에 read(c)로 버전을 다시 읽어 넘기기)은 B가 최신 버전과 맞아 A의 우유를 덮어써 거절돼요. 버전을 「지금 값」으로 착각하는 흔한 실수예요.'},
    accepts=[([('WHERE id = 1 AND version = ?")) {', 'WHERE version = ? AND id = 1")) {')],
              '조건의 순서를 바꿔도 같은 행만 바꿔요.')],
    rejects=[([('p.setInt(2, seen.version());', 'p.setInt(2, read(c).version());')],
              '저장 직전에 다시 읽은 버전은 언제나 맞아서 B가 A의 항목을 덮어써요.'),
             ([('AND version = ?")) {', 'AND version = 1")) {'), ('            p.setInt(2, seen.version());\n', '')],
              '버전을 1로 고정하면 처음 버전이 7인 메모를 A도 저장하지 못해요.')])

# ---------------------------------------------------------------- 2. 영향 행 수
B2_MAIN_START = '''            if (!in[0].equals("-")) {
                save(a, seenByA, in[0]);
                System.out.println("A 저장했어요");
            }
            int rows = save(b, seenByB, in[1]);
            System.out.println("B 저장했어요");
'''
FIX2 = ('            System.out.println("B 저장했어요");',
        '            // 충돌이어도 예외는 나지 않아요. 바뀐 행 수로 판단해요.\n'
        '            System.out.println(rows == 1 ? "B 저장했어요" : "B 충돌: 다시 읽어야 해요");')
INPUT2 = MEMO_INPUT.replace('// 입력: A가 붙일 항목,', '// 입력: A가 붙일 항목(-이면 A는 저장하지 않아요),')
S2_START = MEMO_HEAD + SAVE_CHECKED + INPUT2 + B2_MAIN_START + MEMO_END
S2_SOLUTION = S2_START.replace(*FIX2)
C2 = '조심하세요. 충돌은 예외가 아니에요. catch로는 못 잡아요.'

S2 = step(
    slug='affected-rows', title='B의 저장이 0행이면 충돌을 알리세요',
    objectives=['버전 조건에 걸린 저장은 예외 없이 0행으로 끝나므로, executeUpdate가 돌려준 행 수로 충돌을 판단해요.'],
    intro=['이제 저장은 버전 조건을 써요. 그런데 화면에는 B도 「저장했어요」라고 나와요.',
           '입력의 첫 항목이 -이면 A는 저장하지 않아요. B의 저장이 실제로 바뀌었을 때만 「저장했어요」를 보여야 해요.'],
    know='`executeUpdate`는 바뀐 행 수를 돌려줘요. 버전 조건에 맞지 않은 UPDATE는 오류가 아니라 0행이에요. '
         '그래서 예외를 기다리지 말고 돌려받은 수를 확인해야 해요.',
    todo=[TODO_RUN_BEFORE + ' B의 줄과 최종 메모를 비교하세요.',
          '`System.out.println("B 저장했어요");`를 `rows`가 1이면 「B 저장했어요」, 아니면 「B 충돌: 다시 읽어야 해요」를 출력하게 고치세요.',
          TODO_RUN_AFTER, TODO_SUBMIT],
    starter=S2_START, solution=S2_SOLUTION,
    tests=[('우유 빵 1', 'A 저장했어요\nB 충돌: 다시 읽어야 해요\n메모 달걀,우유 (버전 2)'),
           ('- 빵 3', 'B 저장했어요\n메모 달걀,빵 (버전 4)'),
           ('사과 배 5', 'A 저장했어요\nB 충돌: 다시 읽어야 해요\n메모 달걀,사과 (버전 6)')],
    success='A가 먼저 고쳤으면 충돌을, 아니면 저장을 알려요.',
    complexity=dict(prior='버전 조건 UPDATE를 앞 스텝에서 썼어요.', new='영향 행 수(executeUpdate의 반환값)로 충돌 판단',
                    changed='B의 결과 메시지를 행 수로 고르기', evidence='B의 메시지와 최종 메모의 차이', lines=1, services=0),
    narration=[
        ('say', 'B의 저장이 실제로 됐는지 알려 주는 문제예요.', 'text:B의 저장이 실제로 바뀌었을 때만 「저장했어요」를 보여야 해요.'),
        ('run',),
        ('say', 'B는 저장했다는데, 메모에 빵이 없어요.', 'output'),
        ('say', '돌려받은 rows를 쓰지 않고 있거든요.', 'code:int rows = save(b, seenByB, in[1]);'),
        ('patch', *FIX2, '바뀐 행 수가 1일 때만 저장했다고 말해요.'),
        ('run',),
        ('say', '이제 B 충돌이 보이고, 메모는 달걀, 우유예요.', 'output'),
        ('say', C2, 'text:버전 조건에 맞지 않은 UPDATE는 오류가 아니라 0행이에요.'),
        ('submit',)],
    review={C2: '기록된 오답(try/catch SQLException으로 충돌을 잡기)은 예외가 나지 않아 「B 저장했어요」를 출력해 거절돼요. 낙관적 잠금 충돌을 예외로 기대하는 흔한 오해예요.'},
    accepts=[([(FIX2[1], '            System.out.println(rows > 0 ? "B 저장했어요" : "B 충돌: 다시 읽어야 해요");')],
              '0보다 크면 저장으로 봐도 같아요.')],
    rejects=[([('            int rows = save(b, seenByB, in[1]);\n' + FIX2[1],
                '            try {\n'
                '                save(b, seenByB, in[1]);\n'
                '                System.out.println("B 저장했어요");\n'
                '            } catch (SQLException e) {\n'
                '                System.out.println("B 충돌: 다시 읽어야 해요");\n'
                '            }')],
              '버전 충돌은 예외가 아니라 0행이라 catch에 들어가지 않아요.'),
             ([(FIX2[1], '            System.out.println("B 충돌: 다시 읽어야 해요");')],
              'A가 저장하지 않은 입력에서도 충돌이라고 말해요.')])

# ---------------------------------------------------------------- 3. 다시 읽고 재시도
B3_MAIN_START = '''            if (!in[0].equals("-")) {
                save(a, seenByA, in[0]);
                System.out.println("A 저장했어요");
            }
            // B는 충돌하면 세 번까지 다시 저장해요.
            int attempts = 0;
            int rows = 0;
            while (rows == 0 && attempts < 3) {
                attempts++;
                rows = save(b, seenByB, in[1]);
            }
            System.out.println((rows == 1 ? "B 저장했어요" : "B 포기") + " (시도 " + attempts + "번)");
'''
FIX3 = ('                rows = save(b, seenByB, in[1]);\n',
        '                rows = save(b, seenByB, in[1]);\n'
        '                // 충돌했으면 최신 메모와 버전을 다시 읽어, 그 위에 다시 붙여요.\n'
        '                if (rows == 0) seenByB = read(b);\n')
S3_START = MEMO_HEAD + SAVE_CHECKED + INPUT2 + B3_MAIN_START + MEMO_END
S3_SOLUTION = S3_START.replace(*FIX3)
C3 = '조심하세요. 처음부터 다시 읽으면 충돌 자체가 안 보여요.'

S3 = step(
    slug='retry-reread', title='충돌한 B가 최신 메모를 다시 읽고 저장하게 하세요',
    objectives=['충돌 뒤의 재시도는 최신 행과 버전을 다시 읽고 다시 계산해야 성공한다는 것을 확인해요.'],
    intro=['B는 충돌하면 세 번까지 다시 저장해요. 그런데 매번 처음 읽은 옛 메모를 그대로 보내요.',
           'B의 항목도 A의 항목 뒤에 남아야 해요. 몇 번째 시도에 저장했는지도 출력해요.'],
    know='충돌했다는 것은 내가 읽은 버전이 낡았다는 뜻이에요. 같은 옛 버전으로 다시 보내면 계속 0행이에요. '
         '최신 내용과 버전을 다시 읽고, 그 위에 내 변경을 다시 적용해서 저장해요.',
    todo=[TODO_RUN_BEFORE + ' B의 시도 횟수와 최종 메모를 확인하세요.',
          '반복문 안의 `rows = save(b, seenByB, in[1]);` 다음 줄에 `if (rows == 0) seenByB = read(b);`를 쓰세요.',
          TODO_RUN_AFTER, TODO_SUBMIT],
    starter=S3_START, solution=S3_SOLUTION,
    tests=[('우유 빵 1', 'A 저장했어요\nB 저장했어요 (시도 2번)\n메모 달걀,우유,빵 (버전 3)'),
           ('- 빵 3', 'B 저장했어요 (시도 1번)\n메모 달걀,빵 (버전 4)'),
           ('사과 배 5', 'A 저장했어요\nB 저장했어요 (시도 2번)\n메모 달걀,사과,배 (버전 7)')],
    success='A가 먼저 저장해도 B의 항목이 두 번째 시도에 A의 항목 뒤에 붙어요.',
    complexity=dict(prior='버전 조건과 영향 행 수를 앞 스텝에서 썼어요.', new='충돌 뒤 다시 읽고 재시도',
                    changed='0행이면 최신 메모를 다시 읽기', evidence='B의 시도 횟수와 최종 메모', lines=1, services=0),
    narration=[
        ('say', '충돌한 B가 다시 시도해서 성공하게 하는 문제예요.', 'text:B의 항목도 A의 항목 뒤에 남아야 해요.'),
        ('run',),
        ('say', 'B는 세 번 시도하고 포기했어요. 메모엔 빵이 없어요.', 'output'),
        ('say', '세 번 모두 처음 읽은 옛 버전을 보냈거든요.', 'code:rows = save(b, seenByB, in[1]);'),
        ('patch', *FIX3, '충돌했으면 최신 메모를 다시 읽어요.'),
        ('run',),
        ('say', '두 번째 시도에 저장됐고, 우유 뒤에 빵이 붙었어요.', 'output'),
        ('say', C3, 'code:if (rows == 0) seenByB = read(b);'),
        ('submit',)],
    review={C3: '기록된 오답(저장 전마다 다시 읽기)은 첫 시도부터 최신 버전이라 시도 1번으로 끝나 거절돼요. 버전 검사를 무력화하는 흔한 실수예요.'},
    accepts=[([(FIX3[1], '                rows = save(b, seenByB, in[1]);\n'
                         '                if (rows == 0) {\n'
                         '                    seenByB = read(b);\n'
                         '                }\n')],
              '중괄호로 감싸도 같아요.')],
    rejects=[([(FIX3[1], '                seenByB = read(b);\n                rows = save(b, seenByB, in[1]);\n')],
              '저장 전마다 다시 읽으면 첫 시도부터 최신 버전이라 충돌이 드러나지 않아요(시도 1번).')])

# ---------------------------------------------------------------- 4. 직렬화 실패 재시도
STOCK = '''import java.sql.*;
import java.util.*;

class Main {
    static Connection open() throws SQLException {
        return DriverManager.getConnection(System.getenv("MQ3_DB_URL"), "postgres", "lab");
    }

    // 실험용 stock 표만 지우고 재고 한 줄로 다시 만들어요. 재고는 0보다 작아질 수 없어요.
    static void prepare(Connection c, int qty) throws SQLException {
        try (Statement s = c.createStatement()) {
            s.execute("DROP TABLE IF EXISTS stock");
            s.execute("CREATE TABLE stock(id INT PRIMARY KEY, qty INT CHECK (qty >= 0))");
            s.execute("INSERT INTO stock VALUES (1, " + qty + ")");
        }
    }

    static int stock(Connection c) throws SQLException {
        try (ResultSet r = c.createStatement().executeQuery("SELECT qty FROM stock WHERE id = 1")) {
            r.next();
            return r.getInt(1);
        }
    }

    // B의 구매를 REPEATABLE READ 트랜잭션으로 해요. 실패하면 세 번까지 다시 시도해요.
    // 첫 시도에서만, B가 재고를 읽은 바로 뒤에 A가 1개를 사서 확정해요.
    static String buy(Connection a, Connection b, int amount) throws SQLException {
        b.setTransactionIsolation(Connection.TRANSACTION_REPEATABLE_READ);
        b.setAutoCommit(false);
        for (int attempt = 1; attempt <= 3; attempt++) {
            try {
                int seen = stock(b);
                if (attempt == 1) {
                    a.createStatement().executeUpdate("UPDATE stock SET qty = qty - 1 WHERE id = 1");
                }
                b.createStatement().executeUpdate("UPDATE stock SET qty = qty - " + amount + " WHERE id = 1");
                b.commit();
                return "B 성공 (본 재고 " + seen + ", 시도 " + attempt + "번)";
            } catch (SQLException e) {
                // 실패한 트랜잭션은 먼저 되돌려야 다음 문장을 보낼 수 있어요.
                b.rollback();
                return "B 실패 " + e.getSQLState() + " (시도 " + attempt + "번)";
            }
        }
        return "B 포기";
    }

    public static void main(String[] args) throws Exception {
        // 입력: 처음 재고와 B가 살 수량.
        String[] in = new Scanner(System.in).nextLine().trim().split(" ");
        try (Connection a = open(); Connection b = open()) {
            prepare(a, Integer.parseInt(in[0]));
            System.out.println(buy(a, b, Integer.parseInt(in[1])));
            System.out.println("남은 재고 " + stock(a));
        }
    }
}
'''
FIX4 = ('                b.rollback();\n',
        '                b.rollback();\n'
        '                // 40001(직렬화 실패)만 다시 시도해요. 다른 오류는 다시 해도 같아요.\n'
        '                if ("40001".equals(e.getSQLState())) continue;\n')
S4_START = STOCK
S4_SOLUTION = STOCK.replace(*FIX4)
C4 = '조심하세요. 모든 오류를 다시 시도하면 재고 부족도 세 번 반복해요.'

S4 = step(
    slug='serialization-retry', title='직렬화 실패(40001)만 다시 시도하게 하세요',
    objectives=['PostgreSQL의 REPEATABLE READ에서 다른 트랜잭션이 먼저 고친 행을 바꾸면 40001로 실패하고, 이 오류만 트랜잭션 전체를 다시 시도하면 된다는 것을 확인해요.'],
    intro=['재고를 다루는 새 상황이에요. B는 REPEATABLE READ 트랜잭션에서 재고를 읽고 차감해요. 첫 시도에서만 그 사이 A가 1개를 사요.',
           'B의 구매는 다시 시도해서 성공해야 해요. 재고가 모자란 실패는 다시 시도하지 않고 바로 알려요.'],
    know='REPEATABLE READ의 B가 읽은 뒤, 다른 트랜잭션이 같은 행을 고쳐 확정했어요. 이때 B가 그 행을 바꾸면 PostgreSQL은 40001(직렬화 실패)로 거절해요. '
         '이 오류는 되돌린 뒤 트랜잭션을 처음부터 다시 하면 돼요. CHECK 위반(23514) 같은 오류는 다시 해도 같아요.',
    todo=[TODO_RUN_BEFORE + ' B의 실패 코드와 남은 재고를 확인하세요.',
          '`b.rollback();` 다음 줄에 `if ("40001".equals(e.getSQLState())) continue;`를 쓰세요.',
          TODO_RUN_AFTER, TODO_SUBMIT],
    starter=S4_START, solution=S4_SOLUTION,
    tests=[('5 2', 'B 성공 (본 재고 4, 시도 2번)\n남은 재고 2'),
           ('3 3', 'B 실패 23514 (시도 2번)\n남은 재고 2'),
           ('9 4', 'B 성공 (본 재고 8, 시도 2번)\n남은 재고 4')],
    success='40001이면 다시 시도해 성공하고, 재고가 모자라면 두 번째 시도에서 바로 실패를 알려요.',
    complexity=dict(prior='REPEATABLE READ와 rollback을 격리·잠금 수업에서 썼어요.', new='직렬화 실패(40001)와 트랜잭션 재시도',
                    changed='40001일 때만 다음 시도로 넘어가기', evidence='B의 결과 코드·시도 횟수와 남은 재고', lines=1, services=0),
    narration=[
        ('say', '직렬화 실패한 구매를 다시 시도하게 하는 문제예요.', 'text:B의 구매는 다시 시도해서 성공해야 해요.'),
        ('run',),
        ('say', 'B는 첫 시도에서 40001로 실패했고, 재고는 4예요.', 'output'),
        ('say', 'B가 읽은 뒤 A가 같은 행을 고쳐 확정했거든요.', 'text:이때 B가 그 행을 바꾸면 PostgreSQL은 40001(직렬화 실패)로 거절해요.'),
        ('patch', *FIX4, '되돌린 뒤 40001이면 다음 시도로 넘어가요.'),
        ('run',),
        ('say', '두 번째 시도에서 재고 4를 보고 성공했어요. 남은 재고는 2예요.', 'output'),
        ('say', C4, 'code:if ("40001".equals(e.getSQLState())) continue;'),
        ('submit',)],
    review={C4: '기록된 오답(모든 SQLException에 continue)은 재고 3, 수량 3 입력에서 23514를 세 번 반복하고 포기해 거절돼요. 재시도 대상을 가리지 않는 흔한 실수예요.'},
    accepts=[([(FIX4[1], '                b.rollback();\n'
                         '                if (e.getSQLState().equals("40001")) {\n'
                         '                    continue;\n'
                         '                }\n')],
              '같은 조건을 중괄호로 써도 같아요.')],
    rejects=[([(FIX4[1] + '                return "B 실패 " + e.getSQLState() + " (시도 " + attempt + "번)";\n',
                '                b.rollback();\n                continue;\n')],
              '모든 오류를 다시 시도하면 재고 부족(23514)도 세 번 반복해요.'),
             ([(FIX4[1], '                if ("40001".equals(e.getSQLState())) continue;\n                b.rollback();\n')],
              '되돌리지 않고 다시 시도하면 실패한 트랜잭션 안이라 25P02로 거절돼요.')])

# ---------------------------------------------------------------- 5. 도전: 세 사람의 메모
CH_MAIN = '''
    // 충돌하면 최신 메모를 다시 읽어 세 번까지 저장해요. 몇 번째 시도에 저장했는지 돌려줘요.
    static String saveWithRetry(Connection c, Memo seen, String item) throws SQLException {
        for (int attempt = 1; attempt <= 3; attempt++) {
            if (save(c, seen, item) == 1) {
                return item + " 저장 (시도 " + attempt + "번)";
            }
        }
        return item + " 포기";
    }

    public static void main(String[] args) throws Exception {
        // 입력: 세 사람이 붙일 항목.
        String[] in = new Scanner(System.in).nextLine().trim().split(" ");
        try (Connection a = open(); Connection b = open(); Connection c = open()) {
            prepare(a, 1);
            // 세 사람이 같은 메모를 열어 두고, 차례로 저장해요.
            Memo seenByA = read(a), seenByB = read(b), seenByC = read(c);
            System.out.println(saveWithRetry(a, seenByA, in[0]));
            System.out.println(saveWithRetry(b, seenByB, in[1]));
            System.out.println(saveWithRetry(c, seenByC, in[2]));
            Memo now = read(a);
            System.out.println("메모 " + now.body() + " (버전 " + now.version() + ")");
        }
    }
}
'''
FIX5C = ('            if (save(c, seen, item) == 1) {\n                return item + " 저장 (시도 " + attempt + "번)";\n            }\n',
         '            if (save(c, seen, item) == 1) {\n                return item + " 저장 (시도 " + attempt + "번)";\n            }\n'
         '            // 충돌했으니 최신 메모와 버전을 다시 읽어요.\n'
         '            seen = read(c);\n')
S5_START = MEMO_HEAD + SAVE_PLAIN + CH_MAIN
S5_SOLUTION = MEMO_HEAD + SAVE_CHECKED + CH_MAIN.replace(*FIX5C)
assert S5_START.replace(*FIX1A).replace(*FIX1B).replace(*FIX5C) == S5_SOLUTION
C5 = '조심하세요. 버전 조건만 붙이면 B와 C는 포기해요.'

S5 = step(
    slug='memo-challenge', title='세 사람이 붙인 항목이 모두 메모에 남게 하세요',
    objectives=['버전 조건 UPDATE와 충돌 뒤 다시 읽기를 함께 적용해, 동시에 연 세 사람의 변경이 모두 남게 해요.'],
    intro=['도전 문제예요. 세 사람이 같은 메모(달걀, 버전 1)를 열어 두고 차례로 항목을 붙여요.',
           '세 항목이 모두 메모에 남아야 해요. 준비 코드의 저장에는 버전 조건이 없고, 재시도는 옛 메모를 다시 보내요.'],
    know='버전 조건은 덮어쓰기를 0행으로 드러내요. 재시도는 최신 메모와 버전을 다시 읽은 뒤에 해야 성공해요. '
         '`saveWithRetry` 안의 `seen`은 매개변수라 다시 읽은 값으로 바꿀 수 있어요.',
    todo=[TODO_RUN_BEFORE + ' 세 사람의 결과와 최종 메모를 확인하세요.',
          'UPDATE에 `AND version = ?`를 붙이고, `p.setInt(2, seen.version());`로 읽은 버전을 넘기세요.',
          '`saveWithRetry`에서 저장이 0행이면 `seen = read(c);`로 최신 메모를 다시 읽게 하세요.',
          TODO_RUN_AFTER, TODO_SUBMIT],
    starter=S5_START, solution=S5_SOLUTION,
    tests=[('우유 빵 사과', '우유 저장 (시도 1번)\n빵 저장 (시도 2번)\n사과 저장 (시도 2번)\n메모 달걀,우유,빵,사과 (버전 4)'),
           ('김 밥 국', '김 저장 (시도 1번)\n밥 저장 (시도 2번)\n국 저장 (시도 2번)\n메모 달걀,김,밥,국 (버전 4)')],
    success='세 항목이 모두 순서대로 남고 버전이 4가 돼요.',
    complexity=dict(prior='버전 조건, 영향 행 수, 다시 읽고 재시도를 이 수업에서 했어요.', new=None,
                    changed='버전 조건과 충돌 뒤 다시 읽기를 함께 고치기', evidence='세 사람의 시도 횟수와 최종 메모', lines=3, services=0),
    narration=[
        ('say', '세 사람이 연 메모에 세 항목을 모두 남기는 도전이에요.', 'text:세 항목이 모두 메모에 남아야 해요.'),
        ('run',),
        ('say', '셋 다 첫 시도에 저장했는데, 메모엔 사과만 남았어요.', 'output'),
        ('say', '저장에 버전 조건이 없어 서로 덮어썼거든요.', 'code:version = version + 1 WHERE id = 1")) {'),
        ('patch', *FIX1A, '읽은 버전일 때만 바꾸도록 조건을 붙여요.'),
        ('patch', *FIX1B, '읽은 버전을 넘겨요.'),
        ('run',),
        ('say', C5, 'output'),
        ('patch', *FIX5C, '충돌했으면 최신 메모를 다시 읽어요.'),
        ('run',),
        ('say', '빵과 사과가 두 번째 시도에 저장됐어요. 메모에 넷 다 있어요.', 'output'),
        ('submit',)],
    review={C5: '해설이 버전 조건만 고친 상태를 실제로 실행해 B와 C가 「포기」하는 출력을 보여 줘요. 기록된 오답(다시 읽기 없음)도 같은 출력으로 거절돼요.'},
    accepts=[([('            seen = read(c);\n', '            seen = new Memo(read(c).body(), read(c).version());\n')],
              '최신 내용과 버전을 따로 읽어 새로 만들어도 같은 메모예요.')],
    rejects=[([(FIX5C[1], FIX5C[0])], '다시 읽지 않으면 B와 C가 옛 버전을 세 번 보내고 포기해요.'),
             ([(FIX1A[1], FIX1A[0]), (FIX1B[1], FIX1B[0])], '버전 조건이 없으면 셋 다 덮어써서 마지막 항목만 남아요.')])

LESSON = dict(
    key='sql-version-retry', folder='sql_version_retry', pilot='판', revision=1,
    category='db', category_title='DB', track=None,
    category_evidence='실제 PostgreSQL 18에서 버전 열 조건부 UPDATE와 직렬화 실패 재시도를 연결 두 개로 재현하는 DB 수업이에요.',
    track_evidence='트랙 없음: 새 수업의 트랙(필수·고급)은 사용자 승인 없이 정하지 않아요.',
    added_on=ADDED_ON, approval=APPROVAL,
    origin='이슈 #28(#10 분할, 2026-12-06 오너 위임 결정)으로 새로 만든 DB 마무리 선택 수업. JPA @Version(#26)의 선행 원리예요. 옛 초안(jdbc-simpledb)은 원본이 없어 쓰지 않았어요.',
    decided_by='오너 위임: 2026-12-06 #10 분할 계획 결정(배치는 작성자 판단)',
    after='sql-engine-differences',
    title='버전 열과 재시도 · 덮어쓰기를 들키게 해요',
    audience='JDBC로 UPDATE와 트랜잭션을 써 봤고, 두 사람이 같은 행을 고칠 때 한쪽 변경이 사라지는 문제를 막고 싶은 학습자',
    prerequisites=['JDBC의 PreparedStatement·executeUpdate와 commit·rollback을 써 봤어요(JDBC 수업).',
                   '두 연결에서 갱신 손실과 REPEATABLE READ를 봤어요(격리·잠금 수업). Docker Desktop을 켤 수 있어요.'],
    objectives=['버전 열을 조건으로 붙인 UPDATE와 영향 행 수로, 다른 사람이 먼저 고친 행을 덮어쓰지 않고 충돌로 드러내요.',
                '충돌 뒤에는 최신 행을 다시 읽어 재시도하고, PostgreSQL의 직렬화 실패(40001)만 트랜잭션 전체를 다시 시도해요.'],
    scope=['버전 열(version)과 조건부 UPDATE(WHERE ... AND version = ?), executeUpdate의 영향 행 수, 다시 읽고 재시도, '
           'REPEATABLE READ의 직렬화 실패(SQLSTATE 40001)와 rollback 뒤 재시도, 재시도하면 안 되는 오류(23514) 구별'],
    out_of_scope=['JPA @Version과 ORM(#26 Spring Data JPA 수업)', '행 잠금(FOR UPDATE)의 재설명(격리·잠금 수업)',
                  '스레드·타이밍으로 만드는 동시 실행', 'MySQL 프로시저·트리거, PL/pgSQL·RLS'],
    sources=[
        ('https://www.postgresql.org/docs/18/transaction-iso.html',
         'REPEATABLE READ 트랜잭션은 시작 뒤 다른 트랜잭션이 고친 행을 바꾸려 하면 「could not serialize access due to concurrent update」로 실패하고, 응용은 트랜잭션을 다시 시도해야 해요.',
         '공식 문서예요. B가 읽은 뒤 A가 확정하면 B의 UPDATE가 40001로 실패하는 것을 PostgreSQL 18.6에서 실행해 확인해요.'),
        ('https://www.postgresql.org/docs/18/mvcc-serialization-failure-handling.html',
         '직렬화 실패(40001)는 트랜잭션 전체를 되돌리고 처음부터 다시 시도하면 돼요. 다른 오류 코드는 다시 해도 같은 결과일 가능성이 커요.',
         '공식 문서예요. rollback 없이 다시 보내면 25P02, CHECK 위반 23514는 재시도해도 같다는 것을 실행으로 확인해요.'),
        ('https://docs.oracle.com/en/java/javase/25/docs/api/java.sql/java/sql/Statement.html#executeUpdate(java.lang.String)',
         'executeUpdate는 바뀐 행 수를 돌려주고, 아무 행도 바꾸지 않으면 0이에요.',
         '공식 API 문서예요. 버전이 맞지 않은 UPDATE가 예외 없이 0행인 것을 실행으로 확인해요.'),
    ],
    description='같은 메모를 연 두 사람이 차례로 저장해요. 버전 열로 덮어쓰기를 0행으로 드러내고, 다시 읽어 재시도해요. 마지막엔 PostgreSQL의 직렬화 실패를 다시 시도해요.',
    brief=('버전 열 조건부 UPDATE, 영향 행 수, 다시 읽고 재시도, PostgreSQL 직렬화 실패(40001) 재시도를 다뤄요.',
           '세 사람이 동시에 연 메모에 붙인 항목이 하나도 사라지지 않게 하세요.',
           ['버전 조건은 덮어쓰기를 0행으로 드러내요.', '재시도는 최신 행을 다시 읽은 뒤에 해요.', '40001만 트랜잭션 전체를 다시 해요.'],
           '실제 PostgreSQL 18과 JDBC 연결 두세 개를 써요. 실행 순서는 준비 코드가 고정해요. PC에는 자동 배정한 루프백 포트만 열어요.',
           '두 사람이 같은 메모를 고치면, 왜 먼저 저장한 사람의 내용이 사라질까요?'),
    representative=dict(slug='memo-challenge', expected_action='UPDATE에 버전 조건을 붙이고, 충돌하면 최신 메모를 다시 읽어 재시도해요.',
                        acceptance='여러 입력에서 세 항목이 모두 남고 시도 횟수·버전이 기대 출력과 같아야 해요.',
                        reset='앱 소유의 새 실습 DB에서 시작해요. 준비 코드가 실험용 표만 다시 만들어요.',
                        narration='마지막 항목만 남은 결과를 보고 버전 조건을 붙인 뒤, 포기한 두 사람을 보고 다시 읽기를 더해요.'),
    grading=['실제 PostgreSQL 18과 앱 채점기로 정답·준비 코드·오답을 실행해요.',
             '저장 행 수·시도 횟수·최종 행을 함께 비교해요. 한 입력만 맞춘 코드는 통과하지 못해요.',
             '여러 입력과 동등한 다른 풀이를 비교해요.'],
    reset=['실행마다 준비 코드가 실험용 표만 지우고 다시 만들어요.', '제출 검사는 별도 실습 DB에서 해요.',
           '수업을 나갈 때 앱 소유 컨테이너를 정리해요. 사용자의 기존 DB·컨테이너와 학습 진도는 지우지 않아요.'],
    narration_policy=['수정 전 실행 → 행 수·최종 행 읽기 → 고칠 한 곳 → 다시 실행해 비교해요.',
                      '「조심하세요」는 그 스텝에서 실제로 하기 쉬운 재시도·버전 실수에만 써요.'],
    verification=['실제 PostgreSQL의 행 수·오류 코드·최종 행을 확인해요.', '준비 코드 실패·정답 통과·오답 거부·다른 정답 허용을 확인해요(tests/lesson-cases).'],
    learning_strategy='각 스텝은 먼저 실행해 사라진 항목이나 실패 코드를 봐요. 원인을 찾은 뒤 표시한 한 곳만 고치고 다시 실행해요.',
    chapters=[
        dict(title='덮어쓰기를 들키게 해요', objectives=['버전 열로 덮어쓰기를 충돌로 드러내고, 충돌한 쪽이 다시 시도해 성공하게 해요.'],
             units=[
                 dict(title='버전 열로 충돌 찾기', objectives=['버전 조건 UPDATE와 영향 행 수로 다른 사람의 먼저 저장을 알아채요.'],
                      premise='A와 B가 같은 장보기 메모를 열어 두고 차례로 항목을 붙여요. 실행 순서는 준비 코드가 정해요.',
                      steps=[S1, S2]),
                 dict(title='다시 시도하기', objectives=['충돌 뒤 최신 행을 다시 읽어 재시도하고, PostgreSQL의 직렬화 실패만 트랜잭션째 다시 해요.'],
                      premise='충돌은 끝이 아니에요. 최신 상태를 다시 읽고 다시 시도해요.',
                      steps=[S3, S4]),
                 dict(title='세 사람의 메모', objectives=['버전 조건과 다시 읽기를 함께 적용해 세 사람의 변경을 모두 남겨요.'],
                      premise='세 사람이 같은 메모를 열어 둔 채 차례로 저장해요.',
                      steps=[S5]),
             ]),
    ],
)
LESSON.update(
    release={'at': '2026-12-07T09:00:00Z', 'summary': '버전 열과 재시도 수업을 추가했어요.',
             'reason': '이슈 #28(#10 분할)로 SQL·JDBC만으로 덮어쓰기를 버전 열로 드러내고 재시도하는 DB 마무리 선택 수업을 만들었어요. JPA @Version의 선행 원리예요.',
             'details': ['버전 조건 UPDATE, 영향 행 수, 다시 읽고 재시도, PostgreSQL 직렬화 실패(40001) 재시도를 5단계로 다뤄요.',
                         '실제 PostgreSQL 18과 postgresql-jdbc 묶음으로 채점해요.',
                         '기존 수업의 순서·문제·학습 기록은 그대로예요. 새 수업은 엔진 차이 수업 다음에 연결해요.']},
    openings=['이 수업에서는 두 사람이 같은 행을 고칠 때 한쪽 변경이 사라지지 않게 해요.',
              '버전 열로 덮어쓰기를 0행으로 드러내고, 최신 행을 다시 읽어 재시도해요. 마지막엔 PostgreSQL의 직렬화 실패를 다시 시도해요.'],
    sequence_prerequisites=['java-jdbc', 'sql-isolation-locks'],
    challenge_reason='버전 조건과 충돌 뒤 다시 읽기를 함께 고쳐 세 사람의 항목이 모두 남게 하는 마지막 문제를 실제 PostgreSQL 출력으로 채점해요.')
