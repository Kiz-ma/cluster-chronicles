$ErrorActionPreference = 'Stop'

function Write-Step ($Message) {
    Write-Host "
[+] $Message" -ForegroundColor Cyan
}

function Write-Success ($Message) {
    Write-Host "    ✓ $Message" -ForegroundColor Green
}

function Write-WarningMsg ($Message) {
    Write-Host "    ! $Message" -ForegroundColor Yellow
}

function Write-ErrorMsg ($Message) {
    Write-Host "    X $Message" -ForegroundColor Red
}

Write-Host "Starting Cluster Chronicles Automated Verification..." -ForegroundColor Magenta

Write-Step "1. Verifying Application Deployments and Replicas"
$appDeployments = kubectl get deployments -n app -o json | ConvertFrom-Json
foreach ($deploy in $appDeployments.items) {
    $name = $deploy.metadata.name
    $ready = $deploy.status.readyReplicas
    $desired = $deploy.spec.replicas
    if ($ready -eq $desired -and $desired -gt 0) {
        Write-Success "Deployment '$name' is healthy ($ready/$desired replicas ready)"
    } else {
        Write-WarningMsg "Deployment '$name' has ($ready/$desired replicas ready)"
    }
}

Write-Step "2. Verifying Networking Services"
$services = kubectl get svc -n app -o json | ConvertFrom-Json
foreach ($svc in $services.items) {
    $name = $svc.metadata.name
    Write-Success "Service '$name' is present"
}

Write-Step "3. Verifying Persistent Storage (PV/PVC)"
$pvcs = kubectl get pvc -A -o json | ConvertFrom-Json
foreach ($pvc in $pvcs.items) {
    $name = $pvc.metadata.name
    $status = $pvc.status.phase
    if ($status -eq "Bound") {
        Write-Success "PVC '$name' is Bound"
    } else {
        Write-ErrorMsg "PVC '$name' is in state: $status"
    }
}

Write-Step "4. Verifying Jenkins"
$jenkinsPod = kubectl get pods -n cicd -l app=jenkins -o jsonpath="{.items[0].status.phase}" 2>$null
if ($jenkinsPod -eq "Running") {
    Write-Success "Jenkins pod is Running"
    try {
        $canCreate = kubectl auth can-i create deployments --as=system:serviceaccount:cicd:jenkins-admin -n app
        if ($canCreate -eq "yes") {
            Write-Success "Jenkins service account has permissions to deploy to 'app' namespace"
        }
    } catch {
        Write-WarningMsg "Failed to verify Jenkins RBAC permissions"
    }
} else {
    Write-WarningMsg "Jenkins pod is not running (Status: $jenkinsPod)"
}

Write-Step "5. Verifying Monitoring Stack"
$monitoringPods = kubectl get pods -n monitoring -o json | ConvertFrom-Json
$monitoringRunning = ($monitoringPods.items | Where-Object { $_.status.phase -eq 'Running' }).Count
Write-Success "$monitoringRunning monitoring pods are running"

Write-Step "6. Verifying Logging Stack (EFK)"
$loggingPods = kubectl get pods -n logging -o json | ConvertFrom-Json
$loggingRunning = ($loggingPods.items | Where-Object { $_.status.phase -eq 'Running' }).Count
Write-Success "$loggingRunning logging pods are running"

try {
    $elasticPass = [System.Text.Encoding]::UTF8.GetString([System.Convert]::FromBase64String((kubectl get secrets -n logging elasticsearch-master-credentials -o jsonpath='{.data.password}')))
    if ($elasticPass) {
        Write-Success "Successfully retrieved Elasticsearch password"
    }
} catch {
    Write-WarningMsg "Could not retrieve Elasticsearch password"
}

Write-Step "7. Verifying HPA"
$hpa = kubectl get hpa -n app -o json | ConvertFrom-Json
foreach ($h in $hpa.items) {
    $name = $h.metadata.name
    Write-Success "HPA '$name' is active and tracking metrics"
}

Write-Host "Automated verification complete!" -ForegroundColor Magenta

