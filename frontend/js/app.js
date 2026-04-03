/**
 * App Module — Main application controller. Initializes all modules,
 * manages global state, and handles sidebar navigation.
 */
const App = {
    /**
     * Initialize the application.
     */
    init() {
        this.bindEvents();
        Upload.init();
        this.loadCollections();
        this.loadDocuments();
        this.loadConversations();
        this.checkHealth();
    },

    /**
     * Bind all UI event listeners.
     */
    bindEvents() {
        // Chat input
        const chatInput = document.getElementById('chatInput');
        const btnSend = document.getElementById('btnSend');

        chatInput.addEventListener('input', () => {
            btnSend.disabled = !chatInput.value.trim();
            // Auto-resize textarea
            chatInput.style.height = 'auto';
            chatInput.style.height = Math.min(chatInput.scrollHeight, 150) + 'px';
        });

        chatInput.addEventListener('keydown', (e) => {
            if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault();
                Chat.sendMessage();
            }
        });

        btnSend.addEventListener('click', () => Chat.sendMessage());

        // New chat
        document.getElementById('btnNewChat').addEventListener('click', () => Chat.newConversation());

        // Upload modal
        document.getElementById('btnUpload').addEventListener('click', () => Upload.openModal());
        document.getElementById('modalClose').addEventListener('click', () => Upload.closeModal());
        document.getElementById('uploadModal').addEventListener('click', (e) => {
            if (e.target === e.currentTarget) Upload.closeModal();
        });

        // Collection modal
        document.getElementById('btnCreateCollection').addEventListener('click', () => {
            document.getElementById('collectionModal').style.display = 'flex';
        });
        document.getElementById('collectionModalClose').addEventListener('click', () => {
            document.getElementById('collectionModal').style.display = 'none';
        });
        document.getElementById('collectionModal').addEventListener('click', (e) => {
            if (e.target === e.currentTarget) e.target.style.display = 'none';
        });
        document.getElementById('btnSaveCollection').addEventListener('click', () => this.createCollection());

        // Sidebar tabs
        document.querySelectorAll('.tab-btn').forEach(btn => {
            btn.addEventListener('click', () => this.switchTab(btn.dataset.tab));
        });

        // Mobile sidebar
        document.getElementById('mobileMenu').addEventListener('click', () => {
            document.getElementById('sidebar').classList.toggle('open');
        });

        // Sidebar toggle
        document.getElementById('sidebarToggle').addEventListener('click', () => {
            document.getElementById('sidebar').classList.toggle('open');
        });
    },

    /**
     * Switch sidebar tab.
     */
    switchTab(tab) {
        document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
        document.querySelectorAll('.sidebar-content').forEach(p => p.classList.remove('active'));

        document.querySelector(`[data-tab="${tab}"]`).classList.add('active');
        document.getElementById(`${tab}Panel`).classList.add('active');
    },

    /**
     * Load conversations into sidebar.
     */
    async loadConversations() {
        try {
            const conversations = await API.getConversations();
            const list = document.getElementById('conversationsList');

            if (conversations.length === 0) {
                list.innerHTML = `
                    <div class="empty-state">
                        <svg width="40" height="40" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" opacity="0.4">
                            <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/>
                        </svg>
                        <p>No conversations yet</p>
                        <span>Start chatting to see history here</span>
                    </div>`;
                return;
            }

            list.innerHTML = conversations.map(c => `
                <div class="sidebar-item ${Chat.currentConversationId === c.id ? 'active' : ''}"
                     onclick="Chat.loadConversation('${c.id}')">
                    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" opacity="0.5">
                        <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/>
                    </svg>
                    <span class="sidebar-item-title">${c.title}</span>
                </div>
            `).join('');

        } catch (error) {
            console.error('Failed to load conversations:', error);
        }
    },

    /**
     * Load collections into sidebar and chat filter dropdown.
     */
    async loadCollections() {
        try {
            const collections = await API.getCollections();
            const list = document.getElementById('collectionsList');
            const select = document.getElementById('collectionSelect');

            // Update dropdown
            select.innerHTML = '<option value="">All Collections</option>';
            collections.forEach(c => {
                select.innerHTML += `<option value="${c.id}">${c.name}</option>`;
            });

            if (collections.length === 0) {
                list.innerHTML = `
                    <div class="empty-state">
                        <svg width="40" height="40" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" opacity="0.4">
                            <path d="M22 19a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h5l2 3h9a2 2 0 0 1 2 2z"/>
                        </svg>
                        <p>No collections</p>
                        <span>Organize documents into groups</span>
                    </div>`;
                return;
            }

            list.innerHTML = collections.map(c => `
                <div class="sidebar-item">
                    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" opacity="0.5">
                        <path d="M22 19a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h5l2 3h9a2 2 0 0 1 2 2z"/>
                    </svg>
                    <span class="sidebar-item-title">${c.name}</span>
                    <span class="sidebar-item-meta">${c.document_count} docs</span>
                    <button class="delete-btn" onclick="event.stopPropagation(); App.deleteCollection('${c.id}')" title="Delete">
                        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M3 6h18"/><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/></svg>
                    </button>
                </div>
            `).join('');

        } catch (error) {
            console.error('Failed to load collections:', error);
        }
    },

    /**
     * Load documents into sidebar.
     */
    async loadDocuments() {
        try {
            const documents = await API.getDocuments();
            const list = document.getElementById('documentsList');

            if (documents.length === 0) {
                list.innerHTML = `
                    <div class="empty-state">
                        <svg width="40" height="40" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" opacity="0.4">
                            <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/>
                            <polyline points="14 2 14 8 20 8"/>
                        </svg>
                        <p>No documents</p>
                        <span>Upload PDFs to get started</span>
                    </div>`;
                return;
            }

            list.innerHTML = documents.map(d => {
                const statusClass = d.status;
                const statusLabel = d.status === 'ready' ? `${d.chunk_count} chunks` : d.status;
                const sizeKB = Math.round(d.file_size_bytes / 1024);
                const sizeLabel = sizeKB > 1024 ? `${(sizeKB / 1024).toFixed(1)}MB` : `${sizeKB}KB`;

                return `
                    <div class="sidebar-item">
                        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" opacity="0.5">
                            <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/>
                            <polyline points="14 2 14 8 20 8"/>
                        </svg>
                        <span class="sidebar-item-title">${d.filename}</span>
                        <span class="status-badge ${statusClass}">${statusLabel}</span>
                        <button class="delete-btn" onclick="event.stopPropagation(); App.deleteDocument('${d.id}')" title="Delete">
                            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M3 6h18"/><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/></svg>
                        </button>
                    </div>
                `;
            }).join('');

        } catch (error) {
            console.error('Failed to load documents:', error);
        }
    },

    /**
     * Create a new collection.
     */
    async createCollection() {
        const name = document.getElementById('collectionName').value.trim();
        if (!name) return;

        const description = document.getElementById('collectionDesc').value.trim();

        try {
            await API.createCollection(name, description);
            document.getElementById('collectionModal').style.display = 'none';
            document.getElementById('collectionName').value = '';
            document.getElementById('collectionDesc').value = '';
            this.loadCollections();
        } catch (error) {
            alert(`Failed to create collection: ${error.message}`);
        }
    },

    /**
     * Delete a collection after confirmation.
     */
    async deleteCollection(id) {
        if (!confirm('Delete this collection and all its documents?')) return;
        try {
            await API.deleteCollection(id);
            this.loadCollections();
            this.loadDocuments();
        } catch (error) {
            alert(`Failed to delete: ${error.message}`);
        }
    },

    /**
     * Delete a document after confirmation.
     */
    async deleteDocument(id) {
        if (!confirm('Delete this document from the knowledge base?')) return;
        try {
            await API.deleteDocument(id);
            this.loadDocuments();
        } catch (error) {
            alert(`Failed to delete: ${error.message}`);
        }
    },

    /**
     * Check system health on startup.
     */
    async checkHealth() {
        try {
            const health = await API.getHealth();
            Chat.updatePrivacyIndicator(health.privacy_mode);

            if (health.status !== 'healthy') {
                console.warn('System health:', health);
            }
        } catch (error) {
            console.warn('Health check failed (services may still be starting):', error);
        }
    },
};

// -- Initialize App on DOM Ready --
document.addEventListener('DOMContentLoaded', () => App.init());
