import logging
from typing import List, Dict, Any, Tuple
import re
import nltk
from nltk.tokenize import sent_tokenize, word_tokenize
from nltk.corpus import stopwords

logger = logging.getLogger(__name__)

# 尝试下载NLTK资源，如果失败则使用简单的分词方法
try:
    nltk.download('punkt', quiet=True)
    nltk.download('stopwords', quiet=True)
    NLTK_AVAILABLE = True
except Exception:
    logger.warning("NLTK资源下载失败，将使用简单的分词方法")
    NLTK_AVAILABLE = False

class TaskSplitter:
    """
    当上下文超过阈值时，将任务分解为子任务
    """
    
    def __init__(self, context_threshold: int = 1000):
        """
        初始化任务分解器
        
        Args:
            context_threshold: 上下文大小阈值
        """
        self.context_threshold = context_threshold
    
    def should_split(self, task_description: str) -> bool:
        """
        判断是否需要分解任务
        
        Args:
            task_description: 任务描述
            
        Returns:
            如果需要分解则返回True
        """
        # 简单实现：基于字符数
        context_size = len(task_description)
        should_split = context_size > self.context_threshold
        
        logger.debug(f"任务上下文大小: {context_size}, 阈值: {self.context_threshold}, 是否需要分解: {should_split}")
        
        return should_split
    
    def split_task(self, task_description: str) -> List[str]:
        """
        将任务分解为子任务
        
        Args:
            task_description: 任务描述
            
        Returns:
            子任务列表
        """
        logger.info(f"分解任务: {task_description[:100]}...")
        
        # 检查是否需要分解
        if not self.should_split(task_description):
            logger.debug("任务不需要分解")
            return [task_description]
        
        # 首先尝试按段落分解
        paragraphs = self._split_by_paragraph(task_description)
        if len(paragraphs) > 1:
            logger.debug(f"按段落分解为 {len(paragraphs)} 个子任务")
            return self._validate_and_adjust_subtasks(paragraphs, task_description)
        
        # 如果没有明显的段落，尝试按句子分解
        sentences = self._split_by_sentence(task_description)
        if len(sentences) > 1:
            logger.debug(f"按句子分解为 {len(sentences)} 个句子")
            # 将句子组合成子任务
            subtasks = self._combine_sentences_into_subtasks(sentences)
            logger.debug(f"组合成 {len(subtasks)} 个子任务")
            return self._validate_and_adjust_subtasks(subtasks, task_description)
        
        # 如果仍然无法分解，使用关键词分解
        logger.debug("使用关键词分解")
        subtasks = self._split_by_keywords(task_description)
        return self._validate_and_adjust_subtasks(subtasks, task_description)
    
    def _split_by_paragraph(self, text: str) -> List[str]:
        """
        按段落分解文本
        
        Args:
            text: 要分解的文本
            
        Returns:
            段落列表
        """
        # 按换行符分割，去除空行
        paragraphs = [p.strip() for p in re.split(r'\n\s*\n', text) if p.strip()]
        return paragraphs
    
    def _split_by_sentence(self, text: str) -> List[str]:
        """
        按句子分解文本
        
        Args:
            text: 要分解的文本
            
        Returns:
            句子列表
        """
        if NLTK_AVAILABLE:
            try:
                # 使用NLTK进行句子分割
                sentences = sent_tokenize(text)
                return [s.strip() for s in sentences if s.strip()]
            except Exception:
                logger.warning("NLTK句子分割失败，使用简单分割")
        
        # 简单实现：按句号、问号、感叹号分割
        sentences = re.split(r'[。！？.!?]\s*', text)
        return [s.strip() for s in sentences if s.strip()]
    
    def _combine_sentences_into_subtasks(self, sentences: List[str]) -> List[str]:
        """
        将句子组合成子任务
        
        Args:
            sentences: 句子列表
            
        Returns:
            子任务列表
        """
        subtasks = []
        current_subtask = ""
        
        for sentence in sentences:
            # 如果当前子任务加上新句子不超过阈值，则添加到当前子任务
            if len(current_subtask) + len(sentence) + 1 <= self.context_threshold:
                if current_subtask:
                    current_subtask += " " + sentence
                else:
                    current_subtask = sentence
            else:
                # 如果当前子任务不为空，添加到结果中
                if current_subtask:
                    subtasks.append(current_subtask)
                # 开始新的子任务
                current_subtask = sentence
        
        # 添加最后一个子任务
        if current_subtask:
            subtasks.append(current_subtask)
        
        return subtasks
    
    def _split_by_keywords(self, text: str) -> List[str]:
        """
        使用关键词分解文本
        
        Args:
            text: 要分解的文本
            
        Returns:
            子任务列表
        """
        # 定义一些常见的任务分解关键词
        split_keywords = [
            "首先", "其次", "然后", "接着", "最后",
            "第一", "第二", "第三", "第四", "第五",
            "一方面", "另一方面",
            "此外", "另外", "再者",
            "1.", "2.", "3.", "4.", "5.",
            "(1)", "(2)", "(3)", "(4)", "(5)"
        ]
        
        # 为关键词添加特殊标记，以便后续分割
        marked_text = text
        for keyword in split_keywords:
            marked_text = marked_text.replace(keyword, f"\nSPLIT_HERE\n{keyword}")
        
        # 按标记分割文本
        parts = re.split(r'\nSPLIT_HERE\n', marked_text)
        subtasks = [p.strip() for p in parts if p.strip()]
        
        # 如果分割后只有一个部分，使用更激进的方法
        if len(subtasks) <= 1:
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
        验证并调整子任务
        
        Args:
            subtasks: 子任务列表
            original_task: 原始任务
            
        Returns:
            调整后的子任务列表
        """
        # 检查子任务数量
        if len(subtasks) <= 1:
            logger.debug("子任务数量不足，使用递归分解")
            # 如果只有一个子任务且仍然超过阈值，递归分解
            if len(subtasks[0]) > self.context_threshold:
                # 降低阈值，继续分解
                original_threshold = self.context_threshold
                self.context_threshold = max(self.context_threshold // 2, 100)
                try:
                    return self.split_task(subtasks[0])
                finally:
                    # 恢复原始阈值
                    self.context_threshold = original_threshold
        
        # 为每个子任务添加上下文信息
        adjusted_subtasks = []
        for i, subtask in enumerate(subtasks):
            # 添加任务序号和总数
            context = f"这是任务的第 {i+1}/{len(subtasks)} 部分。"
            # 如果是第一个任务，添加原始任务的开头作为上下文
            if i == 0:
                context += f" 原始任务: {original_task[:200]}..."
            # 如果不是第一个任务，添加前一个任务的结尾作为上下文
            elif i > 0:
                context += f" 上一部分内容: {subtasks[i-1][-100:]}..."
            
            adjusted_subtask = f"{context} 请处理: {subtask}"
            adjusted_subtasks.append(adjusted_subtask)
        
        return adjusted_subtasks