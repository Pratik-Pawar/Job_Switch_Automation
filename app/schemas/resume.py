from pydantic import BaseModel, Field
from typing import List


class ProfessionalExperience(BaseModel) : 
    job_title : str | None = Field(default=None,description="Copy the role title exactly as it appears in the resume. Do not shorten, expand, or reword it.")
    company_name : str | None = Field(default=None,description="Copy the company or organization name exactly as it appears. Do not correct or infer the name.")
    time_period : str | None = Field(default=None,description="Copy the date range exactly as shown, including words such as “Present.” Do not calculate, expand, or reformat the dates.")
    project_name : str | None = Field(default=None,description="Copy the project name exactly as written, if one is given for this experience.")
    description : str | None = Field(default=None,description="Copy the responsibilities and accomplishments exactly as written. Preserve every word, spelling, capitalization, and punctuation mark. Do not paraphrase, summarize, correct errors, or combine bullets. Keep separate bullets as separate items or preserve their original line breaks.")

class PersonalProject(BaseModel) : 
    project_name : str | None = Field(default=None,description="Copy the project name or heading exactly as written.")
    time_period : str | None = Field(default=None,description="Copy the project dates or duration exactly as shown, if present.")
    skills_and_technologies : List[str] = Field(default_factory=list,description="Copy each skill or technology exactly as written anywhere in this project entry, including its name, skills list, or description. Do not infer a technology that the resume does not explicitly mention. Preserve the original wording, spelling, and capitalization.")
    description : str | None = Field(default=None,description="Copy the project description exactly as written. Do not paraphrase, summarize, correct errors, or add details. Preserve its original sentences or bullets.")

class Education(BaseModel) : 
    institution_name : str | None = Field(default=None,description="Copy a general institution name exactly as written when the resume does not separately identify it as a college or university. Do not repeat the same name in multiple fields.")
    college_name : str | None = Field(default=None,description="Copy the college name exactly as written, when explicitly provided. Do not infer it from the university name.")
    university_name : str | None = Field(default=None,description="Copy the university name exactly as written, when explicitly provided. Do not infer it from the college name.")
    degree : str | None = Field(default=None,description="Copy the degree exactly as it appears, when provided.")
    field_of_study : str | None = Field(default=None,description="Copy the subject or specialization exactly as it appears, when provided.")
    time_period : str | None = Field(default=None,description="Copy the dates exactly as they appear, when provided.")
    graduation_year : str | None = Field(default=None,description="Copy the graduation year exactly as written, when provided.")
    grade_or_gpa : str | None = Field(default=None,description="Copy the grade or GPA exactly as written, when provided.")


class Certificate (BaseModel) : 
    name : str | None = Field(default=None,description="Copy the certificate or certification name exactly as written.")
    issuer : str | None = Field(default=None,description="Copy the issuing organization exactly as written, if present.")
    date : str | None = Field(default=None,description="Copy the certificate date exactly as written, if present.")


class Resume(BaseModel) : 
    """Structured resume information extracted for job matching.
    Copy all text fields exactly as written in the resume, preserving every word, spelling, capitalization, and punctuation mark.
    Do not paraphrase, summarize, correct errors, infer missing details, or combine content from separate entries.
    Keep separate roles, bullets, projects, education entries, and certificates distinct.
    Leave information absent when it is not stated in the resume."""

    summary : str | None = Field(default=None,description="Copy the complete professional summary exactly as it appears in the resume. Preserve every word, spelling, capitalization, and punctuation mark. Do not paraphrase, summarize, correct errors, or add information.")
    skills_and_technologies : List[str] = Field(default_factory=list,description="Copy each skill or technology exactly as written in the resume’s skills, experience, and project sections. Go through professional experience section, it's description personal projects and it's description, In this field if u find any keyword which can also consider as skill or  technology add that also in this list. Do not rename, normalize, correct, infer, or omit terms. Preserve the original wording and capitalization.")
    professional_experience : List[ProfessionalExperience] = Field(default_factory=list,description="Extract each professional experience entry separately. Copy the role title, company, time period, project name, and description exactly as written in that entry. Do not combine information from different roles. Create an entry only when the resume contains information for it. Include the details that are available, and leave unavailable optional fields empty. Do not create a blank placeholder object; use an empty list when no entries are stated.")
    personal_projects : List [PersonalProject] = Field(default_factory=list,description="Extract each personal project separately. Copy its name, time period, technologies, and description exactly as written. Do not rewrite it as professional experience. Create an entry only when the resume contains information for it. Include the details that are available, and leave unavailable optional fields empty. Do not create a blank placeholder object; use an empty list when no entries are stated.")
    education : List[Education] = Field(default_factory=list,description="Extract each education entry separately. Copy available institution, college, university, degree, subject, date, and grade details exactly as written. Do not fill in details that are absent. Create an entry only when the resume contains information for it. Include the details that are available, and leave unavailable optional fields empty. Do not create a blank placeholder object; use an empty list when no entries are stated.")
    certificates : List[Certificate] = Field(default_factory=list,description="Copy each certificate or certification name exactly as written. Copy the issuer and date too, if present. Do not rename, correct, or infer certificates. Create an entry only when the resume contains information for it. Include the details that are available, and leave unavailable optional fields empty. Do not create a blank placeholder object; use an empty list when no entries are stated.")
    missing_or_unclear_details :List[str] = Field(default_factory=list,description="Add a short plain-language note when information is absent, ambiguous, apparently conflicting, or cannot confidently be associated with an entry. Do not guess or claim a fact is wrong when the resume does not establish that. Use an empty list when there are no such notes.")
