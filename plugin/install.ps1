<#
.SYNOPSIS
  Install agent-kit for a coding agent (Windows wrapper).

.DESCRIPTION
  Runs plugin\install.py, the cross-platform installer, with the same
  parameters. For claude it junctions <SkillsDir>\agent-kit to this plugin
  folder and imports the kit's rules into ~\.claude\CLAUDE.md. For codex,
  cursor, pi and vibe it links the core skills into that agent's skills
  folder, writes the rules into its global AGENTS.md and merges the kit's
  hooks where the agent has them. Idempotent.

.PARAMETER Agent
  claude (default), codex, cursor, pi or vibe.

.PARAMETER SkillsDir
  Where the agent looks for skills. Default: ~\.claude\skills for claude,
  ~\.pi\agent\skills for pi, ~\.agents\skills for the others.

.PARAMETER Extra
  Extra skills to link as well (see install.py --extra list).

.PARAMETER Home
  The home folder every default is built from. Default: ~
#>
param(
  [ValidateSet("claude", "codex", "cursor", "pi", "vibe")][string]$Agent = "claude",
  [string]$SkillsDir,
  [string[]]$Extra,
  [Alias("Home")][string]$HomeDir
)

if (-not (Get-Command python -ErrorAction SilentlyContinue)) {
  Write-Host "ERROR: python not found on PATH; install Python 3.11+."
  exit 1
}
$arguments = @((Join-Path $PSScriptRoot "install.py"), "--agent", $Agent)
if ($HomeDir) { $arguments += @("--home", $HomeDir) }
if ($SkillsDir) { $arguments += @("--skills-dir", $SkillsDir) }
foreach ($name in $Extra) { $arguments += @("--extra", $name) }
& python @arguments
exit $LASTEXITCODE
