# One iteration of the naming loop for one package (default AoWEPACK.dpl):
#   build classes.json -> apply structs in Ghidra -> dump the package -> snapshot classes.json next to the dump
#   -> rebuild the field tables from the dump -> rebuild classes.json and engine-classes.md.
# GameDir defaults to the directory that tools\config.py names.
# Usage: .\tools\pipeline.ps1 [-Module AoWEPACK.dpl] [-Rtti data\rtti\AoWEPACK.dpl.txt] [-SkipGhidra]
param(
    [string]$Module = 'AoWEPACK.dpl',
    [string]$Rtti = '',
    [string]$GameDir = '',
    [switch]$SkipGhidra
)
$ErrorActionPreference = 'Stop'
$repo = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
$data = Join-Path $repo 'data'
$tools = Join-Path $repo 'tools'
if (-not $GameDir) {
    $GameDir = python (Join-Path $tools 'config.py') game
    if ($LASTEXITCODE) { throw 'the game directory is not set' }
}
if (-not $Rtti) { $Rtti = Join-Path $data "rtti\$Module.txt" }
$dump = Join-Path $data "decomp\$($Module -replace '\.dpl$|\.exe$','')-typed"
$tables = @((Join-Path $data 'persisted-fields.md'), (Join-Path $data 'persisted-fields-base.md'), (Join-Path $data 'field-names.md'), (Join-Path $data 'field-overrides.md'))
$classes = Join-Path $data 'classes.json'

python (Join-Path $tools 'build_classdb.py') $GameDir $classes @tables
if (-not $SkipGhidra) {
    & (Join-Path $tools 'ghidra\ghidra.ps1') -Process '*' -Script ApplyDelphiClasses.java -ScriptArgs @($classes) | Where-Object { $_ -match 'typed on|ERROR|could not' }
    if (Test-Path $dump) { Rename-Item $dump "$dump-prev-$(Get-Date -Format yyyyMMdd-HHmmss)" }
    & (Join-Path $tools 'ghidra\ghidra.ps1') -Process $Module -Script DecompileFunctions.java -ScriptArgs @($dump) | Where-Object { $_ -match 'decompiled|ERROR' }
}
Copy-Item $classes (Join-Path $dump 'classes.json') -Force
python (Join-Path $tools 'readwrite_table.py') $dump $tables[0]
python (Join-Path $tools 'field_names.py') $dump $tables[2]
python (Join-Path $tools 'build_classdb.py') $GameDir $classes @tables
python (Join-Path $tools 'class_layout.py') $Rtti $tables[0] $tables[2] (Join-Path (Join-Path $repo 'doc') 'engine-classes.md')
"indirect rows: " + ((Get-Content $tables[0]) | Where-Object { $_ -match 'indirect' }).Count
