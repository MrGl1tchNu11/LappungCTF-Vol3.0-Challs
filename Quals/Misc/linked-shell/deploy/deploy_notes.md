## Install microk8s
1. Update repository

```
sudo -i
apt update
```

2. Install docker microk8s

```
apt install docker.io
snap install microk8s --classic
```

3. Check the status while Kubernetes starts
```
microk8s status --wait-ready

usermod -a -G microk8s ubuntu

chown -R ubuntu ~/.kube

// if need to enable service
microk8s enable --help
```

4. Enable service
```
<!-- CoreDNS -->
microk8s enable dns

<!-- RBAC -->
microk8s enable rbac

<!-- Ingress -->
microk8s enable ingress

<!-- Metallb -->
microk8s enable metallb
// When asked to input ip address range just input vps / vm ip address. eg. 10.10.10.1-10.10.10.1
```

5. Load image and deploy all chall manifest in `deploy_sites.yaml`
```
docker save linked-shell:latest > linked-shell.tar
microk8s ctr images import linked-shell.tar

microk8s kubectl create -f deploy_sites.yaml
```

6. (Optional) Test locally
```
microk8s kubectl port-forward svc/linked-shell 8899:80
curl -s -X POST -d '_POST=system&____=id' http://127.0.0.1:8899/
```

## Notes
- Everything is deployed in the `lappungctf` namespace (created by the manifest itself).
- The SA gets pods + pods/log read and pods/exec create in its namespace.
- /var/log is mounted from the node read-write.
- hostPath + exec RBAC require a permissive Pod Security level; baseline or restricted will reject this pod. If the namespace already exists with restrictive labels, recreate it without them.
- The log-cleanup CronJob removes symlinks planted in the node's /var/log that point outside it (e.g. -> /root/flag.txt) every 5 minutes, while keeping the legitimate /var/log/containers/*.log -> /var/log/pods/... links intact.
- The same CronJob also restores /root/flag.txt from the linked-shell-flag Secret if kubelet log writes (appended through a planted symlink) corrupted it. The restore rewrites via a fresh inode so a still-open append fd on the old file cannot pollute the new one.
