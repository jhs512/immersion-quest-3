"""R2 조회 횟수(이슈 #26 수업 B): @ManyToOne 기본 즉시 로딩 → 지연 로딩과 트랜잭션 → 페치 조인 → 컬렉션 배치 조회 → 도전.

모든 스텝이 `spring-boot-jpa` 묶음으로 채점해요. 입력 한 줄이 「작성자 제목」 메모 하나라서, 입력을 바꾸면
작성자 수가 달라지고 쿼리 수도 달라져요. 검사 코드(SqlLog)가 나간 SQL과 「쿼리 N번」을 출력해요.
채점은 그 쿼리 수·SQL 종류와 목록 출력으로 해요.
"""
from common import TODO_RUN_BEFORE, TODO_RUN_AFTER, TODO_SUBMIT, java_lesson
from jpa_common import SQL_IMPORTS, SQL_LOG, jpa

ADDED_ON = '2026-12-07'
APPROVAL = dict(
    status='approved', mode='delegated_scope', by='오너의 위임 결정(2026-12-06, 이슈 #10 분할 계획 6절)',
    evidence='2026-12-06 오너 결정: #10을 하위 이슈 #21~#34로 나누고 「사람 검토 없이 위임 진행. 검증은 실제 실행 근거로 보고」. '
             '#26 범위(수업 B: 데이터·관계를 조금 늘려 N+1 관찰 → 페치 조인/배치로 쿼리 수 비교, 옛 초안 원본이 없어 새로 작성)로 만든 수업이에요. '
             '이 PRD와 문제 내용을 사람이 개별 검토했다고 주장하지 않아요.')


def imports(*extra):
    names = sorted(set(['jakarta.persistence.Entity', 'jakarta.persistence.GeneratedValue', 'jakarta.persistence.GenerationType',
                        'jakarta.persistence.Id', 'jakarta.persistence.ManyToOne', 'java.util.HashMap', 'java.util.Map', 'java.util.Scanner',
                        'org.springframework.boot.SpringApplication', 'org.springframework.boot.autoconfigure.SpringBootApplication',
                        'org.springframework.data.jpa.repository.JpaRepository'] + list(extra)))
    return 'package app;\n\n' + ''.join(f'import {n};\n' for n in names) + SQL_IMPORTS


WRITER = """
// 작성자 한 명이 writer 테이블의 한 행이에요.
@Entity
class Writer {
    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    Long id;
    String name;

    protected Writer() {}

    Writer(String name) {
        this.name = name;
    }

    String getName() {
        return name;
    }
}
"""

WRITER_MEMOS = """
// 작성자 한 명이 writer 테이블의 한 행이에요.
@Entity
class Writer {
    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    Long id;
    String name;

    // 이 작성자가 쓴 메모 목록이에요. memo 테이블의 writer_id 열로 찾아요.
    // 고칠 곳: 작성자마다 메모 목록을 따로 읽어요.
    @OneToMany(mappedBy = "writer")
    List<Memo> memos = new ArrayList<>();

    protected Writer() {}

    Writer(String name) {
        this.name = name;
    }

    String getName() {
        return name;
    }

    List<Memo> getMemos() {
        return memos;
    }
}
"""
BATCH_FIX = ("""    // 고칠 곳: 작성자마다 메모 목록을 따로 읽어요.
    @OneToMany(mappedBy = "writer")""", """    // 목록을 처음 쓸 때, 아직 안 읽은 작성자들의 목록을 IN 조건 한 번으로 함께 읽어요.
    @OneToMany(mappedBy = "writer")
    @BatchSize(size = 100)""")


def memo(annotation, note):
    return f"""
// 메모 한 건이에요. 접근은 getter로 해요(지연 로딩 객체는 getter를 불러야 값을 읽어요).
@Entity
class Memo {{
    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    Long id;
    String title;

    // 메모를 쓴 작성자예요. memo 테이블의 writer_id 열이 writer 테이블의 id를 가리켜요.
{note}    {annotation}
    Writer writer;

    protected Memo() {{}}

    Memo(String title, Writer writer) {{
        this.title = title;
        this.writer = writer;
    }}

    String getTitle() {{
        return title;
    }}

    Writer getWriter() {{
        return writer;
    }}
}}
"""


LAZY = '@ManyToOne(fetch = FetchType.LAZY)'
MEMO_LAZY = memo(LAZY, '')
REPOS = """
interface WriterRepository extends JpaRepository<Writer, Long> {}

interface MemoRepository extends JpaRepository<Memo, Long> {}
"""
REPOS_PLAIN = """
interface WriterRepository extends JpaRepository<Writer, Long> {}

interface MemoRepository extends JpaRepository<Memo, Long> {
    // 메모와 작성자를 조인해서 메모 목록을 읽어요.
    // 고칠 곳: 조인은 하지만 작성자 열은 가져오지 않아요.
    @Query("select m from Memo m join m.writer")
    List<Memo> findAllWithWriter();
}
"""
FETCH_FIX = ("""    // 고칠 곳: 조인은 하지만 작성자 열은 가져오지 않아요.
    @Query("select m from Memo m join m.writer")""", """    // join fetch는 조인한 작성자 열까지 가져와 메모의 writer를 채워요.
    @Query("select m from Memo m join fetch m.writer")""")

OPEN = """
@SpringBootApplication
public class Main {
    public static void main(String[] args) {
        try (var context = SpringApplication.run(Main.class, args)) {
            WriterRepository writers = context.getBean(WriterRepository.class);
            MemoRepository memos = context.getBean(MemoRepository.class);
"""
TX_LINE = """            // 람다 안의 코드를 트랜잭션 하나로 실행하는 도구예요.
            TransactionTemplate tx = context.getBean(TransactionTemplate.class);
"""
SEED = """
    // 준비 코드예요. 입력 한 줄이 「작성자 제목」 메모 하나예요. 같은 이름은 같은 작성자예요.
    static void seed(WriterRepository writers, MemoRepository memos) {
        Map<String, Writer> byName = new HashMap<>();
        Scanner in = new Scanner(System.in);
        while (in.hasNextLine()) {
            String[] parts = in.nextLine().split(" ", 2);
            Writer writer = byName.computeIfAbsent(parts[0], name -> writers.save(new Writer(name)));
            memos.save(new Memo(parts[1], writer));
        }
    }
}
"""

# ---------------------------------------------------------------- 1. 기본 즉시 로딩
EAGER_NOTE = '    // 고칠 곳: 작성자를 언제 읽을지 적지 않았어요. @ManyToOne의 기본값은 즉시(EAGER)예요.\n'
S1_START = imports('jakarta.persistence.FetchType') + WRITER + memo('@ManyToOne', EAGER_NOTE) + REPOS + OPEN + """            seed(writers, memos);
            Sql.watch();
            // 메모 제목만 출력해요. 작성자는 쓰지 않아요.
            for (Memo memo : memos.findAll()) {
                System.out.println(memo.getTitle());
            }
            Sql.done();
        }
    }
""" + SEED + SQL_LOG
FIX1 = (EAGER_NOTE + '    @ManyToOne\n', """    // 지연(LAZY)이면 작성자는 실제로 쓸 때 읽어요. 제목만 쓰면 작성자 SELECT가 없어요.
    @ManyToOne(fetch = FetchType.LAZY)
""")
S1_SOLUTION = S1_START.replace(*FIX1)

# ---------------------------------------------------------------- 2. 지연 로딩과 트랜잭션
PRINT_ALL = """
    // 메모마다 제목과 작성자 이름을 출력해요.
    static void printAll(MemoRepository memos) {
        for (Memo memo : memos.findAll()) {
            System.out.println(memo.getTitle() + " - " + memo.getWriter().getName());
        }
    }
"""
S2_START = imports('jakarta.persistence.FetchType', 'org.springframework.transaction.support.TransactionTemplate') + WRITER + MEMO_LAZY + REPOS + OPEN + TX_LINE + """            seed(writers, memos);
            Sql.watch();
            // 고칠 곳: printAll이 트랜잭션 없이 실행돼요.
            printAll(memos);
            Sql.done();
        }
    }
""" + PRINT_ALL + SEED + SQL_LOG
FIX2 = ("""            // 고칠 곳: printAll이 트랜잭션 없이 실행돼요.
            printAll(memos);""", """            // 지연 로딩은 트랜잭션이 열려 있을 때만 작성자를 읽을 수 있어요.
            tx.executeWithoutResult(status -> printAll(memos));""")
S2_SOLUTION = S2_START.replace(*FIX2)

# ---------------------------------------------------------------- 3. 페치 조인
S3_START = imports('jakarta.persistence.FetchType', 'java.util.List', 'org.springframework.data.jpa.repository.Query',
                   'org.springframework.transaction.support.TransactionTemplate') + WRITER + MEMO_LAZY + REPOS_PLAIN + OPEN + TX_LINE + """            seed(writers, memos);
            Sql.watch();
            tx.executeWithoutResult(status -> printAll(memos));
            Sql.done();
        }
    }
""" + PRINT_ALL.replace('memos.findAll()', 'memos.findAllWithWriter()') + SEED + SQL_LOG
S3_SOLUTION = S3_START.replace(*FETCH_FIX)

# ---------------------------------------------------------------- 4. 컬렉션 배치 조회
PRINT_WRITERS = """
    // 작성자마다 이름과 메모 수를 출력해요.
    static void printWriters(WriterRepository writers) {
        for (Writer writer : writers.findAll()) {
            System.out.println(writer.getName() + " 메모 " + writer.getMemos().size() + "개");
        }
    }
"""
B_IMPORTS = ('jakarta.persistence.FetchType', 'jakarta.persistence.OneToMany', 'java.util.ArrayList', 'java.util.List',
             'org.hibernate.annotations.BatchSize', 'org.springframework.transaction.support.TransactionTemplate')
S4_START = imports(*B_IMPORTS) + WRITER_MEMOS + MEMO_LAZY + REPOS + OPEN + TX_LINE + """            seed(writers, memos);
            Sql.watch();
            tx.executeWithoutResult(status -> printWriters(writers));
            Sql.done();
        }
    }
""" + PRINT_WRITERS + SEED + SQL_LOG
S4_SOLUTION = S4_START.replace(*BATCH_FIX)

# ---------------------------------------------------------------- 5. 도전
S5_START = imports(*B_IMPORTS, 'org.springframework.data.jpa.repository.Query') + WRITER_MEMOS.replace(
    '    // 고칠 곳: 작성자마다 메모 목록을 따로 읽어요.\n', '') + MEMO_LAZY + REPOS_PLAIN.replace(
    '    // 고칠 곳: 조인은 하지만 작성자 열은 가져오지 않아요.\n', '') + OPEN + TX_LINE + """            seed(writers, memos);
            // 고칠 곳이 두 군데 있어요. 두 목록의 쿼리 수부터 확인하세요.
            Sql.watch();
            tx.executeWithoutResult(status -> printAll(memos));
            Sql.done();
            Sql.watch();
            tx.executeWithoutResult(status -> printWriters(writers));
            Sql.done();
        }
    }
""" + PRINT_ALL.replace('memos.findAll()', 'memos.findAllWithWriter()') + PRINT_WRITERS + SEED + SQL_LOG
FIX5A = ('    @Query("select m from Memo m join m.writer")', """    // 작성자 열까지 함께 가져와요.
    @Query("select m from Memo m join fetch m.writer")""")
FIX5B = ('    @OneToMany(mappedBy = "writer")\n', """    @OneToMany(mappedBy = "writer")
    // 여러 작성자의 메모 목록을 IN 조건 한 번으로 읽어요.
    @BatchSize(size = 100)
""")
S5_SOLUTION = S5_START.replace(*FIX5A).replace(*FIX5B)

I3 = '김 장보기\n이 운동\n박 독서\n김 청소'
I1 = '김 장보기\n김 운동'
I5 = '김 장보기\n이 운동\n박 독서\n최 산책\n정 빨래'

# 정답 코드를 spring-boot-jpa 4.2.0으로 실제 실행해 기록한 출력이에요(스텝 slug별, 입력 순서대로).
EXPECTED = {
    'eager-default': ['  SQL select m1_0.id,m1_0.title,m1_0.writer_id from memo m1_0\n장보기\n운동\n독서\n청소\n쿼리 1번', '  SQL select m1_0.id,m1_0.title,m1_0.writer_id from memo m1_0\n장보기\n운동\n쿼리 1번', '  SQL select m1_0.id,m1_0.title,m1_0.writer_id from memo m1_0\n장보기\n운동\n독서\n산책\n빨래\n쿼리 1번'],
    'lazy-in-transaction': ['  SQL select m1_0.id,m1_0.title,m1_0.writer_id from memo m1_0\n  SQL select w1_0.id,w1_0.name from writer w1_0 where w1_0.id=?\n장보기 - 김\n  SQL select w1_0.id,w1_0.name from writer w1_0 where w1_0.id=?\n운동 - 이\n  SQL select w1_0.id,w1_0.name from writer w1_0 where w1_0.id=?\n독서 - 박\n청소 - 김\n쿼리 4번', '  SQL select m1_0.id,m1_0.title,m1_0.writer_id from memo m1_0\n  SQL select w1_0.id,w1_0.name from writer w1_0 where w1_0.id=?\n장보기 - 김\n운동 - 김\n쿼리 2번', '  SQL select m1_0.id,m1_0.title,m1_0.writer_id from memo m1_0\n  SQL select w1_0.id,w1_0.name from writer w1_0 where w1_0.id=?\n장보기 - 김\n  SQL select w1_0.id,w1_0.name from writer w1_0 where w1_0.id=?\n운동 - 이\n  SQL select w1_0.id,w1_0.name from writer w1_0 where w1_0.id=?\n독서 - 박\n  SQL select w1_0.id,w1_0.name from writer w1_0 where w1_0.id=?\n산책 - 최\n  SQL select w1_0.id,w1_0.name from writer w1_0 where w1_0.id=?\n빨래 - 정\n쿼리 6번'],
    'fetch-join': ['  SQL select m1_0.id,m1_0.title,w1_0.id,w1_0.name from memo m1_0 join writer w1_0 on w1_0.id=m1_0.writer_id\n장보기 - 김\n운동 - 이\n독서 - 박\n청소 - 김\n쿼리 1번', '  SQL select m1_0.id,m1_0.title,w1_0.id,w1_0.name from memo m1_0 join writer w1_0 on w1_0.id=m1_0.writer_id\n장보기 - 김\n운동 - 김\n쿼리 1번', '  SQL select m1_0.id,m1_0.title,w1_0.id,w1_0.name from memo m1_0 join writer w1_0 on w1_0.id=m1_0.writer_id\n장보기 - 김\n운동 - 이\n독서 - 박\n산책 - 최\n빨래 - 정\n쿼리 1번'],
    'batch-size': ['  SQL select w1_0.id,w1_0.name from writer w1_0\n  SQL select m1_0.writer_id,m1_0.id,m1_0.title from memo m1_0 where m1_0.writer_id in (?, …)\n김 메모 2개\n이 메모 1개\n박 메모 1개\n쿼리 2번', '  SQL select w1_0.id,w1_0.name from writer w1_0\n  SQL select m1_0.writer_id,m1_0.id,m1_0.title from memo m1_0 where m1_0.writer_id=?\n김 메모 2개\n쿼리 2번', '  SQL select w1_0.id,w1_0.name from writer w1_0\n  SQL select m1_0.writer_id,m1_0.id,m1_0.title from memo m1_0 where m1_0.writer_id in (?, …)\n김 메모 1개\n이 메모 1개\n박 메모 1개\n최 메모 1개\n정 메모 1개\n쿼리 2번'],
    'query-count-challenge': ['  SQL select m1_0.id,m1_0.title,w1_0.id,w1_0.name from memo m1_0 join writer w1_0 on w1_0.id=m1_0.writer_id\n장보기 - 김\n운동 - 이\n독서 - 박\n청소 - 김\n쿼리 1번\n  SQL select w1_0.id,w1_0.name from writer w1_0\n  SQL select m1_0.writer_id,m1_0.id,m1_0.title from memo m1_0 where m1_0.writer_id in (?, …)\n김 메모 2개\n이 메모 1개\n박 메모 1개\n쿼리 2번', '  SQL select m1_0.id,m1_0.title,w1_0.id,w1_0.name from memo m1_0 join writer w1_0 on w1_0.id=m1_0.writer_id\n장보기 - 김\n운동 - 김\n쿼리 1번\n  SQL select w1_0.id,w1_0.name from writer w1_0\n  SQL select m1_0.writer_id,m1_0.id,m1_0.title from memo m1_0 where m1_0.writer_id=?\n김 메모 2개\n쿼리 2번', '  SQL select m1_0.id,m1_0.title,w1_0.id,w1_0.name from memo m1_0 join writer w1_0 on w1_0.id=m1_0.writer_id\n장보기 - 김\n운동 - 이\n독서 - 박\n산책 - 최\n빨래 - 정\n쿼리 1번\n  SQL select w1_0.id,w1_0.name from writer w1_0\n  SQL select m1_0.writer_id,m1_0.id,m1_0.title from memo m1_0 where m1_0.writer_id in (?, …)\n김 메모 1개\n이 메모 1개\n박 메모 1개\n최 메모 1개\n정 메모 1개\n쿼리 2번'],
}


def cases(slug, inputs):
    """입력과 기록된 정답 출력(EXPECTED, 정답 코드를 실제로 실행한 결과)을 짝지어요."""
    outputs = EXPECTED.get(slug) or [None] * len(inputs)
    return list(zip(inputs, outputs))


C1 = '조심하세요. 제목만 쓰는데도 작성자 SELECT가 나갔죠? @ManyToOne은 따로 적지 않으면 즉시 읽어요.'
C2 = '조심하세요. 예외를 없애려고 EAGER로 돌리기 쉬워요. 그러면 쓰지 않는 작성자까지 미리 다 읽어요.'
C3 = '조심하세요. join만 쓰면 작성자 열을 가져오지 않아요. 작성자마다 SELECT가 그대로 나가요.'
C4 = '조심하세요. 목록에 EAGER를 붙여도 작성자마다 SELECT가 나가요. 한꺼번에 읽게 하는 건 배치예요.'
C5 = '조심하세요. 한 목록만 고치면 다른 목록은 작성자 수만큼 늘어요. 입력을 바꿔 쿼리 수를 보세요.'

LESSON = java_lesson(
    key='jpa-query-cost', folder='jpa_query_cost', pilot='횟', revision=1,
    category='spring', category_title='Spring', track=None,
    category_evidence='스프링 데이터 JPA의 연관 관계와 조회 횟수를 다루는 수업이에요. JPA 엔티티 수업과 같은 Spring 분류에 들어가요.',
    track_evidence='트랙 없음: 새 수업의 트랙(필수·고급)은 사용자 승인 없이 정하지 않아요.',
    added_on=ADDED_ON, approval=APPROVAL,
    origin='이슈 #26(#10 분할, 2026-12-06 오너 위임 결정) 수업 B로 새로 만든 JPA 조회 횟수 선택 수업. 옛 초안은 원본이 없어 쓰지 않았어요.',
    decided_by='오너 위임: 2026-12-06 #10 분할 계획 결정(자리와 분류는 작성자 판단)',
    after='jpa-entity-lifecycle',
    title='조회 횟수 · 관계를 늘리면 쿼리가 몇 번 나가나요',
    audience='JPA로 엔티티를 저장·조회하고 트랜잭션 안의 변경 감지를 본 자바 학습자. SQL 조인을 써 봤고, 연관 관계가 있는 엔티티를 읽는 것은 처음인 사람',
    prerequisites=['@Entity와 JpaRepository로 저장·조회하고, TransactionTemplate으로 트랜잭션을 묶어 봤어요(JPA 엔티티와 변경 감지).',
                   'SQL에서 두 테이블을 JOIN으로 이어 읽어 봤어요(조인과 묶기).'],
    objectives=['@ManyToOne 연관 관계를 즉시·지연 로딩으로 읽을 때 나가는 SELECT 수를 실제 SQL로 세요.',
                '작성자 수에 따라 늘어나는 N+1 쿼리를 입력을 바꿔 확인해요.',
                '페치 조인과 배치 조회로 쿼리 수를 작성자 수와 상관없이 일정하게 만들어요.'],
    scope=['@ManyToOne(기본 EAGER)과 fetch = FetchType.LAZY, 지연 로딩과 트랜잭션(LazyInitializationException), '
           'N+1 쿼리, @Query의 join과 join fetch, @OneToMany(mappedBy)와 @BatchSize'],
    out_of_scope=['@Transactional과 롤백 규칙(수업 spring-transaction-boundary)', '페이지 나누기', '엔티티 그래프·DTO 조회', '2차 캐시',
                  '양방향 관계의 연관 관계 편의 메서드', 'Hibernate 설정 목록 암기'],
    sources=[
        ('https://jakarta.ee/specifications/persistence/3.2/jakarta-persistence-spec-3.2',
         '@ManyToOne의 fetch 기본값은 EAGER, @OneToMany는 LAZY예요. 페치 조인(JOIN FETCH)은 조회 결과의 연관 엔티티를 함께 채워요.',
         '명세 문서예요. fetch를 적지 않은 @ManyToOne이 제목만 읽는데도 작성자마다 SELECT를 보내고, join fetch가 SELECT 한 번으로 끝나는 것을 spring-boot-jpa 4.2.0(Hibernate 7.4.15) 실행으로 확인해요.'),
        ('https://docs.jboss.org/hibernate/orm/current/userguide/html_single/Hibernate_User_Guide.html',
         '지연 로딩 프록시는 세션(트랜잭션)이 닫힌 뒤에 초기화하면 LazyInitializationException을 던져요. @BatchSize는 아직 안 읽은 여러 연관을 IN 조건 하나로 함께 읽어요.',
         '공식 사용 설명서예요. 트랜잭션 밖의 작성자 이름 읽기가 LazyInitializationException으로 멈추고, @BatchSize가 메모 목록 SELECT를 작성자 수와 상관없이 한 번으로 줄이는 것을 실행으로 확인해요.'),
        ('https://docs.spring.io/spring-data/jpa/reference/jpa/query-methods.html',
         '@Query로 저장소 메서드에 JPQL을 직접 붙일 수 있어요.',
         '공식 참조 문서예요. join과 join fetch의 SELECT 열과 쿼리 수 차이를 실제 SQL로 확인해요.'),
    ],
    description='작성자와 메모를 연결하고, 목록을 읽을 때 SELECT가 몇 번 나가는지 세요. 작성자를 늘리면 늘어나는 쿼리(N+1)를 페치 조인과 배치 조회로 일정하게 줄여요.',
    brief=('@ManyToOne 즉시·지연 로딩, N+1 쿼리, join fetch, @BatchSize를 다뤄요.',
           '메모 목록과 작성자 목록을 함께 출력하면서, 작성자 수가 늘어도 쿼리 수가 그대로이게 고쳐요.',
           ['연관 관계는 언제 읽을지(fetch)를 정해요.', '작성자 수만큼 늘어나는 SELECT가 N+1이에요.', 'join과 join fetch는 가져오는 열이 달라요.'],
           '모든 스텝을 spring-boot-jpa 4.2.0 묶음(Hibernate 7.4.15, H2 메모리 DB)으로 실행해요. 입력 한 줄이 「작성자 제목」 메모 하나이고, 검사 코드가 나간 SQL과 쿼리 수를 출력해요.',
           '작성자가 1000명이면 메모 목록 한 번에 SELECT가 몇 번 나갈까요?'),
    representative=dict(slug='query-count-challenge', expected_action='메모 목록 쿼리를 join fetch로, 작성자의 메모 목록을 @BatchSize로 고쳐요.',
                        acceptance='작성자가 몇 명이든 메모 목록은 쿼리 1번, 작성자 목록은 쿼리 2번이어야 해요.',
                        reset='준비 코드와 입력으로 돌아가요.', narration='작성자 수만큼 늘어난 두 목록의 쿼리 수를 보고, 한 목록씩 고쳐 다시 세요.'),
    chapters=[
        dict(title='관계를 읽는 시점', objectives=['연관 관계를 즉시 읽을 때와 나중에 읽을 때 나가는 SELECT를 비교하고, 지연 로딩에 트랜잭션이 필요한 까닭을 확인해요.'],
             units=[
                 dict(title='작성자는 언제 읽나요',
                      objectives=['fetch를 적지 않은 @ManyToOne이 쓰지 않는 작성자까지 읽는 것을 보고 LAZY로 바꿔요.',
                                  '지연 로딩 작성자를 트랜잭션 밖에서 읽을 때의 예외와, 안에서 읽을 때 늘어나는 SELECT를 확인해요.'],
                      premise='Writer(작성자)와 Memo(메모)가 있고, 메모의 writer가 작성자를 가리켜요. 입력 한 줄이 「작성자 제목」 메모 하나예요. 검사 코드가 나간 SQL과 쿼리 수를 보여 줘요.',
                      steps=[
                          jpa(slug='eager-default', title='제목만 읽을 때 작성자 SELECT를 없애세요',
                              objectives=['@ManyToOne은 기본으로 즉시 로딩이라 쓰지 않는 작성자도 읽는 것을 보고, LAZY로 바꿔 쿼리 수를 줄여요.'],
                              intro=['메모 목록의 제목만 출력해요. 작성자는 쓰지 않아요. 그런데 SQL이 메모 수보다 많이 나가요.'],
                              know='연관 관계는 fetch로 언제 읽을지 정해요. EAGER(즉시)는 메모를 읽을 때 작성자도 바로 읽고, LAZY(지연)는 작성자를 실제로 쓸 때 읽어요. @ManyToOne은 fetch를 적지 않으면 EAGER예요.',
                              todo=[TODO_RUN_BEFORE + ' 작성자 SELECT가 몇 번인지 세어 보세요.',
                                    '`@ManyToOne`을 `@ManyToOne(fetch = FetchType.LAZY)`로 바꾸세요.',
                                    TODO_RUN_AFTER, TODO_SUBMIT],
                              starter=S1_START, solution=S1_SOLUTION,
                              tests=cases('eager-default', [I3, I1, I5]),
                              success='작성자 수와 상관없이 메모 SELECT 한 번, 쿼리 1번이에요.',
                              complexity=dict(prior='엔티티 하나를 저장·조회하고 SQL을 세어 봤어요. SQL 조인을 써 봤어요.',
                                              new='연관 관계의 fetch(EAGER·LAZY)',
                                              changed='@ManyToOne의 fetch 값', evidence='작성자 수만큼의 writer SELECT → 쿼리 1번', lines=1),
                              narration=[
                                  ('say', '제목만 읽는데 나가는 작성자 SELECT를 없애는 문제예요.', 'text:제목만 읽을 때 작성자 SELECT를 없애세요'),
                                  ('run',),
                                  ('say', '메모 SELECT 뒤에 작성자 SELECT가 세 번 나갔어요. 쿼리 4번이에요.', 'output'),
                                  ('say', '작성자가 김·이·박 세 명이라 세 번이에요.', 'output'),
                                  ('patch', *FIX1, '작성자를 지연(LAZY)으로 읽게 바꿔요.'),
                                  ('run',),
                                  ('say', '이번엔 메모 SELECT 하나, 쿼리 1번이에요.', 'output'),
                                  ('say', '작성자를 쓰지 않으니 읽지도 않았어요.', 'text:LAZY(지연)는 작성자를 실제로 쓸 때 읽어요.'),
                                  ('say', C1, 'code:@ManyToOne(fetch = FetchType.LAZY)'),
                                  ('submit',)],
                              review={C1: '@ManyToOne의 기본 fetch가 EAGER인 것을 모르는 실수예요. 시작 코드가 작성자 수만큼 SELECT를 더 보내고, EAGER를 명시한 오답도 같은 쿼리 수로 거절되는 것을 실행으로 확인해요.'},
                              accepts=[([('    @ManyToOne(fetch = FetchType.LAZY)\n', '    @ManyToOne(optional = false, fetch = FetchType.LAZY)\n')],
                                        '작성자가 꼭 있다(optional = false)는 표시를 더해도 LAZY면 같은 SQL이에요.')],
                              rejects=[([('    @ManyToOne(fetch = FetchType.LAZY)\n', '    @ManyToOne(fetch = FetchType.EAGER)\n')],
                                        'EAGER를 적으면 기본값과 같아요. 작성자마다 SELECT가 그대로 나가요.')]),
                          jpa(slug='lazy-in-transaction', title='작성자 이름까지 출력하고 쿼리 수를 세세요',
                              objectives=['지연 로딩 작성자는 트랜잭션 안에서만 읽을 수 있고, 메모마다 작성자 SELECT가 더 나가는 것(N+1)을 확인해요.'],
                              intro=['작성자를 LAZY로 바꾼 상태예요. 이번엔 메모마다 제목과 작성자 이름을 함께 출력해요.',
                                     '그런데 첫 메모에서 예외로 멈춰요.'],
                              know='LAZY 연관은 처음엔 빈 대리 객체(프록시)예요. 이름을 읽는 순간 SELECT로 채워요. 그때 트랜잭션이 닫혀 있으면 LazyInitializationException이 나요.',
                              todo=[TODO_RUN_BEFORE + ' 예외 이름을 확인하세요.',
                                    '`printAll(memos);`를 `tx.executeWithoutResult(status -> printAll(memos));`로 바꾸세요.',
                                    TODO_RUN_AFTER + ' 작성자 SELECT가 나온 자리를 확인하세요.', TODO_SUBMIT],
                              starter=S2_START, solution=S2_SOLUTION,
                              tests=cases('lazy-in-transaction', [I3, I1, I5]),
                              success='메모 SELECT 한 번과, 처음 만나는 작성자마다 SELECT 한 번이 나가요.',
                              complexity=dict(prior='LAZY 작성자가 쓰지 않으면 읽히지 않는 것을 봤어요. 트랜잭션으로 조회를 묶어 봤어요.',
                                              new='지연 로딩 프록시와 트랜잭션, N+1',
                                              changed='printAll을 트랜잭션 안에서 실행', evidence='LazyInitializationException → 작성자마다의 SELECT', lines=1),
                              narration=[
                                  ('say', '작성자 이름까지 출력하고 쿼리 수를 세는 문제예요.', 'text:작성자 이름까지 출력하고 쿼리 수를 세세요'),
                                  ('run', None, 'LazyInitializationException'),
                                  ('say', 'LazyInitializationException이에요. 메모 SELECT 뒤에 멈췄죠.', 'output'),
                                  ('say', '작성자 이름을 읽을 때 트랜잭션이 이미 닫혀 있었거든요.', 'code:memo.getWriter().getName()'),
                                  ('patch', *FIX2, 'printAll을 트랜잭션 안에서 실행해요.'),
                                  ('run',),
                                  ('say', '이름을 처음 읽을 때마다 작성자 SELECT가 하나씩 나갔어요.', 'output'),
                                  ('say', '김의 두 번째 메모 청소엔 SELECT가 없어요. 이미 읽은 작성자거든요.', 'output'),
                                  ('say', '메모 1번에 작성자 N번, 이걸 N+1 쿼리라고 해요.', 'output'),
                                  ('say', C2, 'code:@ManyToOne(fetch = FetchType.LAZY)'),
                                  ('submit',)],
                              review={C2: '지연 로딩 예외를 EAGER로 덮는 흔한 실수예요. EAGER로 바꾼 오답이 예외 없이 끝나지만 작성자 SELECT가 목록 앞에 몰려 나가 거절되는 것을 실행으로 확인해요.'},
                              accepts=[([('            tx.executeWithoutResult(status -> printAll(memos));',
                                          '            tx.executeWithoutResult(status -> {\n                printAll(memos);\n            });')],
                                        '중괄호 블록으로 감싸도 같은 트랜잭션이에요.')],
                              rejects=[([('            tx.executeWithoutResult(status -> printAll(memos));', '            printAll(memos);'),
                                         ('    @ManyToOne(fetch = FetchType.LAZY)\n', '    @ManyToOne(fetch = FetchType.EAGER)\n')],
                                        'EAGER로 돌리면 예외는 사라지지만, 메모를 읽자마자 작성자를 모두 읽어요.')]),
                      ]),
             ]),
        dict(title='쿼리 수를 일정하게', objectives=['작성자 수만큼 늘어나는 SELECT를 페치 조인과 배치 조회로 줄이고, 입력을 바꿔도 쿼리 수가 그대로인지 확인해요.'],
             units=[
                 dict(title='N+1 줄이기',
                      objectives=['join과 join fetch가 가져오는 열과 쿼리 수를 비교해요.',
                                  '작성자의 메모 목록(컬렉션)을 @BatchSize로 한꺼번에 읽어요.'],
                      premise='앞 단원과 같은 작성자와 메모예요. 목록은 트랜잭션 안에서 읽어요. 입력을 바꾸면 작성자 수가 달라져요.',
                      steps=[
                          jpa(slug='fetch-join', title='메모 목록을 SELECT 한 번으로 읽으세요',
                              objectives=['join fetch는 조인한 작성자 열까지 가져와 작성자 SELECT를 없애는 것을 확인해요.'],
                              intro=['저장소의 findAllWithWriter는 메모와 작성자를 조인해요. 그런데 작성자 SELECT가 여전히 따로 나가요.'],
                              know='JPQL의 join은 조건을 걸 때만 작성자 테이블을 써요. 결과로 메모 열만 가져와요. join fetch는 작성자 열까지 가져와서 메모의 writer를 채워요.',
                              todo=[TODO_RUN_BEFORE + ' 첫 SELECT가 가져오는 열과 쿼리 수를 확인하세요.',
                                    '`join m.writer`를 `join fetch m.writer`로 바꾸세요.',
                                    TODO_RUN_AFTER, TODO_SUBMIT],
                              starter=S3_START, solution=S3_SOLUTION,
                              tests=cases('fetch-join', [I3, I1, I5]),
                              success='작성자 수와 상관없이 작성자 열까지 가져오는 SELECT 한 번, 쿼리 1번이에요.',
                              complexity=dict(prior='작성자마다 SELECT가 더 나가는 N+1을 봤어요. SQL JOIN을 써 봤어요.', new='join fetch(페치 조인)',
                                              changed='JPQL의 join을 join fetch로', evidence='메모 열만의 SELECT와 N+1 → 작성자 열까지의 SELECT 한 번', lines=1),
                              narration=[
                                  ('say', '메모 목록을 SELECT 한 번으로 읽는 문제예요.', 'text:메모 목록을 SELECT 한 번으로 읽으세요'),
                                  ('run',),
                                  ('say', '조인은 했는데 작성자 SELECT가 세 번 더 나갔어요.', 'output'),
                                  ('say', '첫 SELECT가 가져온 열을 보세요. 메모 열과 writer_id뿐이에요.', 'output'),
                                  ('patch', *FETCH_FIX, 'join을 join fetch로 바꿔요.'),
                                  ('run',),
                                  ('say', '이번엔 SELECT 하나에 w1_0.name까지 들어 있어요. 쿼리 1번이에요.', 'output'),
                                  ('say', '작성자가 몇 명이든 이 조인 한 번에 함께 읽어요.', 'text:join fetch는 작성자 열까지 가져와서 메모의 writer를 채워요.'),
                                  ('say', C3, 'code:join fetch m.writer'),
                                  ('submit',)],
                              review={C3: 'SQL의 JOIN을 쓰면 연관이 채워진다고 생각하는 실수예요. 시작 코드(join)가 작성자 수만큼 SELECT를 더 보내는 것과, join 대신 EAGER를 붙인 오답도 거절되는 것을 실행으로 확인해요.'},
                              accepts=[([('join fetch m.writer")', 'join fetch m.writer w")')],
                                        '작성자에 별칭 w를 붙여도 같은 SQL이에요.')],
                              rejects=[([('    // join fetch는 조인한 작성자 열까지 가져와 메모의 writer를 채워요.\n    @Query("select m from Memo m join fetch m.writer")',
                                          '    @Query("select m from Memo m join m.writer")'),
                                         ('    @ManyToOne(fetch = FetchType.LAZY)\n', '    @ManyToOne(fetch = FetchType.EAGER)\n')],
                                        'join은 그대로 두고 EAGER를 붙이면 메모를 읽은 뒤 작성자마다 SELECT를 따로 보내요.')]),
                          jpa(slug='batch-size', title='작성자의 메모 목록을 한꺼번에 읽으세요',
                              objectives=['@OneToMany 목록을 작성자마다 따로 읽는 N+1을 보고, @BatchSize로 IN 조건 한 번에 읽어요.'],
                              intro=['이번엔 반대 방향이에요. 작성자마다 이름과 메모 수를 출력해요. Writer의 memos가 그 작성자의 메모 목록이에요.'],
                              know='@OneToMany 목록은 기본이 LAZY라서, 목록을 처음 쓸 때 그 작성자의 메모를 SELECT해요. @BatchSize를 붙이면 아직 안 읽은 여러 작성자의 목록을 IN 조건 하나로 함께 읽어요.',
                              todo=[TODO_RUN_BEFORE + ' 메모 SELECT가 몇 번인지 세어 보세요.',
                                    '`@OneToMany(mappedBy = "writer")` 아래에 `@BatchSize(size = 100)`을 더하세요.',
                                    TODO_RUN_AFTER, TODO_SUBMIT],
                              starter=S4_START, solution=S4_SOLUTION,
                              tests=cases('batch-size', [I3, I1, I5]),
                              success='작성자 SELECT 한 번과 IN 조건의 메모 SELECT 한 번, 쿼리 2번이에요.',
                              complexity=dict(prior='메모 쪽에서 작성자를 읽는 N+1을 join fetch로 줄여 봤어요.', new='컬렉션의 @BatchSize(배치 조회)',
                                              changed='memos 목록에 @BatchSize', evidence='작성자마다의 메모 SELECT → IN 조건 SELECT 한 번', lines=1),
                              narration=[
                                  ('say', '작성자의 메모 목록을 한꺼번에 읽는 문제예요.', 'text:작성자의 메모 목록을 한꺼번에 읽으세요'),
                                  ('run',),
                                  ('say', '작성자 SELECT 뒤에 메모 SELECT가 작성자마다 하나씩, 쿼리 4번이에요.', 'output'),
                                  ('say', '목록의 크기를 물을 때마다 그 작성자의 메모를 읽었어요.', 'code:writer.getMemos().size()'),
                                  ('patch', *BATCH_FIX, '목록에 @BatchSize를 붙여요.'),
                                  ('run',),
                                  ('say', '이번엔 메모 SELECT가 하나예요. where writer_id in 조건이죠.', 'output'),
                                  ('say', '세 작성자의 목록을 한 번에 읽어서 쿼리 2번이에요.', 'output'),
                                  ('say', C4, 'code:@BatchSize(size = 100)'),
                                  ('submit',)],
                              review={C4: '목록을 즉시 읽으면 한 번에 온다고 생각하는 실수예요. 목록에 EAGER를 붙인 오답이 작성자마다 메모 SELECT를 보내 거절되는 것을 실행으로 확인해요.'},
                              accepts=[([('    @BatchSize(size = 100)\n', '    @BatchSize(size = 10)\n')],
                                        '작성자가 크기보다 적으면 크기 10도 같은 SELECT 한 번이에요.')],
                              rejects=[([('    @OneToMany(mappedBy = "writer")\n    @BatchSize(size = 100)\n', '    @OneToMany(mappedBy = "writer", fetch = FetchType.EAGER)\n')],
                                        '목록을 EAGER로 바꿔도 작성자마다 메모 SELECT가 나가요.')]),
                          jpa(slug='query-count-challenge', title='두 목록을 작성자 수와 상관없이 같은 쿼리 수로 읽으세요',
                              objectives=['메모 목록의 작성자와 작성자의 메모 목록을 함께 출력할 때, 두 N+1을 각각 맞는 방법으로 줄여요.'],
                              intro=['메모 목록(제목 - 작성자)과 작성자 목록(이름과 메모 수)을 차례로 출력해요. 목록마다 쿼리 수를 따로 세요.',
                                     '작성자가 몇 명이든 메모 목록은 쿼리 1번, 작성자 목록은 쿼리 2번이어야 해요.'],
                              know='고칠 곳은 두 군데예요. 앞의 두 스텝에서 한 것을 함께 써요. 입력을 바꿔 작성자 수가 달라져도 쿼리 수가 같아야 해요.',
                              todo=[TODO_RUN_BEFORE + ' 두 목록의 쿼리 수를 확인하세요.',
                                    '메모 목록 쿼리의 `join`을 `join fetch`로 바꾸세요.',
                                    '`memos` 목록에 `@BatchSize(size = 100)`을 더하세요.',
                                    TODO_RUN_AFTER, TODO_SUBMIT],
                              starter=S5_START, solution=S5_SOLUTION,
                              tests=cases('query-count-challenge', [I3, I1, I5]),
                              success='작성자 수와 상관없이 메모 목록은 쿼리 1번, 작성자 목록은 쿼리 2번이에요.',
                              complexity=dict(prior='join fetch와 @BatchSize를 따로 써 봤어요.', new='두 방향의 N+1을 함께 줄이기',
                                              changed='메모 목록 쿼리와 작성자의 메모 목록', evidence='쿼리 4번·4번 → 1번·2번', lines=2),
                              narration=[
                                  ('say', '두 목록을 작성자 수와 상관없이 같은 쿼리 수로 읽는 도전이에요.', 'text:두 목록을 작성자 수와 상관없이 같은 쿼리 수로 읽으세요'),
                                  ('run',),
                                  ('say', '메모 목록도 쿼리 4번, 작성자 목록도 쿼리 4번이에요.', 'output'),
                                  ('say', '메모 쪽은 작성자 열을 안 가져와서 늘었어요.', 'code:@Query("select m from Memo m join m.writer")'),
                                  ('patch', *FIX5A, 'join을 join fetch로 바꿔요.'),
                                  ('run',),
                                  ('say', '메모 목록은 쿼리 1번이 됐어요. 작성자 목록은 아직 4번이고요.', 'output'),
                                  ('patch', *FIX5B, '메모 목록에 @BatchSize를 붙여요.'),
                                  ('run',),
                                  ('say', '이번엔 1번과 2번이에요. IN 조건의 SELECT 하나로 읽었어요.', 'output'),
                                  ('say', C5, 'code:@BatchSize(size = 100)'),
                                  ('submit',)],
                              review={C5: '한 방향만 고치고 멈추는 실수예요. 기록된 두 오답(join fetch만, @BatchSize만)이 작성자 수에 따라 늘어나는 다른 목록의 쿼리 수로 거절되는 것을 실행으로 확인해요.'},
                              accepts=[([('    @BatchSize(size = 100)\n', '    @BatchSize(size = 50)\n')],
                                        '작성자가 크기보다 적으면 크기 50도 같은 SELECT 한 번이에요.')],
                              rejects=[([('    @Query("select m from Memo m join fetch m.writer")', '    @Query("select m from Memo m join m.writer")')],
                                        '배치만 더하면 메모 목록은 작성자 수만큼 늘어요.'),
                                       ([('    // 여러 작성자의 메모 목록을 IN 조건 한 번으로 읽어요.\n    @BatchSize(size = 100)\n', '')],
                                        'join fetch만 고치면 작성자 목록은 작성자 수만큼 늘어요.')]),
                      ]),
             ]),
    ],
)
LESSON.update(
    openings=['이 수업에서는 작성자와 메모를 연결하고, 목록을 읽을 때 SELECT가 몇 번 나가는지 세어 봐요.',
              '연관 관계를 언제 읽는지부터 시작해요. 그다음 작성자 수만큼 늘어나는 쿼리를 보고, 페치 조인과 배치 조회로 일정하게 줄여요.'],
    sequence_prerequisites=['jpa-entity-lifecycle', 'sql-join-group'],
    challenge_reason='메모 목록의 join fetch와 작성자 메모 목록의 @BatchSize를 함께 고치는 마지막 문제를 작성자 수가 다른 세 입력의 실제 쿼리 수로 채점해요.')
