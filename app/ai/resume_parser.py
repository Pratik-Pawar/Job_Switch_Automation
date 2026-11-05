from app.ai.prompts.resume_parser_prompt import resume_parser_system_prompt
from langchain.chat_models import init_chat_model
from app.schemas.resume import Resume
from app.config.settings import settings
from app.ai.resume_text_extractor import extract_resume_text
import yaml

def parse_resume_and_save():
    llm_init_kwargs = {"temperature": 0, **settings.llm_model_kwargs}
    llm_init_kwargs["api_key"] = settings.llm_api_key.get_secret_value()
    llm_model = init_chat_model(
        settings.llm_model, **llm_init_kwargs
    ).with_structured_output(Resume)

    parsed_resuma = llm_model.invoke([('system',resume_parser_system_prompt),
                                      ('human',extract_resume_text())])

    settings.parsed_resume_yaml_path.parent.mkdir(parents=True, exist_ok=True)
    with open(settings.parsed_resume_yaml_path, 'w', encoding='utf-8') as file:
        yaml.safe_dump(parsed_resuma.model_dump(mode="json"),file ,sort_keys=False)


