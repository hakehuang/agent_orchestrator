import requests
import logging
import json
import time
from typing import Dict, List, Any, Optional
from concurrent.futures import ThreadPoolExecutor, as_completed

logger = logging.getLogger(__name__)

class ExecutionEngine:
    """
    Responsible for executing plans, calling corresponding Agents, and processing results
    负责执行计划，调用相应的Agent，并处理结果
    """
    
    def __init__(self, agent_discoverer, trace_manager, max_workers: int = 5):
        """
        Initialize Execution Engine
        初始化执行引擎
        
        Args:
            agent_discoverer: Agent Discoverer instance
            agent_discoverer: Agent发现器实例
            trace_manager: Trace Manager instance
            trace_manager: 追踪管理器实例
            max_workers: Maximum number of worker threads
            max_workers: 最大工作线程数
        """
        self.agent_discoverer = agent_discoverer
        self.trace_manager = trace_manager
        self.max_workers = max_workers
    
    def execute_plan(self, plan: Dict[str, Any], trace_id: str) -> Dict[str, Any]:
        """
        Execute plan, call corresponding Agents
        执行计划，调用相应的Agent
        
        Args:
            plan: Execution plan
            plan: 执行计划
            trace_id: Trace ID
            trace_id: 追踪ID
            
        Returns:
            Execution result
            执行结果
        """
        logger.info(f"Execute plan, trace_id: {trace_id}")
        logger.info(f"执行计划，trace_id: {trace_id}")
        
        # Check plan type
        # 检查计划类型
        plan_type = plan.get('type')
        
        if plan_type == 'error':
            # If plan type is error, directly return error message
            # 如果计划类型是错误，直接返回错误信息
            logger.error(f"Plan execution failed: {plan.get('message')}")
            logger.error(f"计划执行失败: {plan.get('message')}")
            self.trace_manager.log_execution_step(trace_id, "EXECUTION_ERROR", {
                "error": plan.get('message')
            })
            return {
                "status": "error",
                "message": plan.get('message')
            }
        
        elif plan_type == 'single':
            # Single-step plan
            # 单步计划
            steps = plan.get('steps', [])
            if not steps:
                logger.error("Plan has no execution steps")
                logger.error("计划没有执行步骤")
                self.trace_manager.log_execution_step(trace_id, "EXECUTION_ERROR", {
                    "error": "Plan has no execution steps (计划没有执行步骤)"
                })
                return {
                    "status": "error",
                    "message": "Plan has no execution steps (计划没有执行步骤)"
                }
            
            # Execute the first step (currently only supports single-step execution)
            # 执行第一步（目前只支持单步执行）
            step = steps[0]
            result = self._execute_step(step, trace_id)
            return result
        
        elif plan_type == 'composite':
            # Composite plan (multi-step)
            # 复合计划（多步骤）
            steps = plan.get('steps', [])
            results = []
            
            # Execute all steps
            # 执行所有步骤
            for i, step in enumerate(steps):
                step_trace_id = f"{trace_id}:step:{i}"
                self.trace_manager.log_execution_step(trace_id, "STEP_START", {
                    "step_index": i,
                    "step_trace_id": step_trace_id,
                    "step": step
                })
                
                result = self._execute_step(step, step_trace_id)
                results.append(result)
                
                self.trace_manager.log_execution_step(trace_id, "STEP_COMPLETE", {
                    "step_index": i,
                    "step_trace_id": step_trace_id,
                    "result": result
                })
            
            # Aggregate results
            # 聚合结果
            return self.aggregate_results(results)
        
        else:
            logger.error(f"Unknown plan type: {plan_type}")
            logger.error(f"未知的计划类型: {plan_type}")
            self.trace_manager.log_execution_step(trace_id, "EXECUTION_ERROR", {
                "error": f"Unknown plan type: {plan_type} (未知的计划类型: {plan_type})"
            })
            return {
                "status": "error",
                "message": f"Unknown plan type: {plan_type} (未知的计划类型: {plan_type})"
            }
    
    def _execute_step(self, step: Dict[str, Any], trace_id: str) -> Dict[str, Any]:
        """
        Execute a single step
        执行单个步骤
        
        Args:
            step: Execution step
            step: 执行步骤
            trace_id: Trace ID
            trace_id: 追踪ID
            
        Returns:
            Execution result
            执行结果
        """
        agent_name = step.get('agent')
        agent_url = step.get('agent_url')
        endpoint = step.get('endpoint')
        method = step.get('method', 'POST')
        params = step.get('params', {})
        
        logger.info(f"Execute step: {agent_name}, endpoint: {endpoint}, method: {method}")
        logger.info(f"执行步骤: {agent_name}, 端点: {endpoint}, 方法: {method}")
        
        # Log step start
        # 记录步骤开始
        self.trace_manager.log_execution_step(trace_id, "AGENT_CALL_START", {
            "agent": agent_name,
            "agent_url": agent_url,
            "endpoint": endpoint,
            "method": method
        })
        
        try:
            # Build complete URL
            # 构建完整的URL
            full_url = f"{agent_url.rstrip('/')}{endpoint}"
            
            # Add trace_id to request headers
            # 添加trace_id到请求头
            headers = {
                'Content-Type': 'application/json',
                'X-Trace-ID': trace_id
            }
            
            # Execute request
            # 执行请求
            start_time = time.time()
            
            if method.upper() == 'POST':
                response = requests.post(full_url, json=params, headers=headers, timeout=30)
            elif method.upper() == 'GET':
                response = requests.get(full_url, params=params, headers=headers, timeout=30)
            else:
                raise ValueError(f"Unsupported HTTP method: {method} (不支持的HTTP方法: {method})")
            
            # Calculate execution time
            # 计算执行时间
            execution_time = time.time() - start_time
            
            # Check response status
            # 检查响应状态
            response.raise_for_status()
            
            # Parse response
            # 解析响应
            result = response.json()
            
            # Log step completion
            # 记录步骤完成
            self.trace_manager.log_execution_step(trace_id, "AGENT_CALL_COMPLETE", {
                "agent": agent_name,
                "agent_url": agent_url,
                "endpoint": endpoint,
                "method": method,
                "execution_time": execution_time,
                "status_code": response.status_code
            })
            
            return {
                "status": "success",
                "agent": agent_name,
                "execution_time": execution_time,
                "result": result
            }
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Agent call failed: {str(e)}")
            logger.error(f"Agent调用失败: {str(e)}")
            self.trace_manager.log_execution_step(trace_id, "AGENT_CALL_ERROR", {
                "agent": agent_name,
                "agent_url": agent_url,
                "endpoint": endpoint,
                "method": method,
                "error": str(e)
            })
            return {
                "status": "error",
                "agent": agent_name,
                "message": f"Agent call failed: {str(e)} (Agent调用失败: {str(e)})"
            }
        
        except Exception as e:
            logger.error(f"Error executing step: {str(e)}")
            logger.error(f"执行步骤时发生错误: {str(e)}")
            self.trace_manager.log_execution_step(trace_id, "AGENT_CALL_ERROR", {
                "agent": agent_name,
                "agent_url": agent_url,
                "endpoint": endpoint,
                "method": method,
                "error": str(e)
            })
            return {
                "status": "error",
                "agent": agent_name,
                "message": f"Error executing step: {str(e)} (执行步骤时发生错误: {str(e)})"
            }
    
    def call_agent(self, agent_url: str, endpoint: str, params: Dict[str, Any], trace_id: str) -> Dict[str, Any]:
        """
        Call a single Agent's API
        调用单个Agent的API
        
        Args:
            agent_url: Agent's base URL
            agent_url: Agent的基础URL
            endpoint: API endpoint
            endpoint: API端点
            params: Request parameters
            params: 请求参数
            trace_id: Trace ID
            trace_id: 追踪ID
            
        Returns:
            Call result
            调用结果
        """
        # Get Agent metadata
        # 获取Agent元数据
        agent_metadata = self.agent_discoverer.get_agent_metadata(agent_url)
        
        if not agent_metadata:
            logger.error(f"Failed to get Agent metadata: {agent_url}")
            logger.error(f"无法获取Agent元数据: {agent_url}")
            return {
                "status": "error",
                "message": f"Failed to get Agent metadata: {agent_url} (无法获取Agent元数据: {agent_url})"
            }
        
        # Build execution step
        # 构建执行步骤
        step = {
            "agent": agent_metadata.get('name'),
            "agent_url": agent_url,
            "endpoint": endpoint,
            "method": "POST",
            "params": params
        }
        
        # Execute step
        # 执行步骤
        return self._execute_step(step, trace_id)
    
    def aggregate_results(self, results: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Aggregate results from multiple subtasks
        聚合多个子任务的结果
        
        Args:
            results: List of subtask results
            results: 子任务结果列表
            
        Returns:
            Aggregated result
            聚合后的结果
        """
        # Check if there are errors
        # 检查是否有错误
        errors = [r for r in results if r.get('status') == 'error']
        if errors:
            return {
                "status": "partial_error",
                "message": f"Some tasks failed: {len(errors)}/{len(results)} (部分任务执行失败: {len(errors)}/{len(results)})",
                "errors": errors,
                "results": results
            }
        
        # Aggregate successful results
        # 聚合成功的结果
        aggregated_result = {
            "status": "success",
            "total_tasks": len(results),
            "results": results
        }
        
        # Try to extract key information
        # 尝试提取关键信息
        try:
            # Simple implementation: if all results have the same structure, try to merge
            # 简单实现：如果所有结果都有相同的结构，尝试合并
            if results and all('result' in r for r in results):
                first_result = results[0]['result']
                
                # If result is a dictionary, try to merge values of the same keys
                # 如果结果是字典，尝试合并相同键的值
                if isinstance(first_result, dict):
                    merged = {}
                    for key in first_result.keys():
                        # Check if all results have this key
                        # 检查所有结果是否都有这个键
                        if all(key in r['result'] for r in results):
                            # Collect all values
                            # 收集所有值
                            values = [r['result'][key] for r in results]
                            # If all values are strings, merge them
                            # 如果所有值都是字符串，合并它们
                            if all(isinstance(v, str) for v in values):
                                merged[key] = "\n".join(values)
                            # If all values are lists, merge them
                            # 如果所有值都是列表，合并它们
                            elif all(isinstance(v, list) for v in values):
                                merged[key] = [item for sublist in values for item in sublist]
                            # Otherwise use the first value
                            # 否则使用第一个值
                            else:
                                merged[key] = values[0]
                    
                    aggregated_result['merged_result'] = merged
            
            # If results are strings, directly merge
            # 如果结果是字符串，直接合并
            elif results and all(isinstance(r.get('result'), str) for r in results):
                aggregated_result['merged_result'] = "\n".join([r['result'] for r in results])
                
        except Exception as e:
            logger.warning(f"Error aggregating results: {str(e)}")
            logger.warning(f"聚合结果时发生错误: {str(e)}")
            # Continue execution, does not affect overall result
            # 继续执行，不影响整体结果
        
        return aggregated_result
    
    def execute_parallel_tasks(self, tasks: List[Dict[str, Any]], trace_id: str) -> List[Dict[str, Any]]:
        """
        Execute multiple tasks in parallel
        并行执行多个任务
        
        Args:
            tasks: Task list, each task contains agent_url, endpoint, params, etc.
            tasks: 任务列表，每个任务包含agent_url、endpoint、params等信息
            trace_id: Trace ID
            trace_id: 追踪ID
            
        Returns:
            Task result list
            任务结果列表
        """
        results = []
        
        # Use thread pool to execute tasks in parallel
        # 使用线程池并行执行任务
        with ThreadPoolExecutor(max_workers=min(self.max_workers, len(tasks))) as executor:
            # Submit all tasks
            # 提交所有任务
            future_to_task = {}
            for i, task in enumerate(tasks):
                task_trace_id = f"{trace_id}:task:{i}"
                future = executor.submit(
                    self.call_agent,
                    task.get('agent_url'),
                    task.get('endpoint'),
                    task.get('params', {}),
                    task_trace_id
                )
                future_to_task[future] = (i, task, task_trace_id)
            
            # Collect results
            # 收集结果
            for future in as_completed(future_to_task):
                i, task, task_trace_id = future_to_task[future]
                try:
                    result = future.result()
                    results.append({
                        "task_index": i,
                        "trace_id": task_trace_id,
                        "result": result
                    })
                except Exception as e:
                    logger.error(f"Error executing task {i}: {str(e)}")
                    logger.error(f"执行任务 {i} 时发生错误: {str(e)}")
                    results.append({
                        "task_index": i,
                        "trace_id": task_trace_id,
                        "result": {
                            "status": "error",
                            "message": str(e)
                        }
                    })
        
        # Sort by task index
        # 按任务索引排序
        results.sort(key=lambda x: x.get('task_index', 0))
        
        return results