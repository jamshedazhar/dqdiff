param(
    [string]$Filter = ""
)

$ErrorActionPreference = "Stop"
$containers = @(
    "dqdiff-it-postgres",
    "dqdiff-it-mysql",
    "dqdiff-it-mssql",
    "dqdiff-it-oracle"
)

function Remove-DqdiffContainers {
    foreach ($name in $containers) {
        podman rm -f $name 2>$null | Out-Null
    }
    podman volume prune -f | Out-Null
}

try {
    Remove-DqdiffContainers
    $env:DQDIFF_REAL_DB = "1"
    $arguments = @("run", "pytest", "tests/integration/test_real_databases.py", "-q", "-m", "real_db")
    if ($Filter -ne "") {
        $arguments += @("-k", $Filter)
    }
    & uv @arguments
    if ($LASTEXITCODE -ne 0) {
        throw "real database validation failed"
    }
}
finally {
    Remove-DqdiffContainers
    $remaining = podman ps -a --format "{{.Names}}" | Select-String -Pattern "dqdiff-it-"
    if ($remaining) {
        throw "dqdiff test containers were not removed: $remaining"
    }
}
