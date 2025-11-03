"""
Integration tests covering workflow persistence and API behavior.
"""
from pathlib import Path

import pytest

from application.container import UseCaseContainer
from domain.entities import ExecutionStatus, NodeType
from tasks import execute_workflow_task


def _read_file_bytes(path: str) -> bytes:
    with open(path, "rb") as f:
        return f.read()


def test_use_case_workflow_execution(
    use_case_container: UseCaseContainer,
    sample_pdf_path: str,
):
    """End-to-end workflow execution using application use cases."""
    container = use_case_container

    # Create workflow and persist
    workflow = container.create_workflow.execute("Integration Workflow")
    fetched = container.get_workflow.execute(workflow.id)
    assert fetched is not None
    assert fetched.id == workflow.id

    # Upload PDF
    pdf_bytes = _read_file_bytes(sample_pdf_path)
    uploaded = container.upload_file.execute(
        workflow_id=workflow.id,
        filename="DesignDocSample.pdf",
        content_type="application/pdf",
        file_content=pdf_bytes,
    )
    assert Path(uploaded.file_path).exists()

    # Add nodes for extract -> LLM -> formatter
    extract_node = container.add_node.execute(
        workflow.id,
        NodeType.EXTRACT_TEXT,
        {"file_path": uploaded.file_path},
    )
    assert extract_node.config["file_path"] == uploaded.file_path

    container.add_node.execute(
        workflow.id,
        NodeType.GENERATIVE_AI,
        {
            "provider": "gemini",
            "prompt": "Summarise the document",
            "model": "stub-model",
        },
    )
    container.add_node.execute(
        workflow.id,
        NodeType.FORMATTER,
        {"rules": [{"type": "to_uppercase"}]},
    )

    # Start execution (should persist as pending)
    execution = container.start_workflow_execution.execute(workflow.id)
    assert execution.status == ExecutionStatus.PENDING

    # Process execution synchronously (simulating worker)
    processed = container.process_workflow_execution.execute(execution.id)
    assert processed.status == ExecutionStatus.COMPLETED
    assert processed.output_data is not None
    assert processed.output_data["text"]
    assert processed.output_data["text"].isupper()
    assert "LLM" in processed.output_data["text"]


@pytest.mark.integration
def test_api_workflow_lifecycle(
    api_client,
    sample_pdf_path: str,
):
    """Full workflow lifecycle through HTTP API endpoints."""
    # Create workflow
    resp = api_client.post("/workflows", json={"name": "API Workflow"})
    assert resp.status_code == 200
    workflow = resp.json()
    workflow_id = workflow["id"]

    # Upload PDF
    with open(sample_pdf_path, "rb") as f:
        files = {"file": ("DesignDocSample.pdf", f, "application/pdf")}
        upload_resp = api_client.post(f"/workflows/{workflow_id}/files", files=files)
    assert upload_resp.status_code == 200
    upload_data = upload_resp.json()

    # Add extractor node
    resp = api_client.post(
        f"/workflows/{workflow_id}/nodes",
        json={
            "node_type": "extract_text",
            "config": {"file_path": upload_data["file_path"]},
        },
    )
    assert resp.status_code == 200

    # Add formatter node
    resp = api_client.post(
        f"/workflows/{workflow_id}/nodes",
        json={
            "node_type": "formatter",
            "config": {"rules": [{"type": "to_uppercase"}]},
        },
    )
    assert resp.status_code == 200

    # Start workflow run
    run_resp = api_client.post(f"/workflows/{workflow_id}/run")
    assert run_resp.status_code == 200
    run_data = run_resp.json()
    exec_id = run_data["execution_id"]
    assert run_data["status"] == "pending"

    # Execute worker task manually to simulate async processing
    task_result = execute_workflow_task(exec_id)
    assert task_result["status"] == "completed"

    # Check status via API
    status_resp = api_client.get(f"/workflows/{workflow_id}/executions/{exec_id}")
    assert status_resp.status_code == 200
    status_data = status_resp.json()
    assert status_data["status"] == "completed"
    assert status_data["output_data"]["text"].isupper()
