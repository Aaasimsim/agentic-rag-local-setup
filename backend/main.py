from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List, Optional
from fastapi.middleware.cors import CORSMiddleware
from .agent_core import initialize_agent

app = FastAPI(title="Medical RAG API")

# Enable CORS for React frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global agent instance
agent = None

@app.on_event("startup")
async def startup_event():
    global agent
    agent = initialize_agent()

class QueryRequest(BaseModel):
    question: str

class QueryResponse(BaseModel):
    answer: str
    tool_used: str
    documents: List[str]
    confidence: float

@app.post("/query", response_model=QueryResponse)
async def query_agent(request: QueryRequest):
    try:
        result = agent.invoke({
            "question": request.question,
            "documents": [],
            "tool_used": "",
            "answer": "",
            "confidence": 0.0
        })
        return QueryResponse(
            answer=result["answer"],
            tool_used=result["tool_used"],
            documents=result["documents"],
            confidence=result["confidence"]
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/health")
async def health_check():
    return {"status": "healthy"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)
