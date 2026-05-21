// API 封装
const API_BASE = 'http://localhost:5000/api';

const api = {
    // 认证相关
    auth: {
        async getCourses(url) {
            const response = await axios.post(`${API_BASE}/auth/get-courses`, { url });
            return response.data;
        }
    },
    
    // 答题相关
    answer: {
        async start(data) {
            const response = await axios.post(`${API_BASE}/answer/start`, data);
            return response.data;
        },
        
        async pause(taskId) {
            const response = await axios.post(`${API_BASE}/answer/pause/${taskId}`);
            return response.data;
        },
        
        async resume(taskId) {
            const response = await axios.post(`${API_BASE}/answer/resume/${taskId}`);
            return response.data;
        },
        
        async stop(taskId) {
            const response = await axios.post(`${API_BASE}/answer/stop/${taskId}`);
            return response.data;
        }
    },
    
    // 任务相关
    tasks: {
        async getAll(status = null) {
            const url = status ? `${API_BASE}/tasks?status=${status}` : `${API_BASE}/tasks`;
            const response = await axios.get(url);
            return response.data;
        },
        
        async getById(taskId) {
            const response = await axios.get(`${API_BASE}/tasks/${taskId}`);
            return response.data;
        },
        
        async delete(taskId) {
            const response = await axios.delete(`${API_BASE}/tasks/${taskId}`);
            return response.data;
        },
        
        async getStats() {
            const response = await axios.get(`${API_BASE}/tasks/stats`);
            return response.data;
        },
        
        async createBatch(data) {
            const response = await axios.post(`${API_BASE}/tasks/batch`, data);
            return response.data;
        },
        
        async pauseAll() {
            const response = await axios.post(`${API_BASE}/tasks/pause-all`);
            return response.data;
        },
        
        async resumeAll() {
            const response = await axios.post(`${API_BASE}/tasks/resume-all`);
            return response.data;
        },
        
        async stopAll() {
            const response = await axios.post(`${API_BASE}/tasks/stop-all`);
            return response.data;
        }
    },
    
    // 日志相关
    logs: {
        async getByTaskId(taskId, limit = null) {
            const url = limit 
                ? `${API_BASE}/logs/${taskId}?limit=${limit}` 
                : `${API_BASE}/logs/${taskId}`;
            const response = await axios.get(url);
            return response.data;
        }
    },
    
    // 题库收集相关
    collect: {
        async start(data) {
            const response = await axios.post(`${API_BASE}/collect/start`, data);
            return response.data;
        },
        
        async pause(taskId) {
            const response = await axios.post(`${API_BASE}/collect/pause/${taskId}`);
            return response.data;
        },
        
        async resume(taskId) {
            const response = await axios.post(`${API_BASE}/collect/resume/${taskId}`);
            return response.data;
        },
        
        async stop(taskId) {
            const response = await axios.post(`${API_BASE}/collect/stop/${taskId}`);
            return response.data;
        },
        
        async getStatus(taskId) {
            const response = await axios.get(`${API_BASE}/collect/status/${taskId}`);
            return response.data;
        }
    }
};

// 导出API
if (typeof module !== 'undefined' && module.exports) {
    module.exports = api;
}
