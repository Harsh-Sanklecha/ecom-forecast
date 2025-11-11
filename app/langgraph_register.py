from langchain import LLMChain, PromptTemplate
from langchain.agents import Tool

def build_tools(chroma, embed_fn):
    def retrieve_fn(q):
        return chroma.query_by_text(q, embed_fn)
    def forecast_fn(payload):
        return run_36_month_forecast(payload["start_month"], payload["assumptions"])

    tools = [
        Tool(name="retrieve_kg", func=retrieve_fn, description="Retrieve KG nodes relevant to revenue drivers"),
        Tool(name="run_forecast", func=forecast_fn, description="Run 36-month forecast using assumptions")
    ]
    return tools
