package com.back.global.rsData;

import com.back.standard.resultType.ResultType;
import lombok.AllArgsConstructor;
import lombok.Getter;

@AllArgsConstructor
@Getter
public class RsData<T> implements ResultType {
    private final String resultCode;
    private final String msg;
    private final T data;

    public RsData(String resultCode, String msg) {
        this(resultCode, msg, null);
    }

    // 11강. 결과 코드 "201-1"의 앞부분 201이 상태 번호예요.
    public int getStatusCode() {
        // TODO: resultCode를 "-" 앞까지 잘라 숫자로 바꿔 돌려주세요.
        return 0;
    }

    // 11강. 상태 번호가 400보다 작으면 성공이에요.
    public boolean isSuccess() {
        // TODO: getStatusCode()로 성공 여부를 판단하세요.
        return false;
    }
}
