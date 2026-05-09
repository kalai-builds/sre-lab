// k6 load test - generates realistic traffic against the payment service.
//
// Usage:
//   k6 run load/k6-script.js
//
// To run from inside Docker network:
//   docker run --rm -i --network sre-lab_default grafana/k6 run - < load/k6-script.js

import http from 'k6/http';
import { sleep, check } from 'k6';

export const options = {
  stages: [
    { duration: '30s', target: 20 },   // ramp up to 20 VUs
    { duration: '5m',  target: 50 },   // sustained 50 VUs
    { duration: '30s', target: 0 },    // ramp down
  ],
  thresholds: {
    http_req_duration: ['p(99)<500'],  // p99 below 500ms (lab target)
    http_req_failed:   ['rate<0.05'],  // <5% failure rate
  },
};

const TARGET = __ENV.TARGET_URL || 'http://localhost:8000';

export default function () {
  const res = http.get(`${TARGET}/api/payment`);
  check(res, {
    'status is 200': (r) => r.status === 200,
  });
  sleep(0.2);
}
