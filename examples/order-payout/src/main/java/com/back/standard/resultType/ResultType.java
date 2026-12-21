package com.back.standard.resultType;

public interface ResultType {
    String getResultCode();

    String getMsg();

    default Object getData() {
        return null;
    }
}
