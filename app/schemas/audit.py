from pydantic import BaseModel


class AuditEventRead(BaseModel):
    id: int
    action: str
    resource: str
    resource_id: int | None
    method: str
    path: str
    status_code: int
    created_at: str
