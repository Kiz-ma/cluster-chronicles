from fastapi import FastAPI, Request
from fastapi.responses import Response
import logging
from pythonjsonlogger import jsonlogger
from prometheus_client import generate_latest, CONTENT_TYPE_LATEST, Counter
from datetime import datetime

# Configure JSON Logging
logger = logging.getLogger("sherlock_app")
logger.setLevel(logging.INFO)
handler = logging.StreamHandler()
formatter = jsonlogger.JsonFormatter('%(asctime)s %(levelname)s %(name)s %(message)s')
handler.setFormatter(formatter)
logger.addHandler(handler)

app = FastAPI()

from simulator import router as simulator_router
app.include_router(simulator_router)

# Custom Prometheus Metrics
app_requests_total = Counter('app_requests_total', 'Total requests to the backend')
app_metrics_requests_total = Counter('app_metrics_requests_total', 'Total requests to the /metrics endpoint')

import requests
import os

PROMETHEUS_URL = os.environ.get("PROMETHEUS_URL", "http://prometheus-kube-prometheus-prometheus.monitoring.svc.cluster.local:9090/api/v1/query")

def query_prometheus(query_str, label="instance", return_labels=False):
    try:
        response = requests.get(PROMETHEUS_URL, params={'query': query_str}, timeout=2)
        response.raise_for_status()
        data = response.json()
        results = {}
        if data.get('status') == 'success':
            for result in data['data']['result']:
                key = result['metric'].get(label, '')
                if label == 'instance' and not return_labels:
                    key = key.split(':')[0]
                
                if return_labels:
                    results[key] = result['metric']
                else:
                    value = float(result['value'][1])
                    results[key] = value
        return results
    except Exception as e:
        logger.error(f"Failed to query Prometheus: {e}")
        return {}

@app.get("/")
def read_root():
    app_requests_total.inc()
    logger.info("Root endpoint accessed", extra={"endpoint": "/"})
    return {"message": "VM Diagnostics Backend", "timestamp": datetime.now()}

import time

status_cache = {
    "data": None,
    "last_updated": 0
}

@app.get("/status")
def get_status(request: Request):
    app_requests_total.inc()
    responding_web_server = request.headers.get("X-Responding-Web-Server", "Unknown")
    
    current_time = time.time()
    if status_cache["data"] and (current_time - status_cache["last_updated"] < 3.0):
        cached_response = dict(status_cache["data"])
        cached_response["responding_web_server"] = responding_web_server
        return cached_response
    
    pod_info_query = 'kube_pod_info{namespace="app"}'
    cpu_query = 'sum by(pod)(rate(container_cpu_usage_seconds_total{namespace="app"}[1m])) * 100'
    mem_used_query = 'sum by(pod)(container_memory_working_set_bytes{namespace="app"})'
    mem_limit_query = 'sum by(pod)(kube_pod_container_resource_limits{resource="memory", namespace="app"})'
    uptime_query = 'time() - kube_pod_start_time{namespace="app"}'
    restarts_query = 'sum by(pod)(kube_pod_container_status_restarts_total{namespace="app"})'
    
    pod_info_data = query_prometheus(pod_info_query, 'pod', return_labels=True)
    cpu_data = query_prometheus(cpu_query, 'pod')
    mem_used_data = query_prometheus(mem_used_query, 'pod')
    mem_limit_data = query_prometheus(mem_limit_query, 'pod')
    uptime_data = query_prometheus(uptime_query, 'pod')
    restarts_data = query_prometheus(restarts_query, 'pod')
    
    cluster_metrics = []
    
    for pod, labels in pod_info_data.items():
        if not pod:
            continue
            
        role = "Frontend Pod" if "frontend" in pod else "Backend Pod"
        
        uptime_seconds = uptime_data.get(pod, 0)
        uptime_hours = round(uptime_seconds / 3600, 1)
        restarts = int(restarts_data.get(pod, 0))
        
        node = {
            "name": pod,
            "ip": labels.get("pod_ip", "Unknown"),
            "role": role,
            "cpu_count": 1,
            "status": "online",
            "hostname": labels.get("node", "Unknown"),
            "os_type": f"Linux (Restarts: {restarts})",
            "uptime": uptime_hours
        }
        
        node["cpu_usage_percent"] = round(cpu_data.get(pod, 0.0), 2)
        
        used_bytes = mem_used_data.get(pod, 0.0)
        limit_bytes = mem_limit_data.get(pod, 256 * 1024 * 1024)
        
        mem_pct = (used_bytes / limit_bytes) * 100 if limit_bytes > 0 else 0
        total_gb = limit_bytes / (1024**3)
        used_gb = used_bytes / (1024**3)
        
        node["memory"] = {
            "total_gb": round(total_gb, 2),
            "used_percent": round(mem_pct, 1),
            "used_gb": round(used_gb, 3)
        }
        cluster_metrics.append(node)
    
    response_data = {
        "responding_web_server": responding_web_server,
        "cluster": cluster_metrics
    }
    
    status_cache["data"] = response_data
    status_cache["last_updated"] = current_time
    
    return response_data

@app.get("/metrics")
def get_metrics(request: Request):
    app_requests_total.inc()
    app_metrics_requests_total.inc()
    
    # Log the request with structured context
    responding_web_server = request.headers.get("X-Responding-Web-Server", "Unknown")
    logger.info("Metrics endpoint accessed", extra={
        "endpoint": "/metrics", 
        "responding_web_server": responding_web_server
    })
    
    # Generate and return Prometheus metrics in the required plaintext format
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)