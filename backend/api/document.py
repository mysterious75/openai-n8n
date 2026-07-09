from fastapi import APIRouter, Depends, UploadFile, File, HTTPException
from models.document import Document, DocumentType, ProcessingStatus, ProcessingResult
from agents.document_processor import DocumentProcessorAgent
from utils.auth import verify_webhook_signature
from utils.logger import get_logger
import aiofiles
import os
import tempfile

router = APIRouter(prefix="/documents", tags=["documents"])
doc_processor = DocumentProcessorAgent()
logger = get_logger(__name__)

UPLOAD_DIR = os.path.join(tempfile.gettempdir(), "ai_automation_uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)


@router.post("/process")
async def process_document(
    file: UploadFile = File(...),
    authenticated: bool = Depends(verify_webhook_signature),
) -> ProcessingResult:
    file_ext = os.path.splitext(file.filename)[1].lower()
    type_map = {
        ".pdf": DocumentType.PDF,
        ".docx": DocumentType.DOCX,
        ".doc": DocumentType.DOCX,
        ".txt": DocumentType.TXT,
        ".csv": DocumentType.CSV,
        ".png": DocumentType.IMAGE,
        ".jpg": DocumentType.IMAGE,
        ".jpeg": DocumentType.IMAGE,
    }

    doc_type = type_map.get(file_ext, DocumentType.TXT)
    filepath = os.path.join(UPLOAD_DIR, f"{os.urandom(8).hex()}_{file.filename}")

    async with aiofiles.open(filepath, "wb") as f:
        content = await file.read()
        await f.write(content)

    document = Document(
        filename=file.filename,
        type=doc_type,
        size_bytes=len(content),
        content_type=file.content_type or "application/octet-stream",
        upload_path=filepath,
    )

    try:
        text_content = content.decode("utf-8")
    except UnicodeDecodeError:
        text_content = f"[Binary file: {file.filename}, size: {len(content)} bytes]"

    result = await doc_processor.process_document(document, text_content)
    logger.info("Document processed", filename=file.filename, status=result.status.value)

    os.remove(filepath)
    return result


@router.post("/compare")
async def compare_documents(
    files: list[UploadFile] = File(...),
    authenticated: bool = Depends(verify_webhook_signature),
):
    if len(files) < 2:
        raise HTTPException(status_code=400, detail="Need at least 2 documents to compare")

    documents = []
    for file in files:
        content = await file.read()
        doc = Document(filename=file.filename, type=DocumentType.TXT)
        documents.append((doc, content.decode("utf-8", errors="ignore")))

    result = await doc_processor.compare_documents(documents)
    return {"status": "success", "comparison": result}
