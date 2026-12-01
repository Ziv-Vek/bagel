#!/usr/bin/env bash
# Runs one k6 Job next to the app and prints its results, sampling the app's CPU and memory meanwhile.
# Usage: [K6_CPU=250m K6_MEMORY=384Mi] loadtest/run.sh <namespace> <job name> <component: web|api> TARGET=<url> KEY=VALUE...
#   loadtest/run.sh dev api-steps api TARGET=http://bagel-api:8080/api/menu RATES=25,50,100 STEP=45s
# Output goes to loadtest/results/<job name>.{log,top.txt}.
set -euo pipefail

ns="$1"; name="$2"; component="$3"; shift 3
case " $* " in *" TARGET="*) ;; *) echo "Give the URL to load, e.g. TARGET=http://bagel-api:8080/api/menu" >&2; exit 2 ;; esac
dir="$(cd "$(dirname "$0")" && pwd)"
out="${dir}/results"
mkdir -p "$out"

kubectl -n "$ns" create configmap k6-script --from-file=k6.js="${dir}/k6.js" --dry-run=client -o yaml | kubectl -n "$ns" apply -f - >/dev/null
kubectl -n "$ns" delete job "$name" --ignore-not-found >/dev/null
# K6_CPU and K6_MEMORY size k6's own pod (a light steady run needs less, which leaves room in the quota).
# The template has no env of its own: `kubectl set env` prints nothing when it changes nothing.
sed -e "s/^  name: NAME$/  name: ${name}/" \
    -e "s/cpu: K6_CPU$/cpu: ${K6_CPU:-250m}/" \
    -e "s/memory: K6_MEMORY$/memory: ${K6_MEMORY:-384Mi}/" "${dir}/job.yaml" \
  | kubectl set env --local -f - -o yaml "$@" \
  | kubectl -n "$ns" apply -f - >/dev/null
echo "Started job ${ns}/${name}."

: > "${out}/${name}.top.txt"
# Sample the app's and k6's CPU and memory, and the app's HPA if it has one, every 10 seconds until the
# Job ends. A failed sample (metrics not ready yet) is just skipped.
until kubectl -n "$ns" get job "$name" -o jsonpath='{.status.conditions[*].type}' | grep -qwE 'Complete|Failed'; do
  {
    date -u +%H:%M:%S
    kubectl -n "$ns" top pods -l "app.kubernetes.io/name=${component}" --no-headers || true
    kubectl -n "$ns" top pods -l role=loadtest --no-headers | sed 's/^/k6 /' || true
    kubectl -n "$ns" get hpa -l "app.kubernetes.io/name=${component}" --no-headers 2>/dev/null | sed 's/^/hpa /' || true
  } >> "${out}/${name}.top.txt" 2>&1
  sleep 10
done

kubectl -n "$ns" logs "job/${name}" > "${out}/${name}.log"
grep '^RESULT' "${out}/${name}.log" | sed 's/^RESULT //'
