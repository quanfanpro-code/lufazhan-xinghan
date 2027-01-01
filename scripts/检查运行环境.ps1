param([switch]$仅检查,[switch]$补齐,[switch]$离线)
$OutputEncoding = [Console]::OutputEncoding = [Text.Encoding]::UTF8
$ErrorActionPreference='Stop'
$root=Split-Path -Parent $PSScriptRoot
$spec=Get-Content -LiteralPath "$PSScriptRoot\运行依赖.json" -Raw -Encoding UTF8 | ConvertFrom-Json
$winget="$env:LOCALAPPDATA\Microsoft\WindowsApps\winget.exe"
$auto=$补齐 -and !$仅检查 -and !$离线
function Find-InstalledFile($paths){
    foreach($p in $paths){
        if($p -and !$p.Contains('.workbuddy') -and (Test-Path -LiteralPath $p -PathType Leaf)){return $p}
    }
}
function Install-RequiredProgram($key){
    if($auto -and (Test-Path -LiteralPath $winget)){
        & $winget install --id $spec.$key --exact --silent --disable-interactivity --source winget 2>&1 | Out-Null
    }
}
$core=@()
$opt=@()
$manual=@()
$python=Find-InstalledFile @("$env:LOCALAPPDATA\Programs\Python\Python314\python.exe","$env:ProgramFiles\Python314\python.exe")
if(!$python -and $auto){
    Install-RequiredProgram 'Python'
    # 重新检查后，同次补好依赖。
    $python=Find-InstalledFile @("$env:LOCALAPPDATA\Programs\Python\Python314\python.exe","$env:ProgramFiles\Python314\python.exe")
}
if(!$python){ $core+='Python 3.14'}
else{
    $modules=@($spec.模块.PSObject.Properties.Name)
    $code="import importlib,sys
for m in sys.argv[1:]:
 try: importlib.import_module(m)
 except Exception: print(m)"
    $missing=@(& $python -B -c $code @modules)
    if($LASTEXITCODE -ne 0){$core+='Python 启动失败'}
    foreach($m in $missing){
        if($m -in @('win32com','playwright.sync_api')){$opt+=$m}else{$core+=$m}
        if($auto){& $python -m pip install --disable-pip-version-check $spec.模块.$m | Out-Null}
    }
    $ofd=& $python -B -c "import sys;sys.path.insert(0,sys.argv[1]);import 配置版式 as x;print(int(bool(x.java())),int(x.已配置()))" $PSScriptRoot
    if($ofd -eq '0 0'){Install-RequiredProgram 'JDK'; $opt+='JDK 21'}
    if($ofd -ne '1 1'){
        $opt+='OFDRW'
        if($auto){& $python -B "$PSScriptRoot\配置版式.py" | Out-Null}
    }
}
foreach($name in @('Word','Excel','PowerPoint')){
    if(![Type]::GetTypeFromProgID("$name.Application") -and !(Test-Path -LiteralPath "$env:ProgramFiles\LibreOffice\program\soffice.exe")){$opt+=$name}
}
if(!(Test-Path -LiteralPath "$env:WINDIR\Fonts\msyh.ttc")){$manual+='请启用 Windows 微软雅黑中文字体'}
if(!$离线){
    $node=Find-InstalledFile @("$env:ProgramFiles\nodejs\node.exe","$env:LOCALAPPDATA\Programs\nodejs\node.exe")
    if(!$node -and $auto){
        Install-RequiredProgram 'Node'
        # 重新检查后，同次补好依赖。
        $node=Find-InstalledFile @("$env:ProgramFiles\nodejs\node.exe","$env:LOCALAPPDATA\Programs\nodejs\node.exe")
    }
    if(!$node){ $core+='Node.js'}
    else{
        $cli=Find-InstalledFile @("$root\node_modules\@jackwener\opencli\dist\src\main.js","$env:APPDATA\npm\node_modules\@jackwener\opencli\dist\src\main.js")
        if(!$cli){
            $core+='OpenCLI'
            $npm=Join-Path (Split-Path $node) 'node_modules\npm\bin\npm-cli.js'
            if($auto -and (Test-Path -LiteralPath $npm)){& $node $npm install --prefix $root --no-save --no-package-lock $spec.OpenCLI | Out-Null}
        }else{
            try{
                $profiles=(& $node $cli profile list | Out-String | ConvertFrom-Json).data.profiles
                if(!($profiles | Where-Object connected)){$manual+='请启用已登录浏览器中的 OpenCLI 扩展'}
            }catch{$manual+='OpenCLI 连接状态无法确认'}
        }
    }
}
if($auto){
    & "$PSScriptRoot\检查运行环境.ps1" -仅检查 -离线:$离线
    return
}
[ordered]@{核心缺项=$core;可选缺项=$opt;需人工处理=$manual;Python=$python;Node=$node;OpenCLI=$cli} | ConvertTo-Json -Compress
