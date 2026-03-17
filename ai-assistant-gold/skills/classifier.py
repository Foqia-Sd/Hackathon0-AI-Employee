"""
Classifier skill with category determination logic for the Gold-tier AI Assistant
"""

import re
import sys
from typing import Dict, List, Tuple
from enum import Enum
from pathlib import Path

# Support running from root directory
_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from models import Item

# CategoryType fallback
try:
    from src.ai_assistant_silver.models.item import CategoryType
except ImportError:
    CategoryType = str


class ClassificationConfidence(Enum):
    """Confidence levels for classifications."""
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    UNKNOWN = "unknown"


class ClassificationResult:
    """Result of a classification operation."""

    def __init__(self, category: CategoryType, confidence: ClassificationConfidence,
                 reason: str = "", priority: int = 1):
        self.category = category
        self.confidence = confidence
        self.reason = reason
        self.priority = priority


class Classifier:
    """
    Classifies items into categories (Email, Business, Study, Personal) with confidence scoring.
    """

    def __init__(self):
        # Define classification patterns with weights
        self.patterns = {
            CategoryType.EMAIL: [
                (r'\b(reply|response|message|contact|reach out|follow up|email)\b', 3),
                (r'\b(sender|recipient|cc|bcc|subject|inbox)\b', 2),
                (r'\b@[\w\.-]+\.\w+', 2),  # email pattern
            ],
            CategoryType.BUSINESS: [
                (r'\b(meeting|appointment|schedule|calendar|call|zoom|teams|conference)\b', 3),
                (r'\b(contract|agreement|proposal|quote|offer|deal|negotiation)\b', 3),
                (r'\b(company|client|customer|sales|revenue|profit|market)\b', 2),
                (r'\b(post|social media|linkedin|twitter|facebook|marketing)\b', 2),
                (r'\b(quarter|q\d|annual|report|presentation)\b', 2),
            ],
            CategoryType.STUDY: [
                (r'\b(study|learn|course|education|training|certificate|degree|school|university)\b', 3),
                (r'\b(exam|test|quiz|assignment|homework|research)\b', 3),
                (r'\b(book|chapter|article|tutorial|guide|manual)\b', 2),
                (r'\b(skill|knowledge|improvement|development|learning)\b', 2),
            ],
            CategoryType.PERSONAL: [
                (r'\b(personal|family|health|vacation|holiday|birthday|anniversary)\b', 3),
                (r'\b(home|house|garden|car|pet|friend)\b', 2),
                (r'\b(money|finance|bank|investment|budget)\b', 2),
                (r'\b(food|recipe|cooking|restaurant|dinner)\b', 1),
            ]
        }

        # Priority keywords that indicate urgency
        self.priority_keywords = {
            5: [r'\b(critical|emergency|crisis|urgent|asap|immediately)\b'],
            4: [r'\b(high|important|top priority|deadline|today|now)\b'],
            3: [r'\b(medium|normal|standard|regular)\b'],
            2: [r'\b(low|minor|optional|whenever|whenever convenient)\b'],
        }

    def classify_item(self, item: Item) -> ClassificationResult:
        """
        Classify an item based on its content.

        Args:
            item: The item to classify

        Returns:
            ClassificationResult with category, confidence, and reason
        """
        content = item.content.lower()

        # Calculate scores for each category
        scores = {}
        reasons = {}

        for category, patterns in self.patterns.items():
            score = 0
            reason_parts = []

            for pattern, weight in patterns:
                matches = re.findall(pattern, content)
                if matches:
                    score += len(matches) * weight
                    reason_parts.append(f"'{pattern}' matched {len(matches)} times")

            scores[category] = score
            reasons[category] = "; ".join(reason_parts) if reason_parts else "No specific patterns matched"

        # Determine the highest scoring category
        best_category = max(scores, key=scores.get)
        best_score = scores[best_category]

        # Determine confidence level
        confidence = self._determine_confidence(best_score, scores)

        # Determine priority
        priority = self._determine_priority(content)

        reason = reasons[best_category]

        return ClassificationResult(
            category=best_category,
            confidence=confidence,
            reason=reason,
            priority=priority
        )

    def classify_content(self, content: str) -> ClassificationResult:
        """
        Classify content directly without an item.

        Args:
            content: Content to classify

        Returns:
            ClassificationResult with category, confidence, and reason
        """
        # Create a temporary item for classification
        temp_item = Item(content=content)
        return self.classify_item(temp_item)

    def _determine_confidence(self, best_score: int, all_scores: Dict[CategoryType, int]) -> ClassificationConfidence:
        """
        Determine confidence level based on score distribution.

        Args:
            best_score: Score of the best matching category
            all_scores: Scores for all categories

        Returns:
            Confidence level
        """
        if best_score == 0:
            return ClassificationConfidence.UNKNOWN

        # Calculate how much higher the best score is compared to others
        other_scores = [score for cat, score in all_scores.items() if cat != max(all_scores, key=all_scores.get)]
        max_other_score = max(other_scores) if other_scores else 0

        if best_score > max_other_score * 2:
            return ClassificationConfidence.HIGH
        elif best_score > max_other_score:
            return ClassificationConfidence.MEDIUM
        else:
            return ClassificationConfidence.LOW

    def _determine_priority(self, content: str) -> int:
        """
        Determine priority level based on content.

        Args:
            content: Content to analyze

        Returns:
            Priority level (1-5)
        """
        # Check priority keywords in descending order
        for priority_level in [5, 4, 3, 2]:
            for pattern in self.priority_keywords[priority_level]:
                if re.search(pattern, content):
                    return priority_level

        # Default priority
        return 1

    def classify_batch(self, items: List[Item]) -> List[ClassificationResult]:
        """
        Classify multiple items.

        Args:
            items: List of items to classify

        Returns:
            List of ClassificationResults
        """
        results = []
        for item in items:
            result = self.classify_item(item)
            results.append(result)
        return results

    def get_category_keywords(self, category: CategoryType) -> List[str]:
        """
        Get keywords associated with a specific category.

        Args:
            category: Category to get keywords for

        Returns:
            List of keywords
        """
        if category not in self.patterns:
            return []

        keywords = []
        for pattern, weight in self.patterns[category]:
            # Extract the actual words from the pattern (remove regex metacharacters)
            clean_pattern = re.sub(r'[\\^$\[\]|()*+?.{}]', ' ', pattern)
            keywords.extend(clean_pattern.split())

        return [kw.strip() for kw in keywords if kw.strip()]


class ContentRouter:
    """
    Routes items to appropriate vault directories based on classification.
    """

    def __init__(self, classifier: Classifier):
        self.classifier = classifier
        # Map categories to vault directories
        self.category_to_directory = {
            CategoryType.EMAIL: 'needs_action',
            CategoryType.BUSINESS: 'needs_action',
            CategoryType.STUDY: 'inbox',  # May need review before action
            CategoryType.PERSONAL: 'inbox',  # May be lower priority
        }

    def determine_destination_directory(self, item: Item) -> str:
        """
        Determine the appropriate vault directory for an item.

        Args:
            item: The item to route

        Returns:
            Target directory name
        """
        classification = self.classifier.classify_item(item)

        # Use the classification to determine directory
        directory = self.category_to_directory.get(classification.category, 'inbox')

        # Override for high priority items
        if classification.priority >= 4:
            directory = 'needs_action'

        return directory

    def route_item(self, item: Item) -> Tuple[str, ClassificationResult]:
        """
        Classify and route an item.

        Args:
            item: The item to route

        Returns:
            Tuple of (destination_directory, classification_result)
        """
        classification = self.classifier.classify_item(item)
        directory = self.category_to_directory.get(classification.category, 'inbox')

        # Override for high priority items
        if classification.priority >= 4:
            directory = 'needs_action'

        # Update item with classification results
        item.category = classification.category
        item.priority = classification.priority

        return directory, classification


# Example usage:
if __name__ == "__main__":
    # Create a classifier instance
    classifier = Classifier()

    # Test items
    test_items = [
        "Please review the quarterly business proposal with the client",
        "Study for the certification exam by next month",
        "Family vacation planning for summer holidays",
        "Reply to the email from the customer about the contract"
    ]

    print("Classification Results:")
    print("=" * 50)

    for content in test_items:
        result = classifier.classify_content(content)
        print(f"Content: {content[:50]}...")
        print(f"Category: {result.category.value}")
        print(f"Confidence: {result.confidence.value}")
        print(f"Priority: {result.priority}")
        print(f"Reason: {result.reason}")
        print("-" * 30)

    # Test with ContentRouter
    router = ContentRouter(classifier)

    print("\nRouting Results:")
    print("=" * 50)

    for content in test_items:
        item = Item(content=content)
        directory, classification = router.route_item(item)
        print(f"Content: {content[:50]}...")
        print(f"Route to: {directory}")
        print(f"Category: {classification.category.value}")
        print(f"Priority: {classification.priority}")
        print("-" * 30)