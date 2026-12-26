<#
Install godot-agent-skills for your AI agent(s) on Windows.
  .\install\install.ps1 [-Agent claude,agents,codex,opencode,gemini,copilot,cursor,all]
                        [-Scope user|project] [-Project DIR] [-Link] [-Uninstall] [-Skills a,b]
Defaults: -Agent claude,agents  -Scope user  (copies; -Link makes junctions, no admin needed)
"agents" = ~/.agents/skills, read by Codex, OpenCode, Gemini CLI, GitHub Copilot and Cursor.
#>
param(
    [string[]]$Agent = @("claude", "agents"),
    [ValidateSet("user", "project")][string]$Scope = "user",
    [string]$Project = (Get-Location).Path,
    [switch]$Link,
    [switch]$Uninstall,
    [string[]]$Skills = @()
)
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
# skills removed or merged in 2.0: cleaned up on a full install or uninstall
$Retired = @("godot-xr", "godot-3d-rendering", "godot-3d-gameplay", "godot-editor-tooling", "godot-export-ci", "godot-mobile-web")
# "a,b" arrives as one string when called through powershell -File (the npm CLI does that)
$Agent = @($Agent | ForEach-Object { $_ -split "," } | Where-Object { $_ })
$Skills = @($Skills | ForEach-Object { $_ -split "," } | Where-Object { $_ })
# folders without a SKILL.md are leftovers (e.g. __pycache__ of a removed skill), not skills
$Source = @(Get-ChildItem -Directory (Join-Path $Root "skills") | Where-Object { Test-Path (Join-Path $_.FullName "SKILL.md") })
$Unknown = @($Skills | Where-Object { $Source.Name -notcontains $_ })
if ($Unknown.Count) { throw "unknown skill $($Unknown -join ', ')" }
if ($PSBoundParameters.ContainsKey("Project")) { $Scope = "project" }
if ($Agent -contains "all") { $Agent = @("claude", "agents", "opencode", "gemini", "copilot", "cursor") }

function Remove-SkillDir([string]$path) {
    if (Test-Path $path) {
        $item = Get-Item $path -Force
        if ($item.LinkType) { $item.Delete() } else { Remove-Item -Recurse -Force $path }
    }
}

function Get-Target([string]$a) {
    $u = $HOME; $p = $Project
    $map = @{
        "claude:user" = "$u\.claude\skills";            "claude:project" = "$p\.claude\skills"
        "agents:user" = "$u\.agents\skills";            "agents:project" = "$p\.agents\skills"
        "codex:user" = "$u\.agents\skills";             "codex:project" = "$p\.agents\skills"
        "opencode:user" = "$u\.config\opencode\skills"; "opencode:project" = "$p\.opencode\skills"
        "gemini:user" = "$u\.gemini\skills";            "gemini:project" = "$p\.gemini\skills"
        "copilot:user" = "$u\.copilot\skills";          "copilot:project" = "$p\.github\skills"
        "cursor:user" = "$u\.cursor\skills";            "cursor:project" = "$p\.cursor\skills"
    }
    $k = "${a}:$Scope"
    if (-not $map.ContainsKey($k)) { throw "unknown agent $a" }
    return $map[$k]
}

foreach ($a in $Agent) {
    $dst = Get-Target $a
    if (-not $Uninstall) { New-Item -ItemType Directory -Force $dst | Out-Null }
    $n = 0
    if (-not $Skills.Count) { foreach ($old in $Retired) { Remove-SkillDir (Join-Path $dst $old) } }
    foreach ($s in $Source) {
        if ($Skills.Count -and -not ($Skills -contains $s.Name)) { continue }
        $target = Join-Path $dst $s.Name
        Remove-SkillDir $target
        if (-not $Uninstall) {
            if ($Link) { New-Item -ItemType Junction -Path $target -Target $s.FullName | Out-Null }
            else {
                Copy-Item -Recurse $s.FullName $target
                Get-ChildItem -Recurse -Directory -Force $target -Filter "__pycache__" | Remove-Item -Recurse -Force
            }
        }
        $n++
    }
    $verb = if ($Uninstall) { "removed" } else { "installed" }
    Write-Output "$verb $n skills -> $dst ($a)"
}
