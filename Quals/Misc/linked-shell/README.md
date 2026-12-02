# linked-shell

by Lychnobyte

---

## Flag

```
LappungCTF{l1nk3d_f1l3s_1n_l0gd1r_c4n_l34k_4ny7h1n9_27f09866cf}
```

## Description
Mysterious PHP webshell running on a Kubernetes pod. Get the flag at `/root/flag.txt` on the node.

`https://linked-shell.lappungctf.id/`

## Difficulty
Tingkat kesulitan soal: easy-medium

## Hints
> Intentionally left empty

## Tags
Kubernetes, log, Symlink

## Deployment
Already deployed in my own vps, no need to run! This is just for a note
- Build the image from `deploy/` (Dockerfile + build.sh), the web files live in `deploy/sites`
- Deploy `microk8s` using guide in `deploy/deploy_notes.md`
- Deploy all chall manifest in `deploy_sites.yaml`
  ```
  microk8s kubectl create -f deploy_sites.yaml
  ```

## Notes
