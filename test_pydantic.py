from pydantic import BaseModel
class HealthCheck(BaseModel):
    status: str
    ollama_reachable: bool
    model_available: bool
    version: str

print(HealthCheck(status="test", ollama_reachable=True, model_available=False, version="1"))
