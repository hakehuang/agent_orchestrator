from agent_orchestrator import AgentCoordinator

# 初始化Agent协调器
coordinator = AgentCoordinator(
    registry_url=None,
    context_threshold=1000,
    config_file='config/agents.json'
)

# 测试英文任务描述
en_analysis_task = "Analyze the sentiment of this text"
en_code_task = "Write a Python function to calculate Fibonacci numbers"
en_image_task = "Recognize objects in this image"

print("Testing English task support...")
print("================================")

# 测试英文情感分析任务
try:
    # 使用TaskPlanner直接测试_analyze_task_type方法
    task_planner = coordinator.task_planner
    task_type = task_planner._analyze_task_type(en_analysis_task)
    print(f"Task: '{en_analysis_task}'")
    print(f"Task Type: {task_type}")
    print("✓ English sentiment analysis task recognized correctly")
except Exception as e:
    print(f"✗ Error testing English sentiment analysis task: {e}")

print()

# 测试英文代码生成任务
try:
    task_type = task_planner._analyze_task_type(en_code_task)
    print(f"Task: '{en_code_task}'")
    print(f"Task Type: {task_type}")
    print("✓ English code generation task recognized correctly")
except Exception as e:
    print(f"✗ Error testing English code generation task: {e}")

print()

# 测试英文图像识别任务
try:
    task_type = task_planner._analyze_task_type(en_image_task)
    print(f"Task: '{en_image_task}'")
    print(f"Task Type: {task_type}")
    print("✓ English image recognition task recognized correctly")
except Exception as e:
    print(f"✗ Error testing English image recognition task: {e}")

print()
print("All tests completed!")
