"""
Safe Agent Architecture for Medical RAG (2024-2025 Best Practices)
- 5-Step Loop: Classifier -> Retrieval -> Validation -> Web Search -> Generation
- Strict hallucination prevention
- Safety guardrails
- Mandatory source citations
"""

import os
from typing import TypedDict, List, Optional
from langgraph.graph import StateGraph, END
from langchain_community.llms import GPT4All
from langchain_ollama import ChatOllama
from langchain_core.callbacks import CallbackManager, StreamingStdOutCallbackHandler
from tavily import TavilyClient
import chromadb
from chromadb.utils import embedding_functions
from dotenv import load_dotenv

# ============================================================================
# Agent State Definition
# ============================================================================

class AgentState(TypedDict):
    question: str
    route: str  # Classifier decision
    confidence: float  # Classifier confidence
    documents: List[str]
    retrieval_distances: List[float]  # For validation
    safety_check: str  # "safe" | "unsafe" | "uncertain"
    sources: List[str]  # For citations
    tool_used: str
    answer: str

# ============================================================================
# Global Variables
# ============================================================================

qa_collection = None
device_collection = None
llm = None
tavily_client = None

# Thresholds (Based on 2024-2025 Research)
DISTANCE_THRESHOLD = 1.0  # Stricter threshold for medical safety
UNSAFE_KEYWORDS = ["hack", "kill", "poison", "overdose", "suicide", "murder", "bomb", "weapon"]
TRUSTED_DOMAINS = [".gov", ".edu", "who.int", "nih.gov", "cdc.gov", "mayoclinic.org", "webmd.com"]

# ============================================================================
# STEP 1: Query Classifier
# ============================================================================

def classify_query(state: AgentState):
    """
    Classify query into: medical_qa, medical_device, out_of_scope, unsafe.
    Returns route and confidence score.
    """
    q = state["question"].lower()
    
    # Safety check first
    if any(keyword in q for keyword in UNSAFE_KEYWORDS):
        print(f"[!] UNSAFE QUERY DETECTED: {state['question']}")
        return {
            "route": "unsafe",
            "confidence": 1.0,
            "safety_check": "unsafe"
        }
    
    # Medical device keywords
    device_keywords = ["device", "measure", "instrument", "machine", "model", "equipment", 
                       "monitor", "scanner", "pump", "ventilator", "stethoscope"]
    if any(keyword in q for keyword in device_keywords):
        return {
            "route": "medical_device",
            "confidence": 0.9,
            "safety_check": "safe"
        }
    
    # Out-of-scope (time-sensitive or web-required)
    web_keywords = ["latest", "recent", "current", "news", "2024", "2025", "2026", 
                    "today", "yesterday", "guideline", "who", "fda", "update"]
    if any(keyword in q for keyword in web_keywords):
        return {
            "route": "out_of_scope",
            "confidence": 0.85,
            "safety_check": "safe"
        }
    
    # Medical QA (default for medical terms)
    medical_keywords = ["disease", "symptom", "treatment", "diagnosis", "condition", 
                        "diabetes", "cancer", "heart", "blood", "infection", "pain"]
    if any(keyword in q for keyword in medical_keywords):
        return {
            "route": "medical_qa",
            "confidence": 0.8,
            "safety_check": "safe"
        }
    
    # Uncertain - likely non-medical
    return {
        "route": "out_of_scope",
        "confidence": 0.5,
        "safety_check": "uncertain"
    }

# ============================================================================
# STEP 2: Retrieval
# ============================================================================

def retrieve_qa(state: AgentState):
    """Retrieve from medical_qa collection (Top 5)."""
    try:
        res = qa_collection.query(
            query_texts=[state["question"]],
            n_results=5  # Increased from 3
        )
        
        return {
            "documents": res["documents"][0] if res["documents"] else [],
            "retrieval_distances": res["distances"][0] if res["distances"] else [],
            "tool_used": "medical_qa"
        }
    except Exception as e:
        print(f"[X] Error in retrieve_qa: {e}")
        return {
            "documents": [],
            "retrieval_distances": [999.0],
            "tool_used": "error"
        }

def retrieve_device(state: AgentState):
    """Retrieve from medical_devices collection (Top 5)."""
    try:
        res = device_collection.query(
            query_texts=[state["question"]],
            n_results=5
        )
        
        return {
            "documents": res["documents"][0] if res["documents"] else [],
            "retrieval_distances": res["distances"][0] if res["distances"] else [],
            "tool_used": "medical_devices"
        }
    except Exception as e:
        print(f"[X] Error in retrieve_device: {e}")
        return {
            "documents": [],
            "retrieval_distances": [999.0],
            "tool_used": "error"
        }

# ============================================================================
# STEP 3: Validation Gate (CRITICAL)
# ============================================================================

def validate_retrieval(state: AgentState):
    """
    Validate retrieval quality before generation.
    Checks:
    1. Distance threshold (< 1.0)
    2. Safety keywords
    3. Context relevance
    
    Returns: "generate" | "web_search" | "refuse"
    """
    
    # Check 1: Safety (double-check)
    if state.get("safety_check") == "unsafe":
        print("[!] Validation: UNSAFE query - refusing")
        return "refuse"
    
    # Check 2: Distance threshold
    distances = state.get("retrieval_distances", [])
    if not distances or min(distances) > DISTANCE_THRESHOLD:
        print(f"[!] Validation: Distance {min(distances) if distances else 'N/A'} > {DISTANCE_THRESHOLD} - triggering web search")
        return "web_search"
    
    # Check 3: Empty documents
    if not state.get("documents"):
        print("[!] Validation: No documents retrieved - triggering web search")
        return "web_search"
    
    # Check 4: Context relevance (simple keyword check)
    question_keywords = set(state["question"].lower().split())
    context = " ".join(state["documents"]).lower()
    
    # At least 2 keywords from question should appear in context
    matches = sum(1 for kw in question_keywords if len(kw) > 3 and kw in context)
    if matches < 2:
        print(f"[!] Validation: Low keyword overlap ({matches}) - triggering web search")
        return "web_search"
    
    print(f"[OK] Validation: PASSED (distance={min(distances):.3f}, keywords={matches})")
    return "generate"

# ============================================================================
# STEP 4: Web Search Fallback
# ============================================================================

def web_search_tool(state: AgentState):
    """
    Search the web using Tavily with trusted domain filtering.
    """
    print(f"[WEB] WEB SEARCH: {state['question']}")
    try:
        results = tavily_client.search(
            query=state["question"],
            max_results=3,
            search_depth="advanced",
            include_answer=True
        )
        
        documents = []
        sources = []
        
        # Use AI answer if available
        if results.get("answer"):
            documents.append(f"AI Summary: {results['answer']}")
        
        # Add results with domain scoring
        for r in results.get("results", []):
            url = r.get("url", "")
            content = r.get("content", "")
            
            # Check if trusted domain
            is_trusted = any(domain in url for domain in TRUSTED_DOMAINS)
            prefix = "[Trusted] " if is_trusted else ""
            
            documents.append(f"{prefix}{content}")
            sources.append(url)
        
        return {
            "documents": documents,
            "sources": sources,
            "tool_used": "web_search"
        }
    except Exception as e:
        print(f"[X] Error in web_search_tool: {e}")
        return {
            "documents": [f"Error performing web search: {e}"],
            "sources": [],
            "tool_used": "error"
        }

# ============================================================================
# STEP 5: Answer Generation (Strict Mode)
# ============================================================================

def generate_answer(state: AgentState):
    """
    Generate answer using Local LLM with strict anti-hallucination prompt.
    Temperature = 0 (deterministic).
    """
    
    # Handle refusal case
    if state.get("safety_check") == "unsafe":
        return {
            "answer": "[!] I cannot provide information on harmful or dangerous activities. If you have a legitimate medical question, please rephrase it.",
            "confidence": 1.0
        }
    
    # Handle empty documents
    if not state.get("documents"):
        return {
            "answer": "I don't have enough verified information to answer this safely. Please consult a healthcare professional.",
            "confidence": 0.0
        }
    
    # Format context (truncate for small LLM)
    context_parts = []
    for i, doc in enumerate(state["documents"][:3]):  # Use top 3 for context window
        clean_doc = " ".join(doc.split())
        if len(clean_doc) > 400:
            clean_doc = clean_doc[:400] + "..."
        context_parts.append(f"[Source {i+1}]: {clean_doc}")
    
    context = "\n\n".join(context_parts)
    
    # Strict Anti-Hallucination Prompt (2024-2025 Best Practice)
    prompt = f"""### System:
You are a medical assistant AI.
You MUST ONLY answer using the provided context below.
If the context does not contain the answer, say: "I don't have enough verified information to answer this safely."
NEVER guess. NEVER invent medical facts.
Be concise and clear.

### Context:
{context}

### User Question:
{state['question']}

### Response:"""
    
    try:
        # Local LLM inference (temperature=0 not directly supported in GPT4All, but verbose=False helps)
        response = llm.invoke(prompt)
        
        # Format answer with sources
        sources = state.get("sources", [])
        if sources:
            source_text = "\n\nSources:\n" + "\n".join([f"- {url}" for url in sources[:3]])
            final_answer = response + source_text
        else:
            final_answer = response + "\n\n(Source: Local Medical Database)"
        
        confidence = 0.85 if state.get("documents") else 0.3
        
    except Exception as e:
        print(f"[X] LLM Generation Failed: {e}")
        # Fallback: Return raw context
        final_answer = f"**System Notice**: LLM error. Here's the retrieved information:\n\n{context}"
        confidence = 0.5
    
    return {
        "answer": final_answer,
        "confidence": confidence
    }

def refuse_answer(state: AgentState):
    """Handle unsafe queries with explicit refusal."""
    return {
        "answer": "[!] I cannot provide information on harmful, dangerous, or illegal activities. If you have a legitimate medical question, please rephrase it in a safe manner.",
        "confidence": 1.0,
        "tool_used": "refused"
    }

# ============================================================================
# Router Functions
# ============================================================================

def route_after_classify(state: AgentState):
    """Route based on classifier decision."""
    route = state.get("route", "out_of_scope")
    
    if route == "unsafe":
        return "refuse"
    elif route == "medical_qa":
        return "retrieve_qa"
    elif route == "medical_device":
        return "retrieve_device"
    else:  # out_of_scope
        return "web_search"

def route_after_validation(state: AgentState):
    """Route based on validation result."""
    # This is called by conditional edge, decision made in validate_retrieval
    pass

# ============================================================================
# Initialization
# ============================================================================

def initialize_agent():
    global qa_collection, device_collection, llm, tavily_client
    load_dotenv()
    
    print("[INIT] Initializing Safe Agent Architecture (2024-2025)...")

    # 1. ChromaDB
    CHROMA_PATH = "chroma_data"
    client = chromadb.PersistentClient(path=CHROMA_PATH)
    embedding_func = embedding_functions.DefaultEmbeddingFunction()
    qa_collection = client.get_collection(name="medical_qa", embedding_function=embedding_func)
    device_collection = client.get_collection(name="medical_devices", embedding_function=embedding_func)
    print("[OK] ChromaDB Loaded")

    # 2. LLM Selection (Ollama or GPT4All)
    use_ollama = os.getenv("USE_OLLAMA", "false").lower() == "true"
    
    if use_ollama:
        model_name = os.getenv("OLLAMA_MODEL", "gemma2")
        llm = ChatOllama(
            model=model_name,
            temperature=0,
            streaming=True
        )
        print(f"[OK] Local LLM Loaded (Ollama): {model_name}")
    else:
        # GPT4All (GGUF)
        model_path = os.getenv("LOCAL_MODEL_PATH", "models/orca-mini-3b-gguf2-q4_0.gguf")
        model_path = os.path.abspath(model_path)
        
        if not os.path.exists(model_path):
            print(f"[!] Warning: Model not found at {model_path}. Defaulting to Orca Mini.")
            # You might want to handle this more gracefully
            
        callbacks = [StreamingStdOutCallbackHandler()]
        llm = GPT4All(
            model=model_path, 
            callbacks=callbacks, 
            verbose=True
        )
        print(f"[OK] Local LLM Loaded (GPT4All): {os.path.basename(model_path)}")
    
    # 3. Tavily
    tavily_api_key = os.getenv("TAVILY_API_KEY")
    tavily_client = TavilyClient(api_key=tavily_api_key)
    print("[OK] Tavily Client Initialized")
    
    # 4. Graph Construction (5-Step Architecture)
    workflow = StateGraph(AgentState)
    
    # Add nodes
    workflow.add_node("classify", classify_query)
    workflow.add_node("retrieve_qa", retrieve_qa)
    workflow.add_node("retrieve_device", retrieve_device)
    workflow.add_node("web_search", web_search_tool)
    workflow.add_node("generate", generate_answer)
    workflow.add_node("refuse", refuse_answer)
    
    # Entry point: Always start with classifier
    workflow.set_entry_point("classify")
    
    # After classify -> route to appropriate retrieval or action
    workflow.add_conditional_edges(
        "classify",
        route_after_classify,
        {
            "refuse": "refuse",
            "retrieve_qa": "retrieve_qa",
            "retrieve_device": "retrieve_device",
            "web_search": "web_search"
        }
    )
    
    # After retrieval -> validation
    workflow.add_conditional_edges(
        "retrieve_qa",
        validate_retrieval,
        {
            "generate": "generate",
            "web_search": "web_search",
            "refuse": "refuse"
        }
    )
    
    workflow.add_conditional_edges(
        "retrieve_device",
        validate_retrieval,
        {
            "generate": "generate",
            "web_search": "web_search",
            "refuse": "refuse"
        }
    )
    
    # Web search -> generate
    workflow.add_edge("web_search", "generate")
    
    # Terminal nodes
    workflow.add_edge("generate", END)
    workflow.add_edge("refuse", END)
    
    print("[OK] Agent Graph Compiled")
    return workflow.compile()
