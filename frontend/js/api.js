/**
 * API Client — Centralized fetch wrapper for all backend API calls.
 */
const API = {
    baseUrl: '',

    async request(url, options = {}) {
        try {
            const response = await fetch(this.baseUrl + url, {
                headers: { 'Content-Type': 'application/json', ...options.headers },
                ...options,
            });

            if (!response.ok) {
                const error = await response.json().catch(() => ({ detail: response.statusText }));
                throw new Error(error.detail || `HTTP ${response.status}`);
            }

            return await response.json();
        } catch (error) {
            console.error(`API Error [${url}]:`, error);
            throw error;
        }
    },

    // -- Chat --
    async sendMessage(query, collectionId = null, conversationId = null) {
        return this.request('/api/chat', {
            method: 'POST',
            body: JSON.stringify({
                query,
                collection_id: collectionId || null,
                conversation_id: conversationId || null,
            }),
        });
    },

    async getConversations() {
        return this.request('/api/chat/conversations');
    },

    async getMessages(conversationId) {
        return this.request(`/api/chat/conversations/${conversationId}/messages`);
    },

    // -- Documents --
    async uploadDocument(file, collectionId = null) {
        const formData = new FormData();
        formData.append('file', file);
        if (collectionId) formData.append('collection_id', collectionId);

        const response = await fetch(this.baseUrl + '/api/documents/upload', {
            method: 'POST',
            body: formData,
        });

        if (!response.ok) {
            const error = await response.json().catch(() => ({ detail: response.statusText }));
            throw new Error(error.detail || `Upload failed: HTTP ${response.status}`);
        }

        return await response.json();
    },

    async getDocuments() {
        return this.request('/api/documents');
    },

    async getDocumentStatus(documentId) {
        return this.request(`/api/documents/${documentId}`);
    },

    async deleteDocument(documentId) {
        return this.request(`/api/documents/${documentId}`, { method: 'DELETE' });
    },

    // -- Collections --
    async createCollection(name, description = '') {
        return this.request('/api/collections', {
            method: 'POST',
            body: JSON.stringify({ name, description }),
        });
    },

    async getCollections() {
        return this.request('/api/collections');
    },

    async deleteCollection(collectionId) {
        return this.request(`/api/collections/${collectionId}`, { method: 'DELETE' });
    },

    // -- Health --
    async getHealth() {
        return this.request('/health');
    },
};
