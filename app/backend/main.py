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

# Custom Prometheus Metrics
app_requests_total = Counter('app_requests_total', 'Total requests to the backend')
app_metrics_requests_total = Counter('app_metrics_requests_total', 'Total requests to the /metrics endpoint')

import requests

PROMETHEUS_URL = "http://192.168.56.16:9090/api/v1/query"

def query_prometheus(query_str):
    try:
        response = requests.get(PROMETHEUS_URL, params={'query': query_str}, timeout=2)
        response.raise_for_status()
        data = response.json()
        results = {}
        if data.get('status') == 'success':
            for result in data['data']['result']:
                instance = result['metric'].get('instance', '')
                ip = instance.split(':')[0]
                value = float(result['value'][1])
                results[ip] = value
        return results
    except Exception as e:
        logger.error(f"Failed to query Prometheus: {e}")
        return {}

@app.get("/")
def read_root():
    app_requests_total.inc()
    logger.info("Root endpoint accessed", extra={"endpoint": "/"})
    return {"message": "VM Diagnostics Backend", "timestamp": datetime.now()}

@app.get("/status")
def get_status(request: Request):
    app_requests_total.inc()
    responding_web_server = request.headers.get("X-Responding-Web-Server", "Unknown")
    
    cpu_query = '100 - (avg by (instance) (rate(node_cpu_seconds_total{mode="idle"}[1m])) * 100)'
    mem_used_pct_query = '(1 - (node_memory_MemAvailable_bytes / node_memory_MemTotal_bytes)) * 100'
    mem_total_bytes_query = 'node_memory_MemTotal_bytes'
    
    cpu_data = query_prometheus(cpu_query)
    mem_pct_data = query_prometheus(mem_used_pct_query)
    mem_total_data = query_prometheus(mem_total_bytes_query)
    
    cluster_metrics = [
        {"name": "lb01", "ip": "192.168.56.10", "role": "Load Balancer", "cpu_count": 1},
        {"name": "web01", "ip": "192.168.56.11", "role": "Web Server 1", "cpu_count": 1},
        {"name": "web02", "ip": "192.168.56.12", "role": "Web Server 2", "cpu_count": 1},
        {"name": "app01", "ip": "192.168.56.13", "role": "Application Server", "cpu_count": 1},
        {"name": "db01", "ip": "192.168.56.14", "role": "Database Server", "cpu_count": 1},
        {"name": "ci01", "ip": "192.168.56.15", "role": "CI Server", "cpu_count": 1},
        {"name": "mon01", "ip": "192.168.56.16", "role": "Observability", "cpu_count": 2}
    ]
    
    for node in cluster_metrics:
        ip = node["ip"]
        node["status"] = "online" if ip in cpu_data or ip in mem_total_data else "offline"
        node["hostname"] = node["name"]
        node["os_type"] = "Ubuntu 24.04"
        node["uptime"] = 24
        
        node["cpu_usage_percent"] = round(cpu_data.get(ip, 0.0), 1)
        
        mem_pct = mem_pct_data.get(ip, 0.0)
        mem_total_gb = mem_total_data.get(ip, 0.0) / (1024**3)
        
        node["memory"] = {
            "total_gb": round(mem_total_gb, 1),
            "used_percent": round(mem_pct, 1),
            "used_gb": round(mem_total_gb * (mem_pct / 100.0), 2)
        }
    
    return {
        "responding_web_server": responding_web_server,
        "cluster": cluster_metrics
    }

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