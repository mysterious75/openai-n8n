from typing import Optional
from datetime import datetime, timezone
from models.document import Document, DocumentSummary, DocumentType, ProcessingStatus, ProcessingResult
from services.openai_service import LLMClient
from utils.logger import AutomationLogger
import json
import time


class DocumentProcessorAgent:
    def __init__(self):
        self.openai = LLMClient()

    async def process_document(
        self,
        document: Document,
        content: str,
        workflow_logger: AutomationLogger = None,
    ) -> ProcessingResult:
        log = workflow_logger or AutomationLogger("document_processor", document.id)
        start_time = time.time()

        log.log_step("processing_started", "running", data={
            "document_id": document.id, "filename": document.filename
        })

        system_prompt = """You are a document processing AI. Analyze the document and return JSON with:
- summary: 2-3 sentence executive summary
- key_points: list of 5-10 key points
- action_items: list of required actions
- entities: list of {type, value, relevance} objects
- sentiment: overall sentiment (positive/negative/neutral)
- language: detected language code
- word_count: approximate word count"""

        try:
            preview = content[:15000]
            result = await self.openai.chat_completion(
                system_prompt=system_prompt,
                user_prompt=f"Process this document:\n\nFile: {document.filename}\nType: {document.type.value}\n\nContent:\n{preview}",
                response_format="json_object",
            )

            data = json.loads(result)

            duration = int((time.time() - start_time) * 1000)

            summary = DocumentSummary(
                document_id=document.id,
                filename=document.filename,
                summary=data.get("summary", ""),
                key_points=data.get("key_points", []),
                action_items=data.get("action_items", []),
                entities=data.get("entities", []),
                sentiment=data.get("sentiment"),
                language=data.get("language", "en"),
                word_count=data.get("word_count", len(content.split())),
                processing_time_ms=duration,
            )

            log.log_completion({"document_id": document.id, "word_count": summary.word_count}, duration)

            return ProcessingResult(
                document_id=document.id,
                status=ProcessingStatus.COMPLETED,
                summary=summary,
                extracted_data=data,
                completed_at=datetime.now(timezone.utc).isoformat(),
            )

        except Exception as e:
            log.log_error("processing_failed", str(e))
            return ProcessingResult(
                document_id=document.id,
                status=ProcessingStatus.FAILED,
                error=str(e),
            )

    async def compare_documents(self, documents: list[tuple[Document, str]]) -> dict:
        system_prompt = """Compare the following documents and identify:
- common_themes: list of recurring themes
- differences: key differences between documents
- contradictions: any contradictory information
- synthesis: integrated summary of all documents"""

        docs_context = ""
        for doc, content in documents:
            docs_context += f"\n--- {doc.filename} ---\n{content[:3000]}\n"

        result = await self.openai.chat_completion(
            system_prompt=system_prompt,
            user_prompt=f"Compare these documents:\n{docs_context}",
            response_format="json_object",
        )
        return json.loads(result)
