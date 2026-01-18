"""Logging configuration for Wardrobe Styling App.

Provides colorful, user-friendly logs that are easy to read.
"""
import logging
import sys
from typing import Optional


# ANSI color codes for terminal
class Colors:
    RESET = "\033[0m"
    BOLD = "\033[1m"
    
    # Foreground colors
    BLACK = "\033[30m"
    RED = "\033[31m"
    GREEN = "\033[32m"
    YELLOW = "\033[33m"
    BLUE = "\033[34m"
    MAGENTA = "\033[35m"
    CYAN = "\033[36m"
    WHITE = "\033[37m"
    
    # Background colors
    BG_GREEN = "\033[42m"
    BG_YELLOW = "\033[43m"
    BG_RED = "\033[41m"
    BG_BLUE = "\033[44m"


class FriendlyFormatter(logging.Formatter):
    """Custom formatter with colors and emojis for user-friendly logs."""
    
    LEVEL_FORMATS = {
        logging.DEBUG: f"{Colors.CYAN}🔍 DEBUG{Colors.RESET}",
        logging.INFO: f"{Colors.GREEN}✓ INFO{Colors.RESET}",
        logging.WARNING: f"{Colors.YELLOW}⚠️  WARN{Colors.RESET}",
        logging.ERROR: f"{Colors.RED}✗ ERROR{Colors.RESET}",
        logging.CRITICAL: f"{Colors.BG_RED}{Colors.WHITE}🚨 CRITICAL{Colors.RESET}",
    }
    
    COMPONENT_COLORS = {
        "analyzer": Colors.MAGENTA,
        "memory": Colors.BLUE,
        "recommend": Colors.CYAN,
        "main": Colors.GREEN,
    }
    
    def format(self, record: logging.LogRecord) -> str:
        # Get level prefix with emoji
        level_prefix = self.LEVEL_FORMATS.get(record.levelno, "")
        
        # Get component color based on logger name
        component = record.name.split(".")[-1]
        color = self.COMPONENT_COLORS.get(component, Colors.WHITE)
        
        # Format the message
        component_tag = f"{color}[{component.upper():^10}]{Colors.RESET}"
        
        return f"{level_prefix} {component_tag} {record.getMessage()}"


def setup_logging(level: str = "INFO", component: Optional[str] = None) -> logging.Logger:
    """
    Set up logging with user-friendly formatting.
    
    Args:
        level: Log level (DEBUG, INFO, WARNING, ERROR)
        component: Component name for the logger
        
    Returns:
        Configured logger instance
    """
    # Create logger
    logger_name = f"grwm.{component}" if component else "grwm"
    logger = logging.getLogger(logger_name)
    
    # Only add handler if not already configured
    if not logger.handlers:
        logger.setLevel(getattr(logging, level.upper(), logging.INFO))
        
        # Console handler with friendly formatting
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setFormatter(FriendlyFormatter())
        logger.addHandler(console_handler)
    
    return logger


# Pre-configured loggers for each component
def get_analyzer_logger() -> logging.Logger:
    return setup_logging(component="analyzer")

def get_memory_logger() -> logging.Logger:
    return setup_logging(component="memory")

def get_recommend_logger() -> logging.Logger:
    return setup_logging(component="recommend")

def get_main_logger() -> logging.Logger:
    return setup_logging(component="main")
