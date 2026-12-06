"""K2 비밀번호와 서명: salt → PBKDF2 → 복호화 없는 대조 → AES-GCM 변조 거절 → IV 재사용 → Ed25519 서명 (JDK 25 표준 API만)."""
from common import START_NEW, TODO_RUN_BEFORE, TODO_RUN_AFTER, TODO_SUBMIT, java_lesson
from security_common import SECURITY, step

# ---------------------------------------------------------------- unit 1: 비밀번호 저장
S1_START = """import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.security.SecureRandom;
import java.util.Scanner;

// 회원의 비밀번호를 저장하고, 로그인할 때 대조해요.
class Main {
    static final SecureRandom RANDOM = new SecureRandom();

    // 회원 한 명의 저장 기록이에요. salt와 해시를 함께 둬요.
    record Saved(byte[] salt, byte[] hash) {}

    // salt를 앞에 붙인 비밀번호의 SHA-256 해시예요.
    static byte[] sha256(byte[] salt, String password) throws NoSuchAlgorithmException {
        MessageDigest digest = MessageDigest.getInstance("SHA-256");
        digest.update(salt);
        return digest.digest(password.getBytes(StandardCharsets.UTF_8));
    }

    static Saved save(String password) throws NoSuchAlgorithmException {
        // 고칠 곳: 모든 회원이 같은(빈) salt를 써요.
        byte[] salt = new byte[0];
        return new Saved(salt, sha256(salt, password));
    }

    // 로그인: 저장된 salt로 다시 계산해 저장된 해시와 비교해요.
    static boolean matches(String password, Saved saved) throws NoSuchAlgorithmException {
        return MessageDigest.isEqual(sha256(saved.salt(), password), saved.hash());
    }

    // 공격자가 미리 만들어 둔 표예요. 흔한 비밀번호를 salt 없이 해시해 두고 찾아봐요.
    static String lookup(Saved saved) throws NoSuchAlgorithmException {
        for (String guess : new String[] {"123456", "password", "qwerty", "iloveyou"}) {
            if (MessageDigest.isEqual(sha256(new byte[0], guess), saved.hash())) {
                return guess;
            }
        }
        return "없음";
    }

    public static void main(String[] args) throws NoSuchAlgorithmException {
        Scanner in = new Scanner(System.in);
        String minsu = in.next();
        String jiyoung = in.next();
        Saved a = save(minsu);
        Saved b = save(jiyoung);
        // 저장소가 새었어요. 공격자는 저장값끼리 비교하고, 미리 만든 표에서도 찾아봐요.
        System.out.println("두 저장값이 같나요? " + MessageDigest.isEqual(a.hash(), b.hash()));
        System.out.println("표에서 찾은 민수 비밀번호: " + lookup(a));
        System.out.println("민수 로그인 " + (matches(minsu, a) ? "성공" : "실패"));
        System.out.println("틀린 비밀번호 " + (matches(minsu + "!", a) ? "성공" : "실패"));
    }
}
"""
FIX1 = ("""        // 고칠 곳: 모든 회원이 같은(빈) salt를 써요.
        byte[] salt = new byte[0];""", """        // 회원마다 새 무작위 salt 16바이트를 만들어요. 같은 비밀번호도 저장값이 달라져요.
        byte[] salt = new byte[16];
        RANDOM.nextBytes(salt);""")
S1_SOLUTION = S1_START.replace(*FIX1)

# Stored with PBKDF2WithHmacSHA256, 600000 iterations, 256 bits (Python hashlib.pbkdf2_hmac; the JDK run verifies them).
S2_START = """import java.security.GeneralSecurityException;
import java.security.MessageDigest;
import java.util.HexFormat;
import java.util.Map;
import java.util.Scanner;
import javax.crypto.SecretKeyFactory;
import javax.crypto.spec.PBEKeySpec;

// 새 기준으로 저장한 회원 기록으로 로그인해요.
class Main {
    // 저장 기록: 반복 횟수, salt, 해시
    record Saved(int iterations, byte[] salt, byte[] hash) {}

    static final Map<String, Saved> USERS = Map.of(
            "minsu", new Saved(600_000, HexFormat.of().parseHex("5d1e9c0a7b3f42e8a61c0d9e7f2b4a13"),
                    HexFormat.of().parseHex("77dfc8b5749a7d9613938262797a4ddf1f7f9287819c7929863bbf9db64365d5")),
            "jiyoung", new Saved(600_000, HexFormat.of().parseHex("c3a91f0e5b7d2c64e8f1a0b9d7c3e215"),
                    HexFormat.of().parseHex("fa7814f93bb92fd8a2d8b47b8e4e366623900f0db9b085aefbc38f31012d2558")));

    static byte[] hash(String password, byte[] salt, int iterations) throws GeneralSecurityException {
        // 고칠 곳: 반복 없이 salt를 붙인 SHA-256을 한 번만 계산해요.
        MessageDigest digest = MessageDigest.getInstance("SHA-256");
        digest.update(salt);
        return digest.digest(password.getBytes(java.nio.charset.StandardCharsets.UTF_8));
    }

    public static void main(String[] args) throws GeneralSecurityException {
        Scanner in = new Scanner(System.in);
        System.out.println("저장 기준: PBKDF2WithHmacSHA256, 반복 " + USERS.get("minsu").iterations() + "번");
        while (in.hasNext()) {
            String user = in.next();
            String password = in.next();
            Saved saved = USERS.get(user);
            boolean ok = MessageDigest.isEqual(hash(password, saved.salt(), saved.iterations()), saved.hash());
            System.out.println(user + " 로그인 " + (ok ? "성공" : "실패"));
        }
    }
}
"""
FIX2 = ("""        // 고칠 곳: 반복 없이 salt를 붙인 SHA-256을 한 번만 계산해요.
        MessageDigest digest = MessageDigest.getInstance("SHA-256");
        digest.update(salt);
        return digest.digest(password.getBytes(java.nio.charset.StandardCharsets.UTF_8));""",
        """        // PBKDF2: salt와 비밀번호로 HMAC-SHA256을 iterations번 반복해 256비트를 만들어요.
        PBEKeySpec spec = new PBEKeySpec(password.toCharArray(), salt, iterations, 256);
        return SecretKeyFactory.getInstance("PBKDF2WithHmacSHA256").generateSecret(spec).getEncoded();""")
S2_SOLUTION = S2_START.replace(*FIX2)

S3_START = """import java.nio.charset.StandardCharsets;
import java.security.GeneralSecurityException;
import java.security.MessageDigest;
import java.security.SecureRandom;
import java.util.Arrays;
import java.util.HexFormat;
import java.util.Scanner;
import javax.crypto.Cipher;
import javax.crypto.SecretKeyFactory;
import javax.crypto.spec.GCMParameterSpec;
import javax.crypto.spec.PBEKeySpec;
import javax.crypto.spec.SecretKeySpec;

// 옛 코드는 비밀번호를 암호화해 저장하고, 로그인할 때 복호화해 비교해요.
class Main {
    static final SecureRandom RANDOM = new SecureRandom();
    // 서버 설정 파일에 든 암호화 키예요. 저장소와 함께 새는 일이 흔해요.
    static final SecretKeySpec APP_KEY = new SecretKeySpec(HexFormat.of().parseHex("000102030405060708090a0b0c0d0e0f"), "AES");

    record Saved(byte[] salt, byte[] value) {}

    // 준비 코드: APP_KEY로 암호화해요. 앞 12바이트는 IV예요(다음 스텝에서 다뤄요).
    static byte[] encrypt(byte[] plain) throws GeneralSecurityException {
        byte[] iv = new byte[12];
        RANDOM.nextBytes(iv);
        Cipher cipher = Cipher.getInstance("AES/GCM/NoPadding");
        cipher.init(Cipher.ENCRYPT_MODE, APP_KEY, new GCMParameterSpec(128, iv));
        byte[] body = cipher.doFinal(plain);
        byte[] box = Arrays.copyOf(iv, 12 + body.length);
        System.arraycopy(body, 0, box, 12, body.length);
        return box;
    }

    // 준비 코드: APP_KEY로 복호화해요.
    static byte[] decrypt(byte[] box) throws GeneralSecurityException {
        Cipher cipher = Cipher.getInstance("AES/GCM/NoPadding");
        cipher.init(Cipher.DECRYPT_MODE, APP_KEY, new GCMParameterSpec(128, box, 0, 12));
        return cipher.doFinal(box, 12, box.length - 12);
    }

    // 준비 코드: 앞 스텝의 PBKDF2(반복 600000번)예요.
    static byte[] pbkdf2(String password, byte[] salt) throws GeneralSecurityException {
        PBEKeySpec spec = new PBEKeySpec(password.toCharArray(), salt, 600_000, 256);
        return SecretKeyFactory.getInstance("PBKDF2WithHmacSHA256").generateSecret(spec).getEncoded();
    }

    static byte[] newSalt() {
        byte[] salt = new byte[16];
        RANDOM.nextBytes(salt);
        return salt;
    }

    static Saved save(String password) throws GeneralSecurityException {
        // 고칠 곳: 비밀번호를 키로 암호화해 저장해요.
        return new Saved(new byte[0], encrypt(password.getBytes(StandardCharsets.UTF_8)));
    }

    static boolean matches(String password, Saved saved) throws GeneralSecurityException {
        // 고칠 곳: 저장값을 복호화해 원래 비밀번호와 비교해요.
        return password.equals(new String(decrypt(saved.value()), StandardCharsets.UTF_8));
    }

    // 저장소와 키를 함께 가져간 공격자가 저장값을 되돌려 봐요.
    static String recover(Saved saved) {
        try {
            return new String(decrypt(saved.value()), StandardCharsets.UTF_8);
        } catch (GeneralSecurityException e) {
            return "되돌릴 수 없음";
        }
    }

    public static void main(String[] args) throws GeneralSecurityException {
        Scanner in = new Scanner(System.in);
        String password = in.next();
        Saved saved = save(password);
        System.out.println("로그인 " + (matches(password, saved) ? "성공" : "실패"));
        System.out.println("틀린 비밀번호 " + (matches(password + "!", saved) ? "성공" : "실패"));
        System.out.println("키로 되돌린 비밀번호: " + recover(saved));
    }
}
"""
FIX3A = ("""        // 고칠 곳: 비밀번호를 키로 암호화해 저장해요.
        return new Saved(new byte[0], encrypt(password.getBytes(StandardCharsets.UTF_8)));""",
         """        // 되돌릴 수 없는 PBKDF2 해시를 회원마다 다른 salt와 함께 저장해요.
        byte[] salt = newSalt();
        return new Saved(salt, pbkdf2(password, salt));""")
FIX3B = ("""        // 고칠 곳: 저장값을 복호화해 원래 비밀번호와 비교해요.
        return password.equals(new String(decrypt(saved.value()), StandardCharsets.UTF_8));""",
         """        // 저장한 salt로 다시 계산해 저장한 해시와 비교해요. 복호화하지 않아요.
        return MessageDigest.isEqual(pbkdf2(password, saved.salt()), saved.value());""")
S3_SOLUTION = S3_START.replace(*FIX3A).replace(*FIX3B)

# ---------------------------------------------------------------- unit 2: 인증 암호화
AES_KEY = 'static final SecretKeySpec KEY = new SecretKeySpec(HexFormat.of().parseHex("00112233445566778899aabbccddeeff"), "AES");'
S4_START = """import java.nio.charset.StandardCharsets;
import java.security.GeneralSecurityException;
import java.security.SecureRandom;
import java.security.spec.AlgorithmParameterSpec;
import java.util.HexFormat;
import java.util.Scanner;
import javax.crypto.AEADBadTagException;
import javax.crypto.Cipher;
import javax.crypto.spec.GCMParameterSpec;
import javax.crypto.spec.IvParameterSpec;
import javax.crypto.spec.SecretKeySpec;

// 송금 메시지를 암호화해 보내요. 가는 길에 누군가 암호문의 바이트를 바꿀 수 있어요.
class Main {
    static final SecureRandom RANDOM = new SecureRandom();
    """ + AES_KEY + """
    // 고칠 곳: 인증 태그가 없는 방식과 그 IV 길이예요.
    static final String MODE = "AES/CTR/NoPadding";
    static final int IV_BYTES = 16;

    static AlgorithmParameterSpec spec(byte[] iv) {
        // 고칠 곳: CTR이 쓰는 매개변수예요.
        return new IvParameterSpec(iv);
    }

    static byte[] seal(byte[] iv, String message) throws GeneralSecurityException {
        Cipher cipher = Cipher.getInstance(MODE);
        cipher.init(Cipher.ENCRYPT_MODE, KEY, spec(iv));
        return cipher.doFinal(message.getBytes(StandardCharsets.UTF_8));
    }

    static String open(byte[] iv, byte[] box) throws GeneralSecurityException {
        Cipher cipher = Cipher.getInstance(MODE);
        cipher.init(Cipher.DECRYPT_MODE, KEY, spec(iv));
        return new String(cipher.doFinal(box), StandardCharsets.UTF_8);
    }

    public static void main(String[] args) throws GeneralSecurityException {
        Scanner in = new Scanner(System.in);
        String amount = in.next();
        String attack = in.next();
        String message = "보낼 금액 " + amount + "원";
        byte[] iv = new byte[IV_BYTES];
        RANDOM.nextBytes(iv);
        byte[] box = seal(iv, message);
        System.out.println("암호문 " + box.length + "바이트, 메시지 " + message.getBytes(StandardCharsets.UTF_8).length + "바이트");
        if (attack.equals("바꿈")) {
            // 공격자는 키를 몰라요. 메시지 형식만 알고 금액 첫 자리의 암호문 바이트를 바꿔 9로 만들어요.
            int at = message.substring(0, message.indexOf(amount)).getBytes(StandardCharsets.UTF_8).length;
            box[at] ^= (byte) (amount.charAt(0) ^ '9');
        }
        try {
            System.out.println("받은 메시지: " + open(iv, box));
        } catch (AEADBadTagException e) {
            System.out.println("거절: 인증 태그가 맞지 않아요");
        }
    }
}
"""
FIX4A = ("""    // 고칠 곳: 인증 태그가 없는 방식과 그 IV 길이예요.
    static final String MODE = "AES/CTR/NoPadding";
    static final int IV_BYTES = 16;""", """    // AES-GCM은 암호화하며 16바이트 인증 태그를 붙이고, 복호화할 때 태그부터 확인해요. IV는 12바이트를 써요.
    static final String MODE = "AES/GCM/NoPadding";
    static final int IV_BYTES = 12;""")
FIX4B = ("""        // 고칠 곳: CTR이 쓰는 매개변수예요.
        return new IvParameterSpec(iv);""", """        // GCM은 IV와 함께 태그 길이(128비트)를 정해요.
        return new GCMParameterSpec(128, iv);""")
S4_SOLUTION = S4_START.replace(*FIX4A).replace(*FIX4B)

S5_START = """import java.nio.charset.StandardCharsets;
import java.security.GeneralSecurityException;
import java.security.SecureRandom;
import java.util.Arrays;
import java.util.HexFormat;
import java.util.Scanner;
import javax.crypto.Cipher;
import javax.crypto.spec.GCMParameterSpec;
import javax.crypto.spec.SecretKeySpec;

// 같은 키로 송금 메시지를 여러 번 보내요. 엿보는 사람은 암호문만 볼 수 있어요.
class Main {
    static final SecureRandom RANDOM = new SecureRandom();
    """ + AES_KEY + """
    static final int IV_BYTES = 12;

    // 상자: 앞 12바이트는 IV, 뒤는 암호문과 태그예요. IV는 비밀이 아니라 함께 보내요.
    static byte[] seal(String message) throws GeneralSecurityException {
        // 고칠 곳: 모든 메시지가 0으로 채운 같은 IV를 써요.
        byte[] iv = new byte[IV_BYTES];
        Cipher cipher = Cipher.getInstance("AES/GCM/NoPadding");
        cipher.init(Cipher.ENCRYPT_MODE, KEY, new GCMParameterSpec(128, iv));
        byte[] body = cipher.doFinal(message.getBytes(StandardCharsets.UTF_8));
        byte[] box = Arrays.copyOf(iv, IV_BYTES + body.length);
        System.arraycopy(body, 0, box, IV_BYTES, body.length);
        return box;
    }

    static String open(byte[] box) throws GeneralSecurityException {
        Cipher cipher = Cipher.getInstance("AES/GCM/NoPadding");
        cipher.init(Cipher.DECRYPT_MODE, KEY, new GCMParameterSpec(128, box, 0, IV_BYTES));
        return new String(cipher.doFinal(box, IV_BYTES, box.length - IV_BYTES), StandardCharsets.UTF_8);
    }

    // 엿보는 사람: 두 암호문을 XOR해서 두 평문의 XOR과 같은지 봐요. 같으면 평문 관계가 새어요.
    static boolean xorLeaks(byte[] a, byte[] b, String first, String second) {
        byte[] p = first.getBytes(StandardCharsets.UTF_8);
        byte[] q = second.getBytes(StandardCharsets.UTF_8);
        for (int i = 0; i < Math.min(p.length, q.length); i++) {
            if ((a[IV_BYTES + i] ^ b[IV_BYTES + i]) != (p[i] ^ q[i])) {
                return false;
            }
        }
        return true;
    }

    public static void main(String[] args) throws GeneralSecurityException {
        Scanner in = new Scanner(System.in);
        String first = "보낼 금액 " + in.next() + "원";
        String second = "보낼 금액 " + in.next() + "원";
        byte[] a = seal(first);
        byte[] b = seal(second);
        System.out.println("두 상자가 같나요? " + Arrays.equals(a, b));
        System.out.println("암호문 XOR이 평문 XOR과 같나요? " + xorLeaks(a, b, first, second));
        System.out.println("첫 메시지 열기: " + open(a));
        System.out.println("둘째 메시지 열기: " + open(b));
    }
}
"""
FIX5 = ("""        // 고칠 곳: 모든 메시지가 0으로 채운 같은 IV를 써요.
        byte[] iv = new byte[IV_BYTES];""", """        // 메시지마다 새 무작위 IV를 만들어요. 같은 키로 같은 IV를 두 번 쓰지 않아요.
        byte[] iv = new byte[IV_BYTES];
        RANDOM.nextBytes(iv);""")
S5_SOLUTION = S5_START.replace(*FIX5)

# ---------------------------------------------------------------- unit 3: 공개키 서명
S6_START = """import java.nio.charset.StandardCharsets;
import java.security.GeneralSecurityException;
import java.security.KeyPair;
import java.security.KeyPairGenerator;
import java.security.MessageDigest;
import java.security.PrivateKey;
import java.security.PublicKey;
import java.security.Signature;
import java.util.Scanner;
import javax.crypto.Mac;
import javax.crypto.spec.SecretKeySpec;

// 앱이 업데이트 파일을 받아, 진짜 배포자가 만든 것인지 확인하고 설치해요.
class Main {
    // 모든 앱에 똑같이 넣어 배포한 HMAC 키예요. 앱 하나만 뜯어 봐도 꺼낼 수 있어요.
    static final byte[] APP_KEY = "mq3-app-update-key-0123456789abc".getBytes(StandardCharsets.UTF_8);
    // 배포자의 키 쌍이에요. 개인 키는 배포자만 갖고, 공개 키는 앱마다 미리 넣어 둬요.
    static final KeyPair PUBLISHER = newKeyPair();
    static final PublicKey PUBLISHER_KEY = PUBLISHER.getPublic();

    // 업데이트 꾸러미: 내용, HMAC 태그, 서명, 꾸러미에 같이 실려 온 공개 키
    record Update(String body, byte[] tag, byte[] signature, PublicKey attachedKey) {}

    static KeyPair newKeyPair() {
        try {
            return KeyPairGenerator.getInstance("Ed25519").generateKeyPair();
        } catch (GeneralSecurityException e) {
            throw new IllegalStateException(e);
        }
    }

    static byte[] hmac(byte[] key, String body) throws GeneralSecurityException {
        Mac mac = Mac.getInstance("HmacSHA256");
        mac.init(new SecretKeySpec(key, "HmacSHA256"));
        return mac.doFinal(body.getBytes(StandardCharsets.UTF_8));
    }

    // 개인 키로 서명해요.
    static byte[] sign(PrivateKey key, String body) throws GeneralSecurityException {
        Signature signer = Signature.getInstance("Ed25519");
        signer.initSign(key);
        signer.update(body.getBytes(StandardCharsets.UTF_8));
        return signer.sign();
    }

    // 공개 키로 서명을 확인해요. sign과 짝이에요.
    static boolean verify(PublicKey key, String body, byte[] signature) throws GeneralSecurityException {
        Signature verifier = Signature.getInstance("Ed25519");
        verifier.initVerify(key);
        verifier.update(body.getBytes(StandardCharsets.UTF_8));
        return verifier.verify(signature);
    }

    // 배포자가 만든 업데이트예요.
    static Update publish(String body) throws GeneralSecurityException {
        return new Update(body, hmac(APP_KEY, body), sign(PUBLISHER.getPrivate(), body), PUBLISHER_KEY);
    }

    // 공격자: 뜯어낸 APP_KEY와 자기 키 쌍으로 가짜 업데이트를 만들어요.
    static Update forge(String body) throws GeneralSecurityException {
        KeyPair mine = newKeyPair();
        return new Update(body, hmac(APP_KEY, body), sign(mine.getPrivate(), body), mine.getPublic());
    }

    // 앱: 이 업데이트를 설치해도 되는지 확인해요.
    static boolean trusted(Update update) throws GeneralSecurityException {
        // 고칠 곳: 모든 앱이 가진 HMAC 키로만 확인해요.
        return MessageDigest.isEqual(hmac(APP_KEY, update.body()), update.tag());
    }

    public static void main(String[] args) throws GeneralSecurityException {
        Scanner in = new Scanner(System.in);
        while (in.hasNext()) {
            String kind = in.next();
            Update update = switch (kind) {
                case "정상" -> publish("v2-fix");
                // 가는 길에 내용만 바꾸고 태그와 서명은 그대로 둬요.
                case "변조" -> {
                    Update real = publish("v2-fix");
                    yield new Update("v2-evil", real.tag(), real.signature(), real.attachedKey());
                }
                default -> forge("v2-evil");
            };
            System.out.println(kind + " " + update.body() + " " + (trusted(update) ? "설치" : "거절"));
        }
    }
}
"""
FIX6 = ("""        // 고칠 곳: 모든 앱이 가진 HMAC 키로만 확인해요.
        return MessageDigest.isEqual(hmac(APP_KEY, update.body()), update.tag());""",
        """        // 앱에 미리 넣어 둔 배포자의 공개 키로 서명을 확인해요. 서명은 개인 키를 가진 배포자만 만들 수 있어요.
        return verify(PUBLISHER_KEY, update.body(), update.signature());""")
S6_SOLUTION = S6_START.replace(*FIX6)


LESSON = java_lesson(
    key='password-and-signatures', folder='password_and_signatures', pilot='증', revision=1, **SECURITY,
    title='비밀번호와 서명 · 되돌릴 수 없게 저장하고 위조를 막아요',
    audience='해시 수업에서 SHA-256 지문과 HMAC 태그를 다뤄 본 자바 학습자',
    prerequisites=['MessageDigest로 SHA-256 지문을 만들고 MessageDigest.isEqual로 비교할 수 있어요(해시 수업).',
                   '비밀 키가 들어간 HMAC 태그가 왜 변조를 막는지 설명할 수 있어요(해시 수업).'],
    objectives=['비밀번호는 회원마다 다른 salt와 반복(PBKDF2)으로 되돌릴 수 없게 저장하고, 복호화가 아니라 다시 계산해 대조해요.',
                '암호화만으로는 변조를 막지 못한다는 것을 겪고, AES-GCM의 인증 태그와 메시지마다 새 IV로 변조와 반복을 막아요.',
                '모두가 가진 키로는 위조를 막지 못한다는 것을 겪고, 배포자의 공개 키로 서명을 확인해요.'],
    scope=['SecureRandom salt, SecretKeyFactory PBKDF2WithHmacSHA256(반복 600000번), 해시 저장과 복호화 저장의 차이, '
           'AES/CTR과 AES/GCM의 변조 차이, GCM IV 재사용, Ed25519 서명과 고정한 공개 키'],
    out_of_scope=['bcrypt·scrypt·Argon2(JDK 표준에 없어요)', '키 저장소·키 교체·TLS 인증서', 'Spring Security 설정(후속 Spring Security 수업)',
                  '암호 알고리즘의 내부 구현'],
    sources=[
        ('https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html',
         '비밀번호는 암호화가 아니라 느린 해시로 저장해요. 회원마다 고유한 salt를 써요. PBKDF2-HMAC-SHA256은 반복 600000번 이상을 권해요.',
         'OWASP 권고예요. 같은 비밀번호의 저장값 비교와 기록 대조를 JDK 25 실행으로 확인해요.'),
        ('https://docs.oracle.com/en/java/javase/25/docs/specs/security/standard-names.html',
         'PBKDF2WithHmacSHA256, AES/GCM/NoPadding, AES/CTR/NoPadding, Ed25519는 JDK 표준 이름이에요.',
         '공식 표준 이름 목록이에요. 직접 구현하지 않고 SecretKeyFactory·Cipher·Signature로만 써요.'),
        ('https://docs.oracle.com/en/java/javase/25/docs/api/java.base/javax/crypto/AEADBadTagException.html',
         'AEAD 모드(GCM)로 복호화할 때 받은 인증 태그가 계산한 태그와 다르면 이 예외가 나요.',
         '공식 API예요. 바꾼 암호문에서 실제로 이 예외가 나는 것을 JDK 25 실행으로 확인해요.'),
        ('https://csrc.nist.gov/pubs/sp/800/38/d/final',
         'GCM은 같은 키로 IV를 다시 쓰지 않아야 기밀성과 인증이 지켜져요. IV는 96비트(12바이트)를 권해요.',
         'NIST SP 800-38D예요. 같은 IV에서 두 암호문의 XOR이 두 평문의 XOR과 같아지는 것을 실행으로 확인해요.'),
        ('https://www.rfc-editor.org/rfc/rfc8032',
         'Ed25519 서명은 개인 키로 만들고 공개 키로 확인해요.',
         'RFC 8032 정의예요. 다른 키로 만든 서명이 배포자의 공개 키로 거절되는 것을 JDK 25 실행으로 확인해요.'),
    ],
    description='회원 비밀번호 저장, 송금 메시지 암호화, 앱 업데이트 배포를 차례로 고쳐요. 되돌릴 수 없게 저장하기, 변조 거절, 위조 거절을 각각 실행 결과로 확인해요.',
    brief=('salt·PBKDF2 비밀번호 저장, AES-GCM 인증 암호화, Ed25519 공개키 서명을 다뤄요.',
           '앱 업데이트를 배포자의 공개 키로 확인해 위조 업데이트를 거절해요.',
           ['비밀번호는 salt와 반복으로 해시해 저장해요.', '암호화와 변조 확인을 함께 해요.', '서명은 공개 키로 확인해요.'],
           '실제 JDK 25의 SecretKeyFactory·Cipher·Signature로 실행해요. 무작위 salt·IV는 값이 아니라 서로 다름과 대조 결과로 판정해요.',
           '비밀번호를 암호화해 두면 안전할까요?'),
    representative=dict(slug='signature-with-public-key', expected_action='모든 앱이 가진 HMAC 키 대신, 앱에 미리 넣어 둔 배포자의 공개 키로 서명을 확인해요.',
                        acceptance='정상 업데이트는 설치하고, 내용을 바꾼 것과 뜯어낸 키·다른 키 쌍으로 만든 위조는 거절해야 해요.',
                        reset='준비 코드와 입력으로 돌아가요.', narration='위조 업데이트가 설치되는 것을 보고 서명 확인으로 바꿔 다시 실행해요.'),
    chapters=[
        dict(title='비밀번호는 되돌릴 수 없게 저장해요', objectives=['비밀번호 저장값이 새었을 때 무엇이 드러나는지 실행으로 보고, salt·반복·다시 계산하는 대조로 막아요.'],
             units=[
                 dict(title='salt와 PBKDF2', objectives=['같은 비밀번호가 같은 저장값이 되는 문제를 salt로 막아요.',
                                                       'SecretKeyFactory의 PBKDF2로 반복 횟수가 든 기록을 대조해요.',
                                                       '비밀번호를 암호화해 저장하면 키와 함께 새었을 때 모두 드러난다는 것을 확인해요.'],
                      premise='회원 저장소가 언젠가 샌다고 가정해요. 공격자는 저장값을 서로 비교하고, 흔한 비밀번호 표를 대조하고, 같이 샌 키도 써 봐요.',
                      steps=[
                          step(slug='salt-per-user', title='같은 비밀번호도 저장값이 다르게 하세요',
                               objectives=['salt 없는 해시는 같은 비밀번호를 같은 값으로 만든다는 것을 확인하고, 회원마다 무작위 salt를 써요.'],
                               start=START_NEW,
                               intro=['입력은 민수와 지영의 비밀번호예요. `123456 123456`처럼 둘이 같은 비밀번호를 쓰면 저장값도 같아요.',
                                      '공격자가 미리 만든 표에서도 민수의 비밀번호가 바로 나와요.'],
                               know='salt는 회원마다 새로 만드는 무작위 바이트예요. 비밀번호 앞에 붙여 해시하고, 해시와 함께 저장해요. salt는 비밀이 아니에요. 대조할 때 같은 salt로 다시 계산해요. 무작위 바이트는 `SecureRandom`으로 만들어요.',
                               todo=[TODO_RUN_BEFORE + ' `두 저장값이 같나요?`와 `표에서 찾은` 줄을 읽으세요.',
                                     '`byte[] salt = new byte[0];` 줄을 16바이트 배열을 만들고 `RANDOM.nextBytes(salt);`로 채우는 두 줄로 고치세요.',
                                     TODO_RUN_AFTER, TODO_SUBMIT],
                               starter=S1_START, solution=S1_SOLUTION,
                               tests=[('123456 123456', '두 저장값이 같나요? false\n표에서 찾은 민수 비밀번호: 없음\n민수 로그인 성공\n틀린 비밀번호 실패'), ('qwerty qwerty', '두 저장값이 같나요? false\n표에서 찾은 민수 비밀번호: 없음\n민수 로그인 성공\n틀린 비밀번호 실패'), ('s3cret-77 s3cret-77', '두 저장값이 같나요? false\n표에서 찾은 민수 비밀번호: 없음\n민수 로그인 성공\n틀린 비밀번호 실패'), ('123456 qwerty', '두 저장값이 같나요? false\n표에서 찾은 민수 비밀번호: 없음\n민수 로그인 성공\n틀린 비밀번호 실패')],
                               success='같은 비밀번호도 저장값이 다르고, 표에서 찾지 못하고, 로그인 대조는 성공해요.',
                               complexity=dict(prior='SHA-256 지문을 만들고 바이트로 비교했어요.', new='회원마다 다른 무작위 salt',
                                               changed='salt를 빈 배열에서 무작위 16바이트로', evidence='저장값 비교·표 조회·로그인 줄', lines=2),
                               narration=[
                                   ('say', '민수와 지영이 같은 비밀번호 123456을 쓰는 경우예요.', 'text:123456 123456처럼 둘이 같은 비밀번호를 쓰면 저장값도 같아요.'),
                                   ('run',),
                                   ('say', '두 저장값이 같나요? true예요. 표에서도 123456이 바로 나왔어요.', 'output'),
                                   ('say', '모든 회원이 같은 빈 salt를 써서 그래요.', 'code:byte[] salt = new byte[0];'),
                                   ('patch', *FIX1, '회원마다 SecureRandom으로 16바이트 salt를 만들어요.'),
                                   ('run',),
                                   ('say', '이제 false, 표에서 찾은 비밀번호는 없음이에요. 로그인은 성공이에요.', 'output'),
                                   ('say', 'salt가 저장 기록에 있어서 대조할 때 같은 salt로 다시 계산해요.', 'code:sha256(saved.salt(), password)'),
                                   ('say', '조심하세요. salt를 코드에 상수 하나로 박아 두기 쉬워요. 그러면 같은 비밀번호는 여전히 같은 저장값이에요.', 'text:salt는 회원마다 새로 만드는 무작위 바이트예요.'),
                                   ('submit',)],
                               review={'조심하세요. salt를 코드에 상수 하나로 박아 두기 쉬워요. 그러면 같은 비밀번호는 여전히 같은 저장값이에요.':
                                       '고정 salt는 실제로 흔한 실수예요. 기록된 오답(고정 salt)이 두 저장값이 같나요? true를 출력해 거절되는 것을 실행으로 확인해요.'},
                               accepts=[([('        RANDOM.nextBytes(salt);', '        new SecureRandom().nextBytes(salt);')],
                                         '새 SecureRandom을 만들어 채워도 회원마다 다른 무작위 salt예요.')],
                               rejects=[([('        byte[] salt = new byte[16];\n        RANDOM.nextBytes(salt);', '        byte[] salt = "mq3-salt".getBytes(StandardCharsets.UTF_8);')],
                                         '고정 salt는 모든 회원이 같아서 같은 비밀번호가 같은 저장값이 돼요.')]),
                          step(slug='pbkdf2-iterations', title='반복 횟수가 든 PBKDF2 기록으로 로그인하세요',
                               objectives=['SecretKeyFactory의 PBKDF2WithHmacSHA256으로 salt·반복 횟수가 든 저장 기록을 대조해요.'],
                               start=START_NEW,
                               intro=['저장 기준을 PBKDF2WithHmacSHA256, 반복 600000번으로 바꿨어요. 회원 기록은 이미 새 기준으로 저장돼 있어요.',
                                      '그런데 로그인 코드는 아직 SHA-256을 한 번만 계산해서, 맞는 비밀번호도 실패해요. 입력은 회원 이름과 비밀번호가 번갈아 와요.'],
                               know='SHA-256은 아주 빨라요. 저장소를 가져간 공격자도 빠르게 비밀번호를 하나씩 대입해요. PBKDF2는 HMAC을 정해진 횟수만큼 반복해서 대입 한 번의 비용을 키워요. 반복 횟수와 salt는 기록에 함께 저장해요. JDK에서는 `new PBEKeySpec(비밀번호 char[], salt, 반복, 비트 수)`를 `SecretKeyFactory.getInstance("PBKDF2WithHmacSHA256")`에 넣어요.',
                               todo=[TODO_RUN_BEFORE + ' 맞는 비밀번호의 로그인 줄을 읽으세요.',
                                     '`hash` 메서드의 SHA-256 세 줄을 `PBEKeySpec`(256비트)과 `SecretKeyFactory`로 PBKDF2 해시를 만드는 두 줄로 고치세요.',
                                     TODO_RUN_AFTER, TODO_SUBMIT],
                               starter=S2_START, solution=S2_SOLUTION,
                               tests=[('minsu sunflower7 jiyoung blue-whale', '저장 기준: PBKDF2WithHmacSHA256, 반복 600000번\nminsu 로그인 성공\njiyoung 로그인 성공'), ('minsu sunflower8', '저장 기준: PBKDF2WithHmacSHA256, 반복 600000번\nminsu 로그인 실패'), ('jiyoung blue-whale minsu Sunflower7', '저장 기준: PBKDF2WithHmacSHA256, 반복 600000번\njiyoung 로그인 성공\nminsu 로그인 실패')],
                               success='맞는 비밀번호는 성공하고, 한 글자라도 다르면 실패해요.',
                               complexity=dict(prior='salt와 함께 해시를 저장하고 대조했어요.', new='반복으로 느리게 만든 해시(PBKDF2)',
                                               changed='해시 계산을 SHA-256 한 번에서 PBKDF2 반복으로', evidence='로그인 성공·실패 줄', lines=2),
                               narration=[
                                   ('say', '기록은 PBKDF2로 저장됐는데 로그인 코드는 SHA-256을 한 번만 계산해요.', 'text:그런데 로그인 코드는 아직 SHA-256을 한 번만 계산해서, 맞는 비밀번호도 실패해요.'),
                                   ('run',),
                                   ('say', '반복 600000번 기준이 보이고, 맞는 비밀번호인데 둘 다 실패예요.', 'output'),
                                   ('say', '이 메서드는 iterations를 받기만 하고 쓰지 않아요.', 'code:MessageDigest digest = MessageDigest.getInstance("SHA-256");'),
                                   ('patch', *FIX2, 'PBEKeySpec에 salt와 반복 횟수를 넣어 PBKDF2로 계산해요.'),
                                   ('run',),
                                   ('say', '이제 민수와 지영 모두 로그인 성공이에요.', 'output'),
                                   ('say', '실행이 눈에 띄게 느려졌죠? 대입 한 번마다 이 비용을 치르게 하려는 거예요.', 'text:PBKDF2는 HMAC을 정해진 횟수만큼 반복해서 대입 한 번의 비용을 키워요.'),
                                   ('say', '조심하세요. 반복 횟수를 1처럼 작게 넣기 쉬워요. 기록과 횟수가 다르면 맞는 비밀번호도 실패해요.', 'code:iterations, 256'),
                                   ('submit',)],
                               review={'조심하세요. 반복 횟수를 1처럼 작게 넣기 쉬워요. 기록과 횟수가 다르면 맞는 비밀번호도 실패해요.':
                                       '빠르게 하려고 반복을 줄이거나 기록의 횟수 대신 상수를 쓰는 실수예요. 기록된 오답(반복 1번)이 맞는 비밀번호를 실패로 출력해 거절되는 것을 실행으로 확인해요.',
                                       '실행이 눈에 띄게 느려졌죠? 대입 한 번마다 이 비용을 치르게 하려는 거예요.':
                                       '걸린 시간은 출력하지 않아요. 600000번 반복은 SHA-256 한 번보다 실제로 오래 걸리지만 정확한 시간은 컴퓨터마다 달라 숫자로 말하지 않아요.'},
                               accepts=[([('iterations, 256)', 'iterations, 32 * 8)')], '32바이트를 32 * 8비트로 써도 같은 256비트예요.')],
                               rejects=[([('salt, iterations, 256)', 'salt, 1, 256)')], '반복 1번은 기록의 600000번과 달라 맞는 비밀번호도 실패해요.'),
                                        ([('"PBKDF2WithHmacSHA256"', '"PBKDF2WithHmacSHA1"')], '기록과 다른 HMAC으로 계산하면 같은 비밀번호도 다른 값이 나와요.')]),
                          step(slug='verify-without-decrypt', title='복호화하지 말고 다시 계산해 대조하세요',
                               objectives=['비밀번호를 암호화해 저장하면 키와 함께 새었을 때 모두 드러난다는 것을 확인하고, 해시를 저장해 다시 계산으로 대조해요.'],
                               start=START_NEW,
                               intro=['옛 코드는 비밀번호를 서버 키로 암호화해 저장하고, 로그인할 때 복호화해 비교해요.',
                                      '저장소와 함께 키도 샌 상황이에요. 입력 `sunflower7`로 실행하면 키로 되돌린 비밀번호가 그대로 나와요.'],
                               know='암호화는 키가 있으면 되돌릴 수 있게 만든 거예요. 비밀번호 대조에는 원래 비밀번호가 필요 없어요. 같은 salt로 다시 계산한 해시가 저장한 해시와 같은지만 보면 돼요. 준비 코드의 `newSalt`와 `pbkdf2`를 쓰세요.',
                               todo=[TODO_RUN_BEFORE + ' `키로 되돌린 비밀번호` 줄을 읽으세요.',
                                     '`save`의 `return` 줄을 `newSalt()`로 salt를 만들고 `pbkdf2(password, salt)`를 저장하는 두 줄로 고치세요.',
                                     '`matches`의 `return` 줄을 저장한 salt로 `pbkdf2`를 다시 계산해 `MessageDigest.isEqual`로 비교하는 코드로 고치세요.',
                                     TODO_RUN_AFTER, TODO_SUBMIT],
                               starter=S3_START, solution=S3_SOLUTION,
                               tests=[('sunflower7', '로그인 성공\n틀린 비밀번호 실패\n키로 되돌린 비밀번호: 되돌릴 수 없음'), ('blue-whale', '로그인 성공\n틀린 비밀번호 실패\n키로 되돌린 비밀번호: 되돌릴 수 없음'), ('1234', '로그인 성공\n틀린 비밀번호 실패\n키로 되돌린 비밀번호: 되돌릴 수 없음')],
                               success='로그인은 성공, 틀린 비밀번호는 실패, 키로는 되돌릴 수 없어요.',
                               complexity=dict(prior='salt와 PBKDF2로 해시를 만들었어요.', new='복호화가 아닌 재계산 대조',
                                               changed='저장을 암호화에서 해시로, 대조를 복호화에서 재계산으로', evidence='로그인·틀린 비밀번호·키로 되돌린 비밀번호 줄', lines=3),
                               narration=[
                                   ('say', '저장소와 키가 함께 샌 상황이에요.', 'text:저장소와 함께 키도 샌 상황이에요.'),
                                   ('run',),
                                   ('say', '로그인은 성공인데, 키로 되돌린 비밀번호가 sunflower7 그대로 나왔어요.', 'output'),
                                   ('say', '키만 있으면 되돌릴 수 있게 저장했기 때문이에요.', 'code:encrypt(password.getBytes(StandardCharsets.UTF_8))'),
                                   ('patch', *FIX3A, '회원마다 salt를 만들고 PBKDF2 해시를 저장해요.'),
                                   ('patch', *FIX3B, '대조는 저장한 salt로 다시 계산해서 비교해요.'),
                                   ('run',),
                                   ('say', '로그인 성공, 틀린 비밀번호 실패, 키로 되돌린 비밀번호는 되돌릴 수 없음이에요.', 'output'),
                                   ('say', '조심하세요. 대조할 때 newSalt()로 salt를 새로 만들기 쉬워요. 그러면 맞는 비밀번호도 실패해요.', 'code:pbkdf2(password, saved.salt())'),
                                   ('submit',)],
                               review={'조심하세요. 대조할 때 newSalt()로 salt를 새로 만들기 쉬워요. 그러면 맞는 비밀번호도 실패해요.':
                                       '저장과 대조를 같은 모양으로 쓰다 salt까지 새로 만드는 실수예요. 기록된 오답(newSalt로 대조)이 로그인 실패를 출력해 거절되는 것을 실행으로 확인해요.'},
                               accepts=[([('MessageDigest.isEqual(pbkdf2(password, saved.salt()), saved.value())', 'MessageDigest.isEqual(saved.value(), pbkdf2(password, saved.salt()))')],
                                         '두 배열의 순서를 바꿔도 같은 비교예요.')],
                               rejects=[([('pbkdf2(password, saved.salt())', 'pbkdf2(password, newSalt())')], '대조할 때 salt를 새로 만들면 다른 값이 나와 맞는 비밀번호도 실패해요.'),
                                        ([('        return MessageDigest.isEqual(pbkdf2(password, saved.salt()), saved.value());',
                                           '        return password.equals(new String(decrypt(saved.value()), StandardCharsets.UTF_8));')],
                                         '해시는 복호화할 수 없어요. 복호화로 대조하면 맞는 비밀번호에서도 예외가 나요.')]),
                      ]),
             ]),
        dict(title='암호화와 변조 확인은 함께 해요', objectives=['암호화가 내용을 숨겨도 변조는 막지 못한다는 것을 겪고, 인증 암호화(AES-GCM)를 올바르게 써요.'],
             units=[
                 dict(title='AES-GCM', objectives=['바꾼 암호문을 AES-GCM의 인증 태그가 거절한다는 것을 확인해요.',
                                                 '같은 키로 IV를 다시 쓰면 암호문이 평문 관계를 드러낸다는 것을 확인하고 메시지마다 새 IV를 써요.'],
                      premise='송금 메시지를 AES 키로 암호화해 보내요. 엿보거나 바꾸는 사람은 키를 모르지만 메시지 형식은 알아요.',
                      steps=[
                          step(slug='gcm-rejects-tamper', title='바꾼 암호문을 인증 태그로 거절하세요',
                               objectives=['태그 없는 암호화(CTR)는 바꾼 암호문을 그대로 받는다는 것을 확인하고, AES-GCM으로 바꿔 변조를 거절해요.'],
                               start=START_NEW,
                               intro=['첫 입력은 금액, 둘째 입력은 `바꿈` 또는 `그대로`예요. 바꿈이면 공격자가 금액 첫 자리의 암호문 바이트를 바꿔요.',
                                      '입력 `100 바꿈`으로 실행하면 받은 금액이 900원이 돼요. 공격자는 키를 몰랐어요.'],
                               know='AES/CTR은 내용을 숨기기만 해요. 암호문의 한 바이트를 바꾸면 복호화한 평문의 같은 자리가 그대로 바뀌어요. AES/GCM은 암호화하면서 16바이트 인증 태그를 붙여요. 복호화할 때 태그가 맞지 않으면 평문을 내주지 않고 `AEADBadTagException`을 던져요. GCM의 IV는 12바이트를 써요.',
                               todo=[TODO_RUN_BEFORE + ' 암호문 크기 줄과 받은 메시지 줄을 읽으세요.',
                                     '`MODE`를 `"AES/GCM/NoPadding"`으로, `IV_BYTES`를 `12`로 고치세요.',
                                     '`spec`의 `return` 줄을 `new GCMParameterSpec(128, iv)`로 고치세요.',
                                     TODO_RUN_AFTER, TODO_SUBMIT],
                               starter=S4_START, solution=S4_SOLUTION,
                               tests=[('100 바꿈', '암호문 36바이트, 메시지 20바이트\n거절: 인증 태그가 맞지 않아요'), ('100 그대로', '암호문 36바이트, 메시지 20바이트\n받은 메시지: 보낼 금액 100원'), ('250 바꿈', '암호문 36바이트, 메시지 20바이트\n거절: 인증 태그가 맞지 않아요'), ('7 그대로', '암호문 34바이트, 메시지 18바이트\n받은 메시지: 보낼 금액 7원')],
                               success='바꾸지 않은 메시지는 그대로 받고, 바꾼 암호문은 인증 태그가 맞지 않아 거절해요.',
                               complexity=dict(prior='HMAC 태그로 변조를 확인해 봤어요.', new='인증 암호화(AES-GCM)의 태그',
                                               changed='암호화 방식을 CTR에서 GCM으로', evidence='암호문 크기와 받은 메시지·거절 줄', lines=3),
                               narration=[
                                   ('say', '공격자가 키를 모른 채 금액 자리의 암호문 바이트만 바꿔요.', 'text:바꿈이면 공격자가 금액 첫 자리의 암호문 바이트를 바꿔요.'),
                                   ('run',),
                                   ('say', '암호문과 메시지가 둘 다 20바이트예요. 받은 메시지는 보낼 금액 900원이에요.', 'output'),
                                   ('say', 'CTR은 내용을 숨기기만 하고 바뀌었는지는 확인하지 않아요.', 'code:static final String MODE = "AES/CTR/NoPadding";'),
                                   ('patch', *FIX4A, '방식을 AES/GCM/NoPadding으로, IV를 12바이트로 바꿔요.'),
                                   ('patch', *FIX4B, 'GCM 매개변수로 태그 길이 128비트를 정해요.'),
                                   ('run',),
                                   ('say', '암호문이 36바이트로 16바이트 늘었어요. 이게 인증 태그예요. 그리고 거절이 나왔어요.', 'output'),
                                   ('say', '조심하세요. 늘어난 16바이트를 떼고 복호화하기 쉬워요. 그러면 태그 확인이 깨져 정상 메시지까지 거절돼요.', 'text:AES/GCM은 암호화하면서 16바이트 인증 태그를 붙여요.'),
                                   ('submit',)],
                               review={'조심하세요. 늘어난 16바이트를 떼고 복호화하기 쉬워요. 그러면 태그 확인이 깨져 정상 메시지까지 거절돼요.':
                                       '암호문이 평문보다 긴 것을 이상하게 여겨 태그를 잘라 내는 실수예요. 기록된 오답(태그 16바이트를 떼고 복호화)이 그대로 입력에서도 거절을 출력해 거절되는 것을 실행으로 확인해요.'},
                               rejects=[([('    static final String MODE = "AES/GCM/NoPadding";\n    static final int IV_BYTES = 12;', '    static final String MODE = "AES/CBC/PKCS5Padding";\n    static final int IV_BYTES = 16;'),
                                          ('        return new GCMParameterSpec(128, iv);', '        return new IvParameterSpec(iv);')],
                                         'CBC도 태그가 없어서 바꾼 암호문을 거절하지 못해요. 깨진 글자를 받거나 다른 예외로 멈춰요.'),
                                        ([('return new String(cipher.doFinal(box), StandardCharsets.UTF_8);', 'return new String(cipher.doFinal(box, 0, box.length - 16), StandardCharsets.UTF_8);')],
                                         '태그를 떼고 복호화하면 GCM이 마지막 16바이트를 태그로 읽어 바꾸지 않은 메시지도 거절해요. JDK의 GCM은 태그를 확인하지 않고는 평문을 내주지 않아요.')]),
                          step(slug='fresh-iv-per-message', title='메시지마다 새 IV로 암호화하세요',
                               objectives=['같은 키로 같은 IV를 다시 쓰면 같은 메시지가 같은 암호문이 되고 평문 관계가 새는 것을 확인해요.'],
                               start=START_NEW,
                               intro=['입력은 두 번 보낼 금액이에요. 지금은 모든 메시지가 0으로 채운 같은 IV를 써요.',
                                      '입력 `100 100`으로 같은 송금을 두 번 보내면 두 상자가 똑같아요.'],
                               know='IV는 비밀이 아니라 암호문 상자 앞에 붙여 보내요. 대신 같은 키로 같은 IV를 두 번 쓰면 안 돼요. GCM 안에서는 같은 키와 IV가 같은 비트열을 만들어 평문에 XOR해요. 그래서 두 암호문의 XOR이 두 평문의 XOR과 같아져요.',
                               todo=[TODO_RUN_BEFORE + ' `두 상자가 같나요?`와 `XOR` 줄을 읽으세요.',
                                     '`seal`의 `byte[] iv` 줄 다음에 `RANDOM.nextBytes(iv);`를 쓰세요.',
                                     TODO_RUN_AFTER, TODO_SUBMIT],
                               starter=S5_START, solution=S5_SOLUTION,
                               tests=[('100 100', '두 상자가 같나요? false\n암호문 XOR이 평문 XOR과 같나요? false\n첫 메시지 열기: 보낼 금액 100원\n둘째 메시지 열기: 보낼 금액 100원'), ('100 900', '두 상자가 같나요? false\n암호문 XOR이 평문 XOR과 같나요? false\n첫 메시지 열기: 보낼 금액 100원\n둘째 메시지 열기: 보낼 금액 900원'), ('250 250', '두 상자가 같나요? false\n암호문 XOR이 평문 XOR과 같나요? false\n첫 메시지 열기: 보낼 금액 250원\n둘째 메시지 열기: 보낼 금액 250원')],
                               success='같은 메시지도 상자가 다르고, 암호문 XOR이 평문 XOR과 같지 않으며, 두 메시지 모두 열려요.',
                               complexity=dict(prior='AES-GCM으로 암호화하고 태그로 변조를 거절했어요.', new='IV 재사용 금지',
                                               changed='IV를 고정 값에서 메시지마다 무작위로', evidence='두 상자 비교·XOR 비교·열기 줄', lines=1),
                               narration=[
                                   ('say', '같은 100원 송금을 두 번 보내요.', 'text:입력 100 100으로 같은 송금을 두 번 보내면 두 상자가 똑같아요.'),
                                   ('run',),
                                   ('say', '두 상자가 같나요? true, XOR 줄도 true예요. 같은 송금인 것이 다 보여요.', 'output'),
                                   ('say', '이 IV가 모든 메시지에서 0으로 같아요.', 'code:byte[] iv = new byte[IV_BYTES];'),
                                   ('patch', *FIX5, '메시지마다 SecureRandom으로 IV를 채워요.'),
                                   ('run',),
                                   ('say', '두 줄 모두 false가 됐어요. 두 메시지도 그대로 열려요.', 'output'),
                                   ('say', 'IV는 상자 앞에 붙어 가서 받는 쪽이 꺼내 써요.', 'code:new GCMParameterSpec(128, box, 0, IV_BYTES)'),
                                   ('say', '조심하세요. 메시지 내용으로 IV를 만들기 쉬워요. 그러면 같은 메시지는 또 같은 IV, 같은 상자가 돼요.', 'text:대신 같은 키로 같은 IV를 두 번 쓰면 안 돼요.'),
                                   ('submit',)],
                               review={'조심하세요. 메시지 내용으로 IV를 만들기 쉬워요. 그러면 같은 메시지는 또 같은 IV, 같은 상자가 돼요.':
                                       '내용 해시로 IV를 만드는 것은 무작위처럼 보이는 실수예요. 기록된 오답(내용 SHA-256으로 IV)이 같은 메시지에서 두 상자가 같나요? true를 출력해 거절되는 것을 실행으로 확인해요.'},
                               accepts=[([('        RANDOM.nextBytes(iv);', '        new SecureRandom().nextBytes(iv);')], '새 SecureRandom으로 채워도 메시지마다 다른 무작위 IV예요.')],
                               rejects=[([('        byte[] iv = new byte[IV_BYTES];\n        RANDOM.nextBytes(iv);',
                                           '        byte[] iv = Arrays.copyOf(java.security.MessageDigest.getInstance("SHA-256").digest(message.getBytes(StandardCharsets.UTF_8)), IV_BYTES);')],
                                         '내용으로 만든 IV는 같은 메시지에서 다시 같아져요.'),
                                        ([('        RANDOM.nextBytes(iv);', '        new java.util.Random(42).nextBytes(iv);')],
                                         '같은 씨앗으로 만든 Random은 매번 같은 바이트를 내서 IV가 다시 같아져요.')]),
                      ]),
             ]),
        dict(title='서명은 공개 키로 확인해요', objectives=['모두가 가진 키로는 위조를 막지 못한다는 것을 겪고, 개인 키 서명과 미리 정한 공개 키로 확인해요.'],
             units=[
                 dict(title='공개키 서명', objectives=['HMAC 키를 모든 앱이 가지면 누구나 위조할 수 있다는 것을 확인하고, 배포자의 공개 키로 Ed25519 서명을 확인해요.'],
                      premise='배포자가 앱 업데이트를 만들고, 앱마다 업데이트를 받아 확인한 뒤 설치해요. 공격자도 앱 하나를 갖고 있어요.',
                      steps=[
                          step(slug='signature-with-public-key', title='배포자의 공개 키로 서명을 확인하세요',
                               objectives=['키를 나눠 가진 모두가 태그를 만들 수 있다는 것을 확인하고, 앱에 넣어 둔 배포자의 공개 키로 서명을 확인해요.'],
                               start=START_NEW,
                               intro=['입력은 받을 업데이트의 종류예요. `정상`은 배포자가 만든 것, `변조`는 내용만 바꾼 것, `위조`는 공격자가 만든 것이에요.',
                                      '공격자는 자기 앱에서 APP_KEY를 꺼냈어요. 지금은 위조 업데이트도 설치돼요.'],
                               know='HMAC은 확인하는 쪽도 같은 키로 태그를 만들 수 있어요. 키를 모든 앱에 넣으면 앱 하나에서 키를 꺼낸 사람도 태그를 만들어요. 서명은 개인 키로 만들고 공개 키로 확인해요. 공개 키로는 서명을 만들 수 없어요. 확인에 쓸 공개 키는 앱에 미리 넣어 둔 것이어야 해요. 준비 코드의 `sign`과 `verify`가 서명하고 확인하는 방법이에요.',
                               todo=[TODO_RUN_BEFORE + ' `위조` 줄의 판정을 읽으세요.',
                                     '`trusted`의 `return` 줄을 준비 코드의 `verify`에 `PUBLISHER_KEY`, 업데이트 내용, 서명을 넘기는 코드로 고치세요.',
                                     TODO_RUN_AFTER, TODO_SUBMIT],
                               starter=S6_START, solution=S6_SOLUTION,
                               tests=[('정상 변조 위조', '정상 v2-fix 설치\n변조 v2-evil 거절\n위조 v2-evil 거절'), ('위조 정상', '위조 v2-evil 거절\n정상 v2-fix 설치'), ('변조 위조 위조', '변조 v2-evil 거절\n위조 v2-evil 거절\n위조 v2-evil 거절')],
                               success='정상 업데이트만 설치하고, 변조와 위조는 거절해요.',
                               complexity=dict(prior='HMAC 태그로 변조를 확인했어요.', new='개인 키 서명과 공개 키 확인',
                                               changed='확인을 공유 HMAC 키에서 배포자의 공개 키 서명으로', evidence='정상·변조·위조 줄의 설치·거절', lines=1),
                               narration=[
                                   ('say', '공격자가 앱에서 꺼낸 APP_KEY로 위조 업데이트를 만들어요.', 'text:공격자는 자기 앱에서 APP_KEY를 꺼냈어요.'),
                                   ('run',),
                                   ('say', '정상은 설치, 변조는 거절인데 위조도 설치예요.', 'output'),
                                   ('say', '이 확인은 모든 앱이 가진 키로만 해서, 꺼낸 키로 만든 태그도 맞아요.', 'code:hmac(APP_KEY, update.body())'),
                                   ('say', '준비 코드의 verify는 공개 키로 Ed25519 서명을 확인해요.', 'code:verifier.initVerify(key);'),
                                   ('patch', *FIX6, '앱에 넣어 둔 배포자의 공개 키로 서명을 확인해요.'),
                                   ('run',),
                                   ('say', '이제 정상만 설치이고 변조와 위조는 거절이에요.', 'output'),
                                   ('say', '공격자는 배포자의 개인 키가 없어서 자기 키로만 서명할 수 있었어요.', 'code:sign(mine.getPrivate(), body)'),
                                   ('say', '조심하세요. 꾸러미에 실려 온 공개 키로 확인하기 쉬워요. 공격자는 자기 공개 키를 실어 보내요.', 'text:확인에 쓸 공개 키는 앱에 미리 넣어 둔 것이어야 해요.'),
                                   ('submit',)],
                               review={'조심하세요. 꾸러미에 실려 온 공개 키로 확인하기 쉬워요. 공격자는 자기 공개 키를 실어 보내요.':
                                       '메시지에 딸려 온 키를 믿는 것은 서명 확인의 대표적인 실수예요. 기록된 오답(attachedKey로 확인)이 위조 업데이트를 설치해 거절되는 것을 실행으로 확인해요.'},
                               accepts=[([('return verify(PUBLISHER_KEY, update.body(), update.signature());', 'return verify(PUBLISHER.getPublic(), update.body(), update.signature());')],
                                         'PUBLISHER.getPublic()도 앱에 넣어 둔 같은 배포자 공개 키예요.')],
                               rejects=[([('return verify(PUBLISHER_KEY, update.body(), update.signature());', 'return verify(update.attachedKey(), update.body(), update.signature());')],
                                         '꾸러미에 실려 온 공개 키는 공격자의 키일 수 있어요. 위조 업데이트가 설치돼요.')]),
                      ]),
             ]),
    ],
)
LESSON.update(
    release={'at': '2026-12-06T12:00:00Z', 'summary': '보안 기초 수업 두 개를 추가했어요.',
             'reason': '이슈 #21(#10 분할)로 JDK 표준 API만 쓰는 해시·비밀번호·변조 확인·서명 선택 수업을 만들었어요.',
             'details': ['해시 수업은 hashCode와 해시 표, SHA-256 지문, 짧은 지문의 충돌, HMAC 태그를 8단계로 다뤄요.',
                         '비밀번호와 서명 수업은 salt·PBKDF2 저장, 복호화 없는 대조, AES-GCM 변조 거절, IV 재사용, Ed25519 서명을 6단계로 다뤄요.',
                         '모두 기존 JDK 25 단일 파일 실행으로 채점해요. 새 플레이어가 필요하지 않아요.',
                         '기존 수업의 순서·문제·학습 기록은 그대로예요. 새 수업은 자바 CRUD 다음에 연결해요.']},
    openings=['이 수업에서는 비밀번호를 되돌릴 수 없게 저장하고, 변조와 위조를 거절하는 방법을 배워요.',
              'salt와 PBKDF2로 비밀번호를 저장하고 다시 계산해 대조해요. 그다음 AES-GCM으로 변조를 거절하고, 마지막엔 공개 키로 서명을 확인해요.'],
    after='hash-and-equality', sequence_prerequisites=['hash-and-equality'],
    challenge_reason='공유 키 HMAC으로는 막지 못하는 위조를 배포자의 고정 공개 키로 확인해 거절하는 마지막 문제를 정상·변조·위조 입력의 실제 실행 출력으로 채점해요.')
