import logging
from typing import Dict, List, Optional, Any
import re
import json

logger = logging.getLogger(__name__)

class TaskPlanner:
    """
    Generates execution plans based on user needs and available Agents
    根据用户需求和可用Agent生成执行计划
    """
    
    def __init__(self, agent_discoverer, context_threshold: int = 1000):
        """
        Initialize Task Planner
        初始化任务规划器
        
        Args:
            agent_discoverer: Agent Discoverer instance
            agent_discoverer: Agent发现器实例
            context_threshold: Context size threshold
            context_threshold: 上下文大小阈值
        """
        self.agent_discoverer = agent_discoverer
        self.context_threshold = context_threshold
    
    def generate_plan(self, task_description: str) -> Dict[str, Any]:
        """
        Analyze task description, select suitable Agent, and generate execution plan
        分析任务描述，选择合适的Agent，生成执行计划
        
        Args:
            task_description: Task description
            task_description: 任务描述
            
        Returns:
            Execution plan
            执行计划
        """
        logger.info(f"Generate plan for task: {task_description[:100]}...")
        logger.info(f"为任务生成计划: {task_description[:100]}...")
        
        # Estimate context size
        # 估算上下文大小
        context_size = self.estimate_context_size(task_description)
        logger.debug(f"Estimated context size: {context_size}")
        logger.debug(f"估算的上下文大小: {context_size}")
        
        # Analyze task type
        # 分析任务类型
        task_type = self._analyze_task_type(task_description)
        logger.debug(f"Identified task type: {task_type}")
        logger.debug(f"识别的任务类型: {task_type}")
        
        # Find suitable Agents
        # 查找适合的Agent
        suitable_agents = self._find_suitable_agents(task_type, task_description)
        
        if not suitable_agents:
            logger.warning(f"No suitable Agent found for task: {task_description}")
            logger.warning(f"未找到适合任务的Agent: {task_description}")
            return {
                "type": "error",
                "message": "No suitable Agent found for this task (未找到适合执行此任务的Agent)",
                "task_description": task_description
            }
        
        # Select best Agent
        # 选择最佳Agent
        best_agent = self._select_best_agent(suitable_agents, task_description)
        
        # Build execution plan
        # 构建执行计划
        plan = {
            "type": "single",
            "task_description": task_description,
            "context_size": context_size,
            "agent": best_agent,
            "steps": self._build_execution_steps(best_agent, task_description)
        }
        
        logger.info(f"Plan generated successfully, using Agent: {best_agent.get('name')}")
        logger.info(f"生成计划成功，使用Agent: {best_agent.get('name')}")
        return plan
    
    def estimate_context_size(self, task_description: str) -> int:
        """
        Estimate the context size of task description
        估算任务描述的上下文大小
        
        Args:
            task_description: Task description
            task_description: 任务描述
            
        Returns:
            Estimated context size
            估算的上下文大小
        """
        # Simple implementation: use character count as an approximation of context size
        # 简单实现：使用字符数作为上下文大小的近似
        # More complex implementation could use token counting or semantic analysis
        # 更复杂的实现可以使用token计数或语义分析
        return len(task_description)
    
    def _analyze_task_type(self, task_description: str) -> str:
        """
        Analyze task type
        分析任务类型
        
        Args:
            task_description: Task description
            task_description: 任务描述
            
        Returns:
            Task type
            任务类型
        """
        # Simple implementation: based on keyword matching
        # 简单实现：基于关键词匹配
        task_type_keywords = {
            "text_analysis": ["分析", "提取", "总结", "关键词", "情感", "文本", "analyze", "extract", "summarize", "keyword", "sentiment", "text"],
            "image_processing": ["图片", "图像", "照片", "识别", "OCR", "视觉", "image", "picture", "photo", "recognize", "ocr", "vision"],
            "data_analysis": ["数据", "统计", "图表", "趋势", "预测", "分析", "data", "statistic", "chart", "trend", "predict", "analyze"],
            "translation": ["翻译", "转换", "语言", "英文", "中文", "日文", "translate", "convert", "language", "english", "chinese", "japanese"],
            "code_generation": ["代码", "编程", "开发", "实现", "函数", "类", "code", "program", "develop", "implement", "function", "class"],
            "research": ["研究", "调查", "查找", "资料", "信息", "文献", "research", "investigate", "search", "information", "data", "literature"],
            "planning": ["计划", "安排", "日程", "组织", "管理", "任务", "plan", "schedule", "organize", "manage", "task", "arrange"]
        }
        
        # Calculate matching score for each task type
        # 计算每种任务类型的匹配分数
        scores = {}
        for task_type, keywords in task_type_keywords.items():
            score = sum(1 for keyword in keywords if keyword.lower() in task_description.lower())
            scores[task_type] = score
        
        # Return task type with highest score
        # 返回得分最高的任务类型
        if scores:
            return max(scores, key=scores.get)
        else:
            return "general"
    
    def _find_suitable_agents(self, task_type: str, task_description: str) -> List[Dict]:
        """
        Find suitable Agents
        查找适合的Agent
        
        Args:
            task_type: Task type
            task_type: 任务类型
            task_description: Task description
            task_description: 任务描述
            
        Returns:
            List of suitable Agents
            适合的Agent列表
        """
        suitable_agents = []
        
        # Find from Agent cache
        # 从Agent缓存中查找
        for agent_url, agent_metadata in self.agent_discoverer.agent_cache.items():
            # Check if Agent can handle this task type
            # 检查Agent是否能处理该任务类型
            if self._agent_can_handle_task(agent_metadata, task_type, task_description):
                suitable_agents.append(agent_metadata)
        
        return suitable_agents
    
    def _agent_can_handle_task(self, agent_metadata: Dict, task_type: str, task_description: str) -> bool:
        """
        Check if Agent can handle a specific task
        检查Agent是否能处理特定任务
        
        Args:
            agent_metadata: Agent metadata
            agent_metadata: Agent元数据
            task_type: Task type
            task_type: 任务类型
            task_description: Task description
            task_description: 任务描述
            
        Returns:
            True if Agent can handle the task
            如果Agent能处理任务则返回True
        """
        # Map task type to Chinese and English keywords for matching descriptions
        # 将任务类型映射到中英文关键词，以便匹配描述
        task_type_keywords = {
            "text_analysis": ["分析", "文本", "情感", "analyze", "text", "sentiment"],
            "image_processing": ["图片", "图像", "视觉", "image", "picture", "vision"],
            "data_analysis": ["数据", "统计", "分析", "data", "statistic", "analyze"],
            "translation": ["翻译", "转换", "语言", "translate", "convert", "language"],
            "code_generation": ["代码", "编程", "开发", "code", "program", "develop"],
            "research": ["研究", "调查", "资料", "research", "investigate", "information"],
            "planning": ["计划", "安排", "管理", "plan", "schedule", "manage"]
        }
        
        # Check if Agent description contains keywords for the corresponding task type
        # 检查Agent描述是否包含对应任务类型的关键词
        agent_description = agent_metadata.get('description', '').lower()
        if task_type in task_type_keywords:
            for keyword in task_type_keywords[task_type]:
                if keyword in agent_description:
                    return True
        
        # Check if Agent endpoints are suitable for handling the task
        # 检查Agent的端点是否适合处理任务
        for endpoint in agent_metadata.get('endpoints', []):
            endpoint_desc = endpoint.get('description', '').lower()
            
            # Use task type keywords for matching
            # 使用任务类型关键词匹配
            if task_type in task_type_keywords:
                for keyword in task_type_keywords[task_type]:
                    if keyword in endpoint_desc:
                        return True
            
            # Or use keywords from task description for matching
            # 或者使用任务描述中的关键词匹配
            if any(keyword in endpoint_desc for keyword in task_description.lower().split()):
                return True
        
        # Check if Agent has tools that can handle the task
        # 检查Agent是否有能处理该任务的工具
        for tool in agent_metadata.get('tools', []):
            tool_name = tool.get('name', '').lower()
            tool_desc = tool.get('description', '').lower()
            
            # Use task type keywords for matching
            # 使用任务类型关键词匹配
            if task_type in task_type_keywords:
                for keyword in task_type_keywords[task_type]:
                    if keyword in tool_name or keyword in tool_desc:
                        return True
            
            # Or use keywords from task description for matching
            # 或者使用任务描述中的关键词匹配
            if any(keyword in tool_name or keyword in tool_desc for keyword in task_description.lower().split()):
                return True
        
        return False
    
    def _select_best_agent(self, suitable_agents: List[Dict], task_description: str) -> Dict:
        """
        Select the best Agent
        选择最佳Agent
        
        Args:
            suitable_agents: List of suitable Agents
            suitable_agents: 适合的Agent列表
            task_description: Task description
            task_description: 任务描述
            
        Returns:
            Best Agent
            最佳Agent
        """
        # Simple implementation: return the first suitable Agent
        # 简单实现：返回第一个适合的Agent
        # More complex implementation could be based on Agent ratings, availability, etc.
        # 更复杂的实现可以基于Agent的评分、可用性等因素进行选择
        if suitable_agents:
            return suitable_agents[0]
        else:
            raise ValueError("No suitable Agent found (没有找到适合的Agent)")
    
    def _build_execution_steps(self, agent: Dict, task_description: str) -> List[Dict]:
        """
        Build execution steps
        构建执行步骤
        
        Args:
            agent: Selected Agent
            agent: 选择的Agent
            task_description: Task description
            task_description: 任务描述
            
        Returns:
            List of execution steps
            执行步骤列表
        """
        steps = []
        
        # Find suitable endpoint
        # 查找适合的端点
        for endpoint in agent.get('endpoints', []):
            # Simple implementation: select the first POST endpoint
            # 简单实现：选择第一个POST端点
            if endpoint.get('method') == 'POST':
                step = {
                    "agent": agent.get('name'),
                    "agent_url": agent.get('url', ''),
                    "endpoint": endpoint.get('url'),
                    "method": endpoint.get('method'),
                    "params": self._prepare_params(endpoint, task_description)
                }
                steps.append(step)
                break
        
        # If no POST endpoint found, try GET endpoint
        # 如果没有找到POST端点，尝试使用GET端点
        if not steps:
            for endpoint in agent.get('endpoints', []):
                if endpoint.get('method') == 'GET':
                    step = {
                        "agent": agent.get('name'),
                        "agent_url": agent.get('url', ''),
                        "endpoint": endpoint.get('url'),
                        "method": endpoint.get('method'),
                        "params": self._prepare_params(endpoint, task_description)
                    }
                    steps.append(step)
                    break
        
        return steps
    
    def _prepare_params(self, endpoint: Dict, task_description: str) -> Dict:
        """
        Prepare request parameters
        准备请求参数
        
        Args:
            endpoint: Endpoint information
            endpoint: 端点信息
            task_description: Task description
            task_description: 任务描述
            
        Returns:
            Request parameters
            请求参数
        """
        params = {}
        
        # Prepare parameters according to endpoint requirements
        # 根据端点的参数要求准备参数
        for param_info in endpoint.get('parameters', []):
            param_name = param_info.get('name')
            
            # Simple implementation: use task description for required string parameters
            # 简单实现：对于必需的字符串参数，使用任务描述
            if param_info.get('type') == 'string' and param_info.get('required', False):
                params[param_name] = task_description
            # For other parameter types, handle as needed
            # 对于其他类型的参数，可以根据需要进行处理
            elif param_info.get('type') == 'object':
                params[param_name] = {}
            elif param_info.get('type') == 'array':
                params[param_name] = []
            elif param_info.get('type') == 'boolean':
                params[param_name] = False
            elif param_info.get('type') == 'number':
                params[param_name] = 0
        
        return params