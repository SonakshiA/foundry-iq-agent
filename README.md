# Foundry IQ Agent

A Python sample that connects to an **Azure AI Foundry** agent backed by **Foundry IQ** — Microsoft's intelligent, knowledge-grounded retrieval system built on Azure AI Search.

## What is Foundry IQ?

Foundry IQ extends Azure AI Foundry agents with enterprise knowledge retrieval. It sits between your agent and your data, providing:

- **Auto-managed indexing** — Automatic document chunking, vector embedding generation, and indexing. No manual ingestion pipelines required.
- **Intelligent retrieval (Agentic Retrieval)** — LLM-powered query decomposition, parallel search across sources, and semantic reranking for complex questions.
- **Permission-aware retrieval** — Access control lists from SharePoint, OneLake, and Azure Blob Storage are automatically synchronized and enforced at query time.
- **Citation-backed responses** — Every answer references the source documents it was drawn from.

### The Three Pillars of Foundry IQ

| Pillar | Description |
|---|---|
| **Knowledge Sources** | Raw data connections (Azure Blob Storage, SharePoint, OneLake). Documents are auto-chunked, auto-embedded, and ACLs are auto-synced. |
| **Knowledge Base** | A unified, queryable index built from one or more knowledge sources. Multiple agents can share the same knowledge base. |
| **Agentic Retrieval** | An LLM-assisted retrieval pipeline exposed to the agent as an MCP tool (`knowledge_base_retrieve`). |

## Architecture

```
Your App
   │
   │  openai_client.responses.create()
   ▼
Azure AI Foundry Agent Service  (product-expert-foundry-agent / gpt-4.1)
   │
   │  MCP tool call: knowledge_base_retrieve
   ▼
Foundry IQ  (Azure AI Search MCP endpoint)
   │
   │  Hybrid search (keyword + vector) with semantic reranking
   ▼
Knowledge Base  ←  Knowledge Source (Azure Blob Storage: Contoso product PDFs)
```

### MCP Approval Flow

The agent's knowledge base MCP server is configured with `require_approval='always'`. This means the agent pauses before each tool call and waits for explicit approval:

```
Initial response ──► output contains McpApprovalRequest (no output_text yet)
        │
        ▼
Send mcp_approval_response (approve: True) via previous_response_id
        │
        ▼
Agent executes knowledge_base_retrieve, gets results, generates final answer
        │
        ▼
Response contains output_text  ✓
```

## Project Structure

```
foundry-iq-agent/
├── foundry_iq_agent.py   # Main script
├── .env                  # Environment configuration (not committed)
└── .venv/                # Python virtual environment
```

## Prerequisites

- Python 3.13+
- An [Azure subscription](https://azure.microsoft.com/free/)
- An Azure AI Foundry project with:
  - A deployed agent (`product-expert-foundry-agent`) configured with Foundry IQ
  - A knowledge base connected to the agent via MCP

## Setup

1. **Clone / open the project** in VS Code.

2. **Create and activate a virtual environment:**
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

3. **Install dependencies:**
   ```powershell
   pip install azure-ai-projects>=2.0.0 azure-identity python-dotenv
   ```

4. **Configure the `.env` file:**
   ```
   ENDPOINT=https://<your-foundry-resource>.services.ai.azure.com/api/projects/<your-project>
   ```
   Find your endpoint in the Foundry portal under **Project settings**.

5. **Sign in to Azure:**
   ```powershell
   az login --tenant <your-tenant-id>
   ```

## Usage

```powershell
python foundry_iq_agent.py
```

The script sends the question *"What types of tents does Contoso offer?"* to the agent and automatically handles MCP knowledge base approval requests until a final grounded response is returned.

## How the Code Works

```python
# 1. Connect to the Foundry project
project_client = AIProjectClient(credential=DefaultAzureCredential(), endpoint=ENDPOINT)
openai_client = project_client.get_openai_client()

# 2. Reference the published agent version
agent_ref = {"agent_reference": {"name": my_agent, "version": my_version, "type": "agent_reference"}}

# 3. Send the initial question
response = openai_client.responses.create(
    input=[{"role": "user", "content": "What types of tents does Contoso offer?"}],
    extra_body=agent_ref,
)

# 4. Approve MCP tool calls until the agent produces a text response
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

print(response.output_text)
```

## References

- [Building Knowledge-Grounded AI Agents with Foundry IQ](https://techcommunity.microsoft.com/blog/AzureDevCommunityBlog/building-knowledge-grounded-ai-agents-with-foundry-iq/4499683)
- [MS Learn: Integrate an AI agent with Foundry IQ](https://microsoftlearning.github.io/mslearn-ai-agents/Instructions/Exercises/04-integrate-agent-with-foundry-iq.html)
- [Azure AI Projects SDK](https://pypi.org/project/azure-ai-projects/)
- [Foundry Agent Service docs](https://learn.microsoft.com/azure/ai-services/agents/)
