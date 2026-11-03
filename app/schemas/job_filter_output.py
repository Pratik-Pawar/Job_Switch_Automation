from pydantic import BaseModel, Field
from typing import Literal

class JobFilterOutput(BaseModel):
    decision : Literal['apply','skip','review'] = Field(description="Choose apply if the job meets the user’s filtering instructions, skip if it does not, or review if the available information is insufficient or ambiguous. Do not use review merely because the job has a minor unknown detail; use it when that detail prevents a reliable decision.")
    reason : str = Field(description="Explain why you chose the decision, using only the supplied filtering instructions and job information. Include the relevant evidence—such as the job title, description, salary, or location—and explain how it supports the decision. For review, say what is unclear or missing and what information would help the user decide. Do not invent facts.")