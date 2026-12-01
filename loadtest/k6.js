// Load test for one bagel component, run inside the cluster against its Service (docs/load-test.md).
//   MODE=steps  RATES=25,50,100  STEP=45s : one fixed arrival rate after another, each judged on its own
//   MODE=steady RATE=17 DURATION=15m      : one fixed rate for a long time
// TARGET is the URL to request, e.g. http://bagel-api.dev.svc.cluster.local:8080/api/menu
import http from 'k6/http';
import { check } from 'k6';

const mode = __ENV.MODE || 'steps';
const target = __ENV.TARGET;
const p95Ms = Number(__ENV.P95_MS || 250);

function seconds(text) {
  const m = /^(\d+)(s|m)$/.exec(text);
  return Number(m[1]) * (m[2] === 'm' ? 60 : 1);
}

function fixedRate(rate, duration, startTime) {
  return {
    // Not a k6 option: kept here so the summary can compute each step's own rate.
    _seconds: seconds(duration),
    executor: 'constant-arrival-rate',
    rate,
    timeUnit: '1s',
    duration,
    startTime,
    preAllocatedVUs: Math.min(50, rate),
    maxVUs: 300,
    gracefulStop: '5s',
  };
}

function k6Options(scenario) {
  const { _seconds, ...rest } = scenario;
  return rest;
}

const scenarios = {};
const thresholds = {};
if (mode === 'steady') {
  scenarios[`rate_${__ENV.RATE}`] = fixedRate(Number(__ENV.RATE), __ENV.DURATION || '15m', '0s');
} else {
  const step = seconds(__ENV.STEP || '45s');
  (__ENV.RATES || '25,50,100').split(',').map(Number).forEach((rate, i) => {
    scenarios[`rate_${rate}`] = fixedRate(rate, `${step}s`, `${i * (step + 15)}s`);
  });
}
// A step passes when p95 latency stays under P95_MS, under 1% of requests fail, and k6 drops under 1%
// of the iterations it should have started (dropping means the target couldn't keep up).
for (const [name, s] of Object.entries(scenarios)) {
  thresholds[`http_req_duration{scenario:${name}}`] = [`p(95)<${p95Ms}`];
  thresholds[`http_req_failed{scenario:${name}}`] = ['rate<0.01'];
  thresholds[`dropped_iterations{scenario:${name}}`] = [`count<=${Math.ceil(s.rate * s._seconds * 0.01)}`];
  thresholds[`http_reqs{scenario:${name}}`] = ['count>=0'];
}

export const options = {
  scenarios: Object.fromEntries(Object.entries(scenarios).map(([name, s]) => [name, k6Options(s)])),
  thresholds,
  summaryTrendStats: ['avg', 'p(50)', 'p(95)', 'p(99)', 'max'],
};

export default function () {
  const res = http.get(target, { timeout: '10s' });
  check(res, { 'status 200': (r) => r.status === 200 });
}

// One line per rate, so the results can be read straight from the Job's log.
export function handleSummary(data) {
  const rows = Object.keys(scenarios).map((name) => {
    const metric = (key) => data.metrics[`${key}{scenario:${name}}`];
    const duration = metric('http_req_duration');
    const failed = metric('http_req_failed');
    const dropped = metric('dropped_iterations');
    const reqs = metric('http_reqs');
    const ok = ['http_req_duration', 'http_req_failed', 'dropped_iterations']
      .every((key) => !metric(key) || Object.values(metric(key).thresholds || {}).every((t) => t.ok));
    return {
      scenario: name,
      target_rps: scenarios[name].rate,
      achieved_rps: reqs ? Math.round((reqs.values.count / scenarios[name]._seconds) * 10) / 10 : 0,
      requests: reqs ? reqs.values.count : 0,
      p50_ms: duration ? Math.round(duration.values['p(50)'] * 10) / 10 : null,
      p95_ms: duration ? Math.round(duration.values['p(95)'] * 10) / 10 : null,
      p99_ms: duration ? Math.round(duration.values['p(99)'] * 10) / 10 : null,
      error_rate: failed ? failed.values.rate : null,
      dropped: dropped ? dropped.values.count : 0,
      pass: ok,
    };
  });
  return { stdout: rows.map((r) => `RESULT ${JSON.stringify(r)}`).join('\n') + '\n' };
}
