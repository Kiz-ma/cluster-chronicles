$ndjsonPath = "k8s\logging\dashboards-export.ndjson"
$cmPath = "k8s\logging\kibana-dashboards-cm.yaml"

if (-Not (Test-Path $ndjsonPath)) {
    Write-Host "Error: $ndjsonPath not found!" -ForegroundColor Red
    Write-Host "Please export your dashboards from Kibana and save the file there."
    exit 1
}

$ndjson = Get-Content -Raw $ndjsonPath
$yaml = @"
apiVersion: v1
kind: ConfigMap
metadata:
  name: kibana-dashboards
  namespace: logging
data:
  dashboards.ndjson: |
"@

$ndjsonLines = $ndjson -split "`n"
foreach ($line in $ndjsonLines) {
    if ($line.Trim() -ne "") {
        $yaml += "`n    $line"
    }
}

Set-Content -Path $cmPath -Value $yaml
Write-Host "Successfully packaged $ndjsonPath into $cmPath!" -ForegroundColor Green
Write-Host "You can now run 'kubectl apply -f $cmPath' to update the cluster." -ForegroundColor Yellow
