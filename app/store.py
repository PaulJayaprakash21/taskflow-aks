"""Where tasks are saved: memory when running locally, Azure Table Storage on AKS."""
import os

PARTITION = "tasks"


class MemoryStore:
    def __init__(self):
        self.tasks = {}

    def list(self):
        return list(self.tasks.values())

    def get(self, task_id):
        return self.tasks.get(task_id)

    def save(self, task):
        self.tasks[task["id"]] = task
        return task

    def delete(self, task_id):
        self.tasks.pop(task_id, None)


class TableStore:
    def __init__(self, endpoint):
        from azure.data.tables import TableServiceClient
        from azure.identity import DefaultAzureCredential

        # Signs in with the pod's managed identity, so there is no storage key to keep
        service = TableServiceClient(endpoint=endpoint, credential=DefaultAzureCredential())
        self.table = service.get_table_client("tasks")

    def _to_task(self, row):
        return {
            "id": row["RowKey"],
            "title": row["title"],
            "done": row["done"],
            "created_at": row["created_at"],
        }

    def list(self):
        rows = self.table.query_entities(f"PartitionKey eq '{PARTITION}'")
        return [self._to_task(row) for row in rows]

    def get(self, task_id):
        from azure.core.exceptions import ResourceNotFoundError

        try:
            return self._to_task(self.table.get_entity(PARTITION, task_id))
        except ResourceNotFoundError:
            return None

    def save(self, task):
        row = {k: v for k, v in task.items() if k != "id"}
        self.table.upsert_entity({"PartitionKey": PARTITION, "RowKey": task["id"], **row})
        return task

    def delete(self, task_id):
        self.table.delete_entity(PARTITION, task_id)


def build_store():
    endpoint = os.getenv("TABLE_ENDPOINT")
    return TableStore(endpoint) if endpoint else MemoryStore()
