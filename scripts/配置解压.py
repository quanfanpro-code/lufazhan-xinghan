"""核对官方发布的摘要后，仅展开到技能运行目录。"""
from urllib.request import urlopen
from hashlib import sha256
from pathlib import Path
from subprocess import run
from 展开压缩 import 组件


def 配置():
    if 组件():
        return
    d=Path(__file__).resolve().parents[1]/".runtime/7z"
    if (d/"7z.exe").exists():
        d=d.with_name("7z修复")
    d.mkdir(parents=True,exist_ok=True)
    for name,h in [("7zr.exe","62eaefc9b69b9e9946438f552ba465521988c10611ed5e703e6bbb15747f2beb"),
                   ("7z2607-x64.exe","8e060d5a418d7f546bfe731676c8eccf7955f529f17b15a33bf4059200c37e49")]:
        p=d/name
        if not p.exists():
            b=urlopen("https://github.com/ip7z/7zip/releases/download/26.07/"+name,timeout=45).read()
            if sha256(b).hexdigest()!=h:
                raise ValueError("解压组件校验未通过")
            with p.open("xb") as f:
                f.write(b)
        if sha256(p.read_bytes()).hexdigest()!=h:
            raise ValueError("本地组件摘要不符")
    run([str(d/"7zr.exe"),"e","-aos","7z2607-x64.exe","7z.exe","7z.dll","License.txt"],cwd=d,
        capture_output=True,check=True,creationflags=0x08000000)
    if not 组件():
        raise ValueError("解压组件未就绪")


if __name__=="__main__":
    配置()
