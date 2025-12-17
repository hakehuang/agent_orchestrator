import logging
from flask import Flask, request, jsonify
import json
import os
from agent_coordinator import AgentCoordinator

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)

# 创建Flask应用
app = Flask(__name__)

# 初始化Agent协调器
# 注意：在实际应用中，应该从配置文件或环境变量中获取注册表URL
registry_url = os.environ.get('AGENT_REGISTRY_URL', 'http://localhost:8000/agents')
context_threshold = int(os.environ.get('CONTEXT_THRESHOLD', '1000'))

coordinator = AgentCoordinator(
    registry_url=registry_url,
    context_threshold=context_threshold
)

@app.route('/api/task', methods=['POST'])
def process_task():
    """
    处理用户任务的API端点
    """
    try:
        data = request.json
        if not data:
            return jsonify({
                "status": "error",
                "message": "请求体必须是JSON格式"
            }), 400
        
        task_description = data.get('description', '')
        if not task_description:
            return jsonify({
                "status": "error",
                "message": "任务描述不能为空"
            }), 400
        
        # 处理任务
        result = coordinator.process_task(task_description)
        
        return jsonify(result), 200
        
    except Exception as e:
        logger.error(f"处理任务请求时发生错误: {str(e)}", exc_info=True)
        return jsonify({
            "status": "error",
            "message": f"服务器内部错误: {str(e)}"
        }), 500

@app.route('/api/trace/<trace_id>', methods=['GET'])
def get_trace(trace_id):
    """
    获取任务执行追踪信息的API端点
    """
    try:
        status = coordinator.get_task_status(trace_id)
        return jsonify(status), 200
    except Exception as e:
        logger.error(f"获取追踪信息时发生错误: {str(e)}", exc_info=True)
        return jsonify({
            "status": "error",
            "message": f"服务器内部错误: {str(e)}"
        }), 500

@app.route('/api/agents', methods=['GET'])
def get_agents():
    """
    获取可用Agent列表的API端点
    """
    try:
        agents = coordinator.get_available_agents()
        return jsonify({
            "status": "success",
            "agents": agents
        }), 200
    except Exception as e:
        logger.error(f"获取Agent列表时发生错误: {str(e)}", exc_info=True)
        return jsonify({
            "status": "error",
            "message": f"服务器内部错误: {str(e)}"
        }), 500

@app.route('/api/agents/register', methods=['POST'])
def register_agent():
    """
    手动注册Agent的API端点
    """
    try:
        data = request.json
        if not data:
            return jsonify({
                "status": "error",
                "message": "请求体必须是JSON格式"
            }), 400
        
        agent_url = data.get('url', '')
        if not agent_url:
            return jsonify({
                "status": "error",
                "message": "Agent URL不能为空"
            }), 400
        
        success = coordinator.register_agent(agent_url)
        
        if success:
            return jsonify({
                "status": "success",
                "message": "Agent注册成功"
            }), 200
        else:
            return jsonify({
                "status": "error",
                "message": "Agent注册失败"
            }), 400
            
    except Exception as e:
        logger.error(f"注册Agent时发生错误: {str(e)}", exc_info=True)
        return jsonify({
            "status": "error",
            "message": f"服务器内部错误: {str(e)}"
        }), 500

@app.route('/api/agents/update', methods=['POST'])
def update_agents():
    """
    更新Agent列表的API端点
    """
    try:
        coordinator.update_agents()
        return jsonify({
            "status": "success",
            "message": "Agent列表更新成功"
        }), 200
    except Exception as e:
        logger.error(f"更新Agent列表时发生错误: {str(e)}", exc_info=True)
        return jsonify({
            "status": "error",
            "message": f"服务器内部错误: {str(e)}"
        }), 500

@app.route('/api/health', methods=['GET'])
def health_check():
    """
    健康检查API端点
    """
    return jsonify({
        "status": "ok",
        "service": "agent-coordinator"
    }), 200

if __name__ == '__main__':
    # 启动Flask应用
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=True)