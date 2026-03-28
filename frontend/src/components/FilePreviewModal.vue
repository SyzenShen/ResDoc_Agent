<template>
  <div class="modal-overlay" @click="closeModal">
    <div class="modal-container" @click.stop>
      <!-- Modal Header -->
      <div class="modal-header">
        <div class="file-info">
          <h2>{{ file.title || file.original_filename }}</h2>
          <div class="file-meta">
            <span class="format">{{ file.file_format }}</span>
            <span class="size">{{ formatFileSize(file.file_size) }}</span>
            <span class="date">{{ formatDate(file.uploaded_at) }}</span>
          </div>
        </div>
        <button @click="closeModal" class="close-btn">✕</button>
      </div>

      <!-- Modal Content -->
      <div class="modal-content">
        <!-- Loading State -->
        <div v-if="isLoading" class="loading-state">
          <div class="loading-spinner"></div>
          <p>Loading preview...</p>
        </div>

        <!-- Preview Content -->
        <div v-else-if="previewData" class="preview-content">
          <!-- Text Preview -->
          <div v-if="previewData.type === 'text'" class="text-preview">
            <div class="preview-header">
              <h3>Text Preview</h3>
              <div class="text-stats">
                <span>{{ previewData.total_lines }} lines</span>
                <span>{{ previewData.preview_chars }}/{{ previewData.total_chars }} chars</span>
              </div>
            </div>
            <pre class="text-content">{{ previewData.content }}</pre>
          </div>

          <!-- Sequence Preview -->
          <div v-else-if="previewData.type === 'sequence'" class="sequence-preview">
            <div class="preview-header">
              <h3>{{ previewData.format }} Sequence Preview</h3>
              <div class="sequence-stats">
                <span>First {{ previewData.total_lines_preview }} lines</span>
              </div>
            </div>
            <pre class="sequence-content">{{ previewData.content }}</pre>
          </div>

          <!-- PDF Preview -->
          <div v-else-if="previewData.type === 'pdf_text'" class="pdf-preview">
            <div class="preview-header">
              <h3>PDF Text Preview</h3>
              <div class="pdf-stats">
                <span>{{ previewData.page_count }} pages</span>
                <span>Source: {{ previewData.source }}</span>
              </div>
            </div>
            <div class="pdf-content">{{ previewData.content }}</div>
          </div>

          <!-- PDF Info -->
          <div v-else-if="previewData.type === 'pdf_info'" class="pdf-info">
            <div class="preview-header">
              <h3>PDF File Info</h3>
            </div>
            <p class="pdf-message">{{ displayMessage }}</p>
            <div v-if="previewData.metadata" class="metadata-display">
              <h4>Metadata:</h4>
              <pre>{{ JSON.stringify(previewData.metadata, null, 2) }}</pre>
            </div>
            <a :href="previewData.download_url" class="download-link" target="_blank">
              Download to view full content
            </a>
          </div>

          <!-- Metadata Only -->
          <div v-else-if="previewData.type === 'metadata_only'" class="metadata-only">
            <div class="preview-header">
              <h3>File Info</h3>
            </div>
            <p class="metadata-message">{{ displayMessage }}</p>
          </div>

          <!-- Error State -->
          <div v-else-if="previewData.type === 'error'" class="error-preview">
            <div class="error-icon"></div>
            <h3>Preview Failed</h3>
            <p>{{ previewData.message }}</p>
          </div>
        </div>

          <!-- Error State -->
        <div v-else-if="error" class="error-state">
          <div class="error-icon"></div>
          <h3>Load Failed</h3>
          <p>{{ error }}</p>
        </div>
      </div>

      <!-- File Details -->
      <div class="file-details">
        <h3>File Details</h3>
        <div class="details-grid">
          <div class="detail-item">
            <label>Project:</label>
            <span>{{ file.project }}</span>
          </div>
          <div class="detail-item">
            <label>Uploader:</label>
            <span>{{ file.uploader }}</span>
          </div>
          <div class="detail-item">
            <label>Document Type:</label>
            <span>{{ file.document_type }}</span>
          </div>
          <div class="detail-item">
            <label>Access Level:</label>
            <span>{{ file.access_level }}</span>
          </div>
          <div v-if="file.organism" class="detail-item">
            <label>Organism:</label>
            <span>{{ file.organism }}</span>
          </div>
          <div v-if="file.experiment_type" class="detail-item">
            <label>Experiment Type:</label>
            <span>{{ file.experiment_type }}</span>
          </div>
          <div v-if="file.qc_status" class="detail-item">
            <label>QC Status:</label>
            <span>{{ file.qc_status }}</span>
          </div>
          <div v-if="file.checksum" class="detail-item">
            <label>Checksum:</label>
            <span class="checksum">{{ file.checksum }}</span>
          </div>
        </div>
        
        <div v-if="file.description" class="description-section">
          <label>Description:</label>
          <p>{{ file.description }}</p>
        </div>
        
        <div v-if="file.tags_list && file.tags_list.length > 0" class="tags-section">
          <label>Tags:</label>
          <div class="tags">
            <span v-for="tag in file.tags_list" :key="tag" class="tag">{{ tag }}</span>
          </div>
        </div>

        <div class="ai-panel">
          <div class="ai-panel-header">
            <h4 class="ai-title">知识解读</h4>
            <div class="ai-actions">
              <button type="button" class="action-btn ai-btn" @click.stop.prevent="syncToKnowledgeBase" :disabled="aiIsSyncing">
                {{ aiIsSyncing ? 'Syncing…' : '送入知识库' }}
              </button>
              <button type="button" class="action-btn ai-btn secondary" @click.stop.prevent="refreshSyncStatus" :disabled="aiIsRefreshing">
                {{ aiIsRefreshing ? 'Refreshing…' : '查看同步状态' }}
              </button>
              <button type="button" class="action-btn ai-btn secondary" @click.stop.prevent="interpretThisDoc" :disabled="aiIsInterpreting">
                {{ aiIsInterpreting ? 'Working…' : 'AI解读本文档' }}
              </button>
            </div>
          </div>

          <div class="ai-dataset">
            <label>Dataset:</label>
            <input v-model="aiDatasetName" class="ai-input" type="text" />
          </div>

          <div v-if="aiBinding" class="ai-status">
            <div class="ai-status-row">
              <span class="k">parse_status</span>
              <span class="v">{{ aiBinding.parse_status }}</span>
            </div>
            <div class="ai-status-row">
              <span class="k">dataset_name</span>
              <span class="v">{{ aiBinding.dataset_name }}</span>
            </div>
            <div class="ai-status-row">
              <span class="k">last_synced_at</span>
              <span class="v">{{ formatDate(aiBinding.last_synced_at) }}</span>
            </div>
            <div v-if="aiBinding.last_error" class="ai-error">
              {{ aiBinding.last_error }}
            </div>
          </div>
          <div v-else class="ai-status ai-muted">
            No sync record yet.
          </div>

          <div v-if="aiInterpretation" class="ai-answer">
            <h5 class="ai-answer-title">Answer Summary</h5>
            <div class="ai-answer-text">{{ aiInterpretation }}</div>
          </div>
          <div v-if="aiNotice" class="ai-notice">{{ aiNotice }}</div>
          <div v-if="aiError" class="ai-error">
            {{ aiError }}
          </div>
        </div>

        <!-- Extracted Metadata -->
        <div v-if="file.extracted_metadata && Object.keys(file.extracted_metadata).length > 0" class="extracted-metadata">
          <h4>Automatically Extracted Metadata</h4>
          <div class="metadata-content">
            <pre>{{ JSON.stringify(file.extracted_metadata, null, 2) }}</pre>
          </div>
        </div>
      </div>

      <!-- Modal Footer Actions -->
      <div class="modal-footer">
        <button @click="downloadFile" class="action-btn download-btn">
          Download
        </button>
        <button @click="closeModal" class="action-btn close-btn">
          Close
        </button>
      </div>
    </div>
  </div>
</template>

<script>
import { ref, onMounted, computed } from 'vue'
import { useFilesStore } from '../stores/files'
import axios from 'axios'

export default {
  name: 'FilePreviewModal',
  props: {
    file: {
      type: Object,
      required: true
    }
  },
  emits: ['close'],
  setup(props, { emit }) {
    const filesStore = useFilesStore()
    
    const isLoading = ref(true)
    const previewData = ref(null)
    const error = ref(null)
    const aiDatasetName = ref(`file-${props.file.id}`)
    const aiBinding = ref(null)
    const aiError = ref('')
    const aiIsRefreshing = ref(false)
    const aiIsSyncing = ref(false)
    const aiIsInterpreting = ref(false)
    const aiInterpretation = ref('')
    const aiNotice = ref('')
    
    const closeModal = () => {
      emit('close')
    }
    
    const loadPreview = async () => {
      try {
        isLoading.value = true
        error.value = null
        
        const response = await filesStore.getFilePreview(props.file.id)
        previewData.value = response.preview
        
      } catch (err) {
        console.error('Load preview failed:', err)
        error.value = err.message || 'Preview loading failed'
      } finally {
        isLoading.value = false
      }
    }
    const displayMessage = computed(() => {
      const msg = previewData.value?.message || ''
      const zh = '此文件格式不支持预览，仅显示元数据信息'
      if (msg.includes(zh)) return 'This file format is not supported for preview; only metadata is displayed'
      return msg
    })
    
    const downloadFile = async () => {
      try {
        await filesStore.downloadFile(props.file.id, props.file.original_filename)
      } catch (err) {
        console.error('Download failed:', err)
      }
    }
    
    const formatFileSize = (bytes) => {
      if (!bytes) return '0 B'
      const k = 1024
      const sizes = ['B', 'KB', 'MB', 'GB', 'TB']
      const i = Math.floor(Math.log(bytes) / Math.log(k))
      return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i]
    }
    
    const formatDate = (dateString) => {
      if (!dateString) return ''
      return new Date(dateString).toLocaleDateString('en-US', {
        year: 'numeric',
        month: 'short',
        day: 'numeric',
        hour: '2-digit',
        minute: '2-digit',
        second: '2-digit'
      })
    }

    const refreshSyncStatus = async () => {
      aiError.value = ''
      aiNotice.value = ''
      aiIsRefreshing.value = true
      try {
        const res = await axios.get('/api/ai/bindings', { params: { file_id: props.file.id } })
        const list = Array.isArray(res.data) ? res.data : []
        aiBinding.value = list.length ? list[0] : null
        if (aiBinding.value?.dataset_name) {
          aiDatasetName.value = aiBinding.value.dataset_name
        }
        aiNotice.value = `已刷新：${new Date().toLocaleTimeString()}`
      } catch (err) {
        aiError.value = err?.response?.data?.detail || err?.response?.data?.error || err?.message || 'Failed to fetch sync status'
      } finally {
        aiIsRefreshing.value = false
      }
    }

    const syncToKnowledgeBase = async () => {
      aiError.value = ''
      aiNotice.value = ''
      aiIsSyncing.value = true
      try {
        const payload = { file_id: props.file.id, dataset_name: aiDatasetName.value.trim(), parse_type: 'auto' }
        const res = await axios.post('/api/ai/sync-document', payload)
        aiBinding.value = res.data || null
        aiNotice.value = `已提交同步：${new Date().toLocaleTimeString()}`
      } catch (err) {
        aiError.value = err?.response?.data?.detail || err?.response?.data?.error || err?.message || 'Sync failed'
      } finally {
        aiIsSyncing.value = false
      }
    }

    const interpretThisDoc = async () => {
      aiError.value = ''
      aiNotice.value = ''
      aiInterpretation.value = ''
      aiIsInterpreting.value = true
      try {
        if (!aiBinding.value) {
          await syncToKnowledgeBase()
        }
        const q = `请仅基于该文件给出结构化解读：1) 摘要 2) 关键要点(<=6条) 3) 可交付输出(如清单/步骤/表格建议)。文件名：${props.file.title || props.file.original_filename || ''}`
        const payload = {
          project_id: props.file.project || '',
          query: q,
          dataset_names: aiDatasetName.value ? [aiDatasetName.value] : [],
          file_ids: [props.file.id]
        }
        const res = await axios.post('/api/ai/query', payload)
        aiInterpretation.value = res.data?.answer_summary || res.data?.answer || ''
        aiNotice.value = `已生成解读：${new Date().toLocaleTimeString()}`
      } catch (err) {
        aiError.value = err?.response?.data?.detail || err?.response?.data?.error || err?.message || 'Interpretation failed'
      } finally {
        aiIsInterpreting.value = false
      }
    }
    
    onMounted(() => {
      loadPreview()
      refreshSyncStatus()
    })
    
    return {
      isLoading,
      previewData,
      error,
      closeModal,
      downloadFile,
      formatFileSize,
      formatDate,
      displayMessage,
      aiDatasetName,
      aiBinding,
      aiError,
      aiIsRefreshing,
      aiIsSyncing,
      aiIsInterpreting,
      aiInterpretation,
      aiNotice,
      refreshSyncStatus,
      syncToKnowledgeBase,
      interpretThisDoc
    }
  }
}
</script>

<style scoped>
.modal-overlay {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.7);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 1000;
  padding: 20px;
}

.modal-container {
  background: white;
  border-radius: 12px;
  max-width: 90vw;
  max-height: 90vh;
  width: 1000px;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  box-shadow: 0 10px 30px rgba(0, 0, 0, 0.3);
}

.modal-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  padding: 20px;
  border-bottom: 1px solid #e9ecef;
  background: #f8f9fa;
}

.file-info h2 {
  margin: 0 0 8px 0;
  color: #2c3e50;
  font-size: 1.4rem;
}

.file-meta {
  display: flex;
  gap: 15px;
  color: #6c757d;
  font-size: 0.9rem;
}

.format {
  background: #e9ecef;
  padding: 2px 8px;
  border-radius: 4px;
}

.close-btn {
  background: none;
  border: none;
  font-size: 1.5rem;
  cursor: pointer;
  color: #6c757d;
  padding: 5px;
  border-radius: 4px;
  transition: background 0.3s;
}

.close-btn:hover {
  background: #e9ecef;
}

.modal-content {
  flex: 1;
  overflow-y: auto;
  padding: 20px;
  min-height: 300px;
}

.loading-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  height: 200px;
  color: #6c757d;
}

.loading-spinner {
  width: 40px;
  height: 40px;
  border: 4px solid #f3f3f3;
  border-top: 4px solid #3498db;
  border-radius: 50%;
  animation: spin 1s linear infinite;
  margin-bottom: 15px;
}

@keyframes spin {
  0% { transform: rotate(0deg); }
  100% { transform: rotate(360deg); }
}

.preview-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 15px;
  padding-bottom: 10px;
  border-bottom: 1px solid #e9ecef;
}

.preview-header h3 {
  margin: 0;
  color: #2c3e50;
}

.text-stats, .sequence-stats, .pdf-stats {
  display: flex;
  gap: 15px;
  color: #6c757d;
  font-size: 0.9rem;
}

.text-content, .sequence-content {
  background: #f8f9fa;
  padding: 15px;
  border-radius: 6px;
  font-family: 'Courier New', monospace;
  font-size: 0.9rem;
  line-height: 1.4;
  overflow-x: auto;
  white-space: pre-wrap;
  max-height: 400px;
  overflow-y: auto;
}

.pdf-content {
  background: #f8f9fa;
  padding: 15px;
  border-radius: 6px;
  line-height: 1.6;
  max-height: 400px;
  overflow-y: auto;
}

.pdf-message, .metadata-message {
  color: #6c757d;
  font-style: italic;
  margin-bottom: 15px;
}

.download-link {
  display: inline-block;
  padding: 10px 20px;
  background: #3498db;
  color: white;
  text-decoration: none;
  border-radius: 6px;
  transition: background 0.3s;
}

.download-link:hover {
  background: #2980b9;
}

.metadata-display, .metadata-content {
  background: #f8f9fa;
  padding: 15px;
  border-radius: 6px;
  margin-top: 15px;
}

.metadata-display h4 {
  margin-top: 0;
  color: #495057;
}

.metadata-display pre, .metadata-content pre {
  font-family: 'Courier New', monospace;
  font-size: 0.8rem;
  line-height: 1.4;
  margin: 0;
  white-space: pre-wrap;
  max-height: 200px;
  overflow-y: auto;
}

.error-preview, .error-state {
  text-align: center;
  padding: 40px 20px;
  color: #e74c3c;
}

.error-icon {
  font-size: 3rem;
  margin-bottom: 15px;
}

.file-details {
  padding: 20px;
  border-top: 1px solid #e9ecef;
  background: #f8f9fa;
}

.file-details h3 {
  margin-top: 0;
  margin-bottom: 15px;
  color: #2c3e50;
}

.details-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
  gap: 15px;
  margin-bottom: 20px;
}

.detail-item {
  display: flex;
  flex-direction: column;
  gap: 5px;
}

.detail-item label {
  font-weight: 600;
  color: #495057;
  font-size: 0.9rem;
}

.detail-item span {
  color: #6c757d;
}

.checksum {
  font-family: 'Courier New', monospace;
  font-size: 0.8rem;
  word-break: break-all;
}

.description-section, .tags-section {
  margin-bottom: 20px;
}

.description-section label, .tags-section label {
  display: block;
  font-weight: 600;
  color: #495057;
  margin-bottom: 8px;
}

.description-section p {
  color: #6c757d;
  line-height: 1.5;
  margin: 0;
}

.tags {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.tag {
  background: #e9ecef;
  padding: 4px 12px;
  border-radius: 16px;
  font-size: 0.8rem;
  color: #495057;
}

.extracted-metadata {
  margin-top: 20px;
}

.extracted-metadata h4 {
  margin-bottom: 10px;
  color: #495057;
}

.modal-footer {
  display: flex;
  justify-content: flex-end;
  gap: 15px;
  padding: 20px;
  border-top: 1px solid #e9ecef;
  background: #f8f9fa;
}

.action-btn {
  padding: 10px 20px;
  border: none;
  border-radius: 6px;
  cursor: pointer;
  font-size: 0.9rem;
  transition: background 0.3s;
}

.download-btn {
  background: #28a745;
  color: white;
}

.download-btn:hover {
  background: #218838;
}

.modal-footer .close-btn {
  background: #6c757d;
  color: white;
}

.modal-footer .close-btn:hover {
  background: #5a6268;
}

.ai-panel {
  margin-top: 16px;
  padding: 14px;
  border: 1px solid #e9ecef;
  border-radius: 10px;
  background: #ffffff;
}

.ai-panel-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 10px;
}

.ai-title {
  margin: 0;
  color: #2c3e50;
  font-size: 1rem;
  font-weight: 650;
}

.ai-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  justify-content: flex-end;
}

.ai-btn {
  background: rgba(58, 126, 185, 0.12);
  color: rgb(45, 102, 150);
}

.ai-btn:hover {
  background: rgba(58, 126, 185, 0.18);
}

.ai-btn.secondary {
  background: #f3f2f1;
  color: #323130;
}

.ai-btn.secondary:hover {
  background: #edebe9;
}

.ai-btn:disabled {
  opacity: 0.65;
  cursor: not-allowed;
}

.ai-dataset {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 10px;
}

.ai-dataset label {
  font-weight: 600;
  color: #495057;
  font-size: 0.9rem;
  white-space: nowrap;
}

.ai-input {
  flex: 1;
  min-width: 180px;
  border: 1px solid #e0e0e0;
  border-radius: 8px;
  padding: 8px 10px;
  font-size: 14px;
}

.ai-status {
  border-top: 1px solid #f0f0f0;
  padding-top: 10px;
}

.ai-muted {
  color: #6c757d;
}

.ai-status-row {
  display: flex;
  justify-content: space-between;
  gap: 10px;
  padding: 4px 0;
  font-size: 13px;
}

.ai-status-row .k {
  color: #6c757d;
}

.ai-status-row .v {
  color: #323130;
  font-weight: 550;
  word-break: break-all;
  text-align: right;
}

.ai-error {
  margin-top: 8px;
  color: #e74c3c;
  font-size: 13px;
  white-space: pre-wrap;
}

.ai-notice {
  margin-top: 8px;
  color: rgba(17, 24, 39, 0.72);
  font-size: 13px;
  white-space: pre-wrap;
}

.ai-answer {
  margin-top: 12px;
  border-top: 1px solid #f0f0f0;
  padding-top: 10px;
}

.ai-answer-title {
  margin: 0 0 8px 0;
  color: #2c3e50;
  font-size: 0.95rem;
}

.ai-answer-text {
  white-space: pre-wrap;
  color: #323130;
  line-height: 1.5;
  font-size: 14px;
}

/* Responsive */
@media (max-width: 768px) {
  .modal-container {
    width: 95vw;
    height: 95vh;
  }
  
  .modal-header {
    flex-direction: column;
    gap: 15px;
    align-items: stretch;
  }
  
  .file-meta {
    flex-direction: column;
    gap: 8px;
  }
  
  .details-grid {
    grid-template-columns: 1fr;
  }
  
  .modal-footer {
    flex-direction: column;
  }
}
</style>
