"""JPA·트랜잭션 수업(이슈 #26) 공용 조각: spring-boot-jpa 묶음 스텝과 실행 SQL을 보여 주는 검사 코드.

검사 코드는 Main.java 아래에 두고 학습자는 고치지 않아요. Hibernate의 StatementInspector가 DB로 나가는
SQL 문장을 받을 때마다, Sql.watch()와 Sql.done() 사이라면 그 문장을 한 줄로 출력하고 수를 세요.
done()은 「쿼리 N번」을 출력해요. 그래서 채점은 로그 문구가 아니라 프로그램 stdout의 쿼리 수·SQL 종류·
남은 행·값으로 해요(스프링 부트 로그는 stderr로 가요). IN 목록의 물음표는 배치 크기에 따라 길이가
달라서 (?, …)로 줄여 보여 줘요.
"""
from common import START_NEW

JPA = ['spring-boot-jpa']


def jpa(**fields):
    fields.setdefault('language', 'java_libraries')
    fields.setdefault('libraries', JPA)
    fields.setdefault('start', START_NEW)
    return fields


# 검사 코드가 쓰는 import. 수업의 import 목록 끝에 붙여요.
SQL_IMPORTS = """import org.hibernate.resource.jdbc.spi.StatementInspector;
import org.springframework.boot.hibernate.autoconfigure.HibernatePropertiesCustomizer;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
"""

SQL_LOG = """
// 검사 코드예요. 고치지 않아요.
// Sql.watch()부터 Sql.done()까지 DB로 나가는 SQL을 한 줄씩 보여 주고, 끝에 쿼리 수를 출력해요.
@Configuration
class SqlLog {
    @Bean
    HibernatePropertiesCustomizer showSql() {
        return properties -> properties.put("hibernate.session_factory.statement_inspector", new Sql());
    }
}

class Sql implements StatementInspector {
    private static boolean watching;
    private static int count;

    static void watch() {
        watching = true;
        count = 0;
    }

    static void done() {
        watching = false;
        System.out.println("쿼리 " + count + "번");
    }

    @Override
    public String inspect(String sql) {
        if (watching) {
            count++;
            // IN 목록의 물음표 개수는 배치 크기마다 달라서 줄여 보여 줘요.
            System.out.println("  SQL " + sql.replaceAll("\\\\(\\\\?(,\\\\?)+\\\\)", "(?, …)"));
        }
        return sql;
    }
}
"""
