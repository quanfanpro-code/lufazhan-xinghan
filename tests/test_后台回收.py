import os
import unittest
from unittest.mock import Mock,patch
from 星瀚查账 import 会话,批次中断,浏览器通信异常

class 后台回收(unittest.TestCase):
    def setUp(self):
        self.s=会话("http://example.invalid/ierp/","test")
        self.s.自有标签=["owned"]
        self.s.列表页="owned"
        self.s.页="owned"
        self.状态=dict(daemonRunning=True,extensionConnected=True,contextId="test",sessions=[])

    def test_检查不排入窗口队列(self):
        self.s._执行浏览器命令=Mock(return_value=self.状态)
        self.s.验连接()
        self.assertEqual(self.s._执行浏览器命令.call_args.args[0][-2:],["session","list"])

    def test_连接已断(self):
        self.s._执行浏览器命令=Mock(return_value=self.状态|dict(extensionConnected=False))
        with self.assertRaises(浏览器通信异常):
            self.s.验连接()

    def test_不强制关闭(self):
        with patch.dict(os.environ,OPENCLI_CLOSE_OWNED_TAB="1"),patch("星瀚查账.run",return_value=Mock(stdout='{"ok":true,"data":{}}')) as 调用:
            self.s.浏览器("close")
            self.assertNotIn("OPENCLI_CLOSE_OWNED_TAB",调用.call_args.kwargs["env"])

    def test_释放后仍占用(self):
        self.状态["sessions"]=[{"session":self.s.前缀[2],"surface":"browser","ownership":"owned"}]
        self.s._执行浏览器命令=Mock(return_value=self.状态)
        with self.assertRaisesRegex(ValueError,"未确认"):
            self.s.关闭()
        self.assertEqual(sum(c.args[0][-1]=="close" for c in self.s._执行浏览器命令.call_args_list),1)

    def test_遇到上次回收卡住(self):
        self.状态["sessions"]=[{"session":"xinghan-012345abcdef","surface":"browser","ownership":"owned","tabs":[{"url":self.s.入口+"index.html"}]}]
        self.s._执行浏览器命令=Mock(side_effect=[self.状态,批次中断("SESSION_BUSY")])
        with self.assertRaisesRegex(批次中断,"SESSION_BUSY"):
            self.s.验连接()
