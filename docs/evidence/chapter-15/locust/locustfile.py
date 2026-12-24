import os
import random
from locust import HttpUser, between, task

KEYWORDS = ["deploy", "invoice", "report", "task"]

class TaskUser(HttpUser):
    wait_time = between(1, 3)

    def on_start(self) -> None:
        self.client.headers["Authorization"] = f"Bearer {os.environ['PERF_TOKEN']}"

    @task(5)
    def list_tasks(self) -> None:
        self.client.get("/api/v1/tasks?limit=50")

    @task(2)
    def search(self) -> None:
        term = random.choice(KEYWORDS)
        self.client.get(f"/api/v1/search/tasks?q={term}")

    @task(1)
    def create_task(self) -> None:
        self.client.post(
            "/api/v1/tasks",
            json={
                "title": f"load-{random.randint(1, 10**9)}",
                "owner_id": os.environ["PERF_OWNER_ID"],
            },
        )
