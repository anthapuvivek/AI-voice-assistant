// services/uploadservice.js
import { request } from './api';

export const uploadService = {
  getDocuments: async () => {
    return request('/upload/');
  },

  uploadDocument: async (file, onProgress) => {
    const formData = new FormData();
    formData.append('file', file);

    const BASE_URL = 'http://localhost:8000';
    const token = localStorage.getItem('admin_token');
    
    // We implement progress monitoring via XMLHttpRequest because fetch doesn't natively support upload progress.
    return new Promise((resolve, reject) => {
      const xhr = new XMLHttpRequest();
      xhr.open('POST', `${BASE_URL}/upload/`);
      
      if (token) {
        xhr.setRequestHeader('Authorization', `Bearer ${token}`);
      }

      xhr.upload.onprogress = (event) => {
        if (event.lengthComputable && onProgress) {
          const percent = Math.round((event.loaded / event.total) * 100);
          onProgress(percent);
        }
      };

      xhr.onload = () => {
        if (xhr.status >= 200 && xhr.status < 300) {
          try {
            resolve(JSON.parse(xhr.responseText));
          } catch {
            resolve({ message: 'Success but failed to parse response' });
          }
        } else {
          let errorMsg = 'Upload failed';
          try {
            const err = JSON.parse(xhr.responseText);
            errorMsg = err.detail || errorMsg;
          } catch {
            errorMsg = xhr.responseText || errorMsg;
          }
          reject(new Error(errorMsg));
        }
      };

      xhr.onerror = () => {
        reject(new Error('Network error during file upload'));
      };

      xhr.send(formData);
    });
  },

  deleteDocument: async (docId) => {
    return request(`/upload/${docId}`, {
      method: 'DELETE',
    });
  },

  rebuildKnowledgeBase: async () => {
    return request('/upload/rebuild', {
      method: 'POST',
    });
  },
};
export default uploadService;
