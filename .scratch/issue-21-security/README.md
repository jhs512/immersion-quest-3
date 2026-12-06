# 이슈 #21 JDK 보안 기초 두 수업 — 검증 근거

상위: #10 분할 계획(PR #20의 `.scratch/issue-10-backlog-split/`). 2026-12-06 오너 위임 결정으로 사람 검토 없이 진행했다.

## 수업

| 키 | 제목 | 스텝 | 런타임 |
| --- | --- | --- | --- |
| `hash-and-equality` | 해시 · 같은 값과 같은 내용은 다르게 확인해요 | 8 (마지막은 도전) | `java` (JDK 25 단일 파일) |
| `password-and-signatures` | 비밀번호와 서명 · 되돌릴 수 없게 저장하고 위조를 막아요 | 6 (마지막은 도전) | `java` (JDK 25 단일 파일) |

- 원본 모듈: `tools/principles_lessons/k1_hash_equality.py`, `k2_password_signatures.py`, 공통 등록값 `security_common.py`.
- JDK 표준 API만 쓴다: `MessageDigest`, `Mac`(HmacSHA256), `SecretKeyFactory`(PBKDF2WithHmacSHA256), `Cipher`(AES/GCM), `Signature`(Ed25519). 새 런타임과 앱 릴리스는 필요 없다.
- 선수: `java-class-objects`(equals·hashCode) → `hash-and-equality` → `password-and-signatures`. 카탈로그에서 `java-crud` 뒤에 둔다. 기존 수업의 상대 순서는 바뀌지 않는다.

## 실제 채점기 검증 (`cargo run --example validate_redesigned_lesson`)

| 키 | lesson sha256 | 스텝 | 거절 오답 | 통과 대안 정답 | 시간 |
| --- | --- | --- | --- | --- | --- |
| hash-and-equality | `f8e4544a9c7c…` | 8 | 10 | 7 | 79s |
| password-and-signatures | `677104071206…` | 6 | 10 | 5 | 78s |

결과 파일: `evidence/<key>.validate.json`. 시작 코드는 모든 스텝에서 실패하고, 정답은 통과한다.

이슈에 적힌 오개념 오답은 모두 실제 실행에서 거절된다.

- 고정 salt (`salt-per-user`): `"mq3-salt"`로 고정하면 두 저장값이 같아져 거절된다.
- 문자열 equals로 MAC 비교 (`compare-mac-bytes`): 대문자로 온 정상 태그를 거절해서 출력이 다르다.
- GCM 태그 무시 (`gcm-rejects-tamper`): 16바이트 태그를 잘라 doFinal하면 거절된다.

무작위 salt와 IV는 값을 출력하지 않는다. 결과는 「같나요? false」「로그인 성공」처럼 비교와 대조 결과로만 채점한다.

## 해설 재생 (`tools/principles_lessons/record.py`)

`cargo run --example replay_lesson_outputs`로 재생했다.

- hash-and-equality: 8 스텝, 17 답안.
- password-and-signatures: 6 스텝, 15 답안.

두 수업 모두 문제가 보고되지 않았다. 해설의 결과 문장은 녹화된 실제 출력과 한 줄씩 대조했다. 기록은 `tools/principles_lessons/recorded/<key>.json`에 있다.

## 알려진 한계

- 채점은 출력만 본다. 그래서 `toLowerCase()`로 맞춘 뒤 `equals`로 비교하는 답(시간 차가 새는 비교)도 출력 테스트는 통과한다. 해설에서 말로 짚고, 검토 기록(narration-review)에 남겼다.
- `make.py`를 `--only` 없이 돌리면 기존 수업이 문서 변경을 따라 다시 생성된다. 이것은 기존 동작이다. 이 PR은 `--only hash-and-equality password-and-signatures`로만 생성했다.
