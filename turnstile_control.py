"""
Turnstile Control Module for Student Access Control System
Handles GPIO relay control with safety features
"""

import time
import logging
import os
from typing import Optional
from gpiozero import OutputDevice
from gpiozero.pins.lgpio import LGPIOFactory
import config

# Configure logging
logging.basicConfig(
    level=getattr(logging, config.LOG_LEVEL),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(config.LOG_FILE),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class TurnstileController:
    """Controls turnstile relay via GPIO with safety features"""
    
    def __init__(self):
        """Initialize GPIO relay control with lgpio provider"""
        self.relay = None
        self.is_unlocked = False
        self.unlock_start_time = None
        self._initialize_gpio()
    
    def _initialize_gpio(self):
        """Initialize GPIO pin for relay control"""
        try:
            # Use lgpio factory for Raspberry Pi 5 compatibility
            factory = LGPIOFactory()
            
            # Initialize relay output pin
            self.relay = OutputDevice(
                config.GPIO_RELAY_PIN,
                active_high=config.GPIO_RELAY_ACTIVE_HIGH,
                initial_value=False,  # Start locked
                pin_factory=factory
            )
            
            logger.info(f"GPIO relay initialized on pin {config.GPIO_RELAY_PIN}")
            logger.info(f"Relay logic: {'ACTIVE HIGH' if config.GPIO_RELAY_ACTIVE_HIGH else 'ACTIVE LOW'}")
            
            # Ensure turnstile is locked on startup
            self.lock()
            
        except Exception as e:
            logger.error(f"GPIO initialization error: {e}")
            raise
    
    def unlock(self) -> bool:
        """
        Unlock turnstile for configured duration
        
        Returns:
            True if successful, False otherwise
        """
        if not self.relay:
            logger.error("Relay not initialized")
            return False
        
        try:
            # Check for manual override
            if self._check_manual_override():
                logger.warning("Manual override active, skipping unlock")
                return False
            
            # Activate relay
            self.relay.on()
            self.is_unlocked = True
            self.unlock_start_time = time.time()
            
            logger.info(f"Turnstile UNLOCKED for {config.GPIO_UNLOCK_DURATION}s")
            
            return True
            
        except Exception as e:
            logger.error(f"Unlock error: {e}")
            return False
    
    def lock(self) -> bool:
        """
        Lock turnstile
        
        Returns:
            True if successful, False otherwise
        """
        if not self.relay:
            logger.error("Relay not initialized")
            return False
        
        try:
            # Deactivate relay
            self.relay.off()
            self.is_unlocked = False
            self.unlock_start_time = None
            
            logger.info("Turnstile LOCKED")
            
            return True
            
        except Exception as e:
            logger.error(f"Lock error: {e}")
            return False
    
    def unlock_with_auto_lock(self) -> bool:
        """
        Unlock turnstile and automatically lock after duration
        
        Returns:
            True if successful, False otherwise
        """
        if not self.unlock():
            return False
        
        try:
            # Wait for unlock duration
            time.sleep(config.GPIO_UNLOCK_DURATION)
            
            # Check safety timeout
            if self.is_unlocked:
                elapsed = time.time() - self.unlock_start_time
                if elapsed > config.GPIO_SAFETY_TIMEOUT:
                    logger.warning(f"Safety timeout exceeded: {elapsed:.1f}s")
            
            # Lock turnstile
            self.lock()
            
            return True
            
        except Exception as e:
            logger.error(f"Auto-lock error: {e}")
            # Force lock on error
            self.lock()
            return False
    
    def check_safety_timeout(self) -> bool:
        """
        Check if turnstile has been unlocked too long (safety feature)
        
        Returns:
            True if safety timeout exceeded, False otherwise
        """
        if not self.is_unlocked or not self.unlock_start_time:
            return False
        
        elapsed = time.time() - self.unlock_start_time
        
        if elapsed > config.GPIO_SAFETY_TIMEOUT:
            logger.critical(f"SAFETY TIMEOUT EXCEEDED: {elapsed:.1f}s - forcing lock")
            self.lock()
            return True
        
        return False
    
    def _check_manual_override(self) -> bool:
        """
        Check if manual override flag file exists
        
        Returns:
            True if override active, False otherwise
        """
        return os.path.exists(config.GPIO_MANUAL_OVERRIDE_FILE)
    
    def set_manual_override(self, enabled: bool):
        """
        Enable or disable manual override
        
        Args:
            enabled: True to enable override, False to disable
        """
        try:
            if enabled:
                # Create override file
                with open(config.GPIO_MANUAL_OVERRIDE_FILE, 'w') as f:
                    f.write(f"Manual override enabled at {time.ctime()}\n")
                logger.warning("Manual override ENABLED")
            else:
                # Remove override file
                if os.path.exists(config.GPIO_MANUAL_OVERRIDE_FILE):
                    os.remove(config.GPIO_MANUAL_OVERRIDE_FILE)
                logger.info("Manual override DISABLED")
        except Exception as e:
            logger.error(f"Error setting manual override: {e}")
    
    def get_status(self) -> dict:
        """
        Get current turnstile status
        
        Returns:
            Dictionary with status information
        """
        status = {
            'is_unlocked': self.is_unlocked,
            'relay_initialized': self.relay is not None,
            'manual_override': self._check_manual_override()
        }
        
        if self.is_unlocked and self.unlock_start_time:
            elapsed = time.time() - self.unlock_start_time
            status['unlock_duration'] = elapsed
            status['remaining_time'] = max(0, config.GPIO_UNLOCK_DURATION - elapsed)
        
        return status
    
    def test_relay(self) -> bool:
        """
        Test relay by toggling it
        
        Returns:
            True if test successful, False otherwise
        """
        logger.info("Testing relay...")
        
        try:
            # Test unlock
            self.unlock()
            time.sleep(1)
            
            # Test lock
            self.lock()
            time.sleep(1)
            
            logger.info("Relay test completed successfully")
            return True
            
        except Exception as e:
            logger.error(f"Relay test failed: {e}")
            return False
    
    def release(self):
        """Release GPIO resources"""
        # Ensure turnstile is locked before releasing
        if self.is_unlocked:
            self.lock()
        
        if self.relay:
            self.relay.close()
            logger.info("GPIO resources released")
    
    def __enter__(self):
        """Context manager entry"""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit"""
        self.release()


# Example usage and testing
if __name__ == "__main__":
    import sys
    
    print("Turnstile Controller Test")
    print("=" * 50)
    
    try:
        with TurnstileController() as controller:
            # Check status
            status = controller.get_status()
            print(f"Initial status: {status}")
            
            # Test relay
            print("\nTesting relay toggle...")
            if controller.test_relay():
                print("✓ Relay test passed")
            else:
                print("✗ Relay test failed")
            
            # Test unlock with auto-lock
            print(f"\nUnlocking turnstile for {config.GPIO_UNLOCK_DURATION}s...")
            if controller.unlock_with_auto_lock():
                print("✓ Unlock/lock cycle completed")
            else:
                print("✗ Unlock/lock cycle failed")
            
            # Check final status
            status = controller.get_status()
            print(f"\nFinal status: {status}")
            
            print("\nTurnstile controller test completed")
            
    except KeyboardInterrupt:
        print("\nTest interrupted")
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)
