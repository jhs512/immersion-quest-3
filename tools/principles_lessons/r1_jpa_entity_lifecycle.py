"""R1 JPA 엔티티와 변경 감지(이슈 #26 수업 A): 매핑 하나 → 한 트랜잭션의 같은 객체 → 변경 감지 → flush 시점 → merge → 도전.

모든 스텝이 `spring-boot-jpa` 묶음(`java_libraries`, 컴파일 실행, H2 메모리 DB)으로 채점해요. Main.java 아래의
검사 코드(SqlLog)가 Hibernate가 DB로 보내는 SQL을 한 줄씩 출력하고 「쿼리 N번」을 세요. 채점은 그 출력과
프로그램이 다시 읽은 DB 값(제목)으로 해요. 웹은 없어요. 트랜잭션 경계는 TransactionTemplate으로 눈에 보이게
둬요(@Transactional과 프록시는 수업 C).
"""
from common import TODO_RUN_BEFORE, TODO_RUN_AFTER, TODO_SUBMIT, java_lesson
from jpa_common import SQL_IMPORTS, SQL_LOG, jpa

ADDED_ON = '2026-12-07'
APPROVAL = dict(
    status='approved', mode='delegated_scope', by='오너의 위임 결정(2026-12-06, 이슈 #10 분할 계획 6절)',
    evidence='2026-12-06 오너 결정: #10을 하위 이슈 #21~#34로 나누고 「사람 검토 없이 위임 진행. 검증은 실제 실행 근거로 보고」. '
             '#26 범위(수업 A: 매핑 하나 → 저장·조회 → 변경 감지 → flush 시점을 실행 SQL로 관찰, 옛 초안 원본이 없어 새로 작성)로 만든 수업이에요. '
             '이 PRD와 문제 내용을 사람이 개별 검토했다고 주장하지 않아요.')

INSERT = '  SQL insert into memo (title,id) values (?,default)'
SELECT = '  SQL select m1_0.id,m1_0.title from memo m1_0 where m1_0.id=?'
UPDATE = '  SQL update memo set title=? where id=?'


def imports(*extra):
    lines = ['package app;', '',
             'import jakarta.persistence.Entity;',
             'import jakarta.persistence.GeneratedValue;',
             'import jakarta.persistence.GenerationType;',
             'import jakarta.persistence.Id;',
             'import java.util.Scanner;',
             'import org.springframework.boot.SpringApplication;',
             'import org.springframework.boot.autoconfigure.SpringBootApplication;',
             'import org.springframework.data.jpa.repository.JpaRepository;']
    lines += list(extra)
    return '\n'.join(lines) + '\n' + SQL_IMPORTS


TX = 'import org.springframework.transaction.support.TransactionTemplate;'
JDBC = 'import org.springframework.jdbc.core.JdbcTemplate;'

MEMO_BODY = """    // 기본 키예요. 저장할 때 DB가 번호를 매겨요(IDENTITY).
    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    Long id;
    String title;

    // JPA가 DB의 행으로 객체를 만들 때 쓰는 빈 생성자예요.
    protected Memo() {}

    Memo(String title) {
        this.title = title;
    }
}

// 저장소예요. save·findById·flush 같은 메서드를 스프링 데이터 JPA가 만들어 줘요.
interface MemoRepository extends JpaRepository<Memo, Long> {}
"""
MEMO = """
// 메모 한 건이 memo 테이블의 한 행이 돼요.
@Entity
class Memo {
""" + MEMO_BODY

OPEN = """
@SpringBootApplication
public class Main {
    public static void main(String[] args) {
        // 스프링 부트 앱을 띄워요. H2 메모리 DB와 memo 테이블이 함께 준비돼요.
        try (var context = SpringApplication.run(Main.class, args)) {
            MemoRepository memos = context.getBean(MemoRepository.class);
"""
TX_LINE = """            // 람다 안의 코드를 트랜잭션 하나로 실행하고, 끝나면 커밋하는 도구예요.
            TransactionTemplate tx = context.getBean(TransactionTemplate.class);
"""
DB_TITLE = '            System.out.println("DB의 제목: " + memos.findById(id).orElseThrow().title);\n'

# ---------------------------------------------------------------- 1. 엔티티 매핑
S1_START = imports() + """
// 메모 한 건이 memo 테이블의 한 행이 돼요.
// 고칠 곳: 이 클래스가 테이블과 연결된 엔티티라는 표시가 없어요.
class Memo {
""" + MEMO_BODY + OPEN + """            Scanner in = new Scanner(System.in);
            Sql.watch();
            // 입력 한 줄이 메모 제목 하나예요. 저장하면 DB가 매긴 번호가 객체에 채워져요.
            while (in.hasNextLine()) {
                Memo saved = memos.save(new Memo(in.nextLine()));
                System.out.println("저장: " + saved.id + "번 " + saved.title);
            }
            Sql.done();
        }
    }
}
""" + SQL_LOG
FIX1 = ("""// 고칠 곳: 이 클래스가 테이블과 연결된 엔티티라는 표시가 없어요.
class Memo {""", """// @Entity가 붙은 클래스를 JPA가 memo 테이블과 연결해요.
@Entity
class Memo {""")
S1_SOLUTION = S1_START.replace(*FIX1)

# ---------------------------------------------------------------- 2. 한 트랜잭션, 같은 객체
S2_START = imports(TX) + MEMO + OPEN + TX_LINE + """            Long id = memos.save(new Memo(new Scanner(System.in).nextLine())).id;
            Sql.watch();
            // 고칠 곳: readTwice가 트랜잭션 없이 실행돼요. 조회마다 트랜잭션이 따로 열려요.
            readTwice(memos, id);
            Sql.done();
        }
    }

    // 같은 번호의 메모를 두 번 찾고, 두 변수가 같은 객체인지 출력해요.
    static void readTwice(MemoRepository memos, Long id) {
        Memo first = memos.findById(id).orElseThrow();
        Memo second = memos.findById(id).orElseThrow();
        System.out.println("같은 객체? " + (first == second) + " / " + second.title);
    }
}
""" + SQL_LOG
FIX2 = ("""            // 고칠 곳: readTwice가 트랜잭션 없이 실행돼요. 조회마다 트랜잭션이 따로 열려요.
            readTwice(memos, id);""", """            // 두 조회를 트랜잭션 하나로 묶어요. 그 안에서는 읽은 메모를 기억해 두고 다시 써요.
            tx.executeWithoutResult(status -> readTwice(memos, id));""")
S2_SOLUTION = S2_START.replace(*FIX2)

# ---------------------------------------------------------------- 3. 변경 감지
S3_START = imports(TX) + MEMO + OPEN + TX_LINE + """            Scanner in = new Scanner(System.in);
            Long id = memos.save(new Memo(in.nextLine())).id;
            String newTitle = in.nextLine();
            Sql.watch();
            // 고칠 곳: rename이 트랜잭션 없이 실행돼요.
            rename(memos, id, newTitle);
            Sql.done();
""" + DB_TITLE + """        }
    }

    // 메모를 찾아 제목만 바꿔요. save는 부르지 않아요.
    static void rename(MemoRepository memos, Long id, String title) {
        Memo memo = memos.findById(id).orElseThrow();
        memo.title = title;
        System.out.println("객체의 제목: " + memo.title);
    }
}
""" + SQL_LOG
FIX3 = ("""            // 고칠 곳: rename이 트랜잭션 없이 실행돼요.
            rename(memos, id, newTitle);""", """            // 트랜잭션 안에서 읽은 객체는 커밋할 때 처음 읽은 값과 비교돼요. 바뀌었으면 UPDATE가 나가요.
            tx.executeWithoutResult(status -> rename(memos, id, newTitle));""")
S3_SOLUTION = S3_START.replace(*FIX3)

# ---------------------------------------------------------------- 4. flush 시점
S4_START = imports(JDBC, TX) + MEMO + OPEN + TX_LINE + """            // SQL을 직접 보내는 JDBC 도구예요. 같은 트랜잭션 안에서는 같은 DB 연결을 써요.
            JdbcTemplate jdbc = context.getBean(JdbcTemplate.class);
            Scanner in = new Scanner(System.in);
            Long id = memos.save(new Memo(in.nextLine())).id;
            String newTitle = in.nextLine();
            Sql.watch();
            tx.executeWithoutResult(status -> {
                Memo memo = memos.findById(id).orElseThrow();
                memo.title = newTitle;
                // 고칠 곳: 바꾼 제목이 아직 DB로 나가지 않았어요.
                String inDb = jdbc.queryForObject("select title from memo where id = ?", String.class, id);
                System.out.println("JDBC로 읽은 제목: " + inDb);
            });
            Sql.done();
        }
    }
}
""" + SQL_LOG
FIX4 = ("""                // 고칠 곳: 바꾼 제목이 아직 DB로 나가지 않았어요.
""", """                // 지금까지 바꾼 내용을 DB로 보내요(flush). 커밋은 아니고, 트랜잭션은 아직 열려 있어요.
                memos.flush();
""")
S4_SOLUTION = S4_START.replace(*FIX4)

# ---------------------------------------------------------------- 5. merge
S5_START = imports(TX) + MEMO + OPEN + TX_LINE + """            Scanner in = new Scanner(System.in);
            Long id = memos.save(new Memo(in.nextLine())).id;
            // 앞의 트랜잭션에서 읽어 둔 메모예요. 그 트랜잭션은 이미 끝났어요.
            Memo edited = tx.execute(status -> memos.findById(id).orElseThrow());
            edited.title = in.nextLine();
            Sql.watch();
            tx.executeWithoutResult(status -> {
                // 고칠 곳: 밖에서 바꾼 객체를 이 트랜잭션에 넘기지 않았어요.
                System.out.println("넘길 객체의 제목: " + edited.title);
            });
            Sql.done();
""" + DB_TITLE + """        }
    }
}
""" + SQL_LOG
FIX5 = ("""                // 고칠 곳: 밖에서 바꾼 객체를 이 트랜잭션에 넘기지 않았어요.
""", """                // 트랜잭션이 모르는 객체를 save로 넘기면, DB의 행을 읽어 와 값을 합쳐요(merge).
                memos.save(edited);
""")
S5_SOLUTION = S5_START.replace(*FIX5)

# ---------------------------------------------------------------- 6. 도전
S6_START = imports(JDBC, TX) + MEMO + OPEN + TX_LINE + """            JdbcTemplate jdbc = context.getBean(JdbcTemplate.class);
            Scanner in = new Scanner(System.in);
            Long id = memos.save(new Memo(in.nextLine())).id;
            // 앞의 트랜잭션에서 읽어 밖에서 고친 메모예요.
            Memo edited = tx.execute(status -> memos.findById(id).orElseThrow());
            edited.title = in.nextLine();
            Sql.watch();
            tx.executeWithoutResult(status -> {
                // 고칠 곳이 두 군데 있어요. 실행해서 출력부터 확인하세요.
                memos.save(edited);
                edited.title = edited.title + " (확인)";
                String inDb = jdbc.queryForObject("select title from memo where id = ?", String.class, id);
                System.out.println("JDBC로 읽은 제목: " + inDb);
            });
            Sql.done();
""" + DB_TITLE + """        }
    }
}
""" + SQL_LOG
FIX6A = ("""                // 고칠 곳이 두 군데 있어요. 실행해서 출력부터 확인하세요.
                memos.save(edited);
                edited.title = edited.title + " (확인)";
""", """                // save가 돌려준 객체가 이 트랜잭션이 지켜보는 객체예요. 표시는 그 객체에 붙여요.
                Memo saved = memos.save(edited);
                saved.title = saved.title + " (확인)";
""")
FIX6B = ("""                saved.title = saved.title + " (확인)";
""", """                saved.title = saved.title + " (확인)";
                // JDBC로 읽기 전에 바꾼 내용을 DB로 보내요.
                memos.flush();
""")
S6_SOLUTION = S6_START.replace(*FIX6A).replace(*FIX6B)


# 정답 코드를 spring-boot-jpa 4.2.0으로 실제 실행해 기록한 출력이에요(스텝 slug별, 입력 순서대로).
EXPECTED = {
    'one-context': ['  SQL select m1_0.id,m1_0.title from memo m1_0 where m1_0.id=?\n같은 객체? true / 장보기\n쿼리 1번', '  SQL select m1_0.id,m1_0.title from memo m1_0 where m1_0.id=?\n같은 객체? true / 운동\n쿼리 1번'],
    'dirty-checking': ['  SQL select m1_0.id,m1_0.title from memo m1_0 where m1_0.id=?\n객체의 제목: 운동\n  SQL update memo set title=? where id=?\n쿼리 2번\nDB의 제목: 운동', '  SQL select m1_0.id,m1_0.title from memo m1_0 where m1_0.id=?\n객체의 제목: 산책\n  SQL update memo set title=? where id=?\n쿼리 2번\nDB의 제목: 산책'],
    'flush-timing': ['  SQL select m1_0.id,m1_0.title from memo m1_0 where m1_0.id=?\n  SQL update memo set title=? where id=?\nJDBC로 읽은 제목: 운동\n쿼리 2번', '  SQL select m1_0.id,m1_0.title from memo m1_0 where m1_0.id=?\n  SQL update memo set title=? where id=?\nJDBC로 읽은 제목: 산책\n쿼리 2번'],
    'merge-detached': ['  SQL select m1_0.id,m1_0.title from memo m1_0 where m1_0.id=?\n넘길 객체의 제목: 운동\n  SQL update memo set title=? where id=?\n쿼리 2번\nDB의 제목: 운동', '  SQL select m1_0.id,m1_0.title from memo m1_0 where m1_0.id=?\n넘길 객체의 제목: 산책\n  SQL update memo set title=? where id=?\n쿼리 2번\nDB의 제목: 산책'],
    'merge-flush-challenge': ['  SQL select m1_0.id,m1_0.title from memo m1_0 where m1_0.id=?\n  SQL update memo set title=? where id=?\nJDBC로 읽은 제목: 운동 (확인)\n쿼리 2번\nDB의 제목: 운동 (확인)', '  SQL select m1_0.id,m1_0.title from memo m1_0 where m1_0.id=?\n  SQL update memo set title=? where id=?\nJDBC로 읽은 제목: 산책 (확인)\n쿼리 2번\nDB의 제목: 산책 (확인)'],
}


def cases(slug, inputs):
    """입력과 기록된 정답 출력(EXPECTED, 정답 코드를 실제로 실행한 결과)을 짝지어요."""
    outputs = EXPECTED.get(slug) or [None] * len(inputs)
    return list(zip(inputs, outputs))


def saved(*pairs):
    """저장 줄과 INSERT 줄."""
    out = []
    for no, title in pairs:
        out += [INSERT, f'저장: {no}번 {title}']
    return '\n'.join(out + [f'쿼리 {len(pairs)}번'])


C1 = '조심하세요. @Id만 있으면 엔티티라고 생각하기 쉬워요. @Entity가 없으면 JPA가 이 클래스를 몰라요.'
C2 = '조심하세요. 빈 트랜잭션을 먼저 실행해도 소용없어요. readTwice가 그 람다 안에 있어야 해요.'
C3 = '조심하세요. 트랜잭션 밖에서 바꾼 객체는 아무도 지켜보지 않아요. 그래서 UPDATE가 없어요.'
C4 = '조심하세요. save를 다시 불러도 DB로 바로 가지 않아요. 보내는 건 flush예요.'
C5 = '조심하세요. save가 돌려준 객체가 관리되는 객체예요. 넘긴 객체를 더 바꿔도 반영되지 않아요.'
C6 = '조심하세요. flush만 더하면 확인 표시가 빠져요. 표시를 붙인 객체가 넘긴 객체거든요.'

T_SHOP, T_GYM, T_BOOK, T_WALK = '장보기', '운동', '독서', '산책'

LESSON = java_lesson(
    key='jpa-entity-lifecycle', folder='jpa_entity_lifecycle', pilot='영', revision=1,
    category='spring', category_title='Spring', track=None,
    category_evidence='스프링 부트와 스프링 데이터 JPA로 객체를 DB 행에 연결하는 수업이에요. Spring DI·Spring Boot 수업과 같은 Spring 분류에 들어가요.',
    track_evidence='트랙 없음: 새 수업의 트랙(필수·고급)은 사용자 승인 없이 정하지 않아요.',
    added_on=ADDED_ON, approval=APPROVAL,
    origin='이슈 #26(#10 분할, 2026-12-06 오너 위임 결정) 수업 A로 새로 만든 JPA 선택 수업. 옛 초안은 원본이 없어 쓰지 않았어요.',
    decided_by='오너 위임: 2026-12-06 #10 분할 계획 결정(자리와 분류는 작성자 판단)',
    after='sql-version-retry',
    sequence_rationale=('jpa_rationale',
                        'JPA·트랜잭션 세 수업(jpa-entity-lifecycle → jpa-query-cost → spring-transaction-boundary)은 DB 마무리 수업(sql-version-retry) 뒤에 둔다. '
                        'A의 선수는 Spring Boot 첫 앱(spring-boot-first, SpringApplication.run), SQL 트랜잭션(sql-transactions), JDBC(java-jdbc)다. '
                        'B는 A와 조인(sql-join-group), C는 A와 격리·잠금(sql-isolation-locks)·버전 열(sql-version-retry)이 선수다. '
                        'spring-boot-jpa 묶음(H2 메모리 DB)만 쓰고 웹은 쓰지 않는다(2026-12-07 #26). 기존 수업의 상대 순서와 선수 관계는 유지한다.'),
    title='JPA · 객체를 바꿨는데 UPDATE가 나가요',
    audience='SQL 트랜잭션(BEGIN·COMMIT)과 JDBC로 SQL을 보내 본 자바 학습자. 스프링 부트 앱을 띄워 봤고, JPA로 객체를 저장하는 것은 처음인 사람',
    prerequisites=['BEGIN·COMMIT으로 트랜잭션을 묶고 되돌려 봤어요(SQL 트랜잭션).',
                   'JDBC로 SELECT·UPDATE를 직접 보내 봤어요(JDBC).',
                   'SpringApplication.run으로 스프링 부트 앱을 띄우고 빈을 꺼내 봤어요(Spring Boot 첫 앱).'],
    objectives=['@Entity로 클래스를 테이블에 연결하고, 저장할 때 나가는 INSERT를 실제 SQL로 확인해요.',
                '한 트랜잭션 안에서는 같은 행을 같은 객체로 다루고, 객체의 값만 바꿔도 커밋할 때 UPDATE가 나가는 것을 확인해요.',
                'UPDATE가 DB로 나가는 시점(flush)과, 트랜잭션 밖에서 바꾼 객체를 save로 합치는 merge를 쿼리 수와 DB 값으로 구별해요.'],
    scope=['@Entity·@Id·@GeneratedValue(IDENTITY) 매핑, JpaRepository의 save·findById·flush, '
           'TransactionTemplate으로 정한 트랜잭션 경계, 영속성 컨텍스트(같은 객체·한 번의 SELECT), 변경 감지(커밋 때 UPDATE), '
           'flush 시점과 같은 트랜잭션의 JDBC 읽기, 트랜잭션 밖의 객체와 save(merge)의 반환 값'],
    out_of_scope=['@Transactional과 프록시·롤백 규칙(수업 spring-transaction-boundary)', '연관 관계와 조회 횟수(수업 jpa-query-cost)',
                  '웹 요청', 'JPQL 문법 전체', '스키마 마이그레이션', '2차 캐시', 'Hibernate 설정 목록 암기'],
    sources=[
        ('https://docs.spring.io/spring-data/jpa/reference/jpa/entity-persistence.html',
         'CrudRepository.save는 새 엔티티면 EntityManager.persist, 아니면 merge를 불러요.',
         '공식 참조 문서예요. 새 메모의 save가 INSERT 하나, 트랜잭션 밖에서 바꾼 객체의 save가 SELECT 뒤 UPDATE로 나가는 것을 spring-boot-jpa 4.2.0(Hibernate 7.4.15) 실행으로 확인해요.'),
        ('https://jakarta.ee/specifications/persistence/3.2/jakarta-persistence-spec-3.2',
         '영속성 컨텍스트 안에서는 같은 기본 키의 엔티티 인스턴스가 하나예요. 관리되는 엔티티의 변경은 flush나 커밋 때 DB에 반영돼요. merge는 넘긴 객체가 아니라 관리되는 객체를 돌려줘요.',
         '명세 문서예요. 한 트랜잭션의 두 findById가 같은 객체(SELECT 한 번), 커밋 때의 UPDATE, merge 뒤 넘긴 객체를 바꿔도 반영되지 않는 것을 실행으로 확인해요.'),
        ('https://docs.spring.io/spring-framework/reference/data-access/transaction/programmatic.html',
         'TransactionTemplate은 콜백 안의 코드를 트랜잭션 하나로 실행하고, 예외가 없으면 커밋해요.',
         '공식 참조 문서예요. 트랜잭션 밖의 두 조회는 SELECT 두 번, 안의 두 조회는 SELECT 한 번인 것을 실행 SQL로 확인해요.'),
        ('https://docs.jboss.org/hibernate/orm/current/userguide/html_single/Hibernate_User_Guide.html',
         'Hibernate는 관리되는 엔티티의 변경을 모아 두었다가 flush 때 SQL로 보내요. 커밋 전에 flush해요.',
         '공식 사용 설명서예요. 같은 트랜잭션의 JDBC 읽기가 flush 전에는 옛 제목, flush 뒤에는 새 제목인 것을 실행으로 확인해요.'),
    ],
    description='JPA로 메모 객체를 DB 행에 연결해요. 객체의 값만 바꿔도 UPDATE가 나가는 까닭과, 그 SQL이 언제 DB로 나가는지를 실제 SQL과 쿼리 수로 확인해요.',
    brief=('@Entity 매핑, 한 트랜잭션의 같은 객체, 변경 감지, flush 시점, 트랜잭션 밖 객체의 save(merge)를 다뤄요.',
           '밖에서 고친 메모를 저장하고 확인 표시를 붙인 뒤, 같은 트랜잭션의 JDBC로 바뀐 제목을 읽어요.',
           ['UPDATE는 객체를 바꾼 순간이 아니라 flush 때 나가요.', '트랜잭션 안에서 읽은 객체만 변경이 감지돼요.', 'save가 돌려준 객체가 관리되는 객체예요.'],
           '모든 스텝을 spring-boot-jpa 4.2.0 묶음(Hibernate 7.4.15, H2 메모리 DB)으로 실행해요. 아래 검사 코드가 DB로 나간 SQL과 쿼리 수를 출력해요. 웹은 쓰지 않아요.',
           'save를 부르지 않았는데 UPDATE가 나갔다면, 누가 그 변경을 알아챘을까요?'),
    representative=dict(slug='merge-flush-challenge', expected_action='save가 돌려준 객체에 확인 표시를 붙이고, JDBC로 읽기 전에 flush해요.',
                        acceptance='JDBC로 읽은 제목과 DB의 제목이 모두 「새 제목 (확인)」이고, SELECT 한 번과 UPDATE 한 번이 나가야 해요.',
                        reset='준비 코드와 입력으로 돌아가요.', narration='JDBC가 옛 제목을 읽고 확인 표시가 빠진 것을 보고, 반환 객체와 flush를 차례로 고쳐요.'),
    chapters=[
        dict(title='객체가 테이블의 행이 돼요', objectives=['클래스를 테이블에 연결하고, 한 트랜잭션 안에서 같은 행이 같은 객체로 다뤄지는 것을 실제 SQL로 확인해요.'],
             units=[
                 dict(title='저장하고 다시 읽기',
                      objectives=['@Entity가 없을 때의 실패와 있을 때의 INSERT를 비교해요.',
                                  '트랜잭션 밖과 안에서 같은 메모를 두 번 찾을 때 SELECT 수와 객체가 같은지를 비교해요.'],
                      premise='Main은 스프링 부트 앱을 띄워 H2 메모리 DB에 메모를 저장해요. 아래 검사 코드(SqlLog)가 Sql.watch()부터 Sql.done()까지 DB로 나간 SQL을 한 줄씩 보여 주고 쿼리 수를 세요.',
                      steps=[
                          jpa(slug='map-entity', title='Memo 클래스를 memo 테이블에 연결하세요',
                              objectives=['@Entity를 붙여야 JPA가 클래스를 테이블과 연결하고, save가 INSERT로 나가는 것을 확인해요.'],
                              intro=['입력 한 줄이 메모 제목 하나예요. 메모를 저장하려는데 앱이 시작하자마자 멈춰요.'],
                              know='JPA는 @Entity가 붙은 클래스만 테이블과 연결해요. 이런 클래스를 엔티티라고 해요. @Id 필드는 기본 키 열이 되고, 스프링 부트는 메모리 DB에 그 테이블을 만들어요.',
                              todo=[TODO_RUN_BEFORE + ' 오류 메시지를 확인하세요.',
                                    '`class Memo` 위에 `@Entity`를 붙이세요.',
                                    TODO_RUN_AFTER + ' 저장할 때 나간 SQL을 확인하세요.', TODO_SUBMIT],
                              starter=S1_START, solution=S1_SOLUTION,
                              tests=[(f'{T_SHOP}\n{T_GYM}', saved((1, T_SHOP), (2, T_GYM))),
                                     (T_BOOK, saved((1, T_BOOK))),
                                     (f'{T_WALK}\n{T_BOOK}\n{T_SHOP}', saved((1, T_WALK), (2, T_BOOK), (3, T_SHOP)))],
                              success='메모마다 INSERT가 하나씩 나가고, DB가 매긴 번호가 1부터 채워져요.',
                              complexity=dict(prior='JDBC로 INSERT를 직접 보내 봤어요. 스프링 부트 앱을 띄워 봤어요.',
                                              new='@Entity 매핑과 JpaRepository.save',
                                              changed='Memo 클래스에 @Entity 표시', evidence='Not a managed type 오류와 INSERT 줄', lines=1),
                              narration=[
                                  ('say', '메모 클래스를 DB 테이블에 연결하는 문제예요.', 'text:Memo 클래스를 memo 테이블에 연결하세요'),
                                  ('run', None, 'Not a managed type'),
                                  ('say', 'Not a managed type, 관리되는 타입이 아니래요.', 'output'),
                                  ('say', 'Memo에는 @Id는 있지만 @Entity가 없거든요.', 'code:class Memo {'),
                                  ('patch', *FIX1, '클래스 위에 @Entity를 붙여요.'),
                                  ('run',),
                                  ('say', '메모마다 insert into memo가 하나씩 나갔어요.', 'output'),
                                  ('say', '번호는 DB가 매겨서 1번, 2번으로 채워졌죠.', 'output'),
                                  ('say', C1, 'code:@Entity#2'),
                                  ('submit',)],
                              review={C1: '이슈의 「매핑 하나」 단계에서 가장 흔한 실수예요. 시작 코드(@Id만 있음)가 Not a managed type으로 멈추고, @Table만 붙인 오답도 같은 오류로 거절되는 것을 실행으로 확인해요.'},
                              accepts=[([('@Entity\nclass Memo {', '@Entity\n@jakarta.persistence.Table(name = "memo")\nclass Memo {')],
                                        '테이블 이름을 @Table로 적어 두어도 같은 memo 테이블이에요.')],
                              rejects=[([('@Entity\nclass Memo {', '@jakarta.persistence.Table(name = "memo")\nclass Memo {')],
                                        '@Table은 테이블 이름만 정해요. @Entity가 없으면 여전히 관리되는 타입이 아니에요.')]),
                          jpa(slug='one-context', title='같은 메모를 두 번 찾을 때 SELECT를 한 번만 보내세요',
                              objectives=['한 트랜잭션 안에서는 같은 기본 키의 행이 같은 객체이고, 두 번째 조회는 DB에 묻지 않는 것을 확인해요.'],
                              intro=['메모 하나를 저장해 두었어요. readTwice는 그 메모를 두 번 찾아 두 변수가 같은 객체인지 출력해요.'],
                              know='TransactionTemplate의 executeWithoutResult는 람다 안의 코드를 트랜잭션 하나로 실행해요. 트랜잭션 안에서 읽은 엔티티는 영속성 컨텍스트(persistence context)가 기억해요. 같은 번호를 다시 찾으면 기억한 객체를 돌려줘요.',
                              todo=[TODO_RUN_BEFORE + ' SELECT 수와 같은 객체인지를 확인하세요.',
                                    '`readTwice(memos, id);`를 `tx.executeWithoutResult(status -> readTwice(memos, id));`로 바꾸세요.',
                                    TODO_RUN_AFTER, TODO_SUBMIT],
                              starter=S2_START, solution=S2_SOLUTION,
                              tests=cases('one-context', [T_SHOP, T_GYM]),
                              success='SELECT가 한 번만 나가고, 두 변수가 같은 객체예요.',
                              complexity=dict(prior='@Entity로 저장해 봤어요. SQL 트랜잭션을 BEGIN·COMMIT으로 묶어 봤어요.',
                                              new='트랜잭션 하나에 묶인 영속성 컨텍스트',
                                              changed='readTwice를 트랜잭션 안에서 실행', evidence='SELECT 두 번과 false → 한 번과 true', lines=1),
                              narration=[
                                  ('say', '같은 메모를 두 번 찾을 때 DB에 몇 번 묻는지 보는 문제예요.', 'text:같은 메모를 두 번 찾을 때 SELECT를 한 번만 보내세요'),
                                  ('run',),
                                  ('say', 'SELECT가 두 번 나갔고, 같은 객체는 false예요.', 'output'),
                                  ('say', '트랜잭션 없이 부르면 조회마다 따로 열리고 닫혀요.', 'code:readTwice(memos, id);'),
                                  ('patch', *FIX2, 'readTwice를 트랜잭션 하나 안에서 실행해요.'),
                                  ('run',),
                                  ('say', '이번엔 SELECT가 한 번, 같은 객체는 true예요.', 'output'),
                                  ('say', '두 번째는 기억해 둔 객체를 돌려줘서 DB에 묻지 않았어요.', 'text:같은 번호를 다시 찾으면 기억한 객체를 돌려줘요.'),
                                  ('say', C2, 'code:tx.executeWithoutResult'),
                                  ('submit',)],
                              review={C2: '트랜잭션을 「먼저 열어 두면 된다」고 생각하는 실수예요. 빈 람다를 먼저 실행하고 readTwice를 밖에 둔 오답이 SELECT 두 번과 false로 거절되는 것을 실행으로 확인해요.'},
                              accepts=[([('tx.executeWithoutResult(status -> readTwice(memos, id));', 'tx.execute(status -> {\n                readTwice(memos, id);\n                return null;\n            });')],
                                        '값을 돌려주는 execute로 묶어도 같은 트랜잭션 하나예요.')],
                              rejects=[([('tx.executeWithoutResult(status -> readTwice(memos, id));', 'tx.executeWithoutResult(status -> {});\n            readTwice(memos, id);')],
                                        '빈 트랜잭션을 먼저 실행하면 readTwice는 여전히 트랜잭션 밖이에요.')]),
                      ]),
             ]),
        dict(title='UPDATE는 언제 나가나요', objectives=['객체의 값만 바꿔도 UPDATE가 나가는 조건과 그 SQL이 DB로 나가는 시점을 쿼리 수와 DB 값으로 확인해요.'],
             units=[
                 dict(title='바꾼 값이 DB에 닿기까지',
                      objectives=['트랜잭션 안에서 바꾼 객체만 커밋 때 UPDATE가 나가는 것을 확인해요.',
                                  'flush 전과 뒤에 같은 트랜잭션의 JDBC가 읽는 값을 비교하고, 트랜잭션 밖에서 바꾼 객체를 save로 합쳐요.'],
                      premise='입력 첫 줄은 처음 저장할 제목, 둘째 줄은 바꿀 제목이에요. 검사 코드가 DB로 나간 SQL과 쿼리 수를 보여 주고, 끝에 DB의 제목을 다시 읽어 출력해요.',
                      steps=[
                          jpa(slug='dirty-checking', title='save 없이 바꾼 제목이 DB에 남게 하세요',
                              objectives=['트랜잭션 안에서 읽은 객체의 값만 바꾸면, 커밋할 때 UPDATE가 나가는 것(변경 감지)을 확인해요.'],
                              intro=['rename은 메모를 찾아 제목만 바꿔요. save는 부르지 않아요. 그런데 DB의 제목은 그대로예요.'],
                              know='트랜잭션 안에서 읽은 엔티티는 읽은 순간의 값을 함께 기억해요. 커밋하기 직전에 지금 값과 비교해서, 바뀐 엔티티의 UPDATE를 보내요. 이것을 변경 감지(dirty checking)라고 해요.',
                              todo=[TODO_RUN_BEFORE + ' 객체의 제목과 DB의 제목을 비교하세요.',
                                    '`rename(memos, id, newTitle);`을 `tx.executeWithoutResult`의 람다 안에서 실행하세요.',
                                    TODO_RUN_AFTER + ' UPDATE가 나온 자리를 확인하세요.', TODO_SUBMIT],
                              starter=S3_START, solution=S3_SOLUTION,
                              tests=cases('dirty-checking', [f'{T_SHOP}\n{T_GYM}', f'{T_BOOK}\n{T_WALK}']),
                              success='객체의 제목을 출력한 뒤 UPDATE가 나가고, DB의 제목이 새 제목이에요.',
                              complexity=dict(prior='한 트랜잭션 안의 조회가 같은 객체인 것을 봤어요.', new='변경 감지(커밋 때의 UPDATE)',
                                              changed='rename을 트랜잭션 안에서 실행', evidence='UPDATE 없음과 옛 제목 → 출력 뒤의 UPDATE와 새 제목', lines=1),
                              narration=[
                                  ('say', 'save 없이 제목만 바꿔서 DB까지 바꾸는 문제예요.', 'text:save 없이 바꾼 제목이 DB에 남게 하세요'),
                                  ('run',),
                                  ('say', '객체의 제목은 바뀌었는데, DB의 제목은 그대로예요.', 'output'),
                                  ('say', 'SQL도 SELECT 하나뿐이고 UPDATE가 없어요.', 'output'),
                                  ('patch', *FIX3, 'rename을 트랜잭션 안에서 실행해요.'),
                                  ('run',),
                                  ('say', '객체의 제목을 출력한 다음에 UPDATE가 나갔어요.', 'output'),
                                  ('say', '바꾼 순간이 아니라 커밋할 때 비교해서 보낸 거예요.', 'text:커밋하기 직전에 지금 값과 비교해서, 바뀐 엔티티의 UPDATE를 보내요.'),
                                  ('say', C3, 'code:memo.title = title;'),
                                  ('submit',)],
                              review={C3: '변경 감지를 「객체를 바꾸면 언제나 DB가 바뀐다」로 오해하는 실수예요. 시작 코드(트랜잭션 밖)에서 UPDATE가 없고 DB의 제목이 옛 값인 것, 밖에서 save를 더한 오답이 SELECT를 하나 더 보내 거절되는 것을 실행으로 확인해요.'},
                              accepts=[([('            tx.executeWithoutResult(status -> rename(memos, id, newTitle));',
                                          '            tx.executeWithoutResult(status -> {\n                rename(memos, id, newTitle);\n            });')],
                                        '중괄호 블록으로 감싸도 같은 트랜잭션이에요.')],
                              rejects=[([('            tx.executeWithoutResult(status -> rename(memos, id, newTitle));', '            rename(memos, id, newTitle);'),
                                         ('        System.out.println("객체의 제목: " + memo.title);\n',
                                          '        System.out.println("객체의 제목: " + memo.title);\n        memos.save(memo);\n')],
                                        '트랜잭션 밖에서 save를 부르면 DB의 행을 다시 읽어 합쳐요. 변경 감지가 아니라 SELECT가 하나 더 나가요.')]),
                          jpa(slug='flush-timing', title='JDBC로 읽기 전에 바꾼 제목을 DB로 보내세요',
                              objectives=['변경은 flush 때 DB로 나가고, 같은 트랜잭션의 JDBC는 flush 전에는 옛 값을 읽는 것을 확인해요.'],
                              intro=['이번엔 처음부터 트랜잭션 안에서 제목을 바꿔요. 그다음 같은 트랜잭션에서 JDBC로 제목을 읽어요.'],
                              know='flush는 영속성 컨텍스트에 모인 변경을 SQL로 DB에 보내는 일이에요. 커밋 직전에 저절로 일어나고, memos.flush()로 먼저 할 수도 있어요. flush는 커밋이 아니라서 트랜잭션은 그대로 열려 있어요.',
                              todo=[TODO_RUN_BEFORE + ' JDBC로 읽은 제목과 UPDATE의 자리를 확인하세요.',
                                    '`// 고칠 곳` 줄 아래에 `memos.flush();`를 더하세요.',
                                    TODO_RUN_AFTER, TODO_SUBMIT],
                              starter=S4_START, solution=S4_SOLUTION,
                              tests=cases('flush-timing', [f'{T_SHOP}\n{T_GYM}', f'{T_BOOK}\n{T_WALK}']),
                              success='UPDATE가 JDBC 읽기보다 먼저 나가고, JDBC가 새 제목을 읽어요.',
                              complexity=dict(prior='커밋 때 UPDATE가 나가는 것을 봤어요. JDBC로 SELECT를 보내 봤어요.', new='flush 시점',
                                              changed='JDBC 읽기 앞의 flush', evidence='JDBC의 옛 제목과 뒤늦은 UPDATE → 앞선 UPDATE와 새 제목', lines=1),
                              narration=[
                                  ('say', '바꾼 제목을 JDBC로 읽기 전에 DB로 보내는 문제예요.', 'text:JDBC로 읽기 전에 바꾼 제목을 DB로 보내세요'),
                                  ('run',),
                                  ('say', 'JDBC는 옛 제목을 읽었고, UPDATE는 그 뒤에 나갔어요.', 'output'),
                                  ('say', '변경이 아직 DB로 가지 않고 모여 있었던 거죠.', 'code:memo.title = newTitle;'),
                                  ('patch', *FIX4, 'JDBC로 읽기 전에 flush해요.'),
                                  ('run',),
                                  ('say', '이번엔 UPDATE가 먼저 나가고, JDBC가 새 제목을 읽었어요.', 'output'),
                                  ('say', 'flush는 커밋이 아니에요. 트랜잭션은 그대로 열려 있어요.', 'text:flush는 커밋이 아니라서 트랜잭션은 그대로 열려 있어요.'),
                                  ('say', C4, 'code:memos.flush();'),
                                  ('submit',)],
                              review={C4: '「save를 부르면 바로 DB에 들어간다」는 오해예요. flush 대신 save(memo)를 더한 오답이 시작 코드와 같은 옛 제목을 읽어 거절되는 것을 실행으로 확인해요.'},
                              accepts=[([('                memos.flush();\n', '                memos.saveAndFlush(memo);\n')],
                                        'saveAndFlush도 저장한 뒤 바로 flush해요.')],
                              rejects=[([('                memos.flush();\n', '                memos.save(memo);\n')],
                                        '이미 관리되는 객체의 save는 DB로 보내지 않아요. JDBC는 여전히 옛 제목을 읽어요.')]),
                          jpa(slug='merge-detached', title='트랜잭션 밖에서 고친 메모를 save로 넘기세요',
                              objectives=['트랜잭션이 끝난 뒤 바꾼 객체는 변경이 감지되지 않고, save(merge)로 넘기면 SELECT 뒤 UPDATE가 나가는 것을 확인해요.'],
                              intro=['메모를 앞의 트랜잭션에서 읽어 두고, 트랜잭션이 끝난 뒤에 제목을 바꿨어요. 화면에서 고친 값을 받은 상황이에요.',
                                     '새 트랜잭션은 이 객체를 모르는 채로 끝나요.'],
                              know='트랜잭션이 끝나면 그 안에서 읽은 객체는 더는 지켜보지 않아요. 이런 객체를 save로 넘기면 DB의 행을 읽어 와 넘긴 값을 합쳐요(merge). 그리고 합친 결과인 관리되는 객체를 돌려줘요.',
                              todo=[TODO_RUN_BEFORE + ' 넘길 객체의 제목과 DB의 제목을 비교하세요.',
                                    '`// 고칠 곳` 줄 아래에 `memos.save(edited);`를 더하세요.',
                                    TODO_RUN_AFTER + ' 나간 SQL의 종류와 수를 확인하세요.', TODO_SUBMIT],
                              starter=S5_START, solution=S5_SOLUTION,
                              tests=cases('merge-detached', [f'{T_SHOP}\n{T_GYM}', f'{T_BOOK}\n{T_WALK}']),
                              success='SELECT 한 번 뒤에 UPDATE 한 번이 나가고, DB의 제목이 새 제목이에요.',
                              complexity=dict(prior='트랜잭션 안의 변경 감지와 flush를 봤어요.', new='트랜잭션 밖 객체의 save(merge)',
                                              changed='새 트랜잭션에 객체를 save로 넘기기', evidence='쿼리 0번과 옛 제목 → SELECT·UPDATE와 새 제목', lines=1),
                              narration=[
                                  ('say', '트랜잭션 밖에서 고친 메모를 DB에 반영하는 문제예요.', 'text:트랜잭션 밖에서 고친 메모를 save로 넘기세요'),
                                  ('run',),
                                  ('say', '쿼리는 0번이에요. DB의 제목도 그대로고요.', 'output'),
                                  ('say', '새 트랜잭션은 edited를 모르니 비교할 것도 없죠.', 'code:Memo edited'),
                                  ('patch', *FIX5, 'edited를 save로 넘겨요.'),
                                  ('run',),
                                  ('say', 'SELECT로 행을 읽고, 커밋 때 UPDATE가 나갔어요.', 'output'),
                                  ('say', '읽어 온 행에 넘긴 값을 합친 거예요. 이게 merge예요.', 'text:이런 객체를 save로 넘기면 DB의 행을 읽어 와 넘긴 값을 합쳐요(merge).'),
                                  ('say', C5, 'code:memos.save(edited);'),
                                  ('submit',)],
                              review={C5: 'merge가 넘긴 객체를 관리 대상으로 바꾼다고 오해하는 실수예요. 이 스텝에서는 말로 짚고, 다음 도전의 시작 코드가 넘긴 객체에 붙인 표시가 DB에 남지 않는 것을 실행으로 보여 줘요.'},
                              accepts=[([('                memos.save(edited);\n', '                Memo managed = memos.save(edited);\n')],
                                        '돌려받은 객체를 변수에 받아 두어도 같은 SQL이 나가요.')],
                              rejects=[([('                memos.save(edited);\n', '                Memo again = memos.findById(id).orElseThrow();\n')],
                                        '다시 읽기만 하면 DB의 옛 제목을 읽을 뿐이에요. 고친 값은 어디에도 넘어가지 않아요.')]),
                          jpa(slug='merge-flush-challenge', title='고친 메모에 확인 표시를 붙여 같은 트랜잭션에서 확인하세요',
                              objectives=['save(merge)의 반환 객체와 flush 시점을 함께 써서, 같은 트랜잭션의 JDBC가 최종 제목을 읽게 해요.'],
                              intro=['밖에서 고친 메모를 저장하고, 제목 끝에 「 (확인)」 표시를 붙여요. 그다음 같은 트랜잭션에서 JDBC로 제목을 읽어요.',
                                     'JDBC로 읽은 제목과 DB의 제목이 모두 「새 제목 (확인)」이어야 해요.'],
                              know='고칠 곳은 두 군데예요. 앞의 두 스텝에서 한 것을 함께 써요.',
                              todo=[TODO_RUN_BEFORE + ' JDBC로 읽은 제목과 DB의 제목을 확인하세요.',
                                    '`memos.save(edited)`가 돌려준 객체에 확인 표시를 붙이세요.',
                                    'JDBC로 읽기 전에 `memos.flush();`를 부르세요.',
                                    TODO_RUN_AFTER, TODO_SUBMIT],
                              starter=S6_START, solution=S6_SOLUTION,
                              tests=cases('merge-flush-challenge', [f'{T_SHOP}\n{T_GYM}', f'{T_BOOK}\n{T_WALK}']),
                              success='JDBC로 읽은 제목과 DB의 제목이 모두 「새 제목 (확인)」이에요.',
                              complexity=dict(prior='flush 시점과 save(merge)를 따로 해 봤어요.', new='merge의 반환 객체와 flush를 함께 쓰기',
                                              changed='표시를 붙일 객체와 JDBC 읽기 앞의 flush', evidence='옛 제목·표시 없는 DB → 표시가 붙은 두 제목', lines=3),
                              narration=[
                                  ('say', '고친 메모에 확인 표시를 붙여 같은 트랜잭션에서 읽는 도전이에요.', 'text:고친 메모에 확인 표시를 붙여 같은 트랜잭션에서 확인하세요'),
                                  ('run',),
                                  ('say', 'JDBC는 옛 제목을 읽었어요. DB에는 표시 없는 새 제목이 남았고요.', 'output'),
                                  ('say', '표시를 붙인 edited는 save에 넘긴 객체예요. 관리되는 건 반환 객체죠.', 'code:edited.title = edited.title + " (확인)";'),
                                  ('patch', *FIX6A, '반환 객체에 표시를 붙여요.'),
                                  ('run',),
                                  ('say', 'DB의 제목엔 표시가 붙었어요. 그런데 JDBC는 아직 옛 제목이에요.', 'output'),
                                  ('patch', *FIX6B, 'JDBC로 읽기 전에 flush해요.'),
                                  ('run',),
                                  ('say', '이번엔 JDBC로 읽은 제목과 DB의 제목이 모두 확인 표시를 달았어요.', 'output'),
                                  ('say', C6, 'code:Memo saved = memos.save(edited);'),
                                  ('submit',)],
                              review={C6: 'flush 시점만 고치고 반환 객체를 놓치는 실수예요. 기록된 오답(flush만 더함)이 JDBC와 DB 모두 표시 없는 새 제목을 읽어 거절되는 것을 실행으로 확인해요.'},
                              accepts=[([('                // save가 돌려준 객체가 이 트랜잭션이 지켜보는 객체예요. 표시는 그 객체에 붙여요.\n'
                                          '                Memo saved = memos.save(edited);\n'
                                          '                saved.title = saved.title + " (확인)";\n',
                                          '                // 넘기기 전에 표시를 붙이면 merge가 표시까지 합쳐요.\n'
                                          '                edited.title = edited.title + " (확인)";\n'
                                          '                memos.save(edited);\n')],
                                        'save로 넘기기 전에 표시를 붙여도 merge가 그 값을 합쳐요.')],
                              rejects=[([('                Memo saved = memos.save(edited);\n                saved.title = saved.title + " (확인)";\n',
                                          '                memos.save(edited);\n                edited.title = edited.title + " (확인)";\n')],
                                        'flush만 더하면 표시는 넘긴 객체에 붙어 DB로 가지 않아요.'),
                                       ([('                // JDBC로 읽기 전에 바꾼 내용을 DB로 보내요.\n                memos.flush();\n', '')],
                                        '반환 객체만 고치면 DB에는 남지만, JDBC는 flush 전의 옛 제목을 읽어요.')]),
                      ]),
             ]),
    ],
)
LESSON.update(
    release={'at': '2026-12-07T12:00:00Z', 'summary': 'JPA와 트랜잭션 경계 수업 세 개를 추가했어요.',
             'reason': '이슈 #26(#10 분할)으로 JPA 엔티티와 변경 감지, 조회 횟수(N+1), @Transactional 경계와 낙관적 락을 다루는 선택 수업 세 개를 만들었어요.',
             'details': ['「JPA · 객체를 바꿨는데 UPDATE가 나가요」는 매핑, 한 트랜잭션의 같은 객체, 변경 감지, flush 시점, merge를 6단계로 다뤄요.',
                         '「조회 횟수 · 관계를 늘리면 쿼리가 몇 번 나가나요」는 즉시·지연 로딩, N+1, 페치 조인, 배치 조회를 5단계로 다뤄요.',
                         '「@Transactional · 언제 되돌리고 언제 안 되돌리나요」는 롤백, 같은 클래스 안 호출, 체크 예외 규칙, @Version 충돌과 재시도를 6단계로 다뤄요.',
                         '모든 단계를 spring-boot-jpa 4.2.0 묶음(H2 메모리 DB)으로 실행하고, 실제로 나간 SQL과 쿼리 수, 남은 행, 버전 값으로 채점해요. Spring 묶음을 지원하는 플레이어(v0.1.0-build.203 이상)가 필요해요.',
                         '기존 수업의 순서·문제·학습 기록은 그대로예요. 새 수업은 DB 마무리 수업(버전 열과 재시도) 다음에 연결해요.']},
    openings=['이 수업에서는 메모 객체를 DB 행에 연결하고, 객체를 바꿨을 때 UPDATE가 나가는 까닭을 봐요.',
              '@Entity로 연결하는 것부터 시작해요. 그다음 한 트랜잭션 안의 같은 객체, 변경 감지, flush 시점을 실제 SQL로 확인해요. 마지막엔 밖에서 고친 객체를 합쳐요.'],
    sequence_prerequisites=['spring-boot-first', 'sql-transactions', 'java-jdbc'],
    challenge_reason='merge의 반환 객체와 flush 시점을 함께 고치는 마지막 문제를 spring-boot-jpa 실행의 실제 SQL·쿼리 수와 JDBC·DB에서 다시 읽은 제목으로 채점해요.')
