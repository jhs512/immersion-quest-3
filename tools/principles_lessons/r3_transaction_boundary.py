"""R3 @Transactional 경계(이슈 #26 수업 C): 정상 롤백 → 같은 클래스 안 호출(프록시 경계) → 체크 예외 롤백 규칙 → @Version 충돌 → 다시 읽어 재시도 → 도전.

모든 스텝이 `spring-boot-jpa` 묶음으로 채점해요. 앞 세 스텝과 도전은 입력 한 줄이 제목 하나이고 빈 줄은 빈 제목이에요.
서비스가 빈 제목에서 예외로 멈춘 뒤 DB에 남은 메모 목록(남은 행)으로 채점해요. @Version 두 스텝은 두 사람이
같은 메모를 읽어 각자 좋아요를 누르는 순서를 준비 코드가 고정해요(스레드·sleep 없음). 실제 SQL(where … and version=?)과
남은 좋아요 수·버전 값으로 채점해요. 「@Transactional이 모든 실패를 되돌린다」고 가르치지 않아요.
"""
from common import TODO_RUN_BEFORE, TODO_RUN_AFTER, TODO_SUBMIT, java_lesson
from jpa_common import SQL_IMPORTS, SQL_LOG, jpa

ADDED_ON = '2026-12-07'
APPROVAL = dict(
    status='approved', mode='delegated_scope', by='오너의 위임 결정(2026-12-06, 이슈 #10 분할 계획 6절)',
    evidence='2026-12-06 오너 결정: #10을 하위 이슈 #21~#34로 나누고 「사람 검토 없이 위임 진행. 검증은 실제 실행 근거로 보고」. '
             '#26 범위(수업 C: 정상 롤백 → 같은 클래스 안 호출 반례 → 체크 예외 롤백 규칙 반례 → @Version 낙관적 락과 충돌 처리, 옛 초안 원본이 없어 새로 작성)로 만든 수업이에요. '
             '이 PRD와 문제 내용을 사람이 개별 검토했다고 주장하지 않아요.')


def imports(*extra, sql=False):
    names = sorted(set(['jakarta.persistence.Entity', 'jakarta.persistence.GeneratedValue', 'jakarta.persistence.GenerationType',
                        'jakarta.persistence.Id', 'org.springframework.boot.SpringApplication',
                        'org.springframework.boot.autoconfigure.SpringBootApplication',
                        'org.springframework.data.jpa.repository.JpaRepository'] + list(extra)))
    return 'package app;\n\n' + ''.join(f'import {n};\n' for n in names) + (SQL_IMPORTS if sql else '')


SERVICE_IMPORTS = ('java.util.ArrayList', 'java.util.List', 'java.util.Scanner', 'org.springframework.stereotype.Service',
                   'org.springframework.transaction.annotation.Transactional')

MEMO = """
// 메모 한 건이 memo 테이블의 한 행이에요.
@Entity
class Memo {
    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    Long id;
    String title;

    protected Memo() {}

    Memo(String title) {
        this.title = title;
    }
}

interface MemoRepository extends JpaRepository<Memo, Long> {}
"""

SERVICE_HEAD = """
// 메모 여러 개를 한 번에 저장하는 서비스예요. 스프링이 만들어서 Main에 건네요.
@Service
class MemoService {
    private final MemoRepository memos;

    MemoService(MemoRepository memos) {
        this.memos = memos;
    }
"""


def add_all(annotation, throws='', exception='IllegalArgumentException'):
    return f"""
    // 제목을 차례로 저장해요. 빈 제목을 만나면 예외로 멈춰요.
{annotation}    public void addAll(List<String> titles){throws} {{
        for (String title : titles) {{
            if (title.isBlank()) {{
                throw new {exception}("빈 제목이 있어요");
            }}
            memos.save(new Memo(title));
        }}
    }}
"""


IMPORT_ALL = """
    // 바깥(Main)에서 부르는 메서드예요. 몇 줄을 받았는지 알리고 addAll에 맡겨요.
{annotation}    public void importAll(List<String> titles){throws} {{
        System.out.println("가져오기: " + titles.size() + "줄");
        addAll(titles);
    }}
"""


def main(call):
    return f"""
@SpringBootApplication
public class Main {{
    public static void main(String[] args) {{
        try (var context = SpringApplication.run(Main.class, args)) {{
            MemoRepository memos = context.getBean(MemoRepository.class);
            MemoService service = context.getBean(MemoService.class);
            // 서비스 객체의 실제 클래스 이름이에요. 스프링이 감싼 객체인지 볼 수 있어요.
            System.out.println("서비스: " + service.getClass().getSimpleName());
            try {{
                service.{call}(readLines());
                System.out.println("저장 성공");
            }} catch (Exception e) {{
                System.out.println("실패: " + e.getMessage());
            }}
            // 예외가 난 뒤 DB에 남은 메모를 다시 읽어요.
            System.out.println("남은 메모: " + memos.findAll().stream().map(memo -> memo.title).toList());
        }}
    }}

    // 준비 코드예요. 입력의 모든 줄을 제목 목록으로 읽어요. 빈 줄은 빈 제목이에요.
    static List<String> readLines() {{
        List<String> lines = new ArrayList<>();
        Scanner in = new Scanner(System.in);
        while (in.hasNextLine()) {{
            lines.add(in.nextLine());
        }}
        return lines;
    }}
}}
"""


# ---------------------------------------------------------------- 1. 정상 롤백
NOTE1 = '    // 고칠 곳: 여러 번의 저장을 트랜잭션 하나로 묶는 표시가 없어요.\n'
S1_START = imports(*SERVICE_IMPORTS) + MEMO + SERVICE_HEAD + add_all(NOTE1) + '}\n' + main('addAll')
FIX1 = (NOTE1, """    // 이 메서드 전체가 트랜잭션 하나예요. 런타임 예외로 끝나면 앞의 저장까지 되돌려요.
    @Transactional
""")
S1_SOLUTION = S1_START.replace(*FIX1)

# ---------------------------------------------------------------- 2. 같은 클래스 안 호출
NOTE2 = '    // 고칠 곳: 트랜잭션 표시는 addAll에만 있어요.\n'
TX = '    @Transactional\n'
S2_START = imports(*SERVICE_IMPORTS) + MEMO + SERVICE_HEAD + IMPORT_ALL.format(annotation=NOTE2, throws='') + \
    add_all(TX) + '}\n' + main('importAll')
FIX2 = (NOTE2, """    // 바깥에서 들어오는 이 메서드에 붙여야 스프링의 대리 객체(프록시)가 트랜잭션을 열어요.
    @Transactional
""")
S2_SOLUTION = S2_START.replace(*FIX2)

# ---------------------------------------------------------------- 3. 체크 예외 롤백 규칙
CHECKED = """
// 저장 규칙을 어긴 입력을 알리는 체크 예외예요. 부르는 쪽이 반드시 처리해야 해요.
class InvalidTitleException extends Exception {
    InvalidTitleException(String message) {
        super(message);
    }
}
"""
NOTE3 = '    // 고칠 곳: 체크 예외로 끝날 때 되돌릴지 적지 않았어요.\n    @Transactional\n'
S3_START = imports(*SERVICE_IMPORTS) + MEMO + CHECKED + SERVICE_HEAD + \
    add_all(NOTE3, ' throws InvalidTitleException', 'InvalidTitleException') + '}\n' + main('addAll')
FIX3 = (NOTE3, """    // 기본 규칙은 런타임 예외만 되돌려요. 이 체크 예외도 되돌리라고 적어요.
    @Transactional(rollbackFor = InvalidTitleException.class)
""")
S3_SOLUTION = S3_START.replace(*FIX3)

# ---------------------------------------------------------------- 4·5. @Version
LIKES_MEMO = """
// 메모 한 건이에요. 좋아요 수와 버전 열이 있어요.
@Entity
class Memo {{
    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    Long id;
    String title;
    int likes;

{version}    Long version;

    protected Memo() {{}}

    Memo(String title) {{
        this.title = title;
    }}
}}

interface MemoRepository extends JpaRepository<Memo, Long> {{}}
"""
NOTE4 = '    // 고칠 곳: 이 열을 버전으로 쓰라는 표시가 없어요. 지금은 아무도 값을 올리지 않아요.\n'
VERSION = '    // 저장할 때마다 JPA가 1씩 올리고, UPDATE의 where에 읽었던 버전을 붙여요.\n    @Version\n'


def likes_main(catch_body):
    return """
@SpringBootApplication
public class Main {
    public static void main(String[] args) {
        try (var context = SpringApplication.run(Main.class, args)) {
            MemoRepository memos = context.getBean(MemoRepository.class);
            Long id = memos.save(new Memo(new Scanner(System.in).nextLine())).id;
            // 두 사람이 같은 메모를 각자 읽어 가요. 둘 다 좋아요 0개를 봤어요.
            Memo seenByA = memos.findById(id).orElseThrow();
            Memo seenByB = memos.findById(id).orElseThrow();
            Sql.watch();
            // A가 먼저 좋아요를 누르고 저장해요.
            seenByA.likes++;
            memos.save(seenByA);
            System.out.println("A 저장");
            // B는 자기가 읽은 좋아요 0개에 1을 더해 저장해요.
            seenByB.likes++;
            try {
                memos.save(seenByB);
                System.out.println("B 저장");
            } catch (ObjectOptimisticLockingFailureException e) {
""" + catch_body + """            }
            Sql.done();
            Memo last = memos.findById(id).orElseThrow();
            System.out.println("좋아요 " + last.likes + "개, 버전 " + last.version);
        }
    }
}
"""


LIKE_IMPORTS = ('jakarta.persistence.Version', 'java.util.Scanner', 'org.springframework.orm.ObjectOptimisticLockingFailureException')
CATCH4 = '                System.out.println("B 충돌: 그사이 다른 사람이 먼저 저장했어요");\n'
S4_START = imports(*LIKE_IMPORTS, sql=True) + LIKES_MEMO.format(version=NOTE4) + likes_main(CATCH4) + SQL_LOG
FIX4 = (NOTE4, VERSION)
S4_SOLUTION = S4_START.replace(*FIX4)

NOTE5 = '                // 고칠 곳: 충돌을 알리기만 해요. B의 좋아요는 버려져요.\n'
CATCH5 = '                System.out.println("B 충돌: 다시 읽어서 해요");\n' + NOTE5
S5_START = imports(*LIKE_IMPORTS, sql=True) + LIKES_MEMO.format(version=VERSION) + likes_main(CATCH5) + SQL_LOG
FIX5 = (NOTE5, """                // 지금 DB의 메모를 다시 읽어 그 값에 좋아요를 더해요. 버전도 새로 읽어요.
                Memo fresh = memos.findById(id).orElseThrow();
                fresh.likes++;
                memos.save(fresh);
""")
S5_SOLUTION = S5_START.replace(*FIX5)

# ---------------------------------------------------------------- 6. 도전
NOTE6 = '    // 고칠 곳이 있어요. 실행해서 남은 메모부터 확인하세요.\n'
S6_START = imports(*SERVICE_IMPORTS) + MEMO + CHECKED + SERVICE_HEAD + \
    IMPORT_ALL.format(annotation=NOTE6, throws=' throws InvalidTitleException') + \
    add_all(TX, ' throws InvalidTitleException', 'InvalidTitleException') + '}\n' + main('importAll')
FIX6 = (NOTE6, """    // 바깥에서 들어오는 메서드에 붙이고, 체크 예외도 되돌리라고 적어요.
    @Transactional(rollbackFor = InvalidTitleException.class)
""")
S6_SOLUTION = S6_START.replace(*FIX6)

FAIL_MID = '장보기\n운동\n\n독서'
ALL_OK = '장보기\n운동'
FAIL_SECOND = '독서\n\n산책'

# 정답 코드를 spring-boot-jpa 4.2.0으로 실제 실행해 기록한 출력이에요(스텝 slug별, 입력 순서대로).
EXPECTED = {
    'rollback-runtime': ['서비스: MemoService$$SpringCGLIB$$0\n실패: 빈 제목이 있어요\n남은 메모: []', '서비스: MemoService$$SpringCGLIB$$0\n저장 성공\n남은 메모: [장보기, 운동]', '서비스: MemoService$$SpringCGLIB$$0\n실패: 빈 제목이 있어요\n남은 메모: []'],
    'self-invocation': ['서비스: MemoService$$SpringCGLIB$$0\n가져오기: 4줄\n실패: 빈 제목이 있어요\n남은 메모: []', '서비스: MemoService$$SpringCGLIB$$0\n가져오기: 2줄\n저장 성공\n남은 메모: [장보기, 운동]', '서비스: MemoService$$SpringCGLIB$$0\n가져오기: 3줄\n실패: 빈 제목이 있어요\n남은 메모: []'],
    'checked-rollback': ['서비스: MemoService$$SpringCGLIB$$0\n실패: 빈 제목이 있어요\n남은 메모: []', '서비스: MemoService$$SpringCGLIB$$0\n저장 성공\n남은 메모: [장보기, 운동]', '서비스: MemoService$$SpringCGLIB$$0\n실패: 빈 제목이 있어요\n남은 메모: []'],
    'version-conflict': ['  SQL select m1_0.id,m1_0.likes,m1_0.title,m1_0.version from memo m1_0 where m1_0.id=?\n  SQL update memo set likes=?,title=?,version=? where id=? and version=?\nA 저장\n  SQL select m1_0.id,m1_0.likes,m1_0.title,m1_0.version from memo m1_0 where m1_0.id=?\nB 충돌: 그사이 다른 사람이 먼저 저장했어요\n쿼리 3번\n좋아요 1개, 버전 1', '  SQL select m1_0.id,m1_0.likes,m1_0.title,m1_0.version from memo m1_0 where m1_0.id=?\n  SQL update memo set likes=?,title=?,version=? where id=? and version=?\nA 저장\n  SQL select m1_0.id,m1_0.likes,m1_0.title,m1_0.version from memo m1_0 where m1_0.id=?\nB 충돌: 그사이 다른 사람이 먼저 저장했어요\n쿼리 3번\n좋아요 1개, 버전 1'],
    'retry-after-conflict': ['  SQL select m1_0.id,m1_0.likes,m1_0.title,m1_0.version from memo m1_0 where m1_0.id=?\n  SQL update memo set likes=?,title=?,version=? where id=? and version=?\nA 저장\n  SQL select m1_0.id,m1_0.likes,m1_0.title,m1_0.version from memo m1_0 where m1_0.id=?\nB 충돌: 다시 읽어서 해요\n  SQL select m1_0.id,m1_0.likes,m1_0.title,m1_0.version from memo m1_0 where m1_0.id=?\n  SQL select m1_0.id,m1_0.likes,m1_0.title,m1_0.version from memo m1_0 where m1_0.id=?\n  SQL update memo set likes=?,title=?,version=? where id=? and version=?\n쿼리 6번\n좋아요 2개, 버전 2', '  SQL select m1_0.id,m1_0.likes,m1_0.title,m1_0.version from memo m1_0 where m1_0.id=?\n  SQL update memo set likes=?,title=?,version=? where id=? and version=?\nA 저장\n  SQL select m1_0.id,m1_0.likes,m1_0.title,m1_0.version from memo m1_0 where m1_0.id=?\nB 충돌: 다시 읽어서 해요\n  SQL select m1_0.id,m1_0.likes,m1_0.title,m1_0.version from memo m1_0 where m1_0.id=?\n  SQL select m1_0.id,m1_0.likes,m1_0.title,m1_0.version from memo m1_0 where m1_0.id=?\n  SQL update memo set likes=?,title=?,version=? where id=? and version=?\n쿼리 6번\n좋아요 2개, 버전 2'],
    'boundary-challenge': ['서비스: MemoService$$SpringCGLIB$$0\n가져오기: 4줄\n실패: 빈 제목이 있어요\n남은 메모: []', '서비스: MemoService$$SpringCGLIB$$0\n가져오기: 2줄\n저장 성공\n남은 메모: [장보기, 운동]', '서비스: MemoService$$SpringCGLIB$$0\n가져오기: 3줄\n실패: 빈 제목이 있어요\n남은 메모: []'],
}


def cases(slug, inputs):
    """입력과 기록된 정답 출력(EXPECTED, 정답 코드를 실제로 실행한 결과)을 짝지어요."""
    outputs = EXPECTED.get(slug) or [None] * len(inputs)
    return list(zip(inputs, outputs))


C1 = '조심하세요. 아무 메서드에나 붙이면 되는 게 아니에요. 스프링이 건넨 빈의 메서드여야 해요.'
C2 = '조심하세요. 같은 클래스 안에서 부르면 프록시를 거치지 않아요. 그래서 표시가 있어도 무시돼요.'
C3 = '조심하세요. @Transactional은 모든 실패를 되돌리지 않아요. 체크 예외는 기본으로 커밋해요.'
C4 = '조심하세요. 버전 열을 두기만 하면 아무 일도 안 해요. @Version이 있어야 조건을 붙여요.'
C5 = '조심하세요. 충돌한 seenByB를 그대로 다시 저장하면 또 충돌해요. 버전이 낡았거든요.'
C6 = '조심하세요. 한 가지만 고치면 메모가 남아요. 들어오는 자리와 예외 종류를 함께 보세요.'

LESSON = java_lesson(
    key='spring-transaction-boundary', folder='spring_transaction_boundary', pilot='잠', revision=1,
    category='spring', category_title='Spring', track=None,
    category_evidence='스프링의 선언적 트랜잭션(@Transactional)과 JPA 낙관적 락을 다루는 수업이에요. JPA 엔티티 수업과 같은 Spring 분류에 들어가요.',
    track_evidence='트랙 없음: 새 수업의 트랙(필수·고급)은 사용자 승인 없이 정하지 않아요.',
    added_on=ADDED_ON, approval=APPROVAL,
    origin='이슈 #26(#10 분할, 2026-12-06 오너 위임 결정) 수업 C로 새로 만든 @Transactional·낙관적 락 선택 수업. 옛 초안은 원본이 없어 쓰지 않았어요.',
    decided_by='오너 위임: 2026-12-06 #10 분할 계획 결정(자리와 분류는 작성자 판단)',
    after='jpa-query-cost',
    title='@Transactional · 언제 되돌리고 언제 안 되돌리나요',
    audience='JPA로 저장·조회하고 TransactionTemplate으로 트랜잭션을 묶어 본 자바 학습자. 격리 수준과 버전 열 재시도를 SQL로 본 사람',
    prerequisites=['TransactionTemplate으로 트랜잭션을 묶고, 변경 감지와 save(merge)를 봤어요(JPA 엔티티와 변경 감지).',
                   '격리 수준과 잠금으로 동시에 고치는 문제를 봤어요(격리와 잠금).',
                   '버전 열을 조건에 붙인 UPDATE로 덮어쓰기를 들켜 봤어요(버전 열과 재시도).'],
    objectives=['@Transactional이 붙은 빈 메서드가 런타임 예외로 끝나면 앞의 저장까지 되돌리는 것을 남은 행으로 확인해요.',
                '같은 클래스 안의 호출과 체크 예외처럼 @Transactional이 되돌리지 않는 경우를 실행으로 찾아 고쳐요.',
                '@Version으로 덮어쓰기를 충돌로 바꾸고, 충돌하면 다시 읽어 재시도해 좋아요 수와 버전 값을 맞춰요.'],
    scope=['@Transactional과 스프링이 만든 대리 객체(프록시), 런타임 예외 롤백, 같은 클래스 안 호출(self-invocation), '
           '체크 예외의 기본 커밋과 rollbackFor, @Version과 where … and version=?, ObjectOptimisticLockingFailureException, 다시 읽어 재시도'],
    out_of_scope=['전파 속성(propagation)과 중첩 트랜잭션', '격리 수준 설정', '비관적 락(SELECT … FOR UPDATE)', '스레드로 만든 동시 실행',
                  'AOP 내부 구현', '스키마 마이그레이션', '웹 요청'],
    sources=[
        ('https://docs.spring.io/spring-framework/reference/data-access/transaction/declarative/annotations.html',
         '프록시 방식에서는 프록시를 거쳐 들어온 바깥 호출만 가로채요. 같은 객체 안의 메서드가 다른 @Transactional 메서드를 불러도 실행 중에 트랜잭션이 생기지 않아요.',
         '공식 참조 문서예요. 서비스의 클래스 이름이 MemoService$$SpringCGLIB$$0인 것, importAll이 부른 addAll의 표시가 무시되어 메모가 남는 것을 spring-boot-jpa 4.2.0 실행으로 확인해요.'),
        ('https://docs.spring.io/spring-framework/reference/data-access/transaction/declarative/rolling-back.html',
         '기본 설정은 런타임 예외와 Error에서만 되돌리고, 체크 예외에서는 커밋해요. rollbackFor로 되돌릴 예외를 더할 수 있어요.',
         '공식 참조 문서예요. 체크 예외로 끝난 @Transactional 메서드가 앞의 저장을 남기고, rollbackFor를 적으면 남은 메모가 없는 것을 실행으로 확인해요.'),
        ('https://jakarta.ee/specifications/persistence/3.2/jakarta-persistence-spec-3.2',
         '@Version 필드는 낙관적 잠금에 쓰여요. 갱신할 때 버전을 확인하고 올리며, 버전이 다르면 낙관적 잠금 예외로 알려요.',
         '명세 문서예요. UPDATE에 and version=?이 붙고, 낡은 버전으로 저장한 B가 ObjectOptimisticLockingFailureException으로 거절되는 것을 Hibernate 7.4.15 실행으로 확인해요.'),
    ],
    description='여러 저장을 @Transactional로 묶어 실패하면 되돌려요. 같은 클래스 안 호출과 체크 예외처럼 되돌리지 않는 경우를 직접 찾고, @Version으로 덮어쓰기를 충돌로 바꿔 다시 시도해요.',
    brief=('@Transactional과 프록시, 런타임 예외 롤백, 같은 클래스 안 호출, 체크 예외와 rollbackFor, @Version 충돌과 재시도를 다뤄요.',
           '바깥에서 부르는 가져오기 메서드가 빈 제목의 체크 예외로 멈출 때, 앞의 저장이 하나도 남지 않게 고쳐요.',
           ['@Transactional은 프록시를 거친 호출에만 걸려요.', '체크 예외는 기본으로 커밋해요.', '@Version은 덮어쓰기를 충돌로 바꿔요.'],
           '모든 스텝을 spring-boot-jpa 4.2.0 묶음(H2 메모리 DB)으로 실행해요. 예외가 난 뒤 DB에 남은 메모와, 좋아요 수·버전 값을 다시 읽어 채점해요. 두 사람의 저장 순서는 준비 코드가 정해 둬요.',
           '@Transactional을 붙였는데도 실패한 저장이 남았다면, 무엇부터 의심할까요?'),
    representative=dict(slug='boundary-challenge', expected_action='바깥에서 부르는 importAll에 rollbackFor를 적은 @Transactional을 붙여요.',
                        acceptance='빈 제목이 있으면 남은 메모가 없고, 모두 정상이면 모두 남아야 해요.',
                        reset='준비 코드와 입력으로 돌아가요.', narration='남은 메모를 보고 프록시를 거치는 자리와 체크 예외 규칙을 차례로 맞춰요.'),
    chapters=[
        dict(title='실패하면 되돌려요', objectives=['@Transactional이 되돌리는 경우와 되돌리지 않는 경우를 남은 행으로 구별해요.'],
             units=[
                 dict(title='남은 메모로 보는 롤백',
                      objectives=['@Transactional을 붙인 서비스 메서드가 런타임 예외로 끝나면 앞의 저장이 되돌려지고, 서비스가 프록시로 바뀌는 것을 확인해요.',
                                  '같은 클래스 안 호출과 체크 예외에서는 표시가 있어도 커밋되는 것을 보고 고쳐요.'],
                      premise='입력 한 줄이 메모 제목 하나이고, 빈 줄은 빈 제목이에요. 서비스는 제목을 차례로 저장하다가 빈 제목에서 예외로 멈춰요. Main은 서비스의 클래스 이름과, 예외 뒤에 DB에 남은 메모를 출력해요.',
                      steps=[
                          jpa(slug='rollback-runtime', title='빈 제목에서 멈추면 앞의 저장도 남지 않게 하세요',
                              objectives=['@Transactional을 붙이면 메서드 전체가 트랜잭션 하나가 되고, 런타임 예외로 끝나면 앞의 저장까지 되돌리는 것을 확인해요.'],
                              intro=['addAll은 제목을 하나씩 저장해요. 셋째 줄이 빈 제목이라 예외로 멈춰요. 그런데 앞의 두 메모는 DB에 남아요.'],
                              know='@Transactional을 붙인 메서드는 시작할 때 트랜잭션을 열고, 정상으로 끝나면 커밋해요. 런타임 예외로 끝나면 되돌려요(롤백). 스프링은 이 일을 하려고 서비스를 대리 객체(프록시)로 감싸서 건네요.',
                              todo=[TODO_RUN_BEFORE + ' 서비스의 클래스 이름과 남은 메모를 확인하세요.',
                                    '`addAll` 메서드 위에 `@Transactional`을 붙이세요.',
                                    TODO_RUN_AFTER, TODO_SUBMIT],
                              starter=S1_START, solution=S1_SOLUTION,
                              tests=cases('rollback-runtime', [FAIL_MID, ALL_OK, FAIL_SECOND]),
                              success='빈 제목이 있으면 남은 메모가 없고, 모두 정상이면 모두 남아요.',
                              complexity=dict(prior='TransactionTemplate으로 트랜잭션을 묶어 봤어요. SQL에서 ROLLBACK을 해 봤어요.',
                                              new='@Transactional과 런타임 예외 롤백',
                                              changed='addAll에 @Transactional', evidence='남은 메모 [장보기, 운동] → [], 서비스 클래스 이름', lines=1),
                              narration=[
                                  ('say', '빈 제목에서 멈출 때 앞의 저장도 남기지 않는 문제예요.', 'text:빈 제목에서 멈추면 앞의 저장도 남지 않게 하세요'),
                                  ('run',),
                                  ('say', '실패했는데 장보기와 운동이 남았어요.', 'output'),
                                  ('say', '저장마다 따로 커밋됐거든요. 묶는 표시가 없어요.', 'code:public void addAll'),
                                  ('patch', *FIX1, 'addAll 위에 @Transactional을 붙여요.'),
                                  ('run',),
                                  ('say', '이번엔 남은 메모가 빈 목록이에요. 앞의 저장까지 되돌렸어요.', 'output'),
                                  ('say', '서비스 이름 뒤엔 SpringCGLIB가 붙었어요. 스프링이 감싼 프록시예요.', 'output'),
                                  ('say', C1, 'code:@Transactional'),
                                  ('submit',)],
                              review={C1: '@Transactional을 스프링 빈이 아닌 곳에 붙이는 실수예요. Main의 static main에 붙인 오답이 남은 메모 [장보기, 운동]으로 거절되는 것을 실행으로 확인해요.'},
                              accepts=[([('    // 이 메서드 전체가 트랜잭션 하나예요. 런타임 예외로 끝나면 앞의 저장까지 되돌려요.\n    @Transactional\n', ''),
                                         ('@Service\nclass MemoService {', '@Service\n@Transactional\nclass MemoService {')],
                                        '클래스에 붙이면 그 클래스의 public 메서드 모두에 걸려요.')],
                              rejects=[([('    // 이 메서드 전체가 트랜잭션 하나예요. 런타임 예외로 끝나면 앞의 저장까지 되돌려요.\n    @Transactional\n', ''),
                                         ('    public static void main(String[] args) {', '    @Transactional\n    public static void main(String[] args) {')],
                                        'static main은 스프링이 감싸는 빈 메서드가 아니라서 표시가 무시돼요.')]),
                          jpa(slug='self-invocation', title='바깥에서 부르는 메서드에 트랜잭션을 거세요',
                              objectives=['같은 클래스 안에서 부른 @Transactional 메서드는 프록시를 거치지 않아 트랜잭션이 생기지 않는 것을 확인해요.'],
                              intro=['이번엔 Main이 importAll을 불러요. importAll은 같은 클래스의 addAll을 불러요. addAll에는 @Transactional이 있어요.',
                                     '서비스는 프록시인데, 빈 제목에서 멈춘 뒤 앞의 메모가 남아요.'],
                              know='프록시는 바깥에서 들어오는 호출만 가로채요. importAll 안의 addAll(titles)는 this.addAll이라서 프록시를 거치지 않아요. 그래서 addAll의 표시는 이 호출에서 쓰이지 않아요.',
                              todo=[TODO_RUN_BEFORE + ' 서비스의 클래스 이름과 남은 메모를 확인하세요.',
                                    '`importAll` 메서드 위에 `@Transactional`을 붙이세요.',
                                    TODO_RUN_AFTER, TODO_SUBMIT],
                              starter=S2_START, solution=S2_SOLUTION,
                              tests=cases('self-invocation', [FAIL_MID, ALL_OK, FAIL_SECOND]),
                              success='빈 제목이 있으면 남은 메모가 없고, 모두 정상이면 모두 남아요.',
                              complexity=dict(prior='@Transactional과 프록시, 런타임 예외 롤백을 봤어요.', new='같은 클래스 안 호출과 프록시 경계',
                                              changed='바깥에서 들어오는 importAll에 @Transactional', evidence='프록시인데도 남은 메모 → 빈 목록', lines=1),
                              narration=[
                                  ('say', '바깥에서 부르는 메서드에 트랜잭션을 거는 문제예요.', 'text:바깥에서 부르는 메서드에 트랜잭션을 거세요'),
                                  ('run',),
                                  ('say', '서비스는 프록시인데, 장보기와 운동이 남았어요.', 'output'),
                                  ('say', 'addAll은 importAll 안에서 불렸어요. 프록시를 거치지 않았죠.', 'code:addAll(titles);'),
                                  ('patch', *FIX2, 'importAll 위에 @Transactional을 붙여요.'),
                                  ('run',),
                                  ('say', '이번엔 아무 메모도 남지 않았어요.', 'output'),
                                  ('say', 'Main에서 들어온 importAll 호출을 프록시가 가로챘어요.', 'text:프록시는 바깥에서 들어오는 호출만 가로채요.'),
                                  ('say', C2, 'code:addAll(titles);'),
                                  ('submit',)],
                              review={C2: '이슈의 「같은 클래스 안 호출(프록시 경계) 반례」예요. 시작 코드가 프록시인데도 메모를 남기고, addAll에 rollbackFor만 더한 오답도 메모를 남겨 거절되는 것을 실행으로 확인해요.'},
                              accepts=[([('    // 바깥에서 들어오는 이 메서드에 붙여야 스프링의 대리 객체(프록시)가 트랜잭션을 열어요.\n    @Transactional\n', ''),
                                         ('@Service\nclass MemoService {', '@Service\n@Transactional\nclass MemoService {')],
                                        '클래스에 붙이면 바깥에서 들어오는 importAll에도 걸려요.')],
                              rejects=[([('    // 바깥에서 들어오는 이 메서드에 붙여야 스프링의 대리 객체(프록시)가 트랜잭션을 열어요.\n    @Transactional\n', ''),
                                         ('    @Transactional\n    public void addAll', '    @Transactional(rollbackFor = Exception.class)\n    public void addAll')],
                                        '되돌릴 예외를 늘려도 addAll의 표시는 같은 클래스 안 호출에서 쓰이지 않아요.')]),
                          jpa(slug='checked-rollback', title='체크 예외로 멈출 때도 되돌리세요',
                              objectives=['@Transactional은 기본으로 런타임 예외만 되돌리고 체크 예외는 커밋하는 것을 보고, rollbackFor로 되돌릴 예외를 더해요.'],
                              intro=['이번엔 빈 제목을 체크 예외 InvalidTitleException으로 알려요. addAll에는 @Transactional이 있고, Main이 직접 불러요.',
                                     '그런데 빈 제목에서 멈춘 뒤 앞의 메모가 남아요.'],
                              know='@Transactional의 기본 규칙은 런타임 예외(RuntimeException)와 Error에서만 되돌려요. Exception을 상속한 체크 예외로 끝나면 커밋해요. rollbackFor로 되돌릴 예외를 더할 수 있어요.',
                              todo=[TODO_RUN_BEFORE + ' 실패 메시지와 남은 메모를 확인하세요.',
                                    '`@Transactional`을 `@Transactional(rollbackFor = InvalidTitleException.class)`로 바꾸세요.',
                                    TODO_RUN_AFTER, TODO_SUBMIT],
                              starter=S3_START, solution=S3_SOLUTION,
                              tests=cases('checked-rollback', [FAIL_MID, ALL_OK, FAIL_SECOND]),
                              success='체크 예외로 멈춰도 남은 메모가 없고, 모두 정상이면 모두 남아요.',
                              complexity=dict(prior='런타임 예외 롤백과 프록시 경계를 봤어요.', new='체크 예외의 기본 커밋과 rollbackFor',
                                              changed='@Transactional에 rollbackFor', evidence='실패인데 남은 메모 → 빈 목록', lines=1),
                              narration=[
                                  ('say', '체크 예외로 멈출 때도 저장을 되돌리는 문제예요.', 'text:체크 예외로 멈출 때도 되돌리세요'),
                                  ('run',),
                                  ('say', '실패했다고 나왔는데, 장보기와 운동이 남았어요.', 'output'),
                                  ('say', 'InvalidTitleException은 체크 예외예요. 기본 규칙은 커밋이에요.', 'code:class InvalidTitleException extends Exception'),
                                  ('patch', *FIX3, 'rollbackFor에 이 예외를 적어요.'),
                                  ('run',),
                                  ('say', '이번엔 체크 예외로 멈춰도 메모가 남지 않았어요.', 'output'),
                                  ('say', '이 표시는 모든 실패를 되돌리지 않아요. 규칙을 적어야 해요.', 'text:rollbackFor로 되돌릴 예외를 더할 수 있어요.'),
                                  ('say', C3, 'code:rollbackFor = InvalidTitleException.class'),
                                  ('submit',)],
                              review={C3: '이슈가 가르치지 말라고 한 오개념(「@Transactional이 모든 실패를 되돌린다」)을 바로 반박해요. 시작 코드가 체크 예외 뒤에 메모를 남기는 것과, 예외 대신 return으로 멈춘 오답이 「저장 성공」과 남은 메모로 거절되는 것을 실행으로 확인해요.'},
                              accepts=[([('rollbackFor = InvalidTitleException.class', 'rollbackFor = Exception.class')],
                                        '모든 체크 예외를 되돌리게 적어도 이 예외가 포함돼요.'),
                                       ([('    // 기본 규칙은 런타임 예외만 되돌려요. 이 체크 예외도 되돌리라고 적어요.\n    @Transactional(rollbackFor = InvalidTitleException.class)\n', '    @Transactional\n'),
                                         ('class InvalidTitleException extends Exception {', 'class InvalidTitleException extends RuntimeException {')],
                                        '예외를 런타임 예외로 바꾸면 기본 규칙으로 되돌려요.')],
                              rejects=[([('                throw new InvalidTitleException("빈 제목이 있어요");', '                return;')],
                                        '예외 대신 return으로 멈추면 정상 끝이라 앞의 저장이 커밋돼요.')]),
                      ]),
             ]),
        dict(title='덮어쓰기를 충돌로', objectives=['두 사람이 같은 메모를 고칠 때 @Version으로 덮어쓰기를 충돌로 바꾸고, 다시 읽어 재시도해요.'],
             units=[
                 dict(title='버전으로 들키고 다시 하기',
                      objectives=['@Version이 UPDATE에 버전 조건을 붙여, 낡은 버전으로 저장한 쪽을 충돌로 알리는 것을 확인해요.',
                                  '충돌하면 다시 읽은 메모에 변경을 다시 적용해 두 사람의 좋아요를 모두 남겨요.'],
                      premise='두 사람 A와 B가 같은 메모를 각자 읽어 가요. 둘 다 좋아요 0개를 봤어요. A가 먼저 좋아요를 누르고 저장한 뒤 B가 저장해요. 이 순서는 준비 코드가 정해 두었어요. 입력은 메모 제목이에요.',
                      steps=[
                          jpa(slug='version-conflict', title='B의 덮어쓰기를 충돌로 알리세요',
                              objectives=['@Version 필드가 있으면 UPDATE에 읽었던 버전이 조건으로 붙고, 낡은 버전의 저장이 충돌 예외가 되는 것을 확인해요.'],
                              intro=['A와 B가 각자 좋아요를 눌렀으니 2개여야 해요. 그런데 1개만 남고, 둘 다 「저장」이라고 나와요.'],
                              know='@Version을 붙인 필드는 JPA가 관리해요. 저장할 때마다 1씩 올리고, UPDATE의 where에 「and version=읽었던 버전」을 붙여요. 바뀐 행이 없으면 ObjectOptimisticLockingFailureException을 던져요.',
                              todo=[TODO_RUN_BEFORE + ' 좋아요 수와 버전을 확인하세요.',
                                    '`Long version;` 위에 `@Version`을 붙이세요.',
                                    TODO_RUN_AFTER + ' UPDATE의 where 조건을 확인하세요.', TODO_SUBMIT],
                              starter=S4_START, solution=S4_SOLUTION,
                              tests=cases('version-conflict', ['장보기', '운동']),
                              success='A의 UPDATE에 and version=?이 붙고, B는 충돌로 거절돼요. 좋아요 1개, 버전 1이에요.',
                              complexity=dict(prior='SQL로 버전 열을 조건에 붙여 덮어쓰기를 들켜 봤어요. merge가 SELECT 뒤 UPDATE를 보내는 것을 봤어요.',
                                              new='@Version 낙관적 락', changed='version 필드에 @Version', evidence='B 저장·버전 null → B 충돌·버전 1과 and version=?', lines=1),
                              narration=[
                                  ('say', 'B의 덮어쓰기를 충돌로 알리는 문제예요.', 'text:B의 덮어쓰기를 충돌로 알리세요'),
                                  ('run',),
                                  ('say', 'A도 B도 저장인데, 좋아요는 1개예요. 버전은 null이고요.', 'output'),
                                  ('say', 'B는 자기가 본 0에 1을 더해 저장했어요. A의 몫이 사라졌죠.', 'code:seenByB.likes++;'),
                                  ('patch', *FIX4, 'version 필드에 @Version을 붙여요.'),
                                  ('run',),
                                  ('say', 'UPDATE 끝에 and version=?이 붙었어요.', 'output'),
                                  ('say', 'B는 충돌로 거절됐고, 좋아요 1개에 버전 1이에요.', 'output'),
                                  ('say', C4, 'code:@Version'),
                                  ('submit',)],
                              review={C4: '버전 열이 있으면 저절로 검사된다고 생각하는 실수예요. 시작 코드(@Version 없는 version 필드)가 버전 null로 B의 덮어쓰기를 그대로 저장하는 것을 실행으로 확인해요.'},
                              accepts=[([('    Long version;', '    Integer version;')],
                                        '버전을 Integer로 두어도 0부터 1씩 올라가요.')],
                              rejects=[]),
                          jpa(slug='retry-after-conflict', title='충돌하면 다시 읽어 B의 좋아요도 남기세요',
                              objectives=['충돌한 뒤 지금의 행을 다시 읽어 변경을 다시 적용하면, 덮어쓰지 않고 두 사람의 변경이 모두 남는 것을 확인해요.'],
                              intro=['이제 B의 덮어쓰기는 충돌로 들켜요. 그런데 B의 좋아요는 버려져서 1개예요. 두 사람 몫인 2개가 남아야 해요.'],
                              know='충돌은 「내가 읽은 뒤 누가 먼저 고쳤다」는 뜻이에요. 지금 DB의 행을 다시 읽으면 새 좋아요 수와 새 버전을 받아요. 거기에 변경을 다시 적용해 저장해요.',
                              todo=[TODO_RUN_BEFORE + ' 좋아요 수와 버전을 확인하세요.',
                                    '`catch` 안의 `// 고칠 곳` 줄 아래에 메모를 다시 읽고 좋아요를 더해 저장하는 세 줄을 쓰세요.',
                                    TODO_RUN_AFTER, TODO_SUBMIT],
                              starter=S5_START, solution=S5_SOLUTION,
                              tests=cases('retry-after-conflict', ['장보기', '운동']),
                              success='B가 다시 읽어 저장해서 좋아요 2개, 버전 2예요.',
                              complexity=dict(prior='@Version이 B의 저장을 충돌로 거절하는 것을 봤어요.', new='충돌 뒤 다시 읽어 재시도',
                                              changed='catch 안에서 다시 읽고 다시 적용', evidence='좋아요 1개·버전 1 → 2개·버전 2', lines=3),
                              narration=[
                                  ('say', '충돌한 뒤 다시 읽어서 B의 좋아요도 남기는 문제예요.', 'text:충돌하면 다시 읽어 B의 좋아요도 남기세요'),
                                  ('run',),
                                  ('say', 'B는 충돌을 알렸지만, 좋아요는 1개에 버전 1이에요.', 'output'),
                                  ('say', 'B의 좋아요가 그냥 버려졌어요.', 'code:System.out.println("B 충돌: 다시 읽어서 해요");'),
                                  ('patch', *FIX5, '지금의 메모를 다시 읽어 좋아요를 더해 저장해요.'),
                                  ('run',),
                                  ('say', '충돌 뒤에 다시 읽고 저장해서 UPDATE가 한 번 더 나갔어요.', 'output'),
                                  ('say', '좋아요 2개, 버전 2예요. 두 사람 몫이 모두 남았어요.', 'output'),
                                  ('say', C5, 'code:Memo fresh = memos.findById(id).orElseThrow();'),
                                  ('submit',)],
                              review={C5: '충돌한 객체로 그대로 재시도하는 실수예요. catch에서 seenByB를 다시 save한 오답이 두 번째 충돌 예외로 멈춰 거절되는 것을 실행으로 확인해요.'},
                              accepts=[([('                Memo fresh = memos.findById(id).orElseThrow();\n                fresh.likes++;\n                memos.save(fresh);\n',
                                          '                memos.findById(id).ifPresent(fresh -> {\n                    fresh.likes++;\n                    memos.save(fresh);\n                });\n')],
                                        '다시 읽은 값이 있을 때만 더하는 ifPresent로 써도 같은 SQL이에요.')],
                              rejects=[([('                Memo fresh = memos.findById(id).orElseThrow();\n                fresh.likes++;\n                memos.save(fresh);\n',
                                          '                memos.save(seenByB);\n')],
                                        '낡은 버전의 seenByB를 다시 저장하면 또 충돌해요.')]),
                      ]),
             ]),
        dict(title='경계와 규칙을 함께', objectives=['프록시 경계와 롤백 규칙을 한 메서드에서 함께 맞춰요.'],
             units=[
                 dict(title='가져오기 도전',
                      objectives=['바깥에서 들어오는 메서드와 체크 예외 규칙을 함께 고쳐, 실패한 가져오기가 아무것도 남기지 않게 해요.'],
                      premise='앞 단원처럼 입력 한 줄이 제목 하나이고 빈 줄은 빈 제목이에요. Main은 importAll을 부르고, 빈 제목은 체크 예외로 알려요.',
                      steps=[
                          jpa(slug='boundary-challenge', title='실패한 가져오기가 메모를 하나도 남기지 않게 하세요',
                              objectives=['프록시를 거치는 자리와 체크 예외의 롤백 규칙을 함께 맞춰요.'],
                              intro=['importAll이 addAll을 부르고, addAll은 빈 제목을 체크 예외로 알려요. addAll에만 @Transactional이 있어요.',
                                     '빈 제목이 있으면 남은 메모가 없고, 모두 정상이면 모두 남아야 해요.'],
                              know='고칠 곳은 한 줄이지만 두 가지를 함께 맞춰야 해요. 앞 단원의 두 스텝에서 한 것을 함께 써요.',
                              todo=[TODO_RUN_BEFORE + ' 남은 메모를 확인하세요.',
                                    '`importAll` 위에 체크 예외도 되돌리는 `@Transactional`을 붙이세요.',
                                    TODO_RUN_AFTER, TODO_SUBMIT],
                              starter=S6_START, solution=S6_SOLUTION,
                              tests=cases('boundary-challenge', [FAIL_MID, ALL_OK, FAIL_SECOND]),
                              success='빈 제목이 있으면 남은 메모가 없고, 모두 정상이면 모두 남아요.',
                              complexity=dict(prior='같은 클래스 안 호출과 체크 예외 규칙을 따로 고쳐 봤어요.', new='프록시 경계와 롤백 규칙을 함께 맞추기',
                                              changed='importAll의 @Transactional과 rollbackFor', evidence='남은 메모 [장보기, 운동] → []', lines=1),
                              narration=[
                                  ('say', '실패한 가져오기가 메모를 하나도 남기지 않게 하는 도전이에요.', 'text:실패한 가져오기가 메모를 하나도 남기지 않게 하세요'),
                                  ('run',),
                                  ('say', '빈 제목에서 실패했는데 장보기와 운동이 남았어요.', 'output'),
                                  ('say', '표시는 addAll에만 있어요. importAll 안에서 불렸죠.', 'code:addAll(titles);'),
                                  ('say', '게다가 예외가 체크 예외라, 표시가 걸려도 기본은 커밋이에요.', 'code:class InvalidTitleException extends Exception'),
                                  ('patch', *FIX6, 'importAll에 rollbackFor를 적은 @Transactional을 붙여요.'),
                                  ('run',),
                                  ('say', '이번엔 남은 메모가 빈 목록이에요.', 'output'),
                                  ('say', C6, 'code:@Transactional(rollbackFor = InvalidTitleException.class)'),
                                  ('submit',)],
                              review={C6: '두 조건 중 하나만 고치는 실수예요. 기록된 두 오답(importAll에 @Transactional만, addAll에 rollbackFor만)이 모두 남은 메모로 거절되는 것을 실행으로 확인해요.'},
                              accepts=[([('    @Transactional(rollbackFor = InvalidTitleException.class)\n    public void importAll',
                                          '    @Transactional(rollbackFor = Exception.class)\n    public void importAll')],
                                        '모든 체크 예외를 되돌리게 적어도 이 예외가 포함돼요.')],
                              rejects=[([('    @Transactional(rollbackFor = InvalidTitleException.class)\n    public void importAll', '    @Transactional\n    public void importAll')],
                                        '바깥 메서드에 걸어도 체크 예외는 기본으로 커밋돼요.'),
                                       ([('    // 바깥에서 들어오는 메서드에 붙이고, 체크 예외도 되돌리라고 적어요.\n    @Transactional(rollbackFor = InvalidTitleException.class)\n', ''),
                                         ('    @Transactional\n    public void addAll', '    @Transactional(rollbackFor = InvalidTitleException.class)\n    public void addAll')],
                                        'addAll에 규칙을 적어도 같은 클래스 안 호출이라 쓰이지 않아요.')]),
                      ]),
             ]),
    ],
)
LESSON.update(
    openings=['이 수업에서는 여러 저장을 @Transactional로 묶고, 언제 되돌리고 언제 안 되돌리는지 봐요.',
              '실패하면 되돌리는 것부터 시작해요. 그다음 되돌리지 않는 두 경우를 찾고, @Version으로 덮어쓰기를 충돌로 바꿔 다시 시도해요.'],
    sequence_prerequisites=['jpa-entity-lifecycle', 'sql-isolation-locks', 'sql-version-retry'],
    challenge_reason='프록시를 거치는 자리와 체크 예외의 롤백 규칙을 함께 맞추는 마지막 문제를 spring-boot-jpa 실행에서 예외 뒤 DB에 남은 메모로 채점해요.')
