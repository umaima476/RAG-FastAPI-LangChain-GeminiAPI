# RAG-FastAPI-LangChain-GeminiAPI
A Retrieval-Augmented Generation (RAG) system built with FastAPI, LangChain, and Gemini API for intelligent context-aware question answering over custom data.

# Tech Stack & Architecture
1. *Framework*: FastAPI
2. *Orchestration*: LangChain Core / Expression Language (LCEL)
3. *LLM*: Google Gemini (gemini-2.5-flash) via ChatGoogleGenerativeAI
4. *Embeddings*: HuggingFace (sentence-transformers/all-MiniLM-L6-v2)
5. *Vector Database*: Chroma
6. *Relational Database*: MySQL via aiomysql and SQLAlchemy

# Features Engineered and Business Values Added
1. *Asynchronous Processing*: Users can upload files without interrupting ongoing chat interactions.
2. *Hallucination Prevention*: The system uses a strict system-level prompt wrapper. If an answer does not exist within your uploaded business documents, the model is explicitly blocked from using external web knowledge and will state that it does not know.
3. *JailBreaking Prevention*: Out-of-the-box protection featuring custom keyword blocklists, dynamic upstream safety calls (check_prompt_safety), and native Google Gemini API content safety thresholds to filter out harmful content before it ever touches your data layer. This prevents from prompt injection attacks, data poisoning, or users trying to manipulate the AI into exposing internal system rules.
4. *Source Citation*: Every chat response appends a raw structural metadata block detailing exactly which file, and text chunk populated the answer. This creates a full transparency.
