import logging
from typing import Dict, Any, Optional
import time

from agent_discoverer import AgentDiscoverer
from task_planner import TaskPlanner
from task_splitter import TaskSplitter
from execution_engine import ExecutionEngine
from trace_manager import TraceManager

logger = logging.getLogger(__name__)

class AgentCoordinator:
    """
    Agent协调器，用于管理和协调多个Agent的协作
    """
    
    def __init__(self, registry_url: str = None, context_threshold: int = 1000):
        """
        初始化Agent协调器
        
        Args:
            registry_url: Agent注册表URL
            context_threshold: 上下文大小阈值
        """
        # 初始化各个组件
        self.trace_manager = TraceManager()
        self.agent_discoverer = AgentDiscoverer()
        self.task_splitter = TaskSplitter(context_threshold)
        self.task_planner = TaskPlanner(self.agent_discoverer, context_threshold)
        self.execution_engine = ExecutionEngine(self.agent_discoverer, self.trace_manager)
        
        self.registry_url = registry_url
        
        # 如果提供了注册表URL，初始化时获取Agent列表
        if registry_url:
            self.initialize_agents()
    
    def initialize_agents(self):
        """
        初始化Agent列表
        """
        if self.registry_url:
            logger.info(f"从注册表初始化Agent: {self.registry_url}")
            self.agent_discoverer.discover_agents(self.registry_url)
    
    def process_task(self, task_description: str) -> Dict[str, Any]:
        """
        处理用户任务的主入口
        
        Args:
            task_description: 任务描述
            
        Returns:
            任务执行结果
        """
        # 生成traceID
        trace_id = self.trace_manager.generate_trace_id()
        
        # 记录任务开始
        self.trace_manager.log_execution_step(trace_id, "TASK_START", {
            "description": task_description
        })
        
        start_time = time.time()
        
        try:
            # 检查是否需要分解任务
            if self.task_splitter.should_split(task_description):
                logger.info(f"任务需要分解，trace_id: {trace_id}")
                self.trace_manager.log_execution_step(trace_id, "TASK_SPLIT_NEEDED", {
                    "reason": "上下文超过阈值"
                })
                
                # 分解任务
                subtasks = self.task_splitter.split_task(task_description)
                self.trace_manager.log_execution_step(trace_id, "TASK_SPLIT", {
                    "subtask_count": len(subtasks)
                })
                
                results = []
                
                # 处理每个子任务
                for i, subtask in enumerate(subtasks):
                    # 为子任务生成子traceID
                    subtrace_id = f"{trace_id}:subtask:{i}"
                    self.trace_manager.log_execution_step(trace_id, "SUBTASK_START", {
                        "subtask_id": i,
                        "subtrace_id": subtrace_id,
                        "description": subtask[:100] + "..." if len(subtask) > 100 else subtask
                    })
                    
                    # 为子任务生成计划
                    subplan = self.task_planner.generate_plan(subtask)
                    
                    # 执行子任务
                    subresult = self.execution_engine.execute_plan(subplan, subtrace_id)
                    results.append(subresult)
                    
                    self.trace_manager.log_execution_step(trace_id, "SUBTASK_COMPLETE", {
                        "subtask_id": i,
                        "subtrace_id": subtrace_id,
                        "status": subresult.get("status")
                    })
                
                # 聚合结果
                final_result = self.execution_engine.aggregate_results(results)
            else:
                # 不需要分解，直接生成计划并执行
                logger.info(f"任务不需要分解，直接执行，trace_id: {trace_id}")
                plan = self.task_planner.generate_plan(task_description)
                final_result = self.execution_engine.execute_plan(plan, trace_id)
            
            # 计算执行时间
            execution_time = time.time() - start_time
            
            # 记录任务完成
            self.trace_manager.log_execution_step(trace_id, "TASK_COMPLETE", {
                "result": final_result,
                "execution_time": execution_time
            })
            
            # 返回结果
            return {
                "trace_id": trace_id,
                "status": final_result.get("status", "success"),
                "execution_time": execution_time,
                "result": final_result
            }
            
        except Exception as e:
            logger.error(f"处理任务时发生错误: {str(e)}", exc_info=True)
            self.trace_manager.log_execution_step(trace_id, "TASK_ERROR", {
                "error": str(e)
            })
            
            return {
                "trace_id": trace_id,
                "status": "error",
                "message": f"处理任务时发生错误: {str(e)}"
            }
    
    def get_task_status(self, trace_id: str) -> Dict[str, Any]:
        """
        获取任务状态
        
        Args:
            trace_id: 任务的traceID
            
        Returns:
            任务状态信息
        """
        summary = self.trace_manager.get_trace_summary(trace_id)
        history = self.trace_manager.get_trace_history(trace_id)
        
        return {
            "trace_id": trace_id,
            "summary": summary,
            "history": history
        }
    
    def register_agent(self, agent_url: str) -> bool:
        """
        手动注册一个Agent
        
        Args:
            agent_url: Agent的URL
            
        Returns:
            如果注册成功则返回True
        """
        metadata = self.agent_discoverer.get_agent_metadata(agent_url)
        if metadata:
            logger.info(f"成功注册Agent: {metadata.get('name')}")
            return True
        else:
            logger.error(f"注册Agent失败: {agent_url}")
            return False
    
    def get_available_agents(self) -> Dict[str, Any]:
        """
        获取所有可用的Agent
        
        Returns:
            可用Agent列表
        """
        return self.agent_discoverer.agent_cache
    
    def update_agents(self):
        """
        更新Agent列表
        """
        if self.registry_url:
            self.agent_discoverer.discover_agents(self.registry_url)
        else:
            self.agent_discoverer.update_agent_cache()