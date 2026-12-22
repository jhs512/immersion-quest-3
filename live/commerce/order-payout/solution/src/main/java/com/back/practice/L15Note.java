package com.back.practice;

import jakarta.persistence.Entity;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;
import jakarta.persistence.Table;
import lombok.Getter;
import lombok.NoArgsConstructor;

// 15강. 엔티티가 되면 앱을 켤 때 빈 표가 만들어져요(ddl-auto).
@Entity
@Table(name = "PRACTICE_L15_NOTE")
@Getter
@NoArgsConstructor
public class L15Note {
    // 번호는 DB가 매겨요.
    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private int id;
    private String content;
}
