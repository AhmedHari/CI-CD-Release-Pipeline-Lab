import unittest
import service

class ServiceTests(unittest.TestCase):
    def test_status(self): self.assertEqual(service.health()["status"],"ok")
    def test_version(self): self.assertEqual(service.health()["version"],service.VERSION)
    def test_custom_version(self): self.assertEqual(service.health("2.0.0")["version"],"2.0.0")

if __name__=="__main__":unittest.main()
