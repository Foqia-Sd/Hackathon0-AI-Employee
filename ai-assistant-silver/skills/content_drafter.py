"""
Content drafter skill for LinkedIn post generation for the Silver-tier Functional AI Assistant
"""

import re
from typing import Dict, List, Tuple, Optional
from datetime import datetime
from pathlib import Path
import json

from ..models import Item, CategoryType
from ..vault_manager import VaultManager


class ContentDrafterError(Exception):
    """Custom exception for content drafter operations."""
    pass


class ContentDrafter:
    """
    Generates LinkedIn business-focused content/posts based on user input or templates.
    Creates professional, engaging content for business networking and thought leadership.
    """

    def __init__(self, vault_manager: VaultManager):
        self.vault_manager = vault_manager
        self.templates = self._load_templates()

    def _load_templates(self) -> Dict[str, str]:
        """
        Load content templates for different types of LinkedIn posts.

        Returns:
            Dictionary of template names and their content
        """
        templates = {
            "business_insight": """Just had an interesting realization about {topic} that I wanted to share with my network.

Key takeaways:
• {insight_1}
• {insight_2}
• {actionable_tip}

Would love to hear your thoughts on this topic. How has {topic} impacted your work?

#BusinessInsights #{hashtag_1} #{hashtag_2}""",

            "achievement": """Excited to share a milestone with my network: {achievement}.

This wouldn't have been possible without the support of my team and mentors who helped me navigate {challenge}.

Key learnings from this journey:
• {lesson_1}
• {lesson_2}
• {lesson_3}

Grateful for the opportunity to grow and contribute to {field}.

#{hashtag_1} #{hashtag_2} #{hashtag_3}""",

            "industry_trend": """Interesting developments happening in {industry} that are worth noting:

• {trend_1}
• {trend_2}
• {trend_3}

What's your perspective on these trends? Are you seeing similar shifts in your organization?

#IndustryInsights #{industry.replace(' ', '')} #{hashtag_1}""",

            "thought_leadership": """{thought_provoking_question}

Here are some considerations:

✅ {consideration_1}
✅ {consideration_2}
✅ {consideration_3}

What's your take? I'd love to engage in a thoughtful discussion about this.

#ThoughtLeadership #{hashtag_1} #{hashtag_2}""",

            "tip_of_the_day": """Daily Tip: {tip_title}

{tip_content}

Try implementing this in your daily routine and let me know how it goes!

#TipOfTheDay #{hashtag_1} #{hashtag_2}""",

            "networking": """It's amazing how much we can learn from each other in the {field} community.

If you're working on {challenge}, I'd love to connect and share insights. Building genuine professional relationships has been key to my growth.

Who else would like to join this conversation?

#Networking #{field.replace(' ', '')} #{hashtag_1}"""
        }
        return templates

    def add_template(self, name: str, template: str) -> bool:
        """
        Add a new template to the template collection.

        Args:
            name: Name of the template
            template: Template content with placeholders

        Returns:
            True if successfully added, False otherwise
        """
        if not name or not template:
            return False

        self.templates[name] = template
        return True

    def remove_template(self, name: str) -> bool:
        """
        Remove a template from the template collection.

        Args:
            name: Name of the template to remove

        Returns:
            True if successfully removed, False otherwise
        """
        if name in self.templates:
            del self.templates[name]
            return True
        return False

    def get_template_variables(self, template_name: str) -> List[str]:
        """
        Extract variable names from a template.

        Args:
            template_name: Name of the template

        Returns:
            List of variable names found in the template
        """
        if template_name not in self.templates:
            return []

        template = self.templates[template_name]
        # Find all placeholders in the format {variable_name}
        import re
        variables = re.findall(r'\{(\w+)\}', template)
        return list(set(variables))  # Remove duplicates

    def customize_template(self, template_name: str, customizations: Dict[str, str]) -> str:
        """
        Customize a template by replacing specific parts with custom values.

        Args:
            template_name: Name of the template to customize
            customizations: Dictionary mapping placeholders to new values

        Returns:
            Customized template string
        """
        if template_name not in self.templates:
            raise ContentDrafterError(f"Template '{template_name}' not found")

        template = self.templates[template_name]

        # Replace each customization
        customized_template = template
        for placeholder, replacement in customizations.items():
            customized_template = customized_template.replace(f"{{{placeholder}}}", replacement)

        return customized_template

    def save_templates(self, file_path: Path) -> bool:
        """
        Save all templates to a file.

        Args:
            file_path: Path to save templates to

        Returns:
            True if successfully saved, False otherwise
        """
        try:
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(self.templates, f, indent=2, ensure_ascii=False)
            return True
        except Exception:
            return False

    def load_templates(self, file_path: Path) -> bool:
        """
        Load templates from a file.

        Args:
            file_path: Path to load templates from

        Returns:
            True if successfully loaded, False otherwise
        """
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                loaded_templates = json.load(f)
                self.templates.update(loaded_templates)
            return True
        except Exception:
            return False

    def generate_post(self,
                     template_name: str,
                     variables: Dict[str, str],
                     tone: str = "professional",
                     length: str = "medium") -> str:
        """
        Generate a LinkedIn post using a template and variables.

        Args:
            template_name: Name of the template to use
            variables: Dictionary of variables to fill in the template
            tone: Desired tone of the post ("professional", "casual", "inspirational")
            length: Desired length ("short", "medium", "long")

        Returns:
            Generated LinkedIn post content
        """
        if template_name not in self.templates:
            raise ContentDrafterError(f"Template '{template_name}' not found")

        template = self.templates[template_name]

        # Fill in variables
        try:
            post_content = template.format(**variables)
        except KeyError as e:
            raise ContentDrafterError(f"Missing required variable: {str(e)}")

        # Apply tone adjustments
        post_content = self._adjust_tone(post_content, tone)

        # Adjust length
        post_content = self._adjust_length(post_content, length)

        return post_content

    def generate_custom_post(self,
                           topic: str,
                           key_points: List[str],
                           call_to_action: str = "What are your thoughts?",
                           hashtags: List[str] = None,
                           tone: str = "professional") -> str:
        """
        Generate a custom LinkedIn post from scratch.

        Args:
            topic: Main topic of the post
            key_points: List of key points to cover
            call_to_action: Call to action at the end of the post
            hashtags: List of hashtags to include
            tone: Desired tone of the post

        Returns:
            Generated LinkedIn post content
        """
        # Build the post structure
        post_parts = [f"{topic}\n"]

        # Add key points
        for i, point in enumerate(key_points, 1):
            post_parts.append(f"{i}. {point}")

        # Add call to action
        post_parts.append(f"\n{call_to_action}")

        # Add hashtags
        if hashtags:
            hashtag_str = " ".join([f"#{tag}" for tag in hashtags])
            post_parts.append(f"\n\n{hashtag_str}")

        post_content = "\n".join(post_parts)

        # Apply tone adjustments
        post_content = self._adjust_tone(post_content, tone)

        return post_content

    def _adjust_tone(self, content: str, tone: str) -> str:
        """
        Adjust the tone of the content.

        Args:
            content: Original content
            tone: Desired tone

        Returns:
            Content with adjusted tone
        """
        if tone == "professional":
            # Ensure formal language and remove casual expressions
            content = re.sub(r"\byou guys\b", "everyone", content, flags=re.IGNORECASE)
            content = re.sub(r"\bgonna\b", "going to", content, flags=re.IGNORECASE)
            content = re.sub(r"\bwanna\b", "want to", content, flags=re.IGNORECASE)
        elif tone == "casual":
            # Add some casual language
            pass  # For now, leave as is
        elif tone == "inspirational":
            # Add inspirational language patterns
            content = re.sub(r"(?<!\.)\s*\n(?!\n)", ".\n", content)  # Ensure proper sentence endings
            content = re.sub(r"(?<=\.)\s*(?=[A-Z])", "\n\n", content)  # Add paragraph breaks after periods

        return content

    def _adjust_length(self, content: str, length: str) -> str:
        """
        Adjust the length of the content.

        Args:
            content: Original content
            length: Desired length

        Returns:
            Content with adjusted length
        """
        if length == "short":
            # Limit to roughly 150 characters
            if len(content) > 150:
                sentences = content.split('.')
                shortened = ""
                for sentence in sentences:
                    sentence = sentence.strip()
                    if sentence and len(shortened + sentence + '.') <= 150:
                        shortened += sentence + ". "
                    else:
                        break
                content = shortened.strip()
        elif length == "long":
            # For now, leave as is (could expand with more detail later)
            pass

        return content

    def suggest_improvements(self, content: str) -> List[str]:
        """
        Suggest improvements to the content.

        Args:
            content: Content to analyze

        Returns:
            List of improvement suggestions
        """
        suggestions = []

        # Check for hashtags
        hashtag_count = len(re.findall(r'#\w+', content))
        if hashtag_count < 3:
            suggestions.append(f"Consider adding more hashtags (currently {hashtag_count}, aim for 3-5)")

        # Check for engagement prompts
        engagement_words = ['thoughts', 'comments', 'share', 'experience', 'perspective', 'feedback', 'insights']
        has_engagement = any(word.lower() in content.lower() for word in engagement_words)
        if not has_engagement:
            suggestions.append("Add a call-to-action to encourage engagement")

        # Check for personal pronouns (more personal connection)
        pronouns = ['I', 'my', 'me', 'our', 'we']
        has_pronouns = any(pronoun.lower() in content.lower() for pronoun in pronouns)
        if not has_pronouns:
            suggestions.append("Consider adding personal pronouns for a more authentic voice")

        # Check length
        if len(content) < 100:
            suggestions.append("Consider expanding the content for better engagement")
        elif len(content) > 1300:  # LinkedIn's suggested max
            suggestions.append("Content may be too long; consider breaking into multiple posts")

        # Additional quality checks
        suggestions.extend(self._check_readability(content))
        suggestions.extend(self._check_structure(content))
        suggestions.extend(self._check_business_relevance(content))

        return suggestions

    def _check_readability(self, content: str) -> List[str]:
        """Check readability aspects of the content."""
        suggestions = []

        # Check for long paragraphs (more than 4 sentences)
        paragraphs = content.split('\n\n')
        for i, paragraph in enumerate(paragraphs):
            sentence_count = len([s for s in paragraph.split('.') if s.strip()])
            if sentence_count > 4:
                suggestions.append(f"Paragraph {i+1} is quite long; consider breaking it up for better readability")

        # Check for passive voice usage
        passive_indicators = ['was', 'were', 'been', 'being']
        passive_count = sum(content.lower().count(word) for word in passive_indicators)
        if passive_count > 5:  # Arbitrary threshold
            suggestions.append("High use of passive voice detected; consider using more active voice")

        return suggestions

    def _check_structure(self, content: str) -> List[str]:
        """Check structural aspects of the content."""
        suggestions = []

        # Check for bullet points or numbered lists
        has_lists = bool(re.search(r'(\d+\.|\* |- |\u2022)', content))
        if not has_lists and len(content) > 200:  # Only suggest for longer content
            suggestions.append("Consider using bullet points or numbered lists to improve scannability")

        # Check for questions
        question_count = content.count('?')
        if question_count == 0:
            suggestions.append("Consider adding questions to encourage engagement")

        return suggestions

    def _check_business_relevance(self, content: str) -> List[str]:
        """Check business relevance of the content."""
        suggestions = []

        # Check for business terminology
        business_terms = ['strategy', 'growth', 'innovation', 'leadership', 'opportunity', 'market', 'success', 'results']
        business_term_count = sum(1 for term in business_terms if term.lower() in content.lower())
        if business_term_count == 0:
            suggestions.append("Consider incorporating more business-relevant terminology")

        return suggestions

    def validate_content_quality(self, content: str) -> Tuple[bool, List[str]]:
        """
        Validate the quality of the content.

        Args:
            content: Content to validate

        Returns:
            Tuple of (is_valid, list_of_issues)
        """
        issues = []

        # Check for spam indicators
        spam_indicators = [
            r'\b(buy now|click here|limited time|act fast|free money|get rich quick|make money fast)\b',
            r'[!]{3,}',  # Excessive exclamation marks
            r'[?]{3,}',  # Excessive question marks
        ]

        for indicator in spam_indicators:
            if re.search(indicator, content, re.IGNORECASE):
                issues.append("Content contains potential spam indicators")
                break

        # Check for special character abuse
        special_char_ratio = sum(1 for c in content if c in "!@#$%^&*()_+-=[]{}|;:,.<>?") / len(content)
        if special_char_ratio > 0.1:  # More than 10% special characters
            issues.append("Content has too many special characters")

        # Check for readability
        sentences = [s.strip() for s in content.split('.') if s.strip()]
        avg_sentence_length = sum(len(s.split()) for s in sentences) / len(sentences) if sentences else 0
        if avg_sentence_length > 25:  # Average sentence too long
            issues.append("Sentences are too long and may hurt readability")

        # Additional quality checks
        issues.extend(self._check_for_offensive_language(content))
        issues.extend(self._check_content_balance(content))
        issues.extend(self._check_link_validity(content))

        is_valid = len(issues) == 0
        return is_valid, issues

    def _check_for_offensive_language(self, content: str) -> List[str]:
        """Check for potentially offensive language."""
        issues = []

        # Basic profanity check (this is a simplified version)
        offensive_terms = [
            r'\bfuck\b', r'\bshit\b', r'\bbitch\b', r'\bdamn\b',  # Simplified examples
            r'\bhate\b', r'\bangry\b', r'\bmad\b'  # Could be context-dependent
        ]

        for term in offensive_terms:
            if re.search(term, content, re.IGNORECASE):
                issues.append("Potential offensive language detected; review content for appropriateness")
                break

        return issues

    def _check_content_balance(self, content: str) -> List[str]:
        """Check if content is balanced (not too promotional or negative)."""
        issues = []

        # Check for excessive promotional language
        promo_terms = ['buy', 'purchase', 'sale', 'discount', 'offer', 'deal', 'promotion']
        promo_count = sum(content.lower().count(term) for term in promo_terms)
        if promo_count > 3:
            issues.append("Content appears to be too promotional; consider balancing with value-add content")

        # Check for excessive negativity
        negative_terms = ['bad', 'terrible', 'worst', 'hate', 'awful', 'horrible', 'negative']
        negative_count = sum(content.lower().count(term) for term in negative_terms)
        if negative_count > 3:
            issues.append("Content appears to be too negative; consider a more balanced tone")

        return issues

    def _check_link_validity(self, content: str) -> List[str]:
        """Check for potentially suspicious links."""
        issues = []

        # Find URLs in content
        urls = re.findall(r'http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+', content)

        for url in urls:
            # Check for suspicious patterns in URLs
            if any(suspicious in url.lower() for suspicious in ['bit.ly', 'tinyurl', 'goo.gl']):
                issues.append(f"Shortened URL detected ({url}); consider using full URLs for trustworthiness")

        return issues

    def rate_content_quality(self, content: str) -> Dict[str, float]:
        """
        Rate the quality of content across multiple dimensions.

        Args:
            content: Content to rate

        Returns:
            Dictionary with quality scores for different dimensions
        """
        scores = {
            "engagement_potential": self._rate_engagement_potential(content),
            "readability": self._rate_readability(content),
            "relevance": self._rate_relevance(content),
            "professionalism": self._rate_professionalism(content),
            "structure": self._rate_structure(content)
        }

        # Overall score as average of all dimensions
        scores["overall"] = sum(scores.values()) / len(scores)

        return scores

    def _rate_engagement_potential(self, content: str) -> float:
        """Rate engagement potential of content (0.0 to 1.0)."""
        score = 0.5  # Base score

        # Bonus for questions
        question_count = content.count('?')
        score += min(question_count * 0.1, 0.2)  # Max 0.2 bonus

        # Bonus for call-to-action words
        cta_words = ['thoughts', 'share', 'comment', 'discuss', 'feedback', 'experience']
        cta_count = sum(1 for word in cta_words if word.lower() in content.lower())
        score += min(cta_count * 0.05, 0.15)  # Max 0.15 bonus

        # Bonus for personal pronouns
        pronouns = ['I', 'my', 'we', 'our']
        pronoun_count = sum(content.count(p) for p in pronouns)
        score += min(pronoun_count * 0.02, 0.1)  # Max 0.1 bonus

        return min(score, 1.0)

    def _rate_readability(self, content: str) -> float:
        """Rate readability of content (0.0 to 1.0)."""
        score = 0.7  # Base score

        # Adjust for sentence length
        sentences = [s.strip() for s in content.split('.') if s.strip()]
        if sentences:
            avg_sentence_length = sum(len(s.split()) for s in sentences) / len(sentences)
            if avg_sentence_length > 20:
                score -= (avg_sentence_length - 20) * 0.02  # Penalty for long sentences
            elif avg_sentence_length < 5:
                score -= (5 - avg_sentence_length) * 0.01  # Light penalty for very short sentences

        # Adjust for paragraph structure
        paragraphs = [p for p in content.split('\n\n') if p.strip()]
        if len(paragraphs) > 1:
            score += 0.1  # Bonus for good paragraph structure

        return max(min(score, 1.0), 0.0)

    def _rate_relevance(self, content: str) -> float:
        """Rate business relevance of content (0.0 to 1.0)."""
        score = 0.4  # Base score

        # Bonus for business terms
        business_terms = ['strategy', 'growth', 'innovation', 'leadership', 'opportunity', 'market',
                         'success', 'results', 'performance', 'development', 'progress', 'impact']
        business_term_count = sum(1 for term in business_terms if term.lower() in content.lower())
        score += min(business_term_count * 0.05, 0.4)  # Max 0.4 bonus

        # Bonus for industry terms
        industry_terms = ['industry', 'sector', 'competition', 'trend', 'change', 'evolution', 'future']
        industry_term_count = sum(1 for term in industry_terms if term.lower() in content.lower())
        score += min(industry_term_count * 0.03, 0.2)  # Max 0.2 bonus

        return min(score, 1.0)

    def _rate_professionalism(self, content: str) -> float:
        """Rate professionalism of content (0.0 to 1.0)."""
        score = 0.8  # Base score

        # Penalty for excessive punctuation
        exclamation_count = content.count('!')
        question_count = content.count('?')
        if exclamation_count > 3 or question_count > 3:
            score -= 0.2

        # Penalty for potential spam indicators
        spam_indicators = ['buy now', 'click here', 'limited time', 'act fast', 'free money']
        spam_count = sum(1 for indicator in spam_indicators if indicator.lower() in content.lower())
        if spam_count > 0:
            score -= 0.3

        # Bonus for professional terminology
        professional_terms = ['analysis', 'insight', 'approach', 'methodology', 'framework', 'principle']
        prof_term_count = sum(1 for term in professional_terms if term.lower() in content.lower())
        score += min(prof_term_count * 0.05, 0.15)  # Max 0.15 bonus

        return max(min(score, 1.0), 0.0)

    def _rate_structure(self, content: str) -> float:
        """Rate structural quality of content (0.0 to 1.0)."""
        score = 0.5  # Base score

        # Bonus for lists/bullets
        list_patterns = [r'\d+\.', r'\*', r'- ', r'\u2022']  # Numbered lists, *, -, bullets
        list_bonus = sum(1 for pattern in list_patterns if re.search(pattern, content)) * 0.15
        score += min(list_bonus, 0.3)  # Max 0.3 bonus for lists

        # Bonus for paragraphs
        paragraph_count = len([p for p in content.split('\n\n') if p.strip()])
        if paragraph_count >= 2:
            score += 0.15

        # Bonus for headings (lines ending with ':')
        heading_count = len(re.findall(r'.*:$', content, re.MULTILINE))
        if heading_count > 0:
            score += 0.1

        return min(score, 1.0)

    def create_business_post(self,
                           topic: str,
                           industry_focus: str = "business",
                           audience: str = "professionals",
                           post_type: str = "insight") -> str:
        """
        Create a business-focused LinkedIn post.

        Args:
            topic: Main topic of the post
            industry_focus: Industry focus of the post
            audience: Target audience
            post_type: Type of post ("insight", "achievement", "trend", "leadership")

        Returns:
            Generated business LinkedIn post
        """
        if post_type == "insight":
            variables = {
                "topic": topic,
                "insight_1": f"A key insight I've gained about {topic} is...",
                "insight_2": f"Another important aspect of {topic} is...",
                "actionable_tip": f"Here's how you can apply this to your work:...",
                "hashtag_1": industry_focus,
                "hashtag_2": "insights"
            }
            return self.generate_post("business_insight", variables)
        elif post_type == "achievement":
            variables = {
                "achievement": f"a significant milestone in {topic}",
                "challenge": f"challenges related to {topic}",
                "lesson_1": f"One lesson from working on {topic}...",
                "lesson_2": f"Another key takeaway from {topic}...",
                "lesson_3": f"The most important insight from {topic}...",
                "field": industry_focus,
                "hashtag_1": "achievement",
                "hashtag_2": industry_focus,
                "hashtag_3": "milestone"
            }
            return self.generate_post("achievement", variables)
        elif post_type == "trend":
            variables = {
                "industry": industry_focus,
                "trend_1": f"An emerging trend in {industry_focus} is...",
                "trend_2": f"A significant shift happening in {industry_focus}...",
                "trend_3": f"What's next for {industry_focus}...",
                "hashtag_1": industry_focus
            }
            return self.generate_post("industry_trend", variables)
        elif post_type == "leadership":
            variables = {
                "thought_provoking_question": f"What if we approached {topic} differently?",
                "consideration_1": f"First, consider the impact of {topic} on...",
                "consideration_2": f"Second, think about how {topic} relates to...",
                "consideration_3": f"Finally, evaluate how {topic} might evolve...",
                "hashtag_1": "leadership",
                "hashtag_2": industry_focus
            }
            return self.generate_post("thought_leadership", variables)
        else:
            raise ContentDrafterError(f"Unknown post type: {post_type}")

    def generate_business_content(self,
                                business_context: str,
                                content_type: str = "thought_leadership",
                                depth: str = "medium") -> str:
        """
        Generate business-focused content using advanced algorithms.

        Args:
            business_context: Context or topic for the content
            content_type: Type of business content to generate
            depth: Depth of the content ("shallow", "medium", "deep")

        Returns:
            Generated business content
        """
        # Algorithm 1: SWOT-based content generation
        if content_type == "swot_analysis":
            return self._generate_swot_content(business_context, depth)

        # Algorithm 2: Problem-Solution approach
        elif content_type == "problem_solution":
            return self._generate_problem_solution_content(business_context, depth)

        # Algorithm 3: Case study format
        elif content_type == "case_study":
            return self._generate_case_study_content(business_context, depth)

        # Algorithm 4: Trend analysis
        elif content_type == "trend_analysis":
            return self._generate_trend_analysis_content(business_context, depth)

        # Algorithm 5: Best practices
        elif content_type == "best_practices":
            return self._generate_best_practices_content(business_context, depth)

        # Default to thought leadership if unknown type
        else:
            return self._generate_thought_leadership_content(business_context, depth)

    def _generate_swot_content(self, context: str, depth: str) -> str:
        """Generate content based on SWOT analysis."""
        strengths = self._analyze_strengths(context)
        weaknesses = self._analyze_weaknesses(context)
        opportunities = self._analyze_opportunities(context)
        threats = self._analyze_threats(context)

        content = f"Conducting a SWOT analysis of {context} reveals:\n\n"

        content += "Strengths:\n"
        for strength in strengths:
            content += f"• {strength}\n"

        content += "\nWeaknesses:\n"
        for weakness in weaknesses:
            content += f"• {weakness}\n"

        content += "\nOpportunities:\n"
        for opportunity in opportunities:
            content += f"• {opportunity}\n"

        content += "\nThreats:\n"
        for threat in threats:
            content += f"• {threat}\n"

        content += f"\nUnderstanding these factors can help organizations navigate the landscape of {context} more effectively."

        return content

    def _generate_problem_solution_content(self, context: str, depth: str) -> str:
        """Generate content using problem-solution format."""
        problems = self._identify_problems(context)
        solutions = self._propose_solutions(context, problems)

        content = f"Addressing challenges in {context}:\n\n"

        for i, (problem, solution) in enumerate(zip(problems, solutions)):
            content += f"{i+1}. {problem}\n"
            content += f"   Solution: {solution}\n\n"

        return content

    def _generate_case_study_content(self, context: str, depth: str) -> str:
        """Generate content in case study format."""
        scenario = self._generate_scenario(context)
        approach = self._generate_approach(context)
        results = self._generate_results(context)
        lessons = self._generate_lessons_learned(context)

        content = f"Case Study: {context}\n\n"
        content += f"Scenario: {scenario}\n\n"
        content += f"Approach: {approach}\n\n"
        content += f"Results: {results}\n\n"
        content += f"Lessons Learned: {lessons}\n\n"
        content += "This case demonstrates effective strategies for navigating similar challenges."

        return content

    def _generate_trend_analysis_content(self, context: str, depth: str) -> str:
        """Generate content analyzing trends."""
        current_trends = self._analyze_current_trends(context)
        future_predictions = self._predict_future_trends(context)
        impact_analysis = self._analyze_impact(context)

        content = f"Trend Analysis: {context}\n\n"

        content += "Current Trends:\n"
        for trend in current_trends:
            content += f"• {trend}\n"

        content += "\nFuture Predictions:\n"
        for prediction in future_predictions:
            content += f"• {prediction}\n"

        content += "\nImpact Analysis:\n"
        for impact in impact_analysis:
            content += f"• {impact}\n"

        return content

    def _generate_best_practices_content(self, context: str, depth: str) -> str:
        """Generate content about best practices."""
        practices = self._identify_best_practices(context)

        content = f"Best Practices for {context}:\n\n"
        for i, practice in enumerate(practices, 1):
            content += f"{i}. {practice}\n"

        return content

    def _generate_thought_leadership_content(self, context: str, depth: str) -> str:
        """Generate thought leadership content."""
        perspectives = self._generate_perspectives(context)
        insights = self._generate_insights(context)
        questions = self._generate_questions(context)

        content = f"Thought Leadership on {context}:\n\n"

        for perspective in perspectives:
            content += f"{perspective}\n\n"

        content += "Key Insights:\n"
        for insight in insights:
            content += f"• {insight}\n\n"

        content += "Questions for Discussion:\n"
        for question in questions:
            content += f"• {question}\n"

        return content

    def _analyze_strengths(self, context: str) -> List[str]:
        """Analyze strengths related to the context."""
        # This is a simplified algorithm - in reality, this could use NLP or other advanced techniques
        strengths = [
            f"Strong market position in {context}",
            f"Competitive advantages in {context}",
            f"Established expertise in {context}",
            f"Robust infrastructure supporting {context}"
        ]
        return strengths[:2] if "shallow" in context else strengths[:3] if "medium" in context else strengths

    def _analyze_weaknesses(self, context: str) -> List[str]:
        """Analyze weaknesses related to the context."""
        weaknesses = [
            f"Limited resources in {context}",
            f"Gaps in expertise around {context}",
            f"Inefficiencies in {context} processes",
            f"Vulnerabilities in {context} strategy"
        ]
        return weaknesses[:2] if "shallow" in context else weaknesses[:3] if "medium" in context else weaknesses

    def _analyze_opportunities(self, context: str) -> List[str]:
        """Analyze opportunities related to the context."""
        opportunities = [
            f"Growing demand for {context}",
            f"Emerging markets in {context}",
            f"Technological advances in {context}",
            f"Partnership opportunities in {context}"
        ]
        return opportunities[:2] if "shallow" in context else opportunities[:3] if "medium" in context else opportunities

    def _analyze_threats(self, context: str) -> List[str]:
        """Analyze threats related to the context."""
        threats = [
            f"Increasing competition in {context}",
            f"Economic uncertainties affecting {context}",
            f"Regulatory changes impacting {context}",
            f"Technology disruptions in {context}"
        ]
        return threats[:2] if "shallow" in context else threats[:3] if "medium" in context else threats

    def _identify_problems(self, context: str) -> List[str]:
        """Identify common problems related to the context."""
        problems = [
            f"Inefficient processes in {context}",
            f"Lack of standardization in {context}",
            f"Communication gaps in {context}",
            f"Resource allocation challenges in {context}"
        ]
        return problems[:2] if "shallow" in context else problems[:3] if "medium" in context else problems

    def _propose_solutions(self, context: str, problems: List[str]) -> List[str]:
        """Propose solutions to identified problems."""
        solutions = []
        for problem in problems:
            solution = problem.replace("inefficient", "streamlined").replace("lack of", "implementation of").replace("gaps", "bridges").replace("challenges", "optimizations")
            solutions.append(solution)
        return solutions

    def _generate_scenario(self, context: str) -> str:
        """Generate a realistic scenario."""
        return f"A company operating in the {context} sector faced significant challenges when market conditions shifted unexpectedly."

    def _generate_approach(self, context: str) -> str:
        """Generate an approach to address the scenario."""
        return f"They implemented a strategic approach focusing on agility and innovation in {context}, leveraging data-driven decision making."

    def _generate_results(self, context: str) -> str:
        """Generate potential results."""
        return f"This approach resulted in improved performance, increased market share, and stronger positioning in {context}."

    def _generate_lessons_learned(self, context: str) -> str:
        """Generate lessons learned."""
        return f"The key lesson was the importance of adaptability and continuous innovation in the {context} landscape."

    def _analyze_current_trends(self, context: str) -> List[str]:
        """Analyze current trends in the context."""
        trends = [
            f"Increased adoption of digital tools in {context}",
            f"Shift towards remote operations in {context}",
            f"Growing emphasis on sustainability in {context}",
            f"Integration of AI and automation in {context}"
        ]
        return trends[:2] if "shallow" in context else trends[:3] if "medium" in context else trends

    def _predict_future_trends(self, context: str) -> List[str]:
        """Predict future trends in the context."""
        predictions = [
            f"Continued digitization of {context} processes",
            f"Increased personalization in {context} offerings",
            f"Greater integration of sustainable practices in {context}",
            f"Expansion of AI applications in {context}"
        ]
        return predictions[:2] if "shallow" in context else predictions[:3] if "medium" in context else predictions

    def _analyze_impact(self, context: str) -> List[str]:
        """Analyze the impact of trends."""
        impacts = [
            f"Enhanced operational efficiency in {context}",
            f"Improved customer experience in {context}",
            f"Reduced environmental footprint in {context}",
            f"Increased competitive advantage in {context}"
        ]
        return impacts[:2] if "shallow" in context else impacts[:3] if "medium" in context else impacts

    def _identify_best_practices(self, context: str) -> List[str]:
        """Identify best practices for the context."""
        practices = [
            f"Regular assessment and optimization of {context} processes",
            f"Investment in employee training and development in {context}",
            f"Implementation of robust data security measures in {context}",
            f"Maintenance of transparent communication with stakeholders in {context}"
        ]
        return practices[:2] if "shallow" in context else practices[:3] if "medium" in context else practices

    def _generate_perspectives(self, context: str) -> List[str]:
        """Generate thought-provoking perspectives."""
        perspectives = [
            f"Traditional approaches to {context} are being challenged by innovative methodologies.",
            f"The future of {context} will be shaped by technological advancement and changing consumer expectations."
        ]
        return perspectives

    def _generate_insights(self, context: str) -> List[str]:
        """Generate business insights."""
        insights = [
            f"Success in {context} increasingly depends on adaptability and innovation.",
            f"Organizations that embrace change in {context} tend to outperform competitors.",
            f"Sustainability is becoming a key differentiator in {context}."
        ]
        return insights

    def _generate_questions(self, context: str) -> List[str]:
        """Generate thought-provoking questions."""
        questions = [
            f"How can organizations best prepare for the evolving landscape of {context}?",
            f"What role will emerging technologies play in transforming {context}?",
            f"How can businesses balance profitability with sustainability in {context}?"
        ]
        return questions

    def save_draft(self, content: str, title: str = None, tags: List[str] = None) -> Path:
        """
        Save the content as a draft in the vault.

        Args:
            content: Content to save
            title: Title for the draft
            tags: Tags to associate with the draft

        Returns:
            Path to the saved draft
        """
        if not title:
            title = f"LinkedIn Post Draft - {datetime.now().strftime('%Y-%m-%d %H:%M')}"

        # Create an item for the draft
        draft_item = Item(
            content=content,
            title=title,
            source="content_drafter",
            category=CategoryType.BUSINESS
        )

        if tags:
            draft_item.tags.extend(tags)

        # Save to vault in drafts directory
        draft_path = self.vault_manager.save_item(draft_item, "drafts")

        return draft_path


# Example usage:
if __name__ == "__main__":
    from ..vault_manager import VaultManager

    # Create a vault manager instance
    vault = VaultManager(Path("./vault"))

    # Create a content drafter
    drafter = ContentDrafter(vault)

    # Example 1: Generate a business insight post
    print("Example 1: Business Insight Post")
    print("=" * 50)

    variables = {
        "topic": "remote work productivity",
        "insight_1": "Structured daily routines significantly boost focus",
        "insight_2": "Digital boundaries prevent burnout",
        "actionable_tip": "Try time-blocking for deep work sessions",
        "hashtag_1": "remotework",
        "hashtag_2": "productivity"
    }

    post1 = drafter.generate_post("business_insight", variables)
    print(post1)
    print()

    # Example 2: Generate a custom post
    print("Example 2: Custom Post")
    print("=" * 50)

    key_points = [
        "Clear communication reduces misunderstandings",
        "Regular check-ins maintain team cohesion",
        "Defined goals keep everyone aligned"
    ]

    post2 = drafter.generate_custom_post(
        topic="Effective Remote Team Management",
        key_points=key_points,
        call_to_action="How do you manage remote teams? Share your experiences!",
        hashtags=["remoteteams", "leadership", "management"]
    )
    print(post2)
    print()

    # Example 3: Create a business post
    print("Example 3: Business Post")
    print("=" * 50)

    post3 = drafter.create_business_post(
        topic="AI in business operations",
        industry_focus="technology",
        post_type="insight"
    )
    print(post3)
    print()

    # Example 4: Get suggestions for improvement
    print("Example 4: Improvement Suggestions")
    print("=" * 50)

    short_post = "Check out this new technology."
    suggestions = drafter.suggest_improvements(short_post)
    print(f"Original: {short_post}")
    print("Suggestions:")
    for suggestion in suggestions:
        print(f"- {suggestion}")

    # Example 5: Validate content quality
    print("\nExample 5: Content Quality Validation")
    print("=" * 50)

    good_post = "I've learned a lot about effective team management. Here are three key insights that have improved my team's productivity. What are your thoughts on these approaches?"
    is_valid, issues = drafter.validate_content_quality(good_post)
    print(f"Content: {good_post[:50]}...")
    print(f"Is Valid: {is_valid}")
    if issues:
        print("Issues found:")
        for issue in issues:
            print(f"- {issue}")
    else:
        print("No issues found!")