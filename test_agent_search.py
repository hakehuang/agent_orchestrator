from agent_orchestrator.agent_discoverer import AgentDiscoverer

# 创建Agent Discoverer实例
agent_discoverer = AgentDiscoverer()

# 模拟一些带有工具信息的Agent
mock_agents = {
    "http://test-agent-1:8000": {
        "name": "test_agent_1",
        "description": "Text analysis agent",
        "endpoints": [
            {
                "name": "get_tools",
                "method": "GET",
                "url": "/api/tools",
                "description": "Get list of tools"
            },
            {
                "name": "get_tool_info",
                "method": "GET",
                "url": "/api/tool/info",
                "description": "Get tool information"
            }
        ],
        "tools": [
            {
                "name": "sentiment_analyzer",
                "description": "Analyze sentiment of text"
            },
            {
                "name": "keyword_extractor",
                "description": "Extract keywords from text"
            }
        ]
    },
    "http://test-agent-2:8000": {
        "name": "test_agent_2",
        "description": "Image processing agent",
        "endpoints": [
            {
                "name": "get_docs",
                "method": "GET",
                "url": "/api/docs",
                "description": "Get API documentation"
            }
        ],
        "tools": [
            {
                "name": "object_recognizer",
                "description": "Recognize objects in images"
            }
        ]
    }
}

# 将模拟Agent添加到缓存
agent_discoverer.agent_cache.update(mock_agents)

print("Testing agent search by capability...")
print("======================================")

# 测试不同的搜索关键词
test_keywords = [
    "sentiment",
    "image",
    "keyword",
    "object"
]

for keyword in test_keywords:
    print(f"\nSearching for agents with capability: '{keyword}'")
    matching_agents = agent_discoverer.search_agents_by_capability(keyword)
    print(f"Found {len(matching_agents)} matching agents:")
    
    for agent in matching_agents:
        print(f"  - {agent['name']} ({agent.get('description', '')})")
        # Show matching tools
        matching_tools = [tool for tool in agent.get('tools', []) 
                         if keyword.lower() in tool.get('name', '').lower() or 
                         keyword.lower() in tool.get('description', '').lower()]
        for tool in matching_tools:
            print(f"    * Tool: {tool['name']} - {tool['description']}")

print("\nAll tests completed!")
