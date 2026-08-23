from fastapi import APIRouter, HTTPException
from bson import ObjectId

from config import GEMINI_API_KEY
from database import contracts_collection, analysis_collection
from service.analyze_contract_ai import analyze_contract_ai


router = APIRouter(
    prefix="/analysis",
    tags=["analysis"]
)


@router.post("/analyse/{contract_id}")
async def analyse_contract(contract_id: str):

    if not GEMINI_API_KEY:
        raise HTTPException(
            status_code=500,
            detail="AI API key is not configured"
        )

    if not ObjectId.is_valid(contract_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid contract ID"
        )

    contract = contracts_collection.find_one(
        {"_id": ObjectId(contract_id)}
    )

    if not contract:
        raise HTTPException(
            status_code=404,
            detail="Contract not found"
        )

    if not contract.get("text_content"):
        raise HTTPException(
            status_code=400,
            detail="Contract has no text content to analyze"
        )

    contracts_collection.update_one(
        {"_id": ObjectId(contract_id)},
        {"$set": {"status": "in_progress"}}
    )

    try:
        result = await analyze_contract_ai(
            contract_id,
            contract["text_content"]
        )

        doc = result.model_dump()

        insert_result = analysis_collection.insert_one(doc)

        analysis_id = str(insert_result.inserted_id)

        contracts_collection.update_one(
            {"_id": ObjectId(contract_id)},
            {"$set": {"status": "completed"}}
        )

        return {
            "message": "Contract analyzed successfully",
            "analysis": doc,
            "id": analysis_id
        }

    except Exception as e:

        contracts_collection.update_one(
            {"_id": ObjectId(contract_id)},
            {"$set": {"status": "failed"}}
        )

        raise HTTPException(
            status_code=500,
            detail=f"Contract analysis failed: {str(e)}"
        )


@router.get("/")
def get_all_analysis():

    all_analysis = list(
        analysis_collection.find({})
    )

    for analysis in all_analysis:
        analysis["_id"] = str(analysis["_id"])

    return all_analysis


@router.get("/{analysis_id}")
def get_analysis(analysis_id: str):

    if not ObjectId.is_valid(analysis_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid analysis ID"
        )

    analysis = analysis_collection.find_one(
        {"_id": ObjectId(analysis_id)}
    )

    if not analysis:
        raise HTTPException(
            status_code=404,
            detail="Analysis is not found"
        )

    analysis["_id"] = str(analysis["_id"])

    return {
        "analysis": analysis
    }