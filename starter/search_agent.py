import os

from google.adk.agents import Agent
from google.adk.tools import AgentTool, google_search


# Read the search agent's instructions.
script_dir = os.path.dirname(os.path.abspath(__file__))
instruction_file_path = os.path.join(script_dir, "search-prompt.txt")

with open(instruction_file_path, "r", encoding="utf-8") as f:
    instruction = f.read()


# Gemini Flash is selected for its balance of response speed
# and grounded search capabilities.
# The search agent has its own model configuration.
search_agent = Agent(
    name="bird_knowledge_search_agent",
    model="gemini-3.5-flash",
    description=(
        "A specialized search agent that uses Google Search "
        "to answer general questions about birds, bird species, "
        "bird diets, habitats, and bird care."
    ),
    instruction=instruction,
    tools=[google_search],
)

# Wrap the search agent so the root agent can delegate questions.
bird_search_tool = AgentTool(agent=search_agent)