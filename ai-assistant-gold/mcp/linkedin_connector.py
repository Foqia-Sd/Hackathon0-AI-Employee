"""
LinkedIn MCP connector for posting functionality for the Silver-tier Functional AI Assistant
"""

import asyncio
import aiohttp
import time
from typing import Dict, List, Optional, Any
from dataclasses import dataclass
from enum import Enum
import json
import logging

from ..models import Item


class LinkedInPostType(Enum):
    """Types of LinkedIn posts."""
    ARTICLE = "article"
    TEXT = "text"
    IMAGE = "image"
    VIDEO = "video"


@dataclass
class LinkedInPostResponse:
    """Response from LinkedIn post submission."""
    success: bool
    post_id: Optional[str] = None
    message: Optional[str] = None
    error_code: Optional[str] = None
    timestamp: float = time.time()


class LinkedInConnectorError(Exception):
    """Custom exception for LinkedIn connector operations."""
    pass


class LinkedInMCPConnector:
    """
    MCP connector for LinkedIn posting functionality.
    Handles authentication, rate limiting, post submission, and error handling.
    """

    def __init__(self, access_token: str, rate_limit_per_minute: int = 10):
        self.access_token = access_token
        self.rate_limit_per_minute = rate_limit_per_minute
        self.posts_this_minute = 0
        self.last_rate_check = time.time()
        self.session = None

        # LinkedIn API endpoints
        self.base_url = "https://api.linkedin.com/v2"
        self.post_endpoint = f"{self.base_url}/posts"
        self.ugc_posts_endpoint = f"{self.base_url}/ugcPosts"
        self.people_endpoint = f"{self.base_url}/me"

        # Set up logging
        self.logger = logging.getLogger(__name__)

    async def __aenter__(self):
        """Async context manager entry."""
        self.session = aiohttp.ClientSession()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        if self.session:
            await self.session.close()

    async def _check_rate_limit(self):
        """Check and enforce rate limiting."""
        current_time = time.time()

        # Reset counter if more than a minute has passed
        if current_time - self.last_rate_check > 60:
            self.posts_this_minute = 0
            self.last_rate_check = current_time

        # Check if we've exceeded the rate limit
        if self.posts_this_minute >= self.rate_limit_per_minute:
            sleep_time = 60 - (current_time - self.last_rate_check)
            if sleep_time > 0:
                await asyncio.sleep(sleep_time)
                self.posts_this_minute = 0
                self.last_rate_check = time.time()

    async def _make_request(self, method: str, url: str, **kwargs) -> Dict[str, Any]:
        """Make an authenticated request to LinkedIn API."""
        await self._check_rate_limit()

        headers = kwargs.get('headers', {})
        headers['Authorization'] = f'Bearer {self.access_token}'
        headers['Content-Type'] = 'application/json'
        headers['X-Restli-Protocol-Version'] = '2.0.0'
        kwargs['headers'] = headers

        if not self.session:
            self.session = aiohttp.ClientSession()

        max_retries = 3
        retry_delay = 1  # seconds

        for attempt in range(max_retries):
            try:
                async with self.session.request(method, url, **kwargs) as response:
                    response_text = await response.text()

                    # Increment rate limit counter
                    self.posts_this_minute += 1

                    # Check if request was successful
                    if response.status in [200, 201, 202]:
                        try:
                            return json.loads(response_text) if response_text else {}
                        except json.JSONDecodeError:
                            return {"status": response.status, "message": "Success"}
                    elif response.status == 429:  # Rate limited
                        # Handle rate limiting by waiting and retrying
                        self.logger.warning(f"Rate limited by LinkedIn API. Waiting {retry_delay}s before retry.")
                        await asyncio.sleep(retry_delay)
                        retry_delay *= 2  # Exponential backoff
                        continue
                    elif response.status in [500, 502, 503, 504]:  # Server errors
                        # Retry for server errors
                        self.logger.warning(f"Server error {response.status} from LinkedIn API. Attempt {attempt + 1}/{max_retries}")
                        await asyncio.sleep(retry_delay)
                        retry_delay *= 2  # Exponential backoff
                        continue
                    else:
                        # Log error for debugging
                        self.logger.error(f"LinkedIn API error: {response.status} - {response_text}")
                        raise LinkedInConnectorError(f"LinkedIn API error: {response.status} - {response_text}")

            except aiohttp.ClientError as e:
                self.logger.error(f"Network error during LinkedIn API call: {str(e)}")

                # Retry for network errors
                if attempt < max_retries - 1:
                    self.logger.info(f"Retrying request after network error (attempt {attempt + 1}/{max_retries})")
                    await asyncio.sleep(retry_delay)
                    retry_delay *= 2  # Exponential backoff
                else:
                    raise LinkedInConnectorError(f"Network error: {str(e)}")

        # If we get here, all retries have failed
        raise LinkedInConnectorError(f"Failed to complete request after {max_retries} attempts")

    async def submit_post(self, content: str, post_type: LinkedInPostType = LinkedInPostType.TEXT,
                         visibility: str = "PUBLIC", title: str = None) -> LinkedInPostResponse:
        """
        Submit a post to LinkedIn.

        Args:
            content: Content of the post
            post_type: Type of post to submit
            visibility: Visibility setting ("PUBLIC", "CONNECTIONS_ONLY", etc.)
            title: Title for the post (required for articles)

        Returns:
            LinkedInPostResponse with success status and details
        """
        try:
            # Validate inputs
            if not content or len(content.strip()) == 0:
                raise LinkedInConnectorError("Content cannot be empty")

            if len(content) > 2500:  # LinkedIn's approximate limit
                raise LinkedInConnectorError("Content exceeds LinkedIn's character limit (approximately 2500 characters)")

            if post_type == LinkedInPostType.ARTICLE and not title:
                raise LinkedInConnectorError("Title is required for article posts")

            if visibility not in ["PUBLIC", "CONNECTIONS_ONLY", "AUTHENTICATED_FOLLOWERS"]:
                raise LinkedInConnectorError(f"Invalid visibility setting: {visibility}")

            # Prepare the post payload based on type
            if post_type == LinkedInPostType.TEXT:
                self.logger.info("Creating text post payload")
                payload = await self._create_text_post_payload(content, visibility)
            elif post_type == LinkedInPostType.ARTICLE:
                self.logger.info("Creating article post payload")
                payload = await self._create_article_post_payload(title, content, visibility)
            else:
                raise LinkedInConnectorError(f"Unsupported post type: {post_type}")

            # Log the payload for debugging (without exposing sensitive data)
            self.logger.debug(f"Submitting LinkedIn post with {len(content)} characters")

            # Make the API call
            response_data = await self._make_request('POST', self.post_endpoint, json=payload)

            # Parse the response
            post_id = response_data.get('id') or response_data.get('results', {}).get('id')

            self.logger.info(f"Successfully submitted LinkedIn post with ID: {post_id}")
            return LinkedInPostResponse(
                success=True,
                post_id=post_id,
                message="Post submitted successfully"
            )

        except LinkedInConnectorError as e:
            # Log LinkedIn-specific errors
            self.logger.error(f"LinkedIn-specific error submitting post: {str(e)}")
            return LinkedInPostResponse(
                success=False,
                message=str(e),
                error_code="LINKEDIN_ERROR"
            )
        except Exception as e:
            # Log unexpected errors
            self.logger.error(f"Unexpected error submitting LinkedIn post: {str(e)}")
            return LinkedInPostResponse(
                success=False,
                message=f"Failed to submit post: {str(e)}",
                error_code="UNEXPECTED_ERROR"
            )

    async def submit_post_with_retry(self, content: str, post_type: LinkedInPostType = LinkedInPostType.TEXT,
                                   visibility: str = "PUBLIC", title: str = None, max_attempts: int = 3) -> LinkedInPostResponse:
        """
        Submit a post to LinkedIn with automatic retry logic on transient failures.

        Args:
            content: Content of the post
            post_type: Type of post to submit
            visibility: Visibility setting
            title: Title for the post (required for articles)
            max_attempts: Maximum number of attempts to submit the post

        Returns:
            LinkedInPostResponse with success status and details
        """
        last_response = None

        for attempt in range(max_attempts):
            self.logger.info(f"Attempt {attempt + 1}/{max_attempts} to submit LinkedIn post")
            response = await self.submit_post(content, post_type, visibility, title)

            # If successful or if it's a permanent error, return the response
            if response.success or response.error_code in ["LINKEDIN_ERROR"]:
                return response

            # If it's a temporary error, wait before retrying
            if attempt < max_attempts - 1:
                wait_time = 2 ** attempt  # Exponential backoff
                self.logger.info(f"Retrying post submission in {wait_time}s (attempt {attempt + 1})")
                await asyncio.sleep(wait_time)

            last_response = response

        # If we've exhausted all attempts, return the last response
        return last_response

    async def _create_text_post_payload(self, content: str, visibility: str) -> Dict[str, Any]:
        """Create payload for a text post."""
        # Get the actor (user's URN)
        actor_urn = await self._get_user_urn()

        payload = {
            "author": actor_urn,
            "lifecycleState": "PUBLISHED",
            "specificContent": {
                "com.linkedin.ugc.ShareContent": {
                    "shareCommentary": {
                        "text": content
                    },
                    "shareMediaCategory": "NONE"
                }
            },
            "visibility": {
                "com.linkedin.ugc.MemberNetworkVisibility": visibility
            }
        }

        return payload

    async def _create_article_post_payload(self, title: str, content: str, visibility: str) -> Dict[str, Any]:
        """Create payload for an article post."""
        # Get the actor (user's URN)
        actor_urn = await self._get_user_urn()

        payload = {
            "author": actor_urn,
            "lifecycleState": "PUBLISHED",
            "specificContent": {
                "com.linkedin.ugc.ShareContent": {
                    "shareCommentary": {
                        "text": f"{title}\n\n{content}"
                    },
                    "shareMediaCategory": "ARTICLE",
                    "media": [
                        {
                            "status": "READY",
                            "description": {
                                "text": content[:255]  # Description has length limits
                            },
                            "originalUrl": "",  # Placeholder, would be actual URL if publishing external article
                            "title": {
                                "text": title
                            }
                        }
                    ]
                }
            },
            "visibility": {
                "com.linkedin.ugc.MemberNetworkVisibility": visibility
            }
        }

        return payload

    async def _get_user_urn(self) -> str:
        """Get the user's URN for author identification."""
        try:
            response = await self._make_request('GET', self.people_endpoint)
            user_id = response.get('id')
            if not user_id:
                raise LinkedInConnectorError("Could not retrieve user ID from LinkedIn")

            return f"urn:li:person:{user_id}"
        except Exception as e:
            raise LinkedInConnectorError(f"Failed to get user URN: {str(e)}")

    async def get_post_status(self, post_id: str) -> Dict[str, Any]:
        """
        Get the status of a submitted post.

        Args:
            post_id: ID of the post to check

        Returns:
            Dictionary with post status information
        """
        url = f"{self.post_endpoint}/{post_id}"

        try:
            response = await self._make_request('GET', url)
            return {
                "success": True,
                "post_data": response,
                "status": "available"
            }
        except LinkedInConnectorError as e:
            return {
                "success": False,
                "error": str(e),
                "status": "error"
            }

    async def get_post_analytics(self, post_id: str) -> Dict[str, Any]:
        """
        Get analytics for a specific post.

        Args:
            post_id: ID of the post to get analytics for

        Returns:
            Dictionary with post analytics
        """
        # LinkedIn UGC Posts Analytics endpoint
        url = f"{self.base_url}/socialActions/{post_id}/statistics"

        try:
            response = await self._make_request('GET', url)
            return {
                "success": True,
                "analytics": response,
                "post_id": post_id
            }
        except LinkedInConnectorError as e:
            return {
                "success": False,
                "error": str(e),
                "post_id": post_id
            }

    async def get_post_engagement(self, post_id: str) -> Dict[str, Any]:
        """
        Get engagement metrics for a post (likes, comments, shares).

        Args:
            post_id: ID of the post to get engagement for

        Returns:
            Dictionary with engagement metrics
        """
        # Get post details to extract engagement information
        post_details = await self.get_post_status(post_id)

        if not post_details["success"]:
            return {
                "success": False,
                "error": post_details["error"],
                "post_id": post_id
            }

        # Extract engagement metrics from post data
        post_data = post_details.get("post_data", {})
        engagement_metrics = {}

        # Engagement counts are typically in the socialActions section
        # This is a simplified approach - actual implementation would need to query the correct endpoint
        try:
            # Standard LinkedIn engagement metrics
            engagement_metrics = {
                "likes": post_data.get("likesCount", 0),
                "comments": post_data.get("commentsCount", 0),
                "shares": post_data.get("resharesCount", 0),
                "impressions": post_data.get("impressionCount", 0),
                "engagement_rate": post_data.get("engagementRate", 0.0)
            }
        except Exception as e:
            self.logger.warning(f"Could not extract engagement metrics: {str(e)}")
            engagement_metrics = {
                "likes": 0,
                "comments": 0,
                "shares": 0,
                "impressions": 0,
                "engagement_rate": 0.0
            }

        return {
            "success": True,
            "engagement": engagement_metrics,
            "post_id": post_id
        }

    async def track_post_success(self, post_id: str, timeout: int = 3600) -> Dict[str, Any]:
        """
        Track the success of a post over time.

        Args:
            post_id: ID of the post to track
            timeout: Maximum time to track the post (in seconds)

        Returns:
            Dictionary with success tracking results
        """
        start_time = time.time()
        tracking_results = {
            "post_id": post_id,
            "tracking_start": start_time,
            "time_series_data": [],
            "final_metrics": {}
        }

        # Initial check
        initial_engagement = await self.get_post_engagement(post_id)
        if initial_engagement["success"]:
            tracking_results["time_series_data"].append({
                "timestamp": time.time(),
                "metrics": initial_engagement["engagement"]
            })

        # Continue tracking for the specified duration
        while time.time() - start_time < timeout:
            await asyncio.sleep(300)  # Check every 5 minutes
            engagement = await self.get_post_engagement(post_id)

            if engagement["success"]:
                tracking_results["time_series_data"].append({
                    "timestamp": time.time(),
                    "metrics": engagement["engagement"]
                })

                # Update final metrics
                tracking_results["final_metrics"] = engagement["engagement"]

        return tracking_results

    async def collect_feedback(self, post_id: str, time_window_hours: int = 24) -> Dict[str, Any]:
        """
        Collect feedback for a post (comments, reactions) within a time window.

        Args:
            post_id: ID of the post to collect feedback for
            time_window_hours: Time window in hours to collect feedback

        Returns:
            Dictionary with feedback data
        """
        feedback = {
            "post_id": post_id,
            "comments": [],
            "reactions": [],
            "mentions": [],
            "summary": {}
        }

        try:
            # Get engagement data
            engagement_data = await self.get_post_engagement(post_id)
            if engagement_data["success"]:
                feedback["summary"]["engagement_metrics"] = engagement_data["engagement"]

            # Get comments (this would require a different endpoint in real implementation)
            # For now, we'll simulate getting comments data
            comments_url = f"{self.base_url}/socialActions/{post_id}/comments"
            try:
                comments_response = await self._make_request('GET', comments_url)
                feedback["comments"] = comments_response.get("elements", [])
            except LinkedInConnectorError:
                # Comments might not be available through this endpoint
                # This is expected as LinkedIn's API for comments is complex
                self.logger.info(f"Comments not available for post {post_id} through this endpoint")

            # Create a summary of feedback
            feedback["summary"]["total_comments"] = len(feedback["comments"])
            feedback["summary"]["collection_period_hours"] = time_window_hours

        except Exception as e:
            self.logger.error(f"Error collecting feedback for post {post_id}: {str(e)}")
            feedback["error"] = str(e)

        return feedback

    async def generate_post_report(self, post_id: str) -> Dict[str, Any]:
        """
        Generate a comprehensive report for a post.

        Args:
            post_id: ID of the post to generate report for

        Returns:
            Dictionary with comprehensive post report
        """
        report = {
            "post_id": post_id,
            "generated_at": time.time(),
            "basic_info": {},
            "engagement_metrics": {},
            "analytics": {},
            "feedback_summary": {},
            "recommendations": []
        }

        # Get basic post info
        post_status = await self.get_post_status(post_id)
        if post_status["success"]:
            report["basic_info"] = post_status["post_data"]

        # Get engagement metrics
        engagement = await self.get_post_engagement(post_id)
        if engagement["success"]:
            report["engagement_metrics"] = engagement["engagement"]

        # Get analytics
        analytics = await self.get_post_analytics(post_id)
        if analytics["success"]:
            report["analytics"] = analytics["analytics"]

        # Collect feedback
        feedback = await self.collect_feedback(post_id, time_window_hours=24)
        report["feedback_summary"] = {
            "total_comments": feedback["summary"].get("total_comments", 0),
            "engagement_score": self._calculate_engagement_score(report["engagement_metrics"])
        }

        # Generate recommendations based on metrics
        report["recommendations"] = self._generate_recommendations(report)

        return report

    def _calculate_engagement_score(self, engagement_metrics: Dict[str, Any]) -> float:
        """
        Calculate an engagement score based on metrics.

        Args:
            engagement_metrics: Dictionary with engagement metrics

        Returns:
            Engagement score (0.0 to 1.0)
        """
        likes = engagement_metrics.get("likes", 0)
        comments = engagement_metrics.get("comments", 0)
        shares = engagement_metrics.get("shares", 0)
        impressions = engagement_metrics.get("impressions", 1)  # Avoid division by zero

        # Weighted scoring formula
        weighted_score = (likes * 1 + comments * 3 + shares * 5) / impressions if impressions > 0 else 0
        # Normalize to 0-1 scale
        normalized_score = min(weighted_score, 1.0)

        return normalized_score

    def _generate_recommendations(self, report: Dict[str, Any]) -> List[str]:
        """
        Generate recommendations based on post performance.

        Args:
            report: Post report dictionary

        Returns:
            List of recommendations
        """
        recommendations = []
        engagement_metrics = report.get("engagement_metrics", {})
        engagement_score = report["feedback_summary"].get("engagement_score", 0)

        if engagement_score < 0.01:  # Very low engagement
            recommendations.append("Low engagement detected. Consider using more compelling headlines or visuals in future posts.")
            recommendations.append("Try adding more specific calls-to-action to encourage interaction.")
        elif engagement_score < 0.05:  # Moderate engagement
            recommendations.append("Moderate engagement achieved. Experiment with different content formats to improve results.")
        else:  # Good engagement
            recommendations.append("Good engagement achieved! Consider replicating this content style in future posts.")

        # Comment-specific recommendations
        comments_count = engagement_metrics.get("comments", 0)
        if comments_count < 3:
            recommendations.append("Low comment count. Try asking more open-ended questions to encourage discussion.")

        # Share-specific recommendations
        shares_count = engagement_metrics.get("shares", 0)
        if shares_count < 2:
            recommendations.append("Low share count. Consider adding more value-driven content that people want to share.")

        return recommendations

    async def delete_post(self, post_id: str) -> bool:
        """
        Delete a post from LinkedIn.

        Args:
            post_id: ID of the post to delete

        Returns:
            True if successful, False otherwise
        """
        url = f"{self.post_endpoint}/{post_id}"

        try:
            await self._make_request('DELETE', url)
            return True
        except LinkedInConnectorError:
            return False

    async def get_my_posts(self, count: int = 10) -> List[Dict[str, Any]]:
        """
        Retrieve the user's recent posts.

        Args:
            count: Number of posts to retrieve (max 100)

        Returns:
            List of post dictionaries
        """
        # Note: LinkedIn API doesn't have a simple "get my posts" endpoint
        # This is a simplified implementation - in reality, this would require
        # more complex querying or tracking locally
        try:
            # This would typically require constructing a more complex query
            # For now, we'll return an empty list as a placeholder
            self.logger.warning("Getting user's posts requires complex querying that's not implemented in this basic connector")
            return []
        except Exception as e:
            self.logger.error(f"Error retrieving user posts: {str(e)}")
            return []


# Example usage and testing
async def test_linkedin_connector():
    """Test function for the LinkedIn connector."""
    # Note: This is just for demonstration - you'd need a real access token
    # access_token = "your_actual_access_token_here"

    print("LinkedIn Connector Test Suite")
    print("=" * 40)

    # Example of how to use the connector
    print("1. Connector initialization example:")
    print("# connector = LinkedInMCPConnector(access_token='fake_token')")

    print("\n2. Post submission example:")
    print("""
content = "Just learned about the power of AI assistants in business operations!"
async with LinkedInMCPConnector(access_token='fake_token') as connector:
    response = await connector.submit_post(
        content=content,
        post_type=LinkedInPostType.TEXT,
        visibility="PUBLIC"
    )
    print(f"Post submitted: {response.success}")
    print(f"Post ID: {response.post_id}")
    print(f"Message: {response.message}")
""")

    print("\n3. Rate limiting example:")
    print("# The connector automatically handles rate limiting based on the configured limit")


if __name__ == "__main__":
    # Run the test
    asyncio.run(test_linkedin_connector())