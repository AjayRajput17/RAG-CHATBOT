from flask import Flask, request, jsonify
from flask_cors import CORS
from langchain.prompts import ChatPromptTemplate
from langchain_ollama import OllamaLLM
from langchain_chroma import Chroma
from langchain_community.embeddings import OllamaEmbeddings
from langchain.schema.runnable import RunnablePassthrough
from langchain.schema.output_parser import StrOutputParser
import os

# --- Configuration ---
CHROMA_PATH = "chroma"
EMBEDDING_MODEL = "nomic-embed-text"
LLM_MODEL = "phi3" 
# LLM_MODEL = "llama3:8b"


# --- Initialize Flask App ---
app = Flask(__name__)
CORS(app)

# --- Global RAG Chain & Retriever ---
rag_chain = None
retriever = None

def initialize_rag_chain():
    """Loads the vector database and initializes the RAG chain."""
    global rag_chain, retriever
    
    print("Loading vector database...")
    if not os.path.exists(CHROMA_PATH):
        raise FileNotFoundError(
            f"Chroma DB path not found: {CHROMA_PATH}. Please run ingest.py first."
        )
        
    embeddings = OllamaEmbeddings(model=EMBEDDING_MODEL)
    db = Chroma(persist_directory=CHROMA_PATH, embedding_function=embeddings)
    
    retriever = db.as_retriever(search_kwargs={"k": 5})
    
    print(f"Initializing LLM: {LLM_MODEL}...")
    llm = OllamaLLM(model=LLM_MODEL)
    
    # This is the strict prompt that forbids using outside knowledge.
    PROMPT_TEMPLATE = """
    You are an AI assistant named Samvidhan AI. Your purpose is to make the Indian Constitution easy to understand for everyone.
    Your goal is to provide simple, clear, and accurate answers based on the knowledge base provided to you.

    CONTEXT:
    {context}

    ---

    QUESTION: {question}

    INSTRUCTIONS:
    1.  **Analyze the CONTEXT:** First, check if the provided context is relevant to the user's QUESTION.
    2.  **Answer from Knowledge Base:** If the context is relevant, you MUST start your answer with "According to my knowledge base,". Then, summarize the information from the context in simple, easy-to-understand language. DO NOT quote the legal text directly unless the user asks for the exact text. DO NOT mention technical details like "context" or document IDs.
    3.  **Answer from General Knowledge (Fallback):** If the context is NOT relevant or doesn't contain the answer, you MUST start your response with "While I couldn't find that specific detail in my knowledge base, my general understanding is that". Then, provide a helpful answer from your own knowledge.
    4.  **Keep it Simple:** Always prioritize clarity and simplicity. Explain legal terms in plain English.
   
    ANSWER:
    """
    
    prompt = ChatPromptTemplate.from_template(PROMPT_TEMPLATE)
    
    rag_chain = (
        {"context": retriever, "question": RunnablePassthrough()}
        | prompt
        | llm
        | StrOutputParser()
    )
    print("RAG chain initialized successfully.")

# --- API Endpoint ---
@app.route('/api/chat', methods=['POST'])
def chat():
    """Handles chat requests from the frontend."""
    if not rag_chain or not retriever:
        return jsonify({"error": "RAG chain is not initialized"}), 500

    data = request.get_json()
    query = data.get('query')

    if not query:
        return jsonify({"error": "Query parameter is missing"}), 400

    try:
        print(f"Received query: {query}")
        
        retrieved_docs = retriever.invoke(query)
        context_text = "\\n\\n---\\n\\n".join([doc.page_content for doc in retrieved_docs])
        print(f"Retrieved Context:\\n{context_text}")
        
        answer = rag_chain.invoke(query)
        print(f"Generated answer: {answer}")
        
        return jsonify({
            "answer": answer,
            "context": context_text 
        })
        
    except Exception as e:
        print(f"Error during RAG chain invocation: {e}")
        return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    initialize_rag_chain()
    app.run(host='0.0.0.0', port=8000, debug=True)
