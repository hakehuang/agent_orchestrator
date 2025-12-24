import logging
from typing import List, Dict, Any, Tuple
import re
import nltk
from nltk.tokenize import sent_tokenize, word_tokenize
from nltk.corpus import stopwords

logger = logging.getLogger(__name__)

# Try to download NLTK resources, use simple tokenization method if failed
# 尝试下载NLTK资源，如果失败则使用简单的分词方法
try:
    nltk.download('punkt', quiet=True)
    nltk.download('stopwords', quiet=True)
    NLTK_AVAILABLE = True
except Exception:
    logger.warning("Failed to download NLTK resources, will use simple tokenization method (NLTK资源下载失败，将使用简单的分词方法)")
    NLTK_AVAILABLE = False

class TaskSplitter:
    """
    Split tasks into subtasks when context exceeds threshold
    当上下文超过阈值时，将任务分解为子任务
    """
    
    def __init__(self, context_threshold: int = 1000):
        """
        Initialize Task Splitter
        初始化任务分解器
        
        Args:
            context_threshold: Context size threshold
            context_threshold: 上下文大小阈值
        """
        self.context_threshold = context_threshold
    
    def should_split(self, task_description: str) -> bool:
        """
        Determine if task needs splitting
        判断是否需要分解任务
        
        Args:
            task_description: Task description
            task_description: 任务描述
            
        Returns:
            True if task needs splitting
            如果需要分解则返回True
        """
        # Simple implementation: based on character count
        # 简单实现：基于字符数
        context_size = len(task_description)
        should_split = context_size > self.context_threshold
        
        logger.debug(f"Task context size: {context_size}, threshold: {self.context_threshold}, needs splitting: {should_split}")
        logger.debug(f"任务上下文大小: {context_size}, 阈值: {self.context_threshold}, 是否需要分解: {should_split}")
        
        return should_split
    
    def split_task(self, task_description: str) -> List[str]:
        """
        Split task into subtasks
        将任务分解为子任务
        
        Args:
            task_description: Task description
            task_description: 任务描述
            
        Returns:
            List of subtasks
            子任务列表
        """
        logger.info(f"Split task: {task_description[:100]}...")
        logger.info(f"分解任务: {task_description[:100]}...")
        
        # Check if splitting is needed
        # 检查是否需要分解
        if not self.should_split(task_description):
            logger.debug("Task does not need splitting")
            logger.debug("任务不需要分解")
            return [task_description]
        
        # First try to split by paragraph
        # 首先尝试按段落分解
        paragraphs = self._split_by_paragraph(task_description)
        if len(paragraphs) > 1:
            logger.debug(f"Split into {len(paragraphs)} subtasks by paragraph")
            logger.debug(f"按段落分解为 {len(paragraphs)} 个子任务")
            return self._validate_and_adjust_subtasks(paragraphs, task_description)
        
        # If no obvious paragraphs, try to split by sentence
        # 如果没有明显的段落，尝试按句子分解
        sentences = self._split_by_sentence(task_description)
        if len(sentences) > 1:
            logger.debug(f"Split into {len(sentences)} sentences")
            logger.debug(f"按句子分解为 {len(sentences)} 个句子")
            # Combine sentences into subtasks
            # 将句子组合成子任务
            subtasks = self._combine_sentences_into_subtasks(sentences)
            logger.debug(f"Combined into {len(subtasks)} subtasks")
            logger.debug(f"组合成 {len(subtasks)} 个子任务")
            return self._validate_and_adjust_subtasks(subtasks, task_description)
        
        # If still cannot split, use keyword splitting
        # 如果仍然无法分解，使用关键词分解
        logger.debug("Use keyword splitting")
        logger.debug("使用关键词分解")
        subtasks = self._split_by_keywords(task_description)
        return self._validate_and_adjust_subtasks(subtasks, task_description)
    
    def _split_by_paragraph(self, text: str) -> List[str]:
        """
        Split text by paragraph
        按段落分解文本
        
        Args:
            text: Text to split
            text: 要分解的文本
            
        Returns:
            List of paragraphs
            段落列表
        """
        # Split by double newlines, remove empty lines
        # 按换行符分割，去除空行
        paragraphs = [p.strip() for p in re.split(r'\n\s*\n', text) if p.strip()]
        return paragraphs
    
    def _split_by_sentence(self, text: str) -> List[str]:
        """
        Split text by sentence
        按句子分解文本
        
        Args:
            text: Text to split
            text: 要分解的文本
            
        Returns:
            List of sentences
            句子列表
        """
        if NLTK_AVAILABLE:
            try:
                # Use NLTK for sentence splitting
                # 使用NLTK进行句子分割
                sentences = sent_tokenize(text)
                return [s.strip() for s in sentences if s.strip()]
            except Exception:
                logger.warning("NLTK sentence splitting failed, using simple splitting")
                logger.warning("NLTK句子分割失败，使用简单分割")
        
        # Simple implementation: split by periods, question marks, exclamation marks
        # 简单实现：按句号、问号、感叹号分割
        sentences = re.split(r'[。！？.!?]\s*', text)
        return [s.strip() for s in sentences if s.strip()]
    
    def _combine_sentences_into_subtasks(self, sentences: List[str]) -> List[str]:
        """
        Combine sentences into subtasks
        将句子组合成子任务
        
        Args:
            sentences: List of sentences
            sentences: 句子列表
            
        Returns:
            List of subtasks
            子任务列表
        """
        subtasks = []
        current_subtask = ""
        
        for sentence in sentences:
            # If current subtask plus new sentence does not exceed threshold, add to current subtask
            # 如果当前子任务加上新句子不超过阈值，则添加到当前子任务
            if len(current_subtask) + len(sentence) + 1 <= self.context_threshold:
                if current_subtask:
                    current_subtask += " " + sentence
                else:
                    current_subtask = sentence
            else:
                # If current subtask is not empty, add to results
                # 如果当前子任务不为空，添加到结果中
                if current_subtask:
                    subtasks.append(current_subtask)
                # Start new subtask
                # 开始新的子任务
                current_subtask = sentence
        
        # Add the last subtask
        # 添加最后一个子任务
        if current_subtask:
            subtasks.append(current_subtask)
        
        return subtasks
    
    def _split_by_keywords(self, text: str) -> List[str]:
        """
        Split text using keywords
        使用关键词分解文本
        
        Args:
            text: Text to split
            text: 要分解的文本
            
        Returns:
            List of subtasks
            子任务列表
        """
        # Define some common task splitting keywords
        # 定义一些常见的任务分解关键词
        split_keywords = [
            "首先", "其次", "然后", "接着", "最后",
            "第一", "第二", "第三", "第四", "第五",
            "一方面", "另一方面",
            "此外", "另外", "再者",
            "1.", "2.", "3.", "4.", "5.",
            "(1)", "(2)", "(3)", "(4)", "(5)"
        ]
        
        # Add special markers for keywords to facilitate subsequent splitting
        # 为关键词添加特殊标记，以便后续分割
        marked_text = text
        for keyword in split_keywords:
            marked_text = marked_text.replace(keyword, f"\nSPLIT_HERE\n{keyword}")
        
        # Split text by markers
        # 按标记分割文本
        parts = re.split(r'\nSPLIT_HERE\n', marked_text)
        subtasks = [p.strip() for p in parts if p.strip()]
        
        # If only one part after splitting, use more aggressive method
        # 如果分割后只有一个部分，使用更激进的方法
        if len(subtasks) <= 1:
            # Try to split by commas
            # 尝试按逗号分割
            parts = re.split(r'，\s*', text)
            subtasks = []
            current = ""
            
            for part in parts:
                if len(current) + len(part) + 1 <= self.context_threshold:
                    if current:
                        current += "，" + part
                    else:
                        current = part
                else:
                    if current:
                        subtasks.append(current)
                    current = part
            
            if current:
                subtasks.append(current)
        
        return subtasks
    
    def _validate_and_adjust_subtasks(self, subtasks: List[str], original_task: str) -> List[str]:
        """
        Validate and adjust subtasks
        验证并调整子任务
        
        Args:
            subtasks: List of subtasks
            subtasks: 子任务列表
            original_task: Original task
            original_task: 原始任务
            
        Returns:
            Adjusted list of subtasks
            调整后的子任务列表
        """
        # Check number of subtasks
        # 检查子任务数量
        if len(subtasks) <= 1:
            logger.debug("Insufficient number of subtasks, using recursive splitting")
            logger.debug("子任务数量不足，使用递归分解")
            # If only one subtask and still exceeds threshold, recursively split
            # 如果只有一个子任务且仍然超过阈值，递归分解
            if len(subtasks[0]) > self.context_threshold:
                # Lower threshold, continue splitting
                # 降低阈值，继续分解
                original_threshold = self.context_threshold
                self.context_threshold = max(self.context_threshold // 2, 100)
                try:
                    return self.split_task(subtasks[0])
                finally:
                    # Restore original threshold
                    # 恢复原始阈值
                    self.context_threshold = original_threshold
        
        # Add context information to each subtask
        # 为每个子任务添加上下文信息
        adjusted_subtasks = []
        for i, subtask in enumerate(subtasks):
            # Add task sequence number and total count
            # 添加任务序号和总数
            context = f"This is part {i+1}/{len(subtasks)} of the task. "
            context += f"这是任务的第 {i+1}/{len(subtasks)} 部分。"
            # If it's the first task, add the beginning of the original task as context
            # 如果是第一个任务，添加原始任务的开头作为上下文
            if i == 0:
                context += f" Original task: {original_task[:200]}..."
                context += f" 原始任务: {original_task[:200]}..."
            # If it's not the first task, add the end of the previous task as context
            # 如果不是第一个任务，添加前一个任务的结尾作为上下文
            elif i > 0:
                context += f" Previous part content: {subtasks[i-1][-100:]}..."
                context += f" 上一部分内容: {subtasks[i-1][-100:]}..."
            
            adjusted_subtask = f"{context} Please process: {subtask}"
            adjusted_subtask += f" 请处理: {subtask}"
            adjusted_subtasks.append(adjusted_subtask)
        
        return adjusted_subtasks