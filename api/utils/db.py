import aiomysql
import json
import asyncio

_pool = None

async def get_db_pool():
    global _pool
    if _pool is None:
        _pool = await aiomysql.create_pool(
            host='127.0.0.1',
            port=3306,
            user='root',
            password='Umaima@123',
            db='chatbot_db',
            autocommit=True
        )
    return _pool

async def save_doc_metadata(filename, file_unique_id, chunks_ids, path):
    pool = await get_db_pool()
    async with pool.acquire() as conn:
        async with conn.cursor() as cur:
            sql = """
                INSERT INTO doc_meta (file_name, file_unique_id, chunks, path) 
                VALUES (%s, %s, %s, %s)
            """
            await cur.execute(sql, (filename, file_unique_id, json.dumps(chunks_ids), path))
         


async def get_and_delete_doc_metadata(file_unique_id: str):
    pool = await get_db_pool()
    async with pool.acquire() as conn:
        async with conn.cursor(aiomysql.DictCursor) as cur:

            await cur.execute(
                "SELECT path, chunks FROM doc_meta WHERE file_unique_id = %s", 
                (file_unique_id,)
            )
            result = await cur.fetchone()
            
            if result:
                # 2. Delete the record from MySQL
                await cur.execute(
                    "DELETE FROM doc_meta WHERE file_unique_id = %s", 
                    (file_unique_id,)
                )
                # Note: chunks_ids is stored as JSON in DB, 
                # aiomysql usually parses it back to a list automatically
                if isinstance(result['chunks'], str):
                    result['chunks'] = json.loads(result['chunks'])
                    
            return result
        

async def get_all_docs_metadata():
    pool = await get_db_pool()
    async with pool.acquire() as conn:
        async with conn.cursor(aiomysql.DictCursor) as cur:
            sql = "SELECT file_name AS file_name, file_unique_id AS file_unique_id FROM doc_meta"
            await cur.execute(sql)
            return await cur.fetchall()
        
async def status_tracking(task_id: str, status: str, progress: int, error: str = None):
    sql = """
    INSERT INTO task_log (task_id, status, progress, error_message)
    VALUES (%s, %s, %s, %s)
    ON DUPLICATE KEY UPDATE
        status = VALUES(status),
        progress = VALUES(progress),
        error_message = VALUES(error_message),
        updated_at = CURRENT_TIMESTAMP
    """
    
    pool = await get_db_pool()
    
    async with pool.acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute(sql, (task_id, status, progress, error))
            
        await conn.commit()


async def get_task_status_from_db(task_id: str):
    pool = await get_db_pool()
    
    async with pool.acquire() as conn:
        async with conn.cursor() as cur:
            query = "SELECT status, progress, error_message FROM task_log WHERE task_id = %s"
            
            await cur.execute(query, (task_id,))
            row = await cur.fetchone()
            
    if row:
        return {
            "status": row[0],
            "progress": row[1],
            "error": row[2]
        }
    return None