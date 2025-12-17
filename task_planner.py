import logging
from typing import Dict, List, Optional, Any
import re
import json

logger = logging.getLogger(__name__)

class TaskPlanner:
    """
    根据用户需求和可用Agent生成执行计划
    """
    
    def __init__(self, agent_discoverer, context_threshold: int = 1000):
        """
        初始化任务规划器
        
        Args:
            agent_discoverer: Agent发现器实例
            context_threshold: 上下文大小阈值
        """
        self.agent_discoverer = agent_discoverer
        self.context_threshold = context_threshold
    
    def generate_plan(self, task_description: str) -> Dict[str, Any]:
        """
        分析任务描述，选择合适的Agent，生成执行计划
        
        Args:
            task_description: 任务描述
            
        Returns:
            执行计划
        """
        logger.info(f"为任务生成计划: {task_description[:100]}...")
        
        # 估算上下文大小
        context_size = self.estimate_context_size(task_description)
        logger.debug(f"估算的上下文大小: {context_size}")
        
        # 分析任务类型
        task_type = self._analyze_task_type(task_description)
        logger.debug(f"识别的任务类型: {task_type}")
        
        # 查找适合的Agent
        suitable_agents = self._find_suitable_agents(task_type, task_description)
        
        if not suitable_agents:
            logger.warning(f"未找到适合任务的Agent: {task_description}")
            return {
                "type": "error",
                "message": "未找到适合执行此任务的Agent",
                "task_description": task_description
            }
        
        # 选择最佳Agent
        best_agent = self._select_best_agent(suitable_agents, task_description)
        
        # 构建执行计划
        plan = {
            "type": "single",
            "task_description": task_description,
            "context_size": context_size,
            "agent": best_agent,
            "steps": self._build_execution_steps(best_agent, task_description)
        }
        
        logger.info(f"生成计划成功，使用Agent: {best_agent.get('name')}")
        return plan
    
    def estimate_context_size(self, task_description: str) -> int:
        """
        估算任务描述的上下文大小
        
        Args:
            task_description: 任务描述
            
        Returns:
            估算的上下文大小
        """
        # 简单实现：使用字符数作为上下文大小的近似
        # 更复杂的实现可以使用token计数或语义分析
        return len(task_description)
    
    def _analyze_task_type(self, task_description: str) -> str:
        """
        分析任务类型
        
        Args:
            task_description: 任务描述
            
        Returns:
            任务类型
        """
        # 简单实现：基于关键词匹配
        task_type_keywords = {
            "text_analysis": ["分析", "提取", "总结", "关键词", "情感", "文本"],
            "image_processing": ["图片", "图像", "照片", "识别", "OCR", "视觉"],
            "data_analysis": ["数据", "统计", "图表", "趋势", "预测", "分析"],
            "translation": ["翻译", "转换", "语言", "英文", "中文", "日文"],
            "code_generation": ["代码", "编程", "开发", "实现", "函数", "类"],
            "research": ["研究", "调查", "查找", "资料", "信息", "文献"],
            "planning": ["计划", "安排", "日程", "组织", "管理", "任务"]
        }
        
        # 计算每种任务类型的匹配分数
        scores = {}
        for task_type, keywords in task_type_keywords.items():
            score = sum(1 for keyword in keywords if keyword.lower() in task_description.lower())
            scores[task_type] = score
        
        # 返回得分最高的任务类型
        if scores:
            return max(scores, key=scores.get)
        else:
            return "general"
    
    def _find_suitable_agents(self, task_type: str, task_description: str) -> List[Dict]:
        """
        查找适合的Agent
        
        Args:
            task_type: 任务类型
            task_description: 任务描述
            
        Returns:
            适合的Agent列表
        """
        suitable_agents = []
        
        # 从Agent缓存中查找
        for agent_url, agent_metadata in self.agent_discoverer.agent_cache.items():
            # 检查Agent是否能处理该任务类型
            if self._agent_can_handle_task(agent_metadata, task_type, task_description):
                suitable_agents.append(agent_metadata)
        
        return suitable_agents
    
    def _agent_can_handle_task(self, agent_metadata: Dict, task_type: str, task_description: str) -> bool:
        """
        检查Agent是否能处理特定任务
        
        Args:
            agent_metadata: Agent元数据
            task_type: 任务类型
            task_description: 任务描述
            
        Returns:
            如果Agent能处理任务则返回True
        """
        # 检查Agent描述中是否包含任务类型关键词
        agent_description = agent_metadata.get('description', '').lower()
        if task_type in agent_description:
            return True
        
        # 检查Agent的端点是否适合处理任务
        for endpoint in agent_metadata.get('endpoints', []):
            endpoint_desc = endpoint.get('description', '').lower()
            if task_type in endpoint_desc or any(keyword in endpoint_desc for keyword in task_description.lower().split()):
                return True
        
        return False
    
    def _select_best_agent(self, suitable_agents: List[Dict], task_description: str) -> Dict:
        """
        选择最佳Agent
        
        Args:
            suitable_agents: 适合的Agent列表
            task_description: 任务描述
            
        Returns:
            最佳Agent
        """
        # 简单实现：返回第一个适合的Agent
        # 更复杂的实现可以基于Agent的评分、可用性等因素进行选择
        if suitable_agents:
            return suitable_agents[0]
        else:
            raise ValueError("没有找到适合的Agent")
    
    def _build_execution_steps(self, agent: Dict, task_description: str) -> List[Dict]:
        """
        构建执行步骤
        
        Args:
            agent: 选择的Agent
            task_description: 任务描述
            
        Returns:
            执行步骤列表
        """
        steps = []
        
        # 查找适合的端点
        for endpoint in agent.get('endpoints', []):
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
        准备请求参数
        
        Args:
            endpoint: 端点信息
            task_description: 任务描述
            
        Returns:
            请求参数
        """
        params = {}
        
        # 根据端点的参数要求准备参数
        for param_info in endpoint.get('parameters', []):
            param_name = param_info.get('name')
            
            # 简单实现：对于必需的字符串参数，使用任务描述
            if param_info.get('type') == 'string' and param_info.get('required', False):
                params[param_name] = task_description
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