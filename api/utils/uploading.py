import os
import asyncio
import uuid
from pathlib import Path
from langchain_core.documents import Document
from langchain_community.document_loaders import TextLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from api.utils.db import save_doc_metadata
import time

task_status = {}

STORAGE_PATH = Path("api") / "docStorage"

async def run_document_pipeline(task_id: str, filename: str, content: bytes, vector_db):
    timings = {}
    try:
        # step 1:
        # save to local storage
        start_time = time.perf_counter()
        task_status[task_id] = {"status": "uploading", "progress": 10}
        
        if not os.path.exists(STORAGE_PATH):
            os.makedirs(STORAGE_PATH)
        
        file_location = os.path.abspath(os.path.join(STORAGE_PATH, filename))
        
        loop = asyncio.get_event_loop()
        await loop.run_in_executor(None, lambda: open(file_location, "wb").write(content))
        # with open(file_location, "wb") as f:
        #     f.write(content)

        timings["upload_time"] = round(time.perf_counter() - start_time, 2)
        print(timings["upload_time"])
        
        # step 2:
        # create chunks & store in vector store
        start_time = time.perf_counter()
        task_status[task_id] = {"status": "document splitting/chunking", "progress": 30}
        
        unique_file_id = str(uuid.uuid4())
        loader = TextLoader(file_location, encoding='utf-8')
        documents = await loop.run_in_executor(None, loader.load)
        # documents = loader.load()

        text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=500, 
            chunk_overlap=50
        )
        chunks = text_splitter.split_documents(documents)

        for i, chunk in enumerate(chunks):
            chunk.metadata.update(
                {
                    "file_unique_id": unique_file_id,
                    "path": file_location,
                    "file_name": filename,
                    "chunk_ids" : i
                }
            )

        
        chunks_ids = [f"{unique_file_id}_{i}" for i in range(len(chunks))]

        timings["chunk_time"] = round(time.perf_counter() - start_time, 2)
        print(timings["chunk_time"])

        # step 3
        start_time = time.perf_counter()
        task_status[task_id] = {"status": "embedding", "progress": 70}
        # vector_db.add_documents(chunks, ids=chunks_ids)
        await loop.run_in_executor(None, lambda: vector_db.add_documents(chunks, ids=chunks_ids))
        timings["embed_time"] = round(time.perf_counter() - start_time, 2)
        print(timings["embed_time"])

        # save metadata to mysql
        await save_doc_metadata(filename, unique_file_id, chunks_ids, file_location)

        
        task_status[task_id] = {
            "status": "completed", 
            "progress": 100, 
            "chunks": len(chunks),
            "message": "File successfully indexed and saved"
        }
        
    except Exception as e:
        print(f"Pipeline Error: {e}")
        task_status[task_id] = {"status": "failed", "error": str(e)}