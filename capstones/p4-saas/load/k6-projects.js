import http from "k6/http";
import { check } from "k6";

const BASE_URL = __ENV.BASE_URL || "http://127.0.0.1:8004";
const TARGET_RPS = Number(__ENV.TARGET_RPS || 100);
const DURATION = __ENV.DURATION || "60s";

export const options = {
  scenarios: {
    tenant_project_reads: {
      executor: "constant-arrival-rate",
      rate: TARGET_RPS,
      timeUnit: "1s",
      duration: DURATION,
      preAllocatedVUs: 50,
      maxVUs: 500,
      gracefulStop: "30s",
    },
  },
  thresholds: {
    http_req_failed: ["rate<0.01"],
    http_req_duration: ["p(95)<300", "p(99)<750"],
    checks: ["rate>0.99"],
    dropped_iterations: ["count==0"],
  },
  summaryTrendStats: ["avg", "med", "p(90)", "p(95)", "p(99)", "max"],
};

export function setup() {
  const login = http.post(
    `${BASE_URL}/api/v1/auth/login`,
    JSON.stringify({
      tenant_slug: __ENV.P4_TENANT_SLUG,
      email: __ENV.P4_EMAIL,
      password: __ENV.P4_PASSWORD,
    }),
    { headers: { "Content-Type": "application/json" } },
  );
  check(login, { "login succeeded": (r) => r.status === 200 });
  if (login.status !== 200) {
    throw new Error(`P4 login failed: HTTP ${login.status}`);
  }
  return { token: login.json("access_token") };
}

export default function (data) {
  const response = http.get(`${BASE_URL}/api/v1/projects`, {
    headers: { Authorization: `Bearer ${data.token}` },
    tags: { operation: "tenant_project_list" },
  });
  check(response, { "project list returned 200": (r) => r.status === 200 });
}
