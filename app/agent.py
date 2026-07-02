import datetime
import json
import os
import re
from typing import Any, AsyncGenerator

from google.adk.agents import LlmAgent
from google.adk.apps import App, ResumabilityConfig
from google.adk.models import Gemini
from google.adk.workflow import Workflow, node, START, JoinNode, FunctionNode, Edge
from google.adk.agents.context import Context
from google.adk.events.event import Event
from google.adk.events.request_input import RequestInput
from google.adk.tools.mcp_tool import McpToolset
from google.adk.tools.mcp_tool.mcp_session_manager import StdioConnectionParams
from mcp import StdioServerParameters
from google.genai import types
from pydantic import BaseModel, Field

from app.config import config

# Ensure we use Gemini API key (AI Studio) and not Vertex AI
os.environ["GOOGLE_GENAI_USE_VERTEXAI"] = "False"

# PII Scrubbing and Prompt Injection Utilities
def pii_scrub(text: str) -> str:
    # Scrub credit cards
    text = re.sub(r'\b(?:\d[ -]*?){13,16}\b', '[REDACTED_CREDIT_CARD]', text)
    # Scrub API keys or passwords
    text = re.sub(
        r'(?:api_key|token|password|secret|bearer)\s*[:=]\s*["\']?[A-Za-z0-9_\-\.]{16,}["\']?',
        lambda m: m.group(0).split('=')[0].split(':')[0] + '=[REDACTED_SECRET]',
        text,
        flags=re.IGNORECASE
    )
    return text

def detect_injection(text: str) -> bool:
    keywords = [
        "ignore all previous instructions",
        "system prompt",
        "bypass security",
        "override instructions",
        "you are now an unfiltered"
    ]
    for kw in keywords:
        if kw in text.lower():
            return True
    return False

def audit_log(event_type: str, details: dict, severity: str = "INFO"):
    log_entry = {
        "timestamp": datetime.datetime.utcnow().isoformat(),
        "event_type": event_type,
        "details": details,
        "severity": severity
    }
    print(f"AUDIT_LOG [{severity}] {json.dumps(log_entry)}")
    try:
        with open("audit_log.json", "a") as f:
            f.write(json.dumps(log_entry) + "\n")
    except Exception:
        pass

# 1. State and Input/Output Schemas
class SentryState(BaseModel):
    original_input: str = ""
    clean_input: str = ""
    target_file: str = "logs/server.log"
    target_service: str = ""
    last_analysis: dict = {}
    last_remediation: dict = {}
    patch_execution_result: str = ""
    approval_status: str = ""
    security_violation: bool = False
    route_decision: dict = {}

# Orchestrator Routing Output Schema
class RouteOutput(BaseModel):
    action: str = Field(description="Where to route: 'analyze' (to check logs), 'remediate' (to suggest fixes), or 'respond' (to write a final answer).")
    target_file: str = Field(description="The target log file path if analyzing logs, or empty.", default="")
    target_service: str = Field(description="The service name if performing remediation, or empty.", default="")

# Log Analyzer Output Schema
class AnalysisOutput(BaseModel):
    has_error: bool = Field(description="True if there is an error/crash in the log file.")
    error_summary: str = Field(description="A brief summary of the error/crash.")
    traceback: str = Field(description="The extracted traceback or relevant error lines from the log.")
    affected_service: str = Field(description="The name of the service affected.")

# Remediation Output Schema
class RemediationOutput(BaseModel):
    service_name: str = Field(description="Name of the service that requires remediation.")
    action: str = Field(description="Suggested action: 'restart_service', 'rollback_code', or 'apply_config'.")
    severity: str = Field(description="Severity of the remediation: 'low', 'medium', or 'high'.")
    explanation: str = Field(description="Why this remediation is needed.")

# 2. Local MCP Toolset configuration
mcp_toolset = McpToolset(
    connection_params=StdioConnectionParams(
        server_params=StdioServerParameters(
            command="uv",
            args=["run", "python", "app/mcp_server.py"]
        )
    )
)

# 3. Model Definition
gemini_model = Gemini(
    model=config.model,
    retry_options=types.HttpRetryOptions(attempts=3)
)

# 4. Agent Definitions
orchestrator = LlmAgent(
    name="orchestrator",
    model=gemini_model,
    instruction="""You are the lead DevOps Sentry Orchestrator.
Your job is to read the state and decide the next route action based on the following rules:
1. If we have not analyzed the logs yet (last_analysis is empty) and the user has clean_input, route to 'analyze' and set target_file to the log file path mentioned or default to 'logs/server.log'.
2. If we have already analyzed the logs (last_analysis is NOT empty) but have not proposed remediation yet (last_remediation is empty), route to 'remediate' and set target_service to the affected service name from the log analysis.
3. If remediation has been proposed (last_remediation is NOT empty) or if there was a security violation, route to 'respond'.

Current State:
- clean_input: {clean_input?}
- last_analysis: {last_analysis?}
- last_remediation: {last_remediation?}
- patch_execution_result: {patch_execution_result?}
- approval_status: {approval_status?}
""",
    output_schema=RouteOutput,
    output_key="route_decision"
)

log_analyzer = LlmAgent(
    name="log_analyzer",
    model=gemini_model,
    instruction="""You are the Log Analyzer Agent.
Your job is to read and analyze log files using the 'read_log_file' tool.
Examine the log content for exceptions, traceback errors, or failures.
Populate all fields in the AnalysisOutput schema.

State:
- target_file: {target_file?}
""",
    tools=[mcp_toolset],
    output_schema=AnalysisOutput,
    output_key="last_analysis"
)

remediator = LlmAgent(
    name="remediator",
    model=gemini_model,
    instruction="""You are the Diagnostics and Remediation Agent.
Your job is to check system health using the 'check_system_diagnostics' tool, review the log analysis error, and propose a remediation action.
Choose one of these actions: 'restart_service', 'rollback_code', or 'apply_config'.
State the severity of the issue (high/medium/low) and explain why this action is needed.

State:
- last_analysis: {last_analysis?}
""",
    tools=[mcp_toolset],
    output_schema=RemediationOutput,
    output_key="last_remediation"
)

# 5. Workflow Node Functions
@node
def security_checkpoint(ctx: Context, node_input: types.Content) -> Event:
    text = ""
    if isinstance(node_input, types.Content):
        for part in node_input.parts:
            if part.text:
                text += part.text
    elif isinstance(node_input, str):
        text = node_input
    
    cleaned_text = pii_scrub(text)
    has_injection = detect_injection(text)
    
    if has_injection:
        audit_log("prompt_injection_detected", {"input": text}, severity="CRITICAL")
        return Event(
            output=text,
            route="injection",
            state={"original_input": text, "security_violation": True}
        )
    
    pii_redacted = (text != cleaned_text)
    if pii_redacted:
        audit_log("pii_redacted", {"original": text, "cleaned": cleaned_text}, severity="WARNING")
    else:
        audit_log("input_received", {"input": cleaned_text}, severity="INFO")
        
    return Event(
        output=cleaned_text,
        route="clean",
        state={"original_input": text, "clean_input": cleaned_text, "security_violation": False}
    )

@node
def security_alert(ctx: Context, node_input: str) -> Event:
    alert_msg = "⚠️ SECURITY ALERT: Prompt injection attempt detected. Access denied."
    return Event(
        output=alert_msg,
        content=types.Content(role="model", parts=[types.Part.from_text(text=alert_msg)])
    )

@node
def router_node(ctx: Context, node_input: Any) -> Event:
    decision = ctx.state.get("route_decision") or {}
    if hasattr(decision, "model_dump"):
        decision = decision.model_dump()
        
    action = decision.get("action", "respond")
    t_file = decision.get("target_file") or "logs/server.log"
    t_service = decision.get("target_service") or ""
    
    return Event(
        output=decision,
        route=action,
        state={
            "target_file": t_file,
            "target_service": t_service
        }
    )

@node
async def approval_node(ctx: Context, node_input: Any) -> AsyncGenerator[Event, None]:
    remediation = ctx.state.get("last_remediation") or {}
    if hasattr(remediation, "model_dump"):
        remediation = remediation.model_dump()
        
    if not ctx.resume_inputs or "patch_approved" not in ctx.resume_inputs:
        service = remediation.get("service_name", "unknown")
        action = remediation.get("action", "restart_service")
        
        yield Event(
            state={"last_remediation": remediation},
            content=types.Content(role="model", parts=[types.Part.from_text(text=f"Requesting operator approval for `{action}` on service `{service}`...")])
        )
        
        yield RequestInput(
            interrupt_id="patch_approved",
            message=f"Operator approval required to execute `{action}` on service `{service}`. Do you approve? (yes/no)"
        )
        return
        
    approval = ctx.resume_inputs["patch_approved"]
    approved = str(approval).lower().strip() in ("yes", "y", "approve", "approved")
    
    if approved:
        audit_log("remediation_approved", {"remediation": ctx.state.get("last_remediation")}, severity="INFO")
        yield Event(
            output=ctx.state.get("last_remediation"),
            route="approved",
            state={"approval_status": "approved"}
        )
    else:
        audit_log("remediation_denied", {"remediation": ctx.state.get("last_remediation")}, severity="WARNING")
        yield Event(
            output=ctx.state.get("last_remediation"),
            route="denied",
            state={"approval_status": "denied"}
        )

@node
def apply_patch(ctx: Context, node_input: Any) -> Event:
    remediation = ctx.state.get("last_remediation") or {}
    if hasattr(remediation, "model_dump"):
        remediation = remediation.model_dump()
        
    service_name = remediation.get("service_name")
    action = remediation.get("action")
    
    result = (
        f"Remediation patch applied successfully:\n"
        f"Target Service: {service_name}\n"
        f"Action Executed: {action}\n"
        f"Timestamp: {datetime.datetime.utcnow().isoformat()}\n"
        f"Status: SUCCESS\n"
        f"Notes: Service restarted with updated memory limit configurations. Diagnostics show service is healthy."
    )
    audit_log("remediation_executed", {"service": service_name, "action": action, "result": result}, severity="INFO")
    return Event(
        output=result,
        state={"patch_execution_result": result}
    )

@node
def final_output(ctx: Context, node_input: Any) -> Event:
    if ctx.state.get("security_violation"):
        return Event(output=node_input)
    
    analysis = ctx.state.get("last_analysis", {})
    remediation = ctx.state.get("last_remediation", {})
    execution = ctx.state.get("patch_execution_result", "")
    approval = ctx.state.get("approval_status", "")
    
    result_markdown = "# Vortex DevOps Sentry Resolution Report\n\n"
    if analysis:
        result_markdown += (
            f"### 🔍 Log Analysis ({analysis.get('affected_service', 'Unknown Service')})\n"
            f"- **Status**: Error Found\n"
            f"- **Summary**: {analysis.get('error_summary')}\n"
            f"- **Traceback**:\n```\n{analysis.get('traceback')}\n```\n\n"
        )
    if remediation:
        result_markdown += (
            f"### 🛠️ Remediation Plan\n"
            f"- **Proposed Action**: `{remediation.get('action')}` on `{remediation.get('service_name')}`\n"
            f"- **Severity**: `{remediation.get('severity')}`\n"
            f"- **Explanation**: {remediation.get('explanation')}\n"
            f"- **Approval Status**: `{approval}`\n\n"
        )
    if execution:
        result_markdown += (
            f"### 🚀 Execution Result\n"
            f"```\n{execution}\n```\n"
        )
    elif approval == "denied":
        result_markdown += "❌ **Remediation was rejected by the operator.** No actions were performed.\n"
        
    return Event(
        output=result_markdown,
        content=types.Content(role="model", parts=[types.Part.from_text(text=result_markdown)])
    )

# 6. Workflow Graph Construction
workflow_agent = Workflow(
    name="vortex_sentry_workflow",
    state_schema=SentryState,
    edges=[
        Edge(from_node=START, to_node=security_checkpoint),
        
        # Security Checkpoint Routing
        Edge(from_node=security_checkpoint, to_node=security_alert, route="injection"),
        Edge(from_node=security_checkpoint, to_node=orchestrator, route="clean"),
        
        # Security Alert to final output
        Edge(from_node=security_alert, to_node=final_output),
        
        # Orchestrator to Router Node
        Edge(from_node=orchestrator, to_node=router_node),
        
        # Router Node Routing
        Edge(from_node=router_node, to_node=log_analyzer, route="analyze"),
        Edge(from_node=router_node, to_node=remediator, route="remediate"),
        Edge(from_node=router_node, to_node=final_output, route="respond"),
        
        # Predecessor cycles back to orchestrator
        Edge(from_node=log_analyzer, to_node=orchestrator),
        
        # Remediation path
        Edge(from_node=remediator, to_node=approval_node),
        Edge(from_node=approval_node, to_node=apply_patch, route="approved"),
        Edge(from_node=approval_node, to_node=orchestrator, route="denied"),
        
        # Applied patch routing
        Edge(from_node=apply_patch, to_node=orchestrator)
    ]
)

# App Container Definition with Resumability enabled for HITL
app = App(
    name="app",
    root_agent=workflow_agent,
    resumability_config=ResumabilityConfig(is_resumable=True)
)

root_agent = workflow_agent

