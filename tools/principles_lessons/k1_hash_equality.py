"""K1 해시: hashCode·해시 표 조회 → SHA-256 내용 지문 → 짧은 지문의 충돌 → 키가 있는 HMAC (JDK 25 표준 API만)."""
import hashlib
import hmac

from common import START_NEW, START_PREV, TODO_RUN_BEFORE, TODO_RUN_AFTER, TODO_SUBMIT, java_lesson
from security_common import SECURITY, step

# ---------------------------------------------------------------- unit 1: hashCode와 해시 표
S1_START = """import java.util.HashSet;
import java.util.Scanner;
import java.util.Set;

// 자료실에 올라온 파일 이름이 이미 있는지 확인해요.
class Main {
    public static void main(String[] args) {
        Scanner in = new Scanner(System.in);
        // 고칠 곳: 이름 대신 이름의 hashCode만 기억해요.
        Set<Integer> seen = new HashSet<>();
        while (in.hasNext()) {
            String name = in.next();
            System.out.println(name + " hashCode " + name.hashCode());
            // 고칠 곳: 기억한 hashCode로 이미 있는지 판단해요.
            if (seen.add(name.hashCode())) {
                System.out.println(name + " 새 이름이에요");
            } else {
                System.out.println(name + " 이미 있어요");
            }
        }
    }
}
"""
FIX1A = ("""        // 고칠 곳: 이름 대신 이름의 hashCode만 기억해요.
        Set<Integer> seen = new HashSet<>();""", """        // 이름 자체를 기억해요. HashSet이 hashCode로 칸을 찾고 equals로 진짜 같은지 확인해요.
        Set<String> seen = new HashSet<>();""")
FIX1B = ("""            // 고칠 곳: 기억한 hashCode로 이미 있는지 판단해요.
            if (seen.add(name.hashCode())) {""", """            // add는 같은 이름(equals)이 이미 있으면 false를 돌려줘요.
            if (seen.add(name)) {""")
S1_SOLUTION = S1_START.replace(*FIX1A).replace(*FIX1B)

S2_START = """import java.util.HashSet;
import java.util.Scanner;
import java.util.Set;

// 자료실 문서예요. 이름이 같으면 같은 문서로 봐요.
class Doc {
    String name;

    Doc(String name) {
        this.name = name;
    }

    @Override
    public boolean equals(Object o) {
        return o instanceof Doc other && name.equals(other.name);
    }

    @Override
    public int hashCode() {
        return name.hashCode();
    }
}

class Main {
    public static void main(String[] args) {
        Scanner in = new Scanner(System.in);
        Set<Doc> docs = new HashSet<>();
        Doc doc = new Doc(in.next());
        docs.add(doc);
        String newName = in.next();
        // 고칠 곳: 표에 든 문서의 이름을 그 자리에서 바꿔요.
        doc.name = newName;
        System.out.println("이름 " + doc.name);
        System.out.println("찾았나요? " + docs.contains(doc));
        System.out.println("지웠나요? " + docs.remove(doc));
        System.out.println("남은 문서 " + docs.size() + "개");
    }
}
"""
FIX2 = ("""        // 고칠 곳: 표에 든 문서의 이름을 그 자리에서 바꿔요.
        doc.name = newName;""", """        // 이름이 바뀌면 hashCode도 바뀌어요. 표에서 먼저 빼고, 바꾼 뒤 다시 넣어요.
        docs.remove(doc);
        doc.name = newName;
        docs.add(doc);""")
S2_SOLUTION = S2_START.replace(*FIX2)

# ---------------------------------------------------------------- unit 2: 내용 지문
SHA256_HELPER = """    // 내용(바이트)의 SHA-256 지문을 만들어요. 결과는 항상 32바이트예요.
    static byte[] sha256(String content) throws NoSuchAlgorithmException {
        MessageDigest digest = MessageDigest.getInstance("SHA-256");
        return digest.digest(content.getBytes(StandardCharsets.UTF_8));
    }
"""
S3_START = """import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.HexFormat;
import java.util.Scanner;

// 백업한 파일이 지금도 그대로인지 확인해요.
class Main {
""" + SHA256_HELPER + """
    public static void main(String[] args) throws NoSuchAlgorithmException {
        Scanner in = new Scanner(System.in);
        // 백업할 때는 내용 대신 크기와 지문만 기록해 둬요.
        String backup = in.next();
        int savedSize = backup.length();
        byte[] savedDigest = sha256(backup);
        System.out.println("백업 크기 " + savedSize + " 지문 " + HexFormat.of().formatHex(savedDigest));

        String now = in.next();
        byte[] nowDigest = sha256(now);
        System.out.println("지금 크기 " + now.length() + " 지문 " + HexFormat.of().formatHex(nowDigest));
        // 고칠 곳: 크기만 같으면 그대로라고 판단해요.
        boolean same = now.length() == savedSize;
        System.out.println(same ? "그대로예요" : "바뀌었어요");
    }
}
"""
FIX3 = ("""        // 고칠 곳: 크기만 같으면 그대로라고 판단해요.
        boolean same = now.length() == savedSize;""", """        // 두 지문의 바이트를 하나하나 비교해요. 글자 하나만 달라도 지문이 완전히 달라져요.
        boolean same = MessageDigest.isEqual(nowDigest, savedDigest);""")
S3_SOLUTION = S3_START.replace(*FIX3)

DEDUPE_HEAD = """import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.HashMap;
import java.util.HexFormat;
import java.util.Map;
import java.util.Scanner;

// 자료실에 올라온 파일 중 내용이 같은 것은 한 번만 저장해요.
class Main {
""" + SHA256_HELPER

S4_START = DEDUPE_HEAD + """
    public static void main(String[] args) throws NoSuchAlgorithmException {
        Scanner in = new Scanner(System.in);
        // 열쇠 → 그 열쇠로 처음 저장한 파일 이름
        Map<String, String> stored = new HashMap<>();
        while (in.hasNext()) {
            String name = in.next();
            String content = in.next();
            // 고칠 곳: 파일 이름을 열쇠로 써요.
            String key = name;
            String first = stored.putIfAbsent(key, name);
            if (first == null) {
                System.out.println(name + " 저장");
            } else {
                System.out.println(name + " 건너뜀: 같은 내용이 " + first + "에 있어요");
            }
        }
        System.out.println("저장한 파일 " + stored.size() + "개");
    }
}
"""
FIX4 = ("""            // 고칠 곳: 파일 이름을 열쇠로 써요.
            String key = name;""", """            // 내용의 지문을 16진수 글자로 바꿔 열쇠로 써요. String은 내용으로 equals·hashCode를 계산해요.
            String key = HexFormat.of().formatHex(sha256(content));""")
S4_SOLUTION = S4_START.replace(*FIX4)

S5_START = DEDUPE_HEAD + """
    public static void main(String[] args) throws NoSuchAlgorithmException {
        Scanner in = new Scanner(System.in);
        // 열쇠 → 그 열쇠로 처음 저장한 파일 이름
        Map<String, String> stored = new HashMap<>();
        while (in.hasNext()) {
            String name = in.next();
            String content = in.next();
            String fingerprint = HexFormat.of().formatHex(sha256(content));
            // 화면에는 지문의 앞 4글자만 짧게 보여 줘요.
            System.out.println(name + " 짧은 지문 " + fingerprint.substring(0, 4));
            // 고칠 곳: 짧은 지문을 열쇠로 써요.
            String key = fingerprint.substring(0, 4);
            String first = stored.putIfAbsent(key, name);
            if (first == null) {
                System.out.println(name + " 저장");
            } else {
                System.out.println(name + " 건너뜀: 같은 내용이 " + first + "에 있어요");
            }
        }
        System.out.println("저장한 파일 " + stored.size() + "개");
    }
}
"""
FIX5 = ("""            // 고칠 곳: 짧은 지문을 열쇠로 써요.
            String key = fingerprint.substring(0, 4);""", """            // 열쇠는 64글자(256비트) 전체 지문이에요. 앞 4글자(16비트)는 65536가지뿐이라 쉽게 겹쳐요.
            String key = fingerprint;""")
S5_SOLUTION = S5_START.replace(*FIX5)

# ---------------------------------------------------------------- unit 3: 키가 있는 확인 값
MAC_IMPORTS = """import java.nio.charset.StandardCharsets;
import java.security.GeneralSecurityException;
import java.security.MessageDigest;
"""
S6_START = MAC_IMPORTS + """import java.util.Scanner;
import javax.crypto.Mac;
import javax.crypto.spec.SecretKeySpec;

// 보낸 내용이 가는 길에 바뀌지 않았는지 받는 쪽에서 확인해요.
class Main {
    // 보내는 쪽과 받는 쪽만 아는 비밀 키예요.
    static final byte[] SHARED_KEY = "mq3-shared-secret-key-0123456789".getBytes(StandardCharsets.UTF_8);
    // 공격자는 이 코드를 다 알지만 비밀 키는 몰라서 자기 키를 써요.
    static final byte[] ATTACKER_KEY = "attacker-guess-key-0000000000000".getBytes(StandardCharsets.UTF_8);

    // 내용에 붙여 보낼 확인 값(태그)을 만들어요.
    static byte[] tag(byte[] key, String body) throws GeneralSecurityException {
        // 고칠 곳: 키를 쓰지 않고 내용의 SHA-256만 계산해요.
        return MessageDigest.getInstance("SHA-256").digest(body.getBytes(StandardCharsets.UTF_8));
    }

    public static void main(String[] args) throws GeneralSecurityException {
        Scanner in = new Scanner(System.in);
        String body = in.next();
        String attack = in.next();
        // 보내는 쪽: 내용과 태그를 함께 보내요.
        byte[] sentTag = tag(SHARED_KEY, body);
        // 공격자: attack이 -가 아니면 내용을 바꾸고 태그도 다시 계산해 끼워 넣어요.
        boolean tampered = !attack.equals("-");
        String received = tampered ? attack : body;
        byte[] receivedTag = tampered ? tag(ATTACKER_KEY, attack) : sentTag;
        // 받는 쪽: 받은 내용으로 태그를 다시 계산해 받은 태그와 비교해요.
        boolean ok = MessageDigest.isEqual(tag(SHARED_KEY, received), receivedTag);
        System.out.println("받은 내용 " + received);
        System.out.println(ok ? "통과" : "거절: 태그가 맞지 않아요");
    }
}
"""
FIX6 = ("""        // 고칠 곳: 키를 쓰지 않고 내용의 SHA-256만 계산해요.
        return MessageDigest.getInstance("SHA-256").digest(body.getBytes(StandardCharsets.UTF_8));""",
        """        // HMAC-SHA256: 키와 내용을 함께 넣어 태그를 만들어요. 키가 다르면 전혀 다른 태그가 나와요.
        Mac mac = Mac.getInstance("HmacSHA256");
        mac.init(new SecretKeySpec(key, "HmacSHA256"));
        return mac.doFinal(body.getBytes(StandardCharsets.UTF_8));""")
S6_SOLUTION = S6_START.replace(*FIX6)

HMAC_HELPER = """    static final byte[] SHARED_KEY = "mq3-shared-secret-key-0123456789".getBytes(StandardCharsets.UTF_8);

    // 비밀 키로 내용의 HMAC-SHA256 태그를 만들어요.
    static byte[] tag(String body) throws GeneralSecurityException {
        Mac mac = Mac.getInstance("HmacSHA256");
        mac.init(new SecretKeySpec(SHARED_KEY, "HmacSHA256"));
        return mac.doFinal(body.getBytes(StandardCharsets.UTF_8));
    }
"""
S7_START = MAC_IMPORTS + """import java.util.HexFormat;
import java.util.Scanner;
import javax.crypto.Mac;
import javax.crypto.spec.SecretKeySpec;

// 다른 서버가 16진수 글자로 보낸 태그를 확인해요.
class Main {
""" + HMAC_HELPER + """
    // 받은 태그가 다시 계산한 태그와 같은지 확인해요.
    static boolean verify(String body, String receivedHex) throws GeneralSecurityException {
        byte[] expected = tag(body);
        // 고칠 곳: 16진수 글자끼리 문자열로 비교해요.
        return HexFormat.of().formatHex(expected).equals(receivedHex);
    }

    public static void main(String[] args) throws GeneralSecurityException {
        Scanner in = new Scanner(System.in);
        while (in.hasNext()) {
            String body = in.next();
            String how = in.next();
            String hex = HexFormat.of().formatHex(tag(body));
            // 보내는 쪽에 따라 대문자로 적어 보내기도 해요. 위조는 첫 바이트를 바꾼 태그예요.
            String received = switch (how) {
                case "대문자" -> hex.toUpperCase();
                case "위조" -> (hex.startsWith("00") ? "ff" : "00") + hex.substring(2);
                default -> hex;
            };
            System.out.println(body + " " + how + " " + (verify(body, received) ? "통과" : "거절"));
        }
    }
}
"""
FIX7 = ("""        // 고칠 곳: 16진수 글자끼리 문자열로 비교해요.
        return HexFormat.of().formatHex(expected).equals(receivedHex);""", """        // 글자를 바이트로 되돌려 비교해요. 대소문자는 같은 바이트예요.
        // MessageDigest.isEqual은 다른 바이트를 만나도 멈추지 않아 걸리는 시간이 내용에 따라 달라지지 않아요.
        return MessageDigest.isEqual(expected, HexFormat.of().parseHex(receivedHex));""")
S7_SOLUTION = S7_START.replace(*FIX7)

# ---------------------------------------------------------------- challenge
S8_START = MAC_IMPORTS + """import java.util.HashMap;
import java.util.HexFormat;
import java.util.Map;
import java.util.Scanner;
import javax.crypto.Mac;
import javax.crypto.spec.SecretKeySpec;

// 업로드마다 파일 이름, 내용, 보낸 쪽이 붙인 태그(16진수)가 와요.
class Main {
""" + HMAC_HELPER + """
    static boolean verify(String body, String receivedHex) throws GeneralSecurityException {
        return MessageDigest.isEqual(tag(body), HexFormat.of().parseHex(receivedHex));
    }

    static String fingerprint(String content) throws GeneralSecurityException {
        byte[] digest = MessageDigest.getInstance("SHA-256").digest(content.getBytes(StandardCharsets.UTF_8));
        return HexFormat.of().formatHex(digest);
    }

    public static void main(String[] args) throws GeneralSecurityException {
        Scanner in = new Scanner(System.in);
        Map<String, String> stored = new HashMap<>();
        while (in.hasNext()) {
            String name = in.next();
            String content = in.next();
            String receivedHex = in.next();
            // 고칠 곳: 태그를 확인하는 줄이 없어요.
            // 고칠 곳: 파일 이름을 열쇠로 써요.
            String key = name;
            String first = stored.putIfAbsent(key, name);
            if (first == null) {
                System.out.println(name + " 저장");
            } else {
                System.out.println(name + " 건너뜀: 같은 내용이 " + first + "에 있어요");
            }
        }
        System.out.println("저장한 파일 " + stored.size() + "개");
    }
}
"""
FIX8A = ("""            // 고칠 곳: 태그를 확인하는 줄이 없어요.
""", """            // 저장하기 전에 태그부터 확인해요. 위조한 파일이 열쇠 자리를 먼저 차지하지 못하게 해요.
            if (!verify(content, receivedHex)) { System.out.println(name + " 거절: 태그가 맞지 않아요"); continue; }
""")
FIX8B = ("""            // 고칠 곳: 파일 이름을 열쇠로 써요.
            String key = name;""", """            // 내용이 같은 파일은 전체 지문이 같아요.
            String key = fingerprint(content);""")
S8_SOLUTION = S8_START.replace(*FIX8A).replace(*FIX8B)

# Real HMAC-SHA256 tags with SHARED_KEY (Python hmac here; the JDK run then accepts or rejects them).
def _tag(body):
    return hmac.new(b'mq3-shared-secret-key-0123456789', body.encode('utf-8'), hashlib.sha256).hexdigest()


T = {body: _tag(body) for body in ('hello', 'report', 'memo', '메모255', '메모320')}


LESSON = java_lesson(
    key='hash-and-equality', folder='hash_and_equality', pilot='해', revision=1, **SECURITY,
    title='해시 · 같은 값과 같은 내용은 다르게 확인해요',
    audience='클래스·컬렉션(HashSet·HashMap)을 써 본 자바 학습자. 보안·암호를 처음 배우는 사람',
    prerequisites=['문자열·정수 값과 메서드를 읽고 고칠 수 있어요(자바 · 값, 자바 · 메서드).',
                   'equals와 hashCode를 재정의한 클래스를 HashSet에 넣어 봤어요(클래스와 객체).'],
    objectives=['hashCode는 해시 표의 칸을 고르는 짧은 요약이고, 같은지는 equals로 확인한다는 것을 실행 결과로 설명해요.',
                'SHA-256 내용 지문으로 바뀐 파일과 같은 내용을 찾고, 짧은 지문은 서로 다른 내용에서도 겹친다는 반례를 직접 봐요.',
                '지문만으로는 변조를 막지 못하는 이유를 겪고, 비밀 키가 들어간 HMAC 태그를 바이트로 비교해 변조를 거절해요.'],
    scope=['String.hashCode 충돌과 HashSet의 hashCode→equals 확인, 넣은 뒤 바뀐 열쇠, MessageDigest SHA-256 지문과 바이트 비교, '
           '지문을 열쇠로 쓰는 중복 판별, 짧은 지문의 충돌, HMAC-SHA256 태그와 MessageDigest.isEqual 비교'],
    out_of_scope=['비밀번호 저장·암호화·공개키 서명(다음 수업 password-and-signatures)', '해시 알고리즘의 내부 구현',
                  '키를 안전하게 나눠 갖는 방법(키 교환·키 관리)', '응답 시간 측정으로 하는 실제 타이밍 공격'],
    sources=[
        ('https://docs.oracle.com/en/java/javase/25/docs/api/java.base/java/lang/Object.html#hashCode()',
         '서로 다른 객체가 같은 hashCode를 가져도 돼요. equals가 같다고 본 두 객체만 같은 hashCode여야 해요.',
         '공식 API 계약이에요. "Aa"와 "BB"의 hashCode가 같다는 것을 JDK 25 실행으로 확인해요.'),
        ('https://docs.oracle.com/en/java/javase/25/docs/api/java.base/java/util/Set.html',
         '집합 원소의 equals 비교에 영향을 주는 값을 원소로 넣은 뒤 바꾸면 집합의 동작이 정해져 있지 않아요.',
         '공식 API 경고예요. 이름을 바꾼 문서를 HashSet이 찾지 못하는 것을 실행으로 확인해요.'),
        ('https://docs.oracle.com/en/java/javase/25/docs/specs/security/standard-names.html',
         'SHA-256과 HmacSHA256은 JDK가 표준 이름으로 제공하는 알고리즘이에요.',
         '공식 표준 이름 목록이에요. 직접 구현하지 않고 MessageDigest·Mac으로만 써요.'),
        ('https://docs.oracle.com/en/java/javase/25/docs/api/java.base/java/security/MessageDigest.html#isEqual(byte%5B%5D,byte%5B%5D)',
         'MessageDigest.isEqual의 계산 시간은 첫 배열의 길이에만 달려 있고 내용에 달려 있지 않아요.',
         '공식 API 설명이에요. 시간 측정은 하지 않고, 대문자 태그를 바이트로 비교해 통과하는 것을 실행으로 확인해요.'),
        ('https://www.rfc-editor.org/rfc/rfc2104',
         'HMAC은 비밀 키와 해시 함수로 메시지 인증 코드를 만들어요. 키가 없으면 맞는 코드를 만들 수 없어요.',
         'RFC 2104 정의예요. 다른 키로 만든 태그가 거절되는 것을 JDK 25 실행으로 확인해요.'),
    ],
    description='자료실에 올라오는 파일의 이름표·지문·태그를 차례로 고쳐요. 같은 이름, 같은 내용, 바뀌지 않은 내용을 각각 무엇으로 확인하는지 나눠요.',
    brief=('hashCode와 해시 표, SHA-256 내용 지문, 짧은 지문의 충돌, HMAC 태그를 다뤄요.',
           '자료실 업로드에서 위조된 파일을 거절하고 같은 내용은 한 번만 저장해요.',
           ['hashCode가 같아도 다른 값일 수 있어요.', '내용 지문으로 바뀐 것과 같은 것을 찾아요.', '키가 있어야 변조를 막아요.'],
           '실제 JDK 25의 MessageDigest·Mac으로 실행해요. 입력은 미리 정해 둔 파일 이름과 내용이에요.',
           '해시 값이 같으면 내용도 같다고 믿어도 될까요?'),
    representative=dict(slug='verified-upload', expected_action='저장하기 전에 HMAC 태그를 바이트로 확인하고, 내용의 전체 지문을 열쇠로 써서 중복을 가려요.',
                        acceptance='위조 태그는 거절하고, 위조 파일이 먼저 와도 뒤에 온 진짜 파일은 저장하며, 같은 내용은 한 번만 저장해야 해요.',
                        reset='준비 코드와 입력으로 돌아가요.', narration='위조 파일이 저장되는 것을 보고 확인 줄과 열쇠 줄을 고쳐 다시 실행해요.'),
    chapters=[
        dict(title='해시 표는 hashCode로 칸을 찾아요', objectives=['hashCode가 해시 표에서 하는 일과 하지 못하는 일을 실행 결과로 구별해요.'],
             units=[
                 dict(title='같은 hashCode, 다른 이름', objectives=['hashCode가 같아도 다른 값일 수 있고, 해시 표는 equals로 다시 확인한다는 것을 설명해요.',
                                                               '해시 표에 넣은 뒤 열쇠의 값이 바뀌면 찾지 못하는 이유를 설명해요.'],
                      premise='자료실은 올라온 파일 이름과 문서를 HashSet에 넣어 이미 있는지 빠르게 찾아요.',
                      steps=[
                          step(slug='hashcode-is-not-identity', title='hashCode만 같은 이름을 새 이름으로 받으세요',
                               objectives=['hashCode가 같아도 서로 다른 문자열일 수 있다는 것을 확인하고, 해시 표에 값 자체를 넣어요.'],
                               start=START_NEW,
                               intro=['입력 `Aa BB`는 서로 다른 두 이름이에요. 그런데 실행하면 BB가 이미 있다고 나와요.'],
                               know='hashCode는 값을 int 하나로 줄인 요약이에요. 서로 다른 값이 같은 hashCode를 가질 수 있어요(충돌). HashSet은 hashCode로 칸을 고른 뒤, 그 칸 안에서 equals로 진짜 같은지 확인해요.',
                               todo=[TODO_RUN_BEFORE + ' 두 이름의 hashCode 줄을 비교하세요.',
                                     '`Set<Integer> seen` 줄을 이름 자체를 담는 `Set<String>`으로 고치세요.',
                                     '`seen.add(name.hashCode())`를 `seen.add(name)`으로 고치세요.',
                                     TODO_RUN_AFTER, TODO_SUBMIT],
                               starter=S1_START, solution=S1_SOLUTION,
                               tests=[('Aa BB', 'Aa hashCode 2112\nAa 새 이름이에요\nBB hashCode 2112\nBB 새 이름이에요'),
                                      ('보고서 메모 보고서', '보고서 hashCode 47906864\n보고서 새 이름이에요\n메모 hashCode 1526484\n메모 새 이름이에요\n보고서 hashCode 47906864\n보고서 이미 있어요'),
                                      ('AaAa BBBB AaBB AaAa', 'AaAa hashCode 2031744\nAaAa 새 이름이에요\nBBBB hashCode 2031744\nBBBB 새 이름이에요\nAaBB hashCode 2031744\nAaBB 새 이름이에요\nAaAa hashCode 2031744\nAaAa 이미 있어요')],
                               success='hashCode가 같은 다른 이름은 새 이름이고, 정말 같은 이름만 이미 있다고 나와요.',
                               complexity=dict(prior='equals와 hashCode를 재정의한 객체를 HashSet에 넣어 봤어요.', new='hashCode 충돌과 해시 표의 equals 확인',
                                               changed='집합에 넣는 것을 hashCode에서 이름 자체로', evidence='두 이름의 hashCode 줄과 새 이름·이미 있어요 판정', lines=2),
                               narration=[
                                   ('say', 'Aa와 BB는 분명히 다른 이름이에요.', 'text:입력 Aa BB는 서로 다른 두 이름이에요.'),
                                   ('run',),
                                   ('say', '둘 다 hashCode가 2112예요. 그래서 BB가 이미 있다고 나왔어요.', 'output'),
                                   ('say', '이 집합은 이름이 아니라 hashCode 숫자만 기억해요.', 'code:Set<Integer> seen = new HashSet<>();'),
                                   ('patch', *FIX1A, '집합에 이름 자체를 담게 바꿔요.'),
                                   ('patch', *FIX1B, 'add에도 hashCode 대신 이름을 넘겨요.'),
                                   ('run',),
                                   ('say', 'hashCode는 여전히 둘 다 2112예요. 그래도 BB 새 이름이에요가 나왔어요.', 'output'),
                                   ('say', 'HashSet이 같은 칸을 찾은 뒤 equals로 다시 확인했거든요.', 'text:그 칸 안에서 equals로 진짜 같은지 확인해요.'),
                                   ('say', '조심하세요. hashCode가 같으면 같은 값이라고 믿기 쉬워요. hashCode는 칸을 고르는 데만 써요.', 'text:서로 다른 값이 같은 hashCode를 가질 수 있어요(충돌).'),
                                   ('submit',)],
                               review={'조심하세요. hashCode가 같으면 같은 값이라고 믿기 쉬워요. hashCode는 칸을 고르는 데만 써요.':
                                       '시작 코드가 바로 hashCode만으로 같음을 판단하는 실수이고, Aa·BB 입력에서 BB를 이미 있다고 잘못 말하는 것을 앞 실행에서 봤어요.'},
                               accepts=[([('new HashSet<>();', 'new java.util.TreeSet<>();')], 'TreeSet은 compareTo로 같은지 판단해요. 이름 자체를 비교하니 같은 결과예요.')],
                               rejects=[([('        Set<String> seen = new HashSet<>();', '        Set<Integer> seen = new HashSet<>();'),
                                          ('seen.add(name)', 'seen.add(java.util.Objects.hash(name))')],
                                         'hashCode를 다른 방법으로 계산해도 int 하나의 요약이라 Aa와 BB가 또 겹쳐요.')]),
                          step(slug='key-changed-after-insert', title='이름을 바꾼 문서를 해시 표에서 다시 찾게 하세요',
                               objectives=['해시 표가 넣을 때의 hashCode로 칸을 정한다는 것을 확인하고, 열쇠 값을 바꿀 때 빼고 다시 넣어요.'],
                               start=START_NEW,
                               intro=['첫 입력은 문서 이름, 둘째 입력은 바꿀 이름이에요. 입력 `초안 최종`으로 이름을 바꾸면 그 문서를 찾지도, 지우지도 못해요.'],
                               know='HashSet은 원소를 넣을 때 그때의 hashCode로 칸을 정해요. 넣은 뒤 equals·hashCode에 쓰는 값을 바꾸면, 찾을 때는 새 hashCode로 다른 칸을 봐요.',
                               todo=[TODO_RUN_BEFORE + ' `찾았나요?`, `지웠나요?`, `남은 문서` 줄을 읽으세요.',
                                     '`doc.name = newName;` 줄 앞에 `docs.remove(doc);`를, 뒤에 `docs.add(doc);`를 쓰세요.',
                                     TODO_RUN_AFTER, TODO_SUBMIT],
                               starter=S2_START, solution=S2_SOLUTION,
                               tests=[('초안 최종', '이름 최종\n찾았나요? true\n지웠나요? true\n남은 문서 0개'),
                                      ('메모 메모', '이름 메모\n찾았나요? true\n지웠나요? true\n남은 문서 0개'),
                                      ('a.txt b.txt', '이름 b.txt\n찾았나요? true\n지웠나요? true\n남은 문서 0개')],
                               success='이름을 바꾼 뒤에도 문서를 찾고 지울 수 있어요.',
                               complexity=dict(prior='hashCode로 칸을 찾고 equals로 확인하는 것을 봤어요.', new='넣을 때 정해지는 칸',
                                               changed='이름을 바꾸기 전에 빼고 바꾼 뒤 다시 넣음', evidence='찾았나요·지웠나요·남은 문서 줄', lines=2),
                               narration=[
                                   ('say', '초안이라는 문서를 넣고 이름을 최종으로 바꾸는 코드예요.', 'text:입력 초안 최종으로 이름을 바꾸면'),
                                   ('run',),
                                   ('say', '찾았나요? false, 지웠나요? false예요. 문서는 1개 남았어요.', 'output'),
                                   ('say', '이 줄이 표 안에 든 문서의 이름을 바꿔요. 표의 칸은 그대로예요.', 'code:doc.name = newName;'),
                                   ('say', '찾을 때는 최종의 hashCode로 다른 칸을 봐서 못 찾았어요.', 'text:찾을 때는 새 hashCode로 다른 칸을 봐요.'),
                                   ('patch', *FIX2, '바꾸기 전에 빼고, 바꾼 뒤 다시 넣어요.'),
                                   ('run',),
                                   ('say', '이제 찾았나요? true, 지웠나요? true, 남은 문서 0개예요.', 'output'),
                                   ('say', '조심하세요. 바꾼 뒤 add만 하기 쉬워요. 그러면 옛 칸에 남은 문서 때문에 지운 뒤에도 1개가 남아요.', 'code:docs.add(doc);#2'),
                                   ('submit',)],
                               review={'조심하세요. 바꾼 뒤 add만 하기 쉬워요. 그러면 옛 칸에 남은 문서 때문에 지운 뒤에도 1개가 남아요.':
                                       'remove를 빼먹고 다시 넣기만 하는 것이 흔한 수정이에요. 기록된 오답(remove 없이 add)이 지운 뒤에도 남은 문서 1개를 출력해 거절되는 것을 실행으로 확인해요.'},
                               accepts=[([('        docs.remove(doc);\n        doc.name = newName;\n        docs.add(doc);',
                                           '        docs.remove(doc);\n        doc = new Doc(newName);\n        docs.add(doc);')],
                                         '이름을 바꾸는 대신 새 문서 객체를 만들어 넣어도 표의 칸이 새 이름에 맞아요.')],
                               rejects=[([('        docs.remove(doc);\n        doc.name = newName;', '        doc.name = newName;')],
                                         '빼지 않고 다시 넣기만 하면 옛 칸에 같은 객체가 남아 지운 뒤에도 1개가 남아요.')]),
                      ]),
             ]),
        dict(title='내용 지문으로 바뀐 것과 같은 것을 찾아요', objectives=['SHA-256 지문으로 내용의 변경과 중복을 판별하고, 지문의 길이가 짧으면 겹친다는 것을 확인해요.'],
             units=[
                 dict(title='SHA-256 지문', objectives=['내용 전체를 보관하지 않고도 지문으로 바뀐 것을 찾고, 지문을 바이트로 비교해요.',
                                                     '같은 내용의 파일을 지문 열쇠로 찾고, 지문을 줄이면 다른 내용끼리 겹친다는 반례를 봐요.'],
                      premise='자료실은 파일 내용을 그대로 다 비교하지 않아요. MessageDigest로 만든 SHA-256 지문(32바이트)을 기록해 두고 비교해요.',
                      steps=[
                          step(slug='digest-detects-change', title='크기 대신 지문으로 바뀐 것을 찾으세요',
                               objectives=['SHA-256 지문은 글자 하나만 바뀌어도 달라진다는 것을 확인하고, 두 지문을 바이트로 비교해요.'],
                               start=START_NEW,
                               intro=['첫 입력은 백업한 내용, 둘째 입력은 지금 내용이에요. 백업 기록에는 크기와 지문만 남아 있어요.',
                                      '입력 `hello jello`는 첫 글자가 바뀌었는데 그대로라고 나와요.'],
                               know='`MessageDigest.getInstance("SHA-256")`의 `digest`는 내용으로 32바이트 지문을 만들어요. `byte[]`끼리 `equals`로 비교하면 내용이 아니라 같은 배열 객체인지를 봐요. 내용 비교는 `MessageDigest.isEqual`로 해요.',
                               todo=[TODO_RUN_BEFORE + ' 두 지문 줄을 비교하세요.',
                                     '`boolean same` 줄을 두 지문 `nowDigest`, `savedDigest`를 `MessageDigest.isEqual`로 비교하는 코드로 고치세요.',
                                     TODO_RUN_AFTER, TODO_SUBMIT],
                               starter=S3_START, solution=S3_SOLUTION,
                               tests=[('hello jello', '백업 크기 5 지문 2cf24dba5fb0a30e26e83b2ac5b9e29e1b161e5c1fa7425e73043362938b9824\n지금 크기 5 지문 187c9bceeb919e1b3e6d20fa50ecabf7d9d50b5343e8f9a3d912abb13929102e\n바뀌었어요'), ('hello hello', '백업 크기 5 지문 2cf24dba5fb0a30e26e83b2ac5b9e29e1b161e5c1fa7425e73043362938b9824\n지금 크기 5 지문 2cf24dba5fb0a30e26e83b2ac5b9e29e1b161e5c1fa7425e73043362938b9824\n그대로예요'), ('메모 메모!', '백업 크기 2 지문 c8a14bcd7060e8b8f06d41be1a29fbbd9d7d8e5c728e5aab91ffa535d2e294e7\n지금 크기 3 지문 353bd501d5f5206171a731fa5b028388dba4cb01d48f0259d459d7b3993cafd6\n바뀌었어요'), ('abc abd', '백업 크기 3 지문 ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad\n지금 크기 3 지문 a52d159f262b2c6ddb724a61840befc36eb30c88877a4030b65cbe86298449c9\n바뀌었어요')],
                               success='내용이 같으면 그대로예요, 한 글자라도 다르면 바뀌었어요가 나와요.',
                               complexity=dict(prior='byte 배열과 메서드 호출을 써 봤어요.', new='SHA-256 내용 지문과 바이트 비교',
                                               changed='판단 기준을 크기에서 지문으로', evidence='두 지문 줄과 그대로예요·바뀌었어요 판정', lines=1),
                               narration=[
                                   ('say', 'hello가 jello로 바뀐 경우예요. 크기는 둘 다 5예요.', 'text:입력 hello jello는 첫 글자가 바뀌었는데 그대로라고 나와요.'),
                                   ('run',),
                                   ('say', '두 지문이 첫 글자부터 전혀 달라요. 그런데 그대로예요가 나왔어요.', 'output'),
                                   ('say', '이 줄이 크기만 비교하기 때문이에요.', 'code:boolean same = now.length() == savedSize;'),
                                   ('patch', *FIX3, '두 지문을 MessageDigest.isEqual로 비교해요.'),
                                   ('run',),
                                   ('say', '이제 바뀌었어요가 나와요. 글자 하나로 지문 전체가 달라졌어요.', 'output'),
                                   ('say', '조심하세요. nowDigest.equals(savedDigest)로 쓰기 쉬워요. 배열의 equals는 같은 객체인지만 봐서 늘 false예요.', 'text:byte[]끼리 equals로 비교하면 내용이 아니라 같은 배열 객체인지를 봐요.'),
                                   ('submit',)],
                               review={'조심하세요. nowDigest.equals(savedDigest)로 쓰기 쉬워요. 배열의 equals는 같은 객체인지만 봐서 늘 false예요.':
                                       '배열을 equals로 비교하는 것은 흔한 실수예요. 기록된 오답이 같은 내용(hello hello)도 바뀌었다고 말해 거절되는 것을 실행으로 확인해요.'},
                               accepts=[([('MessageDigest.isEqual(nowDigest, savedDigest)', 'java.util.Arrays.equals(nowDigest, savedDigest)')],
                                         'Arrays.equals도 두 배열의 바이트를 비교해요. 비밀 값이 아닌 변경 확인에는 같은 결과예요.')],
                               rejects=[([('MessageDigest.isEqual(nowDigest, savedDigest)', 'nowDigest.equals(savedDigest)')],
                                         '배열의 equals는 같은 배열 객체인지 비교해요. 내용이 같아도 바뀌었다고 말해요.')]),
                          step(slug='dedupe-by-content', title='이름이 달라도 내용이 같으면 한 번만 저장하세요',
                               objectives=['내용 지문을 열쇠로 써서 이름과 상관없이 같은 내용을 찾아요.'],
                               start=START_NEW,
                               intro=['입력은 파일 이름과 내용이 번갈아 와요. `a.txt 안녕 b.txt 안녕`은 이름은 다르지만 내용이 같아요.',
                                      '지금은 이름을 열쇠로 써서 둘 다 저장해요. 내용의 지문을 열쇠로 써야 해요.'],
                               know='HashMap 열쇠는 equals·hashCode로 찾아요. `String`은 내용으로 비교하지만 `byte[]`는 객체로 비교해요. 그래서 지문은 16진수 글자(`HexFormat.of().formatHex`)로 바꿔 열쇠로 써요.',
                               todo=[TODO_RUN_BEFORE + ' 저장한 파일 수를 읽으세요.',
                                     '`String key = name;` 줄을 내용의 지문을 16진수 글자로 바꾼 값을 쓰는 코드로 고치세요.',
                                     TODO_RUN_AFTER, TODO_SUBMIT],
                               starter=S4_START, solution=S4_SOLUTION,
                               tests=[('a.txt 안녕 b.txt 안녕 c.txt 잘가', 'a.txt 저장\nb.txt 건너뜀: 같은 내용이 a.txt에 있어요\nc.txt 저장\n저장한 파일 2개'), ('a.txt 안녕 a.txt 잘가', 'a.txt 저장\na.txt 저장\n저장한 파일 2개'),
                                      ('x.md 메모 y.md 메모 z.md 메모', 'x.md 저장\ny.md 건너뜀: 같은 내용이 x.md에 있어요\nz.md 건너뜀: 같은 내용이 x.md에 있어요\n저장한 파일 1개')],
                               success='같은 내용은 처음 파일만 저장하고, 이름이 같아도 내용이 다르면 따로 저장해요.',
                               complexity=dict(prior='SHA-256 지문을 만들고 비교해 봤어요.', new='지문을 해시 표의 열쇠로 쓰기',
                                               changed='열쇠를 이름에서 내용 지문으로', evidence='저장·건너뜀 줄과 저장한 파일 수', lines=1),
                               narration=[
                                   ('say', 'a.txt와 b.txt는 내용이 둘 다 안녕이에요.', 'text:a.txt 안녕 b.txt 안녕은 이름은 다르지만 내용이 같아요.'),
                                   ('run',),
                                   ('say', '세 파일이 모두 저장됐어요. 같은 내용을 두 번 저장했죠.', 'output'),
                                   ('say', '열쇠가 이름이라 이름이 다르면 다른 파일로 봐요.', 'code:String key = name;'),
                                   ('patch', *FIX4, '내용의 지문을 16진수 글자로 바꿔 열쇠로 써요.'),
                                   ('run',),
                                   ('say', 'b.txt 건너뜀이 나오고 저장한 파일은 2개예요.', 'output'),
                                   ('say', '조심하세요. sha256(content)의 byte[]를 그대로 열쇠로 쓰기 쉬워요. 배열은 객체로 비교해서 중복을 못 찾아요.', 'text:byte[]는 객체로 비교해요.'),
                                   ('submit',)],
                               review={'조심하세요. sha256(content)의 byte[]를 그대로 열쇠로 쓰기 쉬워요. 배열은 객체로 비교해서 중복을 못 찾아요.':
                                       '앞 스텝의 배열 equals 문제가 해시 표 열쇠에서 다시 나오는 실수예요. 기록된 오답(byte[] 열쇠)이 중복을 하나도 찾지 못해 거절되는 것을 실행으로 확인해요.'},
                               accepts=[([('String key = HexFormat.of().formatHex(sha256(content));', 'String key = java.util.Base64.getEncoder().encodeToString(sha256(content));')],
                                         'Base64 글자도 지문 바이트를 그대로 담은 문자열이라 같은 열쇠가 돼요.')],
                               rejects=[([('Map<String, String> stored', 'Map<Object, String> stored'),
                                          ('String key = HexFormat.of().formatHex(sha256(content));', 'Object key = sha256(content);')],
                                         'byte[] 열쇠는 배열 객체로 비교해요. 내용이 같아도 다른 열쇠라 하나도 건너뛰지 않아요.')]),
                          step(slug='short-fingerprint-collides', title='짧은 지문이 같은 다른 파일도 저장하세요',
                               objectives=['지문을 짧게 줄이면 서로 다른 내용끼리 겹친다는 반례를 보고, 전체 지문을 열쇠로 써요.'],
                               start=START_NEW,
                               intro=['화면에는 지문의 앞 4글자만 보여 줘요. 누군가 그 짧은 지문을 열쇠로도 쓰게 바꿨어요.',
                                      '입력 `a.txt 메모255 b.txt 메모320`은 내용이 다른데 b.txt를 건너뛰어요.'],
                               know='16진수 4글자는 16비트라 65536가지뿐이에요. 파일이 몇백 개만 돼도 겹칠 수 있어요. SHA-256 전체(256비트)는 서로 다른 두 내용이 같은 지문을 갖는 예가 알려져 있지 않아요.',
                               todo=[TODO_RUN_BEFORE + ' 두 파일의 짧은 지문 줄을 비교하세요.',
                                     '`String key` 줄을 전체 지문 `fingerprint`를 열쇠로 쓰는 코드로 고치세요.',
                                     TODO_RUN_AFTER, TODO_SUBMIT],
                               starter=S5_START, solution=S5_SOLUTION,
                               tests=[('a.txt 메모255 b.txt 메모320', 'a.txt 짧은 지문 dc19\na.txt 저장\nb.txt 짧은 지문 dc19\nb.txt 저장\n저장한 파일 2개'), ('a.txt Aa b.txt BB c.txt Aa', 'a.txt 짧은 지문 81ac\na.txt 저장\nb.txt 짧은 지문 fc68\nb.txt 저장\nc.txt 짧은 지문 81ac\nc.txt 건너뜀: 같은 내용이 a.txt에 있어요\n저장한 파일 2개'),
                                      ('p.txt 메모153 q.txt 메모488 r.txt 메모153', 'p.txt 짧은 지문 a70a\np.txt 저장\nq.txt 짧은 지문 a70a\nq.txt 저장\nr.txt 짧은 지문 a70a\nr.txt 건너뜀: 같은 내용이 p.txt에 있어요\n저장한 파일 2개')],
                               success='짧은 지문이 같아도 내용이 다르면 둘 다 저장하고, 정말 같은 내용만 건너뛰어요.',
                               complexity=dict(prior='지문을 열쇠로 같은 내용을 찾았어요.', new='짧은 해시의 충돌',
                                               changed='열쇠를 짧은 지문에서 전체 지문으로', evidence='두 파일의 짧은 지문 줄과 저장·건너뜀 판정', lines=1),
                               narration=[
                                   ('say', '메모255와 메모320은 서로 다른 내용이에요.', 'text:입력 a.txt 메모255 b.txt 메모320은 내용이 다른데 b.txt를 건너뛰어요.'),
                                   ('run',),
                                   ('say', '두 짧은 지문이 똑같이 dc19예요. 그래서 b.txt를 건너뛰었어요.', 'output'),
                                   ('say', '열쇠가 앞 4글자뿐이라 65536가지 안에서 겹쳤어요.', 'code:String key = fingerprint.substring(0, 4);'),
                                   ('patch', *FIX5, '열쇠를 전체 지문으로 바꿔요. 화면 표시는 그대로 짧게 둬요.'),
                                   ('run',),
                                   ('say', '짧은 지문은 그대로 dc19로 같아요. 그래도 b.txt 저장이 나왔어요.', 'output'),
                                   ('say', '조심하세요. 열쇠를 content.hashCode()로 바꾸기 쉬워요. 그것도 int 하나라 Aa와 BB에서 겹쳐요.', 'text:파일이 몇백 개만 돼도 겹칠 수 있어요.'),
                                   ('submit',)],
                               review={'조심하세요. 열쇠를 content.hashCode()로 바꾸기 쉬워요. 그것도 int 하나라 Aa와 BB에서 겹쳐요.':
                                       '첫 스텝의 Aa·BB 충돌을 다시 쓰는 실수예요. 기록된 오답(hashCode 열쇠)이 두 번째 입력에서 BB를 건너뛰어 거절되는 것을 실행으로 확인해요.'},
                               accepts=[([('            String key = fingerprint;', '            String key = java.util.Base64.getEncoder().encodeToString(sha256(content));')],
                                         '전체 지문을 Base64로 써도 256비트를 모두 담은 열쇠예요.')],
                               rejects=[([('            String key = fingerprint;', '            String key = String.valueOf(content.hashCode());')],
                                         'hashCode는 32비트 요약이라 Aa와 BB가 같은 열쇠가 돼요.')]),
                      ]),
             ]),
        dict(title='변조를 막으려면 키가 필요해요', objectives=['누구나 계산하는 지문으로는 변조를 막지 못한다는 것을 겪고, 비밀 키가 들어간 HMAC 태그로 확인해요.'],
             units=[
                 dict(title='HMAC 태그', objectives=['공격자가 지문을 다시 계산하면 변조를 못 찾는 이유를 설명하고, 키가 있는 태그로 바꿔요.',
                                                  '태그를 글자가 아니라 바이트로, 시간이 내용에 따라 달라지지 않는 방법으로 비교해요.'],
                      premise='보내는 쪽은 내용과 함께 확인 값(태그)을 보내요. 받는 쪽은 받은 내용으로 태그를 다시 계산해 받은 태그와 비교해요.',
                      steps=[
                          step(slug='key-makes-tag', title='공격자가 다시 계산한 태그를 거절하세요',
                               objectives=['키 없는 지문은 공격자도 계산할 수 있다는 것을 확인하고, HmacSHA256으로 키가 들어간 태그를 만들어요.'],
                               start=START_NEW,
                               intro=['첫 입력은 보낸 내용, 둘째 입력은 공격자가 바꿔 넣을 내용이에요(`-`면 바꾸지 않아요).',
                                      '입력 `송금100원 송금900원`에서 공격자가 내용과 태그를 바꿨는데 통과해요.'],
                               know='SHA-256은 누구나 계산할 수 있어요. 그래서 내용을 바꾼 사람이 지문도 다시 만들면 끝이에요. HMAC은 비밀 키와 내용을 함께 넣어 태그를 만들어요. 키가 없으면 맞는 태그를 만들 수 없어요. JDK에서는 `Mac.getInstance("HmacSHA256")`로 만들고 `init`에 키를 넣어요.',
                               todo=[TODO_RUN_BEFORE + ' 바뀐 내용이 통과하는지 확인하세요.',
                                     '`tag` 메서드의 `return` 줄을 `Mac`으로 `key`를 넣어 HmacSHA256 태그를 만드는 세 줄로 고치세요.',
                                     TODO_RUN_AFTER, TODO_SUBMIT],
                               starter=S6_START, solution=S6_SOLUTION,
                               tests=[('송금100원 송금900원', '받은 내용 송금900원\n거절: 태그가 맞지 않아요'), ('송금100원 -', '받은 내용 송금100원\n통과'), ('주문1개 주문9개', '받은 내용 주문9개\n거절: 태그가 맞지 않아요')],
                               success='바꾸지 않은 내용은 통과하고, 공격자가 바꾼 내용은 태그가 맞지 않아 거절돼요.',
                               complexity=dict(prior='SHA-256 지문을 만들고 바이트로 비교했어요.', new='비밀 키가 들어간 HMAC 태그',
                                               changed='태그 계산에 키를 넣음', evidence='받은 내용과 통과·거절 판정', lines=3),
                               narration=[
                                   ('say', '공격자가 송금100원을 송금900원으로 바꾸는 경우예요.', 'text:입력 송금100원 송금900원에서 공격자가 내용과 태그를 바꿨는데 통과해요.'),
                                   ('run',),
                                   ('say', '받은 내용은 송금900원인데 통과가 나왔어요.', 'output'),
                                   ('say', '이 태그는 key를 쓰지 않아요. 공격자도 똑같이 계산할 수 있죠.', 'code:return MessageDigest.getInstance("SHA-256").digest(body.getBytes(StandardCharsets.UTF_8));'),
                                   ('patch', *FIX6, 'Mac에 key를 넣어 HmacSHA256 태그를 만들어요.'),
                                   ('run',),
                                   ('say', '이제 거절: 태그가 맞지 않아요가 나와요.', 'output'),
                                   ('say', '공격자는 자기 키로 계산해서 받는 쪽 태그와 달라요.', 'code:tag(ATTACKER_KEY, attack)'),
                                   ('say', '조심하세요. SHA-512처럼 더 긴 해시로 바꾸면 막힌다고 생각하기 쉬워요. 키가 없으면 공격자도 다시 계산해요.', 'text:SHA-256은 누구나 계산할 수 있어요.'),
                                   ('submit',)],
                               review={'조심하세요. SHA-512처럼 더 긴 해시로 바꾸면 막힌다고 생각하기 쉬워요. 키가 없으면 공격자도 다시 계산해요.':
                                       '해시를 강하게 바꾸면 된다는 것이 흔한 오해예요. 기록된 오답(SHA-512)이 바뀐 내용을 여전히 통과시켜 거절되는 것을 실행으로 확인해요.'},
                               rejects=[([('        Mac mac = Mac.getInstance("HmacSHA256");\n        mac.init(new SecretKeySpec(key, "HmacSHA256"));\n        return mac.doFinal(body.getBytes(StandardCharsets.UTF_8));',
                                           '        return MessageDigest.getInstance("SHA-512").digest(body.getBytes(StandardCharsets.UTF_8));')],
                                         '더 긴 해시도 키가 없어서 공격자가 다시 계산할 수 있어요.')]),
                          step(slug='compare-mac-bytes', title='대문자로 온 태그도 바이트로 비교하세요',
                               objectives=['태그를 16진수 글자가 아니라 바이트로 비교하고, MessageDigest.isEqual이 왜 문자열 equals보다 안전한지 설명해요.'],
                               start=START_NEW,
                               intro=['입력은 내용과 보내는 방식이 번갈아 와요. 방식은 `소문자`, `대문자`, `위조`예요.',
                                      '대문자로 적어 보낸 태그는 같은 바이트인데 거절돼요.'],
                               know='`HexFormat.of().parseHex`는 대소문자를 가리지 않고 16진수 글자를 바이트로 바꿔요. 문자열 `equals`는 처음 다른 글자에서 바로 멈춰요. 그래서 걸린 시간으로 앞 몇 글자가 맞았는지 새어 나갈 수 있어요. `MessageDigest.isEqual`은 내용과 상관없이 끝까지 비교해요.',
                               todo=[TODO_RUN_BEFORE + ' `대문자` 줄의 판정을 읽으세요.',
                                     '`verify`의 `return` 줄을 `expected`와 `parseHex`로 바꾼 받은 태그를 `MessageDigest.isEqual`로 비교하는 코드로 고치세요.',
                                     TODO_RUN_AFTER, TODO_SUBMIT],
                               starter=S7_START, solution=S7_SOLUTION,
                               tests=[('송금100원 소문자 송금100원 대문자 송금100원 위조', '송금100원 소문자 통과\n송금100원 대문자 통과\n송금100원 위조 거절'), ('주문1개 대문자 주문1개 위조', '주문1개 대문자 통과\n주문1개 위조 거절'),
                                      ('메모 소문자 메모 대문자', '메모 소문자 통과\n메모 대문자 통과')],
                               success='소문자·대문자 태그는 통과하고 위조 태그는 거절돼요.',
                               complexity=dict(prior='HMAC 태그를 만들었어요.', new='태그의 바이트 비교와 시간이 일정한 비교',
                                               changed='비교를 문자열 equals에서 MessageDigest.isEqual로', evidence='소문자·대문자·위조 줄의 판정', lines=1),
                               narration=[
                                   ('say', '같은 태그를 소문자, 대문자로 보내고 위조 태그도 보내요.', 'text:방식은 소문자, 대문자, 위조예요.'),
                                   ('run',),
                                   ('say', '소문자는 통과, 대문자는 거절, 위조는 거절이에요.', 'output'),
                                   ('say', '16진수 글자를 문자열로 비교해서 대소문자가 다르면 틀렸다고 봐요.', 'code:return HexFormat.of().formatHex(expected).equals(receivedHex);'),
                                   ('patch', *FIX7, '받은 글자를 parseHex로 바이트로 되돌려 isEqual로 비교해요.'),
                                   ('run',),
                                   ('say', '이제 대문자도 통과예요. 위조는 여전히 거절이에요.', 'output'),
                                   ('say', '조심하세요. toLowerCase를 붙여 문자열 equals를 계속 쓰기 쉬워요. 처음 다른 글자에서 멈추는 문제는 그대로예요.', 'text:문자열 equals는 처음 다른 글자에서 바로 멈춰요.'),
                                   ('submit',)],
                               review={'조심하세요. toLowerCase를 붙여 문자열 equals를 계속 쓰기 쉬워요. 처음 다른 글자에서 멈추는 문제는 그대로예요.':
                                       '대소문자 문제만 보고 toLowerCase로 고치는 것이 흔해요. 이 수정은 출력으로는 통과할 수 있어서, 해설에서 말로 짚어요(채점은 시간 측정을 하지 않아요). 시작 코드의 문자열 equals는 대문자 줄에서 실제로 거절돼요.'},
                               accepts=[([('MessageDigest.isEqual(expected, HexFormat.of().parseHex(receivedHex))', 'MessageDigest.isEqual(HexFormat.of().parseHex(receivedHex), expected)')],
                                         '두 배열의 순서를 바꿔도 길이와 바이트가 모두 같아야 true예요.')],
                               rejects=[([('return MessageDigest.isEqual(expected, HexFormat.of().parseHex(receivedHex));', 'return HexFormat.of().formatHex(expected).equals(receivedHex);')],
                                         '문자열 equals는 대문자로 온 정상 태그를 거절하고, 처음 다른 글자에서 멈춰요.'),
                                        ([('MessageDigest.isEqual(expected, HexFormat.of().parseHex(receivedHex))', 'MessageDigest.isEqual(expected, receivedHex.getBytes(StandardCharsets.UTF_8))')],
                                         '16진수 글자의 바이트(64바이트)는 태그 바이트(32바이트)가 아니라서 정상 태그도 거절해요.')]),
                      ]),
                 dict(title='확인한 파일만 저장하기', objectives=['태그 확인과 지문 열쇠를 올바른 순서로 묶어 업로드를 처리해요.'],
                      premise='업로드마다 파일 이름, 내용, 보낸 쪽이 HMAC 태그를 16진수로 붙여 와요. verify와 fingerprint는 앞 스텝에서 만든 것과 같아요.',
                      steps=[
                          step(slug='verified-upload', title='위조 파일은 거절하고 같은 내용은 한 번만 저장하세요',
                               objectives=['저장 전에 태그를 확인하고, 내용의 전체 지문으로 중복을 가리는 두 단계를 순서대로 묶어요.'],
                               start=START_NEW,
                               intro=['지금은 태그를 확인하지 않고, 이름을 열쇠로 써요. 위조 태그가 붙은 파일도 저장돼요.',
                                      '위조 파일이 먼저 오고 같은 내용의 진짜 파일이 뒤에 와도 진짜 파일은 저장해야 해요.'],
                               todo=[TODO_RUN_BEFORE + ' 위조 태그가 붙은 파일의 줄을 찾으세요.',
                                     '첫 `고칠 곳` 자리에 `verify(content, receivedHex)`가 false면 `이름 거절: 태그가 맞지 않아요`를 출력하고 `continue`하는 줄을 쓰세요.',
                                     '`String key = name;` 줄을 `fingerprint(content)`를 쓰는 코드로 고치세요.',
                                     TODO_RUN_AFTER, TODO_SUBMIT],
                               starter=S8_START, solution=S8_SOLUTION,
                               tests=[(f"a.txt hello {T['hello']} b.txt hello {T['hello'].upper()} c.txt hello {'0' * 64}", 'a.txt 저장\nb.txt 건너뜀: 같은 내용이 a.txt에 있어요\nc.txt 거절: 태그가 맞지 않아요\n저장한 파일 1개'),
                                      (f"x.txt report {'f' * 64} y.txt report {T['report']} z.txt memo {T['memo']}", 'x.txt 거절: 태그가 맞지 않아요\ny.txt 저장\nz.txt 저장\n저장한 파일 2개'),
                                      (f"m.txt memo {T['memo']} m.txt report {T['report']}", 'm.txt 저장\nm.txt 저장\n저장한 파일 2개'),
                                      (f"a.txt 메모255 {T['메모255']} b.txt 메모320 {T['메모320']}", 'a.txt 저장\nb.txt 저장\n저장한 파일 2개')],
                               success='위조 태그는 거절하고, 확인한 파일 중 같은 내용은 처음 파일만 저장해요.',
                               complexity=dict(prior='HMAC 태그 확인과 지문 열쇠를 따로 해 봤어요.', new='확인 → 중복 판별의 순서',
                                               changed='저장 전에 태그 확인, 열쇠를 지문으로', evidence='거절·저장·건너뜀 줄과 저장한 파일 수', lines=2),
                               narration=[
                                   ('say', '태그를 확인하지 않아서 위조 파일도 저장되는 코드예요.', 'text:위조 태그가 붙은 파일도 저장돼요.'),
                                   ('run',),
                                   ('say', 'c.txt의 태그는 0만 64개인 위조인데 저장됐어요.', 'output'),
                                   ('patch', *FIX8A, '저장하기 전에 태그부터 확인해요.'),
                                   ('run',),
                                   ('say', 'c.txt 거절이 나왔어요. 그런데 b.txt도 저장됐어요. 내용은 a.txt와 같죠.', 'output'),
                                   ('patch', *FIX8B, '열쇠를 내용의 전체 지문으로 바꿔요.'),
                                   ('run',),
                                   ('say', 'b.txt 건너뜀이 나오고 저장한 파일은 1개예요.', 'output'),
                                   ('say', '조심하세요. 태그 확인을 저장 뒤에 두기 쉬워요. 그러면 위조 파일이 열쇠를 먼저 차지해 진짜 파일이 건너뛰어져요.', 'text:위조 파일이 먼저 오고 같은 내용의 진짜 파일이 뒤에 와도 진짜 파일은 저장해야 해요.'),
                                   ('submit',)],
                               review={'조심하세요. 태그 확인을 저장 뒤에 두기 쉬워요. 그러면 위조 파일이 열쇠를 먼저 차지해 진짜 파일이 건너뛰어져요.':
                                       '확인과 저장의 순서를 바꾸는 것이 이 조합 문제의 실제 실수예요. 기록된 오답(putIfAbsent 뒤에 확인)이 두 번째 입력의 y.txt를 건너뛰어 거절되는 것을 실행으로 확인해요.'},
                               accepts=[([('            if (!verify(content, receivedHex)) { System.out.println(name + " 거절: 태그가 맞지 않아요"); continue; }',
                                           '            if (!verify(content, receivedHex)) {\n                System.out.println(name + " 거절: 태그가 맞지 않아요");\n                continue;\n            }')],
                                         '같은 확인을 여러 줄 블록으로 써도 같아요.')],
                               rejects=[([('            if (!verify(content, receivedHex)) { System.out.println(name + " 거절: 태그가 맞지 않아요"); continue; }\n', ''),
                                          ('            String first = stored.putIfAbsent(key, name);\n',
                                           '            String first = stored.putIfAbsent(key, name);\n            if (!verify(content, receivedHex)) { System.out.println(name + " 거절: 태그가 맞지 않아요"); continue; }\n')],
                                         '저장한 뒤에 확인하면 위조 파일이 열쇠를 먼저 차지해 진짜 파일을 건너뛰어요.'),
                                        ([('            String key = fingerprint(content);', '            String key = fingerprint(content).substring(0, 4);')],
                                         '짧은 지문을 열쇠로 쓰면 다른 내용끼리 겹칠 수 있어요.')]),
                      ]),
             ]),
    ],
)
LESSON.update(
    openings=['이 수업에서는 같은 값, 같은 내용, 바뀌지 않은 내용을 각각 무엇으로 확인하는지 배워요.',
              'hashCode와 해시 표에서 시작해 SHA-256 지문으로 바뀐 파일과 같은 파일을 찾아요. 마지막엔 비밀 키가 든 HMAC 태그로 변조를 거절해요.'],
    sequence_prerequisites=['java-class-objects'],
    challenge_reason='태그 확인(HMAC·바이트 비교)과 전체 지문 열쇠를 올바른 순서로 묶는 마지막 문제를 위조·중복·충돌 입력의 실제 실행 출력으로 채점해요.')
