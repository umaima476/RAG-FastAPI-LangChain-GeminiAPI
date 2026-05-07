import uuid
import os
from pathlib import Path
import asyncio
from unstructured.partition.auto import partition
from unstructured.chunking.basic import chunk_elements
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_chroma import Chroma
from api.utils.db import save_doc_metadata, status_tracking
from api.utils.state import task_status


STORAGE_PATH = Path("api") / "docStorage"

async def pdf_doc_pipeline(task_id: str, filename: str, content:bytes, vector_db):
    loop = asyncio.get_event_loop()
    print("pdf pipeline started")
    try:
        # task_status[task_id] = {"status": "uploading", "progress": 10}
        await status_tracking(task_id, "uploading", 10)
        # first step, upload file,save in local
        if not os.path.exists(STORAGE_PATH):
            os.mkdir(STORAGE_PATH)

        file_location = os.path.abspath(os.path.join(STORAGE_PATH, filename))
        unique_file_id = str(uuid.uuid4())

        await loop.run_in_executor(None, lambda: open(file_location, "wb").write(content))

        # task_status[task_id] = {"status": "Noise Removing", "progress": 30}
        await status_tracking(task_id, "noise removing", 30)
        # second step, remove noise
        elements_list = await loop.run_in_executor(None, partitioning, file_location)
        # elements_list = partitioning(file_location)

        # task_status[task_id] = {"status": "document splitting/chunking", "progress": 50}
        await status_tracking(task_id, "document splitting/chunking", 50 )
        # third step, chunking with chunks ids
        # chunks = chunk_elements(elements_list, max_characters=1000, overlap=300)
        chunks = await loop.run_in_executor(
            None, 
            lambda: chunk_elements(elements_list, max_characters=1000, overlap=300))

        langchain_docs = []
        chunks_ids = []

        for i, chunk in enumerate(chunks):
                    # DEBUG PRINT: See if there is actually text here
            print(f"DEBUG: Chunk {i} text: '{chunk.text[:50]}...' Length: {len(chunk.text)}")

            if not chunk.text or len(chunk.text.strip()) < 10:
                continue
            c_id = f"{unique_file_id}_{i}"
            
            doc = Document(
                page_content=chunk.text,
                metadata={
                    **chunk.metadata.to_dict(),
                    "file_unique_id": unique_file_id,
                    "file_name": filename,
                    "chunk_id": c_id
                }
            )
            langchain_docs.append(doc)
            chunks_ids.append(c_id)
        

        # task_status[task_id] = {"status": "embedding and storing in vector", "progress": 90}
        await status_tracking(task_id, "embedding and storing in vector", 90)
        #fourth step, embedding and storing in chroma
        # vector_db.add_documents(langchain_docs, ids=chunks_ids)
        # await loop.run_in_executor(None, vector_db.add_documents, langchain_docs, chunks_ids)

        # Use a lambda to wrap the method and its arguments
        await loop.run_in_executor(
            None, 
            lambda: vector_db.add_documents(documents=langchain_docs, ids=chunks_ids)
        )

        await save_doc_metadata(filename, unique_file_id, chunks_ids, file_location)

        # task_status[task_id] = {"status": "completed", "progress": 100}
        await status_tracking(task_id, "completed",100)
    except Exception as e:
        print(f"!!! Task Failed: {str(e)}")
        task_status[task_id] = {
            "status": "failed", 
            "error": f"Backend Error: {str(e)}", 
            "progress": 0
        }
def partitioning(file_location: str):
    elements = partition(filename=file_location, strategy="auto")
    print(f"Extracted {len(elements)} from {file_location}")
    
    main_content = [
        el for el in elements 
        if el.category not in ["Header", "Footer", "PageBreak"]
    ]

    return main_content

