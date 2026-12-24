# Wrapper for Ghidra headless runs against the aow project.
# Examples:
#   .\ghidra.ps1 -Process AoWEPACK.dpl -Script DecompileFunctions.java -ScriptArgs @('..\..\data\decomp\x', 'name:AoWE.TUnit.')
#   .\ghidra.ps1 -Import '<game dir>\Ilpack.dpl'
# The directories of Ghidra and of its projects default to the ones that tools\config.py names, and the JDK to JAVA_HOME.
# ($Args is reserved in PowerShell, hence the name ScriptArgs.)
param(
    [string]$Import,
    [string]$Process,
    [string]$Script,
    [string[]]$ScriptArgs = @(),
    [string]$PreScript,
    [switch]$Analyze,
    [string]$Project = 'aow',
    [string]$ProjectDir = '',
    [string]$Ghidra = '',
    [string]$Jdk = $env:JAVA_HOME
)
$scriptPath = Split-Path -Parent $MyInvocation.MyCommand.Path
$config = Join-Path (Split-Path -Parent $scriptPath) 'config.py'
if (-not $Ghidra) {
    $Ghidra = python $config ghidra
    if ($LASTEXITCODE) { throw 'the Ghidra directory is not set' }
}
if (-not $ProjectDir) {
    $ProjectDir = python $config ghidra_projects
    if ($LASTEXITCODE) { throw 'the directory of the Ghidra projects is not set' }
}
if ($Jdk) {
    $env:JAVA_HOME = $Jdk
    $env:PATH = "$Jdk\bin;$env:PATH"
}
$cmd = @($ProjectDir, $Project)
if ($Import) {
    $cmd += @('-import', $Import, '-processor', 'x86:LE:32:default', '-cspec', 'borlanddelphi')
    if (-not $PreScript) { $PreScript = 'CreateDelphiFunctions.java' }
} elseif ($Process) {
    $cmd += @('-process', $Process)
    if (-not $Analyze) { $cmd += '-noanalysis' }
}
$cmd += @('-scriptPath', $scriptPath)
if ($PreScript) { $cmd += @('-preScript', $PreScript) }
if ($Script) { $cmd += @('-postScript', $Script) + $ScriptArgs }
& "$Ghidra\support\analyzeHeadless.bat" @cmd 2>&1 |
    Where-Object { $_ -match 'ERROR|error:|Exception|> |REPORT' -and $_ -notmatch 'DecompileCallback|NoReturnFunctionAnalyzer' } |
    ForEach-Object { "$_" -replace '^INFO  ', '' -replace ' \(GhidraScript\)', '' -replace ' \(HeadlessAnalyzer\)', '' }
