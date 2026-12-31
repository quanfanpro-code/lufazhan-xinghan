import os,unittest
from test_原件复核 import 桥
from 凭证进度 import 原件库
from uuid import uuid4
from pathlib import Path
from 批量取件 import 一张,账
from 归档凭证附件 import 归档凭证
from 断点恢复 import 恢复


@unittest.skipUnless(os.getenv("XH_TEST_DIR"),"需隔离位置")
class 恢复核对(unittest.TestCase):
    def setUp(self):
        self.d=Path(os.environ["XH_TEST_DIR"])/uuid4().hex
        self.t=dict(组织="甲",账簿="主",期间="2026年3期",凭证类型="记",凭证号="00005",附件="关联附件",下载原件=True,起日="2026-03-05",止日="2026-03-05")
        self.读=lambda:原件库(self.d,self.t,"http://example.invalid/ierp/")
    def test_截断(self):
        k=self.读()
        k.开始(dict(主键="1",日期="2026-03-05"))
        with (k.目录/"9999999999999999999.json").open("xb") as f:
            f.write(b'{"')
        self.assertTrue(self.读().警告)
    def test_从包恢复(self):
        k=self.读()
        s=桥()
        s.data.pop("损坏.pdf")
        一张(s,k)
        r=归档凭证(self.t,list(k.文件.values()),self.d,k.目录)
        k.记("结果",dict(r,下载状态="已下载完整",范围=self.t))
        from unittest.mock import patch
        import 凭证进度
        old=凭证进度.文件有效
        with patch("凭证进度.文件有效",side_effect=lambda p,h:False if p.parent==k.目录 else old(p,h)):
            q=self.读()
        self.assertEqual(恢复(q,True),"跳过")
    def test_跨批次目录(self):
        from 批量取件 import 核对目录
        self.读().记("计划",{})
        t=dict(self.t,账簿="副")
        核对目录(self.d,[t])
        self.assertTrue(t.get("文件名含账簿"))
