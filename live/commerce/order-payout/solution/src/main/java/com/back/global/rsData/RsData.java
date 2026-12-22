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

    // 11강. "201-1"에서 "-" 앞의 201이 상태 번호예요.
    public int getStatusCode() {
        return Integer.parseInt(resultCode.split("-", 2)[0]);
    }

    // 11강. 400보다 작으면 성공이에요. 문구(msg)가 아니라 코드로 판단해요.
    public boolean isSuccess() {
        return getStatusCode() < 400;
    }
}
