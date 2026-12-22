package com.back.boundedContext.market.in;

import com.back.boundedContext.market.app.MarketFacade;
import com.back.boundedContext.market.domain.Order;
import com.back.boundedContext.market.domain.OrderItem;
import com.back.global.exception.DomainException;
import com.back.global.rsData.RsData;
import com.back.shared.cash.out.CashApiClient;
import com.back.shared.market.dto.OrderItemDto;
import com.back.shared.market.out.TossPaymentsService;
import jakarta.validation.Valid;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.PositiveOrZero;
import lombok.RequiredArgsConstructor;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.bind.annotation.*;

import java.util.List;

@RestController
@RequestMapping("/api/v1/market/orders")
@RequiredArgsConstructor
public class ApiV1OrderController {
    private final MarketFacade marketFacade;
    private final TossPaymentsService tossPaymentsService;
    private final CashApiClient cashApiClient;

    public record ConfirmPaymentByTossPaymentsReqBody(
            @NotBlank String paymentKey,
            @NotBlank String orderId,
            @PositiveOrZero int amount
    ) {
    }

    @ExceptionHandler(DomainException.class)
    @ResponseStatus(org.springframework.http.HttpStatus.BAD_REQUEST)
    public RsData<Void> rejected(DomainException error) {
        return new RsData<>(error.getResultCode(), error.getMsg());
    }

    @PostMapping("/{id}/payment/confirm/by/tossPayments")
    public RsData<Void> confirmPaymentByTossPayments(
            @PathVariable int id,
            @Valid @RequestBody ConfirmPaymentByTossPaymentsReqBody reqBody
    ) {
        Order order = marketFacade.findOrderById(id).get();

        if (order.isCanceled())
            throw new DomainException("400-1", "이미 취소된 주문입니다.");

        if (order.isPaymentInProgress())
            throw new DomainException("400-2", "이미 결제 진행중인 주문입니다.");

        if (order.isPaid())
            throw new DomainException("400-3", "이미 결제된 주문입니다.");

        long walletBalance = cashApiClient.getBalanceByHolderId(order.getBuyer().getId());

        if (order.getSalePrice() > walletBalance + reqBody.amount())
            throw new DomainException("400-4", "결제를 완료하기에 결제 금액이 부족합니다.");

        // 36강. 지금은 다른 주문 번호로 온 승인 요청도 그대로 통과해요.
        // TODO: reqBody.orderId()가 "order-" + order.getId() + "-"로 시작하지 않으면
        //       new DomainException("400-5", "주문번호가 일치하지 않습니다.")을 던지세요.
        // 조심하세요: 이 검사는 외부 승인(tossPaymentsService)을 부르기 전에 있어야 해요.

        tossPaymentsService.confirmCardPayment(
                reqBody.paymentKey(),
                reqBody.orderId(),
                reqBody.amount()
        );

        marketFacade.requestPayment(order, reqBody.amount());

        return new RsData<>("202-1", "결제 프로세스가 시작되었습니다.");
    }


    @GetMapping("/{id}/items")
    @Transactional(readOnly = true)
    public List<OrderItemDto> getItems(@PathVariable int id) {
        return marketFacade
                .findOrderById(id)
                .get()
                .getItems()
                .stream()
                .map(OrderItem::toDto)
                .toList();
    }
}
