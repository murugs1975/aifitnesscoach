import { useState, useRef, useEffect } from 'react';
import {
  Search,
  Upload,
  FileText,
  FolderOpen,
  Trash2,
  Loader2,
  AlertTriangle,
  CheckCircle,
  X,
  Settings,
  HardDrive,
  Cloud,
  ChevronDown,
  ChevronRight,
  Hash,
  Sparkles,
} from 'lucide-react';
import { useKnowledge, useUploadDocument, useDeleteDocument, useDocument, useDocumentChunks } from '@/hooks/useKnowledge';
import type { KnowledgeDocument, DocumentChunk } from '@/services/knowledge-service';
import { settingsService } from '@/services/settings-service';

function formatFileSize(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

function formatDate(dateStr: string): string {
  const date = new Date(dateStr);
  const diff = Date.now() - date.getTime();
  const hours = Math.floor(diff / 3600000);
  if (hours < 1) return 'Just now';
  if (hours < 24) return `${hours}h ago`;
  const days = Math.floor(hours / 24);
  if (days < 7) return `${days}d ago`;
  return date.toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' });
}

const CATEGORIES = [
  { id: 'general', name: 'General' },
  { id: 'fitness', name: 'Fitness' },
  { id: 'nutrition', name: 'Nutrition' },
  { id: 'medical', name: 'Medical' },
  { id: 'policy', name: 'Policy' },
];

/* ------------------------------------------------------------------ */
/*  Processing progress indicator for a single document               */
/* ------------------------------------------------------------------ */
function ProcessingBadge({ docId }: { docId: string }) {
  const { data: doc } = useDocument(docId);
  const status = doc?.status ?? 'processing';

  if (status === 'indexed') {
    return (
      <span className="badge badge-success flex items-center gap-1">
        <CheckCircle className="w-3 h-3" />
        indexed
      </span>
    );
  }
  if (status === 'failed') {
    return (
      <span className="badge badge-danger flex items-center gap-1">
        <AlertTriangle className="w-3 h-3" />
        failed
      </span>
    );
  }
  // processing
  return (
    <span className="badge badge-warning flex items-center gap-1">
      <Loader2 className="w-3 h-3 animate-spin" />
      embedding...
    </span>
  );
}

/* ------------------------------------------------------------------ */
/*  Collapsible chunks viewer for a single document                   */
/* ------------------------------------------------------------------ */
function ChunksViewer({ docId }: { docId: string }) {
  const [isOpen, setIsOpen] = useState(false);
  const { data, isLoading, error } = useDocumentChunks(isOpen ? docId : null);

  return (
    <div className="mt-3 border-t border-gray-100 pt-3">
      <button
        onClick={() => setIsOpen(!isOpen)}
        className="flex items-center gap-1.5 text-sm text-primary-600 hover:text-primary-800 font-medium transition-colors"
      >
        {isOpen ? <ChevronDown className="w-4 h-4" /> : <ChevronRight className="w-4 h-4" />}
        <Sparkles className="w-3.5 h-3.5" />
        View Vector Chunks
      </button>

      {isOpen && (
        <div className="mt-3 space-y-2">
          {/* Chunk metadata header */}
          {data && (
            <div className="flex flex-wrap gap-3 text-xs text-gray-500 mb-2">
              <span className="bg-gray-100 px-2 py-1 rounded">
                {data.total_chunks} chunks
              </span>
              {data.chunk_size_used != null && (
                <span className="bg-gray-100 px-2 py-1 rounded">
                  chunk size: {data.chunk_size_used} chars
                </span>
              )}
              {data.chunk_overlap_used != null && (
                <span className="bg-gray-100 px-2 py-1 rounded">
                  overlap: {data.chunk_overlap_used} chars
                </span>
              )}
            </div>
          )}

          {isLoading && (
            <div className="flex items-center gap-2 py-4 text-sm text-gray-500">
              <Loader2 className="w-4 h-4 animate-spin" />
              Loading chunks...
            </div>
          )}

          {error && (
            <div className="text-sm text-red-500 py-2">
              Failed to load chunks
            </div>
          )}

          {data && data.chunks.length > 0 && (
            <div className="max-h-96 overflow-y-auto space-y-2 pr-1">
              {data.chunks.map((chunk: DocumentChunk) => (
                <div
                  key={chunk.id}
                  className="bg-gray-50 border border-gray-200 rounded-lg p-3 text-sm"
                >
                  <div className="flex items-center justify-between mb-2">
                    <div className="flex items-center gap-2">
                      <Hash className="w-3.5 h-3.5 text-gray-400" />
                      <span className="font-medium text-gray-700">
                        Chunk {chunk.chunk_index + 1}
                      </span>
                      <span className="text-xs text-gray-400">
                        chars {chunk.start_char}–{chunk.end_char}
                      </span>
                    </div>
                    <span
                      className={`text-xs px-1.5 py-0.5 rounded ${
                        chunk.has_embedding
                          ? 'bg-green-100 text-green-700'
                          : 'bg-yellow-100 text-yellow-700'
                      }`}
                    >
                      {chunk.has_embedding ? 'embedded' : 'pending'}
                    </span>
                  </div>
                  <p className="text-gray-600 whitespace-pre-wrap break-words text-xs leading-relaxed">
                    {chunk.content.length > 500
                      ? chunk.content.slice(0, 500) + '...'
                      : chunk.content}
                  </p>
                </div>
              ))}
            </div>
          )}

          {data && data.chunks.length === 0 && (
            <p className="text-sm text-gray-400 py-2">No chunks found for this document.</p>
          )}
        </div>
      )}
    </div>
  );
}

/* ------------------------------------------------------------------ */
/*  Main page                                                          */
/* ------------------------------------------------------------------ */
export default function KnowledgeBasePage() {
  const [selectedCategory, setSelectedCategory] = useState('all');
  const [searchQuery, setSearchQuery] = useState('');
  const [isUploadModalOpen, setIsUploadModalOpen] = useState(false);
  const [isSettingsOpen, setIsSettingsOpen] = useState(false);
  const [showDeleteConfirm, setShowDeleteConfirm] = useState<string | null>(null);
  // Track recently-uploaded document IDs so we poll their status
  const [processingDocIds, setProcessingDocIds] = useState<string[]>([]);

  // Upload form state
  const [uploadFile, setUploadFile] = useState<File | null>(null);
  const [uploadTitle, setUploadTitle] = useState('');
  const [uploadCategory, setUploadCategory] = useState('general');
  const [uploadTags, setUploadTags] = useState('');
  const [uploadError, setUploadError] = useState<string | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  // Settings state (persisted in localStorage)
  const [settings, setSettings] = useState(() => {
    const saved = localStorage.getItem('kb-settings');
    return saved ? JSON.parse(saved) : {
      storageType: 'local',
      localPath: '/data/knowledge-base',
      cloudBucket: '',
      chunkSize: 500,
      chunkOverlap: 50,
      similarityThreshold: 0.7,
      topK: 5,
    };
  });

  // Load retrieval settings from platform settings on mount
  useEffect(() => {
    settingsService.getSettings('knowledge_base').then((data) => {
      const platformSettings: Record<string, string> = {};
      for (const s of data.settings || []) {
        platformSettings[s.key] = s.value;
      }
      if (platformSettings.similarity_threshold || platformSettings.top_k) {
        setSettings((prev: any) => ({
          ...prev,
          similarityThreshold: platformSettings.similarity_threshold ? parseFloat(platformSettings.similarity_threshold) : prev.similarityThreshold,
          topK: platformSettings.top_k ? parseInt(platformSettings.top_k) : prev.topK,
        }));
      }
    }).catch(() => { /* admin-service unavailable, use local defaults */ });
  }, []);

  const { data, isLoading, error, refetch } = useKnowledge({
    category: selectedCategory !== 'all' ? selectedCategory : undefined,
    search: searchQuery || undefined,
  });
  const uploadDocument = useUploadDocument();
  const deleteDocument = useDeleteDocument();

  const documents: KnowledgeDocument[] = data?.documents ?? [];
  const totalDocs = data?.total ?? 0;

  const totalSize = documents.reduce((sum, d) => sum + (d.file_size_bytes || 0), 0);

  // When processing docs finish, remove them from the polling list and refresh the main list
  useEffect(() => {
    if (processingDocIds.length === 0) return;
    // Check if any processing docs are now indexed/failed in the main list
    const stillProcessing = processingDocIds.filter((id) => {
      const doc = documents.find((d) => d.id === id);
      return !doc || doc.status === 'processing';
    });
    if (stillProcessing.length < processingDocIds.length) {
      setProcessingDocIds(stillProcessing);
      refetch();
    }
  }, [documents, processingDocIds, refetch]);

  // Poll the document list while we have processing docs
  useEffect(() => {
    if (processingDocIds.length === 0) return;
    const interval = setInterval(() => { refetch(); }, 3000);
    return () => clearInterval(interval);
  }, [processingDocIds.length, refetch]);

  const handleFileSelect = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) {
      setUploadFile(file);
      if (!uploadTitle) {
        setUploadTitle(file.name.replace(/\.[^/.]+$/, ''));
      }
    }
  };

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    const file = e.dataTransfer.files?.[0];
    if (file) {
      setUploadFile(file);
      if (!uploadTitle) {
        setUploadTitle(file.name.replace(/\.[^/.]+$/, ''));
      }
    }
  };

  const handleUpload = async () => {
    if (!uploadFile || !uploadTitle.trim()) return;
    setUploadError(null);

    try {
      const result = await uploadDocument.mutateAsync({
        file: uploadFile,
        title: uploadTitle.trim(),
        category: uploadCategory,
        tags: uploadTags || undefined,
        chunk_size: settings.chunkSize,
        chunk_overlap: settings.chunkOverlap,
      });
      // Track this doc for progress polling
      if (result?.id) {
        setProcessingDocIds((prev) => [...prev, result.id]);
      }
      // Reset form and close modal
      setUploadFile(null);
      setUploadTitle('');
      setUploadCategory('general');
      setUploadTags('');
      setIsUploadModalOpen(false);
    } catch (err: any) {
      setUploadError(err?.detail || err?.message || 'Failed to upload document');
    }
  };

  const handleDelete = async (docId: string) => {
    try {
      await deleteDocument.mutateAsync(docId);
      setShowDeleteConfirm(null);
    } catch {
      // Error handled by React Query
    }
  };

  const saveSettings = async () => {
    localStorage.setItem('kb-settings', JSON.stringify(settings));
    try {
      await settingsService.updateSettings('knowledge_base', {
        similarity_threshold: String(settings.similarityThreshold),
        top_k: String(settings.topK),
      });
    } catch (err) {
      console.error('Failed to save knowledge_base settings to platform:', err);
    }
    setIsSettingsOpen(false);
  };

  return (
    <div className="space-y-6">
      {/* Page header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Knowledge Base</h1>
          <p className="mt-1 text-sm text-gray-500">
            Manage documents that power AI responses
          </p>
        </div>
        <div className="flex gap-2">
          <button className="btn-secondary" onClick={() => setIsSettingsOpen(true)}>
            <Settings className="w-4 h-4 mr-2" />
            Settings
          </button>
          <button className="btn-primary" onClick={() => setIsUploadModalOpen(true)}>
            <Upload className="w-4 h-4 mr-2" />
            Upload Document
          </button>
        </div>
      </div>

      <div className="flex flex-col lg:flex-row gap-6">
        {/* Categories sidebar */}
        <div className="lg:w-64 flex-shrink-0">
          <div className="card">
            <h3 className="font-semibold text-gray-900 mb-3">Categories</h3>
            <nav className="space-y-1">
              <button
                onClick={() => setSelectedCategory('all')}
                className={`w-full flex items-center justify-between px-3 py-2 rounded-lg text-sm transition-colors ${
                  selectedCategory === 'all'
                    ? 'bg-primary-50 text-primary-700'
                    : 'text-gray-600 hover:bg-gray-100'
                }`}
              >
                <div className="flex items-center gap-2">
                  <FolderOpen className="w-4 h-4" />
                  <span>All Documents</span>
                </div>
                <span className="text-xs bg-gray-200 px-2 py-0.5 rounded-full">
                  {totalDocs}
                </span>
              </button>
              {CATEGORIES.map((category) => {
                const count = documents.filter((d) => d.category === category.id).length;
                return (
                  <button
                    key={category.id}
                    onClick={() => setSelectedCategory(category.id)}
                    className={`w-full flex items-center justify-between px-3 py-2 rounded-lg text-sm transition-colors ${
                      selectedCategory === category.id
                        ? 'bg-primary-50 text-primary-700'
                        : 'text-gray-600 hover:bg-gray-100'
                    }`}
                  >
                    <div className="flex items-center gap-2">
                      <FolderOpen className="w-4 h-4" />
                      <span>{category.name}</span>
                    </div>
                    <span className="text-xs bg-gray-200 px-2 py-0.5 rounded-full">
                      {count}
                    </span>
                  </button>
                );
              })}
            </nav>
          </div>

          {/* Storage info */}
          <div className="card mt-4">
            <h3 className="font-semibold text-gray-900 mb-3">Storage</h3>
            <div className="space-y-2">
              <div className="flex justify-between text-sm">
                <span className="text-gray-500">Used</span>
                <span className="font-medium">{formatFileSize(totalSize)}</span>
              </div>
              <div className="w-full bg-gray-200 rounded-full h-2">
                <div
                  className="bg-primary-600 h-2 rounded-full"
                  style={{ width: `${Math.min((totalSize / (1024 * 1024 * 1024)) * 100, 100)}%` }}
                />
              </div>
              <p className="text-xs text-gray-400">{totalDocs} documents indexed</p>
            </div>
          </div>

          {/* Current settings summary */}
          <div className="card mt-4">
            <h3 className="font-semibold text-gray-900 mb-3">Processing</h3>
            <div className="space-y-2 text-sm">
              <div className="flex justify-between">
                <span className="text-gray-500">Chunk Size</span>
                <span className="font-medium">{settings.chunkSize} chars</span>
              </div>
              <div className="flex justify-between">
                <span className="text-gray-500">Overlap</span>
                <span className="font-medium">{settings.chunkOverlap} chars</span>
              </div>
              <div className="flex justify-between">
                <span className="text-gray-500">Storage</span>
                <span className="font-medium capitalize">{settings.storageType}</span>
              </div>
            </div>
          </div>
        </div>

        {/* Documents list */}
        <div className="flex-1 space-y-4">
          {/* Search */}
          <div className="relative">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-gray-400" />
            <input
              type="text"
              placeholder="Search documents..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="input pl-10"
            />
          </div>

          {/* Processing banner */}
          {processingDocIds.length > 0 && (
            <div className="bg-blue-50 border border-blue-200 rounded-lg px-4 py-3 flex items-center gap-3">
              <Loader2 className="w-5 h-5 text-blue-600 animate-spin flex-shrink-0" />
              <div>
                <p className="text-sm font-medium text-blue-800">
                  Processing {processingDocIds.length} document{processingDocIds.length > 1 ? 's' : ''}...
                </p>
                <p className="text-xs text-blue-600">
                  Extracting text, chunking, and generating vector embeddings. This may take a minute.
                </p>
              </div>
            </div>
          )}

          {/* Loading state */}
          {isLoading && (
            <div className="flex items-center justify-center py-12">
              <Loader2 className="w-8 h-8 animate-spin text-primary-600" />
            </div>
          )}

          {/* Error state */}
          {error && !isLoading && (
            <div className="card text-center py-12">
              <AlertTriangle className="w-12 h-12 text-red-400 mx-auto mb-4" />
              <p className="text-gray-500">Failed to load documents. Please try again later.</p>
            </div>
          )}

          {/* Documents grid */}
          {!isLoading && !error && (
            <>
              <div className="grid gap-4">
                {documents.map((doc) => (
                  <div key={doc.id} className="card">
                    <div className="flex items-center gap-4">
                      <div className="w-12 h-12 bg-gray-100 rounded-lg flex items-center justify-center flex-shrink-0">
                        <FileText className="w-6 h-6 text-gray-400" />
                      </div>
                      <div className="flex-1 min-w-0">
                        <h3 className="font-medium text-gray-900 truncate">{doc.title}</h3>
                        <div className="flex items-center gap-4 mt-1 flex-wrap">
                          <span className="text-sm text-gray-500">{formatFileSize(doc.file_size_bytes)}</span>
                          <span className="text-sm text-gray-500">{doc.filename}</span>
                          <span className="text-sm text-gray-500">
                            {formatDate(doc.created_at)}
                          </span>
                          {doc.chunk_count > 0 && (
                            <span className="text-sm text-gray-500">{doc.chunk_count} chunks</span>
                          )}
                          {/* Use polling badge for processing docs, static badge for others */}
                          {processingDocIds.includes(doc.id) ? (
                            <ProcessingBadge docId={doc.id} />
                          ) : (
                            <span
                              className={`badge ${
                                doc.status === 'indexed' ? 'badge-success'
                                : doc.status === 'failed' ? 'badge-danger'
                                : 'badge-warning'
                              }`}
                            >
                              {doc.status === 'processing' ? (
                                <span className="flex items-center gap-1">
                                  <Loader2 className="w-3 h-3 animate-spin" />
                                  embedding...
                                </span>
                              ) : doc.status}
                            </span>
                          )}
                        </div>
                        {doc.error_message && (
                          <p className="text-xs text-red-500 mt-1">{doc.error_message}</p>
                        )}
                        {doc.tags && doc.tags.length > 0 && (
                          <div className="flex gap-1 mt-1">
                            {doc.tags.map((tag) => (
                              <span key={tag} className="text-xs bg-gray-100 text-gray-500 px-2 py-0.5 rounded">{tag}</span>
                            ))}
                          </div>
                        )}
                      </div>
                      <div className="flex items-center gap-1 flex-shrink-0">
                        <button
                          onClick={() => setShowDeleteConfirm(doc.id)}
                          className="p-2 rounded-lg hover:bg-red-50"
                          title="Delete"
                        >
                          <Trash2 className="w-4 h-4 text-red-400" />
                        </button>
                      </div>
                    </div>
                    {/* Collapsible chunks viewer — only show for indexed documents */}
                    {(doc.status === 'indexed' || doc.chunk_count > 0) && (
                      <ChunksViewer docId={doc.id} />
                    )}
                  </div>
                ))}
              </div>

              {documents.length === 0 && (
                <div className="card text-center py-12">
                  <FileText className="w-12 h-12 text-gray-300 mx-auto mb-4" />
                  <p className="text-gray-500">No documents found</p>
                  <button
                    className="btn-primary mt-4"
                    onClick={() => setIsUploadModalOpen(true)}
                  >
                    Upload your first document
                  </button>
                </div>
              )}
            </>
          )}
        </div>
      </div>

      {/* Upload modal */}
      {isUploadModalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black bg-opacity-50">
          <div className="card w-full max-w-lg">
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-lg font-semibold text-gray-900">Upload Document</h2>
              <button onClick={() => setIsUploadModalOpen(false)} className="p-1 rounded hover:bg-gray-100">
                <X className="w-5 h-5 text-gray-400" />
              </button>
            </div>

            {uploadError && (
              <div className="bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded-lg text-sm mb-4">
                {uploadError}
              </div>
            )}

            {/* File drop zone */}
            <div
              onDragOver={(e) => e.preventDefault()}
              onDrop={handleDrop}
              onClick={() => fileInputRef.current?.click()}
              className={`border-2 border-dashed rounded-lg p-6 text-center cursor-pointer transition-colors ${
                uploadFile ? 'border-green-300 bg-green-50' : 'border-gray-300 hover:border-primary-400'
              }`}
            >
              <input
                ref={fileInputRef}
                type="file"
                accept=".pdf,.docx,.doc,.txt,.md"
                onChange={handleFileSelect}
                className="hidden"
              />
              {uploadFile ? (
                <div className="flex items-center justify-center gap-2">
                  <CheckCircle className="w-5 h-5 text-green-500" />
                  <span className="text-sm font-medium text-green-700">{uploadFile.name}</span>
                  <span className="text-xs text-gray-500">({formatFileSize(uploadFile.size)})</span>
                </div>
              ) : (
                <>
                  <Upload className="w-10 h-10 text-gray-400 mx-auto mb-3" />
                  <p className="text-gray-500">
                    Drag and drop a file here, or click to browse
                  </p>
                  <p className="text-sm text-gray-400 mt-1">
                    Supports PDF, DOCX, TXT, MD (max 50 MB)
                  </p>
                </>
              )}
            </div>

            {/* Title */}
            <div className="mt-4">
              <label className="label">Document Title *</label>
              <input
                type="text"
                value={uploadTitle}
                onChange={(e) => setUploadTitle(e.target.value)}
                placeholder="Enter a descriptive title"
                className="input"
              />
            </div>

            {/* Category */}
            <div className="mt-4">
              <label className="label">Category</label>
              <select
                value={uploadCategory}
                onChange={(e) => setUploadCategory(e.target.value)}
                className="input"
              >
                {CATEGORIES.map((cat) => (
                  <option key={cat.id} value={cat.id}>{cat.name}</option>
                ))}
              </select>
            </div>

            {/* Tags */}
            <div className="mt-4">
              <label className="label">Tags (comma-separated)</label>
              <input
                type="text"
                value={uploadTags}
                onChange={(e) => setUploadTags(e.target.value)}
                placeholder="e.g., exercise, beginner, cardio"
                className="input"
              />
            </div>

            {/* Chunk settings info */}
            <div className="mt-4 bg-gray-50 border border-gray-200 rounded-lg p-3">
              <p className="text-xs text-gray-600">
                Chunk size: <strong>{settings.chunkSize}</strong> chars | Overlap: <strong>{settings.chunkOverlap}</strong> chars
                <span className="text-gray-400 ml-1">(change in Settings)</span>
              </p>
            </div>

            <div className="flex justify-end gap-3 mt-6">
              <button
                className="btn-secondary"
                onClick={() => {
                  setIsUploadModalOpen(false);
                  setUploadFile(null);
                  setUploadTitle('');
                  setUploadError(null);
                }}
              >
                Cancel
              </button>
              <button
                className="btn-primary"
                onClick={handleUpload}
                disabled={!uploadFile || !uploadTitle.trim() || uploadDocument.isPending}
              >
                {uploadDocument.isPending ? (
                  <span className="flex items-center gap-2">
                    <Loader2 className="animate-spin w-4 h-4" />
                    Uploading...
                  </span>
                ) : (
                  <>
                    <Upload className="w-4 h-4 mr-2" />
                    Upload & Process
                  </>
                )}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Settings modal */}
      {isSettingsOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black bg-opacity-50">
          <div className="card w-full max-w-lg">
            <div className="flex items-center justify-between mb-6">
              <h2 className="text-lg font-semibold text-gray-900">Knowledge Base Settings</h2>
              <button onClick={() => setIsSettingsOpen(false)} className="p-1 rounded hover:bg-gray-100">
                <X className="w-5 h-5 text-gray-400" />
              </button>
            </div>

            {/* Source folder */}
            <div className="space-y-4">
              <div>
                <label className="label">Storage Type</label>
                <div className="grid grid-cols-2 gap-3 mt-2">
                  <button
                    onClick={() => setSettings({ ...settings, storageType: 'local' })}
                    className={`p-3 rounded-lg border-2 text-left transition-colors flex items-center gap-2 ${
                      settings.storageType === 'local'
                        ? 'border-primary-600 bg-primary-50'
                        : 'border-gray-200 hover:border-gray-300'
                    }`}
                  >
                    <HardDrive className="w-5 h-5" />
                    <div>
                      <p className="font-medium text-sm">Local Storage</p>
                      <p className="text-xs text-gray-500">File system path</p>
                    </div>
                  </button>
                  <button
                    onClick={() => setSettings({ ...settings, storageType: 'cloud' })}
                    className={`p-3 rounded-lg border-2 text-left transition-colors flex items-center gap-2 ${
                      settings.storageType === 'cloud'
                        ? 'border-primary-600 bg-primary-50'
                        : 'border-gray-200 hover:border-gray-300'
                    }`}
                  >
                    <Cloud className="w-5 h-5" />
                    <div>
                      <p className="font-medium text-sm">Cloud Storage</p>
                      <p className="text-xs text-gray-500">GCS / S3 bucket</p>
                    </div>
                  </button>
                </div>
              </div>

              {settings.storageType === 'local' ? (
                <div>
                  <label className="label">Local Storage Path</label>
                  <input
                    type="text"
                    value={settings.localPath}
                    onChange={(e) => setSettings({ ...settings, localPath: e.target.value })}
                    placeholder="/data/knowledge-base"
                    className="input font-mono text-sm"
                  />
                  <p className="text-xs text-gray-500 mt-1">
                    Absolute path where uploaded documents will be stored.
                  </p>
                </div>
              ) : (
                <div>
                  <label className="label">Cloud Storage Bucket</label>
                  <input
                    type="text"
                    value={settings.cloudBucket}
                    onChange={(e) => setSettings({ ...settings, cloudBucket: e.target.value })}
                    placeholder="gs://my-bucket/knowledge-base"
                    className="input font-mono text-sm"
                  />
                  <p className="text-xs text-gray-500 mt-1">
                    GCS or S3 bucket URI for document storage.
                  </p>
                </div>
              )}

              <hr className="border-gray-200" />

              {/* Chunk settings */}
              <div>
                <h3 className="font-medium text-gray-900 mb-3">Text Chunking</h3>
                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <label className="label">Chunk Size (chars)</label>
                    <input
                      type="number"
                      value={settings.chunkSize}
                      onChange={(e) => setSettings({ ...settings, chunkSize: parseInt(e.target.value) || 500 })}
                      min={100}
                      max={2000}
                      className="input"
                    />
                    <p className="text-xs text-gray-500 mt-1">100-2000 characters</p>
                  </div>
                  <div>
                    <label className="label">Overlap Size (chars)</label>
                    <input
                      type="number"
                      value={settings.chunkOverlap}
                      onChange={(e) => setSettings({ ...settings, chunkOverlap: parseInt(e.target.value) || 50 })}
                      min={0}
                      max={200}
                      className="input"
                    />
                    <p className="text-xs text-gray-500 mt-1">0-200 characters</p>
                  </div>
                </div>
              </div>

              <div className="bg-blue-50 border border-blue-200 rounded-lg p-3">
                <p className="text-xs text-blue-700">
                  Documents are split into chunks for vector embedding. Smaller chunks give more precise search results;
                  larger chunks preserve more context. Overlap helps maintain context between adjacent chunks.
                  These settings apply to newly uploaded documents.
                </p>
              </div>

              <hr className="border-gray-200" />

              {/* Retrieval settings */}
              <div>
                <h3 className="font-medium text-gray-900 mb-3">Retrieval Settings</h3>
                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <label className="label">Similarity Threshold</label>
                    <input
                      type="number"
                      step="0.05"
                      value={settings.similarityThreshold}
                      onChange={(e) => setSettings({ ...settings, similarityThreshold: Math.min(1, Math.max(0, parseFloat(e.target.value) || 0.7)) })}
                      min={0}
                      max={1}
                      className="input"
                    />
                    <p className="text-xs text-gray-500 mt-1">0.0 - 1.0 (higher = stricter match)</p>
                  </div>
                  <div>
                    <label className="label">Results Per Query (top_k)</label>
                    <input
                      type="number"
                      value={settings.topK}
                      onChange={(e) => setSettings({ ...settings, topK: Math.min(50, Math.max(1, parseInt(e.target.value) || 5)) })}
                      min={1}
                      max={50}
                      className="input"
                    />
                    <p className="text-xs text-gray-500 mt-1">1 - 50 results</p>
                  </div>
                </div>
              </div>

              <div className="bg-blue-50 border border-blue-200 rounded-lg p-3">
                <p className="text-xs text-blue-700">
                  Similarity threshold controls how closely a document chunk must match a query to be included.
                  Lower values return more results but may include less relevant content. Top K controls
                  the maximum number of chunks retrieved per query. These settings are saved to platform
                  settings and take effect immediately.
                </p>
              </div>
            </div>

            <div className="flex justify-end gap-3 mt-6">
              <button className="btn-secondary" onClick={() => setIsSettingsOpen(false)}>
                Cancel
              </button>
              <button className="btn-primary" onClick={saveSettings}>
                <Settings className="w-4 h-4 mr-2" />
                Save Settings
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Delete confirmation modal */}
      {showDeleteConfirm && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black bg-opacity-50">
          <div className="bg-white rounded-xl shadow-xl max-w-md w-full mx-4 p-6">
            <h3 className="text-lg font-semibold text-gray-900">Delete Document</h3>
            <p className="mt-2 text-sm text-gray-500">
              Are you sure you want to delete this document? All associated chunks and embeddings will be removed.
            </p>
            <div className="mt-6 flex gap-3 justify-end">
              <button onClick={() => setShowDeleteConfirm(null)} className="btn-secondary">Cancel</button>
              <button
                onClick={() => handleDelete(showDeleteConfirm)}
                disabled={deleteDocument.isPending}
                className="btn-danger"
              >
                {deleteDocument.isPending ? 'Deleting...' : 'Delete Document'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
