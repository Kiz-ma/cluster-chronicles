# Cluster Chronicles - Kubernetes Migration

Welcome to the newly modernized infrastructure for Cluster Chronicles! We have migrated from a traditional VM-based architecture to a highly scalable and robust Kubernetes environment.

## Setup Instructions

### Prerequisites
1. **Minikube** installed locally.
2. **kubectl** installed.
3. **Helm** installed.
4. **Docker** installed.

### 1. Start Minikube
```powershell
minikube start --cpus 4 --memory 8192
minikube addons enable ingress
minikube addons enable metrics-server
```

### 2. Run Minikube Tunnel (Important for Ingress)
In a **separate, new PowerShell terminal** (run as Administrator), keep this command running to allow localhost traffic to route to your Kubernetes Ingress:
```powershell
minikube tunnel
```

### 3. Build Docker Images
We will build images directly into Minikube's Docker daemon.
```powershell
minikube docker-env | Invoke-Expression
docker build -t frontend:latest ./app/frontend
docker build -t backend:latest ./app/backend
```

### 4. Deploy Application
```powershell
kubectl apply -f k8s/namespaces.yaml
kubectl apply -f k8s/app/
```

### 5. Deploy Monitoring and Logging (Helm)
Add Helm repos:
```powershell
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts
helm repo add elastic https://helm.elastic.co
helm repo update
```

Deploy the kube-prometheus-stack:
```powershell
helm install prometheus prometheus-community/kube-prometheus-stack -n monitoring
```

Deploy EFK Stack (Elasticsearch, Fluent-bit, Kibana):
```powershell
# Add the fluent repo for fluent-bit
helm repo add fluent https://fluent.github.io/helm-charts
helm repo update

# Install the EFK stack using the provided values file
helm install elasticsearch elastic/elasticsearch -n logging -f k8s/logging/elasticsearch-values.yaml
helm install kibana elastic/kibana -n logging -f k8s/logging/kibana-values.yaml
helm install fluent-bit fluent/fluent-bit -n logging -f k8s/logging/fluentbit-values.yaml

# Apply the ConfigMap and Job to automatically setup functional Kibana Dashboards
kubectl apply -f k8s/logging/kibana-dashboards-cm.yaml
kubectl apply -f k8s/logging/kibana-import-job.yaml
```

### 6. Deploy CI/CD (Jenkins)
```powershell
kubectl apply -f k8s/cicd/
```

**Initialize the Jenkins Pipeline:**
Because we are running Jenkins locally inside Minikube without webhooks, you must manually initialize the pipeline once deployed:
1. Get the Jenkins URL: `minikube service jenkins -n cicd --url`
2. Get the initial Admin password: `kubectl exec -it jenkins-0 -n cicd -- cat /var/jenkins_home/secrets/initialAdminPassword`
3. Log into Jenkins using the URL and password.
4. Click **New Item** on the left dashboard.
5. Enter `Cluster-Chronicles` as the item name and select **Pipeline**, then click OK.
6. Scroll down to the **Pipeline** section.
7. Change **Definition** to `Pipeline script from SCM`.
8. Change **SCM** to `Git`.
9. Enter your repository URL (e.g. `https://gitea.kood.tech/kenetjets/cluster-chronicles`).
   *(If the repository is private, click **Add** under Credentials, select **Jenkins**, and enter your GitHub PAT or SSH Key).*
10. Ensure the **Branch Specifier** is set to `*/main` (or whichever branch you are using).
11. Click **Save** and then **Build Now**. The pipeline will run, perform Trivy scans, and deploy the application!

**Setting up Git Authentication (For Private Repositories):**
If your repository is private, Jenkins needs permission to read it. The most secure way is using SSH Keys:
1. Open a terminal and generate a new key pair: `ssh-keygen -t ed25519 -C "jenkins-deployment"` (Press Enter to accept defaults, no password).
2. Open the newly created public key (usually `~/.ssh/id_ed25519.pub`) and copy the contents.
3. Log into your Gitea/GitHub account, go to **Settings -> SSH Keys**, and add the public key.
4. Open the private key (`~/.ssh/id_ed25519`) and copy the *entire* contents (including the `-----BEGIN` and `END-----` tags).
5. In Jenkins, when creating the Pipeline, click **Add** under Credentials -> Jenkins.
6. Set Kind to **SSH Username with private key**.
7. Enter your git username, select **Enter directly** for the private key, paste the contents, and click Add.
8. *Crucial:* Ensure your repository URL in Jenkins is set to the SSH format (e.g., `git@gitea...`) instead of the HTTPS format, and select your new credential!

### 7. Accessing the Services

Once everything is deployed, here is how you can access the various web interfaces and retrieve their securely auto-generated passwords:

**Frontend Application:**
```powershell
# Get the Minikube IP address
minikube ip
# Open that IP address in your web browser!
```

**Grafana (Monitoring Dashboards):**
```powershell
# 1. Port-forward to your local machine
kubectl port-forward svc/prometheus-grafana -n monitoring 3000:80

# 2. Get the auto-generated admin password (PowerShell)
[System.Text.Encoding]::UTF8.GetString([System.Convert]::FromBase64String((kubectl get secret --namespace monitoring prometheus-grafana -o jsonpath="{.data.admin-password}")))
```
*Login with username: `admin` and the password retrieved above at `http://localhost:3000`*

**Kibana (Logging Dashboards):**
```powershell
# 1. Port-forward to your local machine
kubectl port-forward svc/kibana-kibana -n logging 5601:5601

# 2. Get the auto-generated elastic user password (PowerShell)
[System.Text.Encoding]::UTF8.GetString([System.Convert]::FromBase64String((kubectl get secrets --namespace=logging elasticsearch-master-credentials -o jsonpath='{.data.password}')))
```
*Login with username: `elastic` and the password retrieved above at `http://localhost:5601`*

## Project Resources

*   `EXPLANATIONS.md`: Theoretical answers covering Kubernetes concepts.
*   `TESTING.md`: A step-by-step guide for verifying the cluster.
*   `Jenkinsfile`: The CI/CD pipeline definition for building and deploying to Kubernetes.
*   `scripts/Verify-Cluster.ps1`: Automated health-check script for the core infrastructure.

## Testing Guide

*Please refer to [TESTING.md](./TESTING.md) for step-by-step methods to test and verify all functional and software requirements, including deployments, networking, PVs, CI/CD, monitoring, logging, and alerting scenarios.*

---
*Migration successfully completed!*