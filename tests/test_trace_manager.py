import unittest
from agent_orchestrator.trace_manager import TraceManager

class TestTraceManager(unittest.TestCase):
    """
    Test cases for TraceManager class - complete tracing system feature
    """
    
    def setUp(self):
        """
        Set up test environment
        """
        self.trace_manager = TraceManager()
    
    def test_generate_trace_id(self):
        """
        Test generate_trace_id method - generate unique trace ID
        """
        # Generate trace IDs
        trace_id1 = self.trace_manager.generate_trace_id()
        trace_id2 = self.trace_manager.generate_trace_id()
        
        # Verify results
        self.assertIsNotNone(trace_id1)
        self.assertIsNotNone(trace_id2)
        self.assertNotEqual(trace_id1, trace_id2, "Generated trace IDs should be unique")
    
    def test_log_execution_step(self):
        """
        Test log_execution_step method - log execution steps
        """
        # Generate a trace ID
        trace_id = self.trace_manager.generate_trace_id()
        
        # Log some execution steps
        self.trace_manager.log_execution_step(
            trace_id, "TASK_START", {"task_description": "test task"}
        )
        self.trace_manager.log_execution_step(
            trace_id, "AGENT_CALL", {"agent": "test_agent", "endpoint": "/api/test"}
        )
        self.trace_manager.log_execution_step(
            trace_id, "TASK_COMPLETE", {"result": "test result"}
        )
        
        # Get trace history
        history = self.trace_manager.get_trace_history(trace_id)
        
        # Verify results
        self.assertEqual(len(history), 3, "Should have 3 execution steps logged")
        self.assertEqual(history[0]["step_type"], "TASK_START")
        self.assertEqual(history[1]["step_type"], "AGENT_CALL")
        self.assertEqual(history[2]["step_type"], "TASK_COMPLETE")
    
    def test_get_trace_history(self):
        """
        Test get_trace_history method - get execution history
        """
        # Generate a trace ID
        trace_id = self.trace_manager.generate_trace_id()
        
        # Log a step
        self.trace_manager.log_execution_step(
            trace_id, "TASK_START", {"task_description": "test task"}
        )
        
        # Get trace history
        history = self.trace_manager.get_trace_history(trace_id)
        
        # Verify results
        self.assertEqual(len(history), 1, "Should have 1 execution step logged")
        self.assertEqual(history[0]["details"]["task_description"], "test task")
        
        # Test with non-existent trace ID
        non_existent_history = self.trace_manager.get_trace_history("non-existent-trace-id")
        self.assertEqual(len(non_existent_history), 0, "Should return empty list for non-existent trace ID")
    
    def test_get_trace_summary(self):
        """
        Test get_trace_summary method - get execution summary
        """
        # Generate a trace ID
        trace_id = self.trace_manager.generate_trace_id()
        
        # Log some execution steps
        self.trace_manager.log_execution_step(
            trace_id, "TASK_START", {"task_description": "test task"}
        )
        self.trace_manager.log_execution_step(
            trace_id, "AGENT_CALL", {"agent": "test_agent", "endpoint": "/api/test"}
        )
        self.trace_manager.log_execution_step(
            trace_id, "TASK_COMPLETE", {"result": "test result"}
        )
        
        # Get trace summary
        summary = self.trace_manager.get_trace_summary(trace_id)
        
        # Verify results
        self.assertEqual(summary["trace_id"], trace_id)
        self.assertEqual(summary["status"], "success")
        self.assertEqual(summary["total_steps"], 3)
        self.assertEqual(summary["step_counts"]["TASK_START"], 1)
        self.assertEqual(summary["step_counts"]["AGENT_CALL"], 1)
        self.assertEqual(summary["step_counts"]["TASK_COMPLETE"], 1)
        
        # Test with error
        error_trace_id = self.trace_manager.generate_trace_id()
        self.trace_manager.log_execution_step(
            error_trace_id, "TASK_START", {"task_description": "test task"}
        )
        self.trace_manager.log_execution_step(
            error_trace_id, "EXECUTION_ERROR", {"error": "test error"}
        )
        
        error_summary = self.trace_manager.get_trace_summary(error_trace_id)
        self.assertEqual(error_summary["status"], "error")
    
    def test_search_traces(self):
        """
        Test search_traces method - search traces by criteria
        """
        # Generate trace IDs and log steps
        trace_id1 = self.trace_manager.generate_trace_id()
        self.trace_manager.log_execution_step(
            trace_id1, "TASK_START", {"task_description": "test task 1"}
        )
        self.trace_manager.log_execution_step(
            trace_id1, "TASK_COMPLETE", {"result": "test result 1"}
        )
        
        trace_id2 = self.trace_manager.generate_trace_id()
        self.trace_manager.log_execution_step(
            trace_id2, "TASK_START", {"task_description": "test task 2"}
        )
        self.trace_manager.log_execution_step(
            trace_id2, "EXECUTION_ERROR", {"error": "test error"}
        )
        
        # Search for successful traces
        success_traces = self.trace_manager.search_traces({"has_errors": False})
        self.assertEqual(len(success_traces), 1, "Should have 1 successful trace")
        
        # Search for traces with errors
        error_traces = self.trace_manager.search_traces({"has_errors": True})
        self.assertEqual(len(error_traces), 1, "Should have 1 trace with error")
        
        # Search by step type
        task_start_traces = self.trace_manager.search_traces({"step_type": "TASK_START"})
        self.assertEqual(len(task_start_traces), 2, "Should have 2 traces with TASK_START step")
    
    def test_cleanup_old_traces(self):
        """
        Test cleanup_old_traces method - clean up old trace records
        """
        # Generate a trace ID
        trace_id = self.trace_manager.generate_trace_id()
        
        # Log a step
        self.trace_manager.log_execution_step(
            trace_id, "TASK_START", {"task_description": "test task"}
        )
        
        # Clean up old traces (using a very short max_age to ensure cleanup)
        self.trace_manager.cleanup_old_traces(max_age=0)
        
        # Verify trace history was cleaned up
        history = self.trace_manager.get_trace_history(trace_id)
        self.assertEqual(len(history), 0, "Trace history should be cleaned up")

if __name__ == '__main__':
    unittest.main()
