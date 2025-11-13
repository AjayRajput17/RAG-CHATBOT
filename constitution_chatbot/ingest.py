import os
import shutil
from langchain_community.document_loaders import DirectoryLoader, PyMuPDFLoader, TextLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_chroma import Chroma
from langchain_community.embeddings import OllamaEmbeddings

# --- Configuration ---
DATA_PATH = "data"
CHROMA_PATH = "chroma"
EMBEDDING_MODEL = "nomic-embed-text"
CHUNK_SIZE = 1000
CHUNK_OVERLAP = 200


def main():
    """
    Main function to generate the vector database from all documents in the data folder.
    """
    print("Starting data ingestion process...")
    
    # 1. Load all documents from the data folder
    documents = load_documents()
    
    if not documents:
        print("No documents found in the 'data' folder. Please add your PDF and TXT files.")
        return
        
    # 2. Split the documents into smaller chunks
    chunks = split_documents(documents)
    
    # 3. Save the chunks to the Chroma vector database
    save_to_chroma(chunks)
    
    print("Data ingestion process completed successfully.")

def load_documents():
    """
    Loads all supported documents (.pdf, .txt) from the data directory.
    """
    print(f"Loading documents from '{DATA_PATH}'...")
    
    # Loader for PDF files
    pdf_loader = DirectoryLoader(
        DATA_PATH, 
        glob="**/*.pdf", 
        loader_cls=PyMuPDFLoader,
        show_progress=True,
        use_multithreading=True
    )
    
    # Loader for Text files
    txt_loader = DirectoryLoader(
        DATA_PATH, 
        glob="**/*.txt", 
        loader_cls=TextLoader,
        loader_kwargs={'encoding': 'utf-8'},
        show_progress=True
    )
    
    # Load documents from all loaders
    loaded_documents = []
    pdf_docs = pdf_loader.load()
    txt_docs = txt_loader.load()
    
    loaded_documents.extend(pdf_docs)
    loaded_documents.extend(txt_docs)
    
    print(f"Loaded {len(loaded_documents)} total documents.")
    return loaded_documents

def split_documents(documents):
    """
    Splits the loaded documents into smaller chunks for processing.
    """
    print("Splitting documents into chunks...")
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP,
        length_function=len,
        add_start_index=True,
    )
    chunks = text_splitter.split_documents(documents)
    print(f"Split documents into {len(chunks)} chunks.")
    return chunks

def save_to_chroma(chunks):
    """
    Creates embeddings for the chunks and saves them to a Chroma database.
    """
    print("Creating embeddings and saving to Chroma DB...")
    
    # Clear out the old database if it exists
    if os.path.exists(CHROMA_PATH):
        print(f"Clearing existing database at '{CHROMA_PATH}'...")
        shutil.rmtree(CHROMA_PATH)

    # Create a new Chroma database from the documents
    embeddings = OllamaEmbeddings(model=EMBEDDING_MODEL, show_progress=True)
    db = Chroma.from_documents(
        chunks, embeddings, persist_directory=CHROMA_PATH
    )
    
    print(f"Saved {len(chunks)} chunks to '{CHROMA_PATH}'.")

if __name__ == "__main__":
    main()
