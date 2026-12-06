"""Shared registration fields of the JDK security lessons (issue #21, part of #10).

The lessons run on the existing `java` runtime (JDK 25 single file) and use only JDK standard
algorithms (MessageDigest, Mac, SecretKeyFactory, Cipher, Signature). No app release is needed.
"""

ADDED_ON = '2026-12-06'
APPROVAL = dict(
    status='approved', mode='delegated_scope', by='오너의 위임 결정(2026-12-06, 이슈 #10 분할 계획 6절)',
    evidence='2026-12-06 오너 결정: #10을 하위 이슈 #21~#34로 나누고 「사람 검토 없이 위임 진행. 검증은 실제 실행 근거로 보고」. '
             '#21 범위(해시·비밀번호·HMAC·서명, JDK만)로 만든 수업이에요. 이 PRD와 문제 내용을 사람이 개별 검토했다고 주장하지 않아요.')

SECURITY = dict(
    category='security', category_title='보안', track=None,
    category_evidence='JDK 표준 암호 API(MessageDigest·Mac·SecretKeyFactory·Cipher·Signature)로 해시·비밀번호·변조 확인·서명을 다루는 보안 기초 수업이에요.',
    track_evidence='트랙 없음: 새 수업의 트랙(필수·고급)은 사용자 승인 없이 정하지 않아요.',
    added_on=ADDED_ON, approval=APPROVAL,
    origin='이슈 #21(#10 분할, 2026-12-06 오너 위임 결정)으로 새로 만든 JDK 보안 기초 선택 수업.',
    decided_by='오너 위임: 2026-12-06 #10 분할 계획 결정(분류는 작성자 판단)',
    after='java-crud',
    sequence_rationale=('security_rationale',
                        '보안 기초 두 수업(hash-and-equality → password-and-signatures)은 자바 핵심 수업 묶음(java-crud) 뒤, Docker 앞에 둔다. '
                        'JDK 표준 API만 쓰고 선수는 클래스와 객체(equals·hashCode)다. 후속 Spring Security 수업의 선수다(2026-12-06 #21). '
                        '기존 수업의 상대 순서와 선수 관계는 유지한다.'),
)


def step(**fields):
    fields.setdefault('language', 'java')
    return fields
