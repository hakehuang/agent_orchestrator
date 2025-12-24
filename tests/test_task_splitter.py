import unittest
from agent_orchestrator.task_splitter import TaskSplitter

class TestTaskSplitter(unittest.TestCase):
    """
    Test cases for TaskSplitter class - task automatic decomposition feature
    """
    
    def setUp(self):
        """
        Set up test environment
        """
        self.splitter = TaskSplitter(context_threshold=100)
    
    def test_split_task(self):
        """
        Test split_task method - automatic task decomposition
        """
        # Test with a complex task that exceeds the threshold
        complex_task = """
        This is a very long task description that exceeds the context threshold. 
        It needs to be split into multiple sub-tasks for better processing. 
        Each sub-task should have a manageable size. 
        The task splitter should automatically divide this task into smaller parts.
        This ensures that each part can be processed efficiently by the available agents.
        """
        
        # Test split_task
        sub_tasks = self.splitter.split_task(complex_task)
        
        # Verify results
        self.assertGreater(len(sub_tasks), 1, "Complex task should be split into multiple sub-tasks")
        
        # Check that each sub-task is within the context threshold
        for i, sub_task in enumerate(sub_tasks):
            self.assertLessEqual(len(sub_task), self.splitter.context_threshold, 
                               f"Sub-task {i} should be within the context threshold")
    
    def test_no_split_needed(self):
        """
        Test split_task method - no split needed for small tasks
        """
        # Test with a simple task that doesn't exceed the threshold
        simple_task = "This is a simple task that doesn't need splitting."
        
        # Test split_task
        sub_tasks = self.splitter.split_task(simple_task)
        
        # Verify results - should return a list with one element (the original task)
        self.assertEqual(len(sub_tasks), 1, "Simple task should not be split")
        self.assertEqual(sub_tasks[0], simple_task, "Sub-task should be the same as original task")
    
    def test_estimate_context_size(self):
        """
        Test estimate_context_size method
        """
        # Test with different task descriptions
        task1 = "Simple task"
        task2 = """
        This is a much longer task that should have a larger context size.
        It contains multiple sentences and paragraphs.
        """
        
        # Test estimate_context_size
        size1 = self.splitter.estimate_context_size(task1)
        size2 = self.splitter.estimate_context_size(task2)
        
        # Verify results
        self.assertGreater(size2, size1, "Longer task should have larger context size")
        self.assertGreater(size1, 0, "Context size should be greater than 0")
    
    def test_should_split_task(self):
        """
        Test should_split_task method
        """
        # Test with tasks of different sizes
        small_task = "Small task"
        large_task = "X" * (self.splitter.context_threshold + 1)  # Exceeds threshold
        
        # Test should_split_task
        self.assertFalse(self.splitter.should_split_task(small_task), "Small task should not need splitting")
        self.assertTrue(self.splitter.should_split_task(large_task), "Large task should need splitting")
    
    def test_get_subtask_count(self):
        """
        Test get_subtask_count method
        """
        # Test with tasks of different sizes
        task1 = "Small task"
        task2 = "X" * (self.splitter.context_threshold + 1)  # Exceeds threshold by 1
        task3 = "X" * (self.splitter.context_threshold * 2 + 1)  # Exceeds threshold by more than double
        
        # Test get_subtask_count
        count1 = self.splitter.get_subtask_count(task1)
        count2 = self.splitter.get_subtask_count(task2)
        count3 = self.splitter.get_subtask_count(task3)
        
        # Verify results
        self.assertEqual(count1, 1, "Small task should be 1 subtask")
        self.assertEqual(count2, 2, "Task exceeding threshold by 1 should be 2 subtasks")
        self.assertEqual(count3, 3, "Task exceeding threshold by double should be 3 subtasks")

if __name__ == '__main__':
    unittest.main()
