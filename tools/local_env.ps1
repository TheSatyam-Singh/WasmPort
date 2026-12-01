# Dot-sourced by play_local.ps1, play_native.ps1 and update_prebuilt.ps1: the gitignored `.env` that
# tools/local_env.py writes supplies GTA6_GAME_DIR / PLAYGTA6_EXE when no parameter or environment variable does.
# Explicit parameters and environment variables always win; nothing here creates or writes files.

# Value of one KEY=value line in <Repo>\.env ('' when the file or key is absent).
function Get-Pg6DotEnvValue {
    param([Parameter(Mandatory = $true)][string]$Repo, [Parameter(Mandatory = $true)][string]$Key)
    $file = Join-Path $Repo ".env"
    if (-not (Test-Path -LiteralPath $file -PathType Leaf)) { return "" }
    $pattern = "^\s*" + [regex]::Escape($Key) + "\s*=\s*(.*)$"
    foreach ($line in Get-Content -LiteralPath $file -ErrorAction SilentlyContinue) {
        if ($line -match $pattern) {
            $value = $Matches[1].Trim()
            if ($value.Length -ge 2 -and (($value[0] -eq '"' -and $value[-1] -eq '"') -or ($value[0] -eq "'" -and $value[-1] -eq "'"))) {
                $value = $value.Substring(1, $value.Length - 2)
            }
            return $value.Trim()
        }
    }
    return ""
}

# -GameDir / GTA6_GAME_DIR, else GTA6_GAME_DIR from .env (relative values resolve against the repo).
function Resolve-Pg6GameDir {
    param([string]$Repo, [string]$GameDir)
    if ($GameDir) { return $GameDir }
    $value = Get-Pg6DotEnvValue -Repo $Repo -Key "GTA6_GAME_DIR"
    if (-not $value) { return "" }
    if (-not [System.IO.Path]::IsPathRooted($value)) { $value = Join-Path $Repo $value }
    return $value
}

# -Exe / PLAYGTA6_EXE, else PLAYGTA6_EXE from .env, else the only *.exe in the game folder ('' when ambiguous).
function Resolve-Pg6GameExe {
    param([string]$Repo, [string]$Exe, [string]$GameDir)
    if ($Exe) { return $Exe }
    $value = Get-Pg6DotEnvValue -Repo $Repo -Key "PLAYGTA6_EXE"
    if ($value) {
        if (-not [System.IO.Path]::IsPathRooted($value)) { $value = Join-Path $Repo $value }
        return $value
    }
    if ($GameDir -and (Test-Path -LiteralPath $GameDir -PathType Container)) {
        $found = @(Get-ChildItem -LiteralPath $GameDir -Filter *.exe -File -ErrorAction SilentlyContinue)
        if ($found.Count -eq 1) { return $found[0].FullName }
    }
    return ""
}
