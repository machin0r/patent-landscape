from fastapi import APIRouter, HTTPException
from server.state import state

router = APIRouter()


@router.get("/patents")
async def get_patents():
    if not state.is_loaded:
        raise HTTPException(404, "No data loaded.")
    patents = state.search_result.patents
    return {
        "patents": [
            {
                "id": p.patent_id,
                "title": p.title,
                "filing_date": str(p.filing_date) if p.filing_date else None,
                "assignees": p.assignees,
                "cpc_codes": p.cpc_codes,
            }
            for p in patents
        ]
    }


@router.get("/patents/{patent_id}")
async def get_patent(patent_id: str):
    if not state.is_loaded:
        raise HTTPException(404, "No data loaded.")
    for p in state.search_result.patents:
        if p.patent_id == patent_id:
            return p.model_dump(mode="json")
    raise HTTPException(404, f"Patent '{patent_id}' not found.")
