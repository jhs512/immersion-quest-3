# 원문 50강과 MQ 문제 연결표

[원문](https://www.slog.gg/p/14873)의 강 번호를 기준으로 읽어요. 각 단계에서 Java 파일을 직접 편집하고 검증해요. 예제 링크는 직접 열어 볼 파일이에요. 중간 구조는 BoundaryPracticeTest에서도 비교할 수 있어요.

|원문|단원|MQ 문제와 확인할 내용|예제에서 볼 곳|
|---|---|---|---|
|1강|회원 여섯 명|1. 회원 여러 명을 거래 하나로 묶어 가입시켜요|[MemberDataInit](src/main/java/com/back/boundedContext/member/in/MemberDataInit.java)|
|2강|글에 작성자 붙이기|2. 글에 붙은 작성자로 사람별 글 수를 세요|[PostDataInit](src/main/java/com/back/boundedContext/post/in/PostDataInit.java)|
|3강|댓글은 글에 달아요|3. 글 하나의 댓글 작성자를 달린 순서로 모아요|[Post](src/main/java/com/back/boundedContext/post/domain/Post.java)|
|4강|점수를 직접 더해 봐요|4. 글 쪽 코드가 회원 점수를 직접 더하는 버전을 만들어요|[BoundaryPracticeTest](src/test/java/com/back/BoundaryPracticeTest.java)|
|5강|폴더부터 나눠요|5. 점수 규칙 파일을 회원 업무 폴더로 옮겨요|[PostMember](src/main/java/com/back/boundedContext/post/domain/PostMember.java)|
|6강|글을 썼다는 사실만 알려요|6. 글 쪽은 알림만 보내고 점수는 회원 쪽이 정해요|[MemberEventListener](src/main/java/com/back/boundedContext/member/in/MemberEventListener.java)|
|7강|업무의 경계를 그려요|7. 같은 회원이 다섯 업무 표에 따로 있는 걸 확인해요|[PostEventListener](src/main/java/com/back/boundedContext/post/in/PostEventListener.java)|
|8강|회원 창구를 만들어요|8. 회원 창구(MemberFacade)에 별명 조회 입구를 더해요|[MemberFacade](src/main/java/com/back/boundedContext/member/app/MemberFacade.java)|
|9강|글 작성에도 적용해요|9. 새 글 입구도 저장과 알림을 빠짐없이 거치게 해요|[PostFacade](src/main/java/com/back/boundedContext/post/app/PostFacade.java)|
|10강|숫자를 한 곳에 둬요|10. 보안 팁의 숫자를 정책 객체에서 읽게 바꿔요|[MemberPolicy](src/main/java/com/back/boundedContext/member/domain/MemberPolicy.java)|
|11강|생성 결과를 돌려줘요|11. 결과 코드에서 상태 번호와 성공 여부를 읽어요|[RsData](src/main/java/com/back/global/rsData/RsData.java)|
|12강|중복 가입을 막아요|12. 같은 아이디 가입을 업무 규칙으로 먼저 거절해요|[MemberJoinUseCase](src/main/java/com/back/boundedContext/member/app/MemberJoinUseCase.java)|
|13강|지금 응답에 팁을 넣어야 해요|13. 불편해도 먼저 작동하게: 회원 구현을 직접 불러요|[BoundaryPracticeTest](src/test/java/com/back/BoundaryPracticeTest.java)|
|14강|필요한 값만 요청해요|14. 회원 내부 대신 HTTP 요청 약속으로 팁을 받아요|[MemberApiClient](src/main/java/com/back/shared/member/out/MemberApiClient.java)|
|15강|빈 표를 먼저 만들어요|15. 엔티티를 만들어 H2에 빈 표가 생기게 해요|[PostMember](src/main/java/com/back/boundedContext/post/domain/PostMember.java)|
|16강|번호와 날짜를 지켜요|16. 사본은 원본의 번호와 날짜를 그대로 써요|[ReplicaMember](src/main/java/com/back/shared/member/domain/ReplicaMember.java)|
|17강|겹치는 칸을 꺼내요|17. 두 사본에 겹치는 칸을 부모 클래스로 꺼내요|[BaseMember](src/main/java/com/back/shared/member/domain/BaseMember.java)|
|18강|가입 소식을 받아요|18. 가입이 확정된 뒤에만 가입 소식을 받아요|[PostEventListener](src/main/java/com/back/boundedContext/post/in/PostEventListener.java)|
|19강|비어 있는 순간을 없애요|19. 사본을 만들 때 별명과 점수까지 채워요|[PostSyncMemberUseCase](src/main/java/com/back/boundedContext/post/app/PostSyncMemberUseCase.java)|
|20강|점수 변경도 알려요|20. 원본 점수를 올리면 네 사본이 따라오게 해요|[PostSyncMemberUseCase](src/main/java/com/back/boundedContext/post/app/PostSyncMemberUseCase.java)|
|21강|작성자 연결을 바꿔요|21. 글의 작성자 타입을 글 쪽 사본으로 바꿔요|[Post](src/main/java/com/back/boundedContext/post/domain/Post.java)|
|22강|처음 켤 때 순서를 정해요|22. 앱을 켤 때 회원 준비가 글 준비보다 먼저 돌게 해요|[PostDataInit](src/main/java/com/back/boundedContext/post/in/PostDataInit.java)|
|23강|지갑 쪽에도 회원이 필요해요|23. 기존 가입 알림을 재사용해 새 업무에 회원 사본을 만들어요|[CashSyncMemberUseCase](src/main/java/com/back/boundedContext/cash/app/CashSyncMemberUseCase.java)|
|24강|한 사람에게 지갑 하나|24. 지갑 번호가 회원 번호와 같은지 표에서 읽어요|[CashCreateWalletUseCase](src/main/java/com/back/boundedContext/cash/app/CashCreateWalletUseCase.java)|
|25강|잔액과 내역을 대조해요|25. 거래 내역의 합계가 지갑 잔액과 같은지 대조해요|[CashDataInit](src/main/java/com/back/boundedContext/cash/in/CashDataInit.java)|
|26강|지갑 창구를 가볍게 해요|26. 입금 일을 유스케이스로 빼고 창구는 넘기기만 해요|[CashFacade](src/main/java/com/back/boundedContext/cash/app/CashFacade.java)|
|27강|새 회원과 수정된 회원|27. 생성 알림은 새 회원일 때만 보내요|[CashEventListener](src/main/java/com/back/boundedContext/cash/in/CashEventListener.java)|
|28강|글 창구를 다시 살펴요|28. 여러 글 쓰기를 거래 하나로 묶어 전부 아니면 전무로 만들어요|[PostFacade](src/main/java/com/back/boundedContext/post/app/PostFacade.java)|
|29강|회원 창구도 정리해요|29. 정책이 바뀌면 코드 대신 설정만 바꿔요|[MemberGetRandomSecureTipUseCase](src/main/java/com/back/boundedContext/member/app/MemberGetRandomSecureTipUseCase.java)|
|30강|판매에 필요한 회원|30. 판매 업무에서 상품을 가진 판매자를 찾아요|[MarketSyncMemberUseCase](src/main/java/com/back/boundedContext/market/app/MarketSyncMemberUseCase.java)|
|31강|글 목록을 요청해요|31. 판매 쪽에서 글 목록을 HTTP로 요청해 제목을 꺼내요|[PostApiClient](src/main/java/com/back/shared/post/out/PostApiClient.java)|
|32강|글 여섯 개를 상품으로|32. 글을 상품으로 복사하고 출처를 남겨요|[MarketCreateProductUseCase](src/main/java/com/back/boundedContext/market/app/MarketCreateProductUseCase.java)|
|33강|장바구니에 담아요|33. 구매자의 장바구니에 상품을 담고 품목 수를 세요|[MarketCreateCartUseCase](src/main/java/com/back/boundedContext/market/app/MarketCreateCartUseCase.java)|
|34강|주문 당시 값을 남겨요|34. 장바구니를 주문으로 바꾸고 주문 당시 가격을 남겨요|[MarketCreateOrderUseCase](src/main/java/com/back/boundedContext/market/app/MarketCreateOrderUseCase.java)|
|35강|일단 결제 요청을 연결해요|35. 결제 요청 알림 전체를 받아 모자란 금액을 계산해요|[CashCompleteOrderPaymentUseCase](src/main/java/com/back/boundedContext/cash/app/CashCompleteOrderPaymentUseCase.java)|
|36강|승인 전에 확인해요|36. 외부 승인 전에 다른 주문 번호를 걸러요|[ApiV1OrderController](src/main/java/com/back/boundedContext/market/in/ApiV1OrderController.java)|
|37강|환경마다 바뀌는 값을 모아요|37. 결제 키를 코드에서 빼서 설정으로 옮겨요|[application](src/main/resources/application.yml)|
|38강|이벤트 없이도 결제를 시험해요|38. 숫자 세 개만 받는 입구로 계산을 시험해요|[CashEventListener](src/main/java/com/back/boundedContext/cash/in/CashEventListener.java)|
|39강|공유 코드가 아는 것을 줄여요|39. 변환 책임을 공유 DTO에서 도메인으로 옮겨요|[Post](src/main/java/com/back/boundedContext/post/domain/Post.java)|
|40강|지켜야 할 모양을 약속해요|40. 인터페이스로 종류 코드의 모양을 약속해요|[HasModelTypeCode](src/main/java/com/back/standard/modelType/HasModelTypeCode.java)|
|41강|돈을 받을 사람을 준비해요|41. 열린 정산서를 가진 수령인을 찾아요|[PayoutSyncMemberUseCase](src/main/java/com/back/boundedContext/payout/app/PayoutSyncMemberUseCase.java)|
|42강|열려 있는 정산서|42. 받는 사람마다 열린 정산서는 하나만 둬요|[PayoutCreatePayoutUseCase](src/main/java/com/back/boundedContext/payout/app/PayoutCreatePayoutUseCase.java)|
|43강|한 주문에 판매자가 둘이에요|43. 주문 품목을 요청해 판매자별 판매액을 나눠요|[MarketApiClient](src/main/java/com/back/shared/market/out/MarketApiClient.java)|
|44강|한 품목에서 두 몫으로|44. 판매 금액을 수수료와 판매자 몫으로 나눠요|[PayoutAddPayoutCandidateItemsUseCase](src/main/java/com/back/boundedContext/payout/app/PayoutAddPayoutCandidateItemsUseCase.java)|
|45강|기다린 후보만 모아요|45. 기다림 기간이 지난 정산 후보만 골라요|[PayoutCollectPayoutItemsMoreUseCase](src/main/java/com/back/boundedContext/payout/app/PayoutCollectPayoutItemsMoreUseCase.java)|
|46강|실행에도 기록을 남겨요|46. 배치 실행 기록 표에서 실행 횟수를 세요|[BatchConfig](src/main/java/com/back/global/batch/BatchConfig.java)|
|47강|이번에 쓴 건수를 읽어요|47. 이번 실행이 쓴 건수를 누적과 나눠 읽어요|[PayoutCollectItemsAndCompletePayoutsBatchJobConfig](src/main/java/com/back/boundedContext/payout/in/PayoutCollectItemsAndCompletePayoutsBatchJobConfig.java)|
|48강|실제로 지갑까지 갔나요|48. 지급 완료 표시와 지갑 수령 내역을 대조해요|[PayoutCompletePayoutsMoreUseCase](src/main/java/com/back/boundedContext/payout/app/PayoutCompletePayoutsMoreUseCase.java)|
|49강|모은 뒤 지급해요|49. 배치 두 단계를 모으기 → 지급 순서로 놓아요|[PayoutCollectItemsAndCompletePayoutsBatchJobConfig](src/main/java/com/back/boundedContext/payout/in/PayoutCollectItemsAndCompletePayoutsBatchJobConfig.java)|
|50강|하루 세 번 자동 실행해요|50. 회차 키를 만들고, 켜 둔 서버를 정리해요|[PayoutScheduler](src/main/java/com/back/boundedContext/payout/in/PayoutScheduler.java)|
