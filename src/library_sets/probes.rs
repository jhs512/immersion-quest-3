//! Test-only probe lessons, one per pinned Spring/MySQL set. Each grades a correct answer, a
//! wrong answer that a learner could plausibly write, and an equivalent alternative answer on
//! the real JDK 25 with the real jars. Each probe prints its wall time and the JVM's peak heap
//! (`MQ_PEAK_HEAP_MB`, summed over heap pools) so the limits in `java.rs` stay measured.
//!
//!     cargo test --lib library_sets::probes -- --ignored --nocapture --test-threads=1
use crate::repository_course::Task;

/// Appended to every probe's `main` before it returns: peak heap use on stderr.
const PEAK:&str=r#"long peak=0;for (var pool:java.lang.management.ManagementFactory.getMemoryPoolMXBeans()) if (pool.getType()==java.lang.management.MemoryType.HEAP) peak+=pool.getPeakUsage().getUsed();
System.err.println("MQ_PEAK_HEAP_MB="+peak/1024/1024);"#;

fn task(libraries:&[&str],tests:&[(&str,&str)])->Task {
    serde_json::from_value(serde_json::json!({
        "id":"stp_spring_probe","title":"탐침","goal":"x","language":"java_libraries","libraries":libraries,
        "starter_code":"","solution":"",
        "tests":tests.iter().map(|(input,expected)|serde_json::json!({"input":input,"expected":expected})).collect::<Vec<_>>()})).unwrap()
}

async fn grade(label:&str,task:&Task,source:&str)->crate::runner::TestReport {
    let source=source.replace("/*PEAK*/",PEAK);
    let started=std::time::Instant::now();
    let report=crate::lesson_runner::check(task,&source).await.unwrap();
    let peak=report.cases.iter().filter_map(|c|c.stderr.lines().find_map(|l|l.strip_prefix("MQ_PEAK_HEAP_MB="))).max_by_key(|v|v.parse::<u32>().unwrap_or(0)).unwrap_or("-").to_string();
    eprintln!("PROBE {label}: passed={} cases={} seconds={:.1} peak_heap_mb={peak}",report.passed,report.cases.len(),started.elapsed().as_secs_f64());
    report
}

fn assert_passed(report:&crate::runner::TestReport) {
    assert!(report.passed,"{}",serde_json::to_string_pretty(report).unwrap());
}

const CONTEXT:&str=r#"package app;

import org.springframework.context.annotation.*;
import org.springframework.stereotype.Component;

@Component
class Greeter { String greet(String name) { return "안녕, " + name; } }

@Component
class Door {
    private final Greeter greeter;
    Door(Greeter greeter) { this.greeter = greeter; }
    String open(String name) { return greeter.greet(name); }
}

@Configuration
@ComponentScan
public class Main {
    public static void main(String[] args) {
        String name = new java.util.Scanner(System.in).nextLine();
        try (var context = new AnnotationConfigApplicationContext(Main.class)) {
            System.out.println(context.getBean(Door.class).open(name));
            System.out.println(context.getBean(Greeter.class) == context.getBean(Greeter.class));
        }
        /*PEAK*/
    }
}
"#;

/// Component scanning finds classes only on disk, so this probe also proves the compiled path.
#[tokio::test]
#[ignore="Needs network for the first download and JDK 25"]
async fn spring_context_scans_compiled_components() {
    let task=task(&["spring-context"],&[("민수","안녕, 민수\ntrue"),("지아","안녕, 지아\ntrue")]);
    assert_passed(&grade("spring-context correct",&task,CONTEXT).await);
    // Misconception: a plain class is not a bean just because another bean needs it.
    let wrong=CONTEXT.replacen("@Component\nclass Greeter","class Greeter",1);
    let report=grade("spring-context missing @Component",&task,&wrong).await;
    assert!(!report.passed&&report.cases[0].stderr.contains("Greeter"),"{}",report.cases[0].stderr);
    // Equivalent answer: an explicit @Bean method instead of scanning Greeter.
    let alternative=CONTEXT.replacen("@Component\nclass Greeter","class Greeter",1)
        .replace("public class Main {","public class Main {\n    @Bean Greeter greeter() { return new Greeter(); }");
    assert_passed(&grade("spring-context @Bean alternative",&task,&alternative).await);
    // The source launcher keeps classes in memory, so the same answer cannot scan there.
    let classpath=crate::library_sets::classpath(&["spring-context".into()]).await.unwrap();
    let launcher=crate::library_sets::Classpath{compiled:false,..classpath};
    // The launcher also requires a file path matching the package, so the control drops it;
    // scanning the default package then walks every jar instead of the learner's classes.
    let source=CONTEXT.replace("/*PEAK*/","").replace("package app;\n","");
    let result=crate::java::run_files_with(&source,"민수",&Default::default(),&launcher).await.unwrap();
    eprintln!("PROBE spring-context via source launcher: success={} stderr={:?}",result.success,result.stderr.lines().find(|l|l.contains("Exception")).unwrap_or(""));
    assert!(!result.stdout.contains("안녕"),"{}",result.stdout);
    assert!(!result.success);
}

const WEB:&str=r#"package app;

import jakarta.validation.Valid;
import jakarta.validation.constraints.NotBlank;
import java.net.URI;
import java.net.http.*;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.web.bind.annotation.*;

record Memo(@NotBlank String title) {}

@RestController
class MemoController {
    @GetMapping("/hello")
    Memo hello(@RequestParam String name) { return new Memo("안녕, " + name); }

    @PostMapping("/memos")
    Memo add(@Valid @RequestBody Memo memo) { return memo; }
}

@SpringBootApplication
public class Main {
    public static void main(String[] args) throws Exception {
        String name = new java.util.Scanner(System.in).nextLine();
        try (var context = SpringApplication.run(Main.class, args)) {
            int port = Integer.parseInt(context.getEnvironment().getProperty("local.server.port"));
            var client = HttpClient.newHttpClient();
            String base = "http://127.0.0.1:" + port;
            var hello = client.send(HttpRequest.newBuilder(URI.create(base + "/hello?name=" + java.net.URLEncoder.encode(name, "UTF-8"))).build(),
                HttpResponse.BodyHandlers.ofString());
            System.out.println(hello.statusCode() + " " + hello.body());
            var blank = client.send(HttpRequest.newBuilder(URI.create(base + "/memos"))
                .header("Content-Type", "application/json").POST(HttpRequest.BodyPublishers.ofString("{\"title\":\" \"}")).build(),
                HttpResponse.BodyHandlers.ofString());
            System.out.println(blank.statusCode());
            System.out.println(port != 8080 && port > 0);
        }
        /*PEAK*/
    }
}
"#;

#[tokio::test]
#[ignore="Needs network for the first download and JDK 25"]
async fn spring_boot_web_serves_json_on_an_auto_port_and_validates() {
    let task=task(&["spring-boot-web"],&[("민수","200 {\"title\":\"안녕, 민수\"}\n400\ntrue")]);
    assert_passed(&grade("spring-boot-web correct",&task,WEB).await);
    // Misconception: a constraint on the record checks itself without @Valid.
    let report=grade("spring-boot-web missing @Valid",&task,&WEB.replace("@Valid @RequestBody","@RequestBody")).await;
    assert!(!report.passed&&report.cases[0].stdout.contains("\n200\n"),"{}",report.cases[0].stdout);
    // Equivalent answer: read the port from the running web server instead of the environment.
    let alternative=WEB.replace("Integer.parseInt(context.getEnvironment().getProperty(\"local.server.port\"))",
        "((org.springframework.boot.web.server.context.WebServerApplicationContext) context).getWebServer().getPort()");
    assert_passed(&grade("spring-boot-web WebServer port alternative",&task,&alternative).await);
    // A context left open never ends; the learner reads why instead of a bare timeout.
    let open=WEB.replace("try (var context = SpringApplication.run(Main.class, args)) {","{ var context = SpringApplication.run(Main.class, args);");
    let report=grade("spring-boot-web context left open",&task,&open).await;
    assert!(!report.passed&&report.cases[0].state=="timeout"&&report.cases[0].stderr.contains("컨텍스트"),"{}",report.cases[0].stderr);
}

const JPA:&str=r#"package app;

import jakarta.persistence.*;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.data.jpa.repository.JpaRepository;

@Entity
class Memo {
    @Id @GeneratedValue Long id;
    String title;
    protected Memo() {}
    Memo(String title) { this.title = title; }
}

interface MemoRepository extends JpaRepository<Memo, Long> {
    long countByTitle(String title);
}

@SpringBootApplication
public class Main {
    public static void main(String[] args) {
        String title = new java.util.Scanner(System.in).nextLine();
        try (var context = SpringApplication.run(Main.class, args)) {
            var memos = context.getBean(MemoRepository.class);
            memos.save(new Memo(title));
            memos.save(new Memo(title));
            System.out.println(memos.count() + " " + memos.countByTitle(title));
        }
        /*PEAK*/
    }
}
"#;

#[tokio::test]
#[ignore="Needs network for the first download and JDK 25"]
async fn spring_boot_jpa_saves_through_a_repository_on_h2() {
    let task=task(&["spring-boot-jpa"],&[("우유","2 2"),("빵","2 2")]);
    assert_passed(&grade("spring-boot-jpa correct",&task,JPA).await);
    // Misconception: a class with an @Id is an entity without @Entity.
    let report=grade("spring-boot-jpa missing @Entity",&task,&JPA.replacen("@Entity\n","",1)).await;
    assert!(!report.passed);
    // Equivalent answer: a derived list query instead of the count query.
    let alternative=JPA.replace("long countByTitle(String title);","java.util.List<Memo> findByTitle(String title);")
        .replace("memos.countByTitle(title)","memos.findByTitle(title).size()");
    assert_passed(&grade("spring-boot-jpa findBy alternative",&task,&alternative).await);
}

const SECURITY:&str=r#"package app;

import java.net.URI;
import java.net.http.*;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.context.annotation.Bean;
import org.springframework.security.config.Customizer;
import org.springframework.security.config.annotation.web.builders.HttpSecurity;
import org.springframework.security.web.SecurityFilterChain;
import org.springframework.web.bind.annotation.*;

@RestController
class Pages {
    @GetMapping("/public") String open() { return "누구나"; }
    @GetMapping("/private") String closed() { return "회원만"; }
}

@SpringBootApplication
public class Main {
    @Bean
    SecurityFilterChain rules(HttpSecurity http) throws Exception {
        http.authorizeHttpRequests(requests -> requests
                .requestMatchers("/public").permitAll()
                .anyRequest().authenticated())
            .httpBasic(Customizer.withDefaults());
        return http.build();
    }

    public static void main(String[] args) throws Exception {
        new java.util.Scanner(System.in).hasNextLine();
        try (var context = SpringApplication.run(Main.class, args)) {
            int port = Integer.parseInt(context.getEnvironment().getProperty("local.server.port"));
            var client = HttpClient.newHttpClient();
            for (String path : new String[] {"/public", "/private"}) {
                var response = client.send(HttpRequest.newBuilder(URI.create("http://127.0.0.1:" + port + path)).build(),
                    HttpResponse.BodyHandlers.ofString());
                System.out.println(path + " " + response.statusCode());
            }
        }
        /*PEAK*/
    }
}
"#;

#[tokio::test]
#[ignore="Needs network for the first download and JDK 25"]
async fn spring_boot_security_with_web_allows_public_and_rejects_anonymous_private() {
    let task=task(&["spring-boot-web","spring-boot-security"],&[("","/public 200\n/private 401")]);
    assert_passed(&grade("spring-boot-security correct",&task,SECURITY).await);
    // Misconception: listing a rule for one path does not protect the rest unless asked.
    let report=grade("spring-boot-security permitAll",&task,&SECURITY.replace(".anyRequest().authenticated()",".anyRequest().permitAll()")).await;
    assert!(!report.passed&&report.cases[0].stdout.contains("/private 200"),"{}",report.cases[0].stdout);
    // Equivalent answer: a path pattern instead of the exact path.
    assert_passed(&grade("spring-boot-security pattern alternative",&task,&SECURITY.replace("requestMatchers(\"/public\")","requestMatchers(\"/pub*\")")).await);
}

const WEBSOCKET:&str=r#"package app;

import java.net.URI;
import java.net.http.*;
import java.util.concurrent.*;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.context.annotation.Configuration;
import org.springframework.web.socket.*;
import org.springframework.web.socket.config.annotation.*;
import org.springframework.web.socket.handler.TextWebSocketHandler;

class Echo extends TextWebSocketHandler {
    @Override
    protected void handleTextMessage(WebSocketSession session, TextMessage message) throws Exception {
        session.sendMessage(new TextMessage("메아리: " + message.getPayload()));
    }
}

@Configuration
@EnableWebSocket
class Sockets implements WebSocketConfigurer {
    public void registerWebSocketHandlers(WebSocketHandlerRegistry registry) { registry.addHandler(new Echo(), "/echo"); }
}

@SpringBootApplication
public class Main {
    public static void main(String[] args) throws Exception {
        String word = new java.util.Scanner(System.in).nextLine();
        try (var context = SpringApplication.run(Main.class, args)) {
            int port = Integer.parseInt(context.getEnvironment().getProperty("local.server.port"));
            var reply = new CompletableFuture<String>();
            var socket = HttpClient.newHttpClient().newWebSocketBuilder()
                .buildAsync(URI.create("ws://127.0.0.1:" + port + "/echo"), new WebSocket.Listener() {
                    public CompletionStage<?> onText(WebSocket ws, CharSequence data, boolean last) { reply.complete(data.toString()); return null; }
                }).get(5, TimeUnit.SECONDS);
            socket.sendText(word, true);
            System.out.println(reply.get(5, TimeUnit.SECONDS));
            socket.sendClose(WebSocket.NORMAL_CLOSURE, "").get(5, TimeUnit.SECONDS);
        }
        /*PEAK*/
    }
}
"#;

#[tokio::test]
#[ignore="Needs network for the first download and JDK 25"]
async fn spring_websocket_echoes_over_a_real_socket() {
    let task=task(&["spring-websocket"],&[("안녕","메아리: 안녕")]);
    assert_passed(&grade("spring-websocket correct",&task,WEBSOCKET).await);
    // Misconception: a handler class answers without being registered at a path.
    let report=grade("spring-websocket unregistered",&task,&WEBSOCKET.replace("registry.addHandler(new Echo(), \"/echo\");","")).await;
    assert!(!report.passed);
    // Equivalent answer: one handler bean injected into the configurer.
    let alternative=WEBSOCKET.replace("class Echo extends","@org.springframework.stereotype.Component\nclass Echo extends")
        .replace("class Sockets implements WebSocketConfigurer {","class Sockets implements WebSocketConfigurer {\n    private final Echo echo;\n    Sockets(Echo echo) { this.echo = echo; }")
        .replace("addHandler(new Echo(),","addHandler(echo,");
    assert_passed(&grade("spring-websocket injected handler alternative",&task,&alternative).await);
}

const MYSQL:&str=r#"import java.sql.*;

class Main {
    public static void main(String[] args) throws Exception {
        String url = new java.util.Scanner(System.in).nextLine();
        Driver driver = DriverManager.getDriver(url);
        System.out.println(driver.getClass().getName());
    }
}
"#;

/// No MySQL server here (that is a Docker lab); the probe proves the pinned driver loads and
/// claims `jdbc:mysql:` URLs through the source launcher.
#[tokio::test]
#[ignore="Needs network for the first download and JDK 25"]
async fn mysql_connector_j_registers_its_driver() {
    let task=task(&["mysql-connector-j"],&[("jdbc:mysql://127.0.0.1:3306/memo","com.mysql.cj.jdbc.Driver")]);
    assert_passed(&grade("mysql-connector-j correct",&task,MYSQL).await);
    // Misconception: the H2 set's driver does not understand MySQL URLs.
    let mut h2=task.clone();h2.libraries=vec!["h2".into()];
    assert!(!grade("mysql-connector-j with h2 only",&h2,MYSQL).await.passed);
}

/// Saved-file grading wraps Main.main in a contract class; under the compiled path that class
/// joins Main's package so it can call it.
#[tokio::test]
#[ignore="Needs network for the first download and JDK 25"]
async fn spring_context_saved_files_are_checked_in_the_learners_package() {
    let mut task=task(&["spring-context"],&[("민수","안녕, 민수\ntrue")]);
    task.expected_files=std::collections::BTreeMap::from([("greeting.txt".to_string(),"안녕, 민수".to_string())]);
    let saving=CONTEXT.replace("System.out.println(context.getBean(Door.class).open(name));",
        "String text = context.getBean(Door.class).open(name);\n            java.nio.file.Files.writeString(java.nio.file.Path.of(\"greeting.txt\"), text);\n            System.out.println(text);")
        .replace("public static void main(String[] args) {","public static void main(String[] args) throws Exception {");
    assert_passed(&grade("spring-context saved file",&task,&saving).await);
    let report=grade("spring-context file not saved",&task,CONTEXT).await;
    assert!(!report.passed);
}

/// Prepared `.java` files compile with Main: `Greeter` is used by Main's classes, `Clock` is
/// never named anywhere and is found only by scanning the compiled folder.
#[tokio::test]
#[ignore="Needs network for the first download and JDK 25"]
async fn spring_context_compiles_prepared_java_files() {
    let mut task=task(&["spring-context"],&[("민수","안녕, 민수\ntrue")]);
    task.files=std::collections::BTreeMap::from([
        ("app/Greeter.java".to_string(),"package app;\n\nimport org.springframework.stereotype.Component;\n\n@Component\npublic class Greeter { public String greet(String name) { return \"안녕, \" + name; } }\n".to_string()),
        ("app/Clock.java".to_string(),"package app;\n\nimport org.springframework.stereotype.Component;\n\n@Component\npublic class Clock {}\n".to_string()),
    ]);
    let source=CONTEXT.replace("@Component\nclass Greeter { String greet(String name) { return \"안녕, \" + name; } }\n","")
        .replace("context.getBean(Greeter.class) == context.getBean(Greeter.class)","context.containsBean(\"clock\")");
    assert!(!source.contains("class Greeter"));
    assert_passed(&grade("spring-context prepared files",&task,&source).await);
}
