"""
E2E test for PDF text extraction and summarization workflow.
"""
from pathlib import Path
import pytest
from application.container import UseCaseContainer
from domain.entities import ExecutionStatus, NodeType

def _read_file_bytes(path: str) -> bytes:
    with open(path, "rb") as f:
        return f.read()

@pytest.mark.integration
def test_pdf_extraction_and_summarization(
    use_case_container: UseCaseContainer,
    sample_pdf_path: str,
):
    """
    Tests a complete workflow from PDF upload, text extraction, to summarization
    using a real LLM API call to Gemini.
    """
    container = use_case_container

    # 1. Create a workflow
    workflow = container.create_workflow.execute("PDF Summarization E2E Workflow")
    assert workflow is not None, "Workflow creation failed"

    # 2. Upload a PDF file
    pdf_bytes = _read_file_bytes(sample_pdf_path)
    uploaded_file = container.upload_file.execute(
        workflow_id=workflow.id,
        filename=Path(sample_pdf_path).name,
        content_type="application/pdf",
        file_content=pdf_bytes,
    )
    assert Path(uploaded_file.file_path).exists(), "PDF file upload failed"

    # 3. Add a text extraction node
    extract_node = container.add_node.execute(
        workflow_id=workflow.id,
        node_type=NodeType.EXTRACT_TEXT,
        config={"file_path": uploaded_file.file_path},
    )
    assert extract_node is not None, "Failed to add extract_text node"

    # 4. Add a generative AI (summarization) node
    ai_node = container.add_node.execute(
        workflow_id=workflow.id,
        node_type=NodeType.GENERATIVE_AI,
        config={
            "provider": "gemini",
            "model": "gemini-2.5-flash",
            "prompt": "Please summarize the following document in 3 sentences.",
            "temperature": 0.5,
        },
    )
    assert ai_node is not None, "Failed to add generative_ai node"

    # 5. Start the workflow execution
    execution = container.start_workflow_execution.execute(workflow.id)
    assert execution.status == ExecutionStatus.PENDING, "Workflow execution did not start as pending"

    # 6. Process the workflow (simulating a Celery worker)
    # This will make a real API call to the configured LLM provider
    final_execution = container.process_workflow_execution.execute(execution.id)

    # 7. Print the output for debugging
    print("Workflow Execution Status:", final_execution.status.value)
    if final_execution.error_message:
        print("Error Message:", final_execution.error_message)
    if final_execution.output_data:
        print("Final Output Text:", final_execution.output_data.get("text"))

    # 8. Assert the final state
    assert final_execution.status == ExecutionStatus.COMPLETED, f"Workflow failed with: {final_execution.error_message}"
    assert final_execution.output_data is not None, "Execution should have output data"
    assert "text" in final_execution.output_data, "Output data should contain a 'text' key"
    
    summary_text = final_execution.output_data["text"]
    assert isinstance(summary_text, str), "Generated summary should be a string"
    assert len(summary_text) > 10, "Generated summary seems too short or empty"
