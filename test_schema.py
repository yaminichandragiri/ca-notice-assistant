from backend.models.schemas import NoticeAnalysis
import json

schema = NoticeAnalysis.model_json_schema()
print(json.dumps(schema, indent=2))
