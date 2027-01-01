$OutputEncoding = [Console]::OutputEncoding = [Text.Encoding]::UTF8
$ErrorActionPreference='Stop'
# 本地操作不启动浏览器、不查配置、不安装依赖。
$argv=@($args)
$offline=($argv.Count -eq 0 -or [bool]($argv | Where-Object { $_ -in @('--仅核验','--仅整理','--仅打包','--核验交付包','--列功能','--help','-h') }))
if($offline){
    $check=& "$PSScriptRoot\检查运行环境.ps1" -仅检查 -离线
}else{
    $check=& "$PSScriptRoot\检查运行环境.ps1" -补齐
}
$envInfo=$check | ConvertFrom-Json
if(!$envInfo.Python -or $envInfo.核心缺项.Count){
    throw ("运行环境仍缺少 "+($envInfo.核心缺项 -join '、'))
}
$env:PYTHONUTF8='1'
& $envInfo.Python -B "$PSScriptRoot\星瀚查账.py" @argv
exit $LASTEXITCODE
