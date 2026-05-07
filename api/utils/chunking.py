# def create_chunks(documents):
#     text_splitter = RecursiveCharacterTextSplitter(
#             chunk_size=500, 
#             chunk_overlap=50
#         )
#         chunks = text_splitter.split_documents(documents)

#         for i, chunk in enumerate(chunks):
#             chunk.metadata.update(
#                 {
#                     "file_unique_id": unique_file_id,
#                     "path": file_location,
#                     "file_name": filename,
#                     "chunk_ids" : i
#                 }
#             )

        
#         chunks_ids = [f"{unique_file_id}_{i}" for i in range(len(chunks))]
    
#     return chunks_ids