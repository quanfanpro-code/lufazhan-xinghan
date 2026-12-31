import unittest,os,struct,zlib,subprocess
from pathlib import Path
from uuid import uuid4
from 展开压缩 import 展开附件,组件


def 样本():
    def 块(t,f,v):
        b=struct.pack("<BHH",t,f,len(v)+7)+v
        return struct.pack("<H",zlib.crc32(b)&65535)+b
    data=b"12345"
    文件头=struct.pack("<IIBIIBBHI",5,5,2,zlib.crc32(data),0,20,48,5,32)+b"a.txt"
    return b"Rar!\x1a\x07\x00"+块(115,0,bytes(6))+块(116,32768,文件头)+data+块(123,16384,b"")


@unittest.skipUnless(os.getenv("XH_TEST_DIR") and 组件(),"仅在指定的已配备组件的隔离环境运行")
class 压缩测试(unittest.TestCase):
    def test_实际多层(self):
        d=Path(os.environ["XH_TEST_DIR"])/uuid4().hex[:8]
        d.mkdir()
        with (d/"b.rar").open("xb") as f:
            f.write(样本())
        subprocess.run([str(组件()),"a","a.7z","b.rar"],cwd=d,capture_output=True,check=True)
        res,e=展开附件("a.7z",(d/"a.7z").read_bytes(),d)
        self.assertEqual(e,[])
        self.assertEqual(res,[("a.7z/b.rar/a.txt",b"12345")])
