import unittest
from unittest.mock import patch, MagicMock
from agent_orchestrator.execution_engine import ExecutionEngine
from agent_orchestrator.agent_discoverer import AgentDiscoverer
from agent_orchestrator.trace_manager import TraceManager

class TestExecutionEngine(unittest.TestCase):
    """
    Test cases for ExecutionEngine class - parallel execution feature
    """
    
    def setUp(self):
        """
        Set up test environment
        """
        self.agent_discoverer = AgentDiscoverer()
        self.trace_manager = TraceManager()
        self.execution_engine = ExecutionEngine(self.agent_discoverer, self.trace_manager)
    
    @patch('agent_orchestrator.execution_engine.requests.request')
    def test_execute_plan_single_step(self, mock_request):
        """
        Test execute_plan method with single step
        """
        # Set up mock response
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"result": "test result"}
        mock_request.return_value = mock_response
        
        # Test execute_plan with single step
        plan = {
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
        }
        
        result = self.execution_engine.execute_plan(plan, "test-trace-id")
        
        # Verify results
        self.assertEqual(result["status"], "success")
        self.assertEqual(result["result"], {"result": "test result"})
    
    @patch('agent_orchestrator.execution_engine.requests.request')
    def test_execute_plan_parallel(self, mock_request):
        """
        Test execute_plan method with parallel execution
        """
        # Set up mock response
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"result": "test result"}
        mock_request.return_value = mock_response
        
        # Test execute_plan with multiple steps (should be executed in parallel)
        plan = {
            "type": "parallel",
            "task_description": "test parallel task",
            "steps": [
                {
                    "agent": "test_agent_1",
                    "agent_url": "http://test-agent-1:8000",
                    "endpoint": "/api/test",
                    "method": "POST",
                    "params": {"text": "test task 1"}
                },
                {
                    "agent": "test_agent_2",
                    "agent_url": "http://test-agent-2:8000",
                    "endpoint": "/api/test",
                    "method": "POST",
                    "params": {"text": "test task 2"}
                },
                {
                    "agent": "test_agent_3",
                    "agent_url": "http://test-agent-3:8000",
                    "endpoint": "/api/test",
                    "method": "POST",
                    "params": {"text": "test task 3"}
                }
            ]
        }
        
        result = self.execution_engine.execute_plan(plan, "test-trace-id")
        
        # Verify results
        self.assertEqual(result["status"], "success")
        self.assertEqual(len(result["results"]), 3, "Should have results for all parallel steps")
        self.assertEqual(mock_request.call_count, 3, "Should have made 3 requests for parallel steps")
    
    @patch('agent_orchestrator.execution_engine.requests.request')
    def test_execute_plan_failure(self, mock_request):
        """
        Test execute_plan method with failed request
        """
        # Set up mock response for failure
        mock_response = MagicMock()
        mock_response.status_code = 500
        mock_response.raise_for_status.side_effect = Exception("Internal Server Error")
        mock_request.return_value = mock_response
        
        # Test execute_plan with failing step
        plan = {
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
        }
        
        result = self.execution_engine.execute_plan(plan, "test-trace-id")
        
        # Verify results
        self.assertEqual(result["status"], "error")
        self.assertIn("error", result["message"].lower())
    

    
    def test_aggregate_results(self):
        """
        Test aggregate_results method - result aggregation feature
        """
        # Test with all successful results
        successful_results = [
            {
                "status": "success",
                "agent": "test_agent_1",
                "result": {"content": "result 1"}
            },
            {
                "status": "success",
                "agent": "test_agent_2",
                "result": {"content": "result 2"}
            },
            {
                "status": "success",
                "agent": "test_agent_3",
                "result": {"content": "result 3"}
            }
        ]
        
        aggregated = self.execution_engine.aggregate_results(successful_results)
        
        # Verify results
        self.assertEqual(aggregated["status"], "success")
        self.assertEqual(aggregated["total_tasks"], 3)
        self.assertEqual(len(aggregated["results"]), 3)
        self.assertEqual(aggregated["merged_result"]["content"], "result 1\nresult 2\nresult 3")
        
        # Test with partial errors
        partial_error_results = [
            {
                "status": "success",
                "agent": "test_agent_1",
                "result": {"content": "result 1"}
            },
            {
                "status": "error",
                "agent": "test_agent_2",
                "message": "error occurred"
            }
        ]
        
        aggregated_error = self.execution_engine.aggregate_results(partial_error_results)
        
        # Verify results
        self.assertEqual(aggregated_error["status"], "partial_error")
        self.assertIn("Some tasks failed", aggregated_error["message"])
        self.assertEqual(len(aggregated_error["errors"]), 1)
        self.assertEqual(len(aggregated_error["results"]), 2)
    
    def test_execute_parallel_tasks(self):
        """
        Test execute_parallel_tasks method - parallel execution feature
        """
        # Mock the call_agent method
        self.execution_engine.call_agent = MagicMock(return_value={
            "status": "success",
            "result": "test result"
        })
        
        # Test with multiple tasks
        tasks = [
            {
                "agent_url": "http://test-agent-1:8000",
                "endpoint": "/api/test",
                "params": {"text": "task 1"}
            },
            {
                "agent_url": "http://test-agent-2:8000",
                "endpoint": "/api/test",
                "params": {"text": "task 2"}
            },
            {
                "agent_url": "http://test-agent-3:8000",
                "endpoint": "/api/test",
                "params": {"text": "task 3"}
            }
        ]
        
        results = self.execution_engine.execute_parallel_tasks(tasks, "test-trace-id")
        
        # Verify results
        self.assertEqual(len(results), 3, "Should have results for all parallel tasks")
        self.assertEqual(self.execution_engine.call_agent.call_count, 3, "Should have called call_agent 3 times")

if __name__ == '__main__':
    unittest.main()
