# Agentic RAG Local: Privacy-First AI Template

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.9+](https://img.shields.io/badge/python-3.9+-blue.svg)](https://www.python.org/downloads/)
[![React](https://img.shields.io/badge/frontend-React-61DAFB.svg)](https://reactjs.org/)

A professional, local-first **Agentic Retrieval-Augmented Generation (RAG)** system. This template combines a FastAPI backend with a modern React/Vite frontend, implementing a robust 5-step agentic workflow designed for accuracy, safety, and privacy.

---

## 🌟 Why this project?
Most RAG systems are simple "retrieve and generate" scripts. This project implements a **sophisticated Agentic Loop** (via LangGraph) that classifies queries, validates retrieval quality, and falls back to web search only when necessary. It is designed to be **Future-Proof**, supporting the latest local models like **Gemma 2**, **Llama 3**, and upcoming releases.

## ✨ Key Features
- **Agentic Workflow**: Intelligent routing, safety guardrails, and strict hallucination prevention.
- **Privacy-First**: Designed to run 100% locally on your machine. No data leaves your network.
- **Hybrid Search**: Local ChromaDB vector store + Web Search fallback (via Tavily).
- **Multi-Model Support**: Works out-of-the-box with **GPT4All** (GGUF) and **Ollama**.
- **Modern Stack**: FastAPI, LangChain/LangGraph, React, and Tailwind CSS.

---

## 🤖 Supported Models
This repository is optimized for high-performance local models:
- **Gemma 2 (2B, 9B, 27B)**: Google's state-of-the-art open models.
- **Llama 3 / 3.1**: Meta's latest flagship models.
- **Mistral / Mixtral**: Reliable performance for complex reasoning.
- **Future Ready**: Fully compatible with upcoming models like **Gemma 3 & 4**.

---

## 🚀 Quick Start

### 1. Prerequisites
- **Python 3.9+**
- **Node.js 18+**
- **Ollama** (Recommended for Gemma/Llama models) - [Download here](https://ollama.com)

### 2. Installation
```bash
# Clone the repository
git clone https://github.com/yourusername/agentic-rag-local.git
cd agentic-rag-local

# Setup Backend
pip install -r backend/requirements_backend.txt

# Setup Frontend
cd frontend
npm install
cd ..
```

### 3. Model Setup (The "Gemma" Way)
To use the latest **Gemma 2** model (or future Gemma 4 models):
1. Install [Ollama](https://ollama.com).
2. Run: `ollama pull gemma2`
3. Update `.env`:
   ```env
   USE_OLLAMA=true
   OLLAMA_MODEL=gemma2
   ```

*(Alternatively, you can download a `.gguf` file and place it in the `models/` folder to use GPT4All.)*

### 4. Run the App
```bash
python run_dev.py
```
- **Frontend**: `http://localhost:5173`
- **Backend API**: `http://localhost:8001/docs`

---

## 🏗️ The 5-Step Agentic Architecture
1. **Query Classifier**: Determines if the query is safe, medical-specific, or requires web access.
2. **Retrieval**: Searches the local ChromaDB vector store.
3. **Validation Gate**: Evaluates if the retrieved documents actually answer the question.
4. **Web Search Fallback**: If local data is insufficient, it triggers a Tavily web search.
5. **Strict Generation**: Generates a response with mandatory source citations and 0% "hallucination" permission.

---

## 🤝 Contributing
Contributions are welcome! Please feel free to submit a Pull Request.

## 📄 License
MIT License

