#!/usr/bin/env bash
# Run only in a fresh test cluster.
set -euo pipefail
[[ "$(kubectl config current-context)" == kind-demo ]]
kubectl create secret generic db-access --from-literal=username=pricewatch \
  --from-literal=password="$(openssl rand -hex 24)"
# Suspend scheduled ticks for a deterministic check of the actual job template.
kubectl patch --local -f k8s/cronjob.yml --type=merge \
  -p '{"spec":{"suspend":true}}' -o yaml | kubectl apply -f -
for file in k8s/*.yml; do
  if [[ "$file" != k8s/cronjob.yml ]]; then kubectl apply -f "$file"; fi
done
kubectl rollout status deployment/postgres-deployment --timeout=180s
kubectl rollout status deployment/peyk-app --timeout=180s
kubectl exec deploy/peyk-app -- python -c '
import requests
r = requests.post("http://peyk-service:5000/sub", data=dict(
    email="demo@example.invalid", coin="DEMO", pchange=25), timeout=5)
r.raise_for_status()
'
for name in baseline change; do
  kubectl create job "$name" --from=cronjob/pricewatch
  kubectl wait --for=condition=complete --timeout=120s job/"$name"
  kubectl logs job/"$name"
done
kubectl logs job/change | grep -Fx 'ALERT DEMO change=25.00%'
kubectl exec deploy/peyk-app -- python -c '
import requests
r = requests.post("http://peyk-service:5000/history", data={"coin":"DEMO"}, timeout=5)
assert [v["price"] for v in r.json()] == ["100", "125"]
'
