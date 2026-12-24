import http from "k6/http";
import { check } from "k6";

export const options = {
  scenarios: {
    arrivals: {
      executor: "constant-arrival-rate",
      rate: 100,
      timeUnit: "1s",
      duration: __ENV.DURATION || "3m",
      preAllocatedVUs: 100,
      maxVUs: 400,
    },
  },
  thresholds: {
    http_req_failed: ["rate<0.01"],
    checks: ["rate>0.99"],
    dropped_iterations: ["count==0"],
    "http_req_duration{expected_response:true}": ["p(95)<300"],
  },
};

const BASE = __ENV.BASE_URL || "http://localhost:8000";
const HEADERS = { Authorization: `Bearer ${__ENV.PERF_TOKEN}` };

export default function () {
  const list = http.get(`${BASE}/api/v1/tasks?limit=50`, { headers: HEADERS });
  check(list, { "list 200": (r) => r.status === 200 });
  const search = http.get(`${BASE}/api/v1/search/tasks?q=deploy`, { headers: HEADERS });
  check(search, { "search 200": (r) => r.status === 200 });
}
