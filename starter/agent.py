import os

from google.adk.agents import Agent
from google.adk.sessions import InMemorySessionService
from toolbox_core import ToolboxSyncClient

from .datastore import search_store_documents
from .search_agent import bird_search_tool

# Configure short-term session storage.
# Conversation history is kept in memory for the active session.
session_service = InMemorySessionService()

# Read instructions from the prompt file.
script_dir = os.path.dirname(os.path.abspath(__file__))
instruction_file_path = os.path.join(script_dir, "agent-prompt.txt")

with open(instruction_file_path, "r", encoding="utf-8") as f:
    instruction = f.read()

# Connect to the MCP Toolbox server.
toolbox_url = os.environ.get(
    "TOOLBOX_URL",
    "http://127.0.0.1:5000"
)

db_client = ToolboxSyncClient(toolbox_url)

# Load the product pricing tool.
product_price_tool = db_client.load_tool("get-product-price")

tools = [
    product_price_tool,
    search_store_documents,
    bird_search_tool
]

# Gemini Flash is selected for its balance of response speed
# and reasoning capability in customer service conversations.
# We will compare it against the other required models.
root_agent = Agent(
    name="bettys_bird_assistant",
    model="gemini-3.5-flash",
    description=(
        "A customer service assistant for Betty's Bird Boutique "
        "that answers questions about birds, store information, "
        "and available products."
    ),
    instruction=instruction,
    tools=tools,
)