/**
 * Chat Module — Handles message rendering, sending, and conversation management.
 */
const Chat = {
    currentConversationId: null,
    isLoading: false,

    /**
     * Send a message and display the response.
     */
    async sendMessage() {
        const input = document.getElementById('chatInput');
        const query = input.value.trim();
        if (!query || this.isLoading) return;

        const collectionSelect = document.getElementById('collectionSelect');
        const collectionId = collectionSelect.value || null;

        // Clear input and show message
        input.value = '';
        input.style.height = 'auto';
        document.getElementById('btnSend').disabled = true;

        // Hide welcome screen, show messages
        this.showMessages();

        // Render user message
        this.appendMessage('user', query);

        // Show typing indicator
        this.setLoading(true);

        try {
            const response = await API.sendMessage(query, collectionId, this.currentConversationId);

            // Update conversation ID
            this.currentConversationId = response.conversation_id;

            // Render assistant response
            this.appendMessage('assistant', response.answer, response.sources);

            // Update privacy indicator
            this.updatePrivacyIndicator(response.privacy_mode);

            // Refresh sidebar conversations
            App.loadConversations();

        } catch (error) {
            this.appendMessage('assistant', `⚠️ Error: ${error.message}. Please check that all services are running.`);
        } finally {
            this.setLoading(false);
        }
    },

    /**
     * Append a message to the chat area.
     */
    appendMessage(role, content, sources = []) {
        const container = document.getElementById('messagesContainer');

        const messageEl = document.createElement('div');
        messageEl.className = `message ${role}`;

        const avatarIcon = role === 'user'
            ? '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/></svg>'
            : '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M2 3h6a4 4 0 0 1 4 4v14a3 3 0 0 0-3-3H2z"/><path d="M22 3h-6a4 4 0 0 0-4 4v14a3 3 0 0 1 3-3h7z"/></svg>';

        const roleName = role === 'user' ? 'You' : 'KnowledgeRAG';

        let sourcesHTML = '';
        if (sources && sources.length > 0) {
            const chips = sources.map(s =>
                `<span class="source-chip" title="${s.chunk_text}">
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/></svg>
                    ${s.filename} (p.${s.page_number})
                </span>`
            ).join('');
            sourcesHTML = `<div class="message-sources">${chips}</div>`;
        }

        messageEl.innerHTML = `
            <div class="message-avatar">${avatarIcon}</div>
            <div class="message-body">
                <div class="message-role">${roleName}</div>
                <div class="message-content">${this.formatContent(content)}</div>
                ${sourcesHTML}
            </div>
        `;

        container.appendChild(messageEl);
        this.scrollToBottom();
    },

    /**
     * Format message content — basic markdown-like formatting.
     */
    formatContent(text) {
        return text
            // Bold
            .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
            // Inline code
            .replace(/`(.*?)`/g, '<code>$1</code>')
            // Bullet lists
            .replace(/^[-•]\s+(.+)$/gm, '<li>$1</li>')
            .replace(/(<li>.*<\/li>)/s, '<ul>$1</ul>')
            // Numbered lists
            .replace(/^\d+\.\s+(.+)$/gm, '<li>$1</li>')
            // Paragraphs
            .replace(/\n\n/g, '</p><p>')
            .replace(/\n/g, '<br>')
            .replace(/^(.+)$/, '<p>$1</p>');
    },

    /**
     * Load a conversation's messages.
     */
    async loadConversation(conversationId) {
        this.currentConversationId = conversationId;
        this.showMessages();
        document.getElementById('messagesContainer').innerHTML = '';

        try {
            const messages = await API.getMessages(conversationId);
            messages.forEach(msg => {
                this.appendMessage(msg.role, msg.content, msg.sources || []);
            });
        } catch (error) {
            console.error('Failed to load conversation:', error);
        }
    },

    /**
     * Start a new conversation.
     */
    newConversation() {
        this.currentConversationId = null;
        document.getElementById('messagesContainer').innerHTML = '';
        document.getElementById('messagesContainer').style.display = 'none';
        document.getElementById('welcomeScreen').style.display = 'flex';
        document.getElementById('chatTitle').textContent = 'Knowledge Base Chat';
        document.getElementById('chatSubtitle').textContent = 'Ask questions about your documents';
    },

    showMessages() {
        document.getElementById('welcomeScreen').style.display = 'none';
        document.getElementById('messagesContainer').style.display = 'flex';
    },

    setLoading(loading) {
        this.isLoading = loading;
        document.getElementById('typingIndicator').style.display = loading ? 'flex' : 'none';
        if (loading) this.scrollToBottom();
    },

    scrollToBottom() {
        const chatArea = document.getElementById('chatArea');
        requestAnimationFrame(() => {
            chatArea.scrollTop = chatArea.scrollHeight;
        });
    },

    updatePrivacyIndicator(isPrivate) {
        const badge = document.getElementById('privacyBadge');
        const note = document.getElementById('privacyNote');
        if (isPrivate) {
            badge.style.display = 'flex';
            note.textContent = '🔒 All data processed locally';
        } else {
            badge.style.borderColor = 'rgba(251, 191, 36, 0.2)';
            badge.style.background = 'rgba(251, 191, 36, 0.1)';
            badge.querySelector('span').textContent = 'Cloud Mode';
            badge.querySelector('.privacy-dot').style.background = '#fbbf24';
            note.textContent = '☁️ Using cloud LLM';
        }
    },
};
