// 工具函数

const utils = {
    // 格式化时间
    formatTime(date) {
        if (!date) return '-';
        const d = new Date(date);
        return d.toLocaleString('zh-CN', {
            year: 'numeric',
            month: '2-digit',
            day: '2-digit',
            hour: '2-digit',
            minute: '2-digit',
            second: '2-digit'
        });
    },
    
    // 格式化持续时间
    formatDuration(seconds) {
        if (!seconds || seconds < 0) return '-';
        const hours = Math.floor(seconds / 3600);
        const minutes = Math.floor((seconds % 3600) / 60);
        const secs = seconds % 60;
        
        if (hours > 0) {
            return `${hours}小时${minutes}分钟`;
        } else if (minutes > 0) {
            return `${minutes}分钟${secs}秒`;
        } else {
            return `${secs}秒`;
        }
    },
    
    // 计算预计完成时间
    calculateEstimatedEnd(startTime, current, total) {
        if (!startTime || current <= 0 || total <= 0) return null;
        
        const start = new Date(startTime).getTime();
        const now = Date.now();
        const elapsed = now - start;
        const avgTimePerItem = elapsed / current;
        const remaining = total - current;
        const estimatedRemaining = avgTimePerItem * remaining;
        
        return new Date(now + estimatedRemaining);
    },
    
    // 获取状态文本
    getStatusText(status) {
        const statusMap = {
            'pending': '等待中',
            'running': '运行中',
            'paused': '已暂停',
            'completed': '已完成',
            'stopped': '已停止',
            'error': '出错'
        };
        return statusMap[status] || status;
    },
    
    // 获取状态类型（用于Element Plus的tag类型）
    getStatusType(status) {
        const typeMap = {
            'pending': 'info',
            'running': 'success',
            'paused': 'warning',
            'completed': '',
            'stopped': 'info',
            'error': 'danger'
        };
        return typeMap[status] || 'info';
    },
    
    // 生成唯一ID
    generateId() {
        return Date.now().toString(36) + Math.random().toString(36).substr(2);
    },
    
    // 防抖函数
    debounce(fn, delay) {
        let timer = null;
        return function (...args) {
            if (timer) clearTimeout(timer);
            timer = setTimeout(() => {
                fn.apply(this, args);
            }, delay);
        };
    },
    
    // 节流函数
    throttle(fn, interval) {
        let lastTime = 0;
        return function (...args) {
            const now = Date.now();
            if (now - lastTime >= interval) {
                lastTime = now;
                fn.apply(this, args);
            }
        };
    },
    
    // 深拷贝
    deepClone(obj) {
        return JSON.parse(JSON.stringify(obj));
    },
    
    // 本地存储
    storage: {
        set(key, value) {
            try {
                localStorage.setItem(key, JSON.stringify(value));
            } catch (e) {
                console.error('本地存储失败:', e);
            }
        },
        
        get(key, defaultValue = null) {
            try {
                const item = localStorage.getItem(key);
                return item ? JSON.parse(item) : defaultValue;
            } catch (e) {
                console.error('本地存储读取失败:', e);
                return defaultValue;
            }
        },
        
        remove(key) {
            try {
                localStorage.removeItem(key);
            } catch (e) {
                console.error('本地存储删除失败:', e);
            }
        }
    }
};

// 导出工具函数
if (typeof module !== 'undefined' && module.exports) {
    module.exports = utils;
}
