from fastapi import APIRouter, UploadFile,File,HTTPException
import os
import uuid
from config import ALLOWED_EXTENSIONS, MAX_FILE_SIZE_MB, UPLOAD_DIR

from service.document_parser import extract_text

from models import Contract

from database import contracts_collection

from bson import ObjectId

router = APIRouter(
    prefix="/contracts",
    tags=["contracts"]
)


@router.post("/upload")
async def upload_contracts(
    file : UploadFile = File(...)
):
    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(400, detail="File type not allowed")
    content = await file.read()
    size_mb = len(content) / (1024 * 1024)

    if size_mb > MAX_FILE_SIZE_MB:
        raise HTTPException(400, detail="Upto 10 MB file is allowed")

    os.makedirs(name=UPLOAD_DIR,exist_ok=True)
    unique_name = f"{uuid.uuid4().hex}{ext}"
    file_path = os.path.join(UPLOAD_DIR,unique_name)

    with open(file_path, "wb") as f:
        f.write(content)

    parsed = extract_text(file_path)

    contract_data = Contract(
        filename=unique_name,
        original_name=file.filename,
        text_content=parsed["text"] if isinstance(parsed,dict) else parsed,
        page_count= int(parsed["page_count"]),
        word_count=int(parsed["word_count"])
    )

    doc = contract_data.model_dump()

    result = contracts_collection.insert_one(doc)
    contract_data.id = str(result.inserted_id)

    return {"message" : "Contract uploaded successfully...", "contract" : contract_data.model_dump(),
    "id":contract_data.id}


@router.get("/")
async def list_contracts():
    contracts =[]

    for doc in contracts_collection.find({}, {"text_content":0}):
        contract = Contract(**doc)
        contract.id = str(doc["_id"])
        contracts.append(contract.model_dump())
    return {"Contracts" : contracts}

@router.get("/{contract_id}")
async def get_contract(contract_id : str):
    doc = contracts_collection.find_one({"_id": ObjectId(contract_id)}, {"text_content":0})
    if not doc:
        raise HTTPException(status_code=404, detail=f"Document with id {contract_id} not found")
    contract = Contract(**doc)
    contract.id = str(doc["_id"])
    return {"Contract": contract.model_dump()}