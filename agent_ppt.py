"""
Data Analysis Agent (PowerPoint version)

A simple agent that analyzes sales data, generates a plot,
and writes the results into a PowerPoint presentation.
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
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.enum.text import PP_ALIGN

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

load_dotenv()

# Path for the generated PowerPoint file
PPT_OUTPUT = "sales_analysis.pptx"

# ---------------------------------------------------------------------------
# Backend: sandboxed shell for file operations and command execution
# ---------------------------------------------------------------------------

backend = LocalShellBackend(root_dir=".",
                            env={"PATH": "/usr/bin:/bin"},
                            virtual_mode=False)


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

    text_buf = io.StringIO()
    writer = csv.writer(text_buf)
    writer.writerows(data)
    csv_bytes = text_buf.getvalue().encode("utf-8")
    text_buf.close()

    backend.upload_files([("./sales_data.csv", csv_bytes)])


# ---------------------------------------------------------------------------
# PowerPoint helper: internal presentation state
# ---------------------------------------------------------------------------

# Module-level storage for the Presentation object (persists across tool calls)
_prs_storage: dict[str, Presentation] = {}

def _ensure_prs() -> Presentation:
    """Return the existing Presentation or create a new blank one."""
    try:
        return _prs_storage["prs"]
    except KeyError:
        prs = Presentation()
        _prs_storage["prs"] = prs
        return prs


# ---------------------------------------------------------------------------
# Tool: add content to the PowerPoint presentation
# ---------------------------------------------------------------------------

@tool(parse_docstring=True)
def ppt_add_slide(title: str, body: str, image_path: str | None = None) -> str:
    """Add a slide to the PowerPoint presentation.  Optionally embed an image
    (e.g. a plot) on the slide.

    Args:
        title: (str) slide title text.
        body: (str) body / analysis text for the slide.
        image_path: (str | None) path to an image file inside the backend
                    filesystem to place on the slide.
    """
    prs = _ensure_prs()
    slide_layout = prs.slide_layouts[1]  # Title and Content layout
    slide = prs.slides.add_slide(slide_layout)

    # Set title
    title_placeholder = slide.shapes.title
    title_placeholder.text = title

    # Set body
    body_placeholder = slide.placeholders[1]
    body_placeholder.text = body

    # Optionally embed an image (e.g. the generated plot)
    if image_path:
        files = backend.download_files([image_path])
        # Add the image below the text placeholders
        left = Inches(1)
        top = Inches(3)
        width = Inches(6)
        height = Inches(3.5)
        # Save to a temporary bytes buffer for python-pptx
        import io as _io
        image_stream = _io.BytesIO(files[0].content)
        slide.shapes.add_picture(image_stream, left, top, width, height)

    return f"Slide '{title}' added."


@tool(parse_docstring=True)
def ppt_save() -> str:
    """Save the PowerPoint presentation to disk."""
    prs = _ensure_prs()
    prs.save(PPT_OUTPUT)
    return f"Presentation saved to {PPT_OUTPUT}."


# ---------------------------------------------------------------------------
# Create the agent
# ---------------------------------------------------------------------------

def _build_agent():
    """Construct the LangGraph-based deep agent with PowerPoint access."""
    checkpointer = InMemorySaver()

    agent = create_deep_agent(
        model="google_genai:gemini-3.5-flash",
        tools=[ppt_add_slide, ppt_save],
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
            "beautiful plot. When finished, create a PowerPoint presentation "
            "with at least 3 slides: "
            "(1) a title slide with 'Sales Data Analysis', "
            "(2) a slide with your analysis and insights, "
            "(3) a slide showing the plot image. "
            "Use ppt_add_slide to add each slide and ppt_save when done."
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