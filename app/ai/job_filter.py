from langchain.chat_models import init_chat_model

from app.ai.prompts.job_filter_prompt import job_filter_system_prompt

from langchain_core.prompts import ChatPromptTemplate
from app.config.settings import settings
from app.schemas.job_filter_output import JobFilterOutput

prompt = ChatPromptTemplate.from_messages([
    ('system',job_filter_system_prompt),
    ('human','{job_details}')
])

llm_model = init_chat_model(settings.llm_model,
                api_key = settings.llm_api_key.get_secret_value(),
                temperature=0
                ).with_structured_output(JobFilterOutput)

def filter_job(job_details: str) -> JobFilterOutput:
    with open(settings.job_filter_criteria_path, 'r') as file:
        return llm_model.invoke(
            prompt.invoke({
                'USER_FILTERING_INSTRUCTIONS' : file.read(),
                'job_details':job_details
                 }))
