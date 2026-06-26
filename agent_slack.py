"""
Data Analysis Agent

A simple agent that analyzes sales data, generates a plot,
and sends the results to a Slack channel.
"""

import csv
import io
import os

from deepagents import create_deep_agent
from deepagents.backends import LocalShellBackend
from dotenv import load_dotenv
from langchain.tools import tool
from langchain_core.utils.uuid import uuid7
from langgraph.checkpoint.memory import InMemorySaver
from slack_sdk import WebClient

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

# Load environment variables (SLACK_USER_TOKEN, etc.)
load_dotenv()

# Slack channel to post messages to (change to your own channel ID)
SLACK_CHANNEL = "C0BBSCKNHPT"

# ---------------------------------------------------------------------------
# Backend: sandboxed shell for file operations and command execution
# ---------------------------------------------------------------------------

backend = LocalShellBackend(root_dir=".", env={"PATH": "/usr/bin:/bin"})


# ---------------------------------------------------------------------------
# Helper: create and upload sample sales data
# ---------------------------------------------------------------------------

def _create_and_upload_sales_data() -> None:
    """Create an in-memory CSV of sample sales records and upload it
    to the backend so the agent can access it."""
    data = [
        ["Date", "Product", "Units Sold", "Revenue"],
        ["2025-08-01", "Widget A", 10, 250],
        ["2025-08-02", "Widget B", 5, 125],
        ["2025-08-03", "Widget A", 7, 175],
        ["2025-08-04", "Widget C", 3, 90],
        ["2025-08-05", "Widget B", 8, 200],
    ]

    # Write rows to an in-memory text buffer, then encode to bytes
    text_buf = io.StringIO()
    writer = csv.writer(text_buf)
    writer.writerows(data)
    csv_bytes = text_buf.getvalue().encode("utf-8")
    text_buf.close()

    # Make the CSV file available inside the backend sandbox
    backend.upload_files([("./sales_data.csv", csv_bytes)])


# ---------------------------------------------------------------------------
# Slack client setup
# ---------------------------------------------------------------------------

slack_token = os.environ["SLACK_USER_TOKEN"]
slack_client = WebClient(token=slack_token)


# ---------------------------------------------------------------------------
# Tool: send a message (and optionally a file) to Slack
# ---------------------------------------------------------------------------

@tool(parse_docstring=True)
def slack_send_message(text: str, file_path: str | None = None) -> str:
    """Send a message to Slack, optionally attaching a file (e.g. a plot).

    Args:
        text: (str) text content of the message.
        file_path: (str | None) path to a file inside the backend filesystem
                   to attach to the message.
    """
    if not file_path:
        # Text-only message
        slack_client.chat_postMessage(channel=SLACK_CHANNEL, text=text)
    else:
        # Download the file from the backend and upload it to Slack
        files = backend.download_files([file_path])
        slack_client.files_upload_v2(
            channel=SLACK_CHANNEL,
            content=files[0].content,
            initial_comment=text,
        )

    return "Message sent."


# ---------------------------------------------------------------------------
# Create the agent
# ---------------------------------------------------------------------------

def _build_agent():
    """Construct the LangGraph-based deep agent with Slack access."""
    checkpointer = InMemorySaver()

    agent = create_deep_agent(
        model="google_genai:gemini-3.5-flash",
        tools=[slack_send_message],
        backend=backend,
        checkpointer=checkpointer,
    )
    return agent


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

def main() -> None:
    """Upload sample data, create the agent, and run it against a
    fixed analysis prompt.  Results are streamed to stdout."""

    # Ensure the CSV file is available inside the backend
    _create_and_upload_sales_data()

    # Build the agent
    agent = _build_agent()

    # Create a unique thread ID for this conversation
    thread_id = str(uuid7())
    config = {"configurable": {"thread_id": thread_id}}

    # User prompt that drives the agent
    input_message = {
        "role": "user",
        "content": (
            "Analyze ./sales_data.csv in the current dir and generate a "
            "beautiful plot. When finished, send your analysis and the plot "
            "to Slack using the tool."
        ),
    }

    # Stream agent events and pretty-print each response
    stream = agent.stream_events(
        {"messages": [input_message]},
        config,
        version="v3",
    )
    for snapshot in stream.values:
        snapshot["messages"][-1].pretty_print()


if __name__ == "__main__":
    main()