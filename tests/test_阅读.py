import unittest
from 阅读件 import 正文起页,合成
class 测试(unittest.TestCase):
    def test_计划(self):
        assert 正文起页([1,2,4],2)==[3,4,6]
        assert 正文起页([],1)==[]
