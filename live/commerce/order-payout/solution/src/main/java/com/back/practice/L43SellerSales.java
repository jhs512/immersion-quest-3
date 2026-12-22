package com.back.practice;

import com.back.shared.market.dto.OrderItemDto;
import com.back.shared.market.out.MarketApiClient;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;

import java.util.Map;
import java.util.TreeMap;
import java.util.stream.Collectors;

@Service
@RequiredArgsConstructor
public class L43SellerSales {
    private final MarketApiClient marketApiClient;

    // 43강. 품목 단위로 받아야 판매자별 몫을 나눌 수 있어요.
    public Map<Integer, Long> salesBySeller(int orderId) {
        return marketApiClient.getOrderItems(orderId).stream()
                .collect(Collectors.groupingBy(
                        OrderItemDto::getSellerId,
                        TreeMap::new,
                        Collectors.summingLong(OrderItemDto::getSalePrice)
                ));
    }
}
