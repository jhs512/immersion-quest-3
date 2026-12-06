# 정보처리기사 1묶음 (os·network·build) 전환 기록

Issue #12 · 2026-12-06 · 브랜치 jhs512/plan-12-aice-cert-coding · 게시 전(봇 승인 대기)

| 수업 | 이전 revision(공개) | 새 revision | sha256 | 전환 | 거절/통과 |
|---|---|---|---|---|---|
| engineer-os | engineer-os-8-todo-20261103 | engineer-os-9 | 381f582737bfb5888f694af49aa536f5fd3981bbb8ef3f32e974093d406969f7 | 14 | 22 / 15 |
| engineer-network | engineer-network-7-todo-20261103 | engineer-network-8 | 0d7af5e19babe9a2d20c8775da0eeddc90d69d4cdd0817097b1491335b02275d | 14 | 20 / 16 |
| engineer-build | engineer-build-6-todo-20261103 | engineer-build-7 | 73e187baa26b7f11066ebc479263e87b0f7b4e74b21277c84346fc1b261606c5 | 11 (도전 포함) | 13 / 11 |

- engineer-build의 마지막 도전 지정: stp_5dae5ecf-7b32-4d4c-b3c9-c400919a6c11 → stp_4073342f-389b-4f88-a7f3-fbd83f6b550c (제목 그대로라 과정 미리보기는 바뀌지 않음).
- 공개 과정은 62수업, 앱 번들은 30수업. `publish-coding-remaining.py`의 `REMOTE_ONLY`로 번들 밖 32수업(engineer-organization.json의 order − 번들)을 구성 검사에서만 제외하고, 그 행은 건드리지 않는다(merge가 행·미리보기·순서 불변을 다시 확인).

## 겹치는 단계 (1:1 유지, 조건을 달리함)

| 단계 | 겹치는 곳 | 차이 |
|---|---|---|
| os 3 (SJF 고르기) | os 15 도전(SJF 순서) | 3은 min 한 줄. 도전은 정렬 + FIFO를 함께 |
| os 9 (FIFO 교체) | os 15 도전(FIFO pop(0)) | 9는 들어온 시각 기준 min. 도전은 목록 pop(0) |
| network 3·4·5 (브로드캐스트·호스트 수·마스크 옥텟) | network 15 도전(마스크·브로드캐스트 비트 연산) | 3~5는 마지막 옥텟 산술. 도전은 32비트 비트 연산 |
| build 5·6·7 (PATCH·MINOR·MAJOR) | build 11 도전 | 5~7은 한 규칙씩. 도전은 분류 순서(호환 먼저)와 MINOR의 PATCH 0을 함께 |

완전히 같은 과제는 없다.

## 단계 ID 대응

### engineer-os

| # | 이전 단계 ID | 새 단계 ID | 제목 |
|---|---|---|---|
| 15 | stp_7890e0b4-4fbe-4227-8b8b-16a903154e97 | stp_eaa93200-abf3-4618-8652-301943b18e21 | SJF 순서와 FIFO 교체를 코드로 끝까지 추적하세요 |
| 1 | stp_fcc59cb2-5f67-4aa5-9401-168368335301 | stp_9e668965-4612-4eb5-83aa-aa6b5e4a01b0 | FCFS의 대기 시간을 코드로 구하세요 |
| 2 | stp_763d73fc-812a-4997-83fb-3fe16e82ba6a | stp_afbebd0a-9d7d-4577-99f6-4ae8d08d3fd8 | FCFS의 평균 대기 시간을 코드로 구하세요 |
| 3 | stp_afa07590-46fb-4b39-8515-e676adae6be2 | stp_c2d32d72-173b-4dc5-b5f6-61d886559b5c | SJF로 짧은 작업을 먼저 고르세요 |
| 4 | stp_35747720-519b-4e3e-a0be-98306a8a4c6e | stp_623b59ae-d1d6-4d13-8bdc-4dfd63e199b9 | 반환 시간을 대기 시간과 나눠 구하세요 |
| 5 | stp_82248550-1e38-4e04-88fc-da2498b9ccba | stp_b5d621ef-d4cd-4fe8-a8fe-6ba1aa751ede | RR의 준비 큐를 코드로 돌리세요 |
| 6 | stp_eab6d0dc-021e-4b54-bd8e-6e33660c500c | stp_85447875-3a11-42f0-9109-5353b1e513ec | 가상 주소를 페이지 번호와 오프셋으로 나누세요 |
| 7 | stp_87a7a7dd-1205-491e-852d-53bd79a74e3c | stp_d8f3837f-0077-4c25-86f9-165ee7de7cf7 | 페이지 테이블로 물리 주소를 계산하세요 |
| 8 | stp_6377b931-10cf-4e52-a5a5-ec5db79583ef | stp_e02b4fc9-f6da-4e94-afaf-f92cca91842e | 페이지 폴트와 보호 오류를 나누세요 |
| 9 | stp_20c4c025-4b91-4385-ba3b-cc96eebb2227 | stp_baad40ac-d68e-406b-b045-7cc2d375ad61 | FIFO로 가장 먼저 들어온 페이지를 교체하세요 |
| 10 | stp_eda7d8c6-921d-4f0f-b61f-3759f8324c05 | stp_90e6a501-8f84-4df8-a97d-6a4f21aedcdf | LRU로 최근 사용 이력을 반영하세요 |
| 11 | stp_b9f70d0f-1b50-4b15-8f69-71e102df4f66 | stp_637cea46-57de-44df-801d-bdf4fe12285b | 교착 상태의 네 조건을 코드로 확인하세요 |
| 12 | stp_e88d4cd4-24ff-4f18-b1bc-0ab566242cc4 | stp_a6e350f6-1313-45b6-a9c6-cf0120b7444f | 자원 순서 규칙으로 순환 대기를 막으세요 |
| 13 | stp_309794ec-e4ba-457b-b05a-2f5e495040e7 | stp_d568d948-4a05-4cb5-8f63-3fde4d675fc6 | 안전 순서를 찾아 교착 회피를 판단하세요 |
| 14 | stp_3f6e002f-bc09-438d-a6ab-27f340de8bef | stp_d67aa29b-5884-4e28-a66c-9f2e716bfe42 | I/O 요청을 대기 상태로 보내세요 |

### engineer-network

| # | 이전 단계 ID | 새 단계 ID | 제목 |
|---|---|---|---|
| 15 | stp_8514f6bd-9f51-4c34-872d-b69b2be1b559 | stp_a6cb0296-f5a9-41e5-942f-06ce98981b58 | 마스크와 브로드캐스트를 비트 연산으로 계산하세요 |
| 1 | stp_9b59c634-66fc-42bc-ab07-5050688fbbc4 | stp_af91c89e-240c-4a58-8d00-0018d2cfb10d | 프리픽스로 호스트 비트 수를 구하세요 |
| 2 | stp_413d2f18-36ab-4389-bb8c-810eb06cc0ab | stp_37918a50-25fa-4e9e-841e-4bb162392b7f | 호스트 비트로 전체 주소 수를 구하세요 |
| 3 | stp_2c262894-cd3e-4d0b-a0cc-9d77c82c9118 | stp_62adc208-f209-4953-9c02-71bae31481a4 | 블록의 브로드캐스트 주소를 구하세요 |
| 4 | stp_f8ad1911-b12a-4b73-86a8-79b08e67e043 | stp_5daca67e-3272-4ae2-92cd-f6eea3cb8d34 | 일반 호스트 수를 구하세요 |
| 5 | stp_e67a4333-60a6-44a2-8ee0-f04252ab07bc | stp_836a66ea-a75c-4f0b-bc85-13164909c546 | 서브넷 마스크의 마지막 옥텟을 구하세요 |
| 6 | stp_38937edc-0f27-443b-b2f8-2054ac64fd47 | stp_5186d629-7454-4aa1-b2b0-3dac9eb5b008 | 주소가 속한 네트워크 주소를 구하세요 |
| 7 | stp_a44a9f9d-170d-4448-b746-82b5ecba8ac4 | stp_4fad1ebf-e14b-46bb-9e3b-5e11dc075372 | 블록을 더 작은 서브넷으로 나누세요 |
| 8 | stp_e53ea931-49f1-4fb7-ab94-ca2e81f6c456 | stp_235cdceb-ec78-4335-90ab-551c5533521d | /31 점대점 링크의 예외를 코드로 쓰세요 |
| 9 | stp_a0bc2f19-5500-4c8b-966e-32fe22999d67 | stp_858d509a-3da8-4f5e-8443-9b58dfce21e9 | DNS로 서버 이름을 IP 주소로 바꾸세요 |
| 10 | stp_79e49c4d-e364-4845-9a05-605588347284 | stp_11d8baa6-8035-49a6-8494-982090187e69 | TCP 스트림에서 메시지 경계를 다시 찾으세요 |
| 11 | stp_31f327e9-5acd-47ae-a8d4-3498a5050f28 | stp_63b0600a-21f3-41e0-b88f-62d7b53839cb | UDP 데이터그램의 순서와 누락을 확인하세요 |
| 12 | stp_8fa5f270-321a-4d6b-8984-e914cd00f5d2 | stp_219cac5d-6a21-473f-a10c-d074b1f8634f | TCP 연결과 업무 성공을 나누세요 |
| 13 | stp_4eb2f230-1c66-4d86-a289-70a28dd22da0 | stp_961089eb-de53-4276-999a-9a99c343c2c0 | 가장 긴 프리픽스로 다음 홉을 고르세요 |
| 14 | stp_2defea88-5a7f-44c4-81b6-9ea77bc384e8 | stp_73dacaa0-f7cb-4f71-8cb4-7d722de71f3b | IPv6 주소의 비트 수를 구하세요 |

### engineer-build

| # | 이전 단계 ID | 새 단계 ID | 제목 |
|---|---|---|---|
| 1 | stp_7c23a3bf-fc34-466f-96e2-3229969fabad | stp_868b5672-a186-4a8a-aee5-f9b04de51b11 | 소스를 빌드·패키징해 배포 파일을 만드세요 |
| 2 | stp_e0e264fe-8230-4c94-9e2c-9d2660107957 | stp_91e4903d-0a81-4938-8a68-a4cade767e17 | 검증한 커밋으로 빌드하세요 |
| 3 | stp_d14e197e-12b2-4e16-aa8e-42f8332d88a6 | stp_8f3b640c-5be5-4c4a-a681-ea979d7c2c9d | SHA-256 해시로 무결성을 확인하세요 |
| 4 | stp_75973506-b78f-4b73-aab5-4176941b6307 | stp_4ce62e71-46b8-4e8c-9110-88d61b027ea2 | 설치 매뉴얼에 적을 준비 항목을 구하세요 |
| 5 | stp_f6190c79-69e8-47a1-a525-d1adb9c0eb48 | stp_5e43b3c3-b39a-498c-bd19-7629b2f3d139 | 결함 수정의 다음 버전(PATCH)을 계산하세요 |
| 6 | stp_9e94bf32-a116-4d0e-b3f2-b8df9a04e38d | stp_b6612574-89b7-43f1-8940-6c5400b94392 | 기능 추가의 다음 버전(MINOR)을 계산하세요 |
| 7 | stp_4c744751-50dd-4eec-b07e-9d0c8614703f | stp_8d4a023f-8ecd-49cc-8f24-5e494b3612d5 | 호환을 깨는 변경의 다음 버전(MAJOR)을 계산하세요 |
| 8 | stp_fee3dd1a-b849-4168-b4fc-f86f5746950f | stp_f20cfe55-85d3-433f-bb75-2f82e57c8a26 | 버전을 숫자로 비교하세요 |
| 9 | stp_841d6ba1-6106-4579-a8a1-6c39df5453c9 | stp_4668610f-91e0-4be9-8d97-bb6ea43d85a1 | 변경 이력에 실제 영향을 적으세요 |
| 10 | stp_3bd23d3a-5709-4d36-9e7b-a26ceffd1dc4 | stp_2c9883b6-5016-44ec-a073-a7183491caa0 | 이전 릴리즈로 되돌릴 준비를 확인하세요 |
| 11 | stp_5dae5ecf-7b32-4d4c-b3c9-c400919a6c11 | stp_4073342f-389b-4f88-a7f3-fbd83f6b550c | 각 변경에 맞는 다음 릴리즈 버전을 정하세요 |
