import logging
from typing import Dict, Any, Optional
import time

from .agent_discoverer import AgentDiscoverer
from .task_planner import TaskPlanner
from .task_splitter import TaskSplitter
from .execution_engine import ExecutionEngine
from .trace_manager import TraceManager

logger = logging.getLogger(__name__)

class AgentCoordinator:
    """
    Agent Coordinator, used to manage and coordinate the collaboration of multiple Agents
    Agent协调器，用于管理和协调多个Agent的协作
    """
    
    def __init__(self, registry_url: str = None, context_threshold: int = 1000, config_file: str = None):
        """
        Initialize Agent Coordinator
        初始化Agent协调器
        
        Args:
            registry_url: Agent registry URL
            context_threshold: Context size threshold
            config_file: Path to JSON configuration file for pre-registering agents
        """
        # Initialize components
        # 初始化各个组件
        self.trace_manager = TraceManager()
        self.agent_discoverer = AgentDiscoverer()
        self.task_splitter = TaskSplitter(context_threshold)
        self.task_planner = TaskPlanner(self.agent_discoverer, context_threshold)
        self.execution_engine = ExecutionEngine(self.agent_discoverer, self.trace_manager)
        
        self.registry_url = registry_url
        
        # Register agents from config file if provided
        # 如果提供了配置文件，从配置文件注册Agent
        if config_file:
            self.register_agents_from_config(config_file)
        
        # If registry URL is provided, get Agent list during initialization
        # 如果提供了注册表URL，初始化时获取Agent列表
        if registry_url:
            self.initialize_agents()
    
    def initialize_agents(self):
        """
        Initialize Agent list
        初始化Agent列表
        """
        if self.registry_url:
            logger.info(f"Initialize Agents from registry: {self.registry_url}")
            logger.info(f"从注册表初始化Agent: {self.registry_url}")
            self.agent_discoverer.discover_agents(self.registry_url)
    
    def register_agents_from_config(self, config_file: str):
        """
        Register agents from JSON configuration file
        从JSON配置文件注册Agent
        
        Args:
            config_file: Path to JSON configuration file
        """
        import json
        import os
        
        if not os.path.exists(config_file):
            logger.error(f"Config file not found: {config_file}")
            logger.error(f"配置文件未找到: {config_file}")
            return
        
        try:
            with open(config_file, 'r', encoding='utf-8') as f:
                config = json.load(f)
            
            registered_agents = config.get('registered_agents', [])
            logger.info(f"Registering {len(registered_agents)} agents from config file: {config_file}")
            logger.info(f"从配置文件注册 {len(registered_agents)} 个Agent: {config_file}")
            
            for agent_info in registered_agents:
                agent_url = agent_info.get('url')
                if agent_url:
                    # Use get_agent_metadata to get detailed agent info including tools
                    # 使用get_agent_metadata获取详细的Agent信息，包括工具
                    agent_metadata = self.agent_discoverer.get_agent_metadata(agent_url)
                    if agent_metadata:
                        logger.info(f"Registered agent with tools: {agent_metadata.get('name')} ({agent_url})")
                        logger.info(f"已注册带有工具的Agent: {agent_metadata.get('name')} ({agent_url})")
                        # Add tool information to agent cache
                        # 添加工具信息到Agent缓存
                        if 'tools' in agent_metadata and agent_metadata['tools']:
                            logger.info(f"Agent {agent_metadata.get('name')} has {len(agent_metadata['tools'])} tools")
                            logger.info(f"Agent {agent_metadata.get('name')} 拥有 {len(agent_metadata['tools'])} 个工具")
                    else:
                        # Fallback to basic registration if metadata fetch fails
                        # 如果获取元数据失败，回退到基本注册
                        self.agent_discoverer.agent_cache[agent_url] = agent_info
                        logger.info(f"Registered agent with basic info: {agent_info.get('name')} ({agent_url})")
                        logger.info(f"已注册带有基本信息的Agent: {agent_info.get('name')} ({agent_url})")
        except json.JSONDecodeError as e:
            logger.error(f"Error parsing config file {config_file}: {str(e)}")
            logger.error(f"解析配置文件 {config_file} 时出错: {str(e)}")
        except Exception as e:
            logger.error(f"Error registering agents from config file {config_file}: {str(e)}")
            logger.error(f"从配置文件 {config_file} 注册Agent时出错: {str(e)}")
    
    def process_task(self, task_description: str) -> Dict[str, Any]:
        """
        Main entry for processing user tasks
        处理用户任务的主入口
        
        Args:
            task_description: Task description
            
        Returns:
            Task execution result
        """
        # Generate traceID
        # 生成traceID
        trace_id = self.trace_manager.generate_trace_id()
        
        # Log task start
        # 记录任务开始
        self.trace_manager.log_execution_step(trace_id, "TASK_START", {
            "description": task_description
        })
        
        start_time = time.time()
        
        try:
            # Check if task needs splitting
            # 检查是否需要分解任务
            if self.task_splitter.should_split(task_description):
                logger.info(f"Task needs splitting, trace_id: {trace_id}")
                logger.info(f"任务需要分解，trace_id: {trace_id}")
                self.trace_manager.log_execution_step(trace_id, "TASK_SPLIT_NEEDED", {
                    "reason": "Context exceeds threshold (上下文超过阈值)"
                })
                
                # Split task
                # 分解任务
                subtasks = self.task_splitter.split_task(task_description)
                self.trace_manager.log_execution_step(trace_id, "TASK_SPLIT", {
                    "subtask_count": len(subtasks)
                })
                
                results = []
                
                # Process each subtask
                # 处理每个子任务
                for i, subtask in enumerate(subtasks):
                    # Generate subtraceID for subtask
                    # 为子任务生成子traceID
                    subtrace_id = f"{trace_id}:subtask:{i}"
                    self.trace_manager.log_execution_step(trace_id, "SUBTASK_START", {
                        "subtask_id": i,
                        "subtrace_id": subtrace_id,
                        "description": subtask[:100] + "..." if len(subtask) > 100 else subtask
                    })
                    
                    # Generate plan for subtask
                    # 为子任务生成计划
                    subplan = self.task_planner.generate_plan(subtask)
                    
                    # Execute subtask
                    # 执行子任务
                    subresult = self.execution_engine.execute_plan(subplan, subtrace_id)
                    results.append(subresult)
                    
                    self.trace_manager.log_execution_step(trace_id, "SUBTASK_COMPLETE", {
                        "subtask_id": i,
                        "subtrace_id": subtrace_id,
                        "status": subresult.get("status")
                    })
                
                # Aggregate results
                # 聚合结果
                final_result = self.execution_engine.aggregate_results(results)
            else:
                # No need to split, directly generate plan and execute
                # 不需要分解，直接生成计划并执行
                logger.info(f"Task does not need splitting, execute directly, trace_id: {trace_id}")
                logger.info(f"任务不需要分解，直接执行，trace_id: {trace_id}")
                plan = self.task_planner.generate_plan(task_description)
                final_result = self.execution_engine.execute_plan(plan, trace_id)
            
            # Calculate execution time
            # 计算执行时间
            execution_time = time.time() - start_time
            
            # Log task completion
            # 记录任务完成
            self.trace_manager.log_execution_step(trace_id, "TASK_COMPLETE", {
                "result": final_result,
                "execution_time": execution_time
            })
            
            # Return result
            # 返回结果
            return {
                "trace_id": trace_id,
                "status": final_result.get("status", "success"),
                "execution_time": execution_time,
                "result": final_result
            }
            
        except Exception as e:
            logger.error(f"Error processing task: {str(e)}", exc_info=True)
            logger.error(f"处理任务时发生错误: {str(e)}", exc_info=True)
            self.trace_manager.log_execution_step(trace_id, "TASK_ERROR", {
                "error": str(e)
            })
            
            return {
                "trace_id": trace_id,
                "status": "error",
                "message": f"Error processing task: {str(e)} (处理任务时发生错误: {str(e)})"
            }
    
    def get_task_status(self, trace_id: str) -> Dict[str, Any]:
        """
        Get task status
        获取任务状态
        
        Args:
            trace_id: Task traceID
            
        Returns:
            Task status information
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
        Manually register an Agent
        手动注册一个Agent
        
        Args:
            agent_url: Agent URL
            
        Returns:
            True if registration is successful
        """
        metadata = self.agent_discoverer.get_agent_metadata(agent_url)
        if metadata:
            logger.info(f"Successfully registered Agent: {metadata.get('name')}")
            logger.info(f"成功注册Agent: {metadata.get('name')}")
            return True
        else:
            logger.error(f"Failed to register Agent: {agent_url}")
            logger.error(f"注册Agent失败: {agent_url}")
            return False
    
    def get_available_agents(self) -> Dict[str, Any]:
        """
        Get all available Agents
        获取所有可用的Agent
        
        Returns:
            List of available Agents
        """
        return self.agent_discoverer.agent_cache
    
    def update_agents(self):
        """
        Update Agent list
        更新Agent列表
        """
        if self.registry_url:
            self.agent_discoverer.discover_agents(self.registry_url)
        else:
            self.agent_discoverer.update_agent_cache()