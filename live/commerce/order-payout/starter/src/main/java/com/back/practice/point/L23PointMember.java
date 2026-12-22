package com.back.practice.point;

import jakarta.persistence.Entity;
import jakarta.persistence.Id;
import jakarta.persistence.Table;
import lombok.Getter;
import lombok.NoArgsConstructor;

// 23강과 27강에서 쓰는 "포인트" 업무의 회원 사본이에요. 준비된 파일이라 고치지 않아요.
// 번호(id)는 새로 만들지 않고 원본 회원 번호를 그대로 써요.
@Entity
@Table(name = "PRACTICE_POINT_MEMBER")
@Getter
@NoArgsConstructor
public class L23PointMember {
    @Id
    private int id;
    private String username;
    private String nickname;

    public L23PointMember(int id, String username, String nickname) {
        this.id = id;
        this.username = username;
        this.nickname = nickname;
    }
}
