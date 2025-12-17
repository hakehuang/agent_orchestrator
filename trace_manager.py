import uuid
import logging
import time
from typing import Dict, List, Any, Optional
import threading

logger = logging.getLogger(__name__)

class TraceManager:
    """
    生成和管理traceID，用于任务追踪
    """
    
    def __init__(self):
        """
        初始化追踪管理器
        """
        self.trace_history = {}
        self.lock = threading.Lock()
    
    def generate_trace_id(self) -> str:
        """
        生成唯一的traceID
        
        Returns:
            唯一的traceID
        """
        # 使用UUID生成唯一ID
        trace_id = str(uuid.uuid4())
        logger.debug(f"生成新的traceID: {trace_id}")
        
        # 初始化追踪历史
        with self.lock:
            self.trace_history[trace_id] = []
        
        return trace_id
    
    def get_trace_history(self, trace_id: str) -> List[Dict[str, Any]]:
        """
        获取特定traceID的执行历史
        
        Args:
            trace_id: 追踪ID
            
        Returns:
            执行历史记录
        """
        with self.lock:
            if trace_id in self.trace_history:
                return self.trace_history[trace_id].copy()
            else:
                # 尝试查找子traceID
                for key in self.trace_history.keys():
                    if key.startswith(trace_id + ":"):
                        return self.trace_history[key].copy()
                
                logger.warning(f"未找到traceID的历史记录: {trace_id}")
                return []
    
    def log_execution_step(self, trace_id: str, step_type: str, details: Dict[str, Any]):
        """
        记录执行步骤
        
        Args:
            trace_id: 追踪ID
            step_type: 步骤类型
            details: 步骤详情
        """
        # 创建日志条目
        log_entry = {
            "timestamp": time.time(),
            "step_type": step_type,
            "details": details
        }
        
        logger.debug(f"记录执行步骤: {trace_id} - {step_type}")
        
        # 添加到历史记录
        with self.lock:
            if trace_id not in self.trace_history:
                self.trace_history[trace_id] = []
            
            self.trace_history[trace_id].append(log_entry)
            
            # 清理旧记录（保留最近1000条）
            if len(self.trace_history[trace_id]) > 1000:
                self.trace_history[trace_id] = self.trace_history[trace_id][-1000:]
    
    def get_trace_summary(self, trace_id: str) -> Dict[str, Any]:
        """
        获取traceID的执行摘要
        
        Args:
            trace_id: 追踪ID
            
        Returns:
            执行摘要
        """
        history = self.get_trace_history(trace_id)
        
        if not history:
            return {
                "trace_id": trace_id,
                "status": "not_found",
                "message": "未找到执行历史"
            }
        
        # 提取关键信息
        start_time = history[0].get("timestamp") if history else None
        end_time = history[-1].get("timestamp") if history else None
        
        # 计算执行时间
        execution_time = end_time - start_time if start_time and end_time else None
        
        # 统计步骤类型
        step_counts = {}
        for entry in history:
            step_type = entry.get("step_type")
            step_counts[step_type] = step_counts.get(step_type, 0) + 1
        
        # 检查是否有错误
        has_errors = any(entry.get("step_type") == "EXECUTION_ERROR" or 
                        entry.get("step_type") == "AGENT_CALL_ERROR" 
                        for entry in history)
        
        # 构建摘要
        summary = {
            "trace_id": trace_id,
            "status": "error" if has_errors else "success",
            "start_time": start_time,
            "end_time": end_time,
            "execution_time": execution_time,
            "step_counts": step_counts,
            "total_steps": len(history)
        }
        
        return summary
    
    def search_traces(self, criteria: Dict[str, Any], limit: int = 100) -> List[Dict[str, Any]]:
        """
        根据条件搜索trace
        
        Args:
            criteria: 搜索条件
            limit: 返回结果数量限制
            
        Returns:
            匹配的trace摘要列表
        """
        results = []
        
        with self.lock:
            for trace_id in self.trace_history.keys():
                # 检查是否匹配条件
                if self._trace_matches_criteria(trace_id, criteria):
                    # 获取摘要
                    summary = self.get_trace_summary(trace_id)
                    results.append(summary)
        
        # 按时间排序
        results.sort(key=lambda x: x.get("start_time", 0), reverse=True)
        
        # 限制结果数量
        return results[:limit]
    
    def _trace_matches_criteria(self, trace_id: str, criteria: Dict[str, Any]) -> bool:
        """
        检查trace是否匹配搜索条件
        
        Args:
            trace_id: 追踪ID
            criteria: 搜索条件
            
        Returns:
            如果匹配则返回True
        """
        history = self.trace_history.get(trace_id, [])
        
        # 检查时间范围
        if "start_time_min" in criteria:
            start_time = history[0].get("timestamp") if history else None
            if start_time and start_time < criteria["start_time_min"]:
                return False
        
        if "start_time_max" in criteria:
            start_time = history[0].get("timestamp") if history else None
            if start_time and start_time > criteria["start_time_max"]:
                return False
        
        # 检查步骤类型
        if "step_type" in criteria:
            if not any(entry.get("step_type") == criteria["step_type"] for entry in history):
                return False
        
        # 检查错误状态
        if "has_errors" in criteria:
            has_errors = any(entry.get("step_type") == "EXECUTION_ERROR" or 
                            entry.get("step_type") == "AGENT_CALL_ERROR" 
                            for entry in history)
            if has_errors != criteria["has_errors"]:
                return False
        
        # 检查详情内容
        if "details_contains" in criteria:
            search_term = criteria["details_contains"].lower()
            if not any(search_term in str(entry.get("details", "")).lower() for entry in history):
                return False
        
        return True
    
    def cleanup_old_traces(self, max_age: int = 86400):
        """
        清理旧的trace记录
        
        Args:
            max_age: 最大保留时间（秒），默认1天
        """
        current_time = time.time()
        old_traces = []
        
        with self.lock:
            for trace_id, history in self.trace_history.items():
                if history:
                    oldest_entry = history[0]
                    entry_age = current_time - oldest_entry.get("timestamp", current_time)
                    
                    if entry_age > max_age:
                        old_traces.append(trace_id)
            
            # 删除旧记录
            for trace_id in old_traces:
                del self.trace_history[trace_id]
        
        logger.info(f"清理了 {len(old_traces)} 条旧的trace记录")