import { useState, useEffect } from "react";

function App() {
  const [cluster, setCluster] = useState([]);
  const [respondingServer, setRespondingServer] = useState("Unknown");
  const [loading, setLoading] = useState(true);
  const [errorCount, setErrorCount] = useState(0);
  const [simulationStatus, setSimulationStatus] = useState({});

  const fetchMetrics = () => {
    fetch("/api/status")
      .then((res) => {
        const serverHeader = res.headers.get("X-Responding-Web-Server");
        if (serverHeader) setRespondingServer(serverHeader);
        return res.json();
      })
      .then((data) => {
        if (data.cluster) {
          setCluster(data.cluster);
        }
        if (data.responding_web_server && data.responding_web_server !== "Unknown") {
          setRespondingServer(data.responding_web_server);
        }
        setLoading(false);
        setErrorCount(0);
      })
      .catch((err) => {
        console.error("Error fetching metrics:", err);
        setLoading(false);
        setErrorCount((prev) => prev + 1);
      });
  };

  useEffect(() => {
    fetchMetrics();
    // Poll every 3 seconds for live metrics updating
    const interval = setInterval(() => {
      fetchMetrics();
    }, 3000);
    return () => clearInterval(interval);
  }, []);

  const triggerSimulation = async (scenario, action) => {
    setSimulationStatus(prev => ({ ...prev, [scenario]: "loading" }));
    try {
      const response = await fetch(`/api/simulate/${scenario}?action=${action}`, { method: 'POST' });
      if (!response.ok) throw new Error("Failed to trigger simulation");
      setSimulationStatus(prev => ({ ...prev, [scenario]: action === 'start' ? "running" : "stopped" }));
    } catch (err) {
      console.error(err);
      setSimulationStatus(prev => ({ ...prev, [scenario]: "error" }));
    }
  };

  const alertScenarios = [
    { id: "cpu-stress", name: "Node CPU > 80%", desc: "Spawns a stress-ng job to max out CPU." },
    { id: "mem-stress", name: "Node Memory > 90%", desc: "Spawns a stress-ng job to consume memory." },
    { id: "disk-stress", name: "Node Disk < 20%", desc: "Creates a 10GB file on the host node." },
    { id: "pod-restart", name: "Pod CrashLoop", desc: "Deploys a pod that continuously crashes." },
    { id: "container-memory-limit", name: "OOMKilled Pod", desc: "Deploys a pod exceeding its memory limit." },
    { id: "pod-pending", name: "Pending Pod", desc: "Deploys a pod with impossible CPU requests." },
    { id: "es-yellow", name: "ES Cluster Yellow", desc: "Scales down the Elasticsearch statefulset temporarily." },
    { id: "generate-errors", name: "Generate App Errors", desc: "Injects application exception logs into Kibana." }
  ];

  if (loading) {
    return (
      <div className="loader-container" style={{ padding: "50px 0" }}>
        <div className="spinner" style={{ margin: "0 auto" }}></div>
        <div className="loading-text" style={{ marginTop: "1rem" }}>Scanning Infrastructure Insight...</div>
        {errorCount > 0 && (
          <p style={{ color: "red", fontSize: "0.9rem" }}>
            Retrying connection... (Attempt {errorCount})
          </p>
        )}
      </div>
    );
  }

  const hasOfflineVM = cluster.some((vm) => vm.status !== "online");

  let statusBg = "#e0ffe0";
  let statusColor = "#007700";
  let dotBg = "#00aa00";
  let statusText = "Live Connection";

  if (errorCount > 0) {
    statusBg = "#ffe0e0";
    statusColor = "#cc0000";
    dotBg = "#ff0000";
    statusText = "Connection Error";
  } else if (hasOfflineVM) {
    statusBg = "#fef3c7";
    statusColor = "#d97706";
    dotBg = "#f59e0b";
    statusText = "Partially Online";
  }

  return (
    <div>
      <header>
        <div className="title-area">
          <h1>Infrastructure Insight</h1>
          <p>
            Real-Time Multi-VM Cluster Diagnostics & Round-Robin Load Balancer
          </p>
          <p style={{ color: "blue" }}>Cool epic test 5</p>
        </div>
        <div className="status-tag" style={{ background: statusBg, color: statusColor, display: "flex", alignItems: "center", gap: "0.5rem" }}>
          <span style={{ width: "8px", height: "8px", borderRadius: "50%", background: dotBg, display: "inline-block" }}></span>
          {statusText}
        </div>
      </header>

      <main className="dashboard-grid">
        {/* Load Balancer Traffic Info */}
        <section className="card col-12" style={{ marginBottom: "1rem" }}>
          <h3>Load Balancer Status</h3>
          <p style={{ color: "#666", fontSize: "0.95rem", margin: "0.5rem 0 1rem 0" }}>
            Requests are load balanced across the active web servers using a
            standard <strong>Round-Robin</strong> strategy. The badge below
            shows the web server that handled the most recent API call in real time.
          </p>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", background: "#f9f9f9", padding: "0.75rem 1rem", borderRadius: "0.25rem", border: "1px solid #eee" }}>
            <div>
              Active Strategy: <strong style={{ color: "#7b2cbf" }}>ROUND-ROBIN</strong>
            </div>
            <div>
              Responding Web Server:{" "}
              <span style={{ background: "#e0f2fe", color: "#0369a1", padding: "0.2rem 0.5rem", borderRadius: "0.25rem", fontWeight: "bold" }}>
                {respondingServer.toUpperCase()}
              </span>
            </div>
          </div>
        </section>

        {/* Cluster VM Status List */}
        {cluster.map((vm) => (
          <section key={vm.name} className="card col-4" style={{ display: "flex", flexDirection: "column", gap: "0.75rem" }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
              <h3 style={{ margin: 0 }}>{vm.name.toUpperCase()}</h3>
              <span style={{
                color: vm.status === "online" ? "#00aa00" : "#ff0000",
                fontWeight: "bold",
                fontSize: "0.85rem",
                background: vm.status === "online" ? "#e0ffe0" : "#ffe0e0",
                padding: "0.2rem 0.5rem",
                borderRadius: "0.25rem"
              }}>
                {vm.status.toUpperCase()}
              </span>
            </div>

            <div style={{ fontSize: "0.85rem", color: "#666" }}>
              <strong>Role:</strong> {vm.role}
            </div>

            <div style={{ borderTop: "1px solid #eee", paddingTop: "0.5rem" }}>
              <div style={{ display: "flex", justifyContent: "space-between", fontSize: "0.85rem" }}>
                <span className="info-label">Hostname:</span>
                <span className="info-value">{vm.hostname}</span>
              </div>
              <div style={{ display: "flex", justifyContent: "space-between", fontSize: "0.85rem", marginTop: "0.25rem" }}>
                <span className="info-label">OS Type:</span>
                <span className="info-value">{vm.os_type}</span>
              </div>
              <div style={{ display: "flex", justifyContent: "space-between", fontSize: "0.85rem", marginTop: "0.25rem" }}>
                <span className="info-label">IP Address:</span>
                <span className="info-value">{vm.ip}</span>
              </div>
              <div style={{ display: "flex", justifyContent: "space-between", fontSize: "0.85rem", marginTop: "0.25rem" }}>
                <span className="info-label">Uptime:</span>
                <span className="info-value">{vm.uptime > 0 ? `${vm.uptime} hours` : "N/A"}</span>
              </div>
            </div>

            {vm.status === "online" ? (
              <div style={{ display: "flex", flexDirection: "column", gap: "0.5rem", borderTop: "1px solid #eee", paddingTop: "0.5rem" }}>
                {/* CPU Usage */}
                <div>
                  <div style={{ display: "flex", justifyContent: "space-between", fontSize: "0.85rem", fontWeight: "bold" }}>
                    <span>CPU Usage</span>
                    <span>{vm.cpu_usage_percent}% ({vm.cpu_count} Core)</span>
                  </div>
                  <div style={{ width: "100%", background: "#eee", height: "8px", borderRadius: "4px", marginTop: "0.25rem", overflow: "hidden" }}>
                    <div style={{ width: `${vm.cpu_usage_percent}%`, background: "#3b82f6", height: "100%" }}></div>
                  </div>
                </div>

                {/* Memory Usage */}
                <div style={{ marginTop: "0.25rem" }}>
                  <div style={{ display: "flex", justifyContent: "space-between", fontSize: "0.85rem", fontWeight: "bold" }}>
                    <span>Memory Usage</span>
                    <span>{vm.memory.used_percent}%</span>
                  </div>
                  <div style={{ width: "100%", background: "#eee", height: "8px", borderRadius: "4px", marginTop: "0.25rem", overflow: "hidden" }}>
                    <div style={{ width: `${vm.memory.used_percent}%`, background: "#8b5cf6", height: "100%" }}></div>
                  </div>
                  <div style={{ display: "flex", justifyContent: "space-between", fontSize: "0.75rem", color: "#666", marginTop: "0.15rem" }}>
                    <span>{vm.memory.used_gb} GiB Used</span>
                    <span>{vm.memory.total_gb} GiB Total</span>
                  </div>
                </div>
              </div>
            ) : (
              <div style={{ borderTop: "1px solid #eee", paddingTop: "0.75rem", textAlign: "center", color: "#999", fontSize: "0.9rem", fontStyle: "italic" }}>
                Metrics unavailable (node is offline)
              </div>
            )}
          </section>
        ))}

        {/* Alert Simulation Panel */}
        <section className="card col-12" style={{ marginTop: "1rem" }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
            <h3 style={{ color: "#dc2626" }}>Alert Simulation Panel</h3>
          </div>
          <p style={{ color: "#666", fontSize: "0.95rem", margin: "0.5rem 0 1.5rem 0" }}>
            Trigger real cluster incidents to test Prometheus and Kibana alerts. 
            <strong> Note:</strong> The "API server unreachable" alert must be triggered manually via terminal (`minikube ssh "sudo systemctl stop kubelet"`).
          </p>

          <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(300px, 1fr))", gap: "1rem" }}>
            {alertScenarios.map(scen => (
              <div key={scen.id} style={{ padding: "1rem", border: "1px solid #fee2e2", borderRadius: "8px", background: "#fef2f2" }}>
                <h4 style={{ margin: "0 0 0.5rem 0", color: "#991b1b" }}>{scen.name}</h4>
                <p style={{ fontSize: "0.85rem", color: "#7f1d1d", margin: "0 0 1rem 0" }}>{scen.desc}</p>
                <div style={{ display: "flex", gap: "0.5rem" }}>
                  <button 
                    onClick={() => triggerSimulation(scen.id, "start")}
                    disabled={simulationStatus[scen.id] === "loading"}
                    style={{ background: "#dc2626", color: "white", padding: "0.4rem 0.8rem", border: "none", borderRadius: "4px", cursor: "pointer", fontSize: "0.85rem", flex: 1 }}
                  >
                    {simulationStatus[scen.id] === "loading" ? "..." : "Trigger"}
                  </button>
                  <button 
                    onClick={() => triggerSimulation(scen.id, "stop")}
                    disabled={simulationStatus[scen.id] === "loading"}
                    style={{ background: "#f87171", color: "white", padding: "0.4rem 0.8rem", border: "none", borderRadius: "4px", cursor: "pointer", fontSize: "0.85rem", flex: 1 }}
                  >
                    Cleanup
                  </button>
                </div>
                {simulationStatus[scen.id] === "running" && <div style={{ marginTop: "0.5rem", fontSize: "0.8rem", color: "#b91c1c" }}>✓ Simulation Running</div>}
                {simulationStatus[scen.id] === "stopped" && <div style={{ marginTop: "0.5rem", fontSize: "0.8rem", color: "#059669" }}>✓ Cleanup Complete</div>}
                {simulationStatus[scen.id] === "error" && <div style={{ marginTop: "0.5rem", fontSize: "0.8rem", color: "red" }}>✖ Action Failed</div>}
              </div>
            ))}
          </div>
        </section>

      </main>
    </div>
  );
}

export default App;
