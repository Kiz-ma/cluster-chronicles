from fastapi import APIRouter, HTTPException
import logging
from kubernetes import client, config
import random
import string

logger = logging.getLogger("sherlock_app")
router = APIRouter()

try:
    config.load_incluster_config()
    k8s_core = client.CoreV1Api()
    k8s_apps = client.AppsV1Api()
    k8s_batch = client.BatchV1Api()
except Exception as e:
    logger.error(f"Failed to load kubernetes config: {e}")
    k8s_core, k8s_apps, k8s_batch = None, None, None

def random_string(length=6):
    return ''.join(random.choices(string.ascii_lowercase + string.digits, k=length))

@router.post("/simulate/{scenario}")
def simulate(scenario: str, action: str = "start"):
    if not k8s_core:
        raise HTTPException(status_code=500, detail="Kubernetes client not initialized")
    
    logger.info(f"Simulation {action}: {scenario}", extra={"scenario": scenario, "action": action})
    
    try:
        if scenario == "cpu-stress":
            job_name = "sim-cpu-stress"
            if action == "start":
                container = client.V1Container(
                    name="stress",
                    image="polinux/stress",
                    command=["stress"],
                    args=["--cpu", "8", "--timeout", "360s"],
                    resources=client.V1ResourceRequirements(requests={"cpu": "2000m"})
                )
                template = client.V1PodTemplateSpec(
                    metadata=client.V1ObjectMeta(labels={"sim": "cpu-stress"}),
                    spec=client.V1PodSpec(restart_policy="Never", containers=[container])
                )
                job = client.V1Job(
                    metadata=client.V1ObjectMeta(name=job_name),
                    spec=client.V1JobSpec(template=template, backoff_limit=0)
                )
                k8s_batch.create_namespaced_job(namespace="app", body=job)
            elif action == "stop":
                k8s_batch.delete_namespaced_job(name=job_name, namespace="app", propagation_policy="Background")
                
        elif scenario == "mem-stress":
            job_name = "sim-mem-stress"
            if action == "start":
                container = client.V1Container(
                    name="stress",
                    image="polinux/stress",
                    command=["stress"],
                    args=["--vm", "2", "--vm-bytes", "4G", "--timeout", "360s"],
                    resources=client.V1ResourceRequirements(requests={"memory": "4000Mi"})
                )
                template = client.V1PodTemplateSpec(
                    metadata=client.V1ObjectMeta(labels={"sim": "mem-stress"}),
                    spec=client.V1PodSpec(restart_policy="Never", containers=[container])
                )
                job = client.V1Job(
                    metadata=client.V1ObjectMeta(name=job_name),
                    spec=client.V1JobSpec(template=template, backoff_limit=0)
                )
                k8s_batch.create_namespaced_job(namespace="app", body=job)
            elif action == "stop":
                k8s_batch.delete_namespaced_job(name=job_name, namespace="app", propagation_policy="Background")
                
        elif scenario == "disk-stress":
            ds_name = "sim-disk-stress"
            if action == "start":
                # Create a daemonset that mounts host / and writes a large file
                container = client.V1Container(
                    name="filler",
                    image="alpine",
                    command=["/bin/sh", "-c"],
                    args=["echo 'Starting disk fill...' && fallocate -l 10G /host/tmp/stress_disk.img && sleep 3600"],
                    volume_mounts=[client.V1VolumeMount(name="host-root", mount_path="/host")]
                )
                template = client.V1PodTemplateSpec(
                    metadata=client.V1ObjectMeta(labels={"sim": "disk-stress"}),
                    spec=client.V1PodSpec(
                        containers=[container],
                        volumes=[client.V1Volume(name="host-root", host_path=client.V1HostPathVolumeSource(path="/"))]
                    )
                )
                ds = client.V1DaemonSet(
                    metadata=client.V1ObjectMeta(name=ds_name),
                    spec=client.V1DaemonSetSpec(
                        selector=client.V1LabelSelector(match_labels={"sim": "disk-stress"}),
                        template=template
                    )
                )
                k8s_apps.create_namespaced_daemon_set(namespace="app", body=ds)
            elif action == "stop":
                k8s_apps.delete_namespaced_daemon_set(name=ds_name, namespace="app", propagation_policy="Background")
                # Also delete the file via a cleanup job
                container = client.V1Container(
                    name="cleanup", image="alpine", command=["rm", "-f", "/host/tmp/stress_disk.img"],
                    volume_mounts=[client.V1VolumeMount(name="host-root", mount_path="/host")]
                )
                job = client.V1Job(
                    metadata=client.V1ObjectMeta(name=f"sim-disk-cleanup-{random_string()}"),
                    spec=client.V1JobSpec(template=client.V1PodTemplateSpec(
                        spec=client.V1PodSpec(restart_policy="Never", containers=[container], volumes=[client.V1Volume(name="host-root", host_path=client.V1HostPathVolumeSource(path="/"))])
                    ), backoff_limit=0)
                )
                k8s_batch.create_namespaced_job(namespace="app", body=job)

        elif scenario == "pod-restart":
            dep_name = "sim-crashing-pod"
            if action == "start":
                container = client.V1Container(
                    name="crasher", image="alpine", command=["/bin/sh", "-c", "echo 'Crashing in 10s' && sleep 10 && exit 1"]
                )
                template = client.V1PodTemplateSpec(
                    metadata=client.V1ObjectMeta(labels={"sim": "crashing-pod", "app": "crasher"}),
                    spec=client.V1PodSpec(containers=[container])
                )
                dep = client.V1Deployment(
                    metadata=client.V1ObjectMeta(name=dep_name),
                    spec=client.V1DeploymentSpec(replicas=1, selector=client.V1LabelSelector(match_labels={"sim": "crashing-pod"}), template=template)
                )
                k8s_apps.create_namespaced_deployment(namespace="app", body=dep)
            elif action == "stop":
                k8s_apps.delete_namespaced_deployment(name=dep_name, namespace="app", propagation_policy="Background")

        elif scenario == "container-memory-limit":
            dep_name = "sim-oom-pod"
            if action == "start":
                container = client.V1Container(
                    name="oomer", image="polinux/stress", command=["stress"], args=["--vm", "1", "--vm-bytes", "450M", "--timeout", "360s"],
                    resources=client.V1ResourceRequirements(limits={"memory": "512Mi"}, requests={"memory": "256Mi"})
                )
                template = client.V1PodTemplateSpec(
                    metadata=client.V1ObjectMeta(labels={"sim": "oom-pod", "app": "oomer"}),
                    spec=client.V1PodSpec(containers=[container])
                )
                dep = client.V1Deployment(
                    metadata=client.V1ObjectMeta(name=dep_name),
                    spec=client.V1DeploymentSpec(replicas=1, selector=client.V1LabelSelector(match_labels={"sim": "oom-pod"}), template=template)
                )
                k8s_apps.create_namespaced_deployment(namespace="app", body=dep)
            elif action == "stop":
                k8s_apps.delete_namespaced_deployment(name=dep_name, namespace="app", propagation_policy="Background")

        elif scenario == "pod-pending":
            dep_name = "sim-pending-pod"
            if action == "start":
                container = client.V1Container(
                    name="pend", image="alpine", command=["sleep", "3600"],
                    resources=client.V1ResourceRequirements(requests={"cpu": "1000"})
                )
                template = client.V1PodTemplateSpec(
                    metadata=client.V1ObjectMeta(labels={"sim": "pending-pod", "app": "pender"}),
                    spec=client.V1PodSpec(containers=[container])
                )
                dep = client.V1Deployment(
                    metadata=client.V1ObjectMeta(name=dep_name),
                    spec=client.V1DeploymentSpec(replicas=1, selector=client.V1LabelSelector(match_labels={"sim": "pending-pod"}), template=template)
                )
                k8s_apps.create_namespaced_deployment(namespace="app", body=dep)
            elif action == "stop":
                k8s_apps.delete_namespaced_deployment(name=dep_name, namespace="app", propagation_policy="Background")

        elif scenario == "es-yellow":
            # Elasticsearch StatefulSet runs in 'logging' namespace usually.
            # However we'll do this safely.
            if action == "start":
                try:
                    k8s_apps.patch_namespaced_stateful_set_scale(name="elasticsearch-master", namespace="logging", body=[{"op": "replace", "path": "/spec/replicas", "value": 2}])
                except Exception as ex:
                    logger.error(f"es-yellow error: {ex}")
            elif action == "stop":
                try:
                    k8s_apps.patch_namespaced_stateful_set_scale(name="elasticsearch-master", namespace="logging", body=[{"op": "replace", "path": "/spec/replicas", "value": 3}])
                except:
                    pass

        elif scenario == "generate-errors":
            # Blast out 15 error logs
            for i in range(15):
                logger.error(f"Sample UI generated Exception - trace ID {random_string(8)} failed to process request.")

        return {"status": "success", "message": f"Scenario {scenario} {action} executed"}
    except Exception as e:
        logger.error(f"Error executing scenario: {e}")
        raise HTTPException(status_code=500, detail=str(e))
