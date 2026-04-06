from __future__ import annotations

import uuid

import httpx
import streamlit as st

st.set_page_config(page_title="Azure PDF RAG", layout="wide")
st.title("Azure PDF RAG Demo")

api_base = st.sidebar.text_input("API base URL", value="http://localhost:8000/v1")
session_id = st.sidebar.text_input("Session ID", value=str(uuid.uuid4()))

left, right = st.columns(2)

with left:
    st.subheader("1) Upload PDF")
    pdf_file = st.file_uploader("Choose a PDF", type=["pdf"])
    if st.button("Upload", use_container_width=True):
        if not pdf_file:
            st.warning("Please select a PDF first.")
        else:
            files = {"file": (pdf_file.name, pdf_file.getvalue(), "application/pdf")}
            with httpx.Client(timeout=60.0) as client:
                response = client.post(f"{api_base}/documents/upload", files=files)
                if response.is_success:
                    payload = response.json()
                    st.success(f"Queued: {payload['document_id']}")
                    st.code(str(payload))
                else:
                    st.error(f"Upload failed: {response.status_code} {response.text}")

with right:
    st.subheader("2) Ask Questions")
    question = st.text_area("Question", height=150)
    if st.button("Ask", use_container_width=True):
        if not question.strip():
            st.warning("Enter a question.")
        else:
            payload = {"question": question, "session_id": session_id}
            with httpx.Client(timeout=120.0) as client:
                response = client.post(f"{api_base}/chat/query", json=payload)
                if response.is_success:
                    result = response.json()
                    st.markdown("### Answer")
                    st.write(result["answer"])
                    st.markdown("### Citations")
                    st.json(result["citations"])
                    st.caption(f"conversation_record_id: {result['conversation_record_id']}")
                else:
                    st.error(f"Query failed: {response.status_code} {response.text}")

st.divider()
st.subheader("3) View Stored Finals")
if st.button("Load Finals"):
    with httpx.Client(timeout=30.0) as client:
        response = client.get(f"{api_base}/conversations/{session_id}/finals")
        if response.is_success:
            st.json(response.json())
        else:
            st.error(f"Fetch failed: {response.status_code} {response.text}")
