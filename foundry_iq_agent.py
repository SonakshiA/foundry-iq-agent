from azure.identity import DefaultAzureCredential
from azure.ai.projects import AIProjectClient
from dotenv import load_dotenv
import os

load_dotenv()

ENDPOINT = os.getenv("ENDPOINT")

project_client = AIProjectClient(
    credential=DefaultAzureCredential(), 
    endpoint=ENDPOINT)

my_agent = "product-expert-foundry-agent"
my_version = "4"

openai_client = project_client.get_openai_client()

agent_ref = {"agent_reference": {"name": my_agent, "version": my_version, "type": "agent_reference"}}

response = openai_client.responses.create(
    input=[{"role": "user", "content": "What types of tents does Contoso offer?"}],
    extra_body=agent_ref,
)

print(response)

# The agent's MCP knowledge base requires approval before each tool call.
# Loop until the agent produces a final text response.
while not response.output_text:
    approval_requests = [item for item in response.output if item.type == "mcp_approval_request"]
    if not approval_requests:
        break
    approvals = [
        {"type": "mcp_approval_response", "approve": True, "approval_request_id": req.id}
        for req in approval_requests
    ]
    response = openai_client.responses.create(
        previous_response_id=response.id,
        input=approvals,
        extra_body=agent_ref,
    )

print(f"Response: {response.output_text}")