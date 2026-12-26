from pathlib import Path
import shutil
import tempfile
import unittest
from pipeline import *

class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.w=Path(self.tmp.name)
    def test_bad_version(self):
        with self.assertRaises(ValueError): build("../bad",self.w)
    def test_deterministic(self):
        a=build("1.2.3",self.w/"a");b=build("1.2.3",self.w/"b")
        self.assertEqual(digest(a),digest(b))
    def test_fail_guard(self):
        src=self.w/"src";src.mkdir()
        shutil.copyfile(ROOT/"service.py",src/"service.py")
        (src/"test_service.py").write_text("import unittest\nclass F(unittest.TestCase):\n def test_bad(self): self.fail('intentional')\n")
        with self.assertRaises(subprocess.CalledProcessError):build("1.2.3",self.w/"dist",src)
        self.assertFalse((self.w/"dist").exists())
    def test_package_and_deploy(self):
        build("1.2.3",self.w)
        self.assertEqual(deploy(self.w,"1.2.3"),{"status":"ok","version":"1.2.3"})
        self.assertEqual(current(self.w)["version"],"1.2.3")
    def test_corrupt_preserves_current(self):
        result=drill()
        self.assertTrue(result["corrupted_release_rejected"])
        self.assertEqual(result["active_after_rejection"]["version"],"1.1.0")
        self.assertEqual(result["rollback"]["version"],"1.0.0")
    def test_no_overwrite(self):
        build("1.2.3",self.w)
        with self.assertRaises(FileExistsError):build("1.2.3",self.w)

if __name__=="__main__":unittest.main()
