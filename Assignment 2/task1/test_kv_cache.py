import unittest

from kv_cache import bytes_per_token, kv_cache_bytes, to_mib, within_10_percent


class TestKvCache(unittest.TestCase):
    def test_bytes_per_token(self):
        self.assertEqual(bytes_per_token(), 57344)

    def test_8k(self):
        self.assertEqual(to_mib(kv_cache_bytes(8192)), 448)

    def test_32k(self):
        self.assertEqual(to_mib(kv_cache_bytes(32768)), 1792)

    def test_32k_is_four_times_8k(self):
        self.assertEqual(kv_cache_bytes(32768), 4 * kv_cache_bytes(8192))

    def test_within_10_percent(self):
        self.assertTrue(within_10_percent(448, 470))
        self.assertFalse(within_10_percent(448, 600))


if __name__ == "__main__":
    unittest.main()
