import requests
import json
import logging
from typing import Dict, List, Optional
import time

logger = logging.getLogger(__name__)

class AgentDiscoverer:
    """
    负责发现和理解其他Agent的功能
    """
    
    def __init__(self, cache_timeout: int = 3600):
        """
        初始化Agent发现器
        
        Args:
            cache_timeout: 缓存超时时间(秒)
        """
        self.agent_cache = {}
        self.cache_timestamp = {}
        self.cache_timeout = cache_timeout
    
    def discover_agents(self, registry_url: str) -> List[Dict]:
        """
        从注册表获取Agent列表
        
        Args:
            registry_url: Agent注册表URL
            
        Returns:
            Agent列表
        """
        try:
            logger.info(f"从注册表发现Agent: {registry_url}")
            response = requests.get(registry_url, timeout=10)
            response.raise_for_status()
            agents = response.json()
            
            # 更新缓存
            for agent in agents:
                if 'url' in agent:
                    self.agent_cache[agent['url']] = agent
                    self.cache_timestamp[agent['url']] = time.time()
            
            return agents
        except Exception as e:
            logger.error(f"发现Agent失败: {str(e)}")
            return []
    
    def get_agent_metadata(self, agent_url: str) -> Optional[Dict]:
        """
        获取单个Agent的元数据
        
        Args:
            agent_url: Agent的基础URL
            
        Returns:
            Agent元数据，如果获取失败则返回None
        """
        # 检查缓存
        current_time = time.time()
        if (agent_url in self.agent_cache and 
            current_time - self.cache_timestamp.get(agent_url, 0) < self.cache_timeout):
            logger.debug(f"从缓存获取Agent元数据: {agent_url}")
            return self.agent_cache[agent_url]
        
        try:
            logger.info(f"获取Agent元数据: {agent_url}")
            # 尝试从标准端点获取元数据
            metadata_endpoints = ['/metadata', '/api/metadata', '/v1/metadata']
            
            for endpoint in metadata_endpoints:
                try:
                    url = f"{agent_url.rstrip('/')}{endpoint}"
                    response = requests.get(url, timeout=10)
                    
                    if response.status_code == 200:
                        metadata = response.json()
                        # 确保元数据包含必要信息
                        if self._validate_metadata(metadata):
                            # 更新缓存
                            self.agent_cache[agent_url] = metadata
                            self.cache_timestamp[agent_url] = current_time
                            return metadata
                except Exception as e:
                    logger.debug(f"尝试端点 {endpoint} 失败: {str(e)}")
                    continue
            
            logger.error(f"无法获取Agent元数据: {agent_url}")
            return None
            
        except Exception as e:
            logger.error(f"获取Agent元数据时发生错误: {str(e)}")
            return None
    
    def _validate_metadata(self, metadata: Dict) -> bool:
        """
        验证元数据是否包含必要信息
        
        Args:
            metadata: 要验证的元数据
            
        Returns:
            如果元数据有效则返回True，否则返回False
        """
        required_fields = ['name', 'description', 'endpoints']
        
        # 检查必需字段
        for field in required_fields:
            if field not in metadata:
                logger.warning(f"元数据缺少必需字段: {field}")
                return False
        
        # 检查endpoints格式
        if not isinstance(metadata.get('endpoints'), list):
            logger.warning("endpoints必须是列表格式")
            return False
            
        # 检查每个endpoint是否包含必要信息
        for endpoint in metadata.get('endpoints', []):
            if not isinstance(endpoint, dict):
                logger.warning("endpoint必须是字典格式")
                return False
                
            endpoint_required = ['name', 'method', 'url', 'description']
            for field in endpoint_required:
                if field not in endpoint:
                    logger.warning(f"endpoint缺少必需字段: {field}")
                    return False
                    
        return True
    
    def update_agent_cache(self):
        """
        更新所有缓存的Agent元数据
        """
        logger.info("更新Agent缓存")
        for agent_url in list(self.agent_cache.keys()):
            self.get_agent_metadata(agent_url)
    
    def search_agents_by_capability(self, capability: str) -> List[Dict]:
        """
        根据能力搜索Agent
        
        Args:
            capability: 要搜索的能力关键词
            
        Returns:
            匹配的Agent列表
        """
        matching_agents = []
        
        for agent_url, metadata in self.agent_cache.items():
            # 在描述和端点中搜索关键词
            if (capability.lower() in metadata.get('description', '').lower() or
                any(capability.lower() in ep.get('description', '').lower() 
                    for ep in metadata.get('endpoints', []))):
                matching_agents.append(metadata)
        
        return matching_agents