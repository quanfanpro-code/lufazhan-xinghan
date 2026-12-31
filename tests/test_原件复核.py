import unittest,os
from pathlib import Path
from uuid import uuid4
from unittest.mock import patch
from copy import deepcopy
from test_关联附件 import 打包
from 批量取件 import 一张,账
from 凭证进度 import 原件库
from 附件转换 import 文字页


class 桥:
    现有=True
    def __init__(self):
        self.pk="1"
        self.data={"可读.pdf":文字页("标题",["内容"]),"损坏.pdf":b"%PDF-bad"}
        self.uid="A"
        self.count=0

    def 辅助动作(self,k,m,**kw):
        if m=="读取":
            f=[dict(原名=x,大小=len(b),标识=self.uid+x) for x,b in self.data.items()]
            return dict(主键=self.pk,日期="2026-03-05",缺口=[],凭证=dict(附件=[],单号="00005",凭证=True,类型="记账凭证",面板数=1,索引=0,主键=self.pk,表单="gl_voucher"),
            源单组=[dict(索引=1,类型="报销",主键="55",单号="A",表单="type",凭证=False,附件=f,面板数=1)])
        if m=="预览":
            return dict(原因="不可预览")
        if m=="网页副本":
            raise ValueError("无可用网页字段")
        if m=="审批":
            return dict(节点=[])
        if m=="下载":
            self.count+=1
            self.b=打包(self.data)
            return dict(大小=len(self.b))
        if m=="分片":
            from base64 import b64encode
            return dict(内容=b64encode(self.b[kw["起点"]:kw["起点"]+262144]).decode())
        if m!="释放":
            raise AssertionError(m)


@unittest.skipUnless(os.getenv("XH_TEST_DIR"),"需隔离目录")
class 复核(unittest.TestCase):
    def setUp(self):
        d=Path(os.environ["XH_TEST_DIR"])/uuid4().hex
        self.桥=桥()
        t=dict(组织="甲",账簿="主",期间="2026年3期",凭证类型="记",凭证号="00005",附件="关联附件",下载原件=True,起日="2026-03-05",止日="2026-03-05")
        self.读=lambda:原件库(d,t,"http://example.invalid/ierp/")
    def test_坏件不连坐(self):
        一张(self.桥,self.读())
        self.assertEqual(len(self.读().文件),2)
    def test_同长度替换(self):
        self.桥.data={"a.txt":b"123"}
        一张(self.桥,self.读())
        一张(self.桥,self.读())
        self.assertEqual(self.桥.count,1)
        self.桥.data={"a.txt":b"456"}
        self.桥.uid="B"
        一张(self.桥,self.读())
        self.assertEqual(self.桥.count,2)
        self.assertEqual(len(self.读().文件),1)
    def test_换主键禁止落盘(self):
        self.桥.data={"a.txt":b"123"}
        一张(self.桥,self.读())
        self.桥.pk="99"
        self.桥.data={"b.txt":b"567"}
        with self.assertRaises(账.批次中断):
            一张(self.桥,self.读())
        self.assertEqual(len(self.读().文件),1)
