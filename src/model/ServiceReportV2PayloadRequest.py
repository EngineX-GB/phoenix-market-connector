from pydantic import BaseModel


class ServiceReportV2PayloadRequest(BaseModel):
    user_id : str
    records : list[str]