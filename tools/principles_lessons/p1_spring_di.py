"""P1 Spring 핵심(이슈 #23): 생성자로 건네기 → 흩어진 조립 → 설정 클래스 → 스프링 컨테이너 → 싱글톤과 prototype → 같은 타입 후보 둘.

앞 세 스텝은 JDK 25 단일 파일(`java`)로, 컨테이너가 필요해진 뒤의 네 스텝만 `spring-context` 묶음
(`java_libraries`, 컴파일 실행)으로 채점해요. Boot·웹·DB는 쓰지 않아요.
"""
from common import START_NEW, TODO_RUN_BEFORE, TODO_RUN_AFTER, TODO_SUBMIT, java_lesson

ADDED_ON = '2026-12-06'
APPROVAL = dict(
    status='approved', mode='delegated_scope', by='오너의 위임 결정(2026-12-06, 이슈 #10 분할 계획 6절)',
    evidence='2026-12-06 오너 결정: #10을 하위 이슈 #21~#34로 나누고 「사람 검토 없이 위임 진행. 검증은 실제 실행 근거로 보고」. '
             '#23 범위(직접 조립 → DI 컨테이너, 옛 초안 원본이 없어 새로 작성)로 만든 수업이에요. '
             '이 PRD와 문제 내용을 사람이 개별 검토했다고 주장하지 않아요.')
SPRING = ['spring-context']


def plain(**fields):
    fields.setdefault('language', 'java')
    fields.setdefault('start', START_NEW)
    return fields


def spring(**fields):
    fields.setdefault('language', 'java_libraries')
    fields.setdefault('libraries', SPRING)
    fields.setdefault('start', START_NEW)
    return fields


# ---------------------------------------------------------------- 공통 조각
JDK_IMPORTS = """import java.util.ArrayList;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Scanner;
import java.util.Set;
"""
STORE = """// 메모를 담는 저장소의 약속이에요. 어떻게 담을지는 구현마다 달라요.
interface MemoStore {
    void save(String text);

    List<String> findAll();
}
"""
LIST_STORE = """
// 받은 메모를 모두 순서대로 담아요.
class ListMemoStore implements MemoStore {
    private final List<String> memos = new ArrayList<>();

    public void save(String text) {
        memos.add(text);
    }

    public List<String> findAll() {
        return List.copyOf(memos);
    }
}
"""
UNIQUE_STORE = """
// 같은 메모는 한 번만 담아요.
class UniqueMemoStore implements MemoStore {
    private final Set<String> memos = new LinkedHashSet<>();

    public void save(String text) {
        memos.add(text);
    }

    public List<String> findAll() {
        return List.copyOf(memos);
    }
}
"""
STORES = STORE + LIST_STORE + UNIQUE_STORE
SERVICE = """
// 메모를 쓰고 보여 주는 서비스예요. 저장소는 생성자로 받아요.
class MemoService {
    private final MemoStore store;

    MemoService(MemoStore store) {
        this.store = store;
    }

    void write(String text) {
        store.save(text);
    }

    List<String> list() {
        return store.findAll();
    }
}
"""
STATS = """
// 저장된 메모 수를 세는 통계예요. 저장소는 생성자로 받아요.
class MemoStats {
    private final MemoStore store;

    MemoStats(MemoStore store) {
        this.store = store;
    }

    int count() {
        return store.findAll().size();
    }
}
"""
WRITE_AND_PRINT = """        while (in.hasNext()) {
            service.write(in.next());
        }
        System.out.println("메모 " + service.list());
        System.out.println("통계 " + stats.count() + "개");
"""
SPRING_WRITE_AND_PRINT = '\n'.join(('    ' + line) if line else line for line in WRITE_AND_PRINT.split('\n'))

# ---------------------------------------------------------------- 1. 생성자로 건네기 (JDK)
S1_START = JDK_IMPORTS + '\n' + STORES + """
// 메모를 쓰고 보여 주는 서비스예요.
class MemoService {
    private final MemoStore store;

    // 고칠 곳: 서비스가 쓸 저장소를 스스로 만들어요.
    MemoService() {
        this.store = new ListMemoStore();
    }

    void write(String text) {
        store.save(text);
    }

    List<String> list() {
        return store.findAll();
    }
}

class Main {
    public static void main(String[] args) {
        Scanner in = new Scanner(System.in);
        // 첫 단어(unique 또는 list)로 쓸 저장소를 골라요.
        String kind = in.next();
        MemoStore store = kind.equals("unique") ? new UniqueMemoStore() : new ListMemoStore();
        // 고칠 곳: 고른 저장소를 서비스에 건네지 않아요.
        MemoService service = new MemoService();
        while (in.hasNext()) {
            service.write(in.next());
        }
        System.out.println("고른 저장소 " + store.getClass().getSimpleName());
        System.out.println("메모 " + service.list());
    }
}
"""
FIX1A = ("""    // 고칠 곳: 서비스가 쓸 저장소를 스스로 만들어요.
    MemoService() {
        this.store = new ListMemoStore();
    }""", """    // 쓸 저장소는 만드는 쪽이 생성자로 건네줘요. 서비스는 어떤 구현인지 몰라도 돼요.
    MemoService(MemoStore store) {
        this.store = store;
    }""")
FIX1B = ("""        // 고칠 곳: 고른 저장소를 서비스에 건네지 않아요.
        MemoService service = new MemoService();""", """        // 고른 저장소를 생성자로 건네요. 저장소를 바꾸는 일은 이제 Main이 정해요.
        MemoService service = new MemoService(store);""")
S1_SOLUTION = S1_START.replace(*FIX1A).replace(*FIX1B)

# ---------------------------------------------------------------- 2. 흩어진 조립 (JDK)
S2_START = JDK_IMPORTS + '\n' + STORES + SERVICE + STATS + """
class Main {
    public static void main(String[] args) {
        Scanner in = new Scanner(System.in);
        // 저장소를 ListMemoStore에서 중복 없는 UniqueMemoStore로 바꿨어요.
        // 고칠 곳: 서비스와 통계에 저장소를 하나씩 따로 만들어 건네요.
        MemoService service = new MemoService(new UniqueMemoStore());
        MemoStats stats = new MemoStats(new UniqueMemoStore());
""" + WRITE_AND_PRINT + """    }
}
"""
FIX2 = ("""        // 고칠 곳: 서비스와 통계에 저장소를 하나씩 따로 만들어 건네요.
        MemoService service = new MemoService(new UniqueMemoStore());
        MemoStats stats = new MemoStats(new UniqueMemoStore());""", """        // 저장소는 한 번만 만들어요. 서비스와 통계에 같은 객체를 건네요.
        MemoStore store = new UniqueMemoStore();
        MemoService service = new MemoService(store);
        MemoStats stats = new MemoStats(store);""")
S2_SOLUTION = S2_START.replace(*FIX2)

# ---------------------------------------------------------------- 3. 설정 클래스 (JDK)
S3_START = JDK_IMPORTS + '\n' + STORES + SERVICE + STATS + """
// 무엇을 만들어 누구에게 건넬지(조립)를 한 곳에 모은 설정이에요.
class AppConfig {
    // 고칠 곳: 부를 때마다 새 저장소를 만들어요.
    MemoStore memoStore() {
        return new UniqueMemoStore();
    }

    MemoService memoService() {
        return new MemoService(memoStore());
    }

    MemoStats memoStats() {
        return new MemoStats(memoStore());
    }
}

class Main {
    public static void main(String[] args) {
        Scanner in = new Scanner(System.in);
        // Main은 설정에게 완성된 객체를 달라고만 해요.
        AppConfig config = new AppConfig();
        MemoService service = config.memoService();
        MemoStats stats = config.memoStats();
""" + WRITE_AND_PRINT + """        System.out.println("저장소가 하나인가요? " + (config.memoStore() == config.memoStore()));
    }
}
"""
FIX3 = ("""    // 고칠 곳: 부를 때마다 새 저장소를 만들어요.
    MemoStore memoStore() {
        return new UniqueMemoStore();
    }""", """    // 저장소는 설정이 만들어질 때 한 번만 만들어 둬요. 구현을 바꿀 땐 이 줄만 고치면 돼요.
    private final MemoStore store = new UniqueMemoStore();

    // 부를 때마다 같은 저장소를 돌려줘요.
    MemoStore memoStore() {
        return store;
    }""")
S3_SOLUTION = S3_START.replace(*FIX3)
TRY3 = ('    private final MemoStore store = new UniqueMemoStore();', '    private final MemoStore store = new ListMemoStore();')

# ---------------------------------------------------------------- 4. 컨테이너에 조립 맡기기 (spring-context)
SPRING_IMPORTS = 'package app;\n\n' + JDK_IMPORTS + """import org.springframework.context.annotation.AnnotationConfigApplicationContext;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
"""
CONFIG4 = """
// 스프링 컨테이너가 읽는 조립 설정이에요.
// @Bean 메서드가 돌려준 객체를 컨테이너가 빈(bean)으로 만들어 보관해요.
@Configuration
class AppConfig {
    @Bean
    MemoStore memoStore() {
        System.out.println("저장소를 만들어요");
        return new UniqueMemoStore();
    }

    // 매개변수 store는 컨테이너가 보관한 MemoStore 빈으로 채워요.
    @Bean
    MemoService memoService(MemoStore store) {
        return new MemoService(store);
    }

    @Bean
    MemoStats memoStats(MemoStore store) {
        return new MemoStats(store);
    }
}
"""
S4_START = SPRING_IMPORTS + '\n' + STORE + UNIQUE_STORE + SERVICE + STATS + CONFIG4 + """
public class Main {
    public static void main(String[] args) {
        Scanner in = new Scanner(System.in);
        // AppConfig를 읽어 객체를 만들고 연결하는 컨테이너예요. try가 끝나면 닫혀요.
        try (var context = new AnnotationConfigApplicationContext(AppConfig.class)) {
            // 고칠 곳: 설정 메서드를 직접 불러 조립해요.
            AppConfig config = new AppConfig();
            MemoService service = config.memoService(config.memoStore());
            MemoStats stats = config.memoStats(config.memoStore());
""" + SPRING_WRITE_AND_PRINT + """        }
    }
}
"""
FIX4 = ("""            // 고칠 곳: 설정 메서드를 직접 불러 조립해요.
            AppConfig config = new AppConfig();
            MemoService service = config.memoService(config.memoStore());
            MemoStats stats = config.memoStats(config.memoStore());""", """            // 조립은 컨테이너에 맡기고, 완성된 빈을 타입으로 꺼내요.
            MemoService service = context.getBean(MemoService.class);
            MemoStats stats = context.getBean(MemoStats.class);""")
S4_SOLUTION = S4_START.replace(*FIX4)

# ---------------------------------------------------------------- 5. 싱글톤과 prototype (spring-context)
S5_START = 'package app;\n\n' + """import java.util.ArrayList;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Scanner;
import java.util.Set;
import org.springframework.context.annotation.AnnotationConfigApplicationContext;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.context.annotation.Scope;

""" + STORE + UNIQUE_STORE + """
// 한 사람이 쓰고 있는 메모 초안이에요. 쓴 줄을 안에 모아 둬요.
class MemoDraft {
    private final List<String> lines = new ArrayList<>();

    void add(String line) {
        lines.add(line);
    }

    List<String> lines() {
        return List.copyOf(lines);
    }
}

@Configuration
class AppConfig {
    @Bean
    MemoStore memoStore() {
        return new UniqueMemoStore();
    }

    // 고칠 곳: 초안도 다른 빈처럼 하나만 만들어 모두에게 나눠 줘요.
    @Bean
    MemoDraft memoDraft() {
        return new MemoDraft();
    }
}

public class Main {
    public static void main(String[] args) {
        Scanner in = new Scanner(System.in);
        try (var context = new AnnotationConfigApplicationContext(AppConfig.class)) {
            // 입력은 이름과 글이 번갈아 와요. 사람마다 초안을 꺼내 글을 하나 써요.
            while (in.hasNext()) {
                String name = in.next();
                MemoDraft draft = context.getBean(MemoDraft.class);
                draft.add(in.next());
                System.out.println(name + "의 초안 " + draft.lines());
            }
            System.out.println("저장소는 하나인가요? " + (context.getBean(MemoStore.class) == context.getBean(MemoStore.class)));
        }
    }
}
"""
FIX5 = ("""    // 고칠 곳: 초안도 다른 빈처럼 하나만 만들어 모두에게 나눠 줘요.
    @Bean
    MemoDraft memoDraft() {""", """    // 초안은 사람마다 따로 써야 해요. 꺼낼 때마다 새로 만들게(prototype) 해요.
    @Bean
    @Scope("prototype")
    MemoDraft memoDraft() {""")
S5_SOLUTION = S5_START.replace(*FIX5)

# ---------------------------------------------------------------- 6. 같은 타입 후보 둘 (spring-context)
SPRING6_IMPORTS = SPRING_IMPORTS + 'import org.springframework.context.annotation.Primary;\n'
INJECTED = """
    // 매개변수 store는 컨테이너가 MemoStore 타입 빈으로 채워요.
    @Bean
    MemoService memoService(MemoStore store) {
        return new MemoService(store);
    }

    @Bean
    MemoStats memoStats(MemoStore store) {
        return new MemoStats(store);
    }
}
"""
SPRING_MAIN = """
public class Main {
    public static void main(String[] args) {
        Scanner in = new Scanner(System.in);
        try (var context = new AnnotationConfigApplicationContext(AppConfig.class)) {
            MemoService service = context.getBean(MemoService.class);
            MemoStats stats = context.getBean(MemoStats.class);
""" + SPRING_WRITE_AND_PRINT + """        }
    }
}
"""
STORE_BEANS = """
@Configuration
class AppConfig {
    // 모두 그대로 담는 저장소예요. 다음에 만들 백업 기능에 쓸 거예요.
    @Bean
    MemoStore listMemoStore() {
        return new ListMemoStore();
    }

    // 고칠 곳: MemoStore 타입 빈이 둘인데 어느 쪽이 기본인지 정하지 않았어요.
    @Bean
    MemoStore uniqueMemoStore() {
        return new UniqueMemoStore();
    }
"""
S6_START = SPRING6_IMPORTS + '\n' + STORES + SERVICE + STATS + STORE_BEANS + INJECTED + SPRING_MAIN
FIX6 = ("""    // 고칠 곳: MemoStore 타입 빈이 둘인데 어느 쪽이 기본인지 정하지 않았어요.
    @Bean
    MemoStore uniqueMemoStore() {""", """    // 같은 타입 후보가 여럿이면 @Primary가 붙은 이 빈을 기본으로 건네요.
    @Bean
    @Primary
    MemoStore uniqueMemoStore() {""")
S6_SOLUTION = S6_START.replace(*FIX6)

# ---------------------------------------------------------------- 7. 도전: 서비스가 받은 저장소, 기본 후보 (spring-context)
SELF_SERVICE = """
// 메모를 쓰고 보여 주는 서비스예요.
class MemoService {
    private final MemoStore store;

    // 고칠 곳: 받은 저장소는 버리고 스스로 만든 저장소를 써요.
    MemoService(MemoStore store) {
        this.store = new ListMemoStore();
    }

    void write(String text) {
        store.save(text);
    }

    List<String> list() {
        return store.findAll();
    }
}
"""
S7_START = SPRING6_IMPORTS + '\n' + STORES + SELF_SERVICE + STATS + STORE_BEANS + INJECTED + SPRING_MAIN
FIX7A = ("""    // 고칠 곳: 받은 저장소는 버리고 스스로 만든 저장소를 써요.
    MemoService(MemoStore store) {
        this.store = new ListMemoStore();
    }""", """    // 컨테이너가 건네준 저장소를 그대로 써요. 서비스 안에서 new로 만들지 않아요.
    MemoService(MemoStore store) {
        this.store = store;
    }""")
FIX7C = FIX6
S7_SOLUTION = S7_START.replace(*FIX7A).replace(*FIX7C)

QUALIFIER = '@org.springframework.beans.factory.annotation.Qualifier("uniqueMemoStore") MemoStore store'

# ---------------------------------------------------------------- 수업
C1 = '조심하세요. 생성자로 받아 놓고 안에서 new로 다시 만들기 쉬워요. 그러면 list를 골라도 서비스는 다른 저장소를 써요.'
C2 = '조심하세요. 서비스 줄만 store로 바꾸기 쉬워요. 통계 줄에 new가 남으면 여전히 0개예요.'
C3 = '조심하세요. memoStats에 new를 다시 쓰기 쉬워요. 그러면 설정 안에서 조립이 또 흩어져요.'
C4 = '조심하세요. 서비스만 getBean으로 바꾸면 통계는 여전히 따로 만든 저장소를 봐요.'
C5 = '조심하세요. Scope를 저장소에 붙이기 쉬워요. 그러면 저장소가 갈라지고 초안은 그대로 섞여요.'
C6 = '조심하세요. 두 빈 모두에 Primary를 붙이면 기본 후보가 또 둘이 돼서 다시 실패해요.'
C7 = '조심하세요. 생성자 안에서 new UniqueMemoStore로 맞추기 쉬워요. 메모 목록은 맞지만 통계가 0개가 돼요.'

LESSON = java_lesson(
    key='spring-di', folder='spring_di', pilot='빈', revision=1,
    category='spring', category_title='Spring', track=None,
    category_evidence='스프링 컨테이너(spring-context)가 객체를 만들고 연결하는 원리를 다루는 첫 Spring 수업이에요. 후속 Spring Boot·JPA·Security 수업이 같은 분류에 들어가요.',
    track_evidence='트랙 없음: 새 수업의 트랙(필수·고급)은 사용자 승인 없이 정하지 않아요.',
    added_on=ADDED_ON, approval=APPROVAL,
    origin='이슈 #23(#10 분할, 2026-12-06 오너 위임 결정)으로 새로 만든 Spring 핵심 선택 수업. 옛 초안(ioc-container-principle, spring-beans-autowired)은 원본이 없어 쓰지 않았어요.',
    decided_by='오너 위임: 2026-12-06 #10 분할 계획 결정(분류는 작성자 판단)',
    after='password-and-signatures',
    sequence_rationale=('spring_rationale',
                        'Spring 핵심 수업(spring-di)은 자바 핵심과 보안 기초(password-and-signatures) 뒤, Docker 앞에 둔다. '
                        '선수는 클래스와 객체, 상속과 컴포지션, 객체지향 패턴(Factory)이다. spring-context 묶음만 쓰고 Boot·웹·DB는 쓰지 않는다. '
                        '후속 Spring Boot·JPA·Security 수업의 선수다(2026-12-06 #23). 기존 수업의 상대 순서와 선수 관계는 유지한다.'),
    title='DI · 객체를 누가 만들고 어디로 건네나요',
    audience='클래스·인터페이스·생성자를 쓸 줄 알고, 객체를 만드는 곳을 한곳에 모아 본(Factory) 자바 학습자. 스프링을 처음 쓰는 사람',
    prerequisites=['클래스와 생성자, 인터페이스와 구현 클래스를 읽고 고칠 수 있어요(클래스와 객체, 상속과 컴포지션).',
                   '흩어진 new를 만드는 메서드 하나로 모아 봤어요(객체지향 패턴 · Factory).'],
    objectives=['서비스가 쓸 객체를 스스로 만들지 않고 생성자로 받으면(의존성 주입, DI) 구현을 밖에서 바꿀 수 있다는 것을 실행 결과로 확인해요.',
                '조립(무엇을 만들어 누구에게 건넬지)이 흩어지면 생기는 문제를 겪고, 설정 클래스 한 곳으로 모아요.',
                '같은 조립을 스프링 컨테이너(AnnotationConfigApplicationContext)에 맡겨 결과를 비교하고, 기본 싱글톤 범위와 같은 타입 빈이 둘일 때의 실패와 선택을 직접 다뤄요.'],
    scope=['생성자로 의존 객체 받기, 흩어진 new와 서로 다른 인스턴스, 설정 클래스로 조립 모으기, '
           '@Configuration·@Bean과 AnnotationConfigApplicationContext·getBean, @Bean 메서드 매개변수 주입, '
           '기본 싱글톤 범위와 @Scope("prototype"), 같은 타입 빈 두 개일 때의 NoUniqueBeanDefinitionException과 @Primary·@Qualifier 선택'],
    out_of_scope=['Spring Boot·자동 설정·웹·DB(다음 Spring 수업들)', '컴포넌트 스캔과 @Autowired 필드 주입',
                  '애너테이션 목록 암기', '빈 생명주기 콜백·프록시·AOP의 내부 구현'],
    sources=[
        ('https://docs.spring.io/spring-framework/reference/core/beans/introduction.html',
         '객체는 생성자 인자 등으로만 의존 객체를 정하고, 컨테이너가 빈을 만들 때 그 의존 객체를 주입해요(IoC·DI).',
         '공식 참조 문서예요. 생성자로 받은 저장소를 바꾸면 결과가 바뀌는 것을 JDK 25 실행으로 확인해요.'),
        ('https://docs.spring.io/spring-framework/reference/core/beans/java/basic-concepts.html',
         '@Bean 메서드는 컨테이너가 관리할 새 객체를 만들고, @Configuration 클래스는 빈 정의의 출처예요.',
         '공식 참조 문서예요. 같은 설정을 직접 부를 때와 AnnotationConfigApplicationContext가 읽을 때를 spring-context 7.1.0 실행으로 비교해요.'),
        ('https://docs.spring.io/spring-framework/reference/core/beans/factory-scopes.html',
         '빈의 기본 범위는 싱글톤이라 컨테이너마다 객체 하나를 공유해요. prototype은 요청할 때마다 새 객체를 만들어요.',
         '공식 참조 문서예요. 초안 빈이 두 사람 사이에서 섞이는 것과 prototype으로 갈라지는 것을 실행으로 확인해요.'),
        ('https://docs.spring.io/spring-framework/reference/core/beans/annotation-config/autowired-primary.html',
         '같은 타입 후보가 여럿이면 @Primary가 붙은 빈을 기본으로 골라요. @Qualifier로 이름을 정할 수도 있어요.',
         '공식 참조 문서예요. 후보 둘이면 NoUniqueBeanDefinitionException으로 기동이 실패하는 것, @Primary를 둘에 붙여도 실패하는 것을 실행으로 확인해요.'),
    ],
    description='메모 서비스와 통계가 쓸 저장소를 누가 만들고 어디로 건네는지 차례로 고쳐요. 직접 조립에서 설정 클래스로, 다시 스프링 컨테이너로 옮겨요.',
    brief=('생성자로 건네기, 설정 클래스, 스프링 컨테이너(AnnotationConfigApplicationContext), 싱글톤 범위, 같은 타입 빈 선택을 다뤄요.',
           '메모 서비스와 통계가 같은 저장소를 쓰도록 컨테이너에 조립을 맡기고, 후보가 둘일 때 기본 저장소를 정해요.',
           ['서비스는 쓸 객체를 생성자로 받아요.', '조립은 한 곳에 모아요.', '컨테이너는 빈을 하나만 만들어 나눠 줘요.'],
           '앞 세 스텝은 JDK 25 단일 파일로, 뒤 네 스텝은 spring-context 7.1.0 묶음으로 실행해요. Boot·웹·DB는 쓰지 않아요.',
           '서비스 안에서 new로 저장소를 만들면 무엇이 곤란할까요?'),
    representative=dict(slug='container-challenge', expected_action='서비스가 생성자로 받은 저장소를 그대로 쓰게 하고, 두 후보 중 기본 저장소를 정해요.',
                        acceptance='기동이 성공하고, 메모 목록은 중복 없이 나오며, 통계가 서비스와 같은 저장소의 개수를 세야 해요.',
                        reset='준비 코드와 입력으로 돌아가요.', narration='기동 실패를 보고 기본 후보를 정한 뒤, 통계가 0개인 원인을 서비스의 new에서 찾아 고쳐요.'),
    chapters=[
        dict(title='직접 조립해요', objectives=['서비스가 쓸 객체를 밖에서 건네받게 하고, 그 조립을 한 곳에 모으는 이유를 실행 결과로 설명해요.'],
             units=[
                 dict(title='생성자로 건네기', objectives=['서비스 안의 new가 구현 교체를 막는다는 것을 보고, 생성자로 받아 밖에서 고른 저장소를 쓰게 해요.'],
                      premise='메모 앱의 서비스는 메모를 저장소에 담아요. 저장소는 모두 담는 ListMemoStore와 중복을 빼는 UniqueMemoStore 두 가지예요.',
                      steps=[
                          plain(slug='constructor-injection', title='서비스가 밖에서 고른 저장소를 쓰게 하세요',
                                objectives=['서비스가 저장소를 직접 만들지 않고 생성자로 받으면, 쓰는 쪽이 구현을 골라 바꿀 수 있다는 것을 확인해요.'],
                                intro=['입력의 첫 단어로 저장소를 골라요. unique를 골라도 메모에 장보기가 두 번 나와요.'],
                                know='서비스가 쓸 객체(의존 객체)를 스스로 new로 만들면, 그 구현은 서비스 안에 굳어요. 생성자 매개변수로 받으면 만드는 쪽이 어떤 구현을 넣을지 정해요. 이렇게 밖에서 넣어 주는 것을 의존성 주입(DI)이라고 해요.',
                                todo=[TODO_RUN_BEFORE + ' 고른 저장소와 메모 줄을 비교하세요.',
                                      '`MemoService()` 생성자가 `MemoStore store`를 받아 `this.store = store;`로 저장하게 고치세요.',
                                      '`new MemoService()`를 `new MemoService(store)`로 고치세요.',
                                      TODO_RUN_AFTER, TODO_SUBMIT],
                                starter=S1_START, solution=S1_SOLUTION,
                                tests=[('unique 장보기 운동 장보기', '고른 저장소 UniqueMemoStore\n메모 [장보기, 운동]'),
                                       ('list 장보기 운동 장보기', '고른 저장소 ListMemoStore\n메모 [장보기, 운동, 장보기]'),
                                       ('unique 독서 독서 독서', '고른 저장소 UniqueMemoStore\n메모 [독서]')],
                                success='unique를 고르면 중복이 빠지고, list를 고르면 모두 담겨요.',
                                complexity=dict(prior='인터페이스와 구현 클래스, 생성자를 써 봤어요.', new='생성자로 의존 객체 받기(DI)',
                                                changed='서비스가 저장소를 만드는 대신 생성자로 받기', evidence='고른 저장소 줄과 메모 줄의 중복', lines=3),
                                narration=[
                                    ('say', '첫 단어로 고른 저장소를 서비스가 써야 하는 문제예요.', 'text:서비스가 밖에서 고른 저장소를 쓰게 하세요'),
                                    ('run',),
                                    ('say', 'UniqueMemoStore를 골랐는데 장보기가 두 번 담겼어요.', 'output'),
                                    ('say', '서비스가 생성자 안에서 ListMemoStore를 직접 만들고 있거든요.', 'code:this.store = new ListMemoStore();'),
                                    ('patch', *FIX1A, '생성자가 저장소를 매개변수로 받게 바꿔요.'),
                                    ('patch', *FIX1B, 'Main이 고른 저장소를 생성자에 넘겨요.'),
                                    ('run',),
                                    ('say', '이번엔 메모가 장보기, 운동 두 개만 남았어요.', 'output'),
                                    ('say', '서비스는 MemoStore 약속만 알아요. 무엇을 넣을지는 Main이 정해요.', 'text:만드는 쪽이 어떤 구현을 넣을지 정해요.'),
                                    ('say', C1, 'code:this.store = store;'),
                                    ('submit',)],
                                review={C1: '이슈에 적힌 오개념(서비스 안에서 new로 저장소를 만들어 교체가 반영되지 않음)이에요. 기록된 오답이 list 입력에서 중복을 빼 버려 거절되는 것을 실행으로 확인해요.'},
                                accepts=[([('        this.store = store;', '        this.store = java.util.Objects.requireNonNull(store);')],
                                          '받은 저장소가 null인지 확인하고 저장해도 같은 저장소를 써요.')],
                                rejects=[([('        this.store = store;', '        this.store = new UniqueMemoStore();')],
                                          '생성자로 받아도 안에서 new로 만들면 list를 골랐을 때도 중복이 빠져요.')]),
                      ]),
                 dict(title='조립을 한 곳에 모으기', objectives=['new가 여러 곳에 흩어지면 구현을 바꿀 때 서로 다른 객체가 생긴다는 것을 보고, 조립을 한 곳에 모아요.',
                                                       '설정 클래스의 메서드도 부를 때마다 new를 하면 같은 문제가 남는다는 것을 확인해요.'],
                      premise='메모 수를 세는 MemoStats가 생겼어요. 서비스가 담은 메모를 통계가 세려면 둘이 같은 저장소를 봐야 해요.',
                      steps=[
                          plain(slug='scattered-assembly', title='서비스와 통계가 같은 저장소를 받게 하세요',
                                objectives=['new를 두 곳에서 하면 서로 다른 저장소가 생긴다는 것을 확인하고, 하나를 만들어 둘에 건네요.'],
                                intro=['저장소를 UniqueMemoStore로 바꾸느라 new가 있는 두 줄을 모두 고쳤어요. 그런데 통계가 0개라고 나와요.'],
                                know='new를 할 때마다 새 객체가 생겨요. 서비스와 통계가 각자 new로 만든 저장소를 받으면, 서비스가 담은 메모를 통계는 볼 수 없어요.',
                                todo=[TODO_RUN_BEFORE + ' 메모 줄과 통계 줄을 비교하세요.',
                                      '`MemoStore store = new UniqueMemoStore();`로 저장소를 한 번만 만드세요.',
                                      '서비스와 통계 생성자에 같은 `store`를 건네세요.',
                                      TODO_RUN_AFTER, TODO_SUBMIT],
                                starter=S2_START, solution=S2_SOLUTION,
                                tests=[('장보기 운동 장보기', '메모 [장보기, 운동]\n통계 2개'),
                                       ('독서', '메모 [독서]\n통계 1개'),
                                       ('산책 산책 요가 독서', '메모 [산책, 요가, 독서]\n통계 3개')],
                                success='통계가 서비스에 담긴 메모 수와 같아요.',
                                complexity=dict(prior='생성자로 저장소를 건네 봤어요.', new='흩어진 new와 서로 다른 인스턴스',
                                                changed='저장소를 두 번 만들던 것을 한 번 만들어 공유', evidence='메모 줄과 통계 줄의 개수', lines=3),
                                narration=[
                                    ('say', '통계가 서비스와 같은 저장소를 보게 하는 문제예요.', 'text:서비스와 통계가 같은 저장소를 받게 하세요'),
                                    ('run',),
                                    ('say', '메모는 두 개인데 통계는 0개라고 나왔어요.', 'output'),
                                    ('say', 'new UniqueMemoStore가 두 번 있어요. 저장소도 두 개가 생겼죠.', 'code:MemoStats stats = new MemoStats(new UniqueMemoStore());'),
                                    ('patch', *FIX2, '저장소를 한 번 만들어 둘에게 같이 건네요.'),
                                    ('run',),
                                    ('say', '이제 통계 2개, 메모 수와 같아요.', 'output'),
                                    ('say', '구현을 바꿀 때 new가 흩어져 있으면 고칠 곳도 늘고 객체도 갈라져요.', 'text:new가 있는 두 줄을 모두 고쳤어요.'),
                                    ('say', C2, 'code:MemoStats stats = new MemoStats(store);'),
                                    ('submit',)],
                                review={C2: '두 줄 중 한 줄만 고치는 것이 이 스텝의 실제 실수예요. 기록된 오답(통계 줄에 new가 남음)이 통계 0개로 거절되는 것을 실행으로 확인해요.'},
                                accepts=[([('        MemoStore store = new UniqueMemoStore();', '        var store = new UniqueMemoStore();')],
                                          'var로 선언해도 저장소는 하나예요.')],
                                rejects=[([('        MemoStats stats = new MemoStats(store);', '        MemoStats stats = new MemoStats(new UniqueMemoStore());')],
                                          '통계에 새 저장소를 만들어 건네면 서비스가 담은 메모를 세지 못해요.')]),
                          plain(slug='config-class', title='설정 클래스가 저장소를 하나만 만들게 하세요',
                                objectives=['조립을 설정 클래스 한 곳에 모으고, 그 안에서도 저장소를 한 번만 만들어 같은 것을 돌려줘요.'],
                                intro=['조립을 AppConfig 한 곳으로 모았어요. Main은 설정에게 완성된 서비스와 통계를 달라고만 해요.',
                                       '그런데 통계가 또 0개예요. memoStore()가 불릴 때마다 무슨 일이 생기는지 보세요.'],
                                know='메서드 안의 new는 그 메서드를 부를 때마다 실행돼요. 설정 클래스가 저장소를 필드에 한 번 만들어 두면, 몇 번을 불러도 같은 객체를 돌려줘요.',
                                todo=[TODO_RUN_BEFORE + ' 통계 줄과 저장소가 하나인지 묻는 줄을 확인하세요.',
                                      '`private final MemoStore store = new UniqueMemoStore();` 필드를 만드세요.',
                                      '`memoStore()`가 그 필드를 돌려주게 고치세요.',
                                      TODO_RUN_AFTER, TODO_SUBMIT],
                                starter=S3_START, solution=S3_SOLUTION,
                                tests=[('장보기 운동 장보기', '메모 [장보기, 운동]\n통계 2개\n저장소가 하나인가요? true'),
                                       ('독서 독서', '메모 [독서]\n통계 1개\n저장소가 하나인가요? true'),
                                       ('산책 요가', '메모 [산책, 요가]\n통계 2개\n저장소가 하나인가요? true')],
                                success='통계가 메모 수와 같고, memoStore()를 두 번 불러도 같은 저장소예요.',
                                complexity=dict(prior='저장소를 한 번 만들어 둘에게 건네 봤어요.', new='설정 클래스(조립을 한 곳에)',
                                                changed='메서드가 부를 때마다 new 하던 것을 필드 하나로', evidence='통계 줄과 저장소가 하나인가요 줄', lines=3),
                                narration=[
                                    ('say', '조립을 모은 AppConfig가 저장소를 하나만 만들게 하는 문제예요.', 'text:설정 클래스가 저장소를 하나만 만들게 하세요'),
                                    ('run',),
                                    ('say', '통계 0개, 저장소가 하나인가요도 false예요.', 'output'),
                                    ('say', 'memoService와 memoStats가 memoStore()를 각각 불러요. 부를 때마다 new가 실행되죠.', 'code:return new UniqueMemoStore();'),
                                    ('patch', *FIX3, '저장소를 필드에 한 번 만들고 그것을 돌려줘요.'),
                                    ('run',),
                                    ('say', '통계 2개, 저장소가 하나인가요는 true가 됐어요.', 'output'),
                                    ('patch', *TRY3, '모으면 좋은 점도 볼게요. 구현을 이 한 줄에서 바꿔 봐요.'),
                                    ('run',),
                                    ('say', '서비스와 통계가 함께 바뀌어 장보기가 두 번, 통계는 3개예요.', 'output'),
                                    ('patch', TRY3[1], TRY3[0], '중복 없는 저장소로 되돌려요.'),
                                    ('say', C3, 'code:return new MemoStats(memoStore());'),
                                    ('submit',)],
                                review={C3: '설정 클래스를 만든 뒤에도 메서드 하나에 new를 다시 쓰면 앞 스텝의 흩어진 조립이 돌아와요. 기록된 오답(memoStats에 new UniqueMemoStore)이 통계 0개로 거절되는 것을 실행으로 확인해요.'},
                                accepts=[([('    private final MemoStore store = new UniqueMemoStore();\n\n    // 부를 때마다 같은 저장소를 돌려줘요.\n    MemoStore memoStore() {\n        return store;\n    }',
                                            '    private MemoStore store;\n\n    // 처음 부를 때 한 번만 만들어요.\n    MemoStore memoStore() {\n        if (store == null) {\n            store = new UniqueMemoStore();\n        }\n        return store;\n    }')],
                                          '처음 부를 때 한 번만 만들어 두는 방법도 같은 저장소를 돌려줘요.')],
                                rejects=[([('        return new MemoStats(memoStore());', '        return new MemoStats(new UniqueMemoStore());')],
                                          '통계에만 새 저장소를 만들어 건네면 설정 안에서 조립이 다시 흩어져요.')]),
                      ]),
             ]),
        dict(title='스프링 컨테이너에 조립을 맡겨요', objectives=['같은 조립을 스프링 컨테이너가 하게 하고, 컨테이너가 빈을 몇 개 만들고 어떻게 고르는지 실행 결과로 설명해요.'],
             units=[
                 dict(title='컨테이너가 만들고 건네요', objectives=['AnnotationConfigApplicationContext가 @Bean 메서드로 빈을 한 번 만들어 매개변수로 건네는 것을 직접 조립과 비교해요.',
                                                      '빈의 기본 범위가 싱글톤이라는 것과, 상태를 가진 객체는 prototype으로 따로 만들어야 한다는 것을 확인해요.'],
                      premise='앞의 AppConfig에 @Configuration과 @Bean을 붙였어요. 이제 spring-context 묶음으로 컴파일해 실행해요.',
                      steps=[
                          spring(slug='container-assembles', title='컨테이너가 조립한 서비스와 통계를 꺼내 쓰세요',
                                 objectives=['설정 메서드를 직접 부를 때와 컨테이너가 조립할 때를 비교하고, 컨테이너가 저장소 빈을 한 번만 만들어 건넨다는 것을 확인해요.'],
                                 intro=['AppConfig는 메서드를 부를 때마다 새 저장소를 만들어요. 앞 스텝처럼 필드로 고치지 않았어요.',
                                        'Main은 컨테이너를 만들어 놓고도 설정 메서드를 직접 불러 조립해요.'],
                                 know='`new AnnotationConfigApplicationContext(AppConfig.class)`는 설정을 읽어 @Bean 메서드를 부르고, 돌려받은 객체를 빈으로 보관해요. 매개변수가 있는 @Bean 메서드에는 맞는 타입의 빈을 넣어 불러요. 기본적으로 빈은 컨테이너마다 하나만 만들어요(싱글톤). 꺼낼 때는 `context.getBean(타입.class)`를 써요.',
                                 todo=[TODO_RUN_BEFORE + ' 저장소를 만들어요 줄이 몇 번 나오는지 세세요.',
                                       '`AppConfig config = new AppConfig();` 줄을 지우세요.',
                                       '서비스와 통계를 `context.getBean(MemoService.class)`와 `context.getBean(MemoStats.class)`로 꺼내세요.',
                                       TODO_RUN_AFTER, TODO_SUBMIT],
                                 starter=S4_START, solution=S4_SOLUTION,
                                 tests=[('장보기 운동 장보기', '저장소를 만들어요\n메모 [장보기, 운동]\n통계 2개'),
                                        ('독서 독서', '저장소를 만들어요\n메모 [독서]\n통계 1개'),
                                        ('산책 요가 독서', '저장소를 만들어요\n메모 [산책, 요가, 독서]\n통계 3개')],
                                 success='저장소는 한 번만 만들어지고, 통계가 메모 수와 같아요.',
                                 complexity=dict(prior='설정 클래스로 조립을 모아 봤어요.', new='스프링 컨테이너와 빈(싱글톤)',
                                                 changed='직접 부르던 조립을 getBean으로', evidence='저장소를 만들어요 줄의 수와 통계 줄', lines=3),
                                 narration=[
                                     ('say', '조립은 컨테이너에 맡기고 완성된 빈을 꺼내 쓰는 문제예요.', 'text:컨테이너가 조립한 서비스와 통계를 꺼내 쓰세요'),
                                     ('run',),
                                     ('say', '저장소를 만들어요가 세 번 나오고 통계는 0개예요.', 'output'),
                                     ('say', '한 번은 컨테이너가 시작할 때, 두 번은 우리가 직접 부른 거예요.', 'code:MemoService service = config.memoService(config.memoStore());'),
                                     ('patch', *FIX4, '직접 조립하던 세 줄을 getBean 두 줄로 바꿔요.'),
                                     ('run',),
                                     ('say', '저장소를 만들어요가 한 번만 나오고 통계도 2개예요.', 'output'),
                                     ('say', 'memoStore 메서드는 그대로 new를 해요. 컨테이너가 한 번만 불렀을 뿐이죠.', 'code:return new UniqueMemoStore();'),
                                     ('say', '그 하나를 memoService와 memoStats의 매개변수에 같이 넣었어요.', 'text:매개변수가 있는 @Bean 메서드에는 맞는 타입의 빈을 넣어 불러요.'),
                                     ('say', C4, 'code:MemoStats stats = context.getBean(MemoStats.class);'),
                                     ('submit',)],
                                 review={C4: '두 줄 중 서비스만 바꾸는 것이 이 스텝의 실제 실수예요. 기록된 오답(통계는 config로 직접 조립)이 통계 0개로 거절되는 것을 실행으로 확인해요.'},
                                 accepts=[([('context.getBean(MemoService.class)', 'context.getBean("memoService", MemoService.class)')],
                                           '빈 이름(메서드 이름)과 타입으로 꺼내도 같은 빈이에요.')],
                                 rejects=[([('            MemoStats stats = context.getBean(MemoStats.class);',
                                             '            MemoStats stats = new AppConfig().memoStats(new AppConfig().memoStore());')],
                                           '통계만 직접 조립하면 컨테이너의 저장소가 아닌 새 저장소를 세요.')]),
                          spring(slug='prototype-scope', title='초안만 꺼낼 때마다 새로 만들게 하세요',
                                 objectives=['빈의 기본 범위가 싱글톤이라 상태를 가진 객체가 섞인다는 것을 보고, 그 빈만 prototype으로 바꿔요.'],
                                 intro=['사람마다 컨테이너에서 메모 초안을 꺼내 글을 써요. 그런데 지아의 초안에 민수가 쓴 장보기가 들어 있어요.',
                                        '저장소는 지금처럼 모두가 하나를 같이 써야 해요.'],
                                 know='빈은 기본적으로 컨테이너에 하나만 있어요(싱글톤). getBean을 몇 번 불러도 같은 객체가 나와요. `@Scope("prototype")`을 붙인 빈은 꺼낼 때마다 새로 만들어요.',
                                 todo=[TODO_RUN_BEFORE + ' 지아의 초안 줄을 확인하세요.',
                                       '`memoDraft()` 메서드에 `@Scope("prototype")`을 붙이세요.',
                                       TODO_RUN_AFTER, TODO_SUBMIT],
                                 starter=S5_START, solution=S5_SOLUTION,
                                 tests=[('민수 장보기 지아 운동', '민수의 초안 [장보기]\n지아의 초안 [운동]\n저장소는 하나인가요? true'),
                                        ('하나 독서 두리 산책 세나 요가', '하나의 초안 [독서]\n두리의 초안 [산책]\n세나의 초안 [요가]\n저장소는 하나인가요? true'),
                                        ('민수 메모', '민수의 초안 [메모]\n저장소는 하나인가요? true')],
                                 success='사람마다 자기 글만 든 초안을 받고, 저장소는 여전히 하나예요.',
                                 complexity=dict(prior='컨테이너가 빈을 한 번 만들어 건네는 것을 봤어요.', new='빈 범위: 싱글톤과 prototype',
                                                 changed='초안 빈만 prototype으로', evidence='사람별 초안 줄과 저장소는 하나인가요 줄', lines=1),
                                 narration=[
                                     ('say', '초안은 사람마다 새로, 저장소는 하나로 두는 문제예요.', 'text:초안만 꺼낼 때마다 새로 만들게 하세요'),
                                     ('run',),
                                     ('say', '지아의 초안이 장보기, 운동이에요. 민수의 글이 섞였어요.', 'output'),
                                     ('say', 'getBean이 두 번 모두 같은 초안 객체를 돌려줬거든요.', 'code:MemoDraft draft = context.getBean(MemoDraft.class);'),
                                     ('patch', *FIX5, '초안 빈에만 prototype 범위를 붙여요.'),
                                     ('run',),
                                     ('say', '지아의 초안은 운동 하나예요. 저장소는 하나인가요는 그대로 true고요.', 'output'),
                                     ('say', '싱글톤이 기본이라 나눠 쓰는 저장소는 그대로 둬요.', 'text:빈은 기본적으로 컨테이너에 하나만 있어요(싱글톤).'),
                                     ('say', C5, 'code:@Scope("prototype")'),
                                     ('submit',)],
                                 review={C5: '범위를 붙일 빈을 잘못 고르는 것이 이 스텝의 실제 실수예요. 기록된 오답(저장소에 prototype)이 초안 섞임과 저장소 false로 거절되는 것을 실행으로 확인해요.'},
                                 accepts=[([('@Scope("prototype")', '@Scope(org.springframework.beans.factory.config.ConfigurableBeanFactory.SCOPE_PROTOTYPE)')],
                                           '상수 SCOPE_PROTOTYPE은 문자열 prototype과 같아요.')],
                                 rejects=[([('    @Bean\n    @Scope("prototype")\n    MemoDraft memoDraft() {', '    @Bean\n    MemoDraft memoDraft() {'),
                                            ('    @Bean\n    MemoStore memoStore() {', '    @Bean\n    @Scope("prototype")\n    MemoStore memoStore() {')],
                                           '저장소에 prototype을 붙이면 저장소가 갈라지고 초안은 여전히 하나예요.'),
                                          ([('@Scope("prototype")', '@Scope("singleton")')],
                                           'singleton은 기본 범위라 바뀌는 것이 없어요.')]),
                      ]),
                 dict(title='같은 타입 후보가 둘일 때', objectives=['같은 타입 빈이 둘이면 컨테이너가 고르지 못해 기동이 실패하는 것을 보고, 기본 후보를 정해요.',
                                                       '서비스 안의 new와 정하지 않은 후보를 함께 고쳐 컨테이너가 같은 저장소를 건네게 해요.'],
                      premise='백업 기능에 쓸 ListMemoStore 빈이 하나 더 생겼어요. 이제 MemoStore 타입 빈이 둘이에요.',
                      steps=[
                          spring(slug='primary-candidate', title='저장소 후보 둘 중 기본을 정해 기동하세요',
                                 objectives=['같은 타입 빈이 둘일 때 컨테이너가 어느 것도 고르지 않고 실패한다는 것을 확인하고, @Primary로 기본 후보를 정해요.'],
                                 intro=['MemoStore 빈이 listMemoStore와 uniqueMemoStore 둘이에요. 실행하면 메모를 쓰기 전에 컨테이너가 멈춰요.',
                                        '메모 앱은 중복 없는 저장소를 기본으로 써야 해요.'],
                                 know='매개변수 타입에 맞는 빈이 둘 이상이면 컨테이너는 임의로 고르지 않고 NoUniqueBeanDefinitionException으로 실패해요. 기본으로 쓸 빈에 `@Primary`를 붙이면 그 빈을 골라요. 받는 쪽에서 `@Qualifier("빈 이름")`으로 정할 수도 있어요.',
                                 todo=[TODO_RUN_BEFORE + ' 오류 메시지에서 found 2 뒤의 빈 이름을 확인하세요.',
                                       '`uniqueMemoStore()` 메서드에 `@Primary`를 붙이세요.',
                                       TODO_RUN_AFTER, TODO_SUBMIT],
                                 starter=S6_START, solution=S6_SOLUTION,
                                 tests=[('장보기 운동 장보기', '메모 [장보기, 운동]\n통계 2개'),
                                        ('독서 독서', '메모 [독서]\n통계 1개'),
                                        ('산책 요가', '메모 [산책, 요가]\n통계 2개')],
                                 success='기동이 성공하고, 서비스와 통계가 중복 없는 저장소를 함께 써요.',
                                 complexity=dict(prior='컨테이너가 @Bean 메서드 매개변수에 빈을 넣는 것을 봤어요.', new='같은 타입 후보 둘과 @Primary',
                                                 changed='기본 후보 표시 한 줄', evidence='NoUniqueBeanDefinitionException과 found 2 뒤의 빈 이름, 수정 후 메모·통계 줄', lines=1),
                                 narration=[
                                     ('say', '저장소 빈이 둘일 때 기본을 정해서 기동하는 문제예요.', 'text:저장소 후보 둘 중 기본을 정해 기동하세요'),
                                     ('run', None, 'NoUniqueBeanDefinitionException'),
                                     ('say', 'NoUniqueBeanDefinitionException이에요. 후보 둘을 찾아 고르지 못했대요.', 'output'),
                                     ('say', 'memoService의 store 자리에 넣을 MemoStore가 두 개예요.', 'code:MemoService memoService(MemoStore store)'),
                                     ('patch', *FIX6, '중복 없는 저장소에 Primary를 붙여 기본으로 정해요.'),
                                     ('run',),
                                     ('say', '이번엔 기동했어요. 메모는 장보기, 운동이고 통계도 2개예요.', 'output'),
                                     ('say', '컨테이너는 후보가 여럿이면 짐작하지 않고 멈춰요. 고르는 건 우리 몫이죠.', 'text:컨테이너는 임의로 고르지 않고'),
                                     ('say', C6, 'code:@Primary#2'),
                                     ('submit',)],
                                 review={C6: '「다 Primary로 두면 되겠지」가 실제로 하기 쉬운 실수예요. 기록된 오답(두 빈에 @Primary)이 more than one primary 오류로 기동 실패해 거절되는 것을 실행으로 확인해요.'},
                                 accepts=[([('memoService(MemoStore store)', 'memoService(' + QUALIFIER + ')'),
                                            ('memoStats(MemoStore store)', 'memoStats(' + QUALIFIER + ')'),
                                            ('    @Bean\n    @Primary\n', '    @Bean\n')],
                                           '받는 두 곳에서 @Qualifier로 uniqueMemoStore를 지정해도 같은 저장소를 받아요.')],
                                 rejects=[([('    @Bean\n    MemoStore listMemoStore() {', '    @Bean\n    @Primary\n    MemoStore listMemoStore() {')],
                                           '두 빈 모두 @Primary면 기본 후보가 다시 둘이라 기동이 실패해요.'),
                                          ([('    @Bean\n    @Primary\n    MemoStore uniqueMemoStore() {', '    @Bean\n    MemoStore uniqueMemoStore() {'),
                                            ('    @Bean\n    MemoStore listMemoStore() {', '    @Bean\n    @Primary\n    MemoStore listMemoStore() {')],
                                           '모두 담는 저장소를 기본으로 고르면 기동은 해도 메모에 중복이 남아요.')]),
                          spring(slug='container-challenge', title='서비스와 통계가 기본 저장소를 함께 받게 하세요',
                                 objectives=['서비스 안의 new를 생성자 주입으로 바꾸고 기본 후보를 정해, 컨테이너가 서비스와 통계에 같은 저장소 빈을 건네게 해요.'],
                                 intro=['서비스는 생성자로 저장소를 받지만, 받은 것을 버리고 직접 만든 저장소를 써요. 저장소 빈은 둘인데 기본도 정하지 않았어요.',
                                        '서비스와 통계 모두 중복 없는 저장소 하나를 같이 써야 해요.'],
                                 know='고칠 곳은 두 군데예요. 기본 저장소 표시와 서비스 생성자의 저장 줄이에요. 앞의 두 단원에서 한 것을 함께 써요.',
                                 todo=[TODO_RUN_BEFORE + ' 어떤 오류로 멈추는지 확인하세요.',
                                       '`uniqueMemoStore()`에 `@Primary`를 붙이세요.',
                                       '`MemoService` 생성자가 받은 `store`를 저장하게 고치세요.',
                                       TODO_RUN_AFTER, TODO_SUBMIT],
                                 starter=S7_START, solution=S7_SOLUTION,
                                 tests=[('장보기 운동 장보기', '메모 [장보기, 운동]\n통계 2개'),
                                        ('독서 독서 독서', '메모 [독서]\n통계 1개'),
                                        ('산책 요가 산책 독서', '메모 [산책, 요가, 독서]\n통계 3개')],
                                 success='기동이 성공하고, 메모는 중복 없이, 통계는 같은 저장소의 개수로 나와요.',
                                 complexity=dict(prior='생성자 주입, 컨테이너의 빈 조립, @Primary를 따로 해 봤어요.', new='생성자 주입과 기본 후보를 한 설정에서 함께 맞추기',
                                                 changed='서비스 생성자의 저장 줄과 기본 후보', evidence='기동 오류, 통계 줄, 메모 줄', lines=2),
                                 narration=[
                                     ('say', '서비스와 통계가 기본 저장소 하나를 함께 받게 하는 도전이에요.', 'text:서비스와 통계가 기본 저장소를 함께 받게 하세요'),
                                     ('run', None, 'NoUniqueBeanDefinitionException'),
                                     ('say', '또 NoUniqueBeanDefinitionException이에요. 이번엔 memoStats에서 멈췄어요.', 'output'),
                                     ('patch', *FIX7C, '기본 저장소부터 정해요.'),
                                     ('run',),
                                     ('say', '기동은 했어요. 그런데 장보기가 두 번이고 통계는 0개예요.', 'output'),
                                     ('say', '서비스가 받은 저장소를 버리고 ListMemoStore를 직접 만들었거든요.', 'code:this.store = new ListMemoStore();'),
                                     ('patch', *FIX7A, '받은 저장소를 그대로 저장하게 바꿔요.'),
                                     ('run',),
                                     ('say', '메모는 장보기, 운동이고 통계도 2개예요.', 'output'),
                                     ('say', '이제 만들고 건네는 일은 모두 컨테이너가 해요. 서비스는 받기만 하고요.', 'text:서비스와 통계 모두 중복 없는 저장소 하나를 같이 써야 해요.'),
                                     ('say', C7, 'code:this.store = store;#1'),
                                     ('submit',)],
                                 review={C7: '이슈에 적힌 오개념(서비스 안에서 new로 저장소를 만들어 교체가 반영되지 않음)을 컨테이너 상황에서 다시 짚어요. 기록된 오답이 통계 0개로 거절되는 것을 실행으로 확인해요.'},
                                 accepts=[([('memoService(MemoStore store)', 'memoService(' + QUALIFIER + ')'),
                                            ('memoStats(MemoStore store)', 'memoStats(' + QUALIFIER + ')'),
                                            ('    @Bean\n    @Primary\n', '    @Bean\n')],
                                           '@Primary 대신 받는 두 곳에서 @Qualifier로 정해도 같은 저장소를 받아요.')],
                                 rejects=[([(FIX7A[1], FIX7A[1].replace('this.store = store;', 'this.store = new UniqueMemoStore();'))],
                                           '서비스 안에서 new로 만들면 통계가 받은 저장소와 달라 통계가 0개예요.'),
                                          ([('    @Bean\n    @Primary\n', '    @Bean\n')],
                                           '후보 빈 둘을 그대로 두면 컨테이너가 고르지 못해 기동이 실패해요.')]),
                      ]),
             ]),
    ],
)
LESSON.update(
    release={'at': '2026-12-06T15:00:00Z', 'summary': 'Spring DI 수업을 추가했어요.',
             'reason': '이슈 #23(#10 분할)로 직접 조립에서 스프링 컨테이너로 옮겨 가는 Spring 핵심 선택 수업을 만들었어요.',
             'details': ['생성자로 건네기, 흩어진 조립, 설정 클래스, AnnotationConfigApplicationContext, 싱글톤과 prototype, 같은 타입 후보 선택을 7단계로 다뤄요.',
                         '앞 세 단계는 JDK 25 단일 파일로, 뒤 네 단계는 spring-context 7.1.0 묶음으로 채점해요. Spring 묶음을 지원하는 플레이어(v0.1.0-build.203 이상)가 필요해요.',
                         '기존 수업의 순서·문제·학습 기록은 그대로예요. 새 수업은 보안 기초 수업 다음에 연결해요.']},
    openings=['이 수업에서는 서비스가 쓸 객체를 누가 만들고 어디로 건네는지 배워요.',
              '생성자로 건네기부터 시작해 조립을 한 곳에 모아요. 그다음 같은 조립을 스프링 컨테이너에 맡겨요. 마지막엔 같은 타입 빈이 둘일 때 기본을 정해요.'],
    sequence_prerequisites=['java-class-objects', 'java-inheritance-composition', 'java-oop-patterns'],
    challenge_reason='서비스 안의 new, 정하지 않은 후보 빈 두 개를 함께 고쳐 컨테이너가 같은 저장소를 건네게 하는 마지막 문제를 실제 spring-context 실행 출력으로 채점해요.')
