import unittest
from unittest.mock import patch, MagicMock
from agent_orchestrator.agent_discoverer import AgentDiscoverer

class TestAgentDiscoverer(unittest.TestCase):
    """
    Test cases for AgentDiscoverer class - automatic agent discovery feature
    """
    
    def setUp(self):
        """
        Set up test environment
        """
        self.agent_discoverer = AgentDiscoverer()
    
    @patch('agent_orchestrator.agent_discoverer.requests.get')
    def test_discover_agents_from_registry(self, mock_get):
        """
        Test discover_agents method - automatic agent discovery from registry
        """
        # Set up mock response
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = [
            {
                "name": "test_agent_1",
                "description": "Test Agent 1",
                "url": "http://test-agent-1:8000",
                "endpoints": [
                    {
                        "name": "test_endpoint",
                        "method": "POST",
                        "url": "/api/test",
                        "description": "Test endpoint"
                    }
                ]
            },
            {
                "name": "test_agent_2",
                "description": "Test Agent 2",
                "url": "http://test-agent-2:8000",
                "endpoints": [
                    {
                        "name": "test_endpoint",
                        "method": "POST",
                        "url": "/api/test",
                        "description": "Test endpoint"
                    }
                ]
            }
        ]
        mock_get.return_value = mock_response
        
        # Test discover_agents from registry
        agents = self.agent_discoverer.discover_agents("http://test-registry:8000/agents")
        
        # Verify results
        self.assertEqual(len(agents), 2)
        self.assertEqual(len(self.agent_discoverer.agent_cache), 2)
        self.assertIn("http://test-agent-1:8000", self.agent_discoverer.agent_cache)
        self.assertIn("http://test-agent-2:8000", self.agent_discoverer.agent_cache)
    
    @patch('agent_orchestrator.agent_discoverer.requests.get')
    def test_get_agent_metadata(self, mock_get):
        """
        Test get_agent_metadata method - understand agent capabilities
        """
        # Set up mock response for metadata endpoint
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "name": "test_agent",
            "description": "Test Agent",
            "url": "http://test-agent:8000",
            "endpoints": [
                {
                    "name": "test_endpoint",
                    "method": "POST",
                    "url": "/api/test",
                    "description": "Test endpoint"
                }
            ]
        }
        mock_get.return_value = mock_response
        
        # Test get_agent_metadata
        metadata = self.agent_discoverer.get_agent_metadata("http://test-agent:8000")
        
        # Verify results
        self.assertIsNotNone(metadata)
        self.assertEqual(metadata["name"], "test_agent")
        self.assertEqual(len(metadata["endpoints"]), 1)
        self.assertEqual(metadata["endpoints"][0]["name"], "test_endpoint")
    
    def test_search_agents_by_capability(self):
        """
        Test search_agents_by_capability method - understand agent capabilities
        """
        # Add mock agents to cache
        self.agent_discoverer.agent_cache = {
            "http://test-agent-1:8000": {
                "name": "test_agent_1",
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
            "http://test-agent-2:8000": {
                "name": "test_agent_2",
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
        
        # Test search by capability
        text_agents = self.agent_discoverer.search_agents_by_capability("分析")
        image_agents = self.agent_discoverer.search_agents_by_capability("图像")
        
        # Verify results
        self.assertEqual(len(text_agents), 1)
        self.assertEqual(text_agents[0]["name"], "test_agent_1")
        self.assertEqual(len(image_agents), 1)
        self.assertEqual(image_agents[0]["name"], "test_agent_2")
    
    def test_validate_metadata(self):
        """
        Test _validate_metadata method - validate agent metadata
        """
        # Test with valid metadata
        valid_metadata = {
            "name": "test_agent",
            "description": "Test Agent",
            "endpoints": [
                {
                    "name": "test_endpoint",
                    "method": "POST",
                    "url": "/api/test",
                    "description": "Test endpoint"
                }
            ]
        }
        
        # Test with invalid metadata (missing name)
        invalid_metadata = {
            "description": "Test Agent without name",
            "endpoints": []
        }
        
        # Verify results
        self.assertTrue(self.agent_discoverer._validate_metadata(valid_metadata))
        self.assertFalse(self.agent_discoverer._validate_metadata(invalid_metadata))

if __name__ == '__main__':
    unittest.main()
