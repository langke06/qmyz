// WebSocket 封装
const socket = io('http://localhost:5000');

// 连接事件
socket.on('connect', () => {
    console.log('WebSocket 已连接');
});

socket.on('disconnect', () => {
    console.log('WebSocket 已断开');
});

socket.on('connect_error', (error) => {
    console.error('WebSocket 连接错误:', error);
});

// 任务相关事件
socket.on('task_created', (data) => {
    console.log('任务已创建:', data);
    // 触发自定义事件
    window.dispatchEvent(new CustomEvent('task-created', { detail: data }));
});

socket.on('task_error', (data) => {
    console.error('任务错误:', data);
    window.dispatchEvent(new CustomEvent('task-error', { detail: data }));
});

socket.on('answer_progress', (data) => {
    console.log('答题进度:', data);
    window.dispatchEvent(new CustomEvent('answer-progress', { detail: data }));
});

// 导出socket实例
if (typeof module !== 'undefined' && module.exports) {
    module.exports = socket;
}
