#!/usr/bin/env python3
"""
TikTok Unfollow Bot
Automated tool to unfollow users on TikTok based on pixel color analysis.
"""

import json
import os
import time
import threading
import logging
from datetime import datetime
from typing import Optional, Tuple, List, Dict, Any

import pyautogui
import keyboard
from PIL import ImageGrab
import numpy as np

# Create logs directory if it doesn't exist
LOG_DIR = "logs"
os.makedirs(LOG_DIR, exist_ok=True)

# Configure logging
log_filename = os.path.join(LOG_DIR, f"tiktok_bot_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log")
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    datefmt='%H:%M:%S',
    handlers=[
        logging.FileHandler(log_filename, encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class TikTokUnfollowBot:
    """Bot for unfollowing users on TikTok using pixel color analysis."""
    
    # Color presets for button states
    COLORS = {
        'gray_normal': None,  # Normal state of follow button
        'gray_hover': None,   # Hover state of follow button
        'pink_normal': None,  # Normal state of unfollowed button
        'pink_hover': None    # Hover state of unfollowed button
    }
    
    def __init__(self):
        """Initialize bot with default settings."""
        # Position calibration
        self.x_position: Optional[int] = None
        self.top_boundary: Optional[int] = None
        self.bottom_boundary: Optional[int] = None
        
        # Runtime state
        self.is_running: bool = False
        self.should_stop: bool = False
        self.unfollow_count: int = 0
        self.iteration_count: int = 0
        
        # Color settings
        self.button_colors = self.COLORS.copy()
        self.read_offset: int = 10  # Pixels below cursor to read normal state
        
        # Timing settings (optimized for natural human-like speed)
        self.scroll_amount: int = 500
        self.scroll_delay: float = 1.2
        self.click_delay: float = 0.35
        self.restart_every: int = 40  # Restart after this many iterations
        
        # File paths
        self.config_file: str = "tiktok_bot_config.json"
        
        # Threading
        self.control_thread: Optional[threading.Thread] = None
        self.control_thread_running: bool = False
        
        logger.info("Bot initialized")
        
    # ==================== Configuration Management ====================
    
    def load_config(self) -> bool:
        """Load configuration from file."""
        if not os.path.exists(self.config_file):
            return False
            
        try:
            with open(self.config_file, 'r') as f:
                config = json.load(f)
                
            self.x_position = config.get('x_position')
            self.top_boundary = config.get('top_boundary')
            self.bottom_boundary = config.get('bottom_boundary')
            
            for key in self.button_colors:
                color = config.get(key)
                if color:
                    self.button_colors[key] = tuple(color)
                    
            logger.info("Configuration loaded successfully")
            return True
            
        except Exception as e:
            logger.error(f"Failed to load config: {e}")
            return False
    
    def save_config(self) -> None:
        """Save configuration to file."""
        config = {
            'x_position': self.x_position,
            'top_boundary': self.top_boundary,
            'bottom_boundary': self.bottom_boundary,
            **{k: list(v) for k, v in self.button_colors.items() if v}
        }
        
        try:
            with open(self.config_file, 'w') as f:
                json.dump(config, f, indent=2)
            logger.info("Configuration saved")
        except Exception as e:
            logger.error(f"Failed to save config: {e}")
    
    # ==================== Color Detection ====================
    
    def get_color_at_position(self, x: int, y: int) -> Optional[Tuple[int, int, int]]:
        """Get RGB color at screen coordinates."""
        try:
            screenshot = ImageGrab.grab(bbox=(x, y, x + 1, y + 1))
            return screenshot.getpixel((0, 0))
        except Exception as e:
            logger.debug(f"Failed to get color at ({x}, {y}): {e}")
            return None
    
    def get_color_at_cursor(self) -> Optional[Tuple[int, int, int]]:
        """Get RGB color at current cursor position."""
        x, y = pyautogui.position()
        return self.get_color_at_position(x, y)
    
    def is_button_color(self, rgb: Tuple[int, int, int], button_type: str) -> bool:
        """Check if color matches button normal or hover state."""
        normal = self.button_colors.get(f'{button_type}_normal')
        hover = self.button_colors.get(f'{button_type}_hover')
        return (normal and rgb == normal) or (hover and rgb == hover)
    
    def detect_color(self, rgb: Tuple[int, int, int]) -> str:
        """Detect color type: 'gray', 'pink', or 'unknown'."""
        if self.is_button_color(rgb, 'gray'):
            return 'gray'
        if self.is_button_color(rgb, 'pink'):
            return 'pink'
        return 'unknown'
    
    # ==================== Calibration ====================
    
    def calibrate_position(self) -> bool:
        """Calibrate X position and boundaries for analysis."""
        print("\n" + "=" * 60)
        print("POSITION CALIBRATION")
        print("=" * 60)
        print("1. Position cursor at X coordinate of button column")
        print("2. Press 'C' to save X coordinate")
        print("3. Position cursor at TOP boundary of button list")
        print("4. Press 'V' to save top boundary")
        print("5. Position cursor at BOTTOM boundary of button list")
        print("6. Press 'B' to save bottom boundary")
        print("7. Press 'Q' to finish")
        print("=" * 60)
        
        while True:
            try:
                if keyboard.is_pressed('c') and self.x_position is None:
                    x, _ = pyautogui.position()
                    self.x_position = x
                    print(f"[OK] X position saved: {x}")
                    logger.info(f"X position calibrated: {x}")
                    time.sleep(0.3)
                    
                elif keyboard.is_pressed('v') and self.top_boundary is None:
                    _, y = pyautogui.position()
                    self.top_boundary = y
                    print(f"[OK] Top boundary saved: {y}")
                    logger.info(f"Top boundary calibrated: {y}")
                    time.sleep(0.3)
                    
                elif keyboard.is_pressed('b') and self.bottom_boundary is None:
                    _, y = pyautogui.position()
                    self.bottom_boundary = y
                    print(f"[OK] Bottom boundary saved: {y}")
                    logger.info(f"Bottom boundary calibrated: {y}")
                    time.sleep(0.3)
                    
                elif keyboard.is_pressed('q'):
                    if all([self.x_position, self.top_boundary, self.bottom_boundary]):
                        print("\n[OK] Position calibration complete")
                        print(f"X={self.x_position}, Y={self.top_boundary}-{self.bottom_boundary}")
                        return True
                    else:
                        print("\n[ERROR] Incomplete calibration")
                        return False
                        
            except Exception:
                pass
            time.sleep(0.05)
    
    def calibrate_colors(self) -> bool:
        """Calibrate button colors for normal and hover states."""
        print("\n" + "=" * 70)
        print("COLOR CALIBRATION")
        print("=" * 70)
        print("Instructions:")
        print("  For GRAY button (active follow):")
        print("    - Position cursor slightly ABOVE button")
        print("    - Press 'G' for normal color")
        print("    - Position cursor ON button (hover effect)")
        print("    - Press 'H' for hover color")
        print("\n  For PINK button (already unfollowed):")
        print("    - Position cursor slightly ABOVE button")
        print("    - Press 'P' for normal color")
        print("    - Position cursor ON button (hover effect)")
        print("    - Press 'J' for hover color")
        print("\n  Press 'Q' to finish")
        print("=" * 70)
        
        while True:
            try:
                # Gray button calibration
                if keyboard.is_pressed('g') and self.button_colors['gray_normal'] is None:
                    x, y = pyautogui.position()
                    color = self.get_color_at_position(x, y + self.read_offset)
                    if color:
                        self.button_colors['gray_normal'] = color
                        print(f"[OK] Gray normal: RGB{color}")
                        logger.info(f"Gray normal color: {color}")
                    time.sleep(0.3)
                    
                elif keyboard.is_pressed('h') and self.button_colors['gray_hover'] is None:
                    color = self.get_color_at_cursor()
                    if color:
                        self.button_colors['gray_hover'] = color
                        print(f"[OK] Gray hover: RGB{color}")
                        logger.info(f"Gray hover color: {color}")
                    time.sleep(0.3)
                
                # Pink button calibration
                elif keyboard.is_pressed('p') and self.button_colors['pink_normal'] is None:
                    x, y = pyautogui.position()
                    color = self.get_color_at_position(x, y + self.read_offset)
                    if color:
                        self.button_colors['pink_normal'] = color
                        print(f"[OK] Pink normal: RGB{color}")
                        logger.info(f"Pink normal color: {color}")
                    time.sleep(0.3)
                    
                elif keyboard.is_pressed('j') and self.button_colors['pink_hover'] is None:
                    color = self.get_color_at_cursor()
                    if color:
                        self.button_colors['pink_hover'] = color
                        print(f"[OK] Pink hover: RGB{color}")
                        logger.info(f"Pink hover color: {color}")
                    time.sleep(0.3)
                
                elif keyboard.is_pressed('q'):
                    if all(self.button_colors.values()):
                        print("\n[OK] Color calibration complete")
                        return True
                    else:
                        missing = [k for k, v in self.button_colors.items() if v is None]
                        print(f"\n[ERROR] Missing colors: {', '.join(missing)}")
                        return False
                        
            except Exception as e:
                print(f"[ERROR] {e}")
                time.sleep(0.1)
            time.sleep(0.05)
    
    # ==================== Core Analysis Logic ====================
    
    def analyze_column(self) -> List[Dict[str, int]]:
        """Analyze pixel column and return areas with gray buttons."""
        screenshot = ImageGrab.grab(bbox=(
            self.x_position, self.top_boundary,
            self.x_position + 1, self.bottom_boundary
        ))
        screenshot_array = np.array(screenshot)
        
        areas = []
        current_area = None
        height = len(screenshot_array)
        
        for y in range(height):
            try:
                pixel_color = tuple(screenshot_array[y, 0, :3])
                color_type = self.detect_color(pixel_color)
                
                if color_type == 'gray':
                    if current_area is None:
                        current_area = {'start': y, 'end': y}
                    else:
                        current_area['end'] = y
                else:
                    if current_area is not None:
                        areas.append(current_area)
                        current_area = None
                        
            except Exception:
                continue
        
        if current_area is not None:
            areas.append(current_area)
            
        return areas
    
    def click_at_position(self, y_offset: int) -> None:
        """Click at specified Y offset in the analysis column."""
        click_y = self.top_boundary + y_offset
        logger.debug(f"Click at ({self.x_position}, {click_y})")
        pyautogui.click(self.x_position, click_y)
        time.sleep(self.click_delay)
    
    def process_gray_areas(self, areas: List[Dict[str, int]]) -> int:
        """Process all found gray button areas."""
        clicked = 0
        for area in areas:
            click_offset = (area['start'] + area['end']) // 2
            self.click_at_position(click_offset)
            clicked += 1
            self.unfollow_count += 1
            logger.info(f"Unfollowed user #{self.unfollow_count}")
            
            if self.should_stop:
                break
                
        return clicked
    
    # ==================== Control and Execution ====================
    
    def control_listener(self) -> None:
        """Background thread for keyboard control."""
        self.control_thread_running = True
        
        while self.control_thread_running:
            try:
                if keyboard.is_pressed('i'):
                    if self.is_running:
                        print("\n[PAUSED] Bot stopped by user")
                        print(f"Statistics: {self.unfollow_count} unfollowed")
                        logger.info(f"Bot stopped by user. Total unfollowed: {self.unfollow_count}")
                        self.is_running = False
                        self.should_stop = True
                    time.sleep(0.2)
                    
                elif keyboard.is_pressed('esc'):
                    print("\n[STOP] Emergency stop")
                    logger.warning("Emergency stop triggered")
                    self.is_running = False
                    self.should_stop = True
                    self.control_thread_running = False
                    break
                    
            except Exception:
                pass
            time.sleep(0.05)
    
    def start_control_thread(self) -> None:
        """Start background control listener thread."""
        if self.control_thread is None or not self.control_thread.is_alive():
            self.control_thread = threading.Thread(
                target=self.control_listener, daemon=True
            )
            self.control_thread.start()
            logger.debug("Control thread started")
    
    def scroll_down(self) -> None:
        """Scroll page down."""
        logger.debug(f"Scroll down {self.scroll_amount}px")
        pyautogui.scroll(-self.scroll_amount)
        time.sleep(self.scroll_delay)
    
    def restart_bot(self) -> None:
        """Restart bot to reset state and avoid detection."""
        print("\n" + "=" * 60)
        print(f"AUTO RESTART")
        print(f"Iterations: {self.iteration_count}")
        print(f"Unfollowed: {self.unfollow_count}")
        print("=" * 60)
        
        logger.info(f"Auto restart - Iterations: {self.iteration_count}, Unfollowed: {self.unfollow_count}")
        
        self.is_running = False
        self.iteration_count = 0
        
        print("Pausing before restart...")
        time.sleep(2.5)
        
        print("Scrolling to top...")
        pyautogui.scroll(500)
        time.sleep(1.5)
        
        print("Restarting...")
        self.is_running = True
        logger.info("Bot restarted")
    
    def run(self) -> None:
        """Main bot execution loop."""
        # Validation
        if not all([self.x_position, self.top_boundary, self.bottom_boundary]):
            print("[ERROR] Position not calibrated")
            logger.error("Position not calibrated")
            return
            
        if not all(self.button_colors.values()):
            print("[ERROR] Colors not calibrated")
            logger.error("Colors not calibrated")
            return
        
        # Display settings
        print("\n" + "=" * 60)
        print("BOT STARTED")
        print("=" * 60)
        print(f"Settings:")
        print(f"  X: {self.x_position}")
        print(f"  Y range: {self.top_boundary} - {self.bottom_boundary}")
        print(f"  Gray normal: RGB{self.button_colors['gray_normal']}")
        print(f"  Gray hover: RGB{self.button_colors['gray_hover']}")
        print(f"  Pink normal: RGB{self.button_colors['pink_normal']}")
        print(f"  Pink hover: RGB{self.button_colors['pink_hover']}")
        print(f"  Click delay: {self.click_delay}s")
        print(f"  Scroll: {self.scroll_amount}px / {self.scroll_delay}s")
        print(f"  Auto restart: every {self.restart_every} iterations")
        print("=" * 60)
        print("Controls:")
        print("  U - start/resume")
        print("  I - stop")
        print("  ESC - emergency stop")
        print("=" * 60 + "\n")
        
        logger.info("Bot started")
        logger.info(f"Settings: X={self.x_position}, Y={self.top_boundary}-{self.bottom_boundary}")
        
        # Initialize state
        self.is_running = True
        self.should_stop = False
        self.iteration_count = 0
        self.start_control_thread()
        
        try:
            while not self.should_stop:
                if not self.is_running:
                    time.sleep(0.08)
                    continue
                
                # Auto restart check
                if self.iteration_count >= self.restart_every:
                    self.restart_bot()
                    continue
                
                # Analyze and process
                gray_areas = self.analyze_column()
                
                if gray_areas:
                    print(f"Found {len(gray_areas)} buttons to unfollow")
                    logger.debug(f"Found {len(gray_areas)} buttons")
                    clicked = self.process_gray_areas(gray_areas)
                    print(f"Processed {clicked} buttons")
                else:
                    print("No buttons found in current area")
                    logger.debug("No buttons found")
                
                # Scroll and continue
                self.scroll_down()
                self.iteration_count += 1
                time.sleep(0.35)
                
        except Exception as e:
            logger.error(f"Runtime error: {e}")
            print(f"\n[ERROR] {e}")
        finally:
            self.print_statistics()
    
    def print_statistics(self) -> None:
        """Display final statistics."""
        print("\n" + "=" * 60)
        print("STATISTICS")
        print("=" * 60)
        print(f"Total unfollowed: {self.unfollow_count}")
        print(f"Iterations: {self.iteration_count}")
        print(f"Log file: {log_filename}")
        print("=" * 60)
        
        logger.info(f"Final statistics - Unfollowed: {self.unfollow_count}, Iterations: {self.iteration_count}")


# ==================== Main Entry Point ====================

def main() -> None:
    """Main entry point."""
    print("=" * 60)
    print("TikTok Unfollow Bot")
    print("=" * 60)
    print(f"Log file: {log_filename}")
    print()
    
    bot = TikTokUnfollowBot()
    
    print("\nSelect action:")
    print("1 - Load saved config and start")
    print("2 - Perform new calibration")
    print("3 - Exit")
    
    choice = input("\nChoice (1/2/3): ").strip()
    
    if choice == '3':
        print("Goodbye!")
        return
    
    if choice == '1':
        if not bot.load_config():
            print("[ERROR] No saved configuration found")
            print("Please run calibration first")
            return
            
        if not all([bot.x_position, bot.top_boundary, bot.bottom_boundary]):
            print("[ERROR] Incomplete position settings")
            return
            
        if not all(bot.button_colors.values()):
            print("[ERROR] Incomplete color settings")
            return
            
        print("\n[OK] Configuration loaded")
        print("\nPress 'U' to start bot")
        
    elif choice == '2':
        print("\nStarting calibration...")
        
        print("\n" + "-" * 60)
        print("POSITION CALIBRATION")
        print("-" * 60)
        print("Make sure TikTok follow list is open")
        input("Press ENTER to continue...")
        
        if not bot.calibrate_position():
            print("[ERROR] Position calibration failed")
            return
        
        print("\n" + "-" * 60)
        print("COLOR CALIBRATION")
        print("-" * 60)
        input("Press ENTER to continue...")
        
        if not bot.calibrate_colors():
            print("[ERROR] Color calibration failed")
            return
        
        bot.save_config()
        print("\n[OK] Calibration complete")
        print("\nPress 'U' to start bot")
        
    else:
        print("[ERROR] Invalid choice")
        return
    
    # Start control thread
    bot.start_control_thread()
    
    # Main command loop
    try:
        while True:
            if keyboard.is_pressed('u') and not bot.is_running:
                bot.run()
                time.sleep(0.5)
            elif keyboard.is_pressed('esc'):
                print("\n[STOP] Emergency stop")
                logger.info("Emergency stop from main loop")
                bot.is_running = False
                bot.should_stop = True
                bot.control_thread_running = False
                break
            time.sleep(0.1)
    except KeyboardInterrupt:
        print("\n\nGoodbye!")
        logger.info("Program terminated by user")
    finally:
        bot.control_thread_running = False


if __name__ == "__main__":
    main()