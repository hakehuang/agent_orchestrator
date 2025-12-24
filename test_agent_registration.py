from agent_orchestrator import AgentCoordinator

# 初始化Agent协调器，使用配置文件
coordinator = AgentCoordinator(
    registry_url=None,
    context_threshold=1000,
    config_file='config/agents.json'
)

# 获取所有可用Agent
available_agents = coordinator.get_available_agents()

print("Testing agent registration with tools...")
print("======================================")
print(f"Total registered agents: {len(available_agents)}")
print()

# 检查每个Agent是否包含工具信息
for agent_url, agent_info in available_agents.items():
    print(f"Agent: {agent_info.get('name')} ({agent_url})")
    print(f"Description: {agent_info.get('description')}")
    
    # 检查endpoints
    endpoints = agent_info.get('endpoints', [])
    print(f"Endpoints: {len(endpoints)}")
    for endpoint in endpoints:
        if endpoint['name'] in ['get_tools', 'get_tool_info', 'execute_tool', 'get_docs']:
            print(f"  ✓ {endpoint['name']}: {endpoint['url']}")
    
    # 检查tools
    tools = agent_info.get('tools', [])
    print(f"Tools: {len(tools)}")
    for tool in tools:
        print(f"  ✓ {tool.get('name')}: {tool.get('description', '')}")
    
    print()

print("All agents checked!")
