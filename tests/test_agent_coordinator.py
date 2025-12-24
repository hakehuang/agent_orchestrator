import unittest
from unittest.mock import patch, MagicMock
from agent_orchestrator import AgentCoordinator

class TestAgentCoordinator(unittest.TestCase):
    """
    Test cases for AgentCoordinator class
    """
    
    def setUp(self):
        """
        Set up test environment
        """
        self.coordinator = AgentCoordinator(
            registry_url=None,
            context_threshold=500
        )
    
    def test_initialization(self):
        """
        Test AgentCoordinator initialization
        """
        self.assertIsNotNone(self.coordinator.trace_manager)
        self.assertIsNotNone(self.coordinator.agent_discoverer)
        self.assertIsNotNone(self.coordinator.task_splitter)
        self.assertIsNotNone(self.coordinator.task_planner)
        self.assertIsNotNone(self.coordinator.execution_engine)
    
    @patch('agent_orchestrator.agent_coordinator.AgentDiscoverer.discover_agents')
    def test_initialize_agents(self, mock_discover_agents):
        """
        Test initialize_agents method
        """
        # Set up mock
        mock_discover_agents.return_value = []
        
        # Test with registry_url
        coordinator = AgentCoordinator(
            registry_url="http://test-registry:8000/agents",
            context_threshold=500
        )
        
        # Verify discover_agents was called
        mock_discover_agents.assert_called_once_with("http://test-registry:8000/agents")
    
    def test_process_task(self):
        """
        Test process_task method with simple task
        """
        # Mock the necessary components
        self.coordinator.task_planner.generate_plan = MagicMock(return_value={
            "type": "single",
            "task_description": "test task",
            "agent": {"name": "test_agent", "url": "http://test-agent:8000"},
            "steps": [
                {
                    "agent": "test_agent",
                    "agent_url": "http://test-agent:8000",
                    "endpoint": "/api/test",
                    "method": "POST",
                    "params": {"text": "test task"}
                }
            ]
        })
        
        self.coordinator.execution_engine.execute_plan = MagicMock(return_value={
            "status": "success",
            "result": "test result",
            "trace_id": "test-trace-id"
        })
        
        # Test process_task
        result = self.coordinator.process_task("test task")
        
        # Verify results
        self.assertEqual(result["status"], "success")
        self.assertEqual(result["result"], "test result")
        self.assertIn("trace_id", result)
    
    def test_get_available_agents(self):
        """
        Test get_available_agents method
        """
        # Mock agent cache
        mock_agents = {
            "http://test-agent:8000": {"name": "test_agent", "description": "Test Agent"}
        }
        self.coordinator.agent_discoverer.agent_cache = mock_agents
        
        # Test get_available_agents
        agents = self.coordinator.get_available_agents()
        
        # Verify results
        self.assertEqual(len(agents), 1)
        self.assertIn("http://test-agent:8000", agents)
        self.assertEqual(agents["http://test-agent:8000"]["name"], "test_agent")
    
    @patch('builtins.open', unittest.mock.mock_open(read_data='{"registered_agents": [{"url": "http://test-agent:8000", "name": "test_agent", "description": "Test Agent", "endpoints": []}]}'))
    def test_register_agents_from_config(self, mock_file):
        """
        Test register_agents_from_config method
        """
        # Create coordinator with config file
        coordinator = AgentCoordinator(
            registry_url=None,
            context_threshold=500,
            config_file="test_config.json"
        )
        
        # Verify agent was registered
        agents = coordinator.get_available_agents()
        self.assertEqual(len(agents), 1)
        self.assertIn("http://test-agent:8000", agents)
        self.assertEqual(agents["http://test-agent:8000"]["name"], "test_agent")

if __name__ == '__main__':
    unittest.main()
