import unittest
from unittest.mock import MagicMock
from agent_orchestrator.task_planner import TaskPlanner
from agent_orchestrator.agent_discoverer import AgentDiscoverer

class TestTaskPlanner(unittest.TestCase):
    """
    Test cases for TaskPlanner class - intelligent task planning feature
    """
    
    def setUp(self):
        """
        Set up test environment
        """
        self.agent_discoverer = AgentDiscoverer()
        self.task_planner = TaskPlanner(self.agent_discoverer)
    
    def test_analyze_task_type(self):
        """
        Test _analyze_task_type method - analyze task type
        """
        # Test with different task descriptions
        text_task = "分析这段文本的情感倾向"
        image_task = "识别这张图片中的物体"
        translation_task = "将这段中文翻译成英文"
        
        # Test _analyze_task_type
        text_type = self.task_planner._analyze_task_type(text_task)
        image_type = self.task_planner._analyze_task_type(image_task)
        translation_type = self.task_planner._analyze_task_type(translation_task)
        
        # Verify results
        self.assertEqual(text_type, "text_analysis", "Text analysis task should be identified as text_analysis type")
        self.assertEqual(image_type, "image_processing", "Image recognition task should be identified as image_processing type")
        self.assertEqual(translation_type, "translation", "Translation task should be identified as translation type")
    
    def test_find_suitable_agents(self):
        """
        Test _find_suitable_agents method - find suitable agents for task
        """
        # Add mock agents to cache
        self.agent_discoverer.agent_cache = {
            "http://text-agent:8000": {
                "name": "text_agent",
                "description": "文本分析Agent",
                "endpoints": [
                    {
                        "name": "analyze",
                        "method": "POST",
                        "url": "/api/analyze",
                        "description": "分析文本内容"
                    }
                ]
            },
            "http://image-agent:8000": {
                "name": "image_agent",
                "description": "图像识别Agent",
                "endpoints": [
                    {
                        "name": "recognize",
                        "method": "POST",
                        "url": "/api/recognize",
                        "description": "识别图像内容"
                    }
                ]
            }
        }
        
        # Test _find_suitable_agents for text task
        text_suitable = self.task_planner._find_suitable_agents("text_analysis", "分析这段文本的情感倾向")
        self.assertEqual(len(text_suitable), 1)
        self.assertEqual(text_suitable[0]["name"], "text_agent")
        
        # Test _find_suitable_agents for image task
        image_suitable = self.task_planner._find_suitable_agents("image_processing", "识别这张图片中的物体")
        self.assertEqual(len(image_suitable), 1)
        self.assertEqual(image_suitable[0]["name"], "image_agent")
    
    def test_build_execution_steps(self):
        """
        Test _build_execution_steps method - build execution steps
        """
        # Test with a mock agent
        mock_agent = {
            "name": "test_agent",
            "url": "http://test-agent:8000",
            "endpoints": [
                {
                    "name": "test_endpoint",
                    "method": "POST",
                    "url": "/api/test",
                    "description": "Test endpoint",
                    "parameters": [
                        {
                            "name": "text",
                            "type": "string",
                            "required": True,
                            "description": "Test text"
                        }
                    ]
                }
            ]
        }
        
        # Test _build_execution_steps
        steps = self.task_planner._build_execution_steps(mock_agent, "test task description")
        
        # Verify results
        self.assertEqual(len(steps), 1)
        self.assertEqual(steps[0]["agent"], "test_agent")
        self.assertEqual(steps[0]["agent_url"], "http://test-agent:8000")
        self.assertEqual(steps[0]["endpoint"], "/api/test")
        self.assertEqual(steps[0]["method"], "POST")
        self.assertEqual(steps[0]["params"]["text"], "test task description")
    
    def test_prepare_params(self):
        """
        Test _prepare_params method - prepare parameters for execution
        """
        # Test with different parameter types
        endpoint = {
            "name": "test_endpoint",
            "method": "POST",
            "url": "/api/test",
            "description": "Test endpoint",
            "parameters": [
                {
                    "name": "text",
                    "type": "string",
                    "required": True,
                    "description": "Test text"
                },
                {
                    "name": "options",
                    "type": "object",
                    "required": False,
                    "description": "Test options"
                },
                {
                    "name": "count",
                    "type": "number",
                    "required": False,
                    "description": "Test count"
                }
            ]
        }
        
        # Test _prepare_params
        params = self.task_planner._prepare_params(endpoint, "test task description")
        
        # Verify results
        self.assertEqual(params["text"], "test task description")
        self.assertEqual(params["options"], {})
        self.assertEqual(params["count"], 0)

if __name__ == '__main__':
    unittest.main()
