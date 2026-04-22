import React, { useState, useEffect } from 'react';
import axios from 'axios';
import { Search, Send, Activity, Tablet, Globe, FileText, CheckCircle, AlertCircle, Loader2, Mic } from 'lucide-react';

const API_BASE = "http://localhost:8001";

const App = () => {
  const [input, setInput] = useState("");
  const [messages, setMessages] = useState([]);
  const [isLoading, setIsLoading] = useState(false);
  const [activeTab, setActiveTab] = useState('all');

  const suggestions = [
    "What are clinical guidelines for diabetes?",
    "What device is used for measuring blood pressure?",
    "Translate medical terms for hypertension",
    "Latest medical news 2024"
  ];

  const handleSend = async (text) => {
    const query = text || input;
    if (!query.trim()) return;

    const newMessage = { role: 'user', content: query };
    setMessages(prev => [...prev, newMessage]);
    setInput("");
    setIsLoading(true);

    try {
      const response = await axios.post(`${API_BASE}/query`, { question: query });
      const data = response.data;

      const assistantMessage = {
        role: 'assistant',
        content: data.answer,
        tool: data.tool_used,
        sources: data.documents,
        confidence: data.confidence
      };
      setMessages(prev => [...prev, assistantMessage]);
    } catch (error) {
      const errorMessage = {
        role: 'assistant',
        content: "Error: Could not connect to the medical knowledge base.",
        isError: true
      };
      setMessages(prev => [...prev, errorMessage]);
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-slate-50 flex flex-col items-center">
      {/* Header */}
      <header className="w-full bg-white border-b border-slate-200 py-6 px-10 flex justify-between items-center sticky top-0 z-50">
        <div className="flex items-center gap-3">
          <div className="bg-medical-600 p-2 rounded-xl shadow-medical-200 shadow-lg">
            <Activity className="text-white w-6 h-6" />
          </div>
          <h1 className="text-xl font-semibold text-slate-800 tracking-tight">Medical RAG <span className="text-medical-600">Assistant</span></h1>
        </div>
        <div className="flex gap-4">
          <button className="text-sm font-medium text-slate-500 hover:text-medical-600 transition-colors">Documentation</button>
          <button className="text-sm font-medium text-slate-500 hover:text-medical-600 transition-colors">Support</button>
        </div>
      </header>

      <main className="w-full max-w-4xl flex-1 p-6 md:p-10 mb-24">
        {/* Intro */}
        {messages.length === 0 && (
          <div className="flex flex-col items-center justify-center py-20 animate-in fade-in slide-in-from-bottom-5 duration-700">
            <div className="bg-white p-8 rounded-3xl shadow-xl shadow-slate-200 border border-slate-100 text-center max-w-lg mb-12">
              <h2 className="text-2xl font-bold text-slate-800 mb-4">How can I help you today?</h2>
              <p className="text-slate-500 leading-relaxed">
                Connect your medical knowledge with AI. Retrieve answers from clinical guidelines, medical device databases, and worldwide medical journals.
              </p>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4 w-full">
              {suggestions.map((sug, idx) => (
                <button
                  key={idx}
                  onClick={() => handleSend(sug)}
                  className="bg-white hover:bg-medical-50 border border-slate-200 hover:border-medical-200 p-4 rounded-2xl text-left text-sm text-slate-600 font-medium transition-all group flex items-center justify-between"
                >
                  {sug}
                  <Search className="w-4 h-4 text-slate-300 group-hover:text-medical-500" />
                </button>
              ))}
            </div>
          </div>
        )}

        {/* Chat Messages */}
        <div className="space-y-8">
          {messages.map((msg, idx) => (
            <div key={idx} className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'} animate-in fade-in duration-300`}>
              <div className={`max-w-[85%] rounded-3xl p-6 ${msg.role === 'user'
                ? 'bg-medical-600 text-white shadow-xl shadow-medical-100 rounded-tr-none'
                : 'bg-white text-slate-800 shadow-md border border-slate-100 rounded-tl-none'
                }`}>
                <div className="flex flex-col gap-4">
                  {msg.role === 'assistant' && (
                    <div className="flex items-center justify-between border-b border-slate-100 pb-3 mb-1">
                      <div className="flex items-center gap-2">
                        {msg.tool === 'medical_qa' && <FileText className="w-4 h-4 text-medical-500" />}
                        {msg.tool === 'medical_devices' && <Tablet className="w-4 h-4 text-orange-500" />}
                        {msg.tool === 'web_search' && <Globe className="w-4 h-4 text-emerald-500" />}
                        <span className="text-xs font-bold uppercase tracking-wider text-slate-400">
                          {msg.tool?.replace('_', ' ') || 'Response'}
                        </span>
                      </div>
                    </div>
                  )}

                  <div className="text-sm md:text-base leading-relaxed whitespace-pre-wrap">
                    {msg.content}
                  </div>

                  {msg.sources && msg.sources.length > 0 && (
                    <details className="mt-4 pt-4 border-t border-slate-100 group">
                      <summary className="text-xs font-bold text-slate-400 cursor-pointer list-none flex items-center gap-2 group-open:text-medical-600 transition-colors">
                        <FileText className="w-3 h-3" />
                        VIEW SOURCES ({msg.sources.length})
                      </summary>
                      <div className="mt-3 space-y-3">
                        {msg.sources.map((src, sIdx) => (
                          <div key={sIdx} className="bg-slate-50 p-3 rounded-xl border border-slate-200 text-[11px] text-slate-500 leading-normal italic">
                            {src}
                          </div>
                        ))}
                      </div>
                    </details>
                  )}
                </div>
              </div>
            </div>
          ))}

          {isLoading && (
            <div className="flex justify-start animate-pulse">
              <div className="bg-white border border-slate-100 shadow-sm rounded-3xl rounded-tl-none p-6 flex items-center gap-3">
                <Loader2 className="w-5 h-5 text-medical-600 animate-spin" />
                <span className="text-sm font-medium text-slate-500 tracking-tight">Analyzing medical knowledge base...</span>
              </div>
            </div>
          )}
        </div>
      </main>

      {/* Input */}
      <div className="fixed bottom-0 w-full p-6 flex justify-center bg-gradient-to-t from-slate-50 via-slate-50/90 to-transparent">
        <div className="w-full max-w-3xl bg-white rounded-3xl shadow-2xl shadow-slate-300 border border-slate-200 p-2 flex items-center gap-2 focus-within:ring-2 ring-medical-500/20 ring-offset-0 transition-all">
          <button className="p-3 text-slate-400 hover:text-medical-600 hover:bg-medical-50 rounded-2xl transition-all">
            <Mic className="w-5 h-5" />
          </button>
          <input
            type="text"
            className="flex-1 bg-transparent border-none focus:ring-0 text-slate-800 placeholder:text-slate-400 text-base py-3"
            placeholder="Ask your medical question..."
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyPress={(e) => e.key === 'Enter' && handleSend()}
          />
          <button
            onClick={() => handleSend()}
            disabled={isLoading || !input.trim()}
            className="bg-medical-600 hover:bg-medical-700 disabled:bg-slate-200 text-white p-3 rounded-2xl shadow-lg shadow-medical-200 transition-all flex items-center justify-center"
          >
            <Send className="w-5 h-5" />
          </button>
        </div>
      </div>
    </div>
  );
};

export default App;
