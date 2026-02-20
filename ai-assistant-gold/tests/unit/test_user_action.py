"""
Unit tests for the UserAction data model and AuditTrail
"""

import pytest
from datetime import datetime, timedelta
import time
from src.ai_assistant_silver.models.user_action import UserAction, AuditTrail, ActionType


class TestUserActionCreation:
    """Test UserAction model creation"""

    def test_create_user_action_with_required_fields(self):
        """Test creating a user action with required fields"""
        action = UserAction(
            action_type=ActionType.CREATE,
            action_target="item_12345",
            action_description="Created new item",
            user_id="user_001"
        )

        assert action.action_type == ActionType.CREATE
        assert action.action_target == "item_12345"
        assert action.action_description == "Created new item"
        assert action.user_id == "user_001"
        assert action.user_role == "user"
        assert action.is_successful is True

    def test_create_user_action_with_all_fields(self):
        """Test creating a user action with all fields"""
        old_vals = {"status": "inbox"}
        new_vals = {"status": "needs_action"}
        metadata = {"source": "cli", "command": "move_item"}

        action = UserAction(
            action_type=ActionType.UPDATE,
            action_target="item_12345",
            action_description="Updated item status",
            user_id="user_001",
            user_role="admin",
            source_ip="192.168.1.100",
            user_agent="Mozilla/5.0",
            session_id="sess_123",
            old_values=old_vals,
            new_values=new_vals,
            metadata=metadata
        )

        assert action.action_type == ActionType.UPDATE
        assert action.user_role == "admin"
        assert action.source_ip == "192.168.1.100"
        assert action.old_values == old_vals
        assert action.new_values == new_vals
        assert action.metadata == metadata

    def test_user_action_id_is_unique(self):
        """Test that each action gets a unique ID"""
        action1 = UserAction(
            action_type=ActionType.CREATE,
            action_target="target1",
            action_description="Action 1",
            user_id="user1"
        )
        action2 = UserAction(
            action_type=ActionType.READ,
            action_target="target2",
            action_description="Action 2",
            user_id="user2"
        )

        assert action1.id != action2.id


class TestUserActionValidation:
    """Test UserAction validation"""

    def test_action_target_cannot_be_empty(self):
        """Test that action_target cannot be empty"""
        with pytest.raises(ValueError):
            UserAction(
                action_type=ActionType.CREATE,
                action_target="",
                action_description="Description",
                user_id="user"
            )

    def test_action_description_cannot_be_empty(self):
        """Test that action_description cannot be empty"""
        with pytest.raises(ValueError):
            UserAction(
                action_type=ActionType.CREATE,
                action_target="target",
                action_description="",
                user_id="user"
            )

    def test_user_id_cannot_be_empty(self):
        """Test that user_id cannot be empty"""
        with pytest.raises(ValueError):
            UserAction(
                action_type=ActionType.CREATE,
                action_target="target",
                action_description="Description",
                user_id=""
            )

    def test_action_type_enum_validation(self):
        """Test that action_type must be a valid ActionType"""
        for action_type in ActionType:
            action = UserAction(
                action_type=action_type,
                action_target="target",
                action_description="Description",
                user_id="user"
            )
            assert action.action_type == action_type

        with pytest.raises(ValueError):
            UserAction(
                action_type="invalid_action",
                action_target="target",
                action_description="Description",
                user_id="user"
            )

    def test_duration_ms_must_be_non_negative(self):
        """Test that duration_ms must be non-negative"""
        action = UserAction(
            action_type=ActionType.CREATE,
            action_target="target",
            action_description="Description",
            user_id="user",
            duration_ms=1000
        )
        assert action.duration_ms == 1000

        with pytest.raises(ValueError):
            UserAction(
                action_type=ActionType.CREATE,
                action_target="target",
                action_description="Description",
                user_id="user",
                duration_ms=-1
            )


class TestUserActionMethods:
    """Test UserAction methods"""

    def test_mark_failure(self):
        """Test marking an action as failed"""
        action = UserAction(
            action_type=ActionType.CREATE,
            action_target="target",
            action_description="Description",
            user_id="user"
        )

        assert action.is_successful is True
        assert action.error_message is None

        action.mark_failure("Permission denied")

        assert action.is_successful is False
        assert action.error_message == "Permission denied"
        assert action.duration_ms is not None

    def test_record_changes(self):
        """Test recording changes made during action"""
        action = UserAction(
            action_type=ActionType.UPDATE,
            action_target="item_123",
            action_description="Updated fields",
            user_id="user_001"
        )

        old_vals = {"priority": 1, "status": "inbox"}
        new_vals = {"priority": 3, "status": "needs_action"}

        action.record_changes(old_vals, new_vals)

        assert action.old_values == old_vals
        assert action.new_values == new_vals

    def test_calculate_duration(self):
        """Test calculating action duration"""
        action = UserAction(
            action_type=ActionType.CREATE,
            action_target="target",
            action_description="Description",
            user_id="user"
        )

        assert action.duration_ms is None

        time.sleep(0.01)  # Sleep for 10ms

        action.calculate_duration()

        assert action.duration_ms is not None
        assert action.duration_ms > 0

    def test_calculate_duration_with_existing_value(self):
        """Test that calculate_duration preserves existing duration"""
        action = UserAction(
            action_type=ActionType.CREATE,
            action_target="target",
            action_description="Description",
            user_id="user",
            duration_ms=5000
        )

        action.calculate_duration()

        # Should not override existing duration
        assert action.duration_ms == 5000


class TestUserActionEnums:
    """Test ActionType enum"""

    def test_action_type_enum_values(self):
        """Test all ActionType enum values"""
        expected_values = {
            ActionType.CREATE: "create",
            ActionType.READ: "read",
            ActionType.UPDATE: "update",
            ActionType.DELETE: "delete",
            ActionType.APPROVE: "approve",
            ActionType.REJECT: "reject",
            ActionType.EXECUTE: "execute",
            ActionType.MOVE_ITEM: "move_item",
            ActionType.CHANGE_STATUS: "change_status",
            ActionType.LOGIN: "login",
            ActionType.LOGOUT: "logout"
        }

        for action_type, expected_value in expected_values.items():
            assert action_type.value == expected_value


class TestAuditTrailCreation:
    """Test AuditTrail model creation"""

    def test_create_audit_trail(self):
        """Test creating an audit trail"""
        trail = AuditTrail()

        assert trail.id is not None
        assert trail.created_at is not None
        assert trail.actions == []

    def test_audit_trail_id_is_unique(self):
        """Test that each audit trail gets a unique ID"""
        trail1 = AuditTrail()
        trail2 = AuditTrail()

        assert trail1.id != trail2.id


class TestAuditTrailMethods:
    """Test AuditTrail methods"""

    def test_add_action(self):
        """Test adding actions to audit trail"""
        trail = AuditTrail()
        action = UserAction(
            action_type=ActionType.CREATE,
            action_target="target",
            action_description="Description",
            user_id="user"
        )

        trail.add_action(action)

        assert len(trail.actions) == 1
        assert trail.actions[0] == action

    def test_add_multiple_actions(self):
        """Test adding multiple actions to audit trail"""
        trail = AuditTrail()
        actions = []

        for i in range(5):
            action = UserAction(
                action_type=ActionType.UPDATE,
                action_target=f"target_{i}",
                action_description=f"Action {i}",
                user_id=f"user_{i}"
            )
            actions.append(action)
            trail.add_action(action)

        assert len(trail.actions) == 5
        for i, action in enumerate(trail.actions):
            assert action.action_target == f"target_{i}"

    def test_filter_by_user(self):
        """Test filtering actions by user ID"""
        trail = AuditTrail()

        # Add actions from different users
        action1 = UserAction(
            action_type=ActionType.CREATE,
            action_target="target1",
            action_description="Action 1",
            user_id="user_001"
        )
        action2 = UserAction(
            action_type=ActionType.UPDATE,
            action_target="target2",
            action_description="Action 2",
            user_id="user_002"
        )
        action3 = UserAction(
            action_type=ActionType.DELETE,
            action_target="target3",
            action_description="Action 3",
            user_id="user_001"
        )

        trail.add_action(action1)
        trail.add_action(action2)
        trail.add_action(action3)

        # Filter by user_001
        user_001_actions = trail.filter_by_user("user_001")

        assert len(user_001_actions) == 2
        assert all(action.user_id == "user_001" for action in user_001_actions)

    def test_filter_by_type(self):
        """Test filtering actions by action type"""
        trail = AuditTrail()

        # Add different action types
        action1 = UserAction(
            action_type=ActionType.CREATE,
            action_target="target1",
            action_description="Create",
            user_id="user1"
        )
        action2 = UserAction(
            action_type=ActionType.UPDATE,
            action_target="target2",
            action_description="Update",
            user_id="user2"
        )
        action3 = UserAction(
            action_type=ActionType.CREATE,
            action_target="target3",
            action_description="Create",
            user_id="user3"
        )

        trail.add_action(action1)
        trail.add_action(action2)
        trail.add_action(action3)

        # Filter by CREATE
        create_actions = trail.filter_by_type(ActionType.CREATE)

        assert len(create_actions) == 2
        assert all(action.action_type == ActionType.CREATE for action in create_actions)

    def test_filter_by_date_range(self):
        """Test filtering actions by date range"""
        trail = AuditTrail()

        # Create actions with different timestamps
        now = datetime.now()
        action1 = UserAction(
            action_type=ActionType.CREATE,
            action_target="target1",
            action_description="Old action",
            user_id="user1",
            timestamp=now - timedelta(hours=2)
        )
        action2 = UserAction(
            action_type=ActionType.UPDATE,
            action_target="target2",
            action_description="Recent action",
            user_id="user2",
            timestamp=now - timedelta(minutes=5)
        )
        action3 = UserAction(
            action_type=ActionType.DELETE,
            action_target="target3",
            action_description="Future action",
            user_id="user3",
            timestamp=now + timedelta(hours=1)
        )

        trail.add_action(action1)
        trail.add_action(action2)
        trail.add_action(action3)

        # Filter for last hour
        one_hour_ago = now - timedelta(hours=1)
        recent_actions = trail.filter_by_date_range(one_hour_ago, now + timedelta(minutes=1))

        assert len(recent_actions) == 1
        assert recent_actions[0].action_target == "target2"

    def test_get_actions_for_target(self):
        """Test getting all actions for a specific target"""
        trail = AuditTrail()

        # Add actions for different targets
        action1 = UserAction(
            action_type=ActionType.CREATE,
            action_target="item_123",
            action_description="Create item",
            user_id="user1"
        )
        action2 = UserAction(
            action_type=ActionType.UPDATE,
            action_target="item_123",
            action_description="Update item",
            user_id="user2"
        )
        action3 = UserAction(
            action_type=ActionType.DELETE,
            action_target="item_456",
            action_description="Delete item",
            user_id="user3"
        )

        trail.add_action(action1)
        trail.add_action(action2)
        trail.add_action(action3)

        # Get all actions for item_123
        item_actions = trail.get_actions_for_target("item_123")

        assert len(item_actions) == 2
        assert all(action.action_target == "item_123" for action in item_actions)


class TestAuditTrailIntegration:
    """Integration tests for audit trail"""

    def test_complete_audit_trail_workflow(self):
        """Test a complete audit trail workflow"""
        trail = AuditTrail()

        # Simulate a complete item workflow
        actions = [
            UserAction(
                action_type=ActionType.CREATE,
                action_target="item_001",
                action_description="Created new item",
                user_id="user_001",
                user_role="admin"
            ),
            UserAction(
                action_type=ActionType.UPDATE,
                action_target="item_001",
                action_description="Updated priority",
                user_id="user_001",
                user_role="admin",
                old_values={"priority": 1},
                new_values={"priority": 3}
            ),
            UserAction(
                action_type=ActionType.MOVE_ITEM,
                action_target="item_001",
                action_description="Moved to needs_action",
                user_id="user_001",
                user_role="admin"
            ),
            UserAction(
                action_type=ActionType.APPROVE,
                action_target="item_001",
                action_description="Approved item",
                user_id="user_002",
                user_role="approver"
            )
        ]

        for action in actions:
            trail.add_action(action)

        # Verify trail has all actions
        assert len(trail.actions) == 4

        # Verify we can filter
        user_001_actions = trail.filter_by_user("user_001")
        assert len(user_001_actions) == 3

        # Verify we can get target actions
        item_actions = trail.get_actions_for_target("item_001")
        assert len(item_actions) == 4
