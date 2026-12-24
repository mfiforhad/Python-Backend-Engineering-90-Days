import http from "k6/http";
import { check } from "k6";

const base = __ENV.BASE_URL || "http://127.0.0.1:8006";
const code = __ENV.WARM_CODE;
if (!code) throw new Error("Set WARM_CODE to a real, pre-created short code.");

export const options = {
  scenarios: {
    redirects: {
      executor: "constant-arrival-rate",
      rate: Number(__ENV.TARGET_RPS || 10000),
      timeUnit: "1s",
      duration: __ENV.DURATION || "60s",
      preAllocatedVUs: Number(__ENV.PREALLOCATED_VUS || 1000),
      maxVUs: Number(__ENV.MAX_VUS || 5000),
    },
  },
  thresholds: {
    http_req_failed: ["rate<0.001"],
    http_req_duration: ["p(95)<100"],
    dropped_iterations: ["count==0"],
    checks: ["rate>0.999"],
  },
};

export default function () {
  const response = http.get(`${base}/${code}`, { redirects: 0, tags: { route: "redirect" } });
  check(response, {
    "redirect status is 302": (r) => r.status === 302,
    "location header exists": (r) => Boolean(r.headers.Location),
  });
}
