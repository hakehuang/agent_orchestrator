import requests
import json
import logging
from typing import Dict, List, Optional
import time

logger = logging.getLogger(__name__)

class AgentDiscoverer:
    """
    Responsible for discovering and understanding the capabilities of other Agents
    负责发现和理解其他Agent的功能
    """
    
    def __init__(self, cache_timeout: int = 3600):
        """
        Initialize Agent Discoverer
        初始化Agent发现器
        
        Args:
            cache_timeout: Cache timeout in seconds
            cache_timeout: 缓存超时时间(秒)
        """
        self.agent_cache = {}
        self.cache_timestamp = {}
        self.cache_timeout = cache_timeout
    
    def discover_agents(self, registry_url: str) -> List[Dict]:
        """
        Get Agent list from registry
        从注册表获取Agent列表
        
        Args:
            registry_url: Agent registry URL
            registry_url: Agent注册表URL
            
        Returns:
            List of Agents
            Agent列表
        """
        try:
            logger.info(f"Discover Agents from registry: {registry_url}")
            logger.info(f"从注册表发现Agent: {registry_url}")
            response = requests.get(registry_url, timeout=10)
            response.raise_for_status()
            agents = response.json()
            
            # Update cache
            # 更新缓存
            for agent in agents:
                if 'url' in agent:
                    self.agent_cache[agent['url']] = agent
                    self.cache_timestamp[agent['url']] = time.time()
            
            return agents
        except Exception as e:
            logger.error(f"Failed to discover Agents: {str(e)}")
            logger.error(f"发现Agent失败: {str(e)}")
            return []
    
    def get_agent_metadata(self, agent_url: str) -> Optional[Dict]:
        """
        Get metadata for a single Agent
        获取单个Agent的元数据
        
        Args:
            agent_url: Agent's base URL
            agent_url: Agent的基础URL
            
        Returns:
            Agent metadata, returns None if failed to get
            Agent元数据，如果获取失败则返回None
        """
        # Check cache
        # 检查缓存
        current_time = time.time()
        if (agent_url in self.agent_cache and 
            current_time - self.cache_timestamp.get(agent_url, 0) < self.cache_timeout):
            logger.debug(f"Get Agent metadata from cache: {agent_url}")
            logger.debug(f"从缓存获取Agent元数据: {agent_url}")
            return self.agent_cache[agent_url]
        
        try:
            logger.info(f"Get Agent metadata: {agent_url}")
            logger.info(f"获取Agent元数据: {agent_url}")
            
            # Try to get metadata from standard endpoints
            # 尝试从标准端点获取元数据
            metadata_endpoints = ['/metadata', '/api/metadata', '/v1/metadata']
            metadata = None
            
            for endpoint in metadata_endpoints:
                try:
                    url = f"{agent_url.rstrip('/')}{endpoint}"
                    response = requests.get(url, timeout=10)
                    
                    if response.status_code == 200:
                        metadata = response.json()
                        break
                except Exception as e:
                    logger.debug(f"Failed to try endpoint {endpoint}: {str(e)}")
                    logger.debug(f"尝试端点 {endpoint} 失败: {str(e)}")
                    continue
            
            # If metadata is found, use it as base
            # 如果找到元数据，将其作为基础
            if not metadata:
                metadata = {
                    "name": agent_url.split('://')[-1].split(':')[0],
                    "description": f"Agent at {agent_url}",
                    "endpoints": [],
                    "tools": []
                }
            
            # Try to get tools from various endpoints
            # 尝试从不同端点获取工具
            tool_endpoints = [
                ("/api/docs", lambda data: data.get("tools", [])),
                ("/api/tools", lambda data: data if isinstance(data, list) else [data])
            ]
            
            for endpoint, tool_extractor in tool_endpoints:
                try:
                    tool_url = f"{agent_url.rstrip('/')}{endpoint}"
                    response = requests.get(tool_url, timeout=10)
                    
                    if response.status_code == 200:
                        tool_data = response.json()
                        tools = tool_extractor(tool_data)
                        if tools:
                            metadata["tools"] = tools
                            logger.info(f"Fetched {len(tools)} tools from {tool_url}")
                            logger.info(f"从 {tool_url} 获取了 {len(tools)} 个工具")
                            # Break after successfully fetching tools
                            # 获取到工具后退出循环
                            break
                except Exception as e:
                    logger.debug(f"Failed to get tools from {endpoint}: {str(e)}")
                    logger.debug(f"从 {endpoint} 获取工具失败: {str(e)}")
                    continue
            
            # If tools are still not found, try get_tool_info for individual tools if endpoints exist
            # 如果仍然没有找到工具，尝试获取单个工具的信息（如果端点存在）
            if not metadata.get("tools"):
                # Check if get_tool_info endpoint exists
                # 检查是否存在get_tool_info端点
                endpoints = metadata.get("endpoints", [])
                has_get_tool_info = any(ep["name"] == "get_tool_info" for ep in endpoints)
                
                if has_get_tool_info:
                    logger.debug(f"Agent {agent_url} has get_tool_info endpoint but no tools found yet")
                    logger.debug(f"Agent {agent_url} 有get_tool_info端点但尚未找到工具")
                    # In a real scenario, we might need to know tool names to call get_tool_info
                    # 在实际场景中，我们可能需要知道工具名称才能调用get_tool_info
                    # For now, we'll just log this and continue
                    # 目前，我们只记录这一点并继续
            
            # Add standardized endpoints if not already present
            # 如果不存在，添加标准化端点
            existing_endpoint_names = {ep['name'] for ep in metadata.get('endpoints', [])}
            standardized_endpoints = [
                {
                    "name": "get_tools",
                    "method": "GET",
                    "url": "/api/tools",
                    "description": "Get list of all available tools"
                },
                {
                    "name": "get_tool_info",
                    "method": "GET",
                    "url": "/api/tool/info",
                    "description": "Get detailed information about a specific tool",
                    "parameters": [
                        {
                            "name": "name",
                            "type": "string",
                            "required": True,
                            "description": "Tool name"
                        }
                    ]
                },
                {
                    "name": "execute_tool",
                    "method": "POST",
                    "url": "/api/tool",
                    "description": "Execute a specific tool",
                    "parameters": [
                        {
                            "name": "name",
                            "type": "string",
                            "required": True,
                            "description": "Tool name"
                        },
                        {
                            "name": "params",
                            "type": "object",
                            "required": False,
                            "description": "Tool execution parameters"
                        }
                    ]
                },
                {
                    "name": "get_docs",
                    "method": "GET",
                    "url": "/api/docs",
                    "description": "Get API documentation"
                }
            ]
            
            # Add missing standardized endpoints
            # 添加缺失的标准化端点
            for endpoint in standardized_endpoints:
                if endpoint['name'] not in existing_endpoint_names:
                    metadata.setdefault('endpoints', []).append(endpoint)
                    logger.debug(f"Added standardized endpoint {endpoint['name']} to agent {agent_url}")
            
            # Ensure metadata contains necessary information
            # 确保元数据包含必要信息
            if self._validate_metadata(metadata):
                # Update cache
                # 更新缓存
                self.agent_cache[agent_url] = metadata
                self.cache_timestamp[agent_url] = current_time
                return metadata
            
            logger.error(f"Failed to validate Agent metadata: {agent_url}")
            logger.error(f"无法验证Agent元数据: {agent_url}")
            return None
            
        except Exception as e:
            logger.error(f"Error getting Agent metadata: {str(e)}")
            logger.error(f"获取Agent元数据时发生错误: {str(e)}")
            return None
    
    def _validate_metadata(self, metadata: Dict) -> bool:
        """
        Validate if metadata contains necessary information
        验证元数据是否包含必要信息
        
        Args:
            metadata: Metadata to validate
            metadata: 要验证的元数据
            
        Returns:
            True if metadata is valid, False otherwise
            如果元数据有效则返回True，否则返回False
        """
        required_fields = ['name', 'description']
        
        # Check required fields
        # 检查必需字段
        for field in required_fields:
            if field not in metadata:
                logger.warning(f"Metadata missing required field: {field}")
                logger.warning(f"元数据缺少必需字段: {field}")
                return False
        
        # Check endpoints format if present
        # 如果存在，检查endpoints格式
        endpoints = metadata.get('endpoints', [])
        if endpoints and not isinstance(endpoints, list):
            logger.warning("endpoints must be a list if provided")
            logger.warning("如果提供endpoints，必须是列表格式")
            return False
            
        # Check if each endpoint contains necessary information
        # 检查每个endpoint是否包含必要信息
        for endpoint in endpoints:
            if not isinstance(endpoint, dict):
                logger.warning("endpoint must be a dictionary")
                logger.warning("endpoint必须是字典格式")
                return False
                
            endpoint_required = ['name', 'method', 'url', 'description']
            for field in endpoint_required:
                if field not in endpoint:
                    logger.warning(f"endpoint missing required field: {field}")
                    logger.warning(f"endpoint缺少必需字段: {field}")
                    return False
        
        # Check tools format if present
        # 如果存在，检查tools格式
        tools = metadata.get('tools', [])
        if tools and not isinstance(tools, list):
            logger.warning("tools must be a list if provided")
            logger.warning("如果提供tools，必须是列表格式")
            return False
            
        # Check if each tool contains necessary information
        # 检查每个tool是否包含必要信息
        for tool in tools:
            if not isinstance(tool, dict):
                logger.warning("tool must be a dictionary")
                logger.warning("tool必须是字典格式")
                return False
                
            tool_required = ['name', 'description']
            for field in tool_required:
                if field not in tool:
                    logger.warning(f"tool missing required field: {field}")
                    logger.warning(f"tool缺少必需字段: {field}")
                    return False
                    
        return True
    
    def update_agent_cache(self):
        """
        Update metadata for all cached Agents
        更新所有缓存的Agent元数据
        """
        logger.info("Update Agent cache")
        logger.info("更新Agent缓存")
        for agent_url in list(self.agent_cache.keys()):
            self.get_agent_metadata(agent_url)
    
    def search_agents_by_capability(self, capability: str) -> List[Dict]:
        """
        Search Agents by capability
        根据能力搜索Agent
        
        Args:
            capability: Keyword to search for capability
            capability: 要搜索的能力关键词
            
        Returns:
            List of matching Agents
            匹配的Agent列表
        """
        matching_agents = []
        
        for agent_url, metadata in self.agent_cache.items():
            # Search keywords in multiple places:
            # 1. Agent description
            # 2. Endpoint descriptions
            # 3. Tool descriptions
            # 4. Tool names
            # 5. Detailed tool information from URL queries
            # 在多个地方搜索关键词：
            # 1. Agent描述
            # 2. 端点描述
            # 3. 工具描述
            # 4. 工具名称
            # 5. 从URL查询获得的详细工具信息
            
            # Check Agent description
            # 检查Agent描述
            if capability.lower() in metadata.get('description', '').lower():
                matching_agents.append(metadata)
                continue
            
            # Check endpoint descriptions
            # 检查端点描述
            endpoints = metadata.get('endpoints', [])
            for ep in endpoints:
                if capability.lower() in ep.get('description', '').lower():
                    matching_agents.append(metadata)
                    break
            
            # Check tool information from cache
            # 检查缓存中的工具信息
            tools = metadata.get('tools', [])
            for tool in tools:
                if (capability.lower() in tool.get('name', '').lower() or 
                    capability.lower() in tool.get('description', '').lower()):
                    matching_agents.append(metadata)
                    break
            
            # If not found in cache, try to query detailed tool information from URLs
            # 如果在缓存中未找到，尝试从URL查询详细工具信息
            if not matching_agents or metadata not in matching_agents:
                detailed_tools = self._query_detailed_tool_info(agent_url, metadata)
                if detailed_tools:
                    for tool in detailed_tools:
                        if (capability.lower() in tool.get('name', '').lower() or 
                            capability.lower() in tool.get('description', '').lower() or
                            capability.lower() in tool.get('function_description', '').lower() or
                            capability.lower() in tool.get('parameters_description', '').lower()):
                            matching_agents.append(metadata)
                            break
        
        return matching_agents
    
    def _query_detailed_tool_info(self, agent_url: str, metadata: Dict) -> List[Dict]:
        """
        Query detailed tool information from agent endpoints
        从Agent端点查询详细工具信息
        
        Args:
            agent_url: Agent's base URL
            agent_url: Agent的基础URL
            metadata: Agent metadata
            metadata: Agent元数据
            
        Returns:
            List of detailed tool information
            详细工具信息列表
        """
        detailed_tools = []
        
        # Get available endpoints from metadata
        # 从元数据获取可用端点
        endpoints = metadata.get('endpoints', [])
        
        # Try to get tools list first
        # 首先尝试获取工具列表
        tools_endpoint = next((ep for ep in endpoints if ep.get('name') == 'get_tools'), None)
        if tools_endpoint:
            try:
                tools_url = f"{agent_url.rstrip('/')}{tools_endpoint.get('url', '/api/tools')}"
                response = requests.get(tools_url, timeout=10)
                if response.status_code == 200:
                    tools_data = response.json()
                    
                    # Extract tool names from response
                    # 从响应中提取工具名称
                    tool_names = []
                    if isinstance(tools_data, list):
                        tool_names = [tool.get('name') for tool in tools_data if tool.get('name')]
                    elif isinstance(tools_data, dict) and 'tools' in tools_data:
                        tool_names = [tool.get('name') for tool in tools_data['tools'] if tool.get('name')]
                    
                    # Query detailed information for each tool
                    # 为每个工具查询详细信息
                    tool_info_endpoint = next((ep for ep in endpoints if ep.get('name') == 'get_tool_info'), None)
                    if tool_info_endpoint and tool_names:
                        for tool_name in tool_names:
                            try:
                                tool_info_url = f"{agent_url.rstrip('/')}{tool_info_endpoint.get('url', '/api/tool/info')}"
                                # Add tool name as query parameter
                                # 添加工具名称作为查询参数
                                params = {'name': tool_name}
                                response = requests.get(tool_info_url, params=params, timeout=10)
                                if response.status_code == 200:
                                    tool_info = response.json()
                                    detailed_tools.append(tool_info)
                            except Exception as e:
                                logger.debug(f"Failed to get tool info for {tool_name}: {str(e)}")
                                logger.debug(f"获取工具 {tool_name} 的详细信息失败: {str(e)}")
                                continue
            except Exception as e:
                logger.debug(f"Failed to query tools from {agent_url}: {str(e)}")
                logger.debug(f"从 {agent_url} 查询工具失败: {str(e)}")
        
        return detailed_tools