"""核实直接源单与附件。"""
from base64 import b64decode
from collections import Counter
from io import BytesIO
from pathlib import PureWindowsPath
from zipfile import ZipFile, BadZipFile
from uuid import uuid4
import re
import sys
账=sys.modules.get("星瀚查账") or sys.modules["__main__"]
if not hasattr(账,"验证影像原件"):
    import 星瀚查账 as 账


def 接收格式(名,b):
    try:
        return 原格式(名,b)
    except ValueError:
        # 传输包已核对归属。损坏或加密的原始文件留给用户，避免连带丢失同包其他文件。
        ext=PureWindowsPath(名).suffix.lower()
        if ext in {".pdf",".jpg",".jpeg",".png",".bmp",".tif",".tiff",".docx",".xlsx",".pptx",".ofd"} and b and not b.lstrip().lower().startswith((b"<html",b"<!doctype")):
            return ext,None
        raise


def 解包(内容,保留原件=False):
    try:
        with ZipFile(BytesIO(内容)) as z:
            文件组 = [f for f in z.infolist() if not f.is_dir()]
            if not 文件组 or sum(f.file_size for f in 文件组)>1024**3:
                raise ValueError("文件包为空或解开后超过 1 GiB，请分批核对")
            结果 = []
            for f in 文件组:
                p = PureWindowsPath(f.filename)
                if p.anchor or ".." in p.parts or ":" in f.filename or f.flag_bits & 1:
                    raise ValueError("文件包含异常路径或加密条目")
                b = z.read(f)
                后缀, 页数 = (接收格式 if 保留原件 else 原格式)(f.filename,b)
                结果.append((f.filename,b,后缀,页数))
            return 结果
    except (BadZipFile, OSError, RuntimeError, EOFError) as e:
        raise ValueError("未取得可完整解压的源单文件包") from e


def 原格式(名, b):
    if not b or b.lstrip()[:50].lower().startswith((b'<html', b'<!doctype html')):
        raise ValueError("原件为空或返回网页")
    ext=PureWindowsPath(名).suffix.lower()
    if ext in {".zip",".rar",".7z"}:
        return ext,None
    try:
        return 账.验证影像原件(b, 允许办公文档=True)
    except ValueError:
        后缀 = PureWindowsPath(名).suffix.lower()
        if 后缀 in {".pdf",".png",".jpg",".jpeg",".tif",".tiff",".bmp",".ofd",".xlsx",".pptx",".docx"}:
            raise
        if not re.fullmatch(r"\.[a-z0-9]{1,12}",后缀) or 后缀 in {".exe",".bat",".cmd",".js",".ps1",".lnk",".vbs",".scr",".com",".hta",".msi",".url"}:
            后缀=".bin"
        return 后缀,None


def 核对文件组(应取,实收):
    return isinstance(应取,list) and Counter(应取)==Counter(实收)


def 收包(浏览,批号,索引,大小=None,*,带方式=False):
    kw=dict(批号=批号,索引=索引)
    信息={"大小":大小} if 大小 is not None else 浏览.辅助动作("关联附件","下载",超时=115,**kw)
    大小=信息["大小"]
    if type(大小) is not int or not 0<大小<=512*1024**2:
        raise ValueError("下载为空或超过 512 MiB")
    buf=bytearray()
    for i in range(0,大小,262144):
        b=b64decode(浏览.辅助动作("关联附件","分片",起点=i,**kw)["内容"],validate=True)
        if len(b)!=min(大小-i,262144):
            raise ValueError("分片不完整")
        buf.extend(b)
    return (bytes(buf),信息.get("单件") is True) if 带方式 else bytes(buf)


def 取关联附件(浏览,任务,输出目录,历史):
    批号=uuid4().hex
    from time import monotonic,sleep
    截止=monotonic()+25
    while True:
        信息=浏览.辅助动作("关联附件","读取",任务=任务,批号=批号,现有=getattr(浏览,"现有",False),超时=100)
        if not 信息.get("等待目标页"):
            break
        if monotonic()>=截止:
            raise ValueError("切回目标凭证页后未核实分录")
        sleep(.3)
    记录=[]
    信息['分项']=[]
    try:
        浏览.核实入库(信息)
        for 单 in [信息["凭证"],*信息["源单组"]]:
            期望=[(x["原名"],x["大小"]) for x in 单["附件"]]
            来源=单["类型"]+"_"+单["单号"]
            项=dict(类别="附件",来源=来源,状态="明确不存在" if 单["面板数"] else "待核实",
                   原因="" if 单["面板数"] else "未返回附件清单")
            信息["分项"].append(项)
            if not 期望 or not 任务.get("下载原件"):
                continue
            try:
                旧=历史.get(来源,[])
                from hashlib import sha256
                import json
                标识=sorted((x.get("标识") or "",x["原名"],x["大小"]) for x in 单["附件"])
                摘要=sha256(json.dumps([单["表单"],单["主键"],标识]).encode()).hexdigest()
                if 旧 and all(x[0] for x in 标识) and all(x.get("附件组")==摘要 for x in 旧) and 核对文件组(期望,[(x["原名"],x["大小"]) for x in 旧]):
                    记录.extend(浏览.复用(x) for x in 旧)
                    项.update(状态="已取得",原因="")
                    continue
                from 批量取件 import 重试
                内容,单件=重试(lambda:收包(浏览,批号,单["索引"],带方式=True))
                if len(期望)==1 and len(内容)==期望[0][1] and (单件 or not 内容.startswith(bytes.fromhex("504b0304")) or 期望[0][0].lower().endswith((".docx",".xlsx",".pptx",".ofd",".zip"))):
                    名=期望[0][0]
                    文件组=[(名,内容,*接收格式(名,内容))]
                else:
                    文件组=解包(内容,True)
                if not 核对文件组(期望,[(PureWindowsPath(x[0]).name,len(x[1])) for x in 文件组]):
                    raise ValueError("原名、数量或字节数不符")
                for 名,b,后缀,页数 in 文件组:
                    记录.append(浏览.存原件("附件",来源,PureWindowsPath(名).name,b,后缀,摘要))
                项.update(状态="已取得",原因="")
            except (OSError,ValueError,KeyError) as e:
                项.update(状态="未下载完整",原因="附件下载或清单核对失败")
                if isinstance(e,账.批次中断):
                    raise
                信息["缺口"].append(单["单号"]+" 取件失败 "+账.脱敏文本(str(e))[:120])
        if 任务.get("下载原件"):
            from 审批打印 import 打印和审批
            from contextlib import ExitStack
            with ExitStack() as 环境:
                for 单 in [信息["凭证"],*信息["源单组"]]:
                    打印和审批(浏览,批号,单,信息,环境)
        return {"专用结果":f'直接源单 {len(信息["源单组"])} 张，已取附件 {len(记录)} 份',
                "关联信息":信息,"原件清单":记录}
    finally:
        浏览.辅助动作("关联附件","释放",批号=批号)
