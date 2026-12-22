package com.back.practice;

import lombok.RequiredArgsConstructor;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Service;

import java.util.List;

@Service
@RequiredArgsConstructor
public class L41Payees {
    private final JdbcTemplate jdbc;

    // 41강. 지급일이 비어 있는 정산서 = 아직 열려 있는 정산서예요.
    public List<String> openPayoutPayees() {
        return jdbc.queryForList(
                "select distinct m.username from PAYOUT_PAYOUT p join PAYOUT_MEMBER m on p.payee_id = m.id where p.payout_date is null order by m.username",
                String.class);
    }
}
