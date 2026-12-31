"""所有压缩成员只经内存读取，不采用成员名写盘。"""
from pathlib import Path,PureWindowsPath
from io import BytesIO
from zipfile import ZipFile
import os,subprocess,stat
from uuid import uuid4

压缩={".zip",".rar",".7z"}
上限=512*1024**2


def 组件():
    目录=Path(__file__).resolve().parents[1]/".runtime"
    for p in [Path(os.environ["ProgramFiles"])/"7-Zip/7z.exe",目录/"7z/7z.exe",目录/"7z修复/7z.exe"]:
        if not p.is_file():
            continue
        try:
            info=subprocess.run([str(p),"i"],capture_output=True,timeout=8,creationflags=0x08000000)
            if info.returncode==0 and b"Rar" in info.stdout and b"7z" in info.stdout:
                return p
        except (OSError,subprocess.TimeoutExpired):
            continue
    return None


def 读外包(后缀,b,工作):
    签名={".rar":(b"Rar!\x1a\x07\x00",b"Rar!\x1a\x07\x01\x00"),".7z":(b"7z\xbc\xaf\x27\x1c",)}
    if not b.startswith(签名[后缀]):
        raise ValueError("压缩包标识与扩展名不符")
    if not 工作:
        raise ValueError("缺少转换缓存位置")
    exe=组件()
    if not exe:
        from 配置解压 import 配置
        try:
            配置()
            exe=组件()
        except Exception as e:
            raise ValueError("解压组件自动配置失败，已保留原包，可稍后仅整理") from e
        if not exe:
            raise ValueError("解压组件配置后复检失败")
    p=工作/(uuid4().hex+后缀)
    with p.open("xb") as f:
        f.write(b)
    def 运行(动作,*args):
        return subprocess.run([str(exe),动作,"-so","-sccUTF-8","-p-","-spd","--",str(p),*args],
            capture_output=True,timeout=60,check=True,creationflags=0x08000000).stdout
    数据=subprocess.run([str(exe),"l","-slt","-ba","-sccUTF-8","-p-","--",str(p)],
          capture_output=True,timeout=20,check=True,creationflags=0x08000000).stdout.decode().replace("\r","")
    for 段 in 数据.strip().split("\n\n"):
        d=dict(x.split(" = ",1) for x in 段.splitlines() if " = " in x)
        if d.get("Folder")=="+" or d.get("Attributes","").startswith("D"):
            continue
        if d.get("Encrypted")=="+" or any("Link" in k for k in d):
            raise ValueError("加密或链接成员")
        yield d["Path"],int(d["Size"]),lambda:运行("e",d["Path"])


def 展开附件(原名,内容,工作=None):
    结果,错误=[],[]
    余量,总数=上限,0
    def 成员(名,b):
        ext=Path(名).suffix.lower()
        if ext==".zip":
            with ZipFile(BytesIO(b)) as z:
                for f in z.infolist():
                    if not f.is_dir():
                        if f.flag_bits&1 or stat.S_ISLNK(f.external_attr>>16):
                            错误.append(名+" 加密或链接成员 "+f.filename)
                            continue
                        yield f.filename,f.file_size,lambda:z.read(f)
        else:
            yield from 读外包(ext,b,工作)
    def 读(名,b,深):
        nonlocal 余量,总数
        if Path(名).suffix.lower() not in 压缩:
            结果.append((名,b))
            return
        if 深>=5:
            错误.append(名+" 嵌套超过五层")
            return
        try:
            有文件=False
            for x,n,取 in 成员(名,b):
                有文件=True
                总数+=1
                p=PureWindowsPath(x)
                if p.anchor or ".." in p.parts or ":" in x or not p.name or "\n" in x:
                    错误.append(名+" 异常路径 "+x)
                    continue
                if n<0 or n>余量 or 总数>2000:
                    raise ValueError("超过解包总量或成员数限制")
                余量-=n
                try:
                    b2=取()
                    if len(b2)!=n:
                        raise ValueError("成员长度不符")
                    读(名+"/"+x,b2,深+1)
                except Exception:
                    错误.append(名+"/"+x+" 无法读取")
            if not 有文件:
                错误.append(名+" 无可用成员")
        except Exception as e:
            错误.append(名+" "+(str(e) if isinstance(e,ValueError) else "压缩包损坏、加密或组件不可用"))
    读(原名,内容,0)
    return 结果,错误
