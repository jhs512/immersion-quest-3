"""engineer-network: every step is a coding step (2026-10-30 challenge; issue #12 steps 1-14, 2026-12-06).

The challenge asks for the prefix mask and the broadcast address as bit computations. Steps 1-14 used to be
subnet hand calculations and protocol choices; each is now a one-line edit in a small model (host bits,
address count, broadcast, host count, mask octet, network address, subnetting, the /31 exception, DNS lookup,
TCP stream boundaries, UDP order and loss, connection vs. app success, longest prefix match, IPv6 length).
The output prints the exam term next to the value. Prepared cases rerun with other prefixes, addresses,
reads and route tables, so a typed answer and the named common mistakes fail."""
from _kit import Script, code_step, one_line_step

PRD_SCOPE = ['2챕터·2단원·14스텝으로 같은 상황을 점진적으로 바꿔요.',
             '주소 계산과 DNS·TCP·UDP·라우팅·IPv6를 작은 Python 모델의 한 줄을 고쳐 실행해요. 마지막 도전은 프리픽스 마스크와 브로드캐스트 주소를 Python의 비트 연산으로 직접 써서 실행해요.']
PRD_GRADING = ['1~14스텝: 시작 코드는 실패하고 정답은 통과해요. 실제 Python으로 실행하고 준비 값을 바꾼 사례로 다시 실행해, 결과를 적은 답과 흔한 실수를 거절해요.',
               '마지막 도전: 시작 코드는 실패해야 해요. 실제 Python으로 실행하고 다른 주소와 프리픽스로 다시 실행해, 주소를 적은 답·방향이 틀린 마스크·하나 어긋난 브로드캐스트를 거절해요.']

w15 = '''address = "192.168.10.77"
prefix = 27
parts = [int(part) for part in address.split(".")]
# 주소 네 칸을 32비트 정수 하나로 이어요.
value = (parts[0] << 24) | (parts[1] << 16) | (parts[2] << 8) | parts[3]
# 1) 이 줄을 고쳐 앞 prefix비트는 1, 나머지 호스트 비트는 0인 32비트 마스크를 만드세요.
mask = 0
network = value & mask
# 2) 이 줄을 고쳐 network의 호스트 비트를 모두 1로 채운 브로드캐스트 주소를 구하세요.
broadcast = network
hosts = broadcast - network + 1 - 2


def text(number):
    return ".".join(str((number >> shift) & 255) for shift in (24, 16, 8, 0))


print(text(network))
print(text(broadcast))
print(hosts)
'''
w15_sol = (w15.replace('mask = 0\n', '# 1을 32개 채운 뒤 호스트 비트 수만큼 왼쪽으로 밀고, 32비트를 넘는 자리는 & 0xFFFFFFFF로 잘라요.\nmask = (0xFFFFFFFF << (32 - prefix)) & 0xFFFFFFFF\n')
           .replace('broadcast = network\n', '# 마스크를 뒤집으면 호스트 비트만 1이에요. network에 |로 켜면 블록의 마지막 주소예요.\nbroadcast = network | (~mask & 0xFFFFFFFF)\n'))
x15 = (Script(w15)
       .say('마지막 도전이에요. 프리픽스로 마스크를 만들고 네트워크와 브로드캐스트 주소를 비트 연산으로 구해요.', 'text:프리픽스로 마스크를 만들고 네트워크와 브로드캐스트 주소를 비트 연산으로 구해요.')
       .run('print(text(network))', 'print(hosts)')
       .say('0.0.0.0, 0.0.0.0, -1이에요. 마스크가 0이라 모든 비트가 지워졌어요.', 'output')
       .patch('mask = 0\n', 'mask = (0xFFFFFFFF << (32 - prefix)) & 0xFFFFFFFF\n', '1이 32개인 수를 32 - prefix만큼 왼쪽으로 밀고 32비트로 잘라요.')
       .run('print(text(network))', 'print(hosts)')
       .say('네트워크가 192.168.10.64예요. 호스트 비트 5개가 지워져 77이 속한 블록의 첫 주소가 됐어요.', 'output')
       .patch('broadcast = network\n', 'broadcast = network | (~mask & 0xFFFFFFFF)\n', '뒤집은 마스크로 호스트 비트를 모두 켜요.')
       .run('print(text(network))', 'print(hosts)')
       .say('192.168.10.64, 192.168.10.95, 30이에요. 블록 32개 중 네트워크와 브로드캐스트를 뺀 30개가 호스트용이에요.', 'output')
       .say('조심하세요. 네트워크 주소에 32를 더하면 다음 블록의 첫 주소 96이에요. 마지막 주소는 하나 앞인 95예요.', 'code:~mask & 0xFFFFFFFF'))

SPECS = [
    code_step('stp_8514f6bd-9f51-4c34-872d-b69b2be1b559', '마스크와 브로드캐스트를 비트 연산으로 계산하세요',
              '프리픽스로 마스크를 만들고 네트워크와 브로드캐스트 주소를 비트 연산으로 구해요.',
              '마스크가 0이면 0.0.0.0이다. (0xFFFFFFFF << (32 - prefix)) & 0xFFFFFFFF로 마스크를, network | (~mask & 0xFFFFFFFF)로 브로드캐스트를 고쳐 192.168.10.64, 192.168.10.95, 30을 확인한다. 채점은 다른 주소와 프리픽스로 실행한다.',
              '프리픽스로 마스크를 만들고 네트워크와 브로드캐스트 주소를 비트 연산으로 구해요.\n\n'
              '주소 192.168.10.77/27은 앞 27비트가 네트워크, 뒤 5비트가 호스트예요. 마스크는 네트워크 비트만 1이고, `value & mask`가 네트워크 주소예요. '
              '호스트 비트를 모두 1로 채우면 브로드캐스트 주소이고, 두 주소를 뺀 나머지가 일반 호스트 수예요. Python의 정수는 32비트에서 끊기지 않아서 `& 0xFFFFFFFF`로 32비트만 남겨요.',
              '두 주석의 지시대로 고치세요. 채점은 다른 주소와 프리픽스로도 실행해요.',
              ['코드 실행을 눌러 수정 전 결과를 확인하세요.', '`mask = 0`을 `mask = (0xFFFFFFFF << (32 - prefix)) & 0xFFFFFFFF`로 고치세요.',
               '`broadcast = network`를 `broadcast = network | (~mask & 0xFFFFFFFF)`로 고치세요.', '다시 실행해 결과를 확인하고 작성한 코드를 제출하세요.'],
              w15, w15_sol, x15, {x15.actions[-1]['text']: '실제 블록 경계로 하나 어긋나는 실수를 말해요.'},
              cases=[{'address': '10.0.5.200', 'prefix': 24}, {'address': '172.16.33.9', 'prefix': 20}],
              reject=[([['broadcast = network | (~mask & 0xFFFFFFFF)\n', 'broadcast = network + 2 ** (32 - prefix)\n']], 'Next block instead of the last address'),
                      ([['mask = (0xFFFFFFFF << (32 - prefix)) & 0xFFFFFFFF\n', 'mask = 0xFFFFFFFF >> prefix\n']], 'Mask in the wrong direction')],
              accept=[([['broadcast = network | (~mask & 0xFFFFFFFF)\n', 'broadcast = network + 2 ** (32 - prefix) - 1\n']], 'Block size minus one')]),
]


# Issue #12 (2026-12-06): steps 1-14 (subnet hand calculations and protocol choices) become one-line coding
# steps. The output prints the exam term (호스트 비트, 전체 주소 수, 브로드캐스트 주소, 서브넷 마스크, 네트워크
# 주소, /31 점대점, DNS 조회, TCP 스트림, UDP 데이터그램, 다음 홉, IPv6) next to the computed value.
n1 = ('prefix = 29\n# 이 줄을 고쳐 IPv4 32비트 중 호스트 비트 수를 구하세요.\nhost_bits = prefix\n'
      'print(f"/{prefix} 네트워크 비트:", prefix, "호스트 비트:", host_bits)\n')
n2 = ('prefix = 29\nhost_bits = 32 - prefix\n# 이 줄을 고쳐 호스트 비트로 만들 수 있는 전체 주소 수를 구하세요.\ntotal = host_bits * 2\n'
      'print("호스트 비트:", host_bits, "전체 주소 수:", total)\n')
n3 = ('# 192.0.2.start/prefix 블록의 마지막 숫자만 계산해요.\nstart = 8\nprefix = 29\nsize = 2 ** (32 - prefix)\n'
      '# 이 줄을 고쳐 블록의 마지막 주소(브로드캐스트 주소)를 구하세요.\nbroadcast = start + size\n'
      'print("네트워크 주소: 192.0.2." + str(start))\nprint("브로드캐스트 주소: 192.0.2." + str(broadcast))\n')
n4 = ('prefix = 29\ntotal = 2 ** (32 - prefix)\n# 이 줄을 고쳐 네트워크 주소와 브로드캐스트 주소를 뺀 일반 호스트 수를 구하세요.\nhosts = total\n'
      'print("전체 주소 수:", total, "호스트 수:", hosts)\n')
n5 = ('prefix = 29\nhost_bits = 32 - prefix\n# 이 줄을 고쳐 마스크 마지막 옥텟(네트워크 비트는 1, 호스트 비트는 0)을 구하세요.\nlast_octet = 2 ** host_bits\n'
      'print("호스트 비트:", host_bits)\nprint("서브넷 마스크: 255.255.255." + str(last_octet))\n')
n6 = ('host = 14\nprefix = 29\nsize = 2 ** (32 - prefix)\n# 이 줄을 고쳐 host가 속한 블록의 첫 주소(네트워크 주소)를 구하세요.\nnetwork = host\n'
      'print(f"192.0.2.{host}/{prefix} → 네트워크 주소 192.0.2.{network}")\n')
n7 = ('old = 29\nnew = 30\n# 이 줄을 고쳐 /old 블록 하나를 /new로 나눌 때 생기는 블록 수를 구하세요.\nblocks = new - old\n'
      'size = 2 ** (32 - new)\nprint(f"/{old} → /{new} 블록 수:", blocks, "블록 크기:", size)\n')
n8 = ('prefix = 31\ntotal = 2 ** (32 - prefix)\n# 이 줄을 고쳐 /31 점대점 링크는 두 주소를 모두 쓰게 하세요(RFC 3021).\nusable = total - 2\n'
      'print(f"/{prefix} 전체 주소:", total, "장비에 줄 주소:", usable)\n')
n9 = ('dns = {"stock.example": "192.0.2.10", "api.example": "192.0.2.20"}\nroutes = {"192.0.2.0/24": "창고 라우터"}\nserver = "stock.example"\n'
      '# 이 줄을 고쳐 서버 이름을 DNS 표에서 IP 주소로 바꾸세요.\naddress = routes.get(server)\nprint("DNS 조회:", server, "→", address)\n')
n10 = ('# 보낸 쪽은 "재고 7"과 "재고 3"을 한 줄씩 두 번에 나눠 보냈어요.\n# TCP는 바이트 스트림이라 받는 쪽에서는 다른 경계로 나뉘어 읽혀요.\n'
       'received = ["재고 7\\n재", "고 ", "3\\n"]\n# 이 줄을 고쳐 받은 조각을 이어 붙인 뒤 줄바꿈으로 메시지를 나누세요.\nmessages = received\n'
       'print("TCP로 읽은 횟수:", len(received))\nprint("메시지:", messages)\n')
n11 = ('# UDP 데이터그램마다 보낸 쪽이 붙인 번호(seq)가 있어요.\narrived = [{"seq": 2, "qty": 5}, {"seq": 1, "qty": 7}, {"seq": 4, "qty": 3}]\nsent_count = 4\n'
       '# 이 줄을 고쳐 받은 데이터그램을 번호 순서로 정렬하세요.\nordered = arrived\nseqs = [d["seq"] for d in ordered]\n'
       'missing = [n for n in range(1, sent_count + 1) if n not in seqs]\nprint("UDP 수량 순서:", [d["qty"] for d in ordered])\nprint("도착하지 않은 번호:", missing)\n')
n12 = ('connected = True\nresponse = {"status": 500, "saved": False}\n'
       '# 이 줄을 고쳐 앱의 응답 상태가 200이고 저장 결과가 True일 때만 성공으로 보세요.\nsuccess = connected\n'
       'print("TCP 연결:", connected)\nprint("재고 저장 성공:", success)\n')
n13 = ('import ipaddress\n\nroutes = {"0.0.0.0/0": "인터넷 출구", "192.0.2.0/24": "본사 라우터", "192.0.2.0/28": "창고 라우터"}\ntarget = "192.0.2.9"\n'
       'address = ipaddress.ip_address(target)\nmatches = [net for net in routes if address in ipaddress.ip_network(net)]\nprint("맞는 프리픽스:", matches)\n'
       '# 이 줄을 고쳐 맞는 프리픽스 중 가장 긴(prefixlen이 큰) 경로를 고르세요.\nbest = matches[0]\nprint("다음 홉:", routes[best])\n')
n14 = ('import ipaddress\n\ntext = "2001:db8::1"\naddress = ipaddress.ip_address(text)\n'
       '# 이 줄을 고쳐 주소의 바이트 수(address.packed의 길이)로 비트 수를 구하세요.\nbits = len(address.packed)\n'
       'print("IPv" + str(address.version), "주소 비트 수:", bits)\n')


def edit(before, after):
    return f'`{before.strip()}`를 `{after.strip()}`로 고치세요.'


def swap(after, wrong, label):
    return ([[after, wrong]], label)


SPECS += [
    one_line_step('stp_9b59c634-66fc-42bc-ab07-5050688fbbc4', '프리픽스로 호스트 비트 수를 구하세요',
                  'IPv4 32비트를 프리픽스(네트워크 비트)와 호스트 비트로 나눠요.',
                  '자, 창고 네트워크의 주소 블록을 계산해요. IPv4 주소는 32비트예요.\n\n'
                  '/29 같은 프리픽스는 앞에서부터 네트워크 부분이 몇 비트인지 알려 줘요. 나머지 비트가 호스트 비트예요.',
                  'host_bits 줄을 고쳐 IPv4 32비트 중 호스트 비트 수를 구하세요. 채점은 다른 프리픽스로도 실행해요.',
                  n1, 'host_bits = prefix\n', 'host_bits = 32 - prefix\n',
                  ['IPv4는 32비트예요. 프리픽스만큼이 네트워크, 나머지가 호스트 비트예요.'],
                  ('프리픽스에서 호스트 비트 수를 구하는 문제예요.', '호스트 비트가 29예요. 네트워크 비트를 그대로 옮겼어요.',
                   '32에서 prefix를 빼요.', '호스트 비트는 3이에요. 29비트를 네트워크가 쓰고 3비트가 남았죠.',
                   '조심하세요. 마지막 옥텟 8비트에서만 빼면 /20처럼 셋째 옥텟에 걸친 프리픽스에서 틀려요.'),
                  edit('host_bits = prefix', 'host_bits = 32 - prefix'), 'host_bits = 32 - prefix',
                  '이 스텝의 실제 실수(마지막 옥텟 8비트에서만 빼기)와 그 결과를 정확히 말해요.',
                  cases=[{'prefix': 24}, {'prefix': 20}],
                  reject=[swap('host_bits = 32 - prefix\n', 'host_bits = 8 - prefix % 8\n', 'Only within the last octet'),
                          swap('host_bits = 32 - prefix\n', 'host_bits = 3\n', 'Typing the answer')],
                  accept=[swap('host_bits = 32 - prefix\n', 'host_bits = len(range(prefix, 32))\n', 'Counting the remaining positions')]),
    one_line_step('stp_413d2f18-36ab-4389-bb8c-810eb06cc0ab', '호스트 비트로 전체 주소 수를 구하세요',
                  '호스트 비트 수로 블록의 전체 주소 수(2의 거듭제곱)를 구해요.',
                  '같은 /29 블록이에요. 호스트 비트는 3이에요.\n\n'
                  '비트 하나는 0과 1 두 값을 가져요. 그래서 호스트 비트가 n개면 만들 수 있는 주소는 2를 n번 곱한 수예요. 파이썬에서는 `2 ** n`이에요.',
                  'total 줄을 고쳐 호스트 비트로 만들 수 있는 전체 주소 수를 구하세요. 채점은 다른 프리픽스로도 실행해요.',
                  n2, 'total = host_bits * 2\n', 'total = 2 ** host_bits\n',
                  ['비트마다 경우가 두 배가 돼요. 곱하기 2가 아니라 2의 거듭제곱이에요.'],
                  ('호스트 비트로 블록의 전체 주소 수를 구하는 문제예요.', '전체 주소 수가 6이에요. 비트 수에 2를 곱했어요.',
                   '2 ** host_bits로 바꿔요.', '전체 주소 수는 8이에요. 3비트로 000부터 111까지 만들 수 있죠.',
                   '조심하세요. host_bits ** 2처럼 순서를 바꾸면 3비트일 때 9가 나와요. 밑이 2예요.'),
                  edit('total = host_bits * 2', 'total = 2 ** host_bits'), 'total = 2 ** host_bits',
                  '이 스텝의 실제 실수(밑과 지수를 바꿔 쓰기)와 그 결과를 정확히 말해요.',
                  cases=[{'prefix': 24}, {'prefix': 30}],
                  reject=[swap('total = 2 ** host_bits\n', 'total = host_bits ** 2\n', 'Squaring the bit count')],
                  accept=[swap('total = 2 ** host_bits\n', 'total = 1 << host_bits\n', 'Bit shift')]),
    one_line_step('stp_2c262894-cd3e-4d0b-a0cc-9d77c82c9118', '블록의 브로드캐스트 주소를 구하세요',
                  '블록의 시작 주소와 크기로 마지막 주소(브로드캐스트 주소)를 구해요.',
                  '창고는 192.0.2.8/29 블록을 써요. 시작 주소는 192.0.2.8이고 블록 크기 size는 8이에요.\n\n'
                  '브로드캐스트 주소는 블록 안의 모든 장비에 한 번에 보내는 주소예요. 블록의 마지막 주소를 써요.',
                  'broadcast 줄을 고쳐 블록의 마지막 주소(브로드캐스트 주소)를 구하세요. 채점은 다른 블록으로도 실행해요.',
                  n3, 'broadcast = start + size\n', 'broadcast = start + size - 1\n',
                  ['시작 주소부터 size개를 세면 마지막은 start + size - 1이에요.'],
                  ('블록의 마지막 숫자인 브로드캐스트 주소를 구하는 문제예요.', '브로드캐스트 주소가 192.0.2.16이에요. 이건 다음 블록의 첫 주소예요.',
                   'start + size에서 1을 빼요.', '192.0.2.15예요. 8부터 8개를 세면 15에서 끝나죠.',
                   '조심하세요. 시작 주소에 블록 크기를 더하면 하나 넘쳐요. 그 주소는 다음 블록의 네트워크 주소예요.'),
                  edit('broadcast = start + size', 'broadcast = start + size - 1'), 'start + size - 1',
                  '이 스텝의 실제 실수(블록 크기를 그대로 더해 다음 블록으로 넘어가기)와 그 결과를 정확히 말해요.',
                  first='print("네트워크', last='print("브로드캐스트',
                  cases=[{'start': 16, 'prefix': 28}, {'start': 64, 'prefix': 26}],
                  reject=[swap('broadcast = start + size - 1\n', 'broadcast = 15\n', 'Typing the answer'),
                          swap('broadcast = start + size - 1\n', 'broadcast = start + 32 - prefix\n', 'Adding the host bit count')],
                  accept=[swap('broadcast = start + size - 1\n', 'broadcast = start | (size - 1)\n', 'Setting the host bits')]),
    one_line_step('stp_f8ad1911-b12a-4b73-86a8-79b08e67e043', '일반 호스트 수를 구하세요',
                  '전체 주소 수에서 네트워크·브로드캐스트 주소를 빼 일반 호스트 수를 구해요.',
                  '같은 /29 블록이에요. 전체 주소 수 total은 8이에요.\n\n'
                  '일반 서브넷에서 첫 주소는 네트워크 주소, 마지막 주소는 브로드캐스트 주소예요. 이 둘은 장비에 주지 않아요.',
                  'hosts 줄을 고쳐 네트워크 주소와 브로드캐스트 주소를 뺀 일반 호스트 수를 구하세요. 채점은 다른 프리픽스로도 실행해요.',
                  n4, 'hosts = total\n', 'hosts = total - 2\n',
                  ['네트워크 주소와 브로드캐스트 주소, 두 개를 빼요.'],
                  ('장비에 줄 수 있는 일반 호스트 수를 구하는 문제예요.', '호스트 수가 8이에요. 전체 주소를 그대로 썼어요.',
                   '2를 빼요.', '호스트 수는 6이에요. 첫 주소와 마지막 주소를 뺐죠.',
                   '조심하세요. 1만 빼면 네트워크 주소나 브로드캐스트 주소 하나를 장비에 주게 돼요.'),
                  edit('hosts = total', 'hosts = total - 2'), 'hosts = total - 2',
                  '이 스텝의 실제 실수(주소를 하나만 빼기)와 그 결과를 정확히 말해요.',
                  cases=[{'prefix': 24}, {'prefix': 27}],
                  reject=[swap('hosts = total - 2\n', 'hosts = total - 1\n', 'Removing only one address')],
                  accept=[swap('hosts = total - 2\n', 'hosts = len(range(1, total - 1))\n', 'Counting the middle addresses')]),
    one_line_step('stp_e67a4333-60a6-44a2-8ee0-f04252ab07bc', '서브넷 마스크의 마지막 옥텟을 구하세요',
                  '프리픽스를 서브넷 마스크의 마지막 옥텟으로 바꿔요.',
                  '같은 /29예요. 프리픽스가 24 이상이면 마스크의 앞 세 옥텟은 255이고, 마지막 옥텟만 계산하면 돼요.\n\n'
                  '서브넷 마스크는 네트워크 비트를 1, 호스트 비트를 0으로 둔 값이에요. 마지막 옥텟 8비트에서 호스트 비트가 0이에요. '
                  '그래서 256에서 호스트 부분의 크기를 빼면 돼요.',
                  'last_octet 줄을 고쳐 마스크 마지막 옥텟을 구하세요. 채점은 다른 프리픽스로도 실행해요.',
                  n5, 'last_octet = 2 ** host_bits\n', 'last_octet = 256 - 2 ** host_bits\n',
                  ['8비트 전체(256)에서 호스트 부분의 크기를 빼면 앞쪽 1만 남은 값이에요.'],
                  ('프리픽스로 서브넷 마스크의 마지막 옥텟을 구하는 문제예요.', '마스크가 255.255.255.8이에요. 호스트 부분의 크기만 구했어요.',
                   '256에서 그 크기를 빼요.', '255.255.255.248이에요. 이진수로 11111000, 앞 5비트가 1이죠.',
                   '조심하세요. 2 ** host_bits - 1은 호스트 비트만 1인 와일드카드 마스크예요. 서브넷 마스크와 반대예요.'),
                  edit('last_octet = 2 ** host_bits', 'last_octet = 256 - 2 ** host_bits'), '256 - 2 ** host_bits',
                  '이 스텝의 실제 실수(와일드카드 마스크를 구하기)와 그 결과를 정확히 말해요.',
                  first='print("호스트', last='print("서브넷',
                  cases=[{'prefix': 26}, {'prefix': 30}],
                  reject=[swap('last_octet = 256 - 2 ** host_bits\n', 'last_octet = 2 ** host_bits - 1\n', 'Wildcard mask')],
                  accept=[swap('last_octet = 256 - 2 ** host_bits\n', 'last_octet = (0xFF << host_bits) & 0xFF\n', 'Shifted ones')]),
    one_line_step('stp_38937edc-0f27-443b-b2f8-2054ac64fd47', '주소가 속한 네트워크 주소를 구하세요',
                  '주소 하나가 속한 블록의 첫 주소(네트워크 주소)를 계산해요.',
                  '192.0.2.14/29가 어느 블록에 속하는지 확인해요. 블록 크기 size는 8이에요.\n\n'
                  '블록은 0부터 size씩 끊어져요. 네트워크 주소는 그 주소가 속한 블록의 첫 주소예요. '
                  '주소에서 블록 안의 위치(size로 나눈 나머지)를 빼면 첫 주소가 돼요.',
                  'network 줄을 고쳐 host가 속한 블록의 첫 주소(네트워크 주소)를 구하세요. 채점은 다른 주소와 프리픽스로도 실행해요.',
                  n6, 'network = host\n', 'network = host - host % size\n',
                  ['host % size는 블록 안의 위치예요. 그만큼 빼면 블록의 첫 주소예요.'],
                  ('주소 하나가 속한 네트워크 주소를 구하는 문제예요.', '네트워크 주소가 192.0.2.14예요. 주소를 그대로 적었어요.',
                   'host에서 host % size를 빼요.', '192.0.2.8이에요. 14는 8부터 15까지인 블록에 있죠.',
                   '조심하세요. host // size는 몇 번째 블록인지예요. 주소가 아니라 블록 번호가 나와요.'),
                  edit('network = host', 'network = host - host % size'), 'host - host % size',
                  '이 스텝의 실제 실수(블록 번호를 주소로 쓰기)와 그 결과를 정확히 말해요.',
                  cases=[{'host': 77, 'prefix': 27}, {'host': 200, 'prefix': 26}],
                  reject=[swap('network = host - host % size\n', 'network = host // size\n', 'Block index instead of address')],
                  accept=[swap('network = host - host % size\n', 'network = host // size * size\n', 'Quotient times size'),
                          swap('network = host - host % size\n', 'network = host & ~(size - 1)\n', 'Clearing the host bits')]),
    one_line_step('stp_a44a9f9d-170d-4448-b746-82b5ecba8ac4', '블록을 더 작은 서브넷으로 나누세요',
                  '서브넷을 나눌 때 늘어난 프리픽스 비트 수로 블록 수를 구해요.',
                  '/29 하나를 같은 크기의 /30으로 나눠요(서브네팅).\n\n'
                  '프리픽스가 한 비트 늘 때마다 블록은 두 배로 많아지고, 크기는 절반이 돼요. 늘어난 비트가 k개면 블록은 2의 k제곱 개예요.',
                  'blocks 줄을 고쳐 /old 블록 하나를 /new로 나눌 때 생기는 블록 수를 구하세요. 채점은 다른 프리픽스 쌍으로도 실행해요.',
                  n7, 'blocks = new - old\n', 'blocks = 2 ** (new - old)\n',
                  ['늘어난 비트 하나마다 블록이 두 배가 돼요.'],
                  ('큰 블록을 작은 서브넷으로 나누는 문제예요.', '블록 수가 1이에요. 늘어난 비트 수를 그대로 썼어요.',
                   '2 ** (new - old)로 바꿔요.', '블록 수는 2, 블록 크기는 4예요. 8개짜리가 4개짜리 둘이 됐죠.',
                   '조심하세요. 늘어난 비트 수에 2를 곱하면 한 비트일 때만 맞아요. /24를 /27로 나누면 6이 아니라 8이에요.'),
                  edit('blocks = new - old', 'blocks = 2 ** (new - old)'), 'blocks = 2 ** (new - old)',
                  '이 스텝의 실제 실수(늘어난 비트 수에 2를 곱하기)와 그 결과를 정확히 말해요.',
                  cases=[{'old': 24, 'new': 27}, {'old': 26, 'new': 28}],
                  reject=[swap('blocks = 2 ** (new - old)\n', 'blocks = (new - old) * 2\n', 'Doubling the bit count'),
                          swap('blocks = 2 ** (new - old)\n', 'blocks = 2\n', 'Typing the answer')],
                  accept=[swap('blocks = 2 ** (new - old)\n', 'blocks = 2 ** (32 - old) // 2 ** (32 - new)\n', 'Size ratio')]),
    one_line_step('stp_e53ea931-49f1-4fb7-ab94-ca2e81f6c456', '/31 점대점 링크의 예외를 코드로 쓰세요',
                  '/31 점대점 링크는 두 주소를 모두 장비에 준다는 예외(RFC 3021)를 코드로 써요.',
                  '이번 연결은 라우터 두 대만 잇는 점대점 링크예요. 블록은 /31이라 전체 주소가 2개예요.\n\n'
                  '일반 서브넷은 네트워크·브로드캐스트 주소를 빼요. 하지만 RFC 3021은 /31 점대점 링크에서 두 주소를 양끝 장비에 모두 쓰게 해요. '
                  '조건식 `A if 조건 else B`는 조건이 참이면 A, 아니면 B예요.',
                  'usable 줄을 고쳐 /31 점대점 링크는 두 주소를 모두 쓰게 하세요. 채점은 일반 서브넷으로도 실행해요.',
                  n8, 'usable = total - 2\n', 'usable = total if prefix == 31 else total - 2\n',
                  ['/31만 예외로 두 주소를 모두 써요. 다른 블록은 그대로 두 주소를 빼요.'],
                  ('/31 점대점 링크의 예외를 코드로 쓰는 문제예요.', '장비에 줄 주소가 0이에요. 일반 규칙대로 두 개를 빼서 남지 않았어요.',
                   'prefix가 31일 때만 total을 그대로 써요.', '장비에 줄 주소가 2예요. 링크 양끝에 하나씩 주면 되죠.',
                   '조심하세요. 모든 블록에서 빼기를 없애면 /29도 8개를 다 장비에 주게 돼요. 예외는 /31뿐이에요.'),
                  edit('usable = total - 2', 'usable = total if prefix == 31 else total - 2'), 'prefix == 31',
                  '이 스텝의 실제 실수(예외를 모든 블록에 적용하기)와 그 결과를 정확히 말해요.',
                  cases=[{'prefix': 31}, {'prefix': 29}, {'prefix': 30}],
                  reject=[swap('usable = total if prefix == 31 else total - 2\n', 'usable = total\n', 'Never removing the two addresses')],
                  accept=[swap('usable = total if prefix == 31 else total - 2\n', 'usable = total - (0 if prefix == 31 else 2)\n', 'Conditional subtraction')]),
    one_line_step('stp_a0bc2f19-5500-4c8b-966e-32fe22999d67', 'DNS로 서버 이름을 IP 주소로 바꾸세요',
                  '서버 이름에 대응하는 IP 주소는 경로표가 아니라 DNS로 찾는다는 것을 코드로 확인해요.',
                  '재고 앱이 서버 이름 stock.example로 접속하려고 해요. 접속하려면 IP 주소가 필요해요.\n\n'
                  'DNS(도메인 이름 시스템)는 응용 계층에서 도메인 이름을 IP 주소로 바꿔 줘요. '
                  '라우터의 경로표(routes)는 IP 프리픽스로 다음 홉을 정해요. 이름을 주소로 바꾸지는 않아요.',
                  'address 줄을 고쳐 서버 이름을 DNS 표에서 IP 주소로 바꾸세요. 채점은 다른 서버 이름으로도 실행해요.',
                  n9, 'address = routes.get(server)\n', 'address = dns[server]\n',
                  ['이름을 주소로 바꾸는 표는 dns예요. routes는 프리픽스로 경로를 정해요.'],
                  ('서버 이름을 IP 주소로 바꾸는 문제예요.', 'None이에요. 경로표에는 서버 이름이 없거든요.',
                   'routes 대신 dns에서 찾아요.', 'stock.example → 192.0.2.10이에요. DNS가 이름을 주소로 바꿨죠.',
                   '조심하세요. dns["stock.example"]처럼 이름을 박아 두면 다른 서버를 찾을 때도 같은 주소가 나와요.'),
                  edit('address = routes.get(server)', 'address = dns[server]'), 'address = dns[server]',
                  '이 스텝의 실제 실수(조회할 이름을 박아 두기)와 그 결과를 정확히 말해요.',
                  cases=[{'server': 'api.example'}],
                  reject=[swap('address = dns[server]\n', 'address = dns["stock.example"]\n', 'Fixed name')],
                  accept=[swap('address = dns[server]\n', 'address = dns.get(server)\n', 'dict.get')]),
    one_line_step('stp_79e49c4d-e364-4845-9a05-605588347284', 'TCP 스트림에서 메시지 경계를 다시 찾으세요',
                  'TCP는 메시지 경계가 없는 바이트 스트림이라, 받은 조각을 이어 앱이 정한 경계로 나눠야 함을 코드로 확인해요.',
                  'TCP와 UDP는 전송 계층 프로토콜이에요. TCP는 순서 있는 바이트 흐름(스트림)을 전달해요.\n\n'
                  '보낸 쪽이 두 번 나눠 보내도, 받는 쪽은 다른 크기로 나뉘어 읽을 수 있어요. '
                  '그래서 앱이 줄바꿈 같은 경계를 정해 두고, 받은 조각을 이어 붙인 뒤 그 경계로 나눠요.',
                  'messages 줄을 고쳐 받은 조각을 이어 붙인 뒤 줄바꿈으로 메시지를 나누세요. 채점은 다르게 나뉜 조각으로도 실행해요.',
                  n10, 'messages = received\n', 'messages = "".join(received).splitlines()\n',
                  ['TCP 조각의 경계는 보낸 횟수와 상관없어요. 모두 이은 뒤 줄바꿈으로 나눠요.'],
                  ('TCP 스트림에서 메시지를 다시 찾는 문제예요.', '두 번 보냈는데 세 번에 나뉘어 읽혔어요. 조각을 그대로 쓰니 메시지가 잘렸죠.',
                   '조각을 이어 붙이고 splitlines로 나눠요.', '메시지가 재고 7, 재고 3 두 개예요. 보낸 내용과 같아요.',
                   '조심하세요. 읽은 조각 하나를 메시지 하나로 보면 "재"와 "고 3"처럼 잘린 내용을 처리하게 돼요.'),
                  edit('messages = received', 'messages = "".join(received).splitlines()'), '"".join(received).splitlines()',
                  '이 스텝의 실제 실수(읽은 조각을 메시지로 보기)와 그 결과를 정확히 말해요.',
                  first='print("TCP', last='print("메시지',
                  cases=[{'received': ['재', '고 1\n재고 2\n', '재고 3\n']}, {'received': ['재고 9\n']}],
                  reject=[swap('messages = "".join(received).splitlines()\n', 'messages = [chunk.strip() for chunk in received]\n', 'Each read as a message')],
                  accept=[swap('messages = "".join(received).splitlines()\n', 'messages = "".join(received).strip().split("\\n")\n', 'split on newline')]),
    one_line_step('stp_31f327e9-5acd-47ae-a8d4-3498a5050f28', 'UDP 데이터그램의 순서와 누락을 확인하세요',
                  'UDP는 데이터그램 단위로 보낼 뿐 도착과 순서를 보장하지 않음을 코드로 확인해요.',
                  'UDP는 전송 계층에서 데이터그램 단위로 보내요. 수량 알림 4개를 UDP로 보냈어요.\n\n'
                  'UDP는 데이터그램의 경계는 지켜요. 하지만 도착과 순서는 보장하지 않아요. '
                  '그래서 앱이 번호(seq)를 붙여 두고, 받는 쪽에서 정렬하고 빠진 번호를 확인해요.',
                  'ordered 줄을 고쳐 받은 데이터그램을 번호 순서로 정렬하세요. 채점은 다른 도착 기록으로도 실행해요.',
                  n11, 'ordered = arrived\n', 'ordered = sorted(arrived, key=lambda d: d["seq"])\n',
                  ['도착 순서는 보낸 순서와 다를 수 있어요. 보낸 쪽이 붙인 번호로 정렬해요.'],
                  ('UDP 데이터그램을 받은 쪽에서 정리하는 문제예요.', '수량이 5, 7, 3 순서예요. 도착 순서 그대로라 1번 알림이 뒤에 있어요.',
                   'seq로 정렬해요.', '7, 5, 3이에요. 그리고 3번은 끝내 도착하지 않았죠.',
                   '조심하세요. 도착 순서를 뒤집기만 하면 우연히 맞을 뿐이에요. 번호로 정렬해야 해요.'),
                  edit('ordered = arrived', 'ordered = sorted(arrived, key=lambda d: d["seq"])'), 'key=lambda d: d["seq"]',
                  '이 스텝의 실제 실수(도착 순서를 뒤집기)와 그 결과를 정확히 말해요.',
                  first='print("UDP', last='print("도착',
                  cases=[{'arrived': [{'seq': 3, 'qty': 1}, {'seq': 1, 'qty': 9}, {'seq': 2, 'qty': 4}], 'sent_count': 3},
                         {'arrived': [{'seq': 5, 'qty': 2}, {'seq': 2, 'qty': 8}], 'sent_count': 5}],
                  reject=[swap('ordered = sorted(arrived, key=lambda d: d["seq"])\n', 'ordered = list(reversed(arrived))\n', 'Reversing the arrival')],
                  accept=[swap('ordered = sorted(arrived, key=lambda d: d["seq"])\n', 'import operator\nordered = sorted(arrived, key=operator.itemgetter("seq"))\n', 'itemgetter')]),
    one_line_step('stp_8fa5f270-321a-4d6b-8984-e914cd00f5d2', 'TCP 연결과 업무 성공을 나누세요',
                  'TCP 연결 성립과 앱의 저장 성공은 다른 판단임을 코드로 확인해요.',
                  '재고 앱이 서버와 TCP 연결을 맺었어요. 그 뒤 재고 저장을 요청했고, 서버가 응답했어요.\n\n'
                  'TCP 연결은 데이터를 주고받을 길이 생겼다는 뜻이에요. 저장이 성공했는지는 앱의 응답으로 판단해요. '
                  'response의 status는 응답 상태 코드, saved는 저장 결과예요.',
                  'success 줄을 고쳐 앱의 응답 상태가 200이고 저장 결과가 True일 때만 성공으로 보세요. 채점은 다른 응답으로도 실행해요.',
                  n12, 'success = connected\n', 'success = response["status"] == 200 and response["saved"]\n',
                  ['연결은 전송 계층의 준비예요. 업무 성공은 응답 상태와 저장 결과로 판단해요.'],
                  ('TCP 연결과 업무 성공을 구별하는 문제예요.', '저장 성공이 True예요. 연결만 보고 성공이라고 했어요.',
                   '응답 상태와 저장 결과를 함께 확인해요.', '저장 성공이 False예요. 서버는 500으로 답했고 저장하지 않았죠.',
                   '조심하세요. 상태 200만 보면 saved가 False인 응답도 성공으로 셀 수 있어요.'),
                  edit('success = connected', 'success = response["status"] == 200 and response["saved"]'), 'response["saved"]',
                  '이 스텝의 실제 실수(상태 코드만 확인하기)와 그 결과를 정확히 말해요.',
                  first='print("TCP', last='print("재고',
                  cases=[{'response': {'status': 200, 'saved': True}}, {'response': {'status': 200, 'saved': False}}],
                  reject=[swap('success = response["status"] == 200 and response["saved"]\n', 'success = connected and response["status"] == 200\n', 'Status only')],
                  accept=[swap('success = response["status"] == 200 and response["saved"]\n', 'success = response == {"status": 200, "saved": True}\n', 'Whole response comparison')]),
    one_line_step('stp_4eb2f230-1c66-4d86-a289-70a28dd22da0', '가장 긴 프리픽스로 다음 홉을 고르세요',
                  '라우터가 목적지에 맞는 프리픽스 중 가장 긴 것으로 다음 홉을 정하는 규칙을 코드로 써요.',
                  '라우터는 네트워크 계층(IP)에서 목적지 주소를 보고 다음으로 보낼 곳(다음 홉)을 정해요. 최종 목적지까지의 전체 경로를 한 번에 정하지는 않아요.\n\n'
                  '경로표 routes의 여러 프리픽스가 목적지와 맞을 수 있어요. 그때는 가장 긴 프리픽스(가장 구체적인 경로)를 골라요. 이것을 최장 일치(longest prefix match)라고 해요. '
                  '`ipaddress.ip_network(net).prefixlen`은 프리픽스 길이예요.',
                  'best 줄을 고쳐 맞는 프리픽스 중 가장 긴(prefixlen이 큰) 경로를 고르세요. 채점은 순서가 다른 경로표로도 실행해요.',
                  n13, 'best = matches[0]\n', 'best = max(matches, key=lambda net: ipaddress.ip_network(net).prefixlen)\n',
                  ['맞는 경로 중 프리픽스가 가장 긴 경로가 가장 구체적이에요.'],
                  ('라우터가 다음 홉을 고르는 규칙을 쓰는 문제예요.', '세 프리픽스가 모두 맞는데 인터넷 출구로 보냈어요. 표의 첫 경로를 골랐거든요.',
                   'prefixlen이 가장 큰 경로를 골라요.', '다음 홉이 창고 라우터예요. /28이 가장 구체적이죠.',
                   '조심하세요. 표의 마지막 경로를 고르면 표 순서에 따라 결과가 바뀌어요. 길이로 비교해야 해요.'),
                  edit('best = matches[0]', 'best = max(matches, key=lambda net: ipaddress.ip_network(net).prefixlen)'), '.prefixlen)',
                  '이 스텝의 실제 실수(표 순서로 경로 고르기)와 그 결과를 정확히 말해요.',
                  first='print("맞는', last='print("다음',
                  cases=[{'routes': {'0.0.0.0/0': '인터넷 출구', '192.0.2.0/24': '본사 라우터', '192.0.2.0/28': '창고 라우터'}, 'target': '192.0.2.9'},
                         {'routes': {'192.0.2.0/28': '창고 라우터', '0.0.0.0/0': '인터넷 출구', '192.0.2.0/24': '본사 라우터'}, 'target': '192.0.2.5'},
                         {'routes': {'10.0.0.0/8': '지사망', '0.0.0.0/0': '인터넷 출구'}, 'target': '203.0.113.7'}],
                  reject=[swap('best = max(matches, key=lambda net: ipaddress.ip_network(net).prefixlen)\n', 'best = matches[-1]\n', 'Last route in the table'),
                          swap('best = max(matches, key=lambda net: ipaddress.ip_network(net).prefixlen)\n', 'best = min(matches, key=lambda net: ipaddress.ip_network(net).prefixlen)\n', 'Shortest prefix')],
                  accept=[swap('best = max(matches, key=lambda net: ipaddress.ip_network(net).prefixlen)\n', 'best = sorted(matches, key=lambda net: ipaddress.ip_network(net).prefixlen)[-1]\n', 'Sorted by length')]),
    one_line_step('stp_2defea88-5a7f-44c4-81b6-9ea77bc384e8', 'IPv6 주소의 비트 수를 구하세요',
                  'IPv6 주소의 길이(128비트)를 IPv4(32비트)와 비교해 코드로 확인해요.',
                  '서버를 IPv6 주소 2001:db8::1로도 표시해요.\n\n'
                  '`ipaddress.ip_address`는 IPv4와 IPv6 주소를 모두 읽어요. `address.packed`는 주소를 바이트로 담아요. 1바이트는 8비트예요.',
                  'bits 줄을 고쳐 주소의 바이트 수로 비트 수를 구하세요. 채점은 IPv4 주소로도 실행해요.',
                  n14, 'bits = len(address.packed)\n', 'bits = len(address.packed) * 8\n',
                  ['packed의 길이는 바이트 수예요. 8을 곱해야 비트 수예요.'],
                  ('IPv6 주소의 길이를 확인하는 문제예요.', '주소 비트 수가 16이에요. 바이트 수를 그대로 썼어요.',
                   '8을 곱해요.', 'IPv6 주소 비트 수는 128이에요. IPv4의 32비트보다 네 배 길죠.',
                   '조심하세요. 128을 그대로 적으면 IPv4 주소에서도 128이 나와요. 주소마다 길이를 계산해야 해요.'),
                  edit('bits = len(address.packed)', 'bits = len(address.packed) * 8'), 'len(address.packed) * 8',
                  '이 스텝의 실제 실수(128을 박아 두기)와 그 결과를 정확히 말해요.',
                  cases=[{'text': '192.0.2.10'}, {'text': 'fe80::1'}],
                  reject=[swap('bits = len(address.packed) * 8\n', 'bits = 128\n', 'Typing 128')],
                  accept=[swap('bits = len(address.packed) * 8\n', 'bits = address.max_prefixlen\n', 'max_prefixlen')]),
]
