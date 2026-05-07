from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from api import create_fastapi_app
import uvicorn



app = create_fastapi_app()


app.add_middleware(
    CORSMiddleware,
    allow_origins = ['http://127.0.0.1:8001'],
    allow_methods = ['*'],
    allow_headers = ['*']
)

app.mount('/api/staticFiles', StaticFiles(directory='api/staticFiles'), name='static')

@app.get('/')
async def root():
    return FileResponse('api/staticFiles/index.html')

if __name__ == "__main__":
    uvicorn.run("main:app",host="127.0.0.1", port=8001)





