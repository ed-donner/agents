from pydantic import BaseModel, Field, ConfigDict

class WebSearchItem(BaseModel):
    reason: str = Field(description="Your reasoning for why this search is important to the query.")
    query: str = Field(description="The search term to use for the web search.")

class WebSearchPlan(BaseModel):
    searches : list[WebSearchItem] = Field(description="A list of web searches to perform to best answer the query.")    

class ReportData(BaseModel):
    model_config = ConfigDict(extra="forbid")

    short_summary: str = Field(
        description="A brief summary in exactly 2 sentences. Maximum 60 words."
    )

    markdown_report: str = Field(
        min_length=5000,
        description="A detailed report of at least 1000 words, covering every research topic completely."
    )

    followup_questions: list[str] = Field(
        min_length=3,
        max_length=3,
        description="Exactly 3 short follow-up research questions."
    )

    