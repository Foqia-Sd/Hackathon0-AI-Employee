"""
Setup Wizard for initial configuration of the Silver-tier Functional AI Assistant
Interactive setup for new installations
"""

import logging
import json
from pathlib import Path
from typing import Dict, Any, Optional
from enum import Enum


class SetupStep(str, Enum):
    """Setup wizard steps"""
    WELCOME = "welcome"
    VAULT_PATH = "vault_path"
    CREDENTIALS = "credentials"
    SERVICES = "services"
    BACKUP = "backup"
    SECURITY = "security"
    CONFIRM = "confirm"
    COMPLETE = "complete"


class SetupWizard:
    """Interactive setup wizard for initial configuration"""

    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.config: Dict[str, Any] = {}
        self.current_step = SetupStep.WELCOME

    def run(self) -> Dict[str, Any]:
        """Run the setup wizard"""
        print("\n" + "="*60)
        print("Silver-tier Functional AI Assistant - Setup Wizard")
        print("="*60 + "\n")

        try:
            self._step_welcome()
            self._step_vault_path()
            self._step_credentials()
            self._step_services()
            self._step_backup()
            self._step_security()
            self._step_confirm()
            self._step_complete()
            return self.config
        except KeyboardInterrupt:
            print("\n\nSetup cancelled by user.")
            return {}

    def _step_welcome(self):
        """Welcome step"""
        print("Welcome to the Silver-tier Functional AI Assistant!")
        print("\nThis wizard will guide you through the initial setup process.")
        print("You'll be asked to provide configuration for:")
        print("  • Vault storage location")
        print("  • External service credentials")
        print("  • Backup settings")
        print("  • Security preferences\n")

        input("Press Enter to continue...")
        print()

    def _step_vault_path(self):
        """Configure vault path"""
        print("Step 1: Vault Storage Location")
        print("-" * 40)
        print("\nThe vault stores all AI assistant data, items, and plans.")

        default_path = str(Path.home() / ".ai_assistant" / "vault")
        path = input(f"Enter vault path [{default_path}]: ").strip()

        if not path:
            path = default_path

        vault_path = Path(path)
        try:
            vault_path.mkdir(parents=True, exist_ok=True)
            self.config["vault_path"] = str(vault_path)
            print(f"✓ Vault path set to: {vault_path}\n")
        except Exception as error:
            print(f"✗ Failed to create vault directory: {error}\n")
            self._step_vault_path()  # Retry

    def _step_credentials(self):
        """Configure credentials"""
        print("Step 2: External Service Credentials")
        print("-" * 40)
        print("\nConfigure credentials for external services.")
        print("(Leave blank to skip)\n")

        credentials = {}

        # Gmail
        gmail_email = input("Gmail email address: ").strip()
        if gmail_email:
            credentials["gmail_email"] = gmail_email
            print("✓ Gmail email configured")

        # LinkedIn
        linkedin_user = input("LinkedIn username: ").strip()
        if linkedin_user:
            credentials["linkedin_username"] = linkedin_user
            print("✓ LinkedIn username configured")

        self.config["credentials"] = credentials
        print()

    def _step_services(self):
        """Configure external services"""
        print("Step 3: External Services")
        print("-" * 40)
        print("\nConfigure integration with external services.\n")

        services = {}

        # Gmail API
        use_gmail = input("Enable Gmail integration? (y/n) [y]: ").strip().lower()
        if use_gmail != "n":
            services["gmail"] = {
                "enabled": True,
                "poll_interval_minutes": 15
            }
            print("✓ Gmail integration enabled")

        # LinkedIn API
        use_linkedin = input("Enable LinkedIn integration? (y/n) [n]: ").strip().lower()
        if use_linkedin == "y":
            services["linkedin"] = {
                "enabled": True,
                "poll_interval_minutes": 60
            }
            print("✓ LinkedIn integration enabled")

        self.config["services"] = services
        print()

    def _step_backup(self):
        """Configure backup settings"""
        print("Step 4: Backup Settings")
        print("-" * 40)
        print("\nConfigure backup and recovery settings.\n")

        default_backup = str(Path.home() / ".ai_assistant" / "backups")
        backup_path = input(f"Backup directory [{default_backup}]: ").strip()

        if not backup_path:
            backup_path = default_backup

        try:
            Path(backup_path).mkdir(parents=True, exist_ok=True)
            frequency = input("Backup frequency (daily/weekly) [daily]: ").strip().lower()
            if frequency not in ["daily", "weekly"]:
                frequency = "daily"

            self.config["backup"] = {
                "enabled": True,
                "path": backup_path,
                "frequency": frequency,
                "retention_days": 30
            }
            print(f"✓ Backup configured: {frequency} to {backup_path}\n")
        except Exception as error:
            print(f"✗ Failed to configure backups: {error}\n")

    def _step_security(self):
        """Configure security settings"""
        print("Step 5: Security Settings")
        print("-" * 40)
        print("\nConfigure security preferences.\n")

        security = {}

        # Credential storage
        print("Credential storage method:")
        print("  1. OS Keychain (most secure)")
        print("  2. Encrypted file (balanced)")
        print("  3. Memory only (least secure)")

        choice = input("Select storage method [1]: ").strip()
        if choice == "1":
            security["credential_storage"] = "os_keychain"
        elif choice == "2":
            security["credential_storage"] = "encrypted_file"
        else:
            security["credential_storage"] = "memory_only"
        print(f"✓ Credential storage set to: {security['credential_storage']}")

        # Encryption
        use_encryption = input("Enable data encryption? (y/n) [y]: ").strip().lower()
        security["encryption_enabled"] = use_encryption != "n"
        if security["encryption_enabled"]:
            print("✓ Data encryption enabled")

        # Audit logging
        use_audit = input("Enable audit logging? (y/n) [y]: ").strip().lower()
        security["audit_logging_enabled"] = use_audit != "n"
        if security["audit_logging_enabled"]:
            print("✓ Audit logging enabled")

        self.config["security"] = security
        print()

    def _step_confirm(self):
        """Confirm configuration"""
        print("Step 6: Review Configuration")
        print("-" * 40)
        print("\nPlease review your configuration:\n")

        print(json.dumps(self.config, indent=2))
        print()

        confirm = input("Is this configuration correct? (y/n) [y]: ").strip().lower()
        if confirm == "n":
            print("Setup cancelled. Please restart the wizard.\n")
            raise KeyboardInterrupt

    def _step_complete(self):
        """Complete setup"""
        print("Step 7: Setup Complete")
        print("-" * 40)
        print("\n✓ Setup completed successfully!\n")

        config_file = Path.home() / ".ai_assistant" / "config.json"
        try:
            config_file.parent.mkdir(parents=True, exist_ok=True)
            with open(config_file, "w") as f:
                json.dump(self.config, f, indent=2)
            print(f"✓ Configuration saved to: {config_file}\n")
        except Exception as error:
            print(f"✗ Failed to save configuration: {error}\n")

        print("Next steps:")
        print("  1. Run: ai-assistant start")
        print("  2. Access the dashboard at: http://localhost:8000")
        print("  3. Review the documentation for usage instructions\n")


def load_configuration() -> Dict[str, Any]:
    """Load configuration from file"""
    config_file = Path.home() / ".ai_assistant" / "config.json"

    if config_file.exists():
        try:
            with open(config_file, "r") as f:
                return json.load(f)
        except Exception as error:
            logging.error(f"Failed to load configuration: {error}")
            return {}

    return {}


def save_configuration(config: Dict[str, Any]):
    """Save configuration to file"""
    config_file = Path.home() / ".ai_assistant" / "config.json"

    try:
        config_file.parent.mkdir(parents=True, exist_ok=True)
        with open(config_file, "w") as f:
            json.dump(config, f, indent=2)
    except Exception as error:
        logging.error(f"Failed to save configuration: {error}")
