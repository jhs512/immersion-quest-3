# 원문 50강과 MQ 문제 연결표

[원문](https://www.slog.gg/p/14873)의 강 번호를 기준으로 읽어요. MQ 문제 1~5는 기록 읽기와 실행 준비예요. 예제 링크는 직접 열어 볼 파일이에요. 중간 구조는 BoundaryPracticeTest에서도 비교할 수 있어요.

|원문|단원|MQ 문제와 확인할 내용|예제에서 볼 곳|
|---|---|---|---|
|1강|회원 여섯 명|6. 중간 실패를 예상해요<br>7. 한 거래로 묶은 결과를 비교해요<br>8. 표를 조회한 결과를 읽어요|[MemberDataInit](src/main/java/com/back/boundedContext/member/in/MemberDataInit.java)|
|2강|글에 작성자 붙이기|9. 사람 수와 글 수를 나눠요<br>10. 직접 연결의 비용을 찾아요|[PostDataInit](src/main/java/com/back/boundedContext/post/in/PostDataInit.java)|
|3강|댓글은 글에 달아요|11. 댓글의 소속을 정해요<br>12. 같은 개수에서 달라진 값을 찾아요|[Post](src/main/java/com/back/boundedContext/post/domain/Post.java)|
|4강|점수를 직접 더해 봐요|13. 첫 점수를 계산해요<br>14. 규칙만 바꿔 다시 계산해요<br>15. 자료 차이와 계산 오류를 구분해요|[BoundaryPracticeTest](src/test/java/com/back/BoundaryPracticeTest.java)|
|5강|폴더부터 나눠요|16. 파일을 업무별로 모아요<br>17. 폴더 이동의 한계를 확인해요|[PostMember](src/main/java/com/back/boundedContext/post/domain/PostMember.java)|
|6강|글을 썼다는 사실만 알려요|18. 알림에 담을 사실을 골라요<br>19. 역할을 옮긴 뒤 결과를 비교해요<br>20. 저장 실패와 알림 시점을 연결해요<br>21. 저장 시점과 실행 방법을 구분해요|[MemberEventListener](src/main/java/com/back/boundedContext/member/in/MemberEventListener.java)|
|7강|업무의 경계를 그려요|22. 같은 사람을 다르게 바라봐요<br>23. 입구가 바뀔 때 남는 부분을 찾아요|[PostEventListener](src/main/java/com/back/boundedContext/post/in/PostEventListener.java)|
|8강|회원 창구를 만들어요|24. 가입 요청이 갈 곳을 골라요<br>25. 탈퇴 절차를 분리해요|[MemberFacade](src/main/java/com/back/boundedContext/member/app/MemberFacade.java)|
|9강|글 작성에도 적용해요|26. 저장과 알림을 연결해요<br>27. 새 입구에서도 빠짐없이 알리게 해요|[PostFacade](src/main/java/com/back/boundedContext/post/app/PostFacade.java)|
|10강|숫자를 한 곳에 둬요|28. 같은 규칙이 갈라진 곳을 찾아요<br>29. 변경할 곳을 줄여요|[MemberPolicy](src/main/java/com/back/boundedContext/member/domain/MemberPolicy.java)|
|11강|생성 결과를 돌려줘요|30. 문구만 받았을 때 빠진 값을 찾아요<br>31. 응답의 두 층을 나눠요|[RsData](src/main/java/com/back/global/rsData/RsData.java)|
|12강|중복 가입을 막아요|32. 결과를 읽는 순서를 정해요<br>33. 실패 문구만으로 취소되는지 판단해요|[MemberJoinUseCase](src/main/java/com/back/boundedContext/member/app/MemberJoinUseCase.java)|
|13강|지금 응답에 팁을 넣어야 해요|34. 통지만으로 부족한 이유를 찾아요<br>35. 불편해도 먼저 작동하게 만들어요<br>36. 새로 생긴 결합을 확인해요|[BoundaryPracticeTest](src/test/java/com/back/BoundaryPracticeTest.java)|
|14강|필요한 값만 요청해요|37. 연결 방식을 바꿔요<br>38. 새 요구에 맞는 소통을 골라요|[MemberApiClient](src/main/java/com/back/shared/member/out/MemberApiClient.java)|
|15강|빈 표를 먼저 만들어요|39. 표와 데이터의 차이를 확인해요<br>40. 작성자 교체 시점을 골라요|[PostMember](src/main/java/com/back/boundedContext/post/domain/PostMember.java)|
|16강|번호와 날짜를 지켜요|41. 새 번호를 만들 때의 문제를 찾아요<br>42. 생성 시각의 뜻을 맞춰요|[ReplicaMember](src/main/java/com/back/shared/member/domain/ReplicaMember.java)|
|17강|겹치는 칸을 꺼내요|43. 공통으로 둘 값을 골라요<br>44. 사본 역할을 찾아요|[BaseMember](src/main/java/com/back/shared/member/domain/BaseMember.java)|
|18강|가입 소식을 받아요|45. 새 가입을 반영해요<br>46. 가입할 때만 복사한 값을 확인해요|[PostEventListener](src/main/java/com/back/boundedContext/post/in/PostEventListener.java)|
|19강|비어 있는 순간을 없애요|47. 중간에 비어 있는 값을 찾아요<br>48. 만들 때 필요한 정보를 정해요|[PostSyncMemberUseCase](src/main/java/com/back/boundedContext/post/app/PostSyncMemberUseCase.java)|
|20강|점수 변경도 알려요|49. 오래된 값이 전달되는 이유를 찾아요<br>50. 수정과 추가를 구분해요|[PostSyncMemberUseCase](src/main/java/com/back/boundedContext/post/app/PostSyncMemberUseCase.java)|
|21강|작성자 연결을 바꿔요|51. 글 쪽 타입으로 바꿔요<br>52. 아직 남은 의존을 찾아요|[Post](src/main/java/com/back/boundedContext/post/domain/Post.java)|
|22강|처음 켤 때 순서를 정해요|53. 시작 순서를 바꿔 봐요<br>54. 시작과 완료를 구분해요|[PostDataInit](src/main/java/com/back/boundedContext/post/in/PostDataInit.java)|
|23강|지갑 쪽에도 회원이 필요해요|55. 기존 알림을 재사용해요<br>56. 모듈마다 다른 역할을 구별해요|[CashSyncMemberUseCase](src/main/java/com/back/boundedContext/cash/app/CashSyncMemberUseCase.java)|
|24강|한 사람에게 지갑 하나|57. 새 지갑 번호를 연결해요<br>58. 이름 수정이 지갑에 미치는 영향을 판단해요<br>59. 저장 표시와 가게 규칙을 나눠요|[CashCreateWalletUseCase](src/main/java/com/back/boundedContext/cash/app/CashCreateWalletUseCase.java)|
|25강|잔액과 내역을 대조해요|60. 세 번 입금한 금액을 더해요<br>61. 합계로 알 수 없는 것을 찾아요|[CashDataInit](src/main/java/com/back/boundedContext/cash/in/CashDataInit.java)|
|26강|지갑 창구를 가볍게 해요|62. 반복되는 동작을 찾아요<br>63. 창구의 일을 줄여요|[CashFacade](src/main/java/com/back/boundedContext/cash/app/CashFacade.java)|
|27강|새 회원과 수정된 회원|64. 두 번 만드는 오류를 세어요<br>65. 알림을 보낼 조건을 골라요|[CashEventListener](src/main/java/com/back/boundedContext/cash/in/CashEventListener.java)|
|28강|글 창구를 다시 살펴요|66. 작업의 경계를 정해요<br>67. 정리 전후 결과를 확인해요|[PostFacade](src/main/java/com/back/boundedContext/post/app/PostFacade.java)|
|29강|회원 창구도 정리해요|68. 문구를 조립할 위치를 골라요<br>69. 달라지는 정책을 찾아요|[MemberGetRandomSecureTipUseCase](src/main/java/com/back/boundedContext/member/app/MemberGetRandomSecureTipUseCase.java)|
|30강|판매에 필요한 회원|70. 필요한 역할을 선택해요<br>71. 회원 변경을 반영해요|[MarketSyncMemberUseCase](src/main/java/com/back/boundedContext/market/app/MarketSyncMemberUseCase.java)|
|31강|글 목록을 요청해요|72. 요청 결과에서 값을 꺼내요<br>73. 어디에서 끊겼는지 좁혀요|[PostApiClient](src/main/java/com/back/shared/post/out/PostApiClient.java)|
|32강|글 여섯 개를 상품으로|74. 상품의 출처를 남겨요<br>75. 복사 뒤에 원본만 바꿔요|[MarketCreateProductUseCase](src/main/java/com/back/boundedContext/market/app/MarketCreateProductUseCase.java)|
|33강|장바구니에 담아요|76. 생성할 때를 정해요<br>77. 장바구니와 품목을 나눠 세어요|[MarketCreateCartUseCase](src/main/java/com/back/boundedContext/market/app/MarketCreateCartUseCase.java)|
|34강|주문 당시 값을 남겨요|78. 주문 금액을 구해요<br>79. 나중에 가격을 바꿔요<br>80. 비운 뒤 남은 값을 찾아요|[MarketCreateOrderUseCase](src/main/java/com/back/boundedContext/market/app/MarketCreateOrderUseCase.java)|
|35강|일단 결제 요청을 연결해요|81. 요청과 완료를 구분해요<br>82. 출금과 입금을 짝지어요<br>83. 잔액 부족을 계산해요<br>84. 실패 뒤 다시 요청할 길을 열어요<br>85. 고치기 불편한 입구를 경험해요<br>86. 실패 문구가 알림을 막는 지점을 찾아요|[CashCompleteOrderPaymentUseCase](src/main/java/com/back/boundedContext/cash/app/CashCompleteOrderPaymentUseCase.java)|
|36강|승인 전에 확인해요|87. 필요한 외부 금액을 정해요<br>88. 다른 주문 번호를 걸러요<br>89. 같은 주문을 다시 보낼 때를 판단해요<br>90. 응답과 완료를 따로 확인해요|[ApiV1OrderController](src/main/java/com/back/boundedContext/market/in/ApiV1OrderController.java)|
|37강|환경마다 바뀌는 값을 모아요|91. 바뀌는 주소를 찾아요<br>92. 설정만으로 해결되지 않는 일을 찾아요|[application](src/main/resources/application.yml)|
|38강|이벤트 없이도 결제를 시험해요|93. 업무 입력을 좁혀요<br>94. 바꾼 뒤에도 필요한 알림을 골라요|[CashEventListener](src/main/java/com/back/boundedContext/cash/in/CashEventListener.java)|
|39강|공유 코드가 아는 것을 줄여요|95. 남은 참조를 찾아요<br>96. 변환 책임을 옮겨요|[Post](src/main/java/com/back/boundedContext/post/domain/Post.java)|
|40강|지켜야 할 모양을 약속해요|97. 문자열을 반복할 때의 실수를 찾아요<br>98. 코드 약속의 한계를 시험해요|[HasModelTypeCode](src/main/java/com/back/standard/modelType/HasModelTypeCode.java)|
|41강|돈을 받을 사람을 준비해요|99. 정산에 필요한 사람을 찾아요<br>100. 먼저 확인할 신호를 골라요|[PayoutSyncMemberUseCase](src/main/java/com/back/boundedContext/payout/app/PayoutSyncMemberUseCase.java)|
|42강|열려 있는 정산서|101. 처음 필요한 정산서 수를 세어요<br>102. 지급 뒤에 더할 곳을 찾아요|[PayoutCreatePayoutUseCase](src/main/java/com/back/boundedContext/payout/app/PayoutCreatePayoutUseCase.java)|
|43강|한 주문에 판매자가 둘이에요|103. 총액만으로 모르는 것을 찾아요<br>104. 한 판매자의 판매액을 구해요|[MarketApiClient](src/main/java/com/back/shared/market/out/MarketApiClient.java)|
|44강|한 품목에서 두 몫으로|105. 한 건을 두 금액으로 나눠요<br>106. 후보를 세어요<br>107. 같은 수수료를 두 번 빼지 않게 해요|[PayoutAddPayoutCandidateItemsUseCase](src/main/java/com/back/boundedContext/payout/app/PayoutAddPayoutCandidateItemsUseCase.java)|
|45강|기다린 후보만 모아요|108. 오늘 수집할 후보를 골라요<br>109. 수령인별 합계를 검산해요<br>110. 같은 작업을 한 번 더 실행해요|[PayoutCollectPayoutItemsMoreUseCase](src/main/java/com/back/boundedContext/payout/app/PayoutCollectPayoutItemsMoreUseCase.java)|
|46강|실행에도 기록을 남겨요|111. 실행 기록이 필요한 이유를 찾아요<br>112. 환경 준비 결과를 읽어요|[BatchConfig](src/main/java/com/back/global/batch/BatchConfig.java)|
|47강|이번에 쓴 건수를 읽어요|113. 한 번에 다 못 하는 경우를 계산해요<br>114. 누적 개수와 이번 실행을 나눠요<br>115. 최종 예제의 다른 준비 조건을 읽어요<br>116. 실행 키를 그대로 써 봐요|[PayoutCollectItemsAndCompletePayoutsBatchJobConfig](src/main/java/com/back/boundedContext/payout/in/PayoutCollectItemsAndCompletePayoutsBatchJobConfig.java)|
|48강|실제로 지갑까지 갔나요|117. 집행할 정산서를 세어요<br>118. 지갑 결과를 대조해요<br>119. 완료 표시만 믿을 때의 위험을 찾아요|[PayoutCompletePayoutsMoreUseCase](src/main/java/com/back/boundedContext/payout/app/PayoutCompletePayoutsMoreUseCase.java)|
|49강|모은 뒤 지급해요|120. 순서를 거꾸로 놓아 봐요<br>121. 두 단계의 순서를 고쳐요|[PayoutCollectItemsAndCompletePayoutsBatchJobConfig](src/main/java/com/back/boundedContext/payout/in/PayoutCollectItemsAndCompletePayoutsBatchJobConfig.java)|
|50강|하루 세 번 자동 실행해요|122. 회차를 구분할 값을 찾아요<br>123. 실행 시각을 식별 값에 넣어요<br>124. 앱을 켜자마자 돈이 움직인 이유를 찾아요<br>125. 새 주문을 처음부터 끝까지 검산해요|[PayoutScheduler](src/main/java/com/back/boundedContext/payout/in/PayoutScheduler.java)|
