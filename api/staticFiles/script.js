document.addEventListener('DOMContentLoaded', () => {
    // 1. Elements
    const uploadForm = document.getElementById('uploadForm');
    const fileListElement = document.getElementById('fileList');
    const loaderView = document.getElementById('loaderView');
    const statusText = document.getElementById('statusText');
    const progressBar = document.getElementById('progressBar');
    const uploadStatus = document.getElementById('uploadStatus');
    const chatWindow = document.getElementById('chat-window');
    const userInput = document.getElementById('user-input');
    const sendBtn = document.getElementById('send-btn');
    const sessionId = "123";

    // 🚀 Load docs immediately on startup
    loadUploadedDocs();

    // --- UPLOAD & POLLING LOGIC ---
    if (uploadForm) {
        uploadForm.addEventListener('submit', async (e) => {
            e.preventDefault();
            const fileInput = document.getElementById('fileInput');
            if (!fileInput.files[0]) return;

            const formData = new FormData();
            formData.append('file', fileInput.files[0]);

            try {
                uploadForm.style.display = 'none';
                loaderView.style.display = 'block';
                updateLoader(5, "Uploading file to server...");

                const response = await fetch('http://127.0.0.1:8001/upload-doc', { 
                    method: 'POST', 
                    body: formData 
                });
                const data = await response.json();

                if (response.ok) {
                    uploadForm.reset();
                    pollTaskStatus(data.task_id);
                } else {
                    resetUI(`Error: ${data.detail}`, true);
                }
            } catch (error) {
                resetUI("Connection failed. Is the server running?", true);
            }
        });
    }

    async function pollTaskStatus(taskId) {
        const pollInterval = setInterval(async () => {
            try {
                const response = await fetch(`http://127.0.0.1:8001/task-status/${taskId}`);
                if (!response.ok) throw new Error("Server error");

                const data = await response.json();
                
                if (data.progress !== undefined) {
                    const displayStatus = data.status_data.charAt(0).toUpperCase() + data.status_data.slice(1);
                    updateLoader(data.progress, displayStatus);
                }

                if (data.status === 'completed') {
                    clearInterval(pollInterval);
                    updateLoader(100, "Processing Complete!");
                    setTimeout(() => {
                        const chunkMsg = data.chunks ? `Indexed ${data.chunks} chunks.` : "Index complete.";
                        resetUI(`Success! ${chunkMsg}`, false);
                        loadUploadedDocs(); 
                    }, 500);
                } else if (data.status === 'failed') {
                    clearInterval(pollInterval);
                    resetUI(`Failed: ${data.error}`, true);
                }
            } catch (err) {
                console.error("Polling error:", err);
            }
        }, 2000);
    }

    // --- CHAT LOGIC (Moved inside DOMContentLoaded) ---

    if (sendBtn) {
        sendBtn.addEventListener('click', handleChat);
    }

    if (userInput) {
        userInput.addEventListener('keydown', (e) => {
            if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault();
                handleChat();
            }
        });

        userInput.addEventListener('input', function() {
            this.style.height = 'auto';
            const newHeight = Math.min(this.scrollHeight, 200);
            this.style.height = newHeight + 'px';
        });
    }

    async function handleChat() {
        const text = userInput.value.trim();
        if (!text) return;

        addMessage(text, 'user');
        userInput.value = '';
        userInput.style.height = '40px'; // Reset height

        const aiBubble = addMessage('', 'ai');
        const loader = document.createElement('span');
        loader.className = 'ai-loader';
        loader.innerText = "AI is thinking...";
        aiBubble.appendChild(loader);
        
        const textContainer = document.createElement('div');
        aiBubble.appendChild(textContainer);
        
        let accumulatedMarkdown = "";
        let isStreamingStarted = false; 
        
        try {
            // Using 127.0.0.1 for consistency
            const response = await fetch(`http://127.0.0.1:8001/chat?query=${encodeURIComponent(text)}&session_id=${sessionId}`);
            const reader = response.body.getReader();
            const decoder = new TextDecoder();

            while (true) {
                const { done, value } = await reader.read();
                if (done) break;

                if (!isStreamingStarted) {
                    loader.remove(); 
                    isStreamingStarted = true;
                }

                let chunk = decoder.decode(value, { stream: true });

                if (chunk.includes("__METADATA__")) {
                    const parts = chunk.split("__METADATA__");
                    accumulatedMarkdown += parts[0];
                    try {
                        const sources = JSON.parse(parts[1].trim());
                        renderSourceChips(sources, aiBubble);
                    } catch (e) {
                        console.error("Metadata parse error", e);
                    }
                    chunk = ""; 
                }

                accumulatedMarkdown += chunk;
                if (accumulatedMarkdown.trim()) {
                    textContainer.innerHTML = marked.parse(accumulatedMarkdown);
                }
                chatWindow.scrollTop = chatWindow.scrollHeight;
            }
        } catch (err) {
            console.error("Chat Error:", err);
            loader.innerText = "Error connecting to server.";
        }
    }

    // --- HELPER FUNCTIONS ---
    function addMessage(text, sender) {
        const div = document.createElement('div');
        div.className = `msg ${sender}`;
        div.innerText = text;
        chatWindow.appendChild(div);
        chatWindow.scrollTop = chatWindow.scrollHeight;
        return div;
    }

    function updateLoader(percent, text) {
        progressBar.style.width = percent + '%';
        progressBar.innerText = percent + '%';
        statusText.innerText = text;
    }

    function resetUI(message, isError) {
        loaderView.style.display = 'none';
        uploadForm.style.display = 'block';
        uploadStatus.innerHTML = `<p style="color: ${isError ? '#ff4d4d' : '#ffffff'}">${message}</p>`;
        progressBar.style.width = '0%';
    }
});

// --- GLOBAL FUNCTIONS (Stay outside for HTML onclick access) ---

async function loadUploadedDocs() {
    const fileListElement = document.getElementById('fileList');
    if (!fileListElement) return;

    try {
        const response = await fetch('http://127.0.0.1:8001/uploaded-docs');
        const result = await response.json();

        if (result.status === "success") {
            fileListElement.innerHTML = ''; 
            if (result.data.length === 0) {
                fileListElement.innerHTML = '<li style="color:white; padding:10px;">No documents found.</li>';
                return;
            }

            result.data.forEach(file => {
                const li = document.createElement('li');
                li.style.cssText = "border-bottom: 1px solid #5a0016; padding: 10px; list-style: none; color: #F5F5DC;";
                li.innerHTML = `
                    <div style="display: flex; justify-content: space-between; align-items: center;">
                        <div style="max-width: 200px; overflow: hidden;">
                            <strong style="font-size:14px; color: #5a0016;">${file.file_name}</strong><br>
                            <small style="color: black; font-size:10px;">${file.file_unique_id}</small>
                        </div>
                        <button onclick="deleteFile('${file.file_unique_id}')" style="background:none; border:none; color: #ff4d4d; cursor: pointer; font-weight:bold;">✕</button>
                    </div>
                `;
                fileListElement.appendChild(li);
            });
        }
    } catch (err) { console.error("Fetch error:", err); }
}

async function deleteFile(fileId) {
    if(!confirm("Delete this document and all its embeddings?")) return;
    try {
        const response = await fetch(`http://127.0.0.1:8001/delete-doc/${fileId}`, { method: 'DELETE' });
        const result = await response.json();
        if (result.status === "success") {
            loadUploadedDocs(); 
        }
    } catch (err) { console.error("Delete failed:", err); }
}

function showRightSidebar(source) {
    const sidebar = document.getElementById('sidebar');
    const sidebarContent = document.getElementById('sidebar-content');
    if (sidebar && sidebarContent) {
        sidebar.style.display = "block";
        sidebarContent.innerHTML = `
            <div style="margin-bottom: 15px; border-bottom: 1px solid #800020; color: #333; padding-bottom: 10px;">
                <p><strong>File:</strong> ${source.filename}</p>
                <p><strong>Chunk ID:</strong> ${source.chunk}</p>
            </div>
            <div style="font-size: 0.9em; line-height: 1.6; color: #333; background: #fff; padding: 10px; border-radius: 5px; border: 1px solid #eee;">
                ${source.content}
            </div>
            <button onclick="document.getElementById('sidebar').style.display='none'" 
                    style="margin-top: 15px; width: 100%; padding: 5px; cursor: pointer;">
                Close Sidebar
            </button>
        `;
    }
}

function renderSourceChips(sources, container) {
    if (!sources || sources.length === 0) return;
    const sourceWrapper = document.createElement('div');
    sourceWrapper.style.marginTop = "10px";
    sourceWrapper.style.padding = "5px";
    sourceWrapper.style.borderTop = "1px solid rgba(0,0,0,0.1)";
    
    let title = document.createElement('small');
    title.style.cssText = "display:block; color:#800020; font-weight:bold; margin-bottom:4px;";
    title.innerText = "Sources (click to view):";
    sourceWrapper.appendChild(title);

    sources.forEach(s => {
        const chip = document.createElement('span');
        chip.style.cssText = "background:#800020; color:#F5F5DC; padding:2px 8px; border-radius:4px; font-size:10px; margin-right:4px; cursor:pointer; display:inline-block;";
        chip.innerText = `${s.filename} (Ch ${s.chunk})`;
        chip.onclick = () => showRightSidebar(s);
        sourceWrapper.appendChild(chip);
    });
    container.appendChild(sourceWrapper);
}