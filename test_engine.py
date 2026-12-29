import tempfile
import threading
import unittest
import urllib.error
import urllib.request

from engine import make_server, safe_name


class TestQuickDrop(unittest.TestCase):
    def test_safe_name(self):
        self.assertEqual(safe_name("../../x.txt"), "x.txt")
        self.assertEqual(safe_name("..\\.."), "file")

    def test_upload_download_and_secret(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        server = make_server(temp.name, "127.0.0.1", 0)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        base = f"http://127.0.0.1:{server.server_address[1]}"
        url = f"{base}/{server.token}/"
        for data in (b"one", b"two"):
            urllib.request.urlopen(urllib.request.Request(
                url + "up/a.txt", data=data, method="PUT"))
        self.assertEqual(urllib.request.urlopen(url + "get/a.txt").read(), b"one")
        self.assertEqual((server.folder / "a (1).txt").read_bytes(), b"two")
        with self.assertRaises(urllib.error.HTTPError):
            urllib.request.urlopen(base + "/wrong/")


if __name__ == "__main__":
    unittest.main()
