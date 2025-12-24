#!/usr/bin/env python3
"""
Agent Coordinator Usage Example
Agent协调器使用示例
"""

import logging
import time
from agent_orchestrator import AgentCoordinator

# Configure logging
# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)

def main():
    """
    Main function
    主函数
    """
    # Initialize Agent Coordinator
    # Note: In actual applications, a real registry URL should be provided
    # 初始化Agent协调器
    # 注意：在实际应用中，应该提供真实的注册表URL
    coordinator = AgentCoordinator(
        registry_url=None,  # Do not use registry here, use config file instead (这里不使用注册表，使用配置文件)
        context_threshold=500,  # Set a smaller threshold to demonstrate task splitting (设置较小的阈值以便演示任务分解)
        config_file="config/agents.json"  # Use config file to register agents (使用配置文件注册Agent)
    )
    
    # Manually register some mock Agents
    # Note: In actual applications, these should be real Agent API addresses
    # 手动注册一些模拟的Agent
    # 注意：在实际应用中，这些应该是真实的Agent API地址
    # register_mock_agents(coordinator)  # Commented out, using config file instead (已注释，使用配置文件代替)
    
    # Example 1: Process simple task (under threshold)
    # 示例1：处理简单任务（不超过阈值）
    logger.info("\n=== Example 1: Process Simple Task ===")
    logger.info("\n=== 示例1：处理简单任务 ===")
    simple_task = "分析这句话的情感：我今天很高兴，天气非常好！"
    result = coordinator.process_task(simple_task)
    print_task_result("Simple Task", result)
    print_task_result("简单任务", result)
    
    # Wait for a while
    # 等待一会儿
    time.sleep(1)
    
    # Example 2: Process complex task (over threshold, needs splitting)
    # 示例2：处理复杂任务（超过阈值，需要分解）
    logger.info("\n=== Example 2: Process Complex Task ===")
    logger.info("\n=== 示例2：处理复杂任务 ===")
    complex_task = """
    请对以下文本进行详细分析：
    
    人工智能（AI）是计算机科学的一个分支，它致力于创造能够模拟人类智能的机器。
    人工智能的应用领域非常广泛，包括自然语言处理、计算机视觉、机器人技术、自动推理等。
    近年来，随着深度学习技术的突破，人工智能在各个领域都取得了显著的进展。
    
    自然语言处理（NLP）是人工智能的一个重要分支，它研究如何让计算机理解和生成人类语言。
    NLP的应用包括机器翻译、文本分类、情感分析、问答系统等。
    随着深度学习模型如BERT、GPT等的出现，NLP技术已经取得了长足的进步。
    
    计算机视觉是另一个重要的AI分支，它研究如何让计算机理解和分析图像和视频。
    计算机视觉的应用包括图像识别、物体检测、人脸识别、场景理解等。
    卷积神经网络（CNN）是计算机视觉领域的关键技术。
    
    人工智能的发展也带来了一系列的挑战和伦理问题，
    包括隐私保护、算法偏见、就业影响、人工智能安全等。
    因此，在推进AI技术发展的同时，也需要关注这些问题并制定相应的政策和规范。
    """
    
    result = coordinator.process_task(complex_task)
    print_task_result("Complex Task", result)
    print_task_result("复杂任务", result)
    
    # Example 3: Query task status
    # 示例3：查询任务状态
    logger.info("\n=== Example 3: Query Task Status ===")
    logger.info("\n=== 示例3：查询任务状态 ===")
    trace_id = result.get("trace_id")
    if trace_id:
        status = coordinator.get_task_status(trace_id)
        print(f"Task Status Query Result:")
        print(f"任务状态查询结果:")
        print(f"  Trace ID: {status.get('trace_id')}")
        print(f"  Status: {status.get('summary', {}).get('status')}")
        print(f"  状态: {status.get('summary', {}).get('status')}")
        print(f"  Start Time: {status.get('summary', {}).get('start_time')}")
        print(f"  开始时间: {status.get('summary', {}).get('start_time')}")
        print(f"  End Time: {status.get('summary', {}).get('end_time')}")
        print(f"  结束时间: {status.get('summary', {}).get('end_time')}")
        print(f"  Execution Time: {status.get('summary', {}).get('execution_time'):.2f} seconds")
        print(f"  执行时间: {status.get('summary', {}).get('execution_time'):.2f}秒")
        print(f"  Step Counts: {status.get('summary', {}).get('step_counts')}")
        print(f"  步骤统计: {status.get('summary', {}).get('step_counts')}")
    
    # Example 4: Get available Agent list
    # 示例4：获取可用Agent列表
    logger.info("\n=== Example 4: Get Available Agents ===")
    logger.info("\n=== 示例4：获取可用Agent列表 ===")
    agents = coordinator.get_available_agents()
    print(f"Number of Available Agents: {len(agents)}")
    print(f"可用的Agent数量: {len(agents)}")
    for agent_url, agent_info in agents.items():
        print(f"  - {agent_info.get('name')}: {agent_url}")
        print(f"    Description: {agent_info.get('description')}")
        print(f"    描述: {agent_info.get('description')}")
        print(f"    Number of Endpoints: {len(agent_info.get('endpoints', []))}")
        print(f"    端点数量: {len(agent_info.get('endpoints', []))}")

def register_mock_agents(coordinator):
    """
    Register mock Agents
    注册模拟的Agent
    
    Args:
        coordinator: Agent Coordinator instance
        coordinator: Agent协调器实例
    """
    # Note: In actual applications, these should be real Agent API addresses
    # Here we are just simulating registration, these Agents do not actually exist
    # 注意：在实际应用中，这些应该是真实的Agent API地址
    # 这里我们只是模拟注册，实际上这些Agent并不存在
    
    # Register a mock sentiment analysis Agent
    # 模拟注册一个情感分析Agent
    mock_sentiment_agent = {
        "url": "http://mock-sentiment-agent:8000",
        "name": "情感分析Agent",
        "version": "1.0.0",
        "description": "分析文本的情感倾向，支持中文和英文",
        "endpoints": [
            {
                "name": "analyze",
                "method": "POST",
                "url": "/api/analyze",
                "description": "分析文本情感",
                "parameters": [
                    {
                        "name": "text",
                        "type": "string",
                        "required": True,
                        "description": "要分析的文本"
                    },
                    {
                        "name": "language",
                        "type": "string",
                        "required": False,
                        "description": "文本语言，可选值：zh, en",
                        "default": "auto"
                    }
                ]
            }
        ]
    }
    
    # Register a mock text analysis Agent
    # 模拟注册一个文本分析Agent
    mock_text_agent = {
        "url": "http://mock-text-agent:8000",
        "name": "文本分析Agent",
        "version": "1.0.0",
        "description": "分析文本内容，提取关键信息、主题和实体",
        "endpoints": [
            {
                "name": "analyze",
                "method": "POST",
                "url": "/api/analyze",
                "description": "分析文本内容",
                "parameters": [
                    {
                        "name": "text",
                        "type": "string",
                        "required": True,
                        "description": "要分析的文本"
                    },
                    {
                        "name": "options",
                        "type": "object",
                        "required": False,
                        "description": "分析选项",
                        "default": {
                            "extract_entities": True,
                            "extract_topics": True,
                            "summarize": False
                        }
                    }
                ]
            },
            {
                "name": "summarize",
                "method": "POST",
                "url": "/api/summarize",
                "description": "总结文本内容",
                "parameters": [
                    {
                        "name": "text",
                        "type": "string",
                        "required": True,
                        "description": "要总结的文本"
                    },
                    {
                        "name": "max_length",
                        "type": "integer",
                        "required": False,
                        "description": "总结的最大长度",
                        "default": 100
                    }
                ]
            }
        ]
    }
    
    # Register a mock research Agent
    # 模拟注册一个研究Agent
    mock_research_agent = {
        "url": "http://mock-research-agent:8000",
        "name": "研究Agent",
        "version": "1.0.0",
        "description": "进行主题研究，收集和整理相关信息",
        "endpoints": [
            {
                "name": "research",
                "method": "POST",
                "url": "/api/research",
                "description": "研究指定主题",
                "parameters": [
                    {
                        "name": "topic",
                        "type": "string",
                        "required": True,
                        "description": "研究主题"
                    },
                    {
                        "name": "depth",
                        "type": "integer",
                        "required": False,
                        "description": "研究深度，1-5，默认为3",
                        "default": 3
                    }
                ]
            }
        ]
    }
    
    # Add mock Agents to coordinator's cache
    # 将模拟的Agent添加到协调器的缓存中
    coordinator.agent_discoverer.agent_cache[mock_sentiment_agent["url"]] = mock_sentiment_agent
    coordinator.agent_discoverer.agent_cache[mock_text_agent["url"]] = mock_text_agent
    coordinator.agent_discoverer.agent_cache[mock_research_agent["url"]] = mock_research_agent
    
    # Patch the execution engine to simulate responses, avoid real HTTP requests
    # 打补丁，模拟执行引擎的响应，避免真实HTTP请求
    import types
    
    def mock_execute_step(self, step, trace_id):
        """
        Mock execution step, return successful result
        模拟执行步骤，返回成功结果
        """
        logger.info(f"Mock execute step: {step.get('agent')}, endpoint: {step.get('endpoint')}")
        logger.info(f"模拟执行步骤: {step.get('agent')}, 端点: {step.get('endpoint')}")
        self.trace_manager.log_execution_step(trace_id, "AGENT_CALL_START", {
            "agent": step.get('agent'),
            "agent_url": step.get('agent_url'),
            "endpoint": step.get('endpoint'),
            "method": step.get('method')
        })
        
        # Simulate successful result
        # 模拟成功结果
        result = {
            "status": "success",
            "agent": step.get('agent'),
            "execution_time": 0.1,
            "result": {
                "content": f"Mock response: Request processed (模拟响应：已处理请求)",
                "task": step.get('params', {}).get('text', '')[:50] + "..."
            }
        }
        
        self.trace_manager.log_execution_step(trace_id, "AGENT_CALL_COMPLETE", {
            "agent": step.get('agent'),
            "agent_url": step.get('agent_url'),
            "endpoint": step.get('endpoint'),
            "method": step.get('method'),
            "execution_time": 0.1,
            "status_code": 200
        })
        
        return result
    
    # Replace the execution engine's _execute_step method
    # 替换执行引擎的_execute_step方法
    coordinator.execution_engine._execute_step = types.MethodType(mock_execute_step, coordinator.execution_engine)
    
    logger.info("Mock Agents registered:")
    logger.info("已注册模拟Agent:")
    logger.info(f"  - {mock_sentiment_agent['name']}")
    logger.info(f"  - {mock_text_agent['name']}")
    logger.info(f"  - {mock_research_agent['name']}")

def print_task_result(task_name, result):
    """
    Print task result
    打印任务结果
    
    Args:
        task_name: Task name
        task_name: 任务名称
        result: Task result
        result: 任务结果
    """
    print(f"{task_name} Result:")
    print(f"{task_name}结果:")
    print(f"  Trace ID: {result.get('trace_id')}")
    print(f"  Status: {result.get('status')}")
    print(f"  状态: {result.get('status')}")
    print(f"  Execution Time: {result.get('execution_time', 0):.2f} seconds")
    print(f"  执行时间: {result.get('execution_time', 0):.2f}秒")
    
    # Print different result information based on task type
    # 根据任务类型打印不同的结果信息
    if result.get('status') == 'error':
        print(f"  Error Message: {result.get('message')}")
        print(f"  错误信息: {result.get('message')}")
    else:
        # Print brief information about the result
        # 打印结果的简要信息
        result_data = result.get('result', {})
        if isinstance(result_data, dict):
            print(f"  Result Type: {result_data.get('status')}")
            print(f"  结果类型: {result_data.get('status')}")
            
            # If there is a merged result, print the merged result
            # 如果有合并结果，打印合并结果
            if 'merged_result' in result_data:
                merged = result_data['merged_result']
                if isinstance(merged, str):
                    # Limit output length
                    # 限制输出长度
                    print(f"  Merged Result: {merged[:100]}{'...' if len(merged) > 100 else ''}")
                    print(f"  合并结果: {merged[:100]}{'...' if len(merged) > 100 else ''}")
                elif isinstance(merged, dict):
                    print(f"  Merged Result: {merged}")
                    print(f"  合并结果: {merged}")
            
            # If there are multiple sub-results, print the number of sub-results
            # 如果有多个子结果，打印子结果数量
            if 'results' in result_data and isinstance(result_data['results'], list):
                print(f"  Number of Sub-results: {len(result_data['results'])}")
                print(f"  子结果数量: {len(result_data['results'])}")

if __name__ == "__main__":
    main()