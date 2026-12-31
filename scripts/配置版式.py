"""按需从 Maven Central 取 OFDRW 及运行依赖，不修改系统环境变量。"""
import hashlib,os,subprocess,shutil
from urllib.request import urlopen
from pathlib import Path
from zipfile import ZipFile
from io import BytesIO
from uuid import uuid4

根=Path(__file__).resolve().parents[1]/".runtime"
库=根/"ofd"
版本="2.5.5"


def java():
    a=Path(os.environ["ProgramFiles"])
    候选=[*a.glob("Eclipse Adoptium/jdk-*/bin/java.exe"),*a.glob("Java/jdk-*/bin/java.exe"),*根.glob("jdk-*/bin/java.exe")]
    if os.getenv("JAVA_HOME"):
        候选.insert(0,Path(os.environ["JAVA_HOME"])/"bin/java.exe")
    return next((p for p in 候选 if p.is_absolute() and ".workbuddy" not in str(p).lower() and
                 p.with_name("javac.exe").is_file() and p.is_file()),None)


def 已配置():
    return java() is not None and all(list(库.glob(k)) for k in (f"ofdrw-converter-{版本}.jar","ofdrw-reader-*.jar","pdfbox-*.jar","ofdrw-core-*.jar"))


def 配置():
    if 已配置():
        return
    if not java():
        raise ValueError("需配置 JDK 21")
    目录=根/uuid4().hex[:10]
    目录.mkdir(parents=True)
    m="apache-maven-3.9.11"
    u=f"https://repo.maven.apache.org/maven2/org/apache/maven/apache-maven/3.9.11/{m}-bin.zip"
    b=urlopen(u,timeout=90).read()
    if hashlib.sha512(b).hexdigest()!="03e2d65d4483a3396980629f260e25cac0d8b6f7f2791e4dc20bc83f9514db8d0f05b0479e699a5f34679250c49c8e52e961262ded468a20de0be254d8207076":
        raise ValueError("Maven 校验未通过")
    with ZipFile(BytesIO(b)) as z:
        z.extractall(目录)
    pom=目录/"pom.xml"
    with pom.open("x",encoding="utf8") as f:
        f.write(f"""<project><modelVersion>4.0.0</modelVersion><groupId>local</groupId>
<artifactId>reader</artifactId><version>1</version><dependencies><dependency><groupId>org.ofdrw</groupId>
<artifactId>ofdrw-converter</artifactId><version>{版本}</version></dependency></dependencies></project>""")
    home=目录/m
    subprocess.run([str(java()),"-cp",str(home/"boot/*"),f"-Dmaven.home={home}",
        f"-Dmaven.multiModuleProjectDirectory={目录}",f"-Dclassworlds.conf={home}/bin/m2.conf",
        "org.codehaus.plexus.classworlds.launcher.Launcher","-q","-B","-C",f"-Dmaven.repo.local={根}/repo",
        "org.apache.maven.plugins:maven-dependency-plugin:3.8.1:copy-dependencies","-DincludeScope=runtime",
        f"-DoutputDirectory={目录}/deps"],cwd=目录,check=True,timeout=420,creationflags=0x08000000)
    库.mkdir(exist_ok=True)
    for jar in (目录/"deps").glob("*.jar"):
        if not (库/jar.name).exists():
            shutil.copyfile(jar,库/jar.name)
    if not 已配置():
        raise ValueError("版式组件复检未通过")


if __name__=="__main__":
    配置()
    print("OFD 组件已就绪")
