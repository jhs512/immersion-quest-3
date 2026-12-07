"""실시간 수업 B·C(이슈 #32) 공용 검사 코드: spring-websocket 묶음 스텝의 준비 파일 app/Check.java.

학습자는 고치지 않아요. 검사 코드는 TCP 소켓 위에서 웹소켓 규칙(RFC 6455)을 직접 따르는 작은 클라이언트예요.
JDK의 java.net.http.WebSocket은 서버가 TCP를 닫는 시점을 알려 주지 않아서, 「끊은 뒤 서버의 정리까지 끝났는지」를
기다릴 수 없어요(톰캣은 닫기 응답을 먼저 보내고 afterConnectionClosed를 불러요). 이 클라이언트는 행동마다
서버가 그 일을 다 처리할 때까지 기다려서 실행할 때마다 결과가 같아요:
  - 글·프레임을 보낸 뒤에는 ping을 보내 pong을 기다려요(톰캣은 한 연결의 프레임을 차례로 처리해요).
  - 끊은 뒤에는 서버가 TCP 연결까지 닫는 것(읽기 -1)을 기다려요.
  - STOMP는 서버의 inbound·outbound 채널을 스레드 하나로 두고, 끝에 DISCONNECT의 RECEIPT를 기다려요.
"""
from common import START_NEW

LIBS = ['spring-websocket']


def ws_step(**fields):
    fields.setdefault('language', 'java_libraries')
    fields.setdefault('libraries', LIBS)
    fields.setdefault('start', START_NEW)
    return fields


CHECK_WS = r"""package app;

import java.io.ByteArrayOutputStream;
import java.io.DataInputStream;
import java.io.IOException;
import java.io.OutputStream;
import java.net.Socket;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Scanner;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.TimeUnit;

// 검사 코드예요. 고치지 않아요.
// 입력 한 줄이 클라이언트 하나의 행동이에요(예: A 연결, A 보냄 안녕, A 끊음).
// 클라이언트는 TCP 소켓 위에서 웹소켓 규칙(RFC 6455)을 직접 따라요. 행동마다 서버가 그 일을 다 처리할 때까지 기다려서
// 결과가 늘 같아요: 글을 보낸 뒤에는 ping의 pong을, 끊은 뒤에는 서버가 TCP 연결까지 닫는 것을 기다려요.
// 끝나면 남은 연결을 닫고, 클라이언트마다 받은 글을 순서대로 출력해요.
class Check {
    static class Peer {
        final String name;
        final List<String> got = new ArrayList<>();
        final Socket socket;
        final OutputStream out;
        final DataInputStream in;
        // 서버가 보낸 닫기 코드예요. 서버가 먼저 닫았을 때만 채워져요.
        Integer closedByServer = null;
        boolean sentClose = false;
        final CompletableFuture<Void> ended = new CompletableFuture<>();
        volatile CompletableFuture<Void> pong = new CompletableFuture<>();

        Peer(String name, int port) throws IOException {
            this.name = name;
            socket = new Socket("127.0.0.1", port);
            out = socket.getOutputStream();
            in = new DataInputStream(socket.getInputStream());
            // 웹소켓도 처음에는 HTTP 요청이에요. Upgrade 헤더로 「웹소켓으로 바꿔요」라고 부탁해요.
            out.write(("GET /chat HTTP/1.1\r\nHost: 127.0.0.1:" + port + "\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
                    + "Sec-WebSocket-Key: dGhlIHNhbXBsZSBub25jZQ==\r\nSec-WebSocket-Version: 13\r\n\r\n").getBytes(StandardCharsets.UTF_8));
            String status = readLine();
            while (!readLine().isEmpty()) { }
            if (!status.startsWith("HTTP/1.1 101")) throw new IOException(name + " 연결 실패: " + status);
            Thread reader = new Thread(this::read);
            reader.setDaemon(true);
            reader.start();
        }

        String readLine() throws IOException {
            ByteArrayOutputStream line = new ByteArrayOutputStream();
            int b;
            while ((b = in.read()) != '\n') {
                if (b < 0) throw new IOException("연결이 끊겼어요");
                if (b != '\r') line.write(b);
            }
            return line.toString(StandardCharsets.UTF_8);
        }

        // 서버가 보낸 프레임을 읽어요. TCP 연결이 닫히면 끝나요.
        void read() {
            try {
                while (true) {
                    int head = in.read();
                    if (head < 0) break;
                    int opcode = head & 0x0F;
                    long length = in.readUnsignedByte() & 0x7F;
                    if (length == 126) length = in.readUnsignedShort();
                    else if (length == 127) length = in.readLong();
                    byte[] payload = new byte[(int) length];
                    in.readFully(payload);
                    if (opcode == 1) {
                        synchronized (got) { got.add(new String(payload, StandardCharsets.UTF_8)); }
                    } else if (opcode == 10) {
                        pong.complete(null);
                    } else if (opcode == 8) {
                        if (!sentClose) {
                            closedByServer = payload.length >= 2 ? ((payload[0] & 0xFF) << 8) | (payload[1] & 0xFF) : 1005;
                            frame(8, new byte[] {payload.length >= 2 ? payload[0] : 3, payload.length >= 2 ? payload[1] : (byte) 0xE8});
                        }
                        pong.complete(null);
                    }
                }
            } catch (IOException e) {
                // 연결이 닫히면 읽기를 멈춰요.
            } finally {
                pong.complete(null);
                ended.complete(null);
            }
        }

        // 클라이언트가 보내는 프레임은 마스크를 씌워야 해요(규칙). 여기서는 0으로 씌워 글이 그대로 가요.
        synchronized void frame(int opcode, byte[] payload) throws IOException {
            ByteArrayOutputStream frame = new ByteArrayOutputStream();
            frame.write(0x80 | opcode);
            if (payload.length < 126) frame.write(0x80 | payload.length);
            else { frame.write(0x80 | 126); frame.write(payload.length >> 8); frame.write(payload.length & 0xFF); }
            frame.write(new byte[4]);
            frame.write(payload);
            out.write(frame.toByteArray());
            out.flush();
        }

        void sync() throws Exception {
            if (ended.isDone()) return;
            pong = new CompletableFuture<>();
            frame(9, new byte[0]);
            pong.get(5, TimeUnit.SECONDS);
        }

        void send(String text) throws Exception {
            if (ended.isDone() || closedByServer != null) return;
            frame(1, text.getBytes(StandardCharsets.UTF_8));
            sync();
        }

        void close() throws Exception {
            if (!ended.isDone() && closedByServer == null) {
                sentClose = true;
                frame(8, new byte[] {3, (byte) 0xE8});
            }
            ended.get(5, TimeUnit.SECONDS);
            socket.close();
        }
    }

    static void run(int port) throws Exception {
        Map<String, Peer> peers = new LinkedHashMap<>();
        Scanner in = new Scanner(System.in);
        while (in.hasNextLine()) {
            String[] parts = in.nextLine().trim().split(" ", 3);
            if (parts.length < 2) continue;
            switch (parts[1]) {
                case "연결" -> { Peer peer = new Peer(parts[0], port); peers.put(parts[0], peer); peer.sync(); }
                case "보냄" -> peers.get(parts[0]).send(parts[2]);
                case "끊음" -> peers.get(parts[0]).close();
                default -> { }
            }
        }
        for (Peer peer : peers.values()) {
            peer.close();
            synchronized (peer.got) {
                System.out.println(peer.name + " 받음 " + peer.got + (peer.closedByServer != null ? " · 서버가 닫음 " + peer.closedByServer : ""));
            }
        }
    }
}
"""

WS_FILES = {'app/Check.java': CHECK_WS}

CHECK_STOMP = r"""package app;

import java.io.ByteArrayOutputStream;
import java.io.DataInputStream;
import java.io.IOException;
import java.io.OutputStream;
import java.net.Socket;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Scanner;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.TimeUnit;
import org.springframework.context.annotation.Configuration;
import org.springframework.messaging.simp.config.ChannelRegistration;
import org.springframework.web.socket.config.annotation.WebSocketMessageBrokerConfigurer;

// 검사 코드예요. 고치지 않아요.
// 서버가 STOMP 프레임을 하나씩 차례로 처리하게 해요. 그래야 실행할 때마다 결과가 같아요.
@Configuration
class CheckOrder implements WebSocketMessageBrokerConfigurer {
    @Override
    public void configureClientInboundChannel(ChannelRegistration registration) {
        registration.taskExecutor().corePoolSize(1).maxPoolSize(1);
    }

    @Override
    public void configureClientOutboundChannel(ChannelRegistration registration) {
        registration.taskExecutor().corePoolSize(1).maxPoolSize(1);
    }
}

// 입력 한 줄이 클라이언트 하나의 행동이에요(예: A 연결, A 구독 /topic/news, A 보냄 /topic/news 속보).
// 클라이언트는 웹소켓 연결 위로 STOMP 프레임(글자)을 보내요. 행동마다 ping의 pong을 기다려 서버가 프레임을 받은 뒤에 다음으로 가요.
// 끝나면 DISCONNECT의 영수증(RECEIPT)을 기다려 남은 메시지를 다 받고, 클라이언트마다 받은 프레임을 출력해요.
class Check {
    static class Peer {
        final String name;
        final List<String> got = new ArrayList<>();
        final Socket socket;
        final OutputStream out;
        final DataInputStream in;
        Integer closedByServer = null;
        boolean sentClose = false;
        final CompletableFuture<Void> ended = new CompletableFuture<>();
        final CompletableFuture<Void> connected = new CompletableFuture<>();
        final CompletableFuture<Void> receipt = new CompletableFuture<>();
        volatile CompletableFuture<Void> pong = new CompletableFuture<>();

        Peer(String name, int port) throws IOException {
            this.name = name;
            socket = new Socket("127.0.0.1", port);
            out = socket.getOutputStream();
            in = new DataInputStream(socket.getInputStream());
            out.write(("GET /stomp HTTP/1.1\r\nHost: 127.0.0.1:" + port + "\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
                    + "Sec-WebSocket-Key: dGhlIHNhbXBsZSBub25jZQ==\r\nSec-WebSocket-Version: 13\r\n\r\n").getBytes(StandardCharsets.UTF_8));
            String status = readLine();
            while (!readLine().isEmpty()) { }
            if (!status.startsWith("HTTP/1.1 101")) throw new IOException(name + " 연결 실패: " + status);
            Thread reader = new Thread(this::read);
            reader.setDaemon(true);
            reader.start();
        }

        String readLine() throws IOException {
            ByteArrayOutputStream line = new ByteArrayOutputStream();
            int b;
            while ((b = in.read()) != '\n') {
                if (b < 0) throw new IOException("연결이 끊겼어요");
                if (b != '\r') line.write(b);
            }
            return line.toString(StandardCharsets.UTF_8);
        }

        // 받은 STOMP 프레임을 「명령 목적지 본문」 한 줄로 줄여 기록해요.
        void record(String frame) {
            if (frame.isBlank()) return;
            String[] parts = frame.split("\n\n", 2);
            String[] lines = parts[0].split("\n");
            String command = lines[0];
            String body = parts.length > 1 ? parts[1].replace("\0", "") : "";
            String destination = "", message = "";
            for (String line : lines) {
                if (line.startsWith("destination:")) destination = line.substring(12);
                if (line.startsWith("message:")) message = line.substring(8);
            }
            switch (command) {
                case "CONNECTED" -> connected.complete(null);
                case "RECEIPT" -> receipt.complete(null);
                case "MESSAGE" -> { synchronized (got) { got.add("MESSAGE " + destination + " " + body); } }
                case "ERROR" -> { synchronized (got) { got.add("ERROR " + message); } connected.complete(null); }
                default -> { synchronized (got) { got.add(command); } }
            }
        }

        void read() {
            try {
                while (true) {
                    int head = in.read();
                    if (head < 0) break;
                    int opcode = head & 0x0F;
                    long length = in.readUnsignedByte() & 0x7F;
                    if (length == 126) length = in.readUnsignedShort();
                    else if (length == 127) length = in.readLong();
                    byte[] payload = new byte[(int) length];
                    in.readFully(payload);
                    if (opcode == 1) {
                        record(new String(payload, StandardCharsets.UTF_8));
                    } else if (opcode == 10) {
                        pong.complete(null);
                    } else if (opcode == 8) {
                        if (!sentClose) {
                            closedByServer = payload.length >= 2 ? ((payload[0] & 0xFF) << 8) | (payload[1] & 0xFF) : 1005;
                            frame(8, new byte[] {3, (byte) 0xE8});
                        }
                        pong.complete(null);
                    }
                }
            } catch (IOException e) {
                // 연결이 닫히면 읽기를 멈춰요.
            } finally {
                pong.complete(null);
                connected.complete(null);
                receipt.complete(null);
                ended.complete(null);
            }
        }

        synchronized void frame(int opcode, byte[] payload) throws IOException {
            ByteArrayOutputStream frame = new ByteArrayOutputStream();
            frame.write(0x80 | opcode);
            if (payload.length < 126) frame.write(0x80 | payload.length);
            else { frame.write(0x80 | 126); frame.write(payload.length >> 8); frame.write(payload.length & 0xFF); }
            frame.write(new byte[4]);
            frame.write(payload);
            out.write(frame.toByteArray());
            out.flush();
        }

        // STOMP 프레임 하나를 보내고, 서버가 받았는지 ping의 pong으로 확인해요.
        void stomp(String frame) throws Exception {
            if (ended.isDone() || closedByServer != null) return;
            frame(1, (frame + "\0").getBytes(StandardCharsets.UTF_8));
            pong = new CompletableFuture<>();
            frame(9, new byte[0]);
            pong.get(5, TimeUnit.SECONDS);
        }

        void finish() throws Exception {
            stomp("DISCONNECT\nreceipt:end\n\n");
            receipt.get(5, TimeUnit.SECONDS);
            if (!ended.isDone() && closedByServer == null) {
                sentClose = true;
                frame(8, new byte[] {3, (byte) 0xE8});
            }
            ended.get(5, TimeUnit.SECONDS);
            socket.close();
        }
    }

    static void run(int port) throws Exception {
        Map<String, Peer> peers = new LinkedHashMap<>();
        Scanner in = new Scanner(System.in);
        while (in.hasNextLine()) {
            String[] parts = in.nextLine().trim().split(" ", 4);
            if (parts.length < 2) continue;
            Peer peer = peers.get(parts[0]);
            switch (parts[1]) {
                case "연결" -> {
                    peer = new Peer(parts[0], port);
                    peers.put(parts[0], peer);
                    // passcode는 연결할 때 내미는 열쇠예요. 입력에 있을 때만 보내요.
                    peer.stomp("CONNECT\naccept-version:1.2\nhost:127.0.0.1\n" + (parts.length > 2 ? "passcode:" + parts[2] + "\n" : "") + "\n");
                    peer.connected.get(5, TimeUnit.SECONDS);
                }
                case "구독" -> peer.stomp("SUBSCRIBE\nid:" + parts[2] + "\ndestination:" + parts[2] + "\n\n");
                case "보냄" -> peer.stomp("SEND\ndestination:" + parts[2] + "\ncontent-type:text/plain\n\n" + (parts.length > 3 ? parts[3] : ""));
                default -> { }
            }
        }
        for (Peer peer : peers.values()) {
            peer.finish();
            synchronized (peer.got) {
                System.out.println(peer.name + " 받음 " + peer.got + (peer.closedByServer != null ? " · 서버가 닫음 " + peer.closedByServer : ""));
            }
        }
    }
}
"""

STOMP_FILES = {'app/Check.java': CHECK_STOMP}
