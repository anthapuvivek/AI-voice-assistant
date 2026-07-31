// pages/knowledgebase.jsx
import React, { useEffect, useState } from 'react';
import { uploadService } from '../services/uploadservice';
import { 
  FileText, 
  UploadCloud, 
  Trash2, 
  Database, 
  RefreshCw, 
  Calendar, 
  Hash, 
  Loader2, 
  CheckCircle2, 
  AlertCircle 
} from 'lucide-react';
import toast from 'react-hot-toast';

export const KnowledgeBase = () => {
  const [documents, setDocuments] = useState([]);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [rebuilding, setRebuilding] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [dragActive, setDragActive] = useState(false);

  const fetchDocs = async () => {
    try {
      setLoading(true);
      const res = await uploadService.getDocuments();
      setDocuments(res);
    } catch (err) {
      toast.error(err.message || 'Failed to load documents.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchDocs();
  }, []);

  const handleDrag = (e) => {
    e.preventDefault();
    e.stopPropagation();
    if (e.type === "dragenter" || e.type === "dragover") {
      setDragActive(true);
    } else if (e.type === "dragleave") {
      setDragActive(false);
    }
  };

  const handleDrop = async (e) => {
    e.preventDefault();
    e.stopPropagation();
    setDragActive(false);

    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      await uploadFile(e.dataTransfer.files[0]);
    }
  };

  const handleFileInput = async (e) => {
    if (e.target.files && e.target.files[0]) {
      await uploadFile(e.target.files[0]);
    }
  };

  const uploadFile = async (file) => {
    if (!file.name.toLowerCase().endswith('.pdf')) {
      toast.error('Only PDF files are supported.');
      return;
    }

    setUploading(true);
    setUploadProgress(0);

    try {
      await uploadService.uploadDocument(file, (progress) => {
        setUploadProgress(progress);
      });
      toast.success(`'${file.name}' uploaded and indexing queued in background.`);
      fetchDocs();
    } catch (err) {
      toast.error(err.message || 'File upload failed.');
    } finally {
      setUploading(false);
      setUploadProgress(0);
    }
  };

  const handleDelete = async (docId, filename) => {
    if (!confirm(`Are you sure you want to delete '${filename}'? This will purge its chunks from the vector database.`)) return;

    try {
      await uploadService.deleteDocument(docId);
      toast.success(`Document deleted successfully.`);
      setDocuments(prev => prev.filter(d => d.id !== docId));
    } catch (err) {
      toast.error(err.message || 'Failed to delete document.');
    }
  };

  const handleRebuild = async () => {
    if (!confirm('Rebuilding will clear the vector index and re-index all uploaded PDFs from scratch. Proceed?')) return;

    setRebuilding(true);
    try {
      const res = await uploadService.rebuildKnowledgeBase();
      toast.success(res.message || 'Knowledge base rebuild triggered.');
      fetchDocs();
    } catch (err) {
      toast.error(err.message || 'Failed to rebuild database index.');
    } finally {
      setRebuilding(false);
    }
  };

  return (
    <div className="space-y-8 animate-fadeIn">
      {/* Upload Zone & Header controls */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 items-start">
        {/* Upload drop zone */}
        <div className="lg:col-span-2 glass rounded-xl p-6">
          <h4 className="text-sm font-semibold uppercase tracking-wider text-slate-400 flex items-center gap-2 mb-6">
            <UploadCloud size={16} /> Load Official Brochure / Prospectus
          </h4>
          
          <div 
            onDragEnter={handleDrag}
            onDragOver={handleDrag}
            onDragLeave={handleDrag}
            onDrop={handleDrop}
            className={`border-2 border-dashed rounded-xl p-10 flex flex-col items-center justify-center transition-all duration-300 relative ${dragActive ? 'border-violet-500 bg-violet-500/10' : 'border-slate-800 hover:border-slate-700 bg-slate-950/20'}`}
          >
            <input
              type="file"
              id="file-upload"
              accept=".pdf"
              onChange={handleFileInput}
              className="hidden"
              disabled={uploading}
            />
            
            <label htmlFor="file-upload" className="cursor-pointer flex flex-col items-center">
              <div className="p-4 bg-slate-800 rounded-full text-slate-400 mb-4 hover:bg-slate-700 transition">
                {uploading ? (
                  <Loader2 className="w-8 h-8 text-violet-500 animate-spin" />
                ) : (
                  <UploadCloud size={32} />
                )}
              </div>
              <p className="font-bold text-slate-200">
                {uploading ? 'Ingesting File...' : 'Drag & Drop PDF here, or click to browse'}
              </p>
              <p className="text-xs text-slate-500 mt-2">
                Only PDF files containing official academic data. Max size 20MB.
              </p>
            </label>

            {uploading && (
              <div className="w-full max-w-xs mt-6">
                <div className="flex justify-between text-xs text-slate-400 mb-1">
                  <span>Uploading to server</span>
                  <span>{uploadProgress}%</span>
                </div>
                <div className="w-full bg-slate-800 rounded-full h-1.5 overflow-hidden">
                  <div className="bg-violet-500 h-1.5 rounded-full transition-all duration-200" style={{ width: `${uploadProgress}%` }}></div>
                </div>
              </div>
            )}
          </div>
        </div>

        {/* Index Control Panel */}
        <div className="glass rounded-xl p-6 space-y-6">
          <h4 className="text-sm font-semibold uppercase tracking-wider text-slate-400 flex items-center gap-2">
            <Database size={16} /> Knowledge Indexing
          </h4>

          <div className="p-4 bg-violet-500/5 border border-violet-500/10 rounded-xl space-y-3">
            <p className="text-xs text-slate-400 leading-relaxed">
              Whenever you upload new documents, they are embedded and indexed. If you encounter retrieval anomalies, trigger a rebuild to resynchronize disk documents.
            </p>
          </div>

          <button
            onClick={handleRebuild}
            disabled={rebuilding || uploading || documents.length === 0}
            className="w-full py-3 bg-gradient-to-r from-violet-600 to-fuchsia-600 hover:from-violet-500 hover:to-fuchsia-500 disabled:opacity-50 text-white rounded-lg font-semibold text-sm tracking-wide transition duration-300 shadow-lg shadow-violet-950/40 flex items-center justify-center gap-2"
          >
            {rebuilding ? (
              <Loader2 className="w-4 h-4 animate-spin" />
            ) : (
              <RefreshCw size={16} />
            )}
            Rebuild Vector DB Index
          </button>
        </div>
      </div>

      {/* Uploaded Files Table */}
      <div className="glass rounded-xl p-6">
        <h4 className="text-sm font-semibold uppercase tracking-wider text-slate-400 flex items-center gap-2 mb-6">
          <FileText size={16} /> Official Repository Documents
        </h4>

        {loading ? (
          <div className="flex justify-center py-10">
            <Loader2 className="w-8 h-8 text-violet-500 animate-spin" />
          </div>
        ) : documents.length === 0 ? (
          <div className="text-center py-10 text-slate-500 text-sm">
            No official brochures uploaded yet. Use the area above to add PDFs.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm border-collapse">
              <thead>
                <tr className="border-b border-slate-800 text-slate-400 font-semibold">
                  <th className="py-3 px-4">Document Title</th>
                  <th className="py-3 px-4">Chunks Indexed</th>
                  <th className="py-3 px-4">Upload Timestamp</th>
                  <th className="py-3 px-4 text-center">Actions</th>
                </tr>
              </thead>
              <tbody>
                {documents.map((doc) => (
                  <tr key={doc.id} className="border-b border-slate-800/50 hover:bg-slate-800/20 transition group">
                    <td className="py-4 px-4 font-semibold text-slate-100 flex items-center gap-2">
                      <FileText size={16} className="text-violet-400" />
                      {doc.filename}
                    </td>
                    <td className="py-4 px-4 text-slate-300">
                      {doc.chunks_count > 0 ? (
                        <span className="flex items-center gap-1.5 text-emerald-400 font-semibold">
                          <CheckCircle2 size={14} /> {doc.chunks_count} Vector Chunks
                        </span>
                      ) : (
                        <span className="flex items-center gap-1.5 text-amber-400 font-semibold animate-pulse">
                          <Loader2 size={14} className="animate-spin" /> Ingesting...
                        </span>
                      )}
                    </td>
                    <td className="py-4 px-4 text-slate-400">
                      <span className="flex items-center gap-1.5">
                        <Calendar size={14} />
                        {new Date(doc.upload_date).toLocaleString()}
                      </span>
                    </td>
                    <td className="py-4 px-4 text-center">
                      <button
                        onClick={() => handleDelete(doc.id, doc.filename)}
                        className="p-2 text-slate-500 hover:text-rose-400 rounded-lg hover:bg-rose-500/10 transition"
                        title="Delete Document Chunks"
                      >
                        <Trash2 size={16} />
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
};
export default KnowledgeBase;
