/**
 * Upload Module — Handles document upload with drag & drop and progress tracking.
 */
const Upload = {
    /**
     * Initialize upload modal event listeners.
     */
    init() {
        const uploadZone = document.getElementById('uploadZone');
        const fileInput = document.getElementById('fileInput');

        // Click to browse
        uploadZone.addEventListener('click', () => fileInput.click());

        // File selected
        fileInput.addEventListener('change', (e) => {
            if (e.target.files.length > 0) {
                this.handleFile(e.target.files[0]);
            }
        });

        // Drag & drop
        uploadZone.addEventListener('dragover', (e) => {
            e.preventDefault();
            uploadZone.classList.add('drag-over');
        });

        uploadZone.addEventListener('dragleave', () => {
            uploadZone.classList.remove('drag-over');
        });

        uploadZone.addEventListener('drop', (e) => {
            e.preventDefault();
            uploadZone.classList.remove('drag-over');
            if (e.dataTransfer.files.length > 0) {
                this.handleFile(e.dataTransfer.files[0]);
            }
        });
    },

    /**
     * Handle a selected file — validate and upload.
     */
    async handleFile(file) {
        // Validate
        if (!file.name.toLowerCase().endsWith('.pdf')) {
            alert('Only PDF files are supported.');
            return;
        }

        const maxSize = 50 * 1024 * 1024; // 50MB
        if (file.size > maxSize) {
            alert('File too large. Maximum size is 50MB.');
            return;
        }

        const collectionId = document.getElementById('uploadCollection').value || null;

        // Show progress
        this.showProgress('Uploading...');

        try {
            const result = await API.uploadDocument(file, collectionId);
            this.showProgress('Processing document...', 60);

            // Poll for processing status
            await this.pollStatus(result.id);

            this.showProgress('✅ Document ready!', 100);

            // Refresh documents list
            App.loadDocuments();

            // Close modal after a short delay
            setTimeout(() => {
                this.closeModal();
                this.resetProgress();
            }, 1500);

        } catch (error) {
            this.showProgress(`❌ Error: ${error.message}`, 0);
            setTimeout(() => this.resetProgress(), 3000);
        }
    },

    /**
     * Poll document processing status.
     */
    async pollStatus(documentId) {
        const maxAttempts = 60; // 5 minutes max
        let attempts = 0;

        while (attempts < maxAttempts) {
            await new Promise(r => setTimeout(r, 5000)); // Wait 5s
            attempts++;

            try {
                const status = await API.getDocumentStatus(documentId);

                if (status.status === 'ready') {
                    return status;
                } else if (status.status === 'error') {
                    throw new Error(status.message);
                }

                // Still processing
                const progress = Math.min(60 + (attempts * 2), 95);
                this.showProgress(`Processing... (${status.chunk_count || 0} chunks)`, progress);

            } catch (error) {
                throw error;
            }
        }

        throw new Error('Processing timed out');
    },

    showProgress(text, percent = 30) {
        document.getElementById('uploadProgress').style.display = 'block';
        document.getElementById('progressText').textContent = text;
        document.getElementById('progressFill').style.width = `${percent}%`;
    },

    resetProgress() {
        document.getElementById('uploadProgress').style.display = 'none';
        document.getElementById('progressFill').style.width = '0%';
        document.getElementById('fileInput').value = '';
    },

    openModal() {
        document.getElementById('uploadModal').style.display = 'flex';
        this.loadCollectionOptions();
    },

    closeModal() {
        document.getElementById('uploadModal').style.display = 'none';
        this.resetProgress();
    },

    async loadCollectionOptions() {
        try {
            const collections = await API.getCollections();
            const select = document.getElementById('uploadCollection');
            select.innerHTML = '<option value="">No collection</option>';
            collections.forEach(c => {
                select.innerHTML += `<option value="${c.id}">${c.name}</option>`;
            });
        } catch (error) {
            console.error('Failed to load collections for upload:', error);
        }
    },
};
