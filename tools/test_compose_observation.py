"""MQ가 남긴 내부 관찰 기록이 지금 떠 있는 컨테이너의 것인지 가리는 규칙을 확인한다."""
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('stream_check', ROOT / 'live/stream/check.py')
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)

CID = 'a1b2c3d4' * 8
STARTED = '2026-12-23T01:02:03.123456789Z'
PORT = 18080


class ComposeObservationTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / 'observation.json'

    def write(self, **changes):
        record = {'id': CID, 'started': STARTED, 'port': PORT, 'healthy': True, **changes}
        self.path.write_text(json.dumps(record), encoding='utf-8')

    def validate(self):
        return check.validate_observation(self.path, CID, STARTED, PORT)

    def assert_rejected(self):
        with self.assertRaises(RuntimeError) as caught:
            self.validate()
        self.assertRegex(str(caught.exception), '[가-힣]', '학생에게 보일 한국어 안내가 있어야 한다')

    def test_matching_healthy_observation_is_accepted(self):
        self.write()
        self.assertIsNone(self.validate())

    def test_missing_file_is_rejected(self):
        self.assertFalse(self.path.exists())
        self.assert_rejected()

    def test_malformed_content_is_rejected(self):
        cases = {
            'empty': b'',
            'truncated': b'{"id": "a1b2',
            'not utf-8': b'\xff\xfe\x00',
            'null': b'null',
            'list': b'[]',
            'string': b'"ok"',
        }
        for name, content in cases.items():
            with self.subTest(name):
                self.path.write_bytes(content)
                self.assert_rejected()

    def test_missing_key_is_rejected(self):
        record = {'id': CID, 'started': STARTED, 'port': PORT, 'healthy': True}
        for key in record:
            with self.subTest(key):
                partial = {k: v for k, v in record.items() if k != key}
                self.path.write_text(json.dumps(partial), encoding='utf-8')
                self.assert_rejected()

    def test_other_container_is_rejected(self):
        # 짧은 id는 앞부분이 같아도 전체 id가 아니므로 거절한다.
        for cid in ('f' * 64, CID[:12]):
            with self.subTest(cid):
                self.write(id=cid)
                self.assert_rejected()

    def test_observation_before_restart_is_rejected(self):
        # 같은 컨테이너를 다시 시작하면 id는 그대로이고 StartedAt만 바뀐다.
        self.write(started='2026-12-23T01:00:00.000000000Z')
        self.assert_rejected()

    def test_wrong_port_is_rejected(self):
        self.write(port=PORT + 1)
        self.assert_rejected()

    def test_unhealthy_is_rejected(self):
        # 문자열 "false"나 1을 참으로 받아들이면 안 된다.
        for healthy in (False, None, 'false', 1):
            with self.subTest(healthy=healthy):
                self.write(healthy=healthy)
                self.assert_rejected()


if __name__ == '__main__':
    unittest.main()
