# Kubernetes Concepts Explained (Simply)

This document breaks down the core concepts of Kubernetes required for our migration project. It is written in plain English, using analogies to help you understand *why* we use these components and *how* they work together.

---

## 1. The Core Architecture (The Brains and the Brawn)

Think of a Kubernetes cluster as a highly organized factory. It has a "Control Plane" (management) and "Worker Nodes" (the factory floor).

### The Control Plane (Management)
*   **API Server:** This is the front desk of the factory. Whether it's you typing a `kubectl` command or an internal system making a request, *everything* goes through the API server. It checks if the request is valid and allowed.
*   **etcd (pronounced et-see-dee):** This is the factory's master ledger or database. It stores the exact state of everything in the cluster. If the cluster crashes, Kubernetes uses `etcd`'s memory to rebuild exactly what was running. 
*   **Controller Manager:** Think of this as the floor manager. It constantly watches what *is* happening versus what is *supposed* to happen (the desired state stored in `etcd`). If a machine dies and we lose 2 apps, the controller manager notices the mismatch and orders new ones to be started.
*   **Scheduler:** This is the dispatcher. When you ask to run a new app (a Pod), the Scheduler looks at all the available worker machines, checks their available memory/CPU, and assigns the app to the best fit.

### The Worker Nodes (The Factory Floor)
*   **kubelet:** This is the foreman living on every single worker machine. It takes orders from the API Server and makes sure the actual containers (like Docker) are running healthily on its specific machine.

---

## 2. Kubernetes vs. Traditional VMs

Why did we move away from our old Virtual Machines?

**The Benefits of Kubernetes:**
*   **Self-Healing:** In our old VM setup, if the backend app crashed, someone had to log in and restart it. Kubernetes automatically detects crashes and restarts the container immediately.
*   **Incredible Scalability:** If our website gets a surge of traffic, Kubernetes can instantly copy and paste our frontend container across dozens of machines. A VM takes minutes to boot up; a container takes seconds.
*   **Resource Efficiency:** VMs require an entire heavy Operating System (Windows/Linux) just to run one app. Containers share the host machine's OS, meaning we can pack way more apps onto a single physical server, saving money.

**The Drawbacks:**
*   **Complexity:** Kubernetes is a massive system. It introduces a steep learning curve (new terms like Pods, Services, PVCs) compared to just SSH-ing into a simple Linux VM.
*   **Overhead:** The management layer (API Server, etcd, etc.) requires its own dedicated CPU and memory to run, which can be overkill for very small, simple projects.

---

## 3. Organizing the Chaos

### Namespaces
Imagine namespaces as virtual fences within your cluster. Instead of having 500 apps dumped into one giant bucket, we use namespaces to organize them. In this project, we created:
*   `app`: For our actual frontend and backend code.
*   `monitoring`: For Prometheus and Grafana.
*   `logging`: For Elasticsearch and Kibana.
This prevents the monitoring tools from accidentally interfering with the production app, and makes the cluster much easier for humans to read.

### Network Segmentation (Network Policies)
Even with namespaces, by default, *any* app in Kubernetes can talk to *any* other app. **Network Policies** are like internal firewalls. For security, we implemented a network policy that explicitly says: *"Only the Frontend is allowed to talk to the Backend."* If a hacker compromises a logging tool, they still can't reach our backend database because the Network Policy blocks them.

### RBAC (Role-Based Access Control)
RBAC is the security guard. It ensures that users and automated systems only have the absolute minimum permissions they need. For example, we gave our Jenkins CI/CD system permission to create deployments in the `app` namespace, but it is completely blocked from deleting things in the `logging` namespace.

---

## 4. How We Run Apps

In Kubernetes, your actual code runs inside a **Pod** (a wrapper around your container). But we don't manage Pods directly; we use higher-level controllers:

*   **Deployments (For Stateless Apps):** We use this for our Frontend and Backend. "Stateless" means the app doesn't save any permanent local data. If a Backend pod dies, we don't care; Kubernetes just spawns a brand new, identical clone to replace it. They are completely disposable.
*   **StatefulSets (For Stateful Apps):** We use this for our Databases (Elasticsearch) and CI/CD (Jenkins). These apps *do* care about their identity and their saved data. If Jenkins pod #1 dies, it must be replaced by a new Jenkins pod that gets re-attached to the exact same hard drive so we don't lose our build history.
*   **Init Containers:** Sometimes an app needs a boost before it starts. An `init container` runs and finishes *before* the main app starts. For example, an init container might run a script to create database tables so that when the main backend app boots up seconds later, the database is fully prepared.

---

## 5. Networking (How Things Talk)

### The Flat Network Model
Unlike old VM networks that required complex port-forwarding rules, Kubernetes gives every single Pod its own unique IP address. Pod A can talk directly to Pod B's IP address, no matter what physical machine they are on.

### kube-proxy & Service Load Balancing
Because Pods are disposable, their IP addresses change constantly. To fix this, we create a **Service**. A Service acts as a permanent, unchanging address for a group of Pods. 
**kube-proxy** is a network tool running on every machine that makes Services work. When traffic hits a Service, `kube-proxy` intercepts it and load-balances the traffic evenly to the currently living Pods behind it.

### Service Types
*   **ClusterIP:** The default. It makes the app reachable *only from inside* the cluster. We used this for our Backend because the outside internet should never talk directly to our API.
*   **NodePort:** Opens a specific port on the physical machine's IP. Good for quick local testing.
*   **LoadBalancer:** Tells a cloud provider (like AWS or Google Cloud) to create a real, external internet Load Balancer to route public traffic into the cluster.

---

## 6. Keeping Apps Healthy (Probes)

How does Kubernetes know if an app is actually working?
*   **Startup Probe:** Checks if a slow-starting app has finally finished booting up. It stops Kubernetes from checking the other probes until the app is fully ready.
*   **Liveness Probe:** Asks "Is the app frozen or dead?" If the app stops responding to the Liveness probe, Kubernetes shoots it in the head and restarts it.
*   **Readiness Probe:** Asks "Is the app too busy to take new requests right now?" If it fails, Kubernetes doesn't kill it; it just temporarily stops sending user traffic to it until it recovers.

---

## 7. Resource Management (Requests and Limits)

To stop one greedy app from crashing the whole server, we set rules:
*   **Requests (The Guarantee):** "This pod *needs* exactly 250MB of RAM." The Scheduler uses this to find a machine that has at least 250MB of free space.
*   **Limits (The Hard Cap):** "This pod is *never allowed* to use more than 500MB of RAM." 
    *   *What happens if it goes over?* If a pod tries to use more memory than its limit, the Linux kernel steps in and performs an **OOMKill** (Out Of Memory Kill), instantly terminating the pod to protect the rest of the machine.

---

## 8. Storage (Where Data Lives)

Pods are temporary. If a pod dies, any files saved inside it are gone forever. 

*   **PersistentVolume (PV):** A physical piece of storage (like an AWS cloud drive, or a folder on your hard drive). 
*   **PersistentVolumeClaim (PVC):** A ticket. The pod says, "I need a 10GB drive." Kubernetes finds a matching PV and gives the ticket to the pod.

**Access Modes:**
*   `ReadWriteOnce` (RWO): Only *one* machine can mount and write to this drive at a time. Perfect for our Jenkins database.
*   `ReadOnlyMany` (ROX): Many machines can read the drive, but none can write.
*   `ReadWriteMany` (RWX): Many machines can read and write at the same time (like a shared network folder).

**Data Loss Risks:** In our local Minikube setup, the storage is tied to your physical laptop's hard drive. If Minikube crashes completely, that data is lost. In a production cloud, the storage lives independently (like an AWS EBS volume), so even if the entire cluster explodes, the hard drive survives and can be plugged into a new cluster.

---

## 9. CI/CD Pipeline (Jenkins & Secrets)

We chose **Jenkins** because it has incredibly strong integration with Kubernetes and allows us to write our pipeline as code (`Jenkinsfile`). As an extra security feature, we also integrated an Image Scanning Tool (Trivy) to check our Docker images for viruses before they are allowed into the cluster!

**Securing Secrets:** We never write passwords directly in code. Instead, we use Kubernetes **Secrets**. 
*   **As Environment Variables:** The password is injected directly into the running app's memory as a variable.
*   **As Volumes:** The password appears as a locked file inside the container. 
In our pipeline, Jenkins uses its internal Credentials manager to handle the Elasticsearch passwords safely without exposing them in the build logs.

---

## 10. Deployments & Rollbacks

When we push a new version of our app, Kubernetes uses a **Rolling Update**. It doesn't shut down the old app instantly. Instead, it starts 1 new pod, waits for it to become "Ready" (using the Readiness probe), and only then kills 1 old pod. 

If the new code is broken and keeps crashing, the rollout pauses automatically. Users never experience downtime because the old pods are still serving traffic. We can then easily revert the bad code by running a rollback command (`kubectl rollout undo`).

---

## 11. Monitoring & Logging (The Detective Work)

*   **Prometheus (Metrics):** Prometheus is our numbers guy. It scrapes targets to collect metrics like CPU usage, memory, and custom application stats. It addresses the challenge of ephemeral pods (pods dying and changing IPs) by using **Service Discovery**—it automatically finds targets by looking for specific Kubernetes labels rather than static IP addresses.
*   **EFK Stack (Logs):** Elasticsearch stores logs, Fluent Bit collects them, and Kibana visualizes them. To stop our hard drive from filling up with old logs, Elasticsearch uses "Index Lifecycle Management" (ILM) to automatically delete logs older than a certain number of days (Retention Policy) and split logs into new files when they get too big (Log Rotation).

---

## 12. Alerting (Waking Up the Team)

Prometheus evaluates rules (like "Is CPU > 80%?"). If true, it sends an alert to the **Alertmanager**.
Alertmanager is smart. If our whole database goes down, it might trigger 50 different alerts. Alertmanager uses **Grouping** to bundle them all into a single "Database is down" email, preventing alert fatigue. It also uses **Throttling** so it doesn't email you every 5 seconds while you're trying to fix the issue.

---

## 13. Troubleshooting Common Issues

*   **Pending State:** If a pod is stuck in "Pending," it usually means the Scheduler can't find a machine big enough to satisfy the pod's Resource Requests. (e.g., The pod wants 4 CPUs, but the machine only has 2).
*   **CrashLoopBackOff:** This means the app starts, immediately crashes, and Kubernetes tries to restart it over and over. To fix this, you run `kubectl describe pod <name>` to see the system events, and `kubectl logs <name>` to see the actual error message your code spat out before it died.

---

## 14. Operators & Minikube Limitations

*   **Operators:** These are advanced robotic administrators. They encode human operational knowledge into software. For example, a Database Operator knows exactly how to back up, upgrade, and repair a complex database automatically.
*   **Minikube Limitations:** Minikube is fantastic for local development, but it is usually a single node. This means it cannot perfectly simulate real-world networking across multiple physical servers, it has no true highly available control plane (if the single minikube process dies, the cluster dies), and you have to use workarounds (like `minikube tunnel`) to simulate a real cloud LoadBalancer.
