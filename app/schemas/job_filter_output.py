from pydantic import BaseModel, Field
from typing import Literal

class JobFilterOutput(BaseModel):
    decision : Literal['apply','skip','review'] = Field(description="Choose apply if the job meets the user's criteria, skip if it does not, or review if the user explicitly requires review for this situation or important job information needed to apply the criteria is missing or ambiguous. Do not use review for irrelevant missing details.")
    reason : str = Field(description="Explain the decision using relevant job evidence and the user's criteria. If choosing review, identify the applicable user-specified review condition or the important information that is missing or ambiguous. Do not invent job facts.")
